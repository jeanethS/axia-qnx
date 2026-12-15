'use strict';
window.startAxiaCapture = function (onProgress = () => {}) {
  let cancel;
  const done = new Promise((resolve, reject) => {
    let context, stream, source, processor, timer, firstBlock;
    let finished = false;
    const motion = [];

    function finish(error, result) {
      if (finished) return;
      finished = true;
      clearTimeout(timer);
      document.removeEventListener('visibilitychange', visibility);
      window.removeEventListener('pagehide', cancel);
      window.removeEventListener('devicemotion', movement);
      if (processor) {
        processor.onaudioprocess = null;
        processor.disconnect();
      }
      source?.disconnect();
      stream?.getTracks().forEach(track => track.stop());
      context?.close().catch(() => {});
      if (error) reject(error);
      else resolve(result);
    }

    cancel = () => finish(new DOMException('Grabación cancelada.', 'AbortError'));
    function visibility() {
      if (document.hidden) cancel();
    }

    function movement({acceleration: a, rotationRate: r}) {
      if (firstBlock === undefined) return;
      const ms = performance.now() - firstBlock;
      if (ms < 0 || ms >= 6000) return;
      const axes = [a?.x, a?.y, a?.z, r?.alpha, r?.beta, r?.gamma]
        .map(value => Number.isFinite(value) ? value : null);
      if (axes.some(value => value !== null)) motion.push([ms, ...axes]);
    }

    async function requestMotion() {
      try {
        const sensor = window.DeviceMotionEvent;
        if (!sensor) return false;
        return !sensor.requestPermission || (await sensor.requestPermission()) === 'granted';
      } catch {
        return false;
      }
    }

    async function openMic() {
      const input = await navigator.mediaDevices.getUserMedia({
        audio: {channelCount: 1, echoCancellation: false, noiseSuppression: false, autoGainControl: false}
      });
      // El usuario puede aceptar el permiso después de cancelar la toma.
      if (finished) return input.getTracks().forEach(track => track.stop());
      stream = input;
      const track = stream.getAudioTracks()[0];
      const lost = () => finish(new Error('Se interrumpió el micrófono. Repite la toma.'));
      if (!track || track.readyState === 'ended') return lost();
      track.addEventListener('ended', lost, {once:true});
      track.addEventListener('mute', lost, {once:true});
    }

    async function start() {
      if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia)
        throw new Error('Abre AXIA en Safari por HTTPS para grabar.');
      if (document.hidden) return cancel();
      document.addEventListener('visibilitychange', visibility);
      window.addEventListener('pagehide', cancel);
      timer = setTimeout(() => finish(new Error('No se completaron los permisos. Vuelve a intentarlo.')), 45000);
      context = new (window.AudioContext || window.webkitAudioContext)();
      // Las tres solicitudes se inician dentro del gesto de usuario en iOS.
      const [, useMotion] = await Promise.all([context.resume(), requestMotion(), openMic()]);
      if (finished) return;
      clearTimeout(timer);
      timer = setTimeout(() => finish(new Error('Audio incompleto. Repite la toma.')), 11000);
      const rate = context.sampleRate;
      const samples = new Float32Array(rate * 6);
      let offset = 0;
      if (useMotion) window.addEventListener('devicemotion', movement);
      source = context.createMediaStreamSource(stream);
      // shortcut: procesador local obsoleto. Migrar a AudioWorklet al servir módulos por HTTPS.
      processor = context.createScriptProcessor(2048, 1, 1);
      processor.onaudioprocess = event => {
        if (finished) return;
        try {
          const input = event.inputBuffer.getChannelData(0);
          event.outputBuffer.getChannelData(0).fill(0);
          if (firstBlock === undefined) firstBlock = performance.now() - 1000 * input.length / rate;
          const block = input.subarray(0, samples.length - offset);
          samples.set(block, offset);
          offset += block.length;
          let peak = 0;
          for (const value of block) peak = Math.max(peak, Math.abs(value));
          onProgress(offset / samples.length, Math.min(1, peak));
          if (offset === samples.length) {
            const motionStatus = motion.length ? 'Movimiento registrado'
              : useMotion ? 'Sin lecturas de movimiento' : 'Movimiento no disponible o sin permiso';
            finish(null, {samples, rate, motion, motionStatus});
          }
        } catch (error) {
          finish(error);
        }
      };
      source.connect(processor);
      processor.connect(context.destination);
    }

    start().catch(error => finish(error));
  });
  return {done, cancel};
};
