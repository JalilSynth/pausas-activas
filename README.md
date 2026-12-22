# Pausas activas

Cronómetro para Windows: cada 30 minutos sentado te avisa, encima de cualquier ventana, que te levantes y te dice qué
hacer. Una vez al día propone un entrenamiento de cuerpo completo de 15 minutos o menos; en las demás pausas, una vuelta corta de
pierna, bíceps, tríceps y abdomen.

![Cronómetro y aviso con el entrenamiento del día](vista.png)

## Usarlo
1. Descarga el código (**Code > Download ZIP**) y descomprímelo donde quieras.
2. Doble clic en `iniciar.bat`. Necesita Python 3.10 o más nuevo, sin instalar paquetes.
3. Elige tu nivel y qué tienes: mancuernas, barra, dónde correr, y pulsa **Empezar**.

Minimízala: el tiempo restante se ve en la barra de tareas. Cerrarla apaga el cronómetro.

- **Entrenamiento del día:** sale en cada aviso hasta que lo hagas. **Otro** lo cambia y **Ya lo hice** lo
  registra sin medir tiempos.
- **Empezar con tiempo:** te guía ejercicio por ejercicio. Pulsa **Listo, siguiente** o la barra espaciadora al terminar
  cada uno y se guarda cuánto tardaste. Si te pasas del tiempo previsto, suena y sigue contando.
- **Repeticiones:** la app sugiere una cantidad y tú corriges la que hiciste. Esa será la siguiente sugerencia de ese
  ejercicio. Un 0 significa que no lo hiciste y no cambia nada.
- **Pausa corta:** si no quieres ejercicios, **Solo caminé** también cuenta.
- **En 5 min / cerrar el aviso:** lo pospone sin borrar el tiempo que llevas sentado.
- **Reuniones:** si una app usa el micrófono, espera a que lo suelte. Si alguna lo tiene siempre abierto,
  apaga esa opción en Ajustes.
- **Ausencias:** con la PC bloqueada (Win+L) o suspendida 5 minutos o más, vuelve a empezar.
- **Resumen para una IA:** `mis-ejercicios.md` se actualiza solo con tu progreso, tiempos e historial. El botón **Copiar
  resumen para una IA** lo deja listo para pegar en cualquier chat.
- **Historial:** `registro.csv` (pausas) y `repeticiones.csv` (cuántas hiciste y en cuánto tiempo), en tu carpeta. Nada sale de tu PC.

## Por qué 30 minutos
No hay un límite oficial: la OMS dice que falta evidencia para fijar un umbral o una frecuencia de pausas, y pide
limitar el tiempo sentado y hacer fuerza 2 o más días por semana
([guía 2020](https://bjsm.bmj.com/content/54/24/1451?s=09)). Los 30 minutos vienen de ensayos de corto plazo:

- Caminar 5 min cada 30 fue la única dosis que bajó de forma significativa glucosa y presión; cada 60 min solo bajó
  la presión. Fueron 11 personas ([Columbia](https://www.cuimc.columbia.edu/node/25711)).
- 3 min de ejercicios de fuerza cada 30 min bajaron 31.5 % la respuesta de glucosa en 4 h
  ([ensayo cruzado, 28 personas](https://pmc.ncbi.nlm.nih.gov/articles/PMC10348652)).
- Una revisión de 2025 también favorece pausas cada 30 min o menos, pero la diferencia frente a pausas más espaciadas
  no fue significativa ([Frontiers in Nutrition](https://www.frontiersin.org/articles/10.3389/fnut.2025.1708301/full)).

## Los entrenamientos
Cada uno lleva un ejercicio de cuádriceps, bíceps, glúteo y femoral, tríceps, espalda, pecho u hombro, y abdomen. La
pierna empieza con el triple de repeticiones que el brazo; después mandan las que anotes. Hay seis combinaciones y una con trote.

La guía calcula el tiempo de cada serie según sus repeticiones, con 12 s para cambiar de ejercicio. Todos llevan una
serie; la segunda se agrega mientras quepa en 15 minutos, empezando por cuádriceps, bíceps, tríceps y abdomen. Si con tus
números ni una serie de todo cabe, ese día quedan fuera pecho u hombro, luego espalda y luego glúteo. Los
ejercicios y ritmos se editan en `entrenamientos.py`.

El formato, el orden y las repeticiones son criterio propio, apoyado en:

- **Todo el cuerpo en circuito:** en una revisión de 45 estudios subió la fuerza, la masa muscular y el VO2 máx, con
  descansos cortos entre ejercicios ([2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8145598)). Con poco tiempo se
  recomiendan al menos 4 series semanales por grupo ([2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8449772)).
- **Pierna:** los step-ups fueron los que más activaron el glúteo mayor; desplantes y split squats también quedaron en
  el nivel más alto ([revisión de 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7039033)).
- **Bíceps:** el curl concentrado superó a otros siete ejercicios
  ([ACE, 16 personas](https://www.acefitness.org/prosourcearticle/4933/ace-study-reveals-best-biceps-exercises)).
- **Tríceps:** push-ups diamante, luego patada y fondos
  ([ACE, 15 mujeres](https://www.acefitness.org/certifiednewsarticle/3008/ace-study-identifies-best-triceps-exercises/)).
- **Abdomen:** ninguno de 15 ejercicios activó más el recto abdominal que el crunch
  ([14 personas](https://minds.wisc.edu/items/13f23340-bc92-4049-9c47-6fcc60df9852)).
- **Mancuernas ligeras:** sirven para ganar músculo si el esfuerzo es alto
  ([revisión de 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC7927075)). Llegar al fallo no mostró ventaja clara
  ([2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9935748)).

La activación muscular (EMG) se mide en un momento y no prueba por sí sola que un ejercicio dé más resultados.

Baja el nivel o salta el día si sigues adolorido. Dolor muscular fuerte que empeora, hinchazón u orina oscura es para
ir a urgencias.

## Licencia
[MIT](LICENSE).
