"""Catálogo de entrenamientos (15 min o menos) y pausas cortas. Para cambiar o agregar rutinas, edita aquí."""
from __future__ import annotations

from dataclasses import dataclass

NIVELES = ("intermedio", "avanzado")
MAX_MINUTOS = 15

Fase = tuple[str, int]      # (texto, segundos)


@dataclass(frozen=True)
class Entrenamiento:
    id: str
    nombre: str
    ejercicios: tuple[str, ...]
    fases: tuple[Fase, ...]

    @property
    def segundos(self) -> int:
        return sum(s for _, s in self.fases)

    @property
    def minutos(self) -> int:
        return round(self.segundos / 60)


def _rondas(cuantas: int, minutos: int) -> tuple[Fase, ...]:
    """Cada ronda empieza a tiempo fijo: lo que sobra es descanso, y así la duración no se alarga."""
    return (("Calienta: versión fácil de cada ejercicio", 120),
            *((f"Ronda {i} de {cuantas}", minutos * 60) for i in range(1, cuantas + 1)))


def catalogo(nivel: str, barra: bool, correr: bool) -> list[Entrenamiento]:
    """Entrenamientos disponibles, en el orden en que rotan."""
    def n(intermedio: int, avanzado: int) -> int:
        return avanzado if nivel == "avanzado" else intermedio

    remo = f"{n(12, 15)} remos con mochila cargada"
    lista = [
        Entrenamiento("empuje_jalon", "Empuje y jalón", (
            f"{n(6, 10)} pull-ups" if barra else remo,
            f"{n(15, 25)} push-ups",
            f"{n(20, 30)} s de hollow hold",
        ), _rondas(4, 3)),
        Entrenamiento("carrera_suave", "Carrera suave", (
            "A un ritmo en el que puedas platicar",
        ), (("Camina rápido", 120), ("Trota suave", 720), ("Camina", 60))),
        Entrenamiento("piernas_core", "Piernas y core", (
            f"{n(8, 12)} sentadillas búlgaras por pierna",
            f"{n(10, 15)} puentes de glúteo a una pierna, por lado",
            f"{n(8, 12)} elevaciones de piernas " + ("colgado" if barra else "en el piso"),
        ), _rondas(4, 3)),
        Entrenamiento("jalon_hombro", "Jalón y hombro", (
            f"{n(5, 8)} chin-ups, bajando en 3 s" if barra else remo + ", bajando en 3 s",
            f"{n(8, 12)} pike push-ups",
            f"{n(30, 45)} s de plancha",
        ), _rondas(4, 3)),
        Entrenamiento("carrera_cambios", "Carrera con cambios", (
            "6 veces: 30 s rápido y 60 s suave",
            "Rápido, sin llegar a sprint máximo",
        ), (("Trota suave", 180),
            *(f for i in range(1, 7) for f in ((f"Rápido {i} de 6", 30), ("Suave", 60))),
            ("Camina", 120))),
        Entrenamiento("50_50_50", "50 / 50 / 50", (
            "10 sit-ups", "10 push-ups", "10 crunches",
        ), _rondas(5, 2)),
        Entrenamiento("circuito", "Circuito de 11 minutos", (
            "Ritmo exigente, 1 min cada ejercicio",
            "Marcha en tu lugar entre uno y otro",
        ), (("Jumping jacks suaves", 60),
            ("Burpees sin push-up", 60), ("Marcha", 60),
            ("Rodillas altas", 60), ("Marcha", 60),
            ("Zancadas con salto", 60), ("Marcha", 60),
            ("Rodillas altas", 60), ("Marcha", 60),
            ("Sentadillas con salto", 60), ("Marcha", 60))),
    ]
    return [e for e in lista if correr or not e.id.startswith("carrera")]


_ORDEN = [e.id for e in catalogo("intermedio", True, True)]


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


def pausa_corta(numero: int, barra: bool) -> str:
    """Alterna caminar 5 min con algo de fuerza o movilidad, lejos del fallo."""
    if numero % 2 == 0:
        return "Camina 5 minutos"
    opciones = [
        "20 sentadillas y 10 push-ups",
        "3 min de movilidad: hombros, cadera y espalda",
        "10 zancadas por pierna y 20 elevaciones de talón",
        "2 planchas de 40 s",
    ]
    if barra:
        opciones.insert(1, "3 pull-ups fáciles y 20 s colgado")
    return opciones[(numero // 2) % len(opciones)]
