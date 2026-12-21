"""Entrenamientos de cuerpo completo (15 min o menos) y pausas cortas.

Para cambiar o agregar ejercicios, edita GRUPOS: cada entrenamiento toma uno de cada grupo.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

NIVELES = ("intermedio", "avanzado")
MAX_MINUTOS = 15
CALENTAR_S, CAMBIO_S, TRABAJO_MINIMO_S = 60, 12, 30
FACTOR_PIERNA = 3           # la pierna lleva el triple de repeticiones que el brazo
SESIONES = 6
TROTE_MAXIMO_S = 360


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

    def texto(self, reps: int, mancuernas: bool, series: int = 1) -> str:
        nombre = self.nombre + (" con mancuernas" if self.carga and mancuernas else "")
        return (f"{nombre}: " + (f"{series} × " if series > 1 else "") + str(reps)
                + (f" por {self.lado}" if self.por_lado else ""))

    def reps(self, nivel: str, corta: bool = False) -> int:
        """Repeticiones por serie, y por pierna o brazo si es por_lado."""
        intermedio, avanzado = (6, 10) if self.requiere == "barra" else (8, 10) if self.por_lado else (12, 15)
        base = avanzado if nivel == "avanzado" else intermedio
        if corta:
            base = base * 2 // 3
        return base * FACTOR_PIERNA if self.pierna else base

    def segundos(self, nivel: str) -> int:
        """Tiempo de una serie en la guía, redondeado hacia arriba a 5 s."""
        total = self.reps(nivel) * (2 if self.por_lado else 1) * self.ritmo_s
        return max(TRABAJO_MINIMO_S, math.ceil(total / 5) * 5)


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
class Fase:
    texto: str
    segundos: int
    ejercicio: int | None = None    # posición en `Entrenamiento.ejercicios`


@dataclass(frozen=True)
class Entrenamiento:
    id: str
    nombre: str
    ejercicios: tuple[str, ...]
    claves: tuple[str, ...]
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


def _elegir(numero: int, grupos, barra: bool, mancuernas: bool) -> list[Ejercicio]:
    listas = [_disponibles(g, barra, mancuernas) for g in grupos]
    return [lista[numero % len(lista)] for lista in listas]


def _series(elegidos: list[Ejercicio], nivel: str, disponible_s: int) -> list[int]:
    """Una serie de cada ejercicio y una segunda, por orden de PRIORIDAD, de los que quepan en el tiempo."""
    series = [1] * len(elegidos)
    libre = disponible_s - _duracion(elegidos, nivel)
    grupos = list(GRUPOS)
    for grupo in PRIORIDAD:
        i = grupos.index(grupo)
        costo = elegidos[i].segundos(nivel) + CAMBIO_S
        if costo <= libre:
            series[i] = 2
            libre -= costo
    return series


def _duracion(elegidos: list[Ejercicio], nivel: str) -> int:
    return sum(e.segundos(nivel) + CAMBIO_S for e in elegidos) - CAMBIO_S


def _circuito(elegidos: list[Ejercicio], series: list[int], nivel: str) -> list[Fase]:
    orden = [(i, vuelta) for vuelta in (1, 2) for i in range(len(elegidos)) if series[i] >= vuelta]
    fases = []
    for i, vuelta in orden:
        if fases:
            fases.append(Fase("Cambia, sigue el marcado", CAMBIO_S, i))
        fases.append(Fase(f"Serie {vuelta} de {series[i]}", elegidos[i].segundos(nivel), i))
    return fases


def catalogo(nivel: str, barra: bool, correr: bool, mancuernas: bool) -> list[Entrenamiento]:
    """Entrenamientos en el orden en que rotan. Todos trabajan los siete grupos."""
    maximo = MAX_MINUTOS * 60
    lista = []

    def agregar(id_: str, nombre: str, elegidos: list[Ejercicio], series: list[int], inicio: list[Fase],
                previo: str = "") -> None:
        lista.append(Entrenamiento(
            id_, nombre,
            tuple(e.texto(e.reps(nivel), mancuernas, n) for e, n in zip(elegidos, series)),
            tuple(e.clave for e in elegidos),
            tuple(inicio + _circuito(elegidos, series, nivel)), previo))

    for n in range(SESIONES):
        elegidos = _elegir(n, GRUPOS, barra, mancuernas)
        agregar(f"completo_{n + 1}", f"Cuerpo completo {n + 1}", elegidos,
                _series(elegidos, nivel, maximo - CALENTAR_S),
                [Fase("Calienta: sentadillas y círculos de brazos", CALENTAR_S)])
        if n == 2 and correr:
            elegidos = _elegir(n + 3, GRUPOS, barra, mancuernas)
            # El trote usa lo que deje libre una serie de cada ejercicio, en minutos cerrados.
            trote = min(TROTE_MAXIMO_S, (maximo - CALENTAR_S - _duracion(elegidos, nivel)) // 60 * 60)
            agregar("carrera", "Correr y cuerpo completo", elegidos, [1] * len(elegidos),
                    [Fase("Camina rápido", CALENTAR_S), Fase("Trota suave y regresa", trote)],
                    f"Primero: 1 min caminando y {trote // 60} min trotando")
    return lista


_ORDEN = [e.id for e in catalogo("intermedio", True, True, True)]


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


def pausa_corta(numero: int, nivel: str, barra: bool, mancuernas: bool) -> list[str]:
    """Una vuelta de pierna, bíceps, tríceps y abdomen, con menos repeticiones que en el entrenamiento."""
    return [e.texto(e.reps(nivel, corta=True), mancuernas) for e in _elegir(numero, GRUPOS_PAUSA, barra, mancuernas)]
