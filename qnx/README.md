# AXIA acústica para QNX 8.0

Ayuda a un técnico a distinguir golpes aislados de cambios periódicos de volumen. El audio queda en el navegador. El servicio nativo recibe solo una traza de 2408 bytes. Permite repetir el cálculo desde otro proceso y medirlo sin incluir el tiempo de grabación. El motor de señales en C se comparte entre WebAssembly y QNX.

## Captura local

Desde esta carpeta, con Make, Python 3, un compilador C11 y Zig 0.14.1, ejecuta lo siguiente.

```sh
make test
make web
open dist/audio.html
```

En Linux abre el HTML en Chromium. Con uv y sin Zig instalado, sustituye el segundo comando por `make web ZIG='uv run --isolated --with ziglang==0.14.1 python -m ziglang'`. La app FastAPI de AXIA también muestra el enlace en Mi evaluación cuando encuentra el HTML generado.

Graba con el auto estacionado y el teléfono inmóvil, o abre un audio de al menos 1,5 segundos y hasta 10 MB. Elige arranque, ralentí o frenado para ver la [similitud acústica experimental](clasificador.md). El análisis del ritmo y la descarga de AX01 requieren al menos 4 segundos. Para grabar, usa localhost o HTTPS si el navegador restringe el micrófono. La app usa hasta 6 segundos y descarta la fracción final inferior a 100 ms. El acelerómetro es opcional y solo se lee al grabar. Indica el contexto y las RPM estables que viste en el tablero o lector OBD. No hay conexión directa al bus del vehículo.

Descarga la traza y guárdala como `axia.ax01`. Puedes contrastar el resultado con `./dist/axia < axia.ax01`. Para probar sin grabación, genera una entrada sintética de 10 Hz con `python3 -c 'from test import trace; import sys; sys.stdout.buffer.write(trace(motion=True))' > prueba.ax01`. El resultado esperado es `engine_order`, 60 picos y 100 % de coincidencia.

## Inspección y cotización

Después del análisis, recorre los picos para ver cuándo se detectó cada uno. Marca la zona donde percibiste el ruido o elige «No sé». El azul representa lo que indicó el conductor. Los anillos naranjas muestran posibles zonas de revisión. El dibujo supone tracción delantera en el ejemplo de clics durante el giro. La zona marcada, la cotización y el dictamen del taller quedan fuera del archivo AX01.

Registra el importe de la revisión. Si el taller confirmó la causa, elige «Confirmado» y anota la pieza y el trabajo. Escribe importes finales en MXN con IVA incluido. Usa 0 para conceptos ya incluidos o sin costo. Agrega el total anterior para ver cuánto cambia la cotización. La app no verifica quién llenó el formulario ni autoriza pagos.

Cambiar de pieza o trabajo borra los importes de refacciones y mano de obra. Cambiar la zona, el audio o las condiciones reinicia el dictamen y los importes. Los datos solo duran mientras tengas abierta la página.

Para probar el flujo con Playwright y Chromium disponibles, ejecuta `make web` y luego `node inspection.test.cjs` desde esta carpeta. Si Chromium está instalado fuera de Playwright, indica su ejecutable en `CHROMIUM`. La prueba genera el audio en memoria.

## QNX OS 8.0 en QEMU x86_64

En un host con QNX SDP 8.0 activa el entorno del SDK. Define QNX_SDP con la ruta de instalación.

```sh
. "$QNX_SDP/qnxsdp-env.sh"
make qnx
```

El Makefile usa [qcc](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/q/qcc.html) con `gcc_ntox86_64`. Para un destino ARM64 usa `make qnx TARGET=gcc_ntoaarch64le`. Copia `dist/axia-qnx` y `axia.ax01` a la misma carpeta en la máquina QNX. En una terminal del destino ejecuta lo siguiente.

```sh
chmod +x axia-qnx
./axia-qnx --serve
```

En otra terminal, en la misma carpeta, compara el análisis directo con la respuesta del servicio.

```sh
./axia-qnx < axia.ax01
./axia-qnx --send < axia.ax01
```

Ambos JSON deben coincidir con el del host. Si el servicio no está activo, `--send` debe fallar. El servidor registra el tiempo de cálculo en microsegundos. Termínalo con Ctrl+C.

`service.c` registra el canal local `axia.audio` con [name_attach](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/n/name_attach.html). El cliente usa MsgSend y espera la respuesta de MsgReceive/MsgReply. La política de la imagen debe permitir publicar ese nombre. [ClockCycles](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/clockcycles.html) y la frecuencia de la página del sistema miden solo `analyze`. No se ha demostrado un límite de latencia. Falta verificar esta ruta en QNX 8.0.

## Contrato y límites

