# Registro de Ingeniería de Prompts (Fase 3)

**Proyecto:** Paint IA, réplica funcional de MS Paint con reconocimiento de bocetos
**Estudiante:** Luis Hernán Condori Paucar (22121004)
**LLM utilizado para la síntesis de código:** Claude (Anthropic), vía Claude Code
**LLM utilizado dentro de la aplicación (inferencia):** Google Gemini (`gemini-3.5-flash-lite`)

La síntesis se hizo con **descomposición modular en tres iteraciones**. Cada prompt se
redactó solo con los hallazgos de las Fases 1 y 2 (observación de caja negra y análisis
de archivos). No se usó ni se descompiló código de Microsoft.

---

## 0. Especificación base (contexto común a los tres prompts)

> **Hallazgos de la Fase 1 (árbol UI Automation de MS Paint 11.2609):**
> - Barra de menús con 3 menús: `Archivo`, `Editar`, `Ver`. Botones rápidos: Guardar (Ctrl+S), Deshacer (Ctrl+Z), Rehacer (Ctrl+Y).
> - Cinta de herramientas agrupada en: **Selección**, **Imagen** (Recortar, Girar, Voltear, Cambiar tamaño), **Herramientas** (Lápiz, Relleno, Texto, Borrador, Selector de colores, Lupa), **Pinceles**, **Formas** (23 formas: Línea, Curva, Elipse, Rectángulo, Triángulo, etc.), **Colores** (Color 1 / Color 2 + paleta de 20 colores + Editar colores).
> - Barra de estado inferior: tamaño del lienzo en píxeles y zoom.
> - Control deslizante de **Tamaño** (grosor del trazo).
>
> **Hallazgos de la Fase 2 (archivos de 10×10 px guardados por Paint):**
> - PNG: color tipo 6 (RGBA, 8 bits), chunks `sRGB`, `gAMA`, `pHYs` = 3779 px/m (96 ppp), `iTXt` con metadatos XMP.
> - BMP: cabecera `BITMAPINFOHEADER` de 40 B, 24 bits por píxel, sin compresión (BI_RGB), filas de abajo hacia arriba con relleno a múltiplo de 4 bytes, 96 ppp.
> - El color rojo de la paleta es `#ED1C24` (en BMP aparece como `24 1C ED`, orden BGR).

---

## Prompt 1: Interfaz (GUI)

```text
Actúa como desarrollador senior de Python con Tkinter. Genera el módulo
`paint_ia/interfaz.py` de una aplicación de dibujo llamada "Paint IA" que replique
la disposición ergonómica observada en MS Paint de Windows 11:

1. Ventana principal con barra de menús: Archivo (Nuevo Ctrl+N, Abrir Ctrl+O,
   Guardar Ctrl+S, Guardar como F12, Salir), Editar (Deshacer Ctrl+Z, Rehacer Ctrl+Y,
   Limpiar lienzo), Imagen (Girar 90°/180°, Voltear horizontal/vertical) e IA
   (Reconocer dibujo Ctrl+I).
2. Debajo, una "cinta" horizontal dividida en grupos con su etiqueta inferior, en
   este orden: Herramientas (Lápiz, Pincel, Borrador, Relleno, Selector de colores,
   Texto), Formas (Línea, Rectángulo, Elipse, Triángulo), Tamaño (Scale de 1 a 40),
   Colores (dos muestras "Color 1" y "Color 2", paleta de 20 colores con los mismos
   valores hexadecimales de Paint y botón "Editar colores") e IA (botón grande
   "Reconocer dibujo").
3. En el centro, un Canvas con barras de desplazamiento que muestra el lienzo
   blanco de 800x500 px sobre un fondo gris.
4. A la derecha, un panel "Asistente IA" que muestra el último resultado.
5. Barra de estado inferior con: posición del cursor (x, y), tamaño del lienzo
   y estado de la IA.
6. Clic izquierdo dibuja con Color 1 y clic derecho con Color 2 (como Paint).

No implementes todavía la lógica de dibujo ni la IA: deja métodos stub que la
llamen. Usa nombres en español, docstrings y la herramienta activa resaltada.
```

**Resultado:** esqueleto de la clase `AplicacionPaint` con la cinta, los menús y la barra de estado.

---

## Prompt 2: Lógica core (eventos, edición y archivos)

