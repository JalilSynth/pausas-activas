"""Entrenamientos de cuerpo completo (15 min o menos) y pausas cortas.

Para cambiar o agregar ejercicios, edita GRUPOS: cada entrenamiento toma uno de cada grupo.
"""
from __future__ import annotations

from dataclasses import dataclass

NIVELES = ("intermedio", "avanzado")
MAX_MINUTOS = 15
VUELTAS = 2
TRABAJO_S, CAMBIO_S = 45, 15
SESIONES = 6


@dataclass(frozen=True)
class Ejercicio:
    nombre: str
    clave: str                  # cómo hacerlo, en una línea
    por_lado: bool = False
    requiere: str = ""          # "", "mancuernas", "barra" o "sin_mancuernas"
    carga: bool = False         # se le agregan mancuernas si las hay

    def texto(self, reps: int, mancuernas: bool) -> str:
        nombre = self.nombre + (" con mancuernas" if self.carga and mancuernas else "")
        return f"{nombre}: {reps}" + (" por lado" if self.por_lado else "")


_E = Ejercicio
GRUPOS: dict[str, tuple[Ejercicio, ...]] = {
    "Cuádriceps": (
        _E("Step-ups", "Sube a una silla firme o escalón empujando con el talón de arriba.", True, carga=True),
        _E("Desplantes agachado", "Haz los desplantes sin subir del todo: la cadera se queda baja.", True, carga=True),
        _E("Sentadillas", "Pies al ancho de hombros, baja hasta donde mantengas la espalda recta.", carga=True),
        _E("Sentadillas búlgaras", "Pie de atrás sobre una silla. Baja recto.", True, carga=True),
        _E("Sentadillas con pausa", "Aguanta 2 s abajo antes de subir.", carga=True),
        _E("Desplantes hacia atrás", "Paso largo atrás, rodilla casi al piso.", True, carga=True),
    ),
    "Bíceps": (
        _E("Curl concentrado", "Sentado, codo apoyado en el muslo. Baja lento.", True, "mancuernas"),
        _E("Curl martillo", "Palmas mirándose, codos quietos.", requiere="mancuernas"),
        _E("Curl con mancuernas", "Palmas arriba, sin balancearte.", requiere="mancuernas"),
        _E("Chin-ups", "Palmas hacia ti. Completa con bajadas lentas si no salen todas.", requiere="barra"),
        _E("Curl con mochila cargada", "Tómala del asa superior, codos quietos.", requiere="sin_mancuernas"),
    ),
    "Glúteo y femoral": (
        _E("Peso muerto rumano", "Cadera atrás, espalda recta, rodillas apenas dobladas.", carga=True),
        _E("Puente de glúteo a una pierna", "Talón cerca de la cadera, aprieta arriba 1 s.", True),
        _E("Peso muerto a una pierna", "Espalda recta; apóyate en la pared si pierdes equilibrio.", True, carga=True),
        _E("Hip thrust en el sillón", "Hombros sobre el asiento, sube hasta alinear el tronco.", carga=True),
    ),
    "Tríceps": (
        _E("Push-ups diamante", "Manos juntas bajo el pecho. Apoya rodillas si hace falta."),
        _E("Patada de tríceps", "Tronco inclinado, codo pegado; estira por completo.", requiere="mancuernas"),
        _E("Extensión sobre la cabeza", "Una mancuerna con ambas manos, codos al frente.", requiere="mancuernas"),
        _E("Fondos en silla firme", "Silla contra la pared; baja solo hasta donde el hombro no moleste."),
    ),
    "Espalda": (
        _E("Pull-ups", "Palmas al frente. Completa con bajadas lentas si no salen todas.", requiere="barra"),
        _E("Remo a una mano", "Apoya la otra mano, lleva el codo a la cadera.", True, "mancuernas"),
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
        _E("Elevaciones de piernas", "Acostado, espalda baja pegada al piso."),
        _E("Sit-ups", "Sube completo y baja lento."),
        _E("Crunch de bicicleta", "Codo hacia la rodilla contraria, lento.", True),
        _E("Rodillas al pecho colgado", "Sin balancearte, baja lento.", requiere="barra"),
    ),
}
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
    vueltas: int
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


def _reps(e: Ejercicio, nivel: str) -> int:
    if e.requiere == "barra":
        return 10 if nivel == "avanzado" else 6
    if e.por_lado:
        return 10 if nivel == "avanzado" else 8
    return 15 if nivel == "avanzado" else 12


def _circuito(cuantos: int, vueltas: int) -> list[Fase]:
    fases = []
    for vuelta in range(1, vueltas + 1):
        for i in range(cuantos):
            fases.append(Fase(f"Vuelta {vuelta} de {vueltas}", TRABAJO_S, i))
            fases.append(Fase("Cambia, sigue el marcado", CAMBIO_S, (i + 1) % cuantos))
    return fases[:-1]       # tras el último ejercicio no hay cambio


def catalogo(nivel: str, barra: bool, correr: bool, mancuernas: bool) -> list[Entrenamiento]:
    """Entrenamientos en el orden en que rotan. Todos trabajan los siete grupos."""
    lista = []

    def agregar(id_: str, nombre: str, numero: int, vueltas: int, inicio: list[Fase],
                previo: str = "") -> None:
        elegidos = _elegir(numero, GRUPOS, barra, mancuernas)
        lista.append(Entrenamiento(
            id_, nombre, vueltas,
            tuple(e.texto(_reps(e, nivel), mancuernas) for e in elegidos),
            tuple(e.clave for e in elegidos),
            tuple(inicio + _circuito(len(elegidos), vueltas)), previo))

    calentar = [Fase("Calienta: sentadillas y círculos de brazos", 60)]
    for n in range(SESIONES):
        agregar(f"completo_{n + 1}", f"Cuerpo completo {n + 1}", n, VUELTAS, calentar)
        if n == 2 and correr:
            agregar("carrera", "Correr y cuerpo completo", n + 3, 1,
                    [Fase("Camina rápido", 60), Fase("Trota suave y regresa", 360)],
                    "Primero: 1 min caminando y 6 min trotando")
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
    return [e.texto(_reps(e, nivel) * 2 // 3, mancuernas) for e in _elegir(numero, GRUPOS_PAUSA, barra, mancuernas)]
