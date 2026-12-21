# contexto.md · Pausas activas

Archivo de contexto vivo del proyecto (léelo al retomar el trabajo en un chat nuevo).

## Qué es
Cronómetro personal para Windows, aparte de Escriba. Avisa tras 30 min sentado y sugiere qué hacer: un entrenamiento
al día de 15 min o menos y pausas cortas el resto. Python con tkinter, sin dependencias.

Pensada para nivel intermedio o avanzado en calistenia, con opción de correr y hacer pull-ups.

## Estructura
- `pausas.pyw`: ventanas (principal, aviso, ajustes).
- `entrenamientos.py`: catálogo, rotación y pausas cortas.
- `nucleo.py`: cronómetro, configuración y registro CSV. Sin interfaz.
- `sistema.py`: Windows (bloqueo, micrófono en uso, sonido, inicio automático, instancia única).
- `tests/test_nucleo.py`: `python tests/test_nucleo.py`.
- `config.json` y `registro.csv` se crean al usarlo; son datos personales, no van a un repo.

## Decisiones
- 30 min: ver evidencia en `README.md`.
- La primera idea era 50/50/50 en cada pausa; se cambió por sugerencias variadas. El 50/50/50 quedó como un entrenamiento más.
- Máximo 15 minutos: un entrenamiento al día, no en cada pausa.
- Las rondas empiezan a tiempo fijo para que ningún entrenamiento pase de 15 min.
- El aviso no aparece con el micrófono en uso, para no interrumpir reuniones.

## Reglas del dueño
- Mantener este contexto.md al día.
- Nunca agregar a Claude como contributor ni coautor en GitHub.

## Estado (21 dic 2026)
- v1 probada en Linux (lógica y ventanas). Falta la primera prueba en Windows: sonido, bloqueo, micrófono e inicio automático.
- Repositorio público: https://github.com/JalilSynth/pausas-activas (licencia MIT). No subir datos personales.
