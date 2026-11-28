"""
Pruebas unitarias de la lógica core (lienzo.py) y del preprocesamiento de IA.
Ejecutar desde la raíz del proyecto:  python -m unittest pruebas.prueba_logica -v
"""
import struct
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from paint_ia.lienzo import Documento, hex_a_rgb
from paint_ia.modulo_ia import ReconocedorBocetos, preparar_imagen

ROJO = hex_a_rgb("#ed1c24")
NEGRO = (0, 0, 0)


class PruebasDibujo(unittest.TestCase):
    def setUp(self):
        self.doc = Documento(100, 80)

    def test_lienzo_inicial_blanco(self):
        self.assertEqual(self.doc.tamano, (100, 80))
        self.assertEqual(self.doc.imagen.getcolors(), [(8000, (255, 255, 255))])

    def test_trazo_y_linea(self):
        self.doc.trazo([(10, 10), (50, 10)], NEGRO, 3)
        self.assertEqual(self.doc.imagen.getpixel((30, 10)), NEGRO)

    def test_formas(self):
        self.doc.rectangulo((10, 10), (40, 40), ROJO, 2)
        self.assertEqual(self.doc.imagen.getpixel((10, 25)), ROJO)       # borde
        self.assertEqual(self.doc.imagen.getpixel((25, 25)), (255, 255, 255))  # interior vacío
        self.doc.elipse((50, 10), (90, 50), NEGRO, 2, relleno=ROJO)
        self.assertEqual(self.doc.imagen.getpixel((70, 30)), ROJO)       # relleno de forma
        self.doc.triangulo((10, 50), (40, 78), NEGRO, 2)
        self.assertEqual(self.doc.imagen.getpixel((25, 77)), NEGRO)      # base del triángulo

    def test_relleno_por_inundacion(self):
        self.doc.rectangulo((10, 10), (40, 40), NEGRO, 2)
        self.assertTrue(self.doc.rellenar((25, 25), ROJO))
        self.assertEqual(self.doc.imagen.getpixel((25, 25)), ROJO)
        self.assertEqual(self.doc.imagen.getpixel((60, 60)), (255, 255, 255))  # no se desborda
        self.assertFalse(self.doc.rellenar((25, 25), ROJO))                    # mismo color: no-op

    def test_selector_de_color(self):
        self.doc.rellenar((5, 5), ROJO)
        self.assertEqual(self.doc.color_en((5, 5)), ROJO)
        self.assertIsNone(self.doc.color_en((500, 500)))

    def test_deshacer_rehacer(self):
        self.doc.guardar_estado()
        self.doc.trazo([(0, 0), (99, 79)], NEGRO, 5)
        dibujado = self.doc.imagen.copy()
        self.assertTrue(self.doc.deshacer())
        self.assertEqual(self.doc.imagen.getcolors(), [(8000, (255, 255, 255))])
        self.assertTrue(self.doc.rehacer())
        self.assertEqual(self.doc.imagen.tobytes(), dibujado.tobytes())
        self.assertFalse(self.doc.rehacer())

    def test_historial_limitado(self):
        for _ in range(40):
            self.doc.guardar_estado()
        self.assertEqual(len(self.doc._deshacer), 30)

    def test_girar_y_voltear(self):
        self.doc.girar(90)
        self.assertEqual(self.doc.tamano, (80, 100))
        self.doc.trazo([(0, 0)], ROJO, 1)
        self.doc.voltear(horizontal=True)
        self.assertEqual(self.doc.imagen.getpixel((79, 0)), ROJO)


class PruebasArchivos(unittest.TestCase):
    """Compatibilidad con el formato que usa MS Paint (hallazgos de la Fase 2)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.doc = Documento(10, 10)
        self.doc.rellenar((0, 0), ROJO)

    def test_bmp_igual_que_paint(self):
        ruta = self.doc.guardar(self.tmp / "x.bmp")
        d = ruta.read_bytes()
        self.assertEqual(d[:2], b"BM")
        dib, w, h, _, bits, comp = struct.unpack("<IiiHHI", d[14:34])
        xppm = struct.unpack("<i", d[38:42])[0]
        self.assertEqual((dib, w, h, bits, comp), (40, 10, 10, 24, 0))
        self.assertEqual(xppm, 3779)               # 96 ppp, igual que Paint
        self.assertEqual(len(d), 374)              # mismo tamaño que el BMP guardado por Paint
        self.assertEqual(d[54:57], bytes([0x24, 0x1C, 0xED]))  # BGR del rojo de Paint

    def test_png_con_96_ppp(self):
        ruta = self.doc.guardar(self.tmp / "x.png")
        d = ruta.read_bytes()
        self.assertEqual(d[:8], b"\x89PNG\r\n\x1a\n")
        i = d.index(b"pHYs")
        self.assertEqual(struct.unpack(">IIB", d[i + 4:i + 13]), (3779, 3779, 1))

    def test_ida_y_vuelta_sin_perdida(self):
        for ext in ("png", "bmp"):
            ruta = self.doc.guardar(self.tmp / f"r.{ext}")
            otro = Documento()
            otro.abrir(ruta)
            self.assertEqual(otro.imagen.tobytes(), self.doc.imagen.tobytes(), ext)
            self.assertFalse(otro.modificado)

    def test_jpg_y_formato_invalido(self):
        self.doc.guardar(self.tmp / "x.jpg")
        with Image.open(self.tmp / "x.jpg") as im:
            self.assertEqual(im.format, "JPEG")
        with self.assertRaises(ValueError):
            self.doc.guardar(self.tmp / "x.xyz")

    def test_abrir_png_con_transparencia(self):
        Image.new("RGBA", (5, 5), (0, 0, 0, 0)).save(self.tmp / "t.png")
        self.doc.abrir(self.tmp / "t.png")
        self.assertEqual(self.doc.imagen.getpixel((2, 2)), (255, 255, 255))  # se compone sobre blanco


class PruebasIA(unittest.TestCase):
    def test_lienzo_vacio_no_se_envia(self):
        self.assertIsNone(preparar_imagen(Image.new("RGB", (200, 200), "white")))
        r = ReconocedorBocetos(api_key="clave-falsa").reconocer(Image.new("RGB", (200, 200), "white"))
        self.assertFalse(r.ok)
        self.assertIn("vacío", r.error)

    def test_recorte_y_reduccion(self):
        img = Image.new("RGB", (1600, 1000), "white")
        Documento.trazo(type("D", (), {"_lapiz": lambda s: __import__("PIL.ImageDraw").ImageDraw.Draw(img)})(),
                        [(700, 400), (900, 600)], NEGRO, 5)
        rec = preparar_imagen(img)
        self.assertLessEqual(max(rec.size), 512)
        self.assertLess(rec.width, 300)            # solo el área dibujada + margen

    def test_sin_clave(self):
        r = ReconocedorBocetos(api_key="").reconocer(Image.new("RGB", (10, 10), "black"))
        self.assertIn("GEMINI_API_KEY", r.error)


if __name__ == "__main__":
    unittest.main(verbosity=2)
