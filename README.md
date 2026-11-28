# Paint IA: réplica de MS Paint con reconocimiento de bocetos

**Práctica N.º 07: Ingeniería inversa funcional y reconstrucción asistida por IA de software de escritorio**
Universidad Nacional Amazónica de Madre de Dios · Ingeniería de Sistemas e Informática · Inteligencia Artificial
Estudiante: **Luis Hernán Condori Paucar** (22121004) · Docente: Alatrista Aguilar, Miguel Ángel

Réplica funcional de MS Paint (Windows 11) en Python, construida a partir de **ingeniería inversa de caja
negra y caja gris** (árbol UI Automation, DLL cargadas y análisis hexadecimal de archivos). Agrega una
capacidad que el original no tiene: **reconocimiento de dibujos a mano alzada con Google Gemini**,
ejecutado de forma asíncrona para no congelar la interfaz.

![Paint IA](informe/img/app_ia_resultado.png)

## Funciones

| Categoría | Incluido |
|---|---|
| Herramientas | Lápiz, pincel, borrador, relleno, selector de colores, texto |
| Formas | Línea, rectángulo, elipse y triángulo (con relleno opcional) |
| Color | Color 1 / Color 2 (clic izquierdo / derecho), paleta de 20 colores idéntica a Paint, editor de colores |
| Edición | Deshacer / Rehacer (30 niveles), girar, voltear, limpiar |
| Archivos | Abrir PNG/BMP/JPG/GIF · Guardar PNG, BMP de 24 bits (idéntico byte a byte al de Paint) y JPG |
| **IA** | **Reconocer dibujo** (Ctrl+I): objeto, categoría, confianza, descripción y sugerencia |

## Instalación y uso

```bash
pip install -r requirements.txt
copy .env.example .env        # y pega tu clave de https://aistudio.google.com/apikey
python main.py
```

## Pruebas

```bash
python -m unittest pruebas.prueba_logica -v     # 16 pruebas unitarias
python -m pruebas.prueba_ia                     # precisión y latencia de la IA (12 bocetos)
python -m pruebas.demo_capturas                 # prueba de la interfaz con eventos de mouse simulados
powershell -ExecutionPolicy Bypass -File pruebas\prueba_compatibilidad.ps1   # abre los archivos en MS Paint
powershell -ExecutionPolicy Bypass -File pruebas\medir_rendimiento.ps1       # arranque y memoria
```

| Resultado | Valor |
|---|---|
| Pruebas unitarias | 16/16 |
| Archivos de la réplica abiertos en MS Paint | 3/3 (PNG, BMP, JPG) |
| Precisión de la IA | 100 % (12/12 bocetos) · latencia media ≈ 2.2 s |
| Memoria (media) | MS Paint 156.7 MB · Paint IA 53.3 MB |

## Estructura

```
paint_ia/      interfaz.py (Prompt 1) · lienzo.py (Prompt 2) · modulo_ia.py (Prompt 3)
analisis/      ingeniería inversa: árbol UIA, DLL, cabeceras PNG/BMP, scripts
pruebas/       pruebas unitarias, de IA, de compatibilidad y de rendimiento
docs/          prompts.md: registro de los 3 prompts y depuración de errores
informe/       informe técnico en PDF, plantilla y generador
```

## Ética

La reconstrucción se basó solo en el comportamiento observable de MS Paint y en estándares abiertos
(PNG, BMP). No se descompiló ni se copió código o recursos gráficos de Microsoft. Proyecto con fines
académicos.
