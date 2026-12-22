"""Genera mis-ejercicios.md: ajustes, progreso e historial, legible para ti o para cualquier IA sin más contexto."""
from __future__ import annotations

import os
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from entrenamientos import GRUPOS, MAX_MINUTOS
from nucleo import Config, Registro, Repeticiones

DIAS_HISTORIAL = 60
TIPOS = {"corta": "Pausa corta", "entrenamiento": "Entrenamiento"}
_GRUPO_DE = {e.nombre_con(con): grupo for grupo, lista in GRUPOS.items() for e in lista for con in (True, False)}

GUIA = f"""## Cómo leer este archivo

- Lo genera la app Pausas activas a partir de `registro.csv` y `repeticiones.csv`. No lo edites: se vuelve a escribir.
- Objetivo: no pasar mucho tiempo sentado. La app avisa cada cierto tiempo y propone un **entrenamiento** de cuerpo
  completo al día ({MAX_MINUTOS} min o menos) y, en los demás avisos, una **pausa corta** de una serie por ejercicio.
- Las repeticiones son **por serie**. "Por pierna" o "por brazo" es la cantidad de cada lado, así que el total es el doble.
- **Sugeridas** es lo que pidió la app; **hechas**, lo que anotó la persona. Lo hecho pasa a ser la siguiente sugerencia de
  ese ejercicio. Un 0 es que no lo hizo y no cambia la sugerencia.
- La primera sugerencia de cada ejercicio es una estimación según el nivel; en pierna es el triple que en brazo.
- El peso usado, el esfuerzo percibido y las molestias **no se registran**. Pregúntalos antes de recomendar más carga.
- El **tiempo** de cada ejercicio es real: desde que empieza la serie hasta que la persona marca que terminó. No incluye
  el cambio de ejercicio. "Sin dato" es que no se midió; nunca se rellena con el tiempo planeado.
- Los minutos activos van desde el aviso, o desde el inicio de la guía, hasta terminar. Son aproximados.
"""


def _tabla(columnas: list[str], filas: list[list]) -> str:
    lineas = ["| " + " | ".join(columnas) + " |", "|" + "---|" * len(columnas)]
    lineas += ["| " + " | ".join(str(c).replace("|", "/") for c in fila) + " |" for fila in filas]
    return "\n".join(lineas) + "\n"


def _entero(texto: str | None) -> int:
    return int(texto) if texto and texto.isdecimal() else 0


def _segundos(fila: dict) -> list[int]:
    """Tiempos medidos de cada serie; sin las que no se pudieron medir."""
    return [int(t) for t in (fila.get("segundos") or "").split(";") if t.isdecimal() and int(t) > 0]


def _promedio(fila: dict) -> str:
    """Segundos por serie en promedio, y por repetición contando ambos lados."""
    tiempos = _segundos(fila)
    reps = _entero(fila.get("hechas")) * (2 if fila.get("unidad") else 1)
    if not tiempos or not reps:
        return "sin dato"
    media = sum(tiempos) / len(tiempos)
    return f"{media:.0f} s ({media / reps:.1f} s por rep)"


def _anotaciones(repeticiones: Repeticiones) -> dict[tuple[str, str, str], dict[str, dict]]:
    """(fecha, hora, tipo) -> ejercicio -> fila. Si un guardado se repitió, queda la última."""
    sesiones: dict[tuple[str, str, str], dict[str, dict]] = defaultdict(dict)
    for f in repeticiones.filas():
        sesiones[f.get("fecha") or "", f.get("hora") or "", f.get("tipo") or ""][f.get("ejercicio") or ""] = f
    return sesiones


def _ajustes(cfg: Config) -> str:
    equipo = [n for n, hay in (("mancuernas (peso sin registrar)", cfg.mancuernas), ("barra para pull-ups", cfg.barra),
                               ("puede salir a correr", cfg.correr)) if hay]
    return (f"## Ajustes actuales\n\n- Nivel: {cfg.nivel}\n- Equipo: {', '.join(equipo) or 'ninguno'}\n"
            f"- Aviso cada {cfg.minutos_sentado} min sentado\n")


def _por_ejercicio(sesiones) -> str:
    por = defaultdict(list)
    for (fecha, _, tipo), ejercicios in sorted(sesiones.items()):
        for nombre, f in ejercicios.items():
            por[nombre, tipo].append((fecha, _entero(f.get("hechas")), f.get("unidad") or "", _promedio(f)))
    orden = list(GRUPOS)
    filas = []
    for (nombre, tipo), veces in por.items():
        hechas = [v for v in veces if v[1] > 0]
        if not hechas:
            continue
        grupo = _GRUPO_DE.get(nombre, "Otro")
        filas.append((orden.index(grupo) if grupo in orden else len(orden), nombre, tipo, [
            grupo, nombre, TIPOS.get(tipo, tipo), len(hechas), f"{hechas[0][1]} ({hechas[0][0]})",
            f"{hechas[-1][1]} ({hechas[-1][0]})", max(v[1] for v in hechas), hechas[-1][2] or "en total",
            next((f"{v[3]}, {v[0]}" for v in reversed(hechas) if v[3] != "sin dato"), "sin dato")]))
    if not filas:
        return "## Progreso por ejercicio\n\nTodavía no hay repeticiones anotadas.\n"
    filas.sort(key=lambda f: f[:3])
    return ("## Progreso por ejercicio\n\nRepeticiones hechas por serie. La última es también la próxima sugerencia.\n\n"
            + _tabla(["Grupo", "Ejercicio", "Tipo", "Veces", "Primera", "Última", "Máximo", "Se cuenta", "Último tiempo por serie"],
                     [f[3] for f in filas]))


