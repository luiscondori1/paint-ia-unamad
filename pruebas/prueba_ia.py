"""
Fase 4 - Precisión y latencia del módulo de IA.
Genera 12 bocetos en blanco y negro con trazos "temblorosos" (simulando el mouse),
los envía a Gemini y compara la respuesta con la etiqueta esperada.

Uso (desde la raíz):  python -m pruebas.prueba_ia
"""
import json
import math
import random
import statistics
import time
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from paint_ia.lienzo import Documento
from paint_ia.modulo_ia import ReconocedorBocetos

random.seed(7)
RAIZ = Path(__file__).resolve().parents[1]
NEGRO, G = (0, 0, 0), 5


def j(v, a=2.5):
    return v + random.uniform(-a, a)


def trazo(doc, pts):
    doc.trazo([(j(x), j(y)) for x, y in pts], NEGRO, G)


def recta(doc, p1, p2, n=12):
    trazo(doc, [(p1[0] + (p2[0] - p1[0]) * t / n, p1[1] + (p2[1] - p1[1]) * t / n) for t in range(n + 1)])


def poli(doc, pts, cerrar=True):
    pts = pts + [pts[0]] if cerrar else pts
    for a, b in zip(pts, pts[1:]):
        recta(doc, a, b)


def ovalo(doc, cx, cy, rx, ry, a0=0, a1=360, n=40):
    trazo(doc, [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * t / n)),
                 cy + ry * math.sin(math.radians(a0 + (a1 - a0) * t / n))) for t in range(n + 1)])


def casa(d):
    poli(d, [(300, 220), (500, 220), (500, 420), (300, 420)]); poli(d, [(280, 220), (400, 110), (520, 220)], False)
    poli(d, [(375, 420), (375, 340), (425, 340), (425, 420)], False)


def sol(d):
    ovalo(d, 400, 250, 80, 80)
    for k in range(8):
        a = math.radians(k * 45)
        recta(d, (400 + 100 * math.cos(a), 250 + 100 * math.sin(a)), (400 + 150 * math.cos(a), 250 + 150 * math.sin(a)), 5)


def arbol(d):
    poli(d, [(380, 440), (380, 300), (420, 300), (420, 440)], False)
    for cx, cy, r in [(400, 230, 70), (340, 270, 50), (460, 270, 50), (400, 170, 50)]:
        ovalo(d, cx, cy, r, r)


def carita(d):
    ovalo(d, 400, 250, 150, 150)
    ovalo(d, 345, 210, 12, 12); ovalo(d, 455, 210, 12, 12)
    ovalo(d, 400, 270, 80, 60, 20, 160)


def pez(d):
    ovalo(d, 380, 250, 140, 70); poli(d, [(515, 250), (600, 190), (600, 310)])
    ovalo(d, 290, 235, 9, 9); ovalo(d, 330, 250, 25, 60, -60, 60, 12)


def flor(d):
    for k in range(6):
        a = math.radians(k * 60)
        ovalo(d, 400 + 60 * math.cos(a), 180 + 60 * math.sin(a), 35, 35)
    ovalo(d, 400, 180, 28, 28); recta(d, (400, 245), (400, 460)); ovalo(d, 440, 380, 40, 15)


def reloj(d):
    ovalo(d, 400, 250, 160, 160)
    for k in range(12):
        a = math.radians(k * 30)
        recta(d, (400 + 140 * math.cos(a), 250 + 140 * math.sin(a)), (400 + 155 * math.cos(a), 250 + 155 * math.sin(a)), 2)
    recta(d, (400, 250), (400, 145)); recta(d, (400, 250), (470, 280))


def auto(d):
    poli(d, [(200, 330), (200, 270), (300, 260), (350, 200), (500, 200), (560, 260), (620, 270), (620, 330)])
    ovalo(d, 290, 340, 40, 40); ovalo(d, 530, 340, 40, 40)
    poli(d, [(325, 260), (365, 215), (420, 215), (420, 260)]); poli(d, [(440, 260), (440, 215), (490, 215), (530, 260)])


def barco(d):
    poli(d, [(220, 330), (580, 330), (520, 400), (280, 400)]); recta(d, (400, 330), (400, 90))
    poli(d, [(405, 100), (405, 310), (540, 310)])
    for x in range(160, 640, 60):
        ovalo(d, x + 30, 440, 30, 12, 180, 360, 10)


