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
