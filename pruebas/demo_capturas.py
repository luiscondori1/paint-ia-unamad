"""
Prueba de la interfaz real: simula eventos de mouse sobre el Canvas (el mismo
camino que usa una persona), dibuja una escena, ejecuta el reconocimiento de IA
y captura la ventana para el informe.

Uso (desde la raíz):  python -m pruebas.demo_capturas
"""
import ctypes
import sys
import time
from pathlib import Path

ctypes.windll.shcore.SetProcessDpiAwareness(1)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analisis"))

from captura_ventana import capturar  # noqa: E402

from paint_ia.interfaz import AplicacionPaint  # noqa: E402
from paint_ia.lienzo import hex_a_rgb  # noqa: E402

IMG = Path(__file__).resolve().parents[1] / "informe" / "img"
BOTON1 = 0x100  # máscara de estado "botón izquierdo presionado"


def arrastrar(app, herramienta, puntos, boton=1):
    """Presiona, mueve por los puntos y suelta, generando eventos reales de Tk."""
    app.seleccionar(herramienta)
    c, m = app.canvas, 12
    x, y = puntos[0]
    c.event_generate(f"<ButtonPress-{boton}>", x=x + m, y=y + m)
    for x, y in puntos[1:]:
        c.event_generate("<Motion>", x=x + m, y=y + m, state=BOTON1 if boton == 1 else 0x400)
        app.update()
    c.event_generate(f"<ButtonRelease-{boton}>", x=x + m, y=y + m)
    app.update()


def esperar_ia(app, limite=40):
    fin = time.time() + limite
    while app._ia_ocupada and time.time() < fin:
        app.update()
        time.sleep(0.05)


def main():
    app = AplicacionPaint()
    app.geometry("1400x820+40+40")
    app.update()
    hwnd = int(app.wm_frame(), 16)
    app.grosor.set(5)

    # --- Casa con sol, dibujada con varias herramientas ---
    app.fijar_color(1, hex_a_rgb("#000000"))
    arrastrar(app, "rectangulo", [(220, 200), (300, 300), (420, 380)])
    arrastrar(app, "triangulo", [(195, 90), (300, 150), (445, 200)])
    arrastrar(app, "rectangulo", [(290, 290), (350, 380)])
    arrastrar(app, "rectangulo", [(245, 230), (275, 260)])
    app.fijar_color(1, hex_a_rgb("#b97a57"))
    app.seleccionar("relleno")
    app.canvas.event_generate("<ButtonPress-1>", x=320 + 12, y=330 + 12)
    app.canvas.event_generate("<ButtonRelease-1>", x=320 + 12, y=330 + 12)
    app.fijar_color(1, hex_a_rgb("#ff7f27"))
    app.fijar_color(2, hex_a_rgb("#fff200"))
    app.rellenar_forma.set(True)
    arrastrar(app, "elipse", [(560, 60), (600, 100), (650, 150)])
    app.rellenar_forma.set(False)
    for (x1, y1, x2, y2) in [(605, 40, 605, 10), (605, 170, 605, 200), (540, 105, 510, 105),
                             (670, 105, 700, 105), (560, 60, 540, 40), (650, 60, 670, 40)]:
        arrastrar(app, "linea", [(x1, y1), (x2, y2)])
    app.fijar_color(1, hex_a_rgb("#22b14c"))
    app.grosor.set(6)
    arrastrar(app, "pincel", [(60 + i * 9, 384 - (i % 2) * 10) for i in range(70)])
    app.fijar_color(1, hex_a_rgb("#000000"))
    app.grosor.set(4)
    app.update()
    capturar(hwnd, IMG / "app_dibujo.png")

    # --- Reconocimiento con IA (asíncrono) ---
    t0 = time.perf_counter()
    app.reconocer_dibujo()
    app.update()
    capturar(hwnd, IMG / "app_analizando.png")
    bloqueo_ms = (time.perf_counter() - t0) * 1000
    esperar_ia(app)
    app.update()
    time.sleep(0.3)
    app.update()
    capturar(hwnd, IMG / "app_ia_resultado.png")
    print(f"Tiempo que la interfaz quedó ocupada al lanzar la IA: {bloqueo_ms:.1f} ms")
    print("Resultado IA:", app.ia_objeto.cget("text"), "|", app.ia_confianza.cget("text"))
    print("Detalle:", app.ia_detalle.cget("text").replace("\n", " "))

    # Guardar el dibujo para la prueba de compatibilidad con Paint
    salida = Path(__file__).resolve().parent / "salidas"
    salida.mkdir(exist_ok=True)
    for ext in ("png", "bmp", "jpg"):
        app.doc.guardar(salida / f"casa_paint_ia.{ext}")
    app.doc.modificado = False
    app.destroy()


if __name__ == "__main__":
    main()
