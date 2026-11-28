"""
interfaz.py: Interfaz gráfica de Paint IA (Prompt 1), conectada a la lógica
(lienzo.py, Prompt 2) y al módulo de IA (modulo_ia.py, Prompt 3).

Disposición replicada de MS Paint (Windows 11), según el árbol UI Automation:
barra de menús → cinta con grupos (Herramientas, Formas, Tamaño, Colores, IA) →
lienzo central → barra de estado. Se añade un panel lateral "Asistente IA".
"""
from __future__ import annotations

import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, simpledialog, ttk

from PIL import ImageTk

from .lienzo import FORMATOS_ABRIR, FORMATOS_GUARDAR, Documento, hex_a_rgb, rgb_a_hex
from .modulo_ia import ReconocedorBocetos, ResultadoIA

# Paleta de 20 colores de MS Paint (nombres tomados del árbol UI de la Fase 1)
PALETA_PAINT = [
    ("Negro", "#000000"), ("Gris", "#7f7f7f"), ("Rojo oscuro", "#880015"), ("Rojo", "#ed1c24"),
    ("Naranja", "#ff7f27"), ("Amarillo", "#fff200"), ("Verde", "#22b14c"), ("Turquesa", "#00a2e8"),
    ("Añil", "#3f48cc"), ("Púrpura", "#a349a4"),
    ("Blanco", "#ffffff"), ("Gris claro", "#c3c3c3"), ("Marrón", "#b97a57"), ("Rosa", "#ffaec9"),
    ("Dorado", "#ffc90e"), ("Amarillo claro", "#efe4b0"), ("Lima", "#b5e61d"),
    ("Turquesa claro", "#99d9ea"), ("Gris azulado", "#7092be"), ("Lavanda", "#c8bfe7"),
]
HERRAMIENTAS = [("lapiz", "✏ Lápiz"), ("pincel", "🖌 Pincel"), ("borrador", "▭ Borrador"),
                ("relleno", "🪣 Relleno"), ("selector", "💧 Selector"), ("texto", "A Texto")]
FORMAS = [("linea", "╱ Línea"), ("rectangulo", "▭ Rectángulo"),
          ("elipse", "◯ Elipse"), ("triangulo", "△ Triángulo")]
MARGEN = 12
COLOR_FONDO = "#d8dde6"
COLOR_CINTA = "#f3f4f6"
COLOR_ACTIVO = "#cfe3ff"


