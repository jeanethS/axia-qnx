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
python3 audio_loop.py /ruta/al/manifest.csv --ablate --out runs/audio/primera.jsonl
```

El archivo de salida debe ser nuevo. No lo subas con las grabaciones. El experimento llama al analizador C de AXIA desde el equipo de desarrollo y deja intacto el servicio QNX.

## Qué mide

Cada WAV aporta dos ventanas consecutivas de cuatro segundos. La primera alimenta una regla que conserva el ritmo como indicio o pide otra toma. La segunda solo verifica si aparece el mismo tipo de ritmo a ±10 % de la frecuencia inicial. Esta referencia mide estabilidad del detector. No acredita una avería.

Para la modulación se calcula la correlación normalizada al periodo detectado en cada mitad de la primera ventana. Se guarda la menor, con piso cero. Para golpes periódicos se usa la regularidad del detector. El equilibrio compara la desviación de amplitud de ambas mitades. Los tres indicadores se expresan en escala de 0 a 100.

## Comparación

- `base` conserva golpes periódicos o modulación con frecuencia positiva.
- `fixed` muestrea uniformemente los errores activos de desarrollo.
- `adaptive` usa la ganancia anterior para elegir qué familia practicar y qué umbrales explorar. UCB combina ganancia media y exploración de opciones poco usadas.
- Con `--ablate`, `family` adapta solo la familia y `keys` solo el orden de los umbrales. Ambos se comparan con las mismas referencias.

Cada aprendiz usa tres semillas, 12 rondas y seis propuestas de un umbral por ronda. La mitad de desarrollo que propone cambios se separa de la que mide su ganancia en esa ronda. Los límites que protegen las repeticiones usan todo desarrollo. Como una repetición puede ser fortuita, la política final puede perder hasta el 10 % de las protegidas, redondeado hacia abajo. Con menos de diez no se tolera ninguna pérdida y un solo caso atípico puede frenar el aprendizaje. Se priorizan candidatos compatibles y se verifica por separado que ningún cambio aceptado rebase esa tolerancia. Los resultados externos no modifican el entrenamiento.

Cada fila registra versión, semilla, partición, presupuesto, decisiones y métricas. En cada candidato se guardan umbral, valor, origen, ganancia y pérdidas protegidas. `key_stats` registra el crédito acumulado por parámetro. Si un cambio pierde más señales protegidas que las toleradas recibe recompensa de -1.

`false_keep` cuenta ritmos conservados que no se repiten. `missed` cuenta ritmos repetidos que se descartaron. `success` exige ambas clases y reducir algún error sin aumentar el otro frente a la base y al método uniforme de esa semilla. El uniforme solo se compara con la base. Las semillas reutilizan casos y no multiplican el tamaño de la muestra. No hay promoción automática.
