"""
Paint IA: punto de entrada.
Práctica N.º 07: Ingeniería inversa funcional y reconstrucción asistida por IA.
UNAMAD, Inteligencia Artificial. Luis Hernán Condori Paucar (22121004).

Ejecutar:  python main.py
"""
import ctypes
import sys

if sys.platform == "win32":
    try:  # nitidez en pantallas con escalado (1 píxel del lienzo = 1 píxel real)
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass

from paint_ia.interfaz import AplicacionPaint

if __name__ == "__main__":
    AplicacionPaint().mainloop()
