"""
lienzo.py: Lógica core de Paint IA (Prompt 2).

La clase `Documento` mantiene el dibujo como una imagen Pillow RGB, que es la
"fuente de verdad": lo que se guarda en disco es exactamente lo que se ve.
No depende de Tkinter, por lo que puede probarse de forma aislada.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ANCHO_INICIAL, ALTO_INICIAL = 800, 500
BLANCO = (255, 255, 255)
MAX_HISTORIAL = 30
# Hallado en la Fase 2: Paint escribe 3779 px/m (96 ppp truncado). Pillow redondea
# 96 ppp a 3780 px/m, así que se usa 3779 × 0,0254 para obtener exactamente 3779.
DPI_PAINT = (3779 * 0.0254, 3779 * 0.0254)

FORMATOS_ABRIR = [("Imágenes", "*.png *.bmp *.jpg *.jpeg *.gif"), ("Todos los archivos", "*.*")]
FORMATOS_GUARDAR = [("Imagen PNG", "*.png"), ("Imagen BMP de 24 bits", "*.bmp"), ("Imagen JPG", "*.jpg")]

Color = tuple[int, int, int]


def hex_a_rgb(color_hex: str) -> Color:
    color_hex = color_hex.lstrip("#")
    return tuple(int(color_hex[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def rgb_a_hex(rgb: Color) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb)


class Documento:
    """Imagen editable con historial de Deshacer/Rehacer y E/S compatible con Paint."""

    def __init__(self, ancho: int = ANCHO_INICIAL, alto: int = ALTO_INICIAL):
        self.imagen = Image.new("RGB", (ancho, alto), BLANCO)
        self.ruta: Path | None = None
        self.modificado = False
        self._deshacer: list[Image.Image] = []
        self._rehacer: list[Image.Image] = []

    # ------------------------------------------------------------------ estado
    @property
    def tamano(self) -> tuple[int, int]:
        return self.imagen.size

    @property
    def nombre(self) -> str:
        return self.ruta.name if self.ruta else "Sin título"

    def guardar_estado(self) -> None:
        """Toma una instantánea antes de cada operación (para Deshacer)."""
        self._deshacer.append(self.imagen.copy())
        if len(self._deshacer) > MAX_HISTORIAL:
            self._deshacer.pop(0)
        self._rehacer.clear()
        self.modificado = True

    def deshacer(self) -> bool:
        if not self._deshacer:
            return False
        self._rehacer.append(self.imagen)
        self.imagen = self._deshacer.pop()
        self.modificado = True
        return True

    def rehacer(self) -> bool:
        if not self._rehacer:
            return False
        self._deshacer.append(self.imagen)
        self.imagen = self._rehacer.pop()
        self.modificado = True
        return True

    @property
    def puede_deshacer(self) -> bool:
        return bool(self._deshacer)

    @property
    def puede_rehacer(self) -> bool:
        return bool(self._rehacer)

    # --------------------------------------------------------------- dibujo
    def _lapiz(self) -> ImageDraw.ImageDraw:
        return ImageDraw.Draw(self.imagen)

    def trazo(self, puntos: list[tuple[int, int]], color: Color, grosor: int) -> None:
        """Trazo a mano alzada con extremos redondeados (lápiz, pincel y borrador)."""
        d = self._lapiz()
        if len(puntos) == 1:
            puntos = puntos * 2
        d.line(puntos, fill=color, width=grosor, joint="curve")
        if grosor > 2:  # tapas redondas en cada vértice, igual que el pincel de Paint
            r = grosor / 2
            for x, y in puntos:
                d.ellipse((x - r, y - r, x + r, y + r), fill=color)

    def linea(self, p1, p2, color: Color, grosor: int) -> None:
        self.trazo([p1, p2], color, grosor)

    @staticmethod
    def _caja(p1, p2):
        (x1, y1), (x2, y2) = p1, p2
        return min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)

    def rectangulo(self, p1, p2, color: Color, grosor: int, relleno: Color | None = None) -> None:
        self._lapiz().rectangle(self._caja(p1, p2), outline=color, width=grosor, fill=relleno)

    def elipse(self, p1, p2, color: Color, grosor: int, relleno: Color | None = None) -> None:
        self._lapiz().ellipse(self._caja(p1, p2), outline=color, width=grosor, fill=relleno)

    @staticmethod
    def puntos_triangulo(p1, p2) -> list[tuple[int, int]]:
        x1, y1, x2, y2 = Documento._caja(p1, p2)
        return [((x1 + x2) // 2, y1), (x2, y2), (x1, y2)]

    def triangulo(self, p1, p2, color: Color, grosor: int, relleno: Color | None = None) -> None:
        self._lapiz().polygon(self.puntos_triangulo(p1, p2), outline=color, width=grosor, fill=relleno)

    def rellenar(self, punto: tuple[int, int], color: Color) -> bool:
        """Relleno por inundación (bote de pintura). Devuelve False si no cambia nada."""
        x, y = punto
        if not (0 <= x < self.imagen.width and 0 <= y < self.imagen.height):
            return False
        if self.imagen.getpixel((x, y)) == tuple(color):
            return False
        ImageDraw.floodfill(self.imagen, (x, y), tuple(color), thresh=10)
        return True

    def color_en(self, punto: tuple[int, int]) -> Color | None:
        """Selector de colores (cuentagotas)."""
        x, y = punto
        if 0 <= x < self.imagen.width and 0 <= y < self.imagen.height:
            return self.imagen.getpixel((x, y))[:3]
        return None

    def texto(self, punto, contenido: str, color: Color, tamano: int) -> None:
        try:
            fuente = ImageFont.truetype("arial.ttf", max(10, tamano * 3))
        except OSError:
            fuente = ImageFont.load_default()
        self._lapiz().text(punto, contenido, fill=color, font=fuente)

    def limpiar(self) -> None:
        self.imagen = Image.new("RGB", self.imagen.size, BLANCO)

    # --------------------------------------------------------------- imagen
    def girar(self, grados: int) -> None:
        self.imagen = self.imagen.rotate(-grados, expand=True)  # sentido horario, como Paint

    def voltear(self, horizontal: bool = True) -> None:
        metodo = Image.Transpose.FLIP_LEFT_RIGHT if horizontal else Image.Transpose.FLIP_TOP_BOTTOM
        self.imagen = self.imagen.transpose(metodo)

    # --------------------------------------------------------------- archivos
    def nuevo(self, ancho: int = ANCHO_INICIAL, alto: int = ALTO_INICIAL) -> None:
        self.__init__(ancho, alto)

    def abrir(self, ruta: str | Path) -> None:
        ruta = Path(ruta)
        with Image.open(ruta) as img:
            img.load()
            if img.mode in ("RGBA", "LA", "P"):
                # Las transparencias se componen sobre blanco, como hace Paint
                fondo = Image.new("RGB", img.size, BLANCO)
                rgba = img.convert("RGBA")
                fondo.paste(rgba, mask=rgba.getchannel("A"))
                self.imagen = fondo
            else:
                self.imagen = img.convert("RGB")
        self.ruta = ruta
        self.modificado = False
        self._deshacer.clear()
        self._rehacer.clear()

    def guardar(self, ruta: str | Path | None = None) -> Path:
        ruta = Path(ruta) if ruta else self.ruta
        if ruta is None:
            raise ValueError("No hay ruta de destino")
        ext = ruta.suffix.lower()
        if ext == ".png":
            self.imagen.save(ruta, "PNG", dpi=DPI_PAINT, optimize=True)
        elif ext == ".bmp":
            self.imagen.save(ruta, "BMP", dpi=DPI_PAINT)  # 24 bits, BI_RGB, 40 B de cabecera
        elif ext in (".jpg", ".jpeg"):
            self.imagen.save(ruta, "JPEG", quality=95, dpi=DPI_PAINT)
        else:
            raise ValueError(f"Formato no soportado: {ext}")
        self.ruta = ruta
        self.modificado = False
        return ruta