AX01 contiene cuatro bytes ASCII, RPM uint16 little endian (0 sin lectura), situación (0 desconocida, 1 estacionado, 2 giro) y duración en décimas (40 a 60, 0 equivale a 60). Siguen 1200 picos de amplitud de 0 a 255 y 1200 magnitudes de aceleración en centésimas de m/s² (254 máximo, 255 ausente). Cada posición abarca 5 ms. La traza conserva ritmos que pueden ser sensibles.

El detector separa picos por 30 ms y busca al menos seis durante tres segundos. Si los intervalos varían demasiado, prueba la autocorrelación del volumen en dos retardos. La coincidencia de movimiento usa ±20 ms y 0.15 m/s². El desfase del dispositivo y la mano pueden sesgarla. Los umbrales son exploratorios. El resultado no certifica una pieza ni la seguridad del vehículo. La [guía de TrakMotive](https://www.trakmotive.com/2017/02/13/22017-tech-bulletin-top-5-noise-symptoms-of-a-worn-cv-shaft/) describe los clics en giro como motivo para revisar una junta exterior.

Los tests de señal usan datos sintéticos. No incluyen grabaciones privadas ni requieren claves de servicios.

## Automejora acústica

[Compara la práctica uniforme y adaptativa con grabaciones locales](RSI.md).

## Estetoscopio en iPhone

`make web` también genera `dist/iphone.html`. Ábrelo desde el enlace de /audio o sirve el HTML por HTTPS y usa Safari para habilitar el micrófono. Se puede abrir un archivo de audio sin dar permiso a los sensores.

1. Elige **Antes** y graba seis segundos con el auto estacionado. También puedes importar un audio de 1 a 6 segundos. El límite es de 12 MB y se recorta el excedente de tiempo.
2. Registra posición, estado, distancia y RPM. Para la [comparación con nueve categorías](clasificador.md), indica arranque, ralentí o frenado. Para frenado usa un archivo existente. El análisis comienza a los 1,5 segundos. La traza AX01 requiere cuatro.
3. Repite en **Después** en condiciones comparables. Anota qué cambió el taller y qué evidencia tienes. La diferencia en dB depende del micrófono, su ganancia y la posición. No demuestra una reparación.
4. Guarda el JSON antes de cerrar. Incluye audio, fotos, movimiento y notas sin cifrar. El navegador permite recuperarlo localmente. La exportación WAV conserva el sonido y AX01 contiene solo la traza.

Cuando hay permiso, se capturan aceleración y velocidad angular del teléfono con marcas de tiempo aproximadas. Las RPM son manuales. La foto sirve de referencia visual. No hay calibración física ni sincronización con el vehículo.

Para probar en Chromium con Playwright disponible ejecuta `make test web` y luego `node iphone/check.cjs` desde qnx. Acepta rutas opcionales a WAV de 4 a 6 segundos. El ensayo usa permisos y sensores simulados. Se comprobó el arranque y un tono de 164 Hz en WebKit de macOS. Quedan pendientes las pruebas en iPhone físico. La captura usa ScriptProcessorNode, obsoleto en navegadores modernos.

## Comparar reparaciones sin micrófono

Abre `/casos.html` o elige “Probar con 3 reparaciones reales”. En la demo pulsa “Analizar solo el antes”. Después puedes escuchar la segunda toma y revelar la reparación. “Subir audio” procesa un archivo local de 4 segundos o más, hasta 12 MB. La edición para jueces reproduce las seis tomas dentro de la página. La compilación básica de make web conserva las fuentes externas si no dispones de los WAV.

Se comparan cuatro segundos por toma. En el [Honda Civic](https://www.interworldna.com/pico/Auto/honda_rattle_idle.php) se usan 0:16 y 0:32 de los respectivos WAV para evitar el silencio inicial de la segunda toma. Esto difiere de la [prueba inicial](clasificador.md). Los tramos de [TestingAutos](https://www.youtube.com/watch?v=SdskUMHc7wQ) comienzan aproximadamente en 0:21 y 1:14. Los del [Audi A4](https://www.youtube.com/watch?v=9n0q44GNlSs) empiezan en 0:08 y 0:28. La grabación y las RPM pueden variar entre tomas. Solo el Honda tiene informe técnico y hubo varias intervenciones.

El navegador ejecuta el clasificador sobre dos ventanas completas de 1,5 s por fragmento. La edición para jueces también calcula el ritmo, el tono y el nivel sobre los cuatro segundos de audio al pulsar Analizar. La compilación básica usa mediciones previas. La gráfica comparte escala dentro de cada par. La diferencia de prominencia usa 3 dB como umbral exploratorio. No se infiere una pieza a partir de la reparación reportada.

Para reproducir las mediciones desde qnx se necesitan FFmpeg, Node y los seis WAV de investigación fuera de Git. Conserva las tomas completas del Honda como a1.wav y a2.wav. Para los videos usa los recortes de TestingAutos (w1.wav, w2.wav) y Audi (au1.wav, au2.wav), a 16 kHz mono. Ejecuta `make test`, `node examples.cjs /ruta/de/audios > dist/examples.json` y compara con `examples.json`. Las cifras dependen de los recortes y del decodificador. El archivo de mediciones carece de audio reproducible.

## Preparar la demo 3D

Desde qnx, con los WAV de investigación en mono PCM16 a 16 kHz en una carpeta local, ejecuta los siguientes comandos.

```sh
npm ci --prefix scene
make demo SAMPLES=/ruta/de/audios
node --test classifier.test.cjs
node scene/check.cjs
node --test scene/english.test.cjs
```

El último comando usa Playwright y Chromium. Con FULL=1 comprueba los seis clips hasta el final. El directorio dist/demo contiene el sitio estático, con el motor WebAssembly, el modelo y seis extractos de cuatro segundos. El HTML contiene audio recuperable. Mantén los archivos de entrada y dist fuera de Git. La imagen del coche es esquemática y usa Three.js con licencia MIT incluida en la compilación.

La demo clasifica únicamente los primeros cuatro segundos de audio. La predicción se conserva al explorar otras piezas o revelar el reporte. El verde lima marca una hipótesis o una referencia elegida manualmente. El verde oscuro marca lo que describe la fuente. Los tres casos ya eran conocidos y quedan fuera de la evaluación.

## Demo en inglés

`make demo` incluye `dist/demo/en/casos.html`, `en/iphone.html` y `en/audio.html`. En Vercel abre `/en/casos`. El selector EN/ES cambia el idioma y vuelve a cargar la página. Guarda las tomas antes de cambiarlo.

Si tienes un paquete que ya incluye el mapa y los costos, haz una copia de la carpeta que contiene los tres HTML y `vercel.json`. Desde `qnx` ejecuta `python3 scene/english.py /ruta/a/la/copia` y luego `DEMO=/ruta/a/la/copia node --test scene/english.test.cjs`. El paso es local y no publica el sitio. Los campos de presupuesto empiezan vacíos en USD para inglés y en MXN para español. No se convierten importes. El paso no agrega el mapa a una versión que no lo incluya.

El panel Camera + LiDAR describe las vistas de cámara y el ejemplo de profundidad de la aplicación completa. Para comprobar la medida del panel sintético, ejecuta `uv run python demo/depth/dent_depth.py public/assets/panel-prueba.glb` desde la raíz. La demo estática analiza audio. Un tono destacado no basta para confirmar resonancia ni una falla.

## Prueba ciega

De 43 archivos de ajuste se obtuvieron 42 referencias válidas de nueve clases. Se promedian los rasgos de las ventanas de cada archivo y se calcula la escala solo en ajuste. Para cada toma de prueba se compara la referencia más cercana por clase en tres ventanas de 1,5 s que empiezan en 0, 1,25 y 2,5 s. Se exige unanimidad y distancia media inferior a 1,2 y al 90 % de la segunda distancia. Los votos no son probabilidades.

Se reservaron 14 archivos de [AwaisSabit](https://github.com/AwaisSabit/Car-Engine-Sounds-Dataset) y 7 de [safa39652](https://github.com/safa39652/Car-Engine-Fault-Detection). Solo la primera colección se excluyó entera del ajuste. La separación es por archivo. No se ha confirmado que sean vehículos diferentes ni que un taller haya verificado las etiquetas. Tres tomas de taqués carecen de clase. No se usaron versiones aumentadas de la segunda colección.

La primera categoría coincidió en 3/21. Con los filtros hubo 17 abstenciones y 1 acierto entre 4 respuestas, un control normal. No se identificó ninguna de las 14 fallas. Dos controles se confundieron con la bomba y una toma de inyector con un motor normal. [Resultados por archivo](benchmark/results.csv). No usar para decidir reparaciones.

Para reproducir la prueba con FFmpeg 9.0.2, guarda cada fuente con URL del [manifiesto](benchmark/manifest.json) como `$DIR/media/<id>` sin extensión en un directorio temporal. Usa el ZIP local de Kaggle Car Diagnostics para los archivos con campo `filename`. El evaluador verifica los hashes PCM y rechaza ventanas iniciales duplicadas.

```sh
python3 benchmark/prepare.py "$DIR" /ruta/archive.zip
node blind-eval.cjs "$DIR"
cmp "$DIR/bank.json" scene/bank.json
cmp "$DIR/results.csv" benchmark/results.csv
```
