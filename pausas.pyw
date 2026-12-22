"""Pausas activas: cronómetro que avisa cuándo levantarte y qué ejercicios hacer."""
from __future__ import annotations

import sys
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox

import resumen
import sistema
from entrenamientos import MAX_REPS, NIVELES, Metas, catalogo, circuito_corto, pausa_corta, siguiente
from nucleo import LIMITES, Config, Cronometro, Hecho, Registro, Repeticiones

CARPETA = Path(__file__).resolve().parent
RUTA_CONFIG = CARPETA / "config.json"
RUTA_REGISTRO = CARPETA / "registro.csv"
RUTA_REPETICIONES = CARPETA / "repeticiones.csv"
RUTA_RESUMEN = CARPETA / "mis-ejercicios.md"

FONDO, PANEL, BORDE = "#14181d", "#1e242b", "#323b45"
TEXTO, TENUE, ACENTO = "#eef1f4", "#9aa6b2", "#f2b33d"
FUENTE = "Segoe UI"
SERIE_MINIMA_S, SERIE_MAXIMA_S = 3, 600


def mmss(segundos: float) -> str:
    s = int(segundos + 0.999)
    return f"{s // 60}:{s % 60:02d}"


def boton(padre, texto, comando, principal=False, **kw):
    b = tk.Button(padre, text=texto, command=comando, relief="flat", bd=0, highlightthickness=0, cursor="hand2", takefocus=0,
                  font=(FUENTE, 11, "bold" if principal else "normal"), padx=14, pady=8,
                  bg=ACENTO if principal else PANEL, fg=FONDO if principal else TEXTO,
                  activebackground="#ffc65c" if principal else BORDE,
                  activeforeground=FONDO if principal else TEXTO)
    b.configure(**kw)
    return b


def etiqueta(padre, texto="", tam=11, color=TEXTO, negrita=False, **kw):
    return tk.Label(padre, text=texto, bg=padre["bg"], fg=color,
                    font=(FUENTE, tam, "bold" if negrita else "normal"), **kw)


def numero(padre, variable, minimo: int, maximo: int):
    return tk.Spinbox(padre, from_=minimo, to=maximo, textvariable=variable, width=5, justify="center", font=(FUENTE, 12),
                      bg=PANEL, fg=TEXTO, insertbackground=TEXTO, buttonbackground=BORDE, relief="flat",
                      highlightthickness=1, highlightbackground=BORDE, highlightcolor=ACENTO)


