"""
modulo_ia.py: Reconocimiento de bocetos a mano alzada con Google Gemini (Prompt 3).

Funcionalidad inteligente que NO tiene el Paint original: el usuario dibuja a mano
y la IA identifica qué representa el dibujo, con su categoría y nivel de confianza.

El acoplamiento es asíncrono: la petición HTTP corre en un hilo (threading) y el
resultado vuelve a la interfaz Tkinter por una cola (queue), porque Tkinter no es
seguro entre hilos.
"""
from __future__ import annotations

import base64
import io
import json
import os
import queue
import threading
import time
from dataclasses import dataclass
from typing import Callable

import requests
from dotenv import load_dotenv
from PIL import Image, ImageOps

load_dotenv()

URL_API = "https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"
TIEMPO_ESPERA_S = 20
LADO_MAXIMO = 512  # se reduce la imagen para bajar la latencia

PROMPT_RECONOCIMIENTO = (
    "Eres el módulo de reconocimiento de bocetos de una aplicación de dibujo tipo Paint. "
    "La imagen es un dibujo hecho a mano alzada con el mouse, por lo que es simple e "
    "imperfecto. Identifica qué objeto, animal, lugar o figura representa. Responde en "
    "español, con el nombre más simple y común (por ejemplo 'casa', 'sol', 'gato'). "
    "La confianza va de 0 a 1. La sugerencia es una idea corta para mejorar o completar "
    "el dibujo."
)

ESQUEMA_RESPUESTA = {
    "type": "OBJECT",
    "properties": {
        "objeto": {"type": "STRING"},
        "categoria": {"type": "STRING", "enum": ["animal", "planta", "objeto", "vehiculo", "lugar",
                                                  "persona", "alimento", "naturaleza", "figura", "otro"]},
        "confianza": {"type": "NUMBER"},
        "descripcion": {"type": "STRING"},
        "sugerencia": {"type": "STRING"},
    },
    "required": ["objeto", "categoria", "confianza", "descripcion", "sugerencia"],
}


@dataclass
class ResultadoIA:
    objeto: str = ""
    categoria: str = ""
    confianza: float = 0.0
    descripcion: str = ""
    sugerencia: str = ""
    latencia_ms: float = 0.0
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


def preparar_imagen(imagen: Image.Image, margen: int = 20) -> Image.Image | None:
    """Recorta el área dibujada (sin el fondo blanco) y la reduce a LADO_MAXIMO px."""
    gris = ImageOps.invert(imagen.convert("L"))
    caja = gris.point(lambda v: 255 if v > 15 else 0).getbbox()
    if caja is None:
        return None  # lienzo vacío
    x1, y1, x2, y2 = caja
    recorte = imagen.crop((max(0, x1 - margen), max(0, y1 - margen),
                           min(imagen.width, x2 + margen), min(imagen.height, y2 + margen)))
    recorte.thumbnail((LADO_MAXIMO, LADO_MAXIMO))
    return recorte


class ReconocedorBocetos:
    def __init__(self, api_key: str | None = None, modelo: str | None = None):
        # "is None" y no "or": una clave vacía explícita no debe tomar la del .env
        self.api_key = os.getenv("GEMINI_API_KEY", "") if api_key is None else api_key
        self.modelo = modelo or os.getenv("GEMINI_MODELO", "gemini-3.5-flash-lite")
        self._cola: queue.Queue = queue.Queue()

    @property
    def configurado(self) -> bool:
        return bool(self.api_key) and "pega_tu_clave" not in self.api_key

    # ------------------------------------------------------------ síncrono
    def reconocer(self, imagen: Image.Image) -> ResultadoIA:
        inicio = time.perf_counter()

        def fallo(msg: str) -> ResultadoIA:
            return ResultadoIA(error=msg, latencia_ms=(time.perf_counter() - inicio) * 1000)

        if not self.configurado:
            return fallo("Falta GEMINI_API_KEY en el archivo .env")
        recorte = preparar_imagen(imagen)
        if recorte is None:
            return fallo("El lienzo está vacío: dibuja algo primero")

        buffer = io.BytesIO()
        recorte.save(buffer, "PNG")
        cuerpo = {
            "contents": [{"parts": [
                {"text": PROMPT_RECONOCIMIENTO},
                {"inline_data": {"mime_type": "image/png",
                                 "data": base64.b64encode(buffer.getvalue()).decode()}},
            ]}],
            "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json",
                                 "responseSchema": ESQUEMA_RESPUESTA},
        }
        try:
            resp = requests.post(URL_API.format(modelo=self.modelo), json=cuerpo,
                                 headers={"x-goog-api-key": self.api_key}, timeout=TIEMPO_ESPERA_S)
        except requests.Timeout:
            return fallo(f"Tiempo de espera agotado ({TIEMPO_ESPERA_S} s)")
        except requests.RequestException as e:
            return fallo(f"Sin conexión con Gemini: {e.__class__.__name__}")

        if resp.status_code != 200:
            try:
                detalle = resp.json()["error"]["message"]
            except (ValueError, KeyError):
                detalle = resp.text[:150]
            return fallo(f"Error HTTP {resp.status_code}: {detalle}")

        try:
            texto = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
            datos = json.loads(texto)
            return ResultadoIA(
                objeto=str(datos["objeto"]).strip(),
                categoria=str(datos["categoria"]),
                confianza=max(0.0, min(1.0, float(datos["confianza"]))),
                descripcion=str(datos["descripcion"]),
                sugerencia=str(datos["sugerencia"]),
                latencia_ms=(time.perf_counter() - inicio) * 1000,
            )
        except (KeyError, IndexError, ValueError, TypeError) as e:
            return fallo(f"Respuesta inválida de la IA ({e.__class__.__name__})")

    # ----------------------------------------------------------- asíncrono
    def reconocer_async(self, imagen: Image.Image, callback: Callable[[ResultadoIA], None]) -> None:
        """Lanza el reconocimiento en un hilo; `callback` se ejecuta luego en el hilo de Tk."""
        copia = imagen.copy()  # el usuario puede seguir dibujando mientras tanto
        hilo = threading.Thread(target=lambda: self._cola.put((callback, self.reconocer(copia))),
                                daemon=True, name="hilo-gemini")
        hilo.start()

    def revisar_cola(self) -> None:
        """Llamado periódicamente con root.after(): entrega resultados al hilo de la interfaz."""
        while True:
            try:
                callback, resultado = self._cola.get_nowait()
            except queue.Empty:
                return
            callback(resultado)
