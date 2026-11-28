"""
Genera el informe técnico (HTML → PDF) completando la plantilla con los datos
reales de las carpetas analisis/ y pruebas/. Ejecuta además las pruebas unitarias.

Uso (desde la raíz):  python informe/generar_informe.py [url_del_repositorio]
"""
import csv
import html
import io
import json
import re
import statistics
import subprocess
import sys
import unittest
from pathlib import Path

import PIL

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "analisis"))
from analizar_cabeceras import analizar_bmp, analizar_png, volcado_hex  # noqa: E402

AN, PR, INF = RAIZ / "analisis", RAIZ / "pruebas", RAIZ / "informe"
REPO = sys.argv[1] if len(sys.argv) > 1 else "https://github.com/luiscondori1/paint-ia-unamad"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PDF = INF / "Informe_Practica07_CondoriPaucar_LuisHernan.pdf"
e = html.escape


def leer_csv(ruta):
    with open(ruta, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=";"))


def extracto_arbol(max_lineas=62):
    lineas = (AN / "arbol_ui_paint.txt").read_text(encoding="utf-8-sig").splitlines()
    cuerpo = lineas[lineas.index(next(l for l in lineas if l.startswith("==="))) + 1:]
    salida, i = [], 0
    while i < len(cuerpo):
        l = cuerpo[i]
        if "[Image]" in l:
            i += 1
            continue
        if "[ListItem]" in l:
            sangria = len(l) - len(l.lstrip())
            grupo = []
            while i < len(cuerpo) and (len(cuerpo[i]) - len(cuerpo[i].lstrip()) > sangria or
                                        ("[ListItem]" in cuerpo[i] and len(cuerpo[i]) - len(cuerpo[i].lstrip()) == sangria)):
                if "[ListItem]" in cuerpo[i] and len(cuerpo[i]) - len(cuerpo[i].lstrip()) == sangria:
                    grupo.append(cuerpo[i])
                i += 1
            salida += grupo[:4]
            if len(grupo) > 4:
                salida.append(" " * sangria + f"… ({len(grupo) - 4} elementos ListItem más)")
            continue
        salida.append(l)
        i += 1
    salida = [re.sub(r"  id=(?=\s|$)", "", l).rstrip() for l in salida]
    if len(salida) > max_lineas:
        salida = salida[:max_lineas] + ["  … (ver analisis/arbol_ui_paint.txt)"]
    return e("\n".join(salida))


def tabla_png(datos):
    filas = ["<tr><th>Chunk</th><th>Offset</th><th>Tamaño</th><th>CRC</th><th>Contenido decodificado</th></tr>"]
    for l in analizar_png(datos)[1:]:
        m = re.match(r"Chunk (\S+)\s+offset=(\S+)\s+tamaño=\s*(\d+) B\s+CRC (\S+)\s*(.*)", l)
        if m:
            det = m.group(5)
            det = det if len(det) < 70 else det[:24] + " … (metadatos XMP de WIC)"
            filas.append(f"<tr><td><b>{m.group(1)}</b></td><td>{m.group(2)}</td><td>{m.group(3)} B</td>"
                         f"<td>{m.group(4)}</td><td>{e(det)}</td></tr>")
    return "\n".join(filas)


def tabla_bmp(datos):
    filas = ["<tr><th style='width:34%'>Campo</th><th>Valor decodificado</th></tr>"]
    for l in analizar_bmp(datos):
        k, _, v = l.partition(":")
        filas.append(f"<tr><td>{e(k)}</td><td>{e(v.strip())}</td></tr>")
    return "\n".join(filas)


def contar_lineas(p):
    return len(p.read_text(encoding="utf-8").splitlines())


def pruebas_unitarias():
    suite = unittest.defaultTestLoader.loadTestsFromName("pruebas.prueba_logica")
    r = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    return r.testsRun - len(r.failures) - len(r.errors), r.testsRun


def estructura():
    excluir = {".env", "__pycache__", ".git", "informe.html"}
    lineas = ["paint-ia-unamad/"]

    def rec(d, pref):
        hijos = sorted([h for h in d.iterdir() if h.name not in excluir and h.suffix != ".pyc"],
                       key=lambda h: (h.is_file(), h.name.lower()))
        for n, h in enumerate(hijos):
            ult = n == len(hijos) - 1
            lineas.append(f"{pref}{'└── ' if ult else '├── '}{h.name}{'/' if h.is_dir() else ''}")
            if h.is_dir() and h.name not in ("img", "salidas"):
                rec(h, pref + ("    " if ult else "│   "))
    rec(RAIZ, "")
    return e("\n".join(lineas))


