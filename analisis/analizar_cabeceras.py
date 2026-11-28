"""
Fase 2 - Análisis de estructuras de datos (equivalente a inspeccionar con HxD).
Muestra el volcado hexadecimal y decodifica las cabeceras de archivos PNG y BMP.

Uso:  python analizar_cabeceras.py archivo1.png archivo2.bmp ...
"""
import struct
import sys
import zlib
from pathlib import Path


def volcado_hex(datos: bytes, limite: int = 128) -> str:
    """Volcado estilo HxD: desplazamiento | 16 bytes en hex | texto ASCII."""
    lineas = ["Offset(h)  00 01 02 03 04 05 06 07 08 09 0A 0B 0C 0D 0E 0F  Texto"]
    for i in range(0, min(len(datos), limite), 16):
        trozo = datos[i:i + 16]
        hexa = " ".join(f"{b:02X}" for b in trozo).ljust(47)
        texto = "".join(chr(b) if 32 <= b < 127 else "." for b in trozo)
        lineas.append(f"{i:08X}   {hexa}  {texto}")
    if len(datos) > limite:
        lineas.append(f"... ({len(datos) - limite} bytes más)")
    return "\n".join(lineas)


def analizar_png(datos: bytes) -> list[str]:
    out = [f"Firma: {datos[:8].hex(' ').upper()}  (89 50 4E 47 0D 0A 1A 0A = PNG válido)"]
    pos = 8
    while pos < len(datos):
        largo, tipo = struct.unpack(">I4s", datos[pos:pos + 8])
        cuerpo = datos[pos + 8:pos + 8 + largo]
        crc_ok = zlib.crc32(tipo + cuerpo) == struct.unpack(">I", datos[pos + 8 + largo:pos + 12 + largo])[0]
        detalle = ""
        t = tipo.decode("latin-1")
        if t == "IHDR":
            w, h, bits, color, comp, filt, inter = struct.unpack(">IIBBBBB", cuerpo)
            tipos = {0: "escala de grises", 2: "RGB", 3: "paleta", 4: "gris+alfa", 6: "RGBA"}
            detalle = f"ancho={w} alto={h} bits={bits} color={color} ({tipos.get(color, '?')}) entrelazado={inter}"
        elif t == "sRGB":
            detalle = f"intención de render={cuerpo[0]}"
        elif t == "gAMA":
            detalle = f"gamma={struct.unpack('>I', cuerpo)[0] / 100000}"
        elif t == "pHYs":
            x, y, u = struct.unpack(">IIB", cuerpo)
            detalle = f"{x}x{y} px/{'metro' if u == 1 else 'unidad'} (≈{x * 0.0254:.0f} ppp)"
        elif t == "IDAT":
            crudo = zlib.decompress(cuerpo)
            detalle = f"datos comprimidos zlib: {largo} B -> {len(crudo)} B sin comprimir"
        elif t in ("tEXt", "iTXt"):
            detalle = cuerpo[:60].decode("latin-1", "replace")
        out.append(f"Chunk {t:4}  offset=0x{pos:04X}  tamaño={largo:5} B  CRC {'OK' if crc_ok else 'ERROR'}  {detalle}")
        pos += 12 + largo
    return out


def analizar_bmp(datos: bytes) -> list[str]:
    firma, tam, _, _, offset = struct.unpack("<2sIHHI", datos[:14])
    (dib, w, h, planos, bits, comp, img_tam, xppm, yppm, _, _) = struct.unpack("<IiiHHIIiiII", datos[14:54])
    fila = ((bits * w + 31) // 32) * 4
    return [
        f"Firma: {firma.decode()}  (42 4D = 'BM', mapa de bits de Windows)",
        f"Tamaño declarado del archivo: {tam} B  | Offset de los píxeles: 0x{offset:X} ({offset} B)",
        f"Cabecera DIB: {dib} B ({ {40: 'BITMAPINFOHEADER', 108: 'BITMAPV4HEADER', 124: 'BITMAPV5HEADER'}.get(dib, '?') })",
        f"Dimensiones: {w} x {abs(h)} px  ({'de abajo hacia arriba' if h > 0 else 'de arriba hacia abajo'})",
        f"Bits por píxel: {bits}  | Compresión: {comp} ({'BI_RGB, sin comprimir' if comp == 0 else 'otra'})",
        f"Bytes por fila: {fila} (con relleno a múltiplo de 4)  | Resolución: {xppm} px/m (≈{xppm * 0.0254:.0f} ppp)",
        f"Primer píxel (BGR): {datos[offset:offset + 3].hex(' ').upper()}",
    ]


def analizar(ruta: str) -> str:
    datos = Path(ruta).read_bytes()
    partes = [f"### {Path(ruta).name}  ({len(datos)} bytes)", volcado_hex(datos)]
    if datos.startswith(b"\x89PNG"):
        partes += analizar_png(datos)
    elif datos.startswith(b"BM"):
        partes += analizar_bmp(datos)
    return "\n".join(partes)


if __name__ == "__main__":
    print("\n\n".join(analizar(r) for r in sys.argv[1:]))