def _por_dia(pausas: list[dict], sesiones, desde: str) -> str:
    """Pausas y repeticiones totales por grupo muscular, contando series y ambos lados."""
    dias = defaultdict(lambda: {"corta": 0, "entrenamiento": 0, "min": 0, "grupos": defaultdict(int)})
    for f in pausas:
        d = dias[f.get("fecha") or ""]
        if f.get("tipo") in TIPOS:
            d[f["tipo"]] += 1
        d["min"] += _entero(f.get("minutos_activo"))
    for (fecha, _, _tipo), ejercicios in sesiones.items():
        for nombre, f in ejercicios.items():
            lados = 2 if (f.get("unidad") or "").startswith("por ") else 1
            total = _entero(f.get("hechas")) * lados * (_entero(f.get("series")) or 1)
            dias[fecha]["grupos"][_GRUPO_DE.get(nombre, "Otro")] += total
    filas = [[fecha, d["entrenamiento"], d["corta"], d["min"], *(d["grupos"][g] or "-" for g in GRUPOS)]
             for fecha, d in sorted(dias.items(), reverse=True) if fecha >= desde]
    if not filas:
        return "## Resumen por día\n\nTodavía no hay pausas registradas.\n"
    return ("## Resumen por día\n\nLas columnas de grupos son repeticiones totales anotadas: series por ambos lados. "
            "Un guion es que no se anotó nada, no que no se entrenó.\n\n"
            + _tabla(["Fecha", "Entrenamientos", "Pausas cortas", "Min activos", *GRUPOS], filas))


def _tiempo(fila: dict) -> str:
    tiempos = _segundos(fila)
    if len(tiempos) < 2:
        return _promedio(fila)
    return " + ".join(f"{t} s" for t in tiempos) + f", promedio {_promedio(fila)}"


def _historial(pausas: list[dict], sesiones, desde: str) -> str:
    partes = ["## Historial\n"]
    dia = None
    for f in reversed(pausas):
        fecha, hora, tipo = f.get("fecha") or "", f.get("hora") or "", f.get("tipo") or ""
        if fecha < desde:
            break
        if fecha != dia:
            partes.append(f"### {fecha}\n")
            dia = fecha
        detalle = f.get("detalle") or ""
        ejercicios = {} if detalle == "Caminata" else sesiones.get((fecha, hora, tipo), {})
        titulo = f"**{hora[:5]} · {TIPOS.get(tipo, tipo)}**"
        if tipo == "entrenamiento" or detalle == "Caminata":
            titulo += f" · {detalle}"
        lineas = [f"- {titulo} · tras {f.get('minutos_sentado')} min sentado, {f.get('minutos_activo')} min activos"]
        for nombre, r in ejercicios.items():
            series = _entero(r.get("series"))
            unidad = f" {r['unidad']}" if r.get("unidad") else ""
            lineas.append(f"  - {nombre}: {f'{series} × ' if series > 1 else ''}{r.get('hechas')}{unidad} "
                          f"(sugeridas {r.get('sugeridas')}) · tiempo: {_tiempo(r)}")
        if not ejercicios and detalle != "Caminata":
            lineas.append("  - Repeticiones sin anotar." + (f" La app sugirió: {detalle}" if tipo == "corta" else ""))
        partes.append("\n".join(lineas) + "\n")
    if dia is None:
        partes.append("Sin pausas en este periodo.\n")
    return "\n".join(partes)


def generar(cfg: Config, registro: Registro, repeticiones: Repeticiones, ahora: datetime | None = None) -> str:
    ahora = ahora or datetime.now()
    desde = (ahora.date() - timedelta(days=DIAS_HISTORIAL)).isoformat()
    pausas, sesiones = registro.filas(), _anotaciones(repeticiones)
    return "\n".join([
        f"# Mis ejercicios\n\nActualizado: {ahora:%Y-%m-%d %H:%M}. Por día e historial: últimos {DIAS_HISTORIAL} días; "
        "progreso por ejercicio: todo.\n",
        GUIA, _ajustes(cfg), _por_ejercicio(sesiones), _por_dia(pausas, sesiones, desde),
        _historial(pausas, sesiones, desde)])


def escribir(ruta: Path, texto: str) -> None:
    tmp = ruta.with_suffix(".tmp")
    tmp.write_text(texto, encoding="utf-8")
    os.replace(tmp, ruta)
