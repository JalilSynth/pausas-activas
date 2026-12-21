# contexto.md · Pausas activas

Archivo de contexto vivo del proyecto (léelo al retomar el trabajo en un chat nuevo).

## Qué es
Cronómetro personal para Windows, aparte de Escriba. Avisa tras 30 min sentado y sugiere qué hacer: un entrenamiento
al día de 15 min o menos y pausas cortas el resto. Python con tkinter, sin dependencias.

Pensada para nivel intermedio o avanzado en calistenia.

## Estructura
- `pausas.pyw`: ventanas (principal, aviso, ajustes).
- `entrenamientos.py`: ejercicios por grupo muscular, rotación y pausas cortas.
- `nucleo.py`: cronómetro, configuración y registro CSV. Sin interfaz.
- `sistema.py`: Windows (bloqueo, micrófono en uso, sonido, inicio automático, instancia única).
- `tests/test_nucleo.py`: `python tests/test_nucleo.py`.
- `config.json`, `registro.csv` y `repeticiones.csv` se crean al usarlo; son datos personales, no van a un repo.

## Decisiones
- 30 min: ver evidencia en `README.md`.
- Cada entrenamiento y cada pausa corta llevan pierna, bíceps, tríceps y abdomen; el entrenamiento suma glúteo,
  espalda y pecho u hombro. Antes rotaban por zona y se descartó por dejar la pierna para otro día.
- Máximo 15 minutos: un entrenamiento al día, no en cada pausa.
- La pierna empieza con el triple de repeticiones que el brazo (`FACTOR_PIERNA`), en total por serie: 24 por pierna o 36 con
  las dos, contra 8 por brazo o 12 con los dos. Para caber en 15 min, el tiempo de cada serie sale de sus repeticiones
  y la segunda serie solo se agrega si cabe.
- Lo que se anota de cada ejercicio es su siguiente sugerencia, hacia arriba o hacia abajo, sin progresión automática. El
  entrenamiento y la pausa corta se corrigen por separado; si uno no tiene dato, se calcula del otro (`Metas`).
- Equipo opcional: mancuernas, barra y salir a correr. Sin él, cada grupo conserva al menos un ejercicio.
- El aviso no aparece con el micrófono en uso, para no interrumpir reuniones.

## Reglas del dueño
- Mantener este contexto.md al día.
- Nunca agregar a Claude como contributor ni coautor en GitHub.

## Estado (21 dic 2026)
- v2.2: cuerpo completo con mancuernas y repeticiones que se corrigen con lo anotado. Abre y registra en Windows; falta confirmar sonido, bloqueo, micrófono e inicio automático.
- Repositorio público: https://github.com/JalilSynth/pausas-activas (licencia MIT). No subir datos personales.