class VentanaPausa(tk.Toplevel):
    """Aviso siempre encima. No toma el teclado al abrirse, para no comerse lo que estés escribiendo.

    Muestra el entrenamiento del día o una pausa corta. La guía mide cada ejercicio: tú marcas cuándo lo terminas.
    Al final anotas cuántas repeticiones hiciste, y eso corrige la siguiente sugerencia.
    """

    def __init__(self, app: "App", entrenar: bool):
        super().__init__(app, bg=FONDO, padx=28, pady=24)
        self.app = app
        self.abierta = time.monotonic()
        self.empezo: float | None = None        # cuándo arrancó la guía
        self.activo: float | None = None        # segundos de actividad, al pasar a anotar
        self.fase = 0
        self.fase_inicio = 0.0
        self.sono_limite = False
        self.tiempos: dict[int, list[int]] = {}     # posición del ejercicio -> segundos de cada serie medida
        self.anotado: list[tk.StringVar] = []
        cfg = app.cfg
        metas = Metas(cfg.nivel, app.repeticiones.marcas())
        self.opciones = catalogo(metas, cfg.barra, cfg.correr, cfg.mancuernas)
        self.corta = circuito_corto(pausa_corta(app.registro.del_dia()[0], metas, cfg.barra, cfg.mancuernas))
        self.sesion = siguiente(self.opciones, app.registro.ultimo_entrenamiento()) if entrenar else self.corta
        self.ancho = int(460 * app.escala)
        self.title("Hora de levantarte")
        self.attributes("-topmost", True)
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.bind("<space>", self.espacio)
        self.dibujar()
        self.update_idletasks()
        x = (self.winfo_screenwidth() - self.winfo_reqwidth()) // 2
        y = (self.winfo_screenheight() - self.winfo_reqheight()) // 3
        self.geometry(f"+{x}+{y}")
        self.lift()

    @property
    def es_corta(self) -> bool:
        return self.sesion is self.corta

    @property
    def en_curso(self) -> bool:
        return self.empezo is not None or self.activo is not None

    # ---- vistas
    def dibujar(self) -> None:
        for hijo in self.winfo_children():
            hijo.destroy()
        minutos = round(self.app.crono.sentado_s / 60)
        etiqueta(self, "Levántate", 26, negrita=True).pack(anchor="w")
        etiqueta(self, f"Llevas {minutos} min sentado." if minutos else "Pausa adelantada.",
                 12, TENUE).pack(anchor="w", pady=(0, 14))
        tk.Frame(self, bg=FONDO, width=self.ancho, height=1).pack()
        if self.activo is not None:
            self.vista_anotar()
        elif self.empezo is not None:
            self.vista_guia()
        elif self.es_corta:
            self.vista_corta()
        else:
            self.vista_entrenamiento()

    def parrafo(self, texto: str, tam: int = 11, color: str = TENUE, **kw) -> tk.Label:
        e = etiqueta(self, texto, tam, color, wraplength=self.ancho, justify="left", **kw)
        e.pack(anchor="w", pady=(0, 6))
        return e

    def vista_corta(self) -> None:
        self.parrafo("Una vuelta, sin llegar al límite. Si haces otra cantidad, corrígela.")
        self.campos(14)
        self.reloj = etiqueta(self, "", 11, TENUE)
        self.reloj.pack(anchor="w", pady=(12, 12))
        boton(self, "Empezar con tiempo", self.empezar, principal=True).pack(fill="x")
        self.fila(("Ya lo hice", self.ya_lo_hice), ("Solo caminé", self.caminata),
                  (f"En {self.app.cfg.minutos_posponer} min", self.app.posponer))
        self.tick()

    def vista_entrenamiento(self) -> None:
        self.titulo_y_lista()
        self.parrafo("Elige un peso que cueste al final, pero deja 1 a 3 repeticiones sin hacer. "
                     "En pierna son más: usa menos peso.", 10).pack_configure(pady=(8, 10))
        boton(self, "Empezar con tiempo", self.empezar, principal=True).pack(fill="x")
        self.fila(("Ya lo hice", self.ya_lo_hice), ("Otro", self.otro))
        self.fila(("Pausa corta", self.cambiar_a_corta), (f"En {self.app.cfg.minutos_posponer} min", self.app.posponer))

    def vista_guia(self) -> None:
        self.titulo_y_lista()
        self.clave = etiqueta(self, "", 10, TENUE, wraplength=self.ancho, justify="left", height=2, anchor="nw")
        self.clave.pack(anchor="w", pady=(8, 0))
        self.reloj = etiqueta(self, "", 16, ACENTO, True)
        self.reloj.pack(anchor="w", pady=(8, 0))
        self.total = etiqueta(self, "", 10, TENUE)
        self.total.pack(anchor="w", pady=(0, 10))
        self.b_siguiente = boton(self, "", self.avanzar, principal=True)
        self.b_siguiente.pack(fill="x")
        self.fila(("Terminar aquí", self.anotar),)
        self.marcar_fase()
        self.tick()

    def vista_anotar(self) -> None:
        etiqueta(self, "¿Cuántas hiciste?", 18, ACENTO, True).pack(anchor="w")
        self.parrafo("En cada serie. Lo que anotes será la próxima sugerencia; pon 0 si no lo hiciste.")
        self.campos(13)
        boton(self, "Guardar", self.guardar, principal=True).pack(fill="x", pady=(14, 0))

    def titulo_y_lista(self) -> None:
        s = self.sesion
        etiqueta(self, s.nombre, 18, ACENTO, True).pack(anchor="w")
        self.parrafo(f"{s.minutos} min")
        if s.previo:
            etiqueta(self, s.previo, 13, wraplength=self.ancho, justify="left").pack(anchor="w", pady=1)
        self.lineas = [etiqueta(self, p.texto, 13, wraplength=self.ancho, justify="left") for p in s.pasos]
        for linea in self.lineas:
            linea.pack(anchor="w", pady=1)

    def campos(self, tam: int) -> None:
        """Un renglón por ejercicio, con la cantidad ya puesta y el tiempo si se midió."""
        marco = tk.Frame(self, bg=FONDO)
        marco.pack(fill="x")
        marco.columnconfigure(0, weight=1)
        previos = [v.get() for v in self.anotado]
        self.anotado = []
        for i, p in enumerate(self.sesion.pasos):
            v = tk.StringVar(value=previos[i] if previos else str(p.reps))
            if self.empezo is not None and not self.alcanzado(i):
                v.set("0")          # terminó antes de llegar a este ejercicio
            etiqueta(marco, p.nombre, tam, wraplength=int(255 * self.app.escala), justify="left").grid(
                row=i, column=0, sticky="w", pady=3)
            numero(marco, v, 0, MAX_REPS).grid(row=i, column=1, padx=(8, 8))
            etiqueta(marco, p.unidad, 11, TENUE).grid(row=i, column=2, sticky="w")
            if i in self.tiempos:
                etiqueta(marco, " + ".join(f"{t} s" if t else "sin dato" for t in self.tiempos[i]), 11, ACENTO).grid(
                    row=i, column=3, sticky="e", padx=(8, 0))
            self.anotado.append(v)

    def fila(self, *botones) -> None:
        marco = tk.Frame(self, bg=FONDO)
        marco.pack(fill="x", pady=(8, 0))
        for i, (texto, accion) in enumerate(botones):
            marco.columnconfigure(i, weight=1, uniform="botones")
            boton(marco, texto, accion).grid(row=0, column=i, sticky="ew", padx=(8 if i else 0, 0))

    # ---- guía
    def empezar(self) -> None:
        self.empezo = self.fase_inicio = time.monotonic()
        self.fase = 0
        self.dibujar()
        self.focus_force()      # para poder avanzar con la barra espaciadora

    def espacio(self, _evento=None) -> None:
        if self.empezo is not None and self.activo is None:
            self.avanzar()

    def alcanzado(self, ejercicio: int) -> bool:
        return any(f.ejercicio == ejercicio and f.medir for f in self.sesion.fases[:self.fase + 1])

    def avanzar(self) -> None:
        """Pasa a la siguiente fase. Si la actual era un ejercicio, guarda cuánto tardó."""
        ahora = time.monotonic()
        fase = self.sesion.fases[self.fase]
        if fase.medir:
            segundos = round(ahora - self.fase_inicio)
            # Fuera de este rango fue un clic por error o se quedó corriendo: mejor sin dato que uno falso.
            self.tiempos.setdefault(fase.ejercicio, []).append(
                segundos if SERIE_MINIMA_S <= segundos <= SERIE_MAXIMA_S else 0)
        self.fase += 1
        self.fase_inicio = ahora
        self.sono_limite = False
        if self.fase >= len(self.sesion.fases):
            self.anotar()
        else:
            self.marcar_fase()

    def marcar_fase(self) -> None:
        """Resalta el ejercicio actual (o el que sigue, durante el cambio) y muestra cómo hacerlo."""
        fase = self.sesion.fases[self.fase]
        for i, linea in enumerate(self.lineas):
            linea.configure(fg=ACENTO if i == fase.ejercicio else TEXTO)
        self.clave.configure(text="" if fase.ejercicio is None else self.sesion.pasos[fase.ejercicio].clave)
        if fase.medir:
            texto = "Terminé" if self.fase == len(self.sesion.fases) - 1 else "Listo, siguiente"
        else:
            texto = "Ya regresé" if fase.espera else "Empezar ya"
        self.b_siguiente.configure(text=texto + "  (espacio)")

    def tick(self) -> None:
        ahora = time.monotonic()
        if self.activo is not None:
            return
        if self.empezo is None:
            if self.es_corta:
                self.reloj.configure(text=f"De pie: {mmss(ahora - self.abierta)}")
            return
        fase = self.sesion.fases[self.fase]
        resta = fase.segundos - (ahora - self.fase_inicio)
        if resta <= 0 and not fase.espera:
            self.avanzar()
            self.sonar()
            fase = self.sesion.fases[self.fase]
            resta = fase.segundos
        elif resta <= 0 and not self.sono_limite:
            self.sono_limite = True
            self.sonar()
        self.reloj.configure(text=f"{fase.texto}   {mmss(resta) if resta > 0 else '+' + mmss(-resta)}")
        self.total.configure(text=f"Van {mmss(ahora - self.empezo)} de {self.sesion.minutos} min")

    def sonar(self) -> None:
        if self.app.cfg.sonido:
            sistema.sonar()

    # ---- acciones
    def cerrar(self) -> None:
        """La X pospone, salvo con algo empezado o por anotar: ahí solo minimiza para no perderlo."""
        if self.en_curso:
            self.iconify()
        else:
            self.app.posponer()

    def otro(self) -> None:
        self.sesion = siguiente(self.opciones, self.sesion.id)
        self.dibujar()

    def cambiar_a_corta(self) -> None:
        self.sesion = self.corta
        self.dibujar()

    def caminata(self) -> None:
        self.app.fin_pausa("corta", time.monotonic() - self.abierta, "", "Caminata", [])

    def ya_lo_hice(self) -> None:
        if self.es_corta:
            self.activo = time.monotonic() - self.abierta
            self.guardar()
        else:
            self.anotar()

    def anotar(self) -> None:
        self.activo = time.monotonic() - (self.empezo or self.abierta)
        self.dibujar()

    def hechos(self) -> list[Hecho]:
        """Lo anotado. Un campo vacío o inválido cuenta como la cantidad sugerida."""
        lista = []
        for i, (p, v) in enumerate(zip(self.sesion.pasos, self.anotado)):
            texto = v.get().strip()
            tiempos = self.tiempos.get(i, [])
            lista.append(Hecho(p, min(MAX_REPS, int(texto)) if texto.isdecimal() else p.reps,
                               p.series if self.empezo is None else max(1, len(tiempos)),
                               tuple(tiempos)))
        return lista

    def guardar(self) -> None:
        hechos = self.hechos()
        if self.es_corta:
            detalle = ", ".join(f"{h.paso.nombre}: {h.reps} {h.paso.unidad}".rstrip() for h in hechos)
            self.app.fin_pausa("corta", self.activo, "", detalle, hechos)
        else:
            self.app.fin_pausa("entrenamiento", self.activo, self.sesion.id, self.sesion.nombre, hechos)


