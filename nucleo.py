"""Lógica del cronómetro, sin ventanas ni nada de Windows (se prueba en tests/)."""
from __future__ import annotations

import csv
import json
import os
from dataclasses import asdict, dataclass, fields
from datetime import date, datetime
from pathlib import Path

from entrenamientos import MAX_REPS, NIVELES, Paso

AUSENCIA_S = 5 * 60         # equipo bloqueado o suspendido este tiempo = ya te levantaste

LIMITES = {
    "minutos_sentado": (1, 180),
    "minutos_posponer": (1, 30),
}


@dataclass
class Config:
    minutos_sentado: int = 30
    minutos_posponer: int = 5
    nivel: str = "intermedio"
    barra: bool = True
    correr: bool = True
    mancuernas: bool = True
    sonido: bool = True
    respetar_reuniones: bool = True

    @classmethod
    def desde_dict(cls, d: dict) -> "Config":
        """Ignora claves desconocidas y corrige valores inválidos o fuera de rango."""
        c = cls()
        for f in fields(cls):
            if f.name not in d:
                continue
            if f.name in LIMITES:
                minimo, maximo = LIMITES[f.name]
                try:
                    setattr(c, f.name, max(minimo, min(maximo, int(d[f.name]))))
                except (TypeError, ValueError):
                    pass
            elif f.name == "nivel":
                if d[f.name] in NIVELES:
                    c.nivel = d[f.name]
            elif isinstance(d[f.name], bool):
                setattr(c, f.name, d[f.name])
        return c

    @classmethod
    def cargar(cls, ruta: Path) -> "Config":
        try:
            d = json.loads(ruta.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls()
        return cls.desde_dict(d) if isinstance(d, dict) else cls()

    def guardar(self, ruta: Path) -> None:
        tmp = ruta.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
        os.replace(tmp, ruta)


class Cronometro:
    """Acumula tiempo sentado. Estados: sentado, detenido, pausa (toca levantarse)."""

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.estado = "sentado"
        self.sentado_s = 0.0        # desde la última pausa; posponer no lo reinicia
        self.limite_s = cfg.minutos_sentado * 60.0
        self._bloqueado_s = 0.0

    @property
    def restante_s(self) -> float:
        return max(0.0, self.limite_s - self.sentado_s)

    def avanzar(self, dt: float, bloqueado: bool = False, en_reunion: bool = False) -> str | None:
        """Avanza `dt` segundos. Devuelve "pausa" cuando toca avisar, "ausente" si se reinició."""
        dt = max(0.0, dt)
        if self.estado != "sentado":
            return None
        self._bloqueado_s = self._bloqueado_s + dt if bloqueado else 0.0
        # Un salto grande de tiempo es la computadora suspendida.
        if dt >= AUSENCIA_S or self._bloqueado_s >= AUSENCIA_S:
            habia_tiempo = self.sentado_s > 0
            self.reiniciar()
            return "ausente" if habia_tiempo else None
        self.sentado_s += dt
        if self.sentado_s >= self.limite_s and not bloqueado and not en_reunion:
            self.estado = "pausa"
            return "pausa"
        return None

    def reiniciar(self) -> None:
        self.estado = "sentado"
        self.sentado_s = 0.0
        self._bloqueado_s = 0.0
        self.limite_s = self.cfg.minutos_sentado * 60.0

    def posponer(self) -> None:
        self.estado = "sentado"
        self.limite_s = self.sentado_s + self.cfg.minutos_posponer * 60.0

    def alternar(self) -> None:
        if self.estado == "sentado":
            self.estado = "detenido"
        elif self.estado == "detenido":
            self.estado = "sentado"

    def pausar_ya(self) -> None:
        self.estado = "pausa"

    def configurar(self, cfg: Config) -> None:
        """Aplica una configuración nueva sin perder el tiempo ya sentado."""
        self.cfg = cfg
        self.limite_s = cfg.minutos_sentado * 60.0


def _agregar_filas(ruta: Path, columnas: list[str], filas: list[list]) -> None:
    nuevo = not ruta.exists() or ruta.stat().st_size == 0
    with ruta.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(columnas)
        w.writerows(filas)


def _leer_filas(ruta: Path) -> list[dict[str, str]]:
    try:
        with ruta.open(newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    except OSError:
        return []


class Registro:
    """Historial en CSV: una fila por pausa terminada."""

    COLUMNAS = ["fecha", "hora", "tipo", "minutos_sentado", "minutos_activo", "id", "detalle"]

    def __init__(self, ruta: Path):
        self.ruta = ruta

    def agregar(self, tipo: str, sentado_s: float, activo_s: float, id_: str = "", detalle: str = "",
                ahora: datetime | None = None) -> None:
        """`tipo` es "entrenamiento" o "corta"."""
        ahora = ahora or datetime.now()
        _agregar_filas(self.ruta, self.COLUMNAS, [[
            ahora.date().isoformat(), ahora.strftime("%H:%M:%S"), tipo, round(sentado_s / 60), round(activo_s / 60),
            id_, detalle]])

    def filas(self) -> list[dict[str, str]]:
        return _leer_filas(self.ruta)

    def ultimo_entrenamiento(self) -> str | None:
        ids = [f.get("id") for f in self.filas() if f.get("tipo") == "entrenamiento"]
        return ids[-1] if ids else None

    def del_dia(self, dia: date | None = None) -> tuple[int, str | None]:
        """(pausas del día, nombre del último entrenamiento del día o None)."""
        dia_iso = (dia or date.today()).isoformat()
        filas = [f for f in self.filas() if f.get("fecha") == dia_iso]
        entrenos = [f.get("detalle") or "" for f in filas if f.get("tipo") == "entrenamiento"]
        return len(filas), entrenos[-1] if entrenos else None


@dataclass(frozen=True)
class Hecho:
    """Un ejercicio terminado. `segundos` trae el tiempo medido de cada serie; vacío si no se midió, 0 si falló."""
    paso: Paso
    reps: int
    series: int = 1
    segundos: tuple[int, ...] = ()


class Repeticiones:
    """Lo que hiciste de cada ejercicio, en CSV. La última anotación es la siguiente sugerencia."""

    COLUMNAS = ["fecha", "hora", "tipo", "ejercicio", "sugeridas", "hechas", "unidad", "series", "segundos"]

    def __init__(self, ruta: Path):
        self.ruta = ruta

    def agregar(self, corta: bool, hechos: list[Hecho], ahora: datetime | None = None) -> None:
        ahora = ahora or datetime.now()
        self._agregar_columnas_nuevas()
        _agregar_filas(self.ruta, self.COLUMNAS, [
            [ahora.date().isoformat(), ahora.strftime("%H:%M:%S"), "corta" if corta else "entrenamiento",
             h.paso.nombre, h.paso.reps, h.reps, h.paso.unidad, h.series,
             ";".join(str(n or "") for n in h.segundos) if h.reps else ""] for h in hechos])

    def _agregar_columnas_nuevas(self) -> None:
        """Un archivo de una versión anterior conserva sus filas y recibe las columnas que falten, vacías."""
        filas = self.filas()
        if not filas or set(self.COLUMNAS) <= set(filas[0]):
            return
        tmp = self.ruta.with_suffix(".tmp")
        with tmp.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, self.COLUMNAS, restval="", extrasaction="ignore")
            w.writeheader()
            w.writerows(filas)
        os.replace(tmp, self.ruta)

    def filas(self) -> list[dict[str, str]]:
        return _leer_filas(self.ruta)

    def marcas(self) -> dict[tuple[str, bool], int]:
        """Última cantidad por (ejercicio, corta). Un 0 es que no lo hiciste, y no cambia la sugerencia."""
        marcas = {}
        for f in self.filas():
            hechas = f.get("hechas") or ""
            if hechas.isdecimal() and 0 < int(hechas) <= MAX_REPS:
                marcas[f.get("ejercicio") or "", f.get("tipo") == "corta"] = int(hechas)
        return marcas