def main():
    v = {"FECHA": "27 de noviembre de 2026", "REPO": e(REPO)}

    arbol = (AN / "arbol_ui_paint.txt").read_text(encoding="utf-8-sig")
    v["UI_TOTAL"] = re.search(r"Total de elementos: (\d+)", arbol).group(1)
    v["ARBOL_UI"] = extracto_arbol()
    ctrl = [(r["TIPO DE CONTROL"], r["CANTIDAD"]) for r in leer_csv(AN / "resumen_controles_paint.csv")]
    ctrl += [("", "")] * (-len(ctrl) % 3)
    tercio = len(ctrl) // 3
    v["TABLA_CONTROLES"] = "\n".join("<tr>" + "".join(f"<td>{a}</td><td>{b}</td>" for a, b in
                                      (ctrl[i], ctrl[i + tercio], ctrl[i + 2 * tercio])) + "</tr>" for i in range(tercio))
    v["DLL_PAINT"] = re.search(r"total: (\d+)", (AN / "dlls_paint.txt").read_text(encoding="utf-8-sig")).group(1)
    v["MEM_PAINT_INI"] = (AN / "memoria_paint.txt").read_text(encoding="utf-8-sig").strip().split(";")[1]

    png_p, bmp_p = (AN / "paint_10x10.png").read_bytes(), (AN / "paint_10x10.bmp").read_bytes()
    png_r, bmp_r = (AN / "replica_10x10.png").read_bytes(), (AN / "replica_10x10.bmp").read_bytes()
    v.update(PNG_PAINT_BYTES=len(png_p), BMP_PAINT_BYTES=len(bmp_p), PNG_REPLICA_BYTES=len(png_r),
             HEX_PNG_PAINT=e(volcado_hex(png_p, 112)), HEX_BMP_PAINT=e(volcado_hex(bmp_p, 96)),
             CHUNKS_PNG_PAINT=tabla_png(png_p), CAMPOS_BMP_PAINT=tabla_bmp(bmp_p),
             PNG_AHORRO=round((1 - len(png_r) / len(png_p)) * 100))
    v["BMP_IDENTICO"] = (f"Idénticos byte a byte ({len(bmp_r)} de {len(bmp_p)} bytes iguales)" if bmp_p == bmp_r
                         else "Diferentes")

    modulos = [("main.py", "Punto de entrada; activa la nitidez en pantallas con escalado (DPI)."),
               ("paint_ia/interfaz.py", "Interfaz Tkinter: menús, cinta, Canvas, panel IA, eventos (Prompt 1)."),
               ("paint_ia/lienzo.py", "Clase Documento: dibujo, historial, transformaciones y E/S compatible con Paint (Prompt 2)."),
               ("paint_ia/modulo_ia.py", "Reconocimiento de bocetos con Gemini, asíncrono con threading y queue (Prompt 3)."),
               ("pruebas/prueba_logica.py", "16 pruebas unitarias de la lógica, los archivos y la IA."),
               ("analisis/*.ps1, *.py", "Scripts de ingeniería inversa: árbol UIA, guardado con Paint, cabeceras y capturas.")]
    filas = []
    for ruta, desc in modulos:
        if ruta.startswith("analisis"):
            lineas = sum(contar_lineas(p) for p in list(AN.glob("*.ps1")) + list(AN.glob("*.py")))
        else:
            lineas = contar_lineas(RAIZ / ruta)
        filas.append(f"<tr><td><code>{ruta}</code></td><td>{lineas}</td><td>{desc}</td></tr>")
    v["TABLA_MODULOS"] = "\n".join(filas)
    v["LOC_APP"] = contar_lineas(RAIZ / "main.py") + sum(contar_lineas(p) for p in (RAIZ / "paint_ia").glob("*.py"))

    v["PY_VER"] = sys.version.split()[0]
    v["PIL_VER"] = PIL.__version__
    ok, total = pruebas_unitarias()
    v.update(UNIT_OK=ok, UNIT_TOTAL=total)

    compat = leer_csv(PR / "resultados_compatibilidad.csv")
    v["COMPAT_OK"] = sum(r["ABRE_EN_PAINT"] == "SI" for r in compat)
    v["COMPAT_TOTAL"] = len(compat)
    v["TABLA_COMPAT"] = "\n".join(
        f"<tr><td><code>{r['ARCHIVO']}</code></td><td>{r['FORMATO']}</td><td>{int(r['TAMANO_BYTES']):,} B</td>"
        f"<td class='{'ok' if r['ABRE_EN_PAINT'] == 'SI' else 'no'}'>{'Sí' if r['ABRE_EN_PAINT'] == 'SI' else 'No'}</td>"
        f"<td>{r['DIALOGOS_DE_ERROR']}</td></tr>".replace(",", " ") for r in compat)

    rend = leer_csv(PR / "resultados_rendimiento.csv")
    fil = {p: [r for r in rend if r["PROGRAMA"] == p] for p in ("MS Paint", "Paint IA")}
    v["TABLA_RENDIMIENTO"] = "\n".join(
        f"<tr><td>{r['PROGRAMA']}</td><td>{r['CORRIDA']}</td><td>{r['ARRANQUE_MS']}</td><td>{r['MEMORIA_MB']}</td>"
        f"<td>{r['DLL_CARGADAS']}</td></tr>" for r in rend)
    mem_p = statistics.mean(float(r["MEMORIA_MB"]) for r in fil["MS Paint"])
    mem_r = statistics.mean(float(r["MEMORIA_MB"]) for r in fil["Paint IA"])
    v.update(MEM_PAINT=f"{mem_p:.1f}", MEM_REPLICA=f"{mem_r:.1f}", MEM_RATIO=f"{mem_p / mem_r:.1f}",
             DLL_REPLICA=fil["Paint IA"][0]["DLL_CARGADAS"],
             ARR_PAINT=round(statistics.mean(int(r["ARRANQUE_MS"]) for r in fil["MS Paint"])),
             ARR_REPLICA=round(statistics.median(int(r["ARRANQUE_MS"]) for r in fil["Paint IA"])),
             ARR_FRIO=max(int(r["ARRANQUE_MS"]) for r in fil["Paint IA"]))
    v["TABLA_RENDIMIENTO"] += (f"<tr><td colspan='2'><b>Media MS Paint</b></td><td><b>{v['ARR_PAINT']}</b></td>"
                               f"<td><b>{mem_p:.1f}</b></td><td><b>{v['DLL_PAINT']}</b></td></tr>"
                               f"<tr><td colspan='2'><b>Media Paint IA</b></td><td><b>{round(statistics.mean(int(r['ARRANQUE_MS']) for r in fil['Paint IA']))}</b></td>"
                               f"<td><b>{mem_r:.1f}</b></td><td><b>{v['DLL_REPLICA']}</b></td></tr>")

    ia = json.loads((PR / "resultados_ia.json").read_text(encoding="utf-8"))
    s = ia["resumen"]
    v.update(MODELO=s["modelo"], IA_ACIERTOS=s["aciertos"], IA_CASOS=s["casos"],
             IA_PREC=f"{s['precision']:.0%}".replace("%", " %"), IA_CONF=f"{s['confianza_media']:.2f}",
             IA_LAT=f"{s['latencia_media_ms'] / 1000:.1f}", IA_LAT_MS=s["latencia_media_ms"],
             IA_MED=s["latencia_mediana_ms"], IA_MIN=s["latencia_min_ms"], IA_MAX=s["latencia_max_ms"])
    v["TABLA_IA"] = "\n".join(
        f"<tr><td>{e(d['esperado'])}</td><td>{e(d['respuesta'] or d['error'] or '')}</td><td>{e(d['categoria'])}</td>"
        f"<td>{d['confianza']:.2f}</td><td>{d['latencia_ms']}</td>"
        f"<td class='{'ok' if d['acierto'] else 'no'}'>{'Acierto' if d['acierto'] else 'Fallo'}</td></tr>"
        for d in ia["detalle"])
    v["ESTRUCTURA"] = estructura()

    texto = (INF / "plantilla.html").read_text(encoding="utf-8")
    for k, val in v.items():
        texto = texto.replace("{{" + k + "}}", str(val))
    faltan = re.findall(r"\{\{(\w+)\}\}", texto)
    if faltan:
        raise SystemExit(f"Marcadores sin completar: {faltan}")
    salida_html = INF / "informe.html"
    salida_html.write_text(texto, encoding="utf-8")

    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={PDF}", salida_html.as_uri()], check=True, timeout=120,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"Pruebas unitarias: {ok}/{total} | PDF: {PDF} ({PDF.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
