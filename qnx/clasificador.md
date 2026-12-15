# Similitud acústica en AXIA

La página /audio compara el sonido con nueve categorías. La situación que indica el usuario filtra el resultado. Una coincidencia orienta la conversación con el taller. No prueba una falla, ni una etiqueta de referencia descarta daños. El modelo no modifica el dictamen de ritmo ni la valuación. Corre en el navegador. El servicio QNX sigue recibiendo únicamente AX01.

## Reproducir el entrenamiento

Desde qnx, con Node 22 y uv, usa el ZIP de [Car Diagnostics Dataset](https://www.kaggle.com/datasets/malakragaie/car-diagnostics-dataset). El comando sustituye model.json. Para usar la página basta con el modelo incluido y los [pasos de compilación](README.md). Los audios quedan fuera de Git.

```sh
uv run --no-project --with numpy==2.5.5 --with scipy==1.18.1 --with scikit-learn==1.10.0 python train.py ~/Downloads/archive.zip
node --test classifier.test.cjs
make test web
```

De 1 386 archivos se descartaron 437 mezclas y dos ventanas idénticas con etiquetas distintas (normal_engine_idle_236 y normal_engine_startup_2). Se agruparon por clase en bloques de cinco sufijos consecutivos y se asignaron con semilla 42 a entrenamiento (534), validación (196) y prueba (217). Se desconoce qué clips vienen del mismo auto o video. La separación por bloques puede sobreestimar el desempeño en vehículos nuevos.

El extractor usa los primeros 1,5 s en mono a 16 kHz, con 30 tramas Hann de 50 ms. Calcula media y desviación de la potencia logarítmica normalizada en 37 frecuencias. La duración, el nombre, las RPM y los datos de movimiento no son entradas. La normalización y los centros se estiman solo en entrenamiento. La regresión logística balanceada ganó en validación con 39,4 % de sensibilidad media por clase frente a 38,4 % del análisis discriminante lineal regularizado.

## Prueba reservada del 15 de diciembre de 2026

La primera opción acertó 112 de 217 (51,6 %), con sensibilidad media de 50,3 %. Se rechazaron ventanas con RMS inferior a 0,001 o más de 1 % de muestras saturadas. Para aceptar se exige una distancia al centro dentro del percentil 95 de la clase y una diferencia mínima de ln(4) entre los dos mejores puntajes. Son filtros experimentales, sin calibración de probabilidad. En tomas largas se exige acuerdo de todas las ventanas completas de 1,5 s de los primeros 6 s.

| Clase real | Clips | Aciertos sin filtro | Aceptados por audio | Aciertos aceptados |
|---|---:|---:|---:|---:|
| Encendido | 15 | 10 | 6 | 6 |
| Batería descargada | 12 | 8 | 6 | 5 |
| Aceite bajo | 25 | 9 | 4 | 2 |
| Frenado de referencia | 20 | 11 | 2 | 1 |
| Ralentí de referencia | 55 | 38 | 24 | 21 |
| Arranque de referencia | 15 | 4 | 3 | 0 |
| Dirección asistida | 30 | 8 | 3 | 2 |
| Banda de accesorios | 25 | 14 | 10 | 7 |
| Desgaste de frenos | 20 | 10 | 6 | 2 |
| Total | 217 | 112 | 64 | 46 |

Al simular que el usuario indica correctamente la situación según la carpeta original, se muestran 57 de 217 resultados y se aciertan 46. Los otros 160 se omiten. Esta cifra depende de conocer la situación y no mide la identificación de una pieza exacta.

## Grabaciones externas

Se reprodujeron 419 archivos con el decodificador de Chromium y el mismo clasificador, sin usarlos para entrenar. El recuento es por archivo, no por coche. No se puede excluir que un video también haya servido de fuente a Kaggle.

| Caso | Antes | Después | Evidencia de reparación |
|---|---|---|---|
| [Honda Civic FK2](https://www.interworldna.com/pico/Auto/honda_rattle_idle.php) | Sin coincidencia | Sin coincidencia | El taller intervino la distribución, el árbol de levas y las válvulas. |
| [TestingAutos](https://www.youtube.com/watch?v=SdskUMHc7wQ) | Sin coincidencia | Sin coincidencia | El editor reporta sustitución del rodamiento trasero. |
| [Audi A4](https://www.youtube.com/watch?v=9n0q44GNlSs) | Sin coincidencia | Sin coincidencia | El autor reporta sustitución del rodamiento delantero derecho. |

No se identificó la pieza en ningún par. El modelo carece de clases para distribución y rodamientos. En el Audi reparado las cuatro ventanas apuntaban a desgaste de frenos, pero el filtro impidió mostrar esa sugerencia. Estos pares prueban el comportamiento frente a fallas ausentes del catálogo.

También se abstuvo en 13 archivos del catálogo de casos de AXIA, uno de ellos de vibración. En 152 tomas de motor a régimen estable (MLVRG) hubo 9 coincidencias con problemas de encendido que se descartan al indicar el régimen correcto. En 248 clips de AudioSet vía KweriMoto hubo 13 coincidencias antes de considerar el contexto. Esos conjuntos carecen de una verificación de pieza compatible para calcular aciertos.

Para validar una pieza hacen falta casos de esa pieza con reparación documentada, controles de síntomas parecidos y separación por vehículo y fuente. Una banda de accesorios no equivale a la cadena de distribución.