```text
Ahora genera el módulo `paint_ia/lienzo.py` con la lógica de negocio, separada de
la interfaz, y conéctalo a `interfaz.py`:

1. Clase `Documento` que mantenga el dibujo como una imagen Pillow RGB (fuente de
   verdad) para que lo guardado sea idéntico a lo que se ve.
2. Operaciones: trazo a mano alzada (lápiz y pincel con extremos redondeados),
   borrador (pinta con el Color 2), línea, rectángulo, elipse, triángulo, relleno
   por inundación (flood fill), selector de color (cuentagotas) y texto.
3. Historial de Deshacer/Rehacer con un máximo de 30 estados.
4. Imagen: girar 90°/180° y voltear horizontal/vertical.
5. Archivos compatibles con Paint, según el análisis de cabeceras:
   - Abrir PNG, BMP, JPG y GIF (convertir a RGB).
   - Guardar PNG (RGB, 8 bits, con pHYs = 96 ppp), BMP de 24 bits sin compresión
     a 96 ppp y JPG de calidad 95.
   - Controlar cambios sin guardar y preguntar antes de cerrar o abrir otro archivo.
6. En la interfaz: vista previa de las formas mientras se arrastra el mouse
   (elementos temporales del Canvas) y confirmación sobre la imagen al soltar.
Maneja las excepciones de E/S con mensajes claros al usuario.
```

**Resultado:** clase `Documento` y los manejadores de mouse y teclado de la interfaz.

---

## Prompt 3: Módulo de IA (acoplamiento asíncrono)

```text
Genera el módulo `paint_ia/modulo_ia.py` que añada RECONOCIMIENTO DE BOCETOS A MANO
ALZADA usando la API REST de Google Gemini (modelo configurable en .env,
GEMINI_API_KEY y GEMINI_MODELO, cargados con python-dotenv):

1. Clase `ReconocedorBocetos` con el método `reconocer(imagen_pil) -> ResultadoIA`:
   - Recortar el área dibujada (bounding box sin el fondo blanco) con un margen y
     redimensionarla a un máximo de 512 px para reducir la latencia.
   - Enviar la imagen en PNG base64 con un prompt en español y salida estructurada
     JSON (responseMimeType + responseSchema) con los campos: objeto, categoria,
     confianza (0 a 1), descripcion y sugerencia.
   - Medir la latencia en milisegundos.
   - Manejar errores: sin clave, lienzo vacío, tiempo de espera (20 s), errores
     HTTP y JSON inválido, devolviendo un ResultadoIA con el campo `error`.
2. Acoplamiento sin bloquear la interfaz: método `reconocer_async(imagen, callback)`
   que ejecute la petición en un `threading.Thread` (daemon) y entregue el
   resultado a la interfaz mediante una `queue.Queue` revisada con `root.after()`,
   porque Tkinter no es seguro entre hilos.
3. En la interfaz: deshabilitar el botón mientras se procesa, mostrar "Analizando…"
   en la barra de estado y mostrar el resultado y la latencia en el panel IA.
```

**Resultado:** módulo `modulo_ia.py` y su integración en el panel "Asistente IA".

---

## Depuración de errores generados por el modelo

Problemas reales detectados durante la integración y las pruebas de la Fase 4:

| # | Error en el código generado | Cómo se detectó | Corrección aplicada |
|---|---|---|---|
| 1 | El PNG/BMP se guardaba con 3780 px/m y Paint usa **3779 px/m**. Pillow redondea 96 ppp (96 / 0.0254 = 3779,5) hacia arriba y Paint trunca. | Prueba unitaria `test_bmp_igual_que_paint`, contrastada con el hallazgo de la Fase 2 | `DPI_PAINT = 3779 × 0.0254`. El BMP quedó idéntico byte a byte al de Paint |
| 2 | `api_key or os.getenv(...)`: una clave vacía pasada a propósito se reemplazaba por la del `.env` y la prueba de "sin clave" llamaba a la API real | Prueba unitaria `test_sin_clave` (TypeError: `error` era `None`) | Se cambió a `os.getenv(...) if api_key is None else api_key` |
| 3 | La barra de estado se empaquetaba con `before=self.winfo_children()[1]` (índice frágil que depende del orden de creación de los widgets) | Revisión del código antes de ejecutarlo | Se guarda una referencia explícita `self._cuerpo` y se usa `before=self._cuerpo` |
| 4 | `Image.getdata()` está obsoleto en Pillow 13 (se eliminará en Pillow 14) | Aviso `DeprecationWarning` en las pruebas | Las comparaciones de imágenes usan `tobytes()` |
| 5 | En el script de medición en PowerShell, el parámetro se llamaba `$args`, que es una **variable automática reservada**, y llegaba vacío | El script devolvía 30 000 ms y 0 MB en todas las corridas | Se renombró a `$argumentos` y se busca el proceso de Python por su PID |
| 6 | La fuente por defecto de Pillow no dibuja tildes ("árbol" salía como "ťrbol") en las miniaturas de prueba | Inspección visual de `bocetos_prueba.png` | Se usa `ImageFont.truetype("arial.ttf")` |

**Lección aprendida:** el código generado por el LLM funcionó en su mayor parte al primer
intento, pero los detalles de **interoperabilidad** (resolución exacta, formato de cabecera)
solo se pudieron validar contrastándolos con la evidencia de ingeniería inversa de la
Fase 2. Sin ese análisis previo, el error 1 habría pasado desapercibido.