class AplicacionPaint(tk.Tk):
    def __init__(self):
        super().__init__()
        self.geometry("1280x760")
        self.minsize(980, 600)
        self.doc = Documento()
        self.ia = ReconocedorBocetos()

        self.herramienta = "pincel"
        self.color1, self.color2 = (0, 0, 0), (255, 255, 255)
        self.grosor = tk.IntVar(value=4)
        self.rellenar_forma = tk.BooleanVar(value=False)
        self._inicio = None          # punto inicial del arrastre
        self._puntos = []            # puntos del trazo a mano alzada
        self._temporales = []        # elementos de vista previa en el Canvas
        self._color_trazo = self.color1
        self._ia_ocupada = False

        self._construir_menu()
        self._construir_cinta()
        self._construir_cuerpo()
        self._construir_barra_estado()
        self._atajos()
        self.protocol("WM_DELETE_WINDOW", self.salir)
        self.refrescar()
        self.after(100, self._ciclo_ia)

    # ================================================================ PROMPT 1: GUI
    def _construir_menu(self):
        barra = tk.Menu(self)
        m = tk.Menu(barra, tearoff=False)
        m.add_command(label="Nuevo", accelerator="Ctrl+N", command=self.nuevo)
        m.add_command(label="Abrir…", accelerator="Ctrl+O", command=self.abrir)
        m.add_command(label="Guardar", accelerator="Ctrl+S", command=self.guardar)
        m.add_command(label="Guardar como…", accelerator="F12", command=self.guardar_como)
        m.add_separator()
        m.add_command(label="Salir", command=self.salir)
        barra.add_cascade(label="Archivo", menu=m)

        e = tk.Menu(barra, tearoff=False)
        e.add_command(label="Deshacer", accelerator="Ctrl+Z", command=self.deshacer)
        e.add_command(label="Rehacer", accelerator="Ctrl+Y", command=self.rehacer)
        e.add_separator()
        e.add_command(label="Limpiar lienzo", command=self.limpiar)
        barra.add_cascade(label="Editar", menu=e)

        i = tk.Menu(barra, tearoff=False)
        i.add_command(label="Girar 90° a la derecha", command=lambda: self._transformar("girar", 90))
        i.add_command(label="Girar 90° a la izquierda", command=lambda: self._transformar("girar", 270))
        i.add_command(label="Girar 180°", command=lambda: self._transformar("girar", 180))
        i.add_command(label="Voltear horizontalmente", command=lambda: self._transformar("voltear", True))
        i.add_command(label="Voltear verticalmente", command=lambda: self._transformar("voltear", False))
        barra.add_cascade(label="Imagen", menu=i)

        a = tk.Menu(barra, tearoff=False)
        a.add_command(label="Reconocer dibujo", accelerator="Ctrl+I", command=self.reconocer_dibujo)
        barra.add_cascade(label="IA", menu=a)
        self.config(menu=barra)

    def _grupo(self, padre, titulo):
        marco = tk.Frame(padre, bg=COLOR_CINTA, padx=8)
        marco.pack(side="left", fill="y")
        cuerpo = tk.Frame(marco, bg=COLOR_CINTA)
        cuerpo.pack(side="top", expand=True)
        tk.Label(marco, text=titulo, bg=COLOR_CINTA, fg="#555", font=("Segoe UI", 8)).pack(side="bottom")
        ttk.Separator(padre, orient="vertical").pack(side="left", fill="y", pady=6)
        return cuerpo

    def _construir_cinta(self):
        cinta = tk.Frame(self, bg=COLOR_CINTA, height=96, bd=0)
        cinta.pack(side="top", fill="x")
        self.botones = {}

        g = self._grupo(cinta, "Herramientas")
        for n, (clave, texto) in enumerate(HERRAMIENTAS):
            b = tk.Button(g, text=texto, width=11, anchor="w", relief="flat", bg=COLOR_CINTA,
                          font=("Segoe UI", 9), command=lambda c=clave: self.seleccionar(c))
            b.grid(row=n % 3, column=n // 3, padx=1, pady=1)
            self.botones[clave] = b

        g = self._grupo(cinta, "Formas")
        for n, (clave, texto) in enumerate(FORMAS):
            b = tk.Button(g, text=texto, width=12, anchor="w", relief="flat", bg=COLOR_CINTA,
                          font=("Segoe UI", 9), command=lambda c=clave: self.seleccionar(c))
            b.grid(row=n % 2, column=n // 2, padx=1, pady=1)
            self.botones[clave] = b
        tk.Checkbutton(g, text="Relleno de forma (Color 2)", variable=self.rellenar_forma,
                       bg=COLOR_CINTA, font=("Segoe UI", 8)).grid(row=2, column=0, columnspan=2, sticky="w")

        g = self._grupo(cinta, "Tamaño")
        tk.Scale(g, from_=1, to=40, orient="horizontal", variable=self.grosor, length=110,
                 bg=COLOR_CINTA, highlightthickness=0).pack()

        g = self._grupo(cinta, "Colores")
        muestras = tk.Frame(g, bg=COLOR_CINTA)
        muestras.grid(row=0, column=0, rowspan=2, padx=(0, 8))
        self.muestra1 = tk.Label(muestras, width=4, height=2, relief="solid", bd=2)
        self.muestra1.grid(row=0, column=0, padx=2)
        self.muestra2 = tk.Label(muestras, width=4, height=2, relief="solid", bd=1)
        self.muestra2.grid(row=0, column=1, padx=2)
        tk.Label(muestras, text="Color 1", bg=COLOR_CINTA, font=("Segoe UI", 7)).grid(row=1, column=0)
        tk.Label(muestras, text="Color 2", bg=COLOR_CINTA, font=("Segoe UI", 7)).grid(row=1, column=1)
        paleta = tk.Frame(g, bg=COLOR_CINTA)
        paleta.grid(row=0, column=1, rowspan=2)
        for n, (nombre, hx) in enumerate(PALETA_PAINT):
            celda = tk.Label(paleta, bg=hx, width=2, height=1, relief="solid", bd=1, cursor="hand2")
            celda.grid(row=n // 10, column=n % 10, padx=1, pady=1)
            celda.bind("<Button-1>", lambda e, c=hx: self.fijar_color(1, hex_a_rgb(c)))
            celda.bind("<Button-3>", lambda e, c=hx: self.fijar_color(2, hex_a_rgb(c)))
        tk.Button(g, text="🎨\nEditar\ncolores", relief="flat", bg=COLOR_CINTA, font=("Segoe UI", 8),
                  command=self.editar_colores).grid(row=0, column=2, rowspan=2, padx=6)

        g = self._grupo(cinta, "Inteligencia Artificial")
        self.boton_ia = tk.Button(g, text="🤖  Reconocer\ndibujo (Ctrl+I)", font=("Segoe UI", 10, "bold"),
                                  bg="#2563eb", fg="white", activebackground="#1d4ed8",
                                  disabledforeground="#dbe4ff",
                                  relief="flat", padx=10, pady=6, command=self.reconocer_dibujo)
        self.boton_ia.pack()
        self._actualizar_muestras()
        self.seleccionar(self.herramienta)

    def _construir_cuerpo(self):
        cuerpo = self._cuerpo = tk.Frame(self, bg=COLOR_FONDO)
        cuerpo.pack(side="top", fill="both", expand=True)

        # Panel "Asistente IA" (funcionalidad nueva frente al Paint original)
        panel = tk.Frame(cuerpo, bg="white", width=280, bd=0, highlightthickness=1,
                         highlightbackground="#c9ced8")
        panel.pack(side="right", fill="y")
        panel.pack_propagate(False)
        tk.Label(panel, text="🤖 Asistente IA", bg="white", font=("Segoe UI", 12, "bold"),
                 fg="#1e3a8a").pack(anchor="w", padx=12, pady=(12, 0))
        tk.Label(panel, text=f"Reconocimiento de bocetos · {self.ia.modelo}", bg="white", fg="#666",
                 font=("Segoe UI", 8)).pack(anchor="w", padx=12)
        self.ia_objeto = tk.Label(panel, text="Dibuja algo y pulsa\n«Reconocer dibujo»", bg="white",
                                  font=("Segoe UI", 16, "bold"), fg="#111", justify="left")
        self.ia_objeto.pack(anchor="w", padx=12, pady=(14, 2))
        self.ia_categoria = tk.Label(panel, text="", bg="white", fg="#2563eb", font=("Segoe UI", 9, "bold"))
        self.ia_categoria.pack(anchor="w", padx=12)
        self.ia_barra = ttk.Progressbar(panel, maximum=100, length=250)
        self.ia_barra.pack(anchor="w", padx=12, pady=(8, 0))
        self.ia_confianza = tk.Label(panel, text="", bg="white", fg="#444", font=("Segoe UI", 8))
        self.ia_confianza.pack(anchor="w", padx=12)
        self.ia_detalle = tk.Label(panel, text="", bg="white", fg="#333", font=("Segoe UI", 9),
                                   wraplength=250, justify="left")
        self.ia_detalle.pack(anchor="w", padx=12, pady=(10, 0))
        tk.Label(panel, text="Historial", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=12, pady=(14, 0))
        self.ia_historial = tk.Listbox(panel, height=8, bd=0, highlightthickness=0, font=("Segoe UI", 9))
        self.ia_historial.pack(fill="x", padx=12)

        # Lienzo con barras de desplazamiento
        area = tk.Frame(cuerpo, bg=COLOR_FONDO)
        area.pack(side="left", fill="both", expand=True)
        self.canvas = tk.Canvas(area, bg=COLOR_FONDO, highlightthickness=0, cursor="crosshair")
        sy = ttk.Scrollbar(area, orient="vertical", command=self.canvas.yview)
        sx = ttk.Scrollbar(area, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        sy.pack(side="right", fill="y")
        sx.pack(side="bottom", fill="x")
        self.canvas.pack(side="left", fill="both", expand=True)
        self._item_imagen = self.canvas.create_image(MARGEN, MARGEN, anchor="nw")

        for boton in (1, 3):  # 1 = Color 1, 3 = Color 2 (clic derecho), como en Paint
            self.canvas.bind(f"<ButtonPress-{boton}>", lambda e, b=boton: self._presionar(e, b))
            self.canvas.bind(f"<B{boton}-Motion>", self._arrastrar)
            self.canvas.bind(f"<ButtonRelease-{boton}>", self._soltar)
        self.canvas.bind("<Motion>", self._mover)

    def _construir_barra_estado(self):
        barra = tk.Frame(self, bg=COLOR_CINTA, height=24)
        barra.pack(side="bottom", fill="x", before=self._cuerpo)
        self.estado_pos = tk.Label(barra, text="", bg=COLOR_CINTA, width=16, anchor="w", font=("Segoe UI", 9))
        self.estado_pos.pack(side="left", padx=8)
        self.estado_tam = tk.Label(barra, text="", bg=COLOR_CINTA, width=18, anchor="w", font=("Segoe UI", 9))
        self.estado_tam.pack(side="left")
        self.estado_ia = tk.Label(barra, text="IA lista" if self.ia.configurado else "IA sin clave (.env)",
                                  bg=COLOR_CINTA, anchor="e", font=("Segoe UI", 9))
        self.estado_ia.pack(side="right", padx=8)

    def _atajos(self):
        for sec, fn in [("<Control-n>", self.nuevo), ("<Control-o>", self.abrir), ("<Control-s>", self.guardar),
                        ("<F12>", self.guardar_como), ("<Control-z>", self.deshacer),
                        ("<Control-y>", self.rehacer), ("<Control-i>", self.reconocer_dibujo)]:
            self.bind_all(sec, lambda e, f=fn: f())

    # ============================================================ utilidades de GUI
    def refrescar(self):
        self._foto = ImageTk.PhotoImage(self.doc.imagen)
        self.canvas.itemconfigure(self._item_imagen, image=self._foto)
        w, h = self.doc.tamano
        self.canvas.configure(scrollregion=(0, 0, w + 2 * MARGEN, h + 2 * MARGEN))
        self.estado_tam.config(text=f"▢ {w} × {h} px")
        self.title(f"{self.doc.nombre}{' *' if self.doc.modificado else ''} - Paint IA")

    def seleccionar(self, herramienta):
        self.herramienta = herramienta
        for clave, b in self.botones.items():
            b.config(bg=COLOR_ACTIVO if clave == herramienta else COLOR_CINTA)

    def fijar_color(self, cual, rgb):
        if cual == 1:
            self.color1 = rgb
        else:
            self.color2 = rgb
        self._actualizar_muestras()

    def _actualizar_muestras(self):
        self.muestra1.config(bg=rgb_a_hex(self.color1))
        self.muestra2.config(bg=rgb_a_hex(self.color2))

    def editar_colores(self):
        elegido = colorchooser.askcolor(color=rgb_a_hex(self.color1), title="Editar colores")
        if elegido and elegido[0]:
            self.fijar_color(1, tuple(int(v) for v in elegido[0]))

    def _punto(self, evento):
        x = int(self.canvas.canvasx(evento.x)) - MARGEN
        y = int(self.canvas.canvasy(evento.y)) - MARGEN
        return x, y

    def _a_canvas(self, p):
        return p[0] + MARGEN, p[1] + MARGEN

    def _mover(self, evento):
        x, y = self._punto(evento)
        w, h = self.doc.tamano
        self.estado_pos.config(text=f"✛ {x}, {y} px" if 0 <= x < w and 0 <= y < h else "")

    # ======================================================= PROMPT 2: eventos y lógica
    def _grosor_real(self):
        g = self.grosor.get()
        return {"lapiz": max(1, g // 2), "pincel": g, "borrador": g * 3}.get(self.herramienta, g)

    def _presionar(self, evento, boton):
        p = self._punto(evento)
        color, otro = (self.color1, self.color2) if boton == 1 else (self.color2, self.color1)
        h = self.herramienta

        if h == "selector":
            c = self.doc.color_en(p)
            if c:
                self.fijar_color(1 if boton == 1 else 2, c)
            self.seleccionar(getattr(self, "_herramienta_previa", "pincel"))
            return
        if h == "relleno":
            self.doc.guardar_estado()
            if not self.doc.rellenar(p, color):
                self.doc.deshacer()
                self.doc._rehacer.clear()
            self.refrescar()
            return
        if h == "texto":
            contenido = simpledialog.askstring("Texto", "Escribe el texto:", parent=self)
            if contenido:
                self.doc.guardar_estado()
                self.doc.texto(p, contenido, color, self.grosor.get())
                self.refrescar()
            return

        self._herramienta_previa = h
        self._inicio = p
        self._puntos = [p]
        self._color_trazo = otro if h == "borrador" else color
        self._relleno_trazo = otro

    def _arrastrar(self, evento):
        if self._inicio is None:
            return
        p = self._punto(evento)
        h, g, col = self.herramienta, self._grosor_real(), rgb_a_hex(self._color_trazo)
        if h in ("lapiz", "pincel", "borrador"):
            a = self._a_canvas(self._puntos[-1])
            b = self._a_canvas(p)
            self._temporales.append(self.canvas.create_line(*a, *b, fill=col, width=g,
                                                            capstyle="round", smooth=True))
            self._puntos.append(p)
            return
        for item in self._temporales:
            self.canvas.delete(item)
        x1, y1 = self._a_canvas(self._inicio)
        x2, y2 = self._a_canvas(p)
        relleno = rgb_a_hex(self._relleno_trazo) if self.rellenar_forma.get() else ""
        if h == "linea":
            item = self.canvas.create_line(x1, y1, x2, y2, fill=col, width=g, capstyle="round")
        elif h == "rectangulo":
            item = self.canvas.create_rectangle(x1, y1, x2, y2, outline=col, width=g, fill=relleno)
        elif h == "elipse":
            item = self.canvas.create_oval(x1, y1, x2, y2, outline=col, width=g, fill=relleno)
        else:  # triángulo
            pts = [c for q in Documento.puntos_triangulo((x1, y1), (x2, y2)) for c in q]
            item = self.canvas.create_polygon(*pts, outline=col, width=g, fill=relleno)
        self._temporales = [item]
        self._fin = p

    def _soltar(self, _evento):
        if self._inicio is None:
            return
        h, g, color = self.herramienta, self._grosor_real(), self._color_trazo
        relleno = self._relleno_trazo if self.rellenar_forma.get() else None
        self.doc.guardar_estado()
        if h in ("lapiz", "pincel", "borrador"):
            self.doc.trazo(self._puntos, color, g)
        else:
            fin = getattr(self, "_fin", self._inicio)
            if h == "linea":
                self.doc.linea(self._inicio, fin, color, g)
            elif h == "rectangulo":
                self.doc.rectangulo(self._inicio, fin, color, g, relleno)
            elif h == "elipse":
                self.doc.elipse(self._inicio, fin, color, g, relleno)
            elif h == "triangulo":
                self.doc.triangulo(self._inicio, fin, color, g, relleno)
        for item in self._temporales:
            self.canvas.delete(item)
        self._temporales, self._inicio, self._fin = [], None, None
        self.refrescar()

    def deshacer(self):
        if self.doc.deshacer():
            self.refrescar()

    def rehacer(self):
        if self.doc.rehacer():
            self.refrescar()

    def limpiar(self):
        self.doc.guardar_estado()
        self.doc.limpiar()
        self.refrescar()

    def _transformar(self, tipo, valor):
        self.doc.guardar_estado()
        self.doc.girar(valor) if tipo == "girar" else self.doc.voltear(valor)
        self.refrescar()

    # ---------------------------------------------------------------- archivos
    def _confirmar_descarte(self):
        if not self.doc.modificado:
            return True
        r = messagebox.askyesnocancel("Paint IA", f"¿Quieres guardar los cambios de {self.doc.nombre}?")
        if r is None:
            return False
        return self.guardar() if r else True

    def nuevo(self):
        if self._confirmar_descarte():
            self.doc.nuevo()
            self.refrescar()

    def abrir(self):
        if not self._confirmar_descarte():
            return
        ruta = filedialog.askopenfilename(title="Abrir", filetypes=FORMATOS_ABRIR)
        if ruta:
            try:
                self.doc.abrir(ruta)
            except (OSError, ValueError) as e:
                messagebox.showerror("Paint IA", f"No se pudo abrir el archivo:\n{e}")
            self.refrescar()

    def guardar(self):
        if self.doc.ruta is None:
            return self.guardar_como()
        return self._guardar_en(self.doc.ruta)

    def guardar_como(self):
        ruta = filedialog.asksaveasfilename(title="Guardar como", defaultextension=".png",
                                            filetypes=FORMATOS_GUARDAR, initialfile=self.doc.nombre)
        return self._guardar_en(ruta) if ruta else False

    def _guardar_en(self, ruta):
        try:
            self.doc.guardar(ruta)
        except (OSError, ValueError) as e:
            messagebox.showerror("Paint IA", f"No se pudo guardar:\n{e}")
            return False
        self.refrescar()
        return True

    def salir(self):
        if self._confirmar_descarte():
            self.destroy()

    # ===================================================== PROMPT 3: integración IA
    def reconocer_dibujo(self):
        if self._ia_ocupada:
            return
        self._ia_ocupada = True
        self.boton_ia.config(state="disabled", text="⏳  Analizando…")
        self.estado_ia.config(text=f"Analizando con {self.ia.modelo}…")
        self.ia.reconocer_async(self.doc.imagen, self._mostrar_resultado)

    def _ciclo_ia(self):
        self.ia.revisar_cola()       # entrega resultados del hilo de IA al hilo de Tk
        self.after(100, self._ciclo_ia)

    def _mostrar_resultado(self, r: ResultadoIA):
        self._ia_ocupada = False
        self.boton_ia.config(state="normal", text="🤖  Reconocer\ndibujo (Ctrl+I)")
        if not r.ok:
            self.estado_ia.config(text=f"IA: error ({r.latencia_ms:.0f} ms)")
            self.ia_objeto.config(text="No se pudo reconocer", fg="#b91c1c")
            self.ia_categoria.config(text="")
            self.ia_barra["value"] = 0
            self.ia_confianza.config(text="")
            self.ia_detalle.config(text=r.error)
            return
        self.ia_objeto.config(text=r.objeto.capitalize(), fg="#111")
        self.ia_categoria.config(text=r.categoria.upper())
        self.ia_barra["value"] = r.confianza * 100
        self.ia_confianza.config(text=f"Confianza: {r.confianza:.0%}   ·   Latencia: {r.latencia_ms:.0f} ms")
        self.ia_detalle.config(text=f"{r.descripcion}\n\n💡 {r.sugerencia}")
        self.ia_historial.insert(0, f"{r.objeto}  ({r.confianza:.0%}, {r.latencia_ms:.0f} ms)")
        self.estado_ia.config(text=f"IA: «{r.objeto}» en {r.latencia_ms:.0f} ms")
