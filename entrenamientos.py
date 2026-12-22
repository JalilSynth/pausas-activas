"""Entrenamientos de cuerpo completo (15 min o menos) y pausas cortas.

Para cambiar o agregar ejercicios, edita GRUPOS: cada entrenamiento toma uno de cada grupo.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

NIVELES = ("intermedio", "avanzado")
MAX_MINUTOS = 15
CALENTAR_S, CAMBIO_S, TRABAJO_MINIMO_S = 60, 12, 30
FACTOR_PIERNA = 3           # la pierna lleva el triple de repeticiones que el brazo
SESIONES = 6
TROTE_MINIMO_S, TROTE_MAXIMO_S = 120, 360
MAX_REPS = 150


@dataclass(frozen=True)
class Ejercicio:
    nombre: str
    clave: str                  # cómo hacerlo, en una línea
    por_lado: bool = False
    requiere: str = ""          # "", "mancuernas", "barra" o "sin_mancuernas"
    carga: bool = False         # se le agregan mancuernas si las hay
    lado: str = "lado"          # "pierna", "brazo" o "lado": cómo se lee cuando es por_lado
    pierna: bool = False        # lleva FACTOR_PIERNA
    ritmo_s: float = 2.6        # segundos por repetición (estimación propia)

    def nombre_con(self, mancuernas: bool) -> str:
        return self.nombre + (" con mancuernas" if self.carga and mancuernas else "")

    @property
    def unidad(self) -> str:
        return f"por {self.lado}" if self.por_lado else ""

    def reps_iniciales(self, nivel: str, corta: bool) -> int:
        """Punto de partida por serie (y por pierna o brazo), antes de saber cuántas haces tú."""
        intermedio, avanzado = (6, 10) if self.requiere == "barra" else (8, 10) if self.por_lado else (12, 15)
        base = avanzado if nivel == "avanzado" else intermedio
        if corta:
            base = base * 2 // 3
        return base * FACTOR_PIERNA if self.pierna else base

    def segundos(self, reps: int) -> int:
        """Tiempo de una serie en la guía, redondeado hacia arriba a 5 s."""
        total = reps * (2 if self.por_lado else 1) * self.ritmo_s
        return max(TRABAJO_MINIMO_S, math.ceil(total / 5) * 5)


class Metas:
    """Repeticiones sugeridas: las últimas que anotaste de cada ejercicio o, si no hay, las iniciales.

    `marcas` va de (nombre mostrado, corta) a repeticiones. El entrenamiento y la pausa corta se corrigen por separado;
    mientras uno no tenga marca, se calcula a partir del otro.
    """

    def __init__(self, nivel: str = "intermedio", marcas: dict[tuple[str, bool], int] | None = None):
        self.nivel = nivel
        self.marcas = marcas or {}

    def reps(self, e: Ejercicio, nombre: str, corta: bool = False) -> int:
        if (nombre, corta) in self.marcas:
            return self.marcas[nombre, corta]
        if (nombre, not corta) in self.marcas:
            otra = self.marcas[nombre, not corta]
            return min(MAX_REPS, max(1, round(otra * 2 / 3 if corta else otra * 3 / 2)))
        return e.reps_iniciales(self.nivel, corta)


_E = Ejercicio


def _P(nombre: str, clave: str, por_lado: bool = False, carga: bool = False, ritmo_s: float = 2.2) -> Ejercicio:
    return Ejercicio(nombre, clave, por_lado, carga=carga, lado="pierna", pierna=True, ritmo_s=ritmo_s)


GRUPOS: dict[str, tuple[Ejercicio, ...]] = {
    "Cuádriceps": (
        _P("Step-ups", "Sube a una silla firme o escalón empujando con el talón de arriba.", True, carga=True),
        _P("Desplantes agachado", "Haz los desplantes sin subir del todo: la cadera se queda baja.", True, carga=True),
        _P("Sentadillas", "Pies al ancho de hombros, baja hasta donde mantengas la espalda recta.", carga=True),
        _P("Sentadillas búlgaras", "Pie de atrás sobre una silla. Baja recto.", True, carga=True),
        _P("Sentadillas con pausa", "Aguanta 2 s abajo antes de subir.", carga=True),
        _P("Desplantes hacia atrás", "Paso largo atrás, rodilla casi al piso.", True, carga=True),
    ),
    "Bíceps": (
        _E("Curl concentrado", "Sentado, codo apoyado en el muslo. Baja lento.", True, "mancuernas", lado="brazo"),
        _E("Curl martillo", "Palmas mirándose, codos quietos.", requiere="mancuernas"),
        _E("Curl con mancuernas", "Palmas arriba, sin balancearte.", requiere="mancuernas"),
        _E("Chin-ups", "Palmas hacia ti. Completa con bajadas lentas si no salen todas.", requiere="barra"),
        _E("Curl con mochila cargada", "Tómala del asa superior, codos quietos.", requiere="sin_mancuernas"),
    ),
    "Glúteo y femoral": (
        _P("Peso muerto rumano", "Cadera atrás, espalda recta, rodillas apenas dobladas.", carga=True),
        _P("Puente de glúteo a una pierna", "Talón cerca de la cadera, aprieta arriba 1 s.", True),
        _P("Peso muerto a una pierna", "Espalda recta; apóyate en la pared si pierdes equilibrio.", True, carga=True),
        _P("Hip thrust en el sillón", "Hombros sobre el asiento, sube hasta alinear el tronco.", carga=True),
    ),
    "Tríceps": (
        _E("Push-ups diamante", "Manos juntas bajo el pecho. Apoya rodillas si hace falta."),
        _E("Patada de tríceps", "Tronco inclinado, codo pegado; estira por completo.", requiere="mancuernas"),
        _E("Extensión sobre la cabeza", "Una mancuerna con ambas manos, codos al frente.", requiere="mancuernas"),
        _E("Fondos en silla firme", "Silla contra la pared; baja solo hasta donde el hombro no moleste."),
    ),
    "Espalda": (
        _E("Pull-ups", "Palmas al frente. Completa con bajadas lentas si no salen todas.", requiere="barra"),
        _E("Remo a una mano", "Apoya la otra mano, lleva el codo a la cadera.", True, "mancuernas", lado="brazo"),
        _E("Remo con mochila cargada", "Tronco inclinado, espalda recta.", requiere="sin_mancuernas"),
        _E("Superman", "Boca abajo, levanta brazos y piernas 1 s.", requiere="sin_mancuernas"),
    ),
    "Pecho y hombro": (
        _E("Push-ups", "Cuerpo recto, pecho cerca del piso."),
        _E("Press de hombro", "De pie, abdomen firme, sin arquear la espalda.", requiere="mancuernas"),
        _E("Pike push-ups", "Cadera alta, cabeza hacia el piso entre las manos."),
        _E("Press en el piso", "Acostado, baja hasta tocar con los codos.", requiere="mancuernas"),
    ),
    "Abdomen": (
        _E("Crunches", "Despega los omóplatos, sin jalar el cuello."),
        _P("Elevaciones de piernas", "Acostado, alterna una y otra; espalda baja pegada al piso.", True, ritmo_s=1.5),
        _E("Sit-ups", "Sube completo y baja lento."),
        _E("Crunch de bicicleta", "Codo hacia la rodilla contraria, lento.", True),
        _E("Rodillas al pecho colgado", "Sin balancearte, baja lento.", requiere="barra"),
    ),
}
PRIORIDAD = ("Cuádriceps", "Bíceps", "Tríceps", "Abdomen", "Glúteo y femoral", "Espalda", "Pecho y hombro")
GRUPOS_PAUSA = ("Cuádriceps", "Bíceps", "Tríceps", "Abdomen")


@dataclass(frozen=True)
class Paso:
    """Un ejercicio ya elegido, con sus repeticiones sugeridas."""
    grupo: str
    nombre: str
    reps: int
    unidad: str                 # "por pierna", "por brazo", "por lado" o ""
    clave: str
    segundos: int
    series: int = 1

    @property
    def texto(self) -> str:
        return (f"{self.nombre}: " + (f"{self.series} × " if self.series > 1 else "") + str(self.reps)
                + (f" {self.unidad}" if self.unidad else ""))


@dataclass(frozen=True)
class Fase:
    texto: str
    segundos: int
    ejercicio: int | None = None    # posición en `Entrenamiento.pasos`
    medir: bool = False             # es una serie: se registra cuánto tardas
    espera: bool = False            # no avanza sola al acabarse el tiempo; la terminas tú


@dataclass(frozen=True)
class Entrenamiento:
    id: str
    nombre: str
    pasos: tuple[Paso, ...]
    fases: tuple[Fase, ...]
    previo: str = ""            # lo que va antes del circuito, si no es solo calentar

    @property
    def segundos(self) -> int:
        return sum(f.segundos for f in self.fases)

    @property
    def minutos(self) -> int:
        return round(self.segundos / 60)


def _disponibles(grupo: str, barra: bool, mancuernas: bool) -> list[Ejercicio]:
    hay = {"": True, "barra": barra, "mancuernas": mancuernas, "sin_mancuernas": not mancuernas}
    return [e for e in GRUPOS[grupo] if hay[e.requiere]]


def _elegir(numero: int, grupos, metas: Metas, barra: bool, mancuernas: bool, corta: bool = False) -> list[Paso]:
    pasos = []
    for grupo in grupos:
        lista = _disponibles(grupo, barra, mancuernas)
        e = lista[numero % len(lista)]
        nombre = e.nombre_con(mancuernas)
        reps = metas.reps(e, nombre, corta)
        pasos.append(Paso(grupo, nombre, reps, e.unidad, e.clave, e.segundos(reps)))
    return pasos


def _duracion(pasos: list[Paso]) -> int:
    return sum(p.segundos + CAMBIO_S for p in pasos) - CAMBIO_S


def _recortar(pasos: list[Paso], limite_s: int) -> list[Paso]:
    """Si con tus repeticiones una serie de todo ya no cabe, deja fuera los grupos de menor prioridad."""
    pasos = list(pasos)
    for grupo in reversed(PRIORIDAD):
        if _duracion(pasos) <= limite_s or len(pasos) == 1:
            break
        pasos = [p for p in pasos if p.grupo != grupo]
    return pasos


def _con_segunda_serie(pasos: list[Paso], limite_s: int) -> list[Paso]:
    """Agrega una segunda serie, por orden de PRIORIDAD, a los que quepan en el tiempo."""
    libre = limite_s - _duracion(pasos)
    dobles = set()
    for p in sorted(pasos, key=lambda p: PRIORIDAD.index(p.grupo)):
        if p.segundos + CAMBIO_S <= libre:
            dobles.add(p.grupo)
            libre -= p.segundos + CAMBIO_S
    return [replace(p, series=2) if p.grupo in dobles else p for p in pasos]


def _circuito(pasos: list[Paso]) -> list[Fase]:
    fases = []
    for vuelta in (1, 2):
        for i, p in enumerate(pasos):
            if p.series < vuelta:
                continue
            if fases:
                fases.append(Fase("Cambia, sigue el marcado", CAMBIO_S, i))
            fases.append(Fase(f"Serie {vuelta} de {p.series}", p.segundos, i, medir=True, espera=True))
    return fases


def catalogo(metas: Metas, barra: bool, correr: bool, mancuernas: bool) -> list[Entrenamiento]:
    """Entrenamientos en el orden en que rotan. Todos trabajan los siete grupos mientras quepan en el tiempo."""
    limite = MAX_MINUTOS * 60 - CALENTAR_S
    lista = []
    for n in range(SESIONES):
        pasos = _con_segunda_serie(_recortar(_elegir(n, GRUPOS, metas, barra, mancuernas), limite), limite)
        lista.append(Entrenamiento(
            f"completo_{n + 1}", f"Cuerpo completo {n + 1}", tuple(pasos),
            (Fase("Calienta: sentadillas y círculos de brazos", CALENTAR_S), *_circuito(pasos))))
        if n == 2 and correr:
            pasos = _recortar(_elegir(n + 3, GRUPOS, metas, barra, mancuernas), limite - TROTE_MINIMO_S)
            # El trote usa lo que deje libre una serie de cada ejercicio, en minutos cerrados.
            trote = min(TROTE_MAXIMO_S, (limite - _duracion(pasos)) // 60 * 60)
            lista.append(Entrenamiento(
                "carrera", "Correr y cuerpo completo", tuple(pasos),
                (Fase("Camina rápido", CALENTAR_S), Fase("Trota suave y regresa", trote, espera=True), *_circuito(pasos)),
                f"Primero: 1 min caminando y {trote // 60} min trotando"))
    return lista


_ORDEN = [e.id for e in catalogo(Metas(), True, True, True)]


def siguiente(disponibles: list[Entrenamiento], ultimo_id: str | None) -> Entrenamiento:
    """El que sigue en la rotación después de `ultimo_id`, saltando los no disponibles."""
    if ultimo_id not in _ORDEN:
        return disponibles[0]
    por_id = {e.id: e for e in disponibles}
    desde = _ORDEN.index(ultimo_id)
    for salto in range(1, len(_ORDEN) + 1):
        candidato = _ORDEN[(desde + salto) % len(_ORDEN)]
        if candidato in por_id:
            return por_id[candidato]
    return disponibles[0]


def pausa_corta(numero: int, metas: Metas, barra: bool, mancuernas: bool) -> list[Paso]:
    """Una vuelta de pierna, bíceps, tríceps y abdomen, con menos repeticiones que en el entrenamiento."""
    return _elegir(numero, GRUPOS_PAUSA, metas, barra, mancuernas, corta=True)


def circuito_corto(pasos: list[Paso]) -> Entrenamiento:
    """La pausa corta con la misma guía que un entrenamiento, sin calentamiento."""
    return Entrenamiento("", "Pausa corta", tuple(pasos), tuple(_circuito(pasos)))