class VentanaAjustes(tk.Toplevel):
    CAMPOS = (
        ("minutos_sentado", "Minutos sentado antes de avisar"),
        ("minutos_posponer", "Minutos al posponer"),
    )

    def __init__(self, app: "App", bienvenida: bool = False):
        super().__init__(app, bg=FONDO, padx=26, pady=22)
        self.app = app
        self.title("Ajustes")
        self.resizable(False, False)
        self.transient(app)
        etiqueta(self, "Antes de empezar" if bienvenida else "Ajustes", 18, negrita=True).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        self.vars: dict[str, tk.Variable] = {}
        fila = 1
        for nombre, texto in self.CAMPOS:
            etiqueta(self, texto).grid(row=fila, column=0, sticky="w", pady=4, padx=(0, 20))
            v = self.vars[nombre] = tk.StringVar(value=str(getattr(app.cfg, nombre)))
            minimo, maximo = LIMITES[nombre]
            numero(self, v, minimo, maximo).grid(row=fila, column=1, sticky="e")
            fila += 1
        etiqueta(self, "Nivel en calistenia").grid(row=fila, column=0, sticky="w", pady=4)
        v = self.vars["nivel"] = tk.StringVar(value=app.cfg.nivel)
        menu = tk.OptionMenu(self, v, *NIVELES)
        menu.configure(bg=PANEL, fg=TEXTO, activebackground=BORDE, activeforeground=TEXTO, relief="flat", bd=0,
                       highlightthickness=0, font=(FUENTE, 11))
        menu["menu"].configure(bg=PANEL, fg=TEXTO, font=(FUENTE, 11))
        menu.grid(row=fila, column=1, sticky="e")
        fila += 1
        for nombre, texto, valor in (
            ("mancuernas", "Tengo mancuernas", app.cfg.mancuernas),
            ("barra", "Tengo dónde hacer pull-ups", app.cfg.barra),
            ("correr", "Puedo salir a correr", app.cfg.correr),
            ("sonido", "Avisar con sonido", app.cfg.sonido),
            ("respetar_reuniones", "Esperar si el micrófono está en uso (reuniones)", app.cfg.respetar_reuniones),
            ("inicio", "Abrir al iniciar Windows", sistema.inicia_con_windows()),
        ):
            v = self.vars[nombre] = tk.BooleanVar(value=valor)
            tk.Checkbutton(self, text=texto, variable=v, bg=FONDO, fg=TEXTO, selectcolor=PANEL, activebackground=FONDO,
                           activeforeground=TEXTO, font=(FUENTE, 11), bd=0, highlightthickness=0).grid(
                row=fila, column=0, columnspan=2, sticky="w", pady=2)
            fila += 1
        etiqueta(self, "Un entrenamiento de 15 min o menos al día. En las demás pausas, una vuelta corta.", 10, TENUE,
                 justify="left", wraplength=int(360 * app.escala)).grid(
            row=fila, column=0, columnspan=2, sticky="w", pady=(12, 12))
        boton(self, "Empezar" if bienvenida else "Guardar", self.guardar, principal=True).grid(
            row=fila + 1, column=0, columnspan=2, sticky="ew")
        self.update_idletasks()
        self.geometry(f"+{max(0, app.winfo_x() - 60)}+{max(0, app.winfo_y() - 40)}")
        self.lift()

    def leer(self) -> Config:
        # Un campo vacío o inválido conserva el valor que ya estaba guardado.
        nueva = Config.desde_dict(vars(self.app.cfg))
        for nombre, v in self.vars.items():
            if nombre != "inicio":
                nueva = Config.desde_dict({**vars(nueva), **self._valido(nombre, v.get())})
        return nueva

    @staticmethod
    def _valido(nombre: str, valor) -> dict:
        if isinstance(valor, bool):
            return {nombre: valor}
        if nombre == "nivel":
            return {nombre: valor}
        return {nombre: int(valor)} if valor.strip().isdecimal() else {}

    def guardar(self) -> None:
        cfg = self.leer()
        try:
            cfg.guardar(RUTA_CONFIG)
            if self.vars["inicio"].get() != sistema.inicia_con_windows():
                sistema.poner_inicio_con_windows(self.vars["inicio"].get())
        except OSError as e:
            messagebox.showerror("Pausas activas", f"No pude guardar los ajustes:\n{e}", parent=self)
            return
        self.app.aplicar(cfg)
        self.destroy()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.configure(bg=FONDO, padx=24, pady=20)
        self.title("Pausas activas")
        self.resizable(False, False)
        self.cfg = Config.cargar(RUTA_CONFIG)
        self.crono = Cronometro(self.cfg)
        self.registro = Registro(RUTA_REGISTRO)
        self.repeticiones = Repeticiones(RUTA_REPETICIONES)
        self.pausa: VentanaPausa | None = None
        self.ajustes: VentanaAjustes | None = None
        self.app_mic: str | None = None
        self._ultimo = time.monotonic()
        self._avisos = 0
        self._cuenta = 0

        self.escala = self.winfo_fpixels("1i") / 96
        self.lado = int(230 * self.escala)
        self.aro = tk.Canvas(self, width=self.lado, height=self.lado, bg=FONDO, highlightthickness=0)
        self.aro.pack()
        m, g = 12 * self.escala, 10 * self.escala
        caja = (m, m, self.lado - m, self.lado - m)
        self.aro.create_oval(*caja, outline=PANEL, width=g)
        self.arco = self.aro.create_arc(*caja, start=90, extent=0, style="arc", outline=ACENTO, width=g)
        c = self.lado / 2
        self.t_reloj = self.aro.create_text(c, c - 6 * self.escala, fill=TEXTO, font=(FUENTE, 36, "bold"))
        self.t_estado = self.aro.create_text(c, c + 24 * self.escala, anchor="n", fill=TENUE, font=(FUENTE, 10),
                                             width=self.lado * 0.64, justify="center")

        self.hoy = etiqueta(self, "", 11, TENUE, justify="center")
        self.hoy.pack(pady=(12, 14))
        boton(self, "Entrenar ahora", lambda: self.pausar_ya(True), principal=True).pack(fill="x")
        boton(self, "Pausa corta ahora", lambda: self.pausar_ya(False)).pack(fill="x", pady=(8, 0))
        fila = tk.Frame(self, bg=FONDO)
        fila.pack(fill="x", pady=(8, 0))
        self.b_detener = boton(fila, "Detener", self.alternar, width=9)
        self.b_detener.pack(side="left", expand=True, fill="x", padx=(0, 4))
        boton(fila, "Reiniciar", self.reiniciar, width=9).pack(side="left", expand=True, fill="x", padx=(0, 4))
        boton(fila, "Ajustes", self.abrir_ajustes, width=9).pack(side="left", expand=True, fill="x")

        self.b_copiar = boton(self, "Copiar resumen para una IA", self.copiar_resumen)
        self.b_copiar.pack(fill="x", pady=(8, 0))

        self.escribir_resumen()
        self.pintar_hoy()
        self.pintar()
        if not RUTA_CONFIG.exists():
            self.crono.estado = "detenido"      # no corre hasta que cierres los ajustes
            self.after(200, lambda: self.abrir_ajustes(bienvenida=True))
        self.after(500, self.tick)

    # ---- ciclo
    def tick(self) -> None:
        ahora = time.monotonic()
        dt, self._ultimo = ahora - self._ultimo, ahora
        try:
            self._cuenta += 1
            if self._cuenta % 10 == 0:          # cada 5 s: leer el registro de Windows es barato, pero no tanto
                self.app_mic = sistema.app_con_microfono() if self.cfg.respetar_reuniones else None
            evento = self.crono.avanzar(dt, sistema.bloqueado(), self.app_mic is not None)
            if evento == "pausa":
                self.abrir_pausa()
            if self.pausa:
                self.pausa.tick()
                # Repite el sonido al minuto y a los dos minutos por si no lo oíste.
                if not self.pausa.en_curso and self._avisos < 3 and ahora - self.pausa.abierta >= 60 * self._avisos and not self.app_mic:
                    self._avisos += 1
                    if self.cfg.sonido:
                        sistema.sonar()
            self.pintar()
            if self._cuenta % 120 == 0:         # por si cambió el día
                self.pintar_hoy()
        finally:
            self.after(500, self.tick)

    def pintar(self) -> None:
        c = self.crono
        esperando = c.estado == "sentado" and c.restante_s <= 0
        if c.estado == "pausa":
            reloj, estado = "0:00", "Levántate"
        elif c.estado == "detenido":
            reloj, estado = mmss(c.restante_s), "Detenido"
        elif esperando:
            reloj, estado = "0:00", (f"Micrófono en uso: {self.app_mic[:16]}" if self.app_mic else "Levántate")
        else:
            reloj, estado = mmss(c.restante_s), "para levantarte"
        fraccion = min(1.0, c.sentado_s / c.limite_s)
        self.aro.itemconfigure(self.arco, extent=-359.9 * fraccion)
        self.aro.itemconfigure(self.t_reloj, text=reloj)
        self.aro.itemconfigure(self.t_estado, text=estado)
        self.b_detener.configure(text="Seguir" if c.estado == "detenido" else "Detener")
        titulo = f"{reloj} · Pausas activas"
        if self.title() != titulo:
            self.title(titulo)

    def pintar_hoy(self) -> None:
        pausas, entreno = self.registro.del_dia()
        self.hoy.configure(text=f"Hoy: {pausas} pausa{'' if pausas == 1 else 's'}\n"
                                + (f"Entrenamiento hecho: {entreno}" if entreno else "Entrenamiento pendiente"))

    # ---- acciones
    def abrir_pausa(self, entrenar: bool | None = None) -> None:
        """Sin indicación, propone el entrenamiento del día mientras siga pendiente."""
        if self.pausa:
            return
        self._avisos = 0
        self.pausa = VentanaPausa(self, self.registro.del_dia()[1] is None if entrenar is None else entrenar)

    def _cerrar_pausa(self) -> None:
        if self.pausa:
            self.pausa.destroy()
            self.pausa = None

    def fin_pausa(self, tipo: str, activo_s: float, id_: str, detalle: str,
                  hechos: list[Hecho]) -> None:
        ahora = datetime.now()      # la misma hora en los dos archivos, para poder cruzarlos
        try:
            if hechos:
                self.repeticiones.agregar(tipo == "corta", hechos, ahora)
            self.registro.agregar(tipo, self.crono.sentado_s, activo_s, id_, detalle, ahora)
        except OSError as e:        # p. ej. un CSV abierto en Excel: se deja la pausa abierta para reintentar
            messagebox.showerror("Pausas activas",
                                 f"No pude guardar la pausa. Si tienes registro.csv o repeticiones.csv abierto, ciérralo e intenta otra vez.\n\n{e}",
                                 parent=self.pausa or self)
            return
        self._cerrar_pausa()
        self.crono.reiniciar()
        self.escribir_resumen()
        self.pintar_hoy()
        self.pintar()

    def escribir_resumen(self) -> str:
        texto = resumen.generar(self.cfg, self.registro, self.repeticiones)
        try:
            resumen.escribir(RUTA_RESUMEN, texto)
        except OSError:     # sale de los CSV: si otro programa lo tiene abierto, se escribe en la próxima pausa
            pass
        return texto

    def copiar_resumen(self) -> None:
        self.clipboard_clear()
        self.clipboard_append(self.escribir_resumen())
        self.b_copiar.configure(text="Copiado, pégalo en tu IA")
        self.after(2500, lambda: self.b_copiar.configure(text="Copiar resumen para una IA"))

    def posponer(self) -> None:
        self._cerrar_pausa()
        self.crono.posponer()
        self.pintar()

    def pausar_ya(self, entrenar: bool) -> None:
        self.crono.pausar_ya()
        self.abrir_pausa(entrenar)
        self.pintar()

    def alternar(self) -> None:
        self.crono.alternar()
        self.pintar()

    def reiniciar(self) -> None:
        self._cerrar_pausa()
        self.crono.reiniciar()
        self.pintar()

    def abrir_ajustes(self, bienvenida: bool = False) -> None:
        if self.ajustes and self.ajustes.winfo_exists():
            self.ajustes.lift()
            return
        self.ajustes = VentanaAjustes(self, bienvenida)
        self.ajustes.bind("<Destroy>", self._ajustes_cerrados)

    def _ajustes_cerrados(self, evento) -> None:
        if evento.widget is self.ajustes:
            self.ajustes = None

    def aplicar(self, cfg: Config) -> None:
        primera_vez = self.cfg is not cfg and self.crono.estado == "detenido" and self.crono.sentado_s == 0
        self.cfg = cfg
        self.crono.configurar(cfg)
        if primera_vez:
            self.crono.estado = "sentado"
        if not cfg.respetar_reuniones:
            self.app_mic = None
        self.escribir_resumen()
        self.pintar()


def main() -> None:
    sistema.preparar()
    if not sistema.unica_instancia():
        raiz = tk.Tk()
        raiz.withdraw()
        messagebox.showinfo("Pausas activas", "El cronómetro ya está abierto. Búscalo en la barra de tareas.")
        sys.exit(0)
    App().mainloop()


if __name__ == "__main__":
    main()