def manzana(d):
    ovalo(d, 350, 290, 90, 110, 90, 270); ovalo(d, 450, 290, 90, 110, -90, 90)
    recta(d, (400, 185), (415, 120), 6); ovalo(d, 455, 150, 35, 14)


def taza(d):
    poli(d, [(300, 200), (300, 400), (480, 400), (480, 200)], False); recta(d, (300, 200), (480, 200))
    ovalo(d, 480, 300, 55, 60, -90, 90)
    for x in (340, 390, 440):
        trazo(d, [(x + 10 * math.sin(t / 3), 180 - t * 8) for t in range(10)])


def gato(d):
    ovalo(d, 400, 270, 130, 115); poli(d, [(300, 200), (310, 90), (370, 160)], False)
    poli(d, [(430, 160), (490, 90), (500, 200)], False)
    ovalo(d, 350, 250, 14, 18); ovalo(d, 450, 250, 14, 18); poli(d, [(390, 290), (410, 290), (400, 302)])
    for dy in (-12, 5, 22):
        recta(d, (380, 305), (260, 300 + dy), 6); recta(d, (420, 305), (540, 300 + dy), 6)


CASOS = [
    ("casa", casa, ["casa", "hogar", "vivienda", "cabana", "choza"]),
    ("sol", sol, ["sol"]),
    ("árbol", arbol, ["arbol"]),
    ("carita feliz", carita, ["cara", "carita", "sonrisa", "emoji", "rostro", "smiley"]),
    ("pez", pez, ["pez", "pescado"]),
    ("flor", flor, ["flor"]),
    ("reloj", reloj, ["reloj"]),
    ("auto", auto, ["auto", "carro", "coche", "automovil", "vehiculo"]),
    ("barco", barco, ["barco", "velero", "bote", "embarcacion"]),
    ("manzana", manzana, ["manzana"]),
    ("taza", taza, ["taza", "tazon", "cafe"]),
    ("gato", gato, ["gato", "gatito", "felino"]),
]


def normalizar(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def main():
    ia = ReconocedorBocetos()
    resultados, miniaturas = [], []
    for nombre, dibujar, aceptadas in CASOS:
        doc = Documento()
        dibujar(doc)
        r = ia.reconocer(doc.imagen)
        acierto = r.ok and any(a in normalizar(r.objeto) for a in aceptadas)
        resultados.append({"esperado": nombre, "respuesta": r.objeto, "categoria": r.categoria,
                           "confianza": round(r.confianza, 2), "latencia_ms": round(r.latencia_ms),
                           "acierto": acierto, "error": r.error})
        print(f"{nombre:13} -> {r.objeto or r.error!s:25} conf={r.confianza:.2f} "
              f"{r.latencia_ms:6.0f} ms  {'OK' if acierto else 'FALLO'}")
        mini = doc.imagen.resize((240, 150))
        ImageDraw.Draw(mini).text((6, 4), f"{nombre} -> {r.objeto or 'error'}", font=ImageFont.truetype("arial.ttf", 13), fill=(0, 90, 200) if acierto else (200, 0, 0))
        miniaturas.append(mini)
        time.sleep(1.5)  # respetar el límite de peticiones por minuto del plan gratuito

    lat = [x["latencia_ms"] for x in resultados if not x["error"]]
    resumen = {
        "modelo": ia.modelo, "casos": len(resultados),
        "aciertos": sum(x["acierto"] for x in resultados),
        "precision": round(sum(x["acierto"] for x in resultados) / len(resultados), 3),
        "latencia_media_ms": round(statistics.mean(lat)), "latencia_mediana_ms": round(statistics.median(lat)),
        "latencia_min_ms": min(lat), "latencia_max_ms": max(lat),
        "confianza_media": round(statistics.mean(x["confianza"] for x in resultados), 2),
    }
    print(json.dumps(resumen, ensure_ascii=False, indent=2))
    (RAIZ / "pruebas" / "resultados_ia.json").write_text(
        json.dumps({"resumen": resumen, "detalle": resultados}, ensure_ascii=False, indent=2), encoding="utf-8")

    hoja = Image.new("RGB", (240 * 4 + 50, 150 * 3 + 40), (230, 233, 238))
    for i, m in enumerate(miniaturas):
        hoja.paste(m, (10 + (i % 4) * 250, 10 + (i // 4) * 160))
    hoja.save(RAIZ / "informe" / "img" / "bocetos_prueba.png")


if __name__ == "__main__":
    main()
