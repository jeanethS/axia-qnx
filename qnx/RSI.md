# Repetibilidad acústica

Desde la raíz del repositorio, con Python 3.11 o superior y un compilador C11, prepara un CSV local de archivos WAV PCM de 16 bits, mono a 16 kHz. Cada ruta se resuelve desde el directorio del CSV.

```csv
split,group,path
dev,vehiculo01,tomas/01.wav
val,vehiculo02,tomas/02.wav
test,vehiculo03,tomas/03.wav
```

El ejemplo muestra el formato. Se necesitan al menos seis grupos de desarrollo, uno de validación y uno de prueba. Usa una sola fila por vehículo o sesión independiente. El programa rechaza grupos y ventanas PCM idénticos, pero no puede detectar dos recortes o recodificaciones del mismo vehículo. Reserva la prueba para el final.

```sh
make -C qnx test
python3 audio_loop.py /ruta/al/manifest.csv --out runs/audio/primera.jsonl
```

El archivo de salida debe ser nuevo. No lo subas con las grabaciones. El programa llama al mismo analizador C de AXIA desde el equipo de desarrollo. No modifica el servicio QNX.

Cada toma aporta dos ventanas consecutivas de cuatro segundos. La primera alimenta una regla que conserva el ritmo como indicio o pide otra toma. La segunda solo verifica si aparece el mismo tipo de ritmo a ±10 % de la frecuencia inicial. Esta referencia mide estabilidad del detector. No acredita una avería.

- `base` conserva golpes periódicos o modulación con frecuencia positiva.
- `fixed` practica con ejemplos uniformes de desarrollo.
- `adaptive` actualiza la prioridad de cada familia con UCB según la ganancia de sus correcciones en la verificación interna. El historial de una ronda guía la siguiente.

Ambos aprendices usan tres semillas, 12 rondas y seis propuestas de un umbral por ronda. Solo aceptan mejoras internas estrictas que conserven los ritmos repetidos de desarrollo. Cada fila registra versión, semilla, partición, presupuesto, decisiones y métricas. En cada candidato se guardan umbral, valor, origen, ganancia y pérdidas protegidas.

`false_keep` cuenta ritmos conservados que no se repiten. `missed` cuenta ritmos repetidos que se descartaron. `success` exige que haya ambas clases y reducir algún error sin aumentar el otro frente a cada referencia anterior de esa semilla. La base no tiene comparación. Las semillas reutilizan casos y no multiplican el tamaño de la muestra. No hay promoción automática.
