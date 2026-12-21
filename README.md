# Pausas activas

Cronómetro para Windows: cada 30 minutos sentado te avisa, encima de cualquier ventana, que te levantes y te dice qué
hacer. Una vez al día propone un entrenamiento de 15 minutos o menos; en las demás pausas, algo de 2 a 5 minutos.

![Cronómetro y aviso con el entrenamiento del día](vista.png)

## Usarlo
1. Descarga el código (**Code > Download ZIP**) y descomprímelo donde quieras.
2. Doble clic en `iniciar.bat`. Necesita Python 3.10 o más nuevo, sin instalar paquetes.
3. Elige tu nivel, si tienes barra y si puedes salir a correr, y pulsa **Empezar**.

Minimízala: el tiempo restante se ve en la barra de tareas. Cerrarla apaga el cronómetro.

- **Entrenamiento del día:** sale en cada aviso hasta que lo hagas. **Empezar** arranca la guía de rondas con sonido;
  **Otro** lo cambia; **Pausa corta** lo deja para después.
- **En 5 min / cerrar el aviso:** lo pospone sin borrar el tiempo que llevas sentado.
- **Reuniones:** si una app usa el micrófono, espera a que lo suelte. Si alguna lo tiene siempre abierto,
  apaga esa opción en Ajustes.
- **Ausencias:** con la PC bloqueada (Win+L) o suspendida 5 minutos o más, vuelve a empezar.
- **Historial:** `registro.csv`, en tu carpeta. Nada sale de tu PC.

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
Rotan en este orden: empuje y jalón, carrera suave, piernas y core, jalón y hombro, carrera con cambios, 50/50/50 (en
5 rondas de 10) y circuito de 11 minutos. Las repeticiones y el orden son criterio propio; se editan en
`entrenamientos.py`. Se apoyan en:

- Con poco tiempo: al menos 4 series semanales por grupo muscular, con empuje, jalón y pierna, y alternando ejercicios
  ([revisión de 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8449772)).
- Llegar al fallo no mostró ventaja clara para ganar músculo, por eso se dejan 1 a 3 repeticiones
  ([metaanálisis de 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9935748)).
- El circuito copia uno de 11 minutos que, 3 veces por semana durante 6 semanas, subió cerca de 7 % el VO2 pico en
  personas inactivas; el grupo fue de 9 ([ensayo](https://pmc.ncbi.nlm.nih.gov/articles/PMC8136567)).
- Correr 5 a 10 min al día se asocia con menor mortalidad; es un estudio observacional
  ([55,137 adultos](https://pubmed.ncbi.nlm.nih.gov/25082581/)).

Baja el nivel o salta el día si sigues adolorido. Dolor muscular fuerte que empeora, hinchazón u orina oscura es para
ir a urgencias.

## Licencia
[MIT](LICENSE).
