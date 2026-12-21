"""Pausas activas: cronómetro que avisa cuándo levantarte y qué ejercicios hacer."""
from __future__ import annotations

import sys
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

import sistema
from entrenamientos import MAX_REPS, NIVELES, Metas, Paso, catalogo, pausa_corta, siguiente
from nucleo import LIMITES, Config, Cronometro, Registro, Repeticiones

CARPETA = Path(__file__).resolve().parent
RUTA_CONFIG = CARPETA / "config.json"
RUTA_REGISTRO = CARPETA / "registro.csv"
RUTA_REPETICIONES = CARPETA / "repeticiones.csv"

FONDO, PANEL, BORDE = "#14181d", "#1e242b", "#323b45"
TEXTO, TENUE, ACENTO = "#eef1f4", "#9aa6b2", "#f2b33d"
FUENTE = "Segoe UI"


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
    """Aviso siempre encima. No toma el teclado, para no comerse lo que estés escribiendo.

    Muestra el entrenamiento del día (con guía de tiempos al pulsar Empezar) o una pausa corta.
    En ambos casos anotas cuántas repeticiones hiciste, y eso corrige la siguiente sugerencia.
    """

    def __init__(self, app: "App", entrenar: bool):
        super().__init__(app, bg=FONDO, padx=28, pady=24)
        self.app = app
        self.abierta = time.monotonic()
        self.empezo: float | None = None        # cuándo arrancó la guía del entrenamiento
        self.fase = -1
        cfg = app.cfg
        self.activo: float | None = None        # segundos de actividad, al terminar el entrenamiento
        self.anotado: list[tuple[Paso, tk.StringVar]] = []
        metas = Metas(cfg.nivel, app.repeticiones.marcas())
        self.opciones = catalogo(metas, cfg.barra, cfg.correr, cfg.mancuernas)
        self.entreno = siguiente(self.opciones, app.registro.ultimo_entrenamiento()) if entrenar else None
        self.corta = pausa_corta(app.registro.del_dia()[0], metas, cfg.barra, cfg.mancuernas)
        self.title("Hora de levantarte")
        self.attributes("-topmost", True)
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.dibujar()
        self.update_idletasks()
        x = (self.winfo_screenwidth() - self.winfo_reqwidth()) // 2
        y = (self.winfo_screenheight() - self.winfo_reqheight()) // 3
        self.geometry(f"+{x}+{y}")
        self.lift()

    def dibujar(self) -> None:
        for hijo in self.winfo_children():
            hijo.destroy()
        minutos = round(self.app.crono.sentado_s / 60)
        etiqueta(self, "Levántate", 26, negrita=True).pack(anchor="w")
        etiqueta(self, f"Llevas {minutos} min sentado." if minutos else "Pausa adelantada.",
                 12, TENUE).pack(anchor="w", pady=(0, 14))
        ancho = int(440 * self.app.escala)
        tk.Frame(self, bg=FONDO, width=ancho, height=1).pack()

        if self.entreno is None:
            etiqueta(self, "Una vuelta, sin llegar al límite. Si haces otra cantidad, corrígela.",
                     11, TENUE).pack(anchor="w", pady=(0, 6))
            self.campos(self.corta, 14)
            self.reloj = etiqueta(self, "", 11, TENUE)
            self.reloj.pack(anchor="w", pady=(12, 12))
            boton(self, "Hecho", self.terminar, principal=True).pack(fill="x")
            self.fila(("Solo caminé", self.caminata), (f"En {self.app.cfg.minutos_posponer} min", self.app.posponer))
            self.tick()
            return

        if self.activo is not None:
            etiqueta(self, "¿Cuántas hiciste?", 18, ACENTO, True).pack(anchor="w")
            etiqueta(self, "En cada serie. Lo que anotes será la próxima sugerencia; pon 0 si no lo hiciste.",
                     11, TENUE, wraplength=ancho, justify="left").pack(anchor="w", pady=(0, 6))
            self.campos(self.entreno.pasos, 13)
            boton(self, "Guardar", self.guardar, principal=True).pack(fill="x", pady=(14, 0))
            return

        e = self.entreno
        etiqueta(self, e.nombre, 18, ACENTO, True).pack(anchor="w")
        etiqueta(self, f"{e.minutos} min", 11, TENUE).pack(anchor="w", pady=(0, 6))
        if e.previo:
            etiqueta(self, e.previo, 13, wraplength=ancho, justify="left").pack(anchor="w", pady=1)
        self.lineas = [etiqueta(self, p.texto, 13, wraplength=ancho, justify="left") for p in e.pasos]
        for linea in self.lineas:
            linea.pack(anchor="w", pady=1)
        self.clave = etiqueta(self, "Elige un peso que cueste al final, pero deja 1 a 3 repeticiones sin hacer. "
                              "En pierna son más: usa menos peso.", 10, TENUE, wraplength=ancho, justify="left",
                              height=2, anchor="nw")
        self.clave.pack(anchor="w", pady=(8, 0))
        self.reloj = etiqueta(self, "", 14, ACENTO, True)
        self.reloj.pack(anchor="w", pady=(8, 10))
        if self.empezo is None:
            boton(self, "Empezar con guía", self.empezar, principal=True).pack(fill="x")
            self.fila(("Ya lo hice", self.terminar), ("Otro", self.otro))
            self.fila(("Pausa corta", self.cambiar_a_corta), (f"En {self.app.cfg.minutos_posponer} min", self.app.posponer))
        else:
            boton(self, "Terminé", self.terminar, principal=True).pack(fill="x")
            self.marcar_fase()
        self.tick()

    def campos(self, pasos, tam: int) -> None:
        """Un renglón por ejercicio con la cantidad sugerida ya puesta."""
        marco = tk.Frame(self, bg=FONDO)
        marco.pack(fill="x")
        marco.columnconfigure(0, weight=1)
        self.anotado = []
        for i, p in enumerate(pasos):
            v = tk.StringVar(value=str(p.reps))
            etiqueta(marco, p.nombre, tam, wraplength=int(270 * self.app.escala), justify="left").grid(
                row=i, column=0, sticky="w", pady=3)
            numero(marco, v, 0, MAX_REPS).grid(row=i, column=1, padx=(8, 8))
            etiqueta(marco, p.unidad, 11, TENUE, width=10, anchor="w").grid(row=i, column=2, sticky="w")
            self.anotado.append((p, v))

    def hechas(self) -> list[tuple[Paso, int]]:
        """Lo anotado. Un campo vacío o inválido cuenta como la cantidad sugerida."""
        return [(p, min(MAX_REPS, int(v.get())) if v.get().strip().isdecimal() else p.reps) for p, v in self.anotado]

    def fila(self, *botones) -> None:
        marco = tk.Frame(self, bg=FONDO)
        marco.pack(fill="x", pady=(8, 0))
        for i, (texto, accion) in enumerate(botones):
            marco.columnconfigure(i, weight=1, uniform="botones")
            boton(marco, texto, accion).grid(row=0, column=i, sticky="ew", padx=(8 if i else 0, 0))

    def marcar_fase(self) -> None:
        """Resalta el ejercicio actual (o el que sigue, durante el cambio) y muestra cómo hacerlo."""
        fases = self.entreno.fases
        actual = fases[self.fase].ejercicio if self.fase < len(fases) else None
        for i, linea in enumerate(self.lineas):
            linea.configure(fg=ACENTO if i == actual else TEXTO)
        self.clave.configure(text="" if actual is None else self.entreno.pasos[actual].clave)

    @property
    def en_curso(self) -> bool:
        return self.empezo is not None or self.activo is not None

    def cerrar(self) -> None:
        """La X pospone, salvo con un entrenamiento empezado o por anotar: ahí solo minimiza para no perderlo."""
        if not self.en_curso:
            self.app.posponer()
        else:
            self.iconify()

    def empezar(self) -> None:
        self.empezo = time.monotonic()
        self.fase = 0
        self.dibujar()

    def otro(self) -> None:
        self.entreno = siguiente(self.opciones, self.entreno.id)
        self.dibujar()

    def cambiar_a_corta(self) -> None:
        self.entreno = None
        self.dibujar()

    def caminata(self) -> None:
        self.app.fin_pausa("corta", time.monotonic() - self.abierta, "", "Caminata", [])

    def terminar(self) -> None:
        activo = time.monotonic() - (self.empezo or self.abierta)
        if self.entreno:
            self.activo = activo
            self.dibujar()
        else:
            hechas = self.hechas()
            self.app.fin_pausa("corta", activo, "", self.resumen(hechas), hechas)

    def guardar(self) -> None:
        self.app.fin_pausa("entrenamiento", self.activo, self.entreno.id, self.entreno.nombre, self.hechas())

    @staticmethod
    def resumen(hechas: list[tuple[Paso, int]]) -> str:
        return ", ".join(f"{p.nombre}: {n} {p.unidad}".rstrip() for p, n in hechas)

    def tick(self) -> None:
        if self.entreno is None:
            self.reloj.configure(text=f"De pie: {mmss(time.monotonic() - self.abierta)}")
            return
        if self.empezo is None or self.activo is not None:
            return
        transcurrido = time.monotonic() - self.empezo
        fin = 0
        for i, fase in enumerate(self.entreno.fases):
            fin += fase.segundos
            if transcurrido < fin:
                self.reloj.configure(text=f"{fase.texto}   {mmss(fin - transcurrido)}")
                break
        else:
            i = len(self.entreno.fases)
            self.reloj.configure(text="Listo, eso es todo")
        if i != self.fase:
            self.fase = i
            self.marcar_fase()
            if self.app.cfg.sonido:
                sistema.sonar()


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
                  hechas: list[tuple[Paso, int]]) -> None:
        try:
            if hechas:
                self.repeticiones.agregar(tipo == "corta", hechas)
            self.registro.agregar(tipo, self.crono.sentado_s, activo_s, id_, detalle)
        except OSError as e:        # p. ej. un CSV abierto en Excel: se deja la pausa abierta para reintentar
            messagebox.showerror("Pausas activas",
                                 f"No pude guardar la pausa. Si tienes registro.csv o repeticiones.csv abierto, ciérralo e intenta otra vez.\n\n{e}",
                                 parent=self.pausa or self)
            return
        self._cerrar_pausa()
        self.crono.reiniciar()
        self.pintar_hoy()
        self.pintar()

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
