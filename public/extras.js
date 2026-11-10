// Bloques que acompañan al dictamen: medición de un escaneo 3D y cómo aprendió el sistema.
(() => {
  const result = document.getElementById('result');
  if (!result) return;
  const VIEWER = 'https://ajax.googleapis.com/ajax/libs/model-viewer/3.5.0/model-viewer.min.js';
  const extras = document.createElement('div');
  extras.id = 'extras';
  extras.innerHTML = `
    <section class="extra-card" aria-labelledby="scan-title">
      <h4 id="scan-title">¿Una abolladura? Mídela en 3D</h4>
      <p>Sube un escaneo LiDAR en formato GLB de un panel casi plano, como una puerta. AXIA mide qué tan hundida está la lámina.</p>
      <model-viewer id="scan-viewer" camera-controls touch-action="pan-y" shadow-intensity="0.6" exposure="1.1" alt="Escaneo 3D del panel" hidden></model-viewer>
      <div id="scan-result" role="status" aria-live="polite"></div>
      <div class="extra-actions">
        <button type="button" id="scan-pick" class="extra-button">Subir escaneo GLB</button>
        <button type="button" id="scan-sample" class="extra-link">Probar con un panel sintético</button>
      </div>
      <input id="scan-file" type="file" accept=".glb,model/gltf-binary" hidden>
      <small>La medición sale del escaneo, no del modelo de visión. No cambia el dictamen ni el rango.</small>
    </section>
    <details class="extra-card extra-learning">
      <summary>Cómo aprendió el sistema</summary>
      <p><strong>Experimento registrado: g54mini-40.</strong> Es un caso anterior, no un aprendizaje de la foto actual.</p>
      <ol>
        <li><strong>Error en dev:</strong> se encontraron errores de precio. La evidencia dev de L09 incluye <code>Car damages 101.png</code>.</li>
        <li><strong>Lección L09:</strong> para un rayón en la defensa delantera, proponer 1,800 MXN según la tabla de costos. <a href="https://github.com/G10hdz/deus-ex-machina/blob/main/versions/estandar-g54mini-40.json">Ver estándar y evidencia</a>.</li>
        <li><strong>Sistemas sucesores:</strong> <a href="https://github.com/G10hdz/deus-ex-machina/blob/main/versions/runs/g54mini-40/v2/price_rules.md">v2 incluye L09, L10 y L11</a>; <a href="https://github.com/G10hdz/deus-ex-machina/blob/main/versions/runs/g54mini-40/v3/price_rules.md">v3 hereda esas reglas y añade L20, L21 y L22</a>.</li>
        <li><strong>Evaluación y ablación:</strong> error de precio promedio en MXN; menor es mejor. Son 36 pares comparables de 16 fotos, con seeds 0, 1 y 2.</li>
      </ol>
      <table>
        <caption>Error de precio promedio (MXN)</caption>
        <thead><tr><th scope="col">Variante</th><th scope="col">Error</th></tr></thead>
        <tbody>
          <tr><th scope="row">v1</th><td>2,878.70</td></tr>
          <tr><th scope="row">v2</th><td>1,252.08</td></tr>
          <tr><th scope="row">v3</th><td>698.84</td></tr>
          <tr><th scope="row">v2 sin reglas de precio</th><td>2,303.70</td></tr>
        </tbody>
      </table>
      <p>Resultado exploratorio: solo incluye casos con precio en las cuatro variantes y excluye casos sin precio. La tabla de costos es sintética. No demuestra una mejora de detección.</p>
      <button type="button" id="open-learning" class="extra-link">Ver lecciones y métricas por experimento</button>
    </details>`;

  const viewer = extras.querySelector('#scan-viewer');
  const output = extras.querySelector('#scan-result');
  const file = extras.querySelector('#scan-file');
  let viewerLoaded = false;

  function line(text, className) {
    const p = document.createElement('p');
    p.textContent = text;
    if (className) p.className = className;
    return p;
  }

  async function measure(blob, note) {
    if (!viewerLoaded) {
      const script = document.createElement('script');
      script.type = 'module';
      script.src = VIEWER;
      document.head.appendChild(script);
      viewerLoaded = true;
    }
    if (viewer.src) URL.revokeObjectURL(viewer.src);
    viewer.src = URL.createObjectURL(blob);
    viewer.hidden = false;
    output.replaceChildren(line('Midiendo el escaneo…'));
    try {
      const response = await fetch('/api/depth', { method: 'POST', headers: { 'Content-Type': 'model/gltf-binary' }, body: blob });
      const data = await response.json();
      if (!response.ok) throw Error(data.error || 'No se pudo medir el escaneo.');
      const head = document.createElement('p');
      head.className = 'scan-figure';
      const depth = document.createElement('strong');
      depth.textContent = data.depth_mm.toLocaleString('es-MX') + ' mm';
      head.append(depth, ' de profundidad');
      const area = line('Área hundida: ' + data.area_cm2.toLocaleString('es-MX') + ' cm².');
      const verdict = data.is_dent ? 'Abolladura medida: supera el umbral de ' + data.threshold_mm + ' mm.'
        : 'Debajo del umbral de ' + data.threshold_mm + ' mm: no se afirma abolladura.';
      const rows = [head, area, line(verdict), line(data.limitations, 'scan-note')];
      if (note) rows.unshift(line(note, 'scan-note'));
      output.replaceChildren(...rows);
    } catch (error) {
      viewer.hidden = true;
      output.replaceChildren(line(error.message + ' Prueba con otro archivo.', 'scan-error'));
    }
  }

  extras.querySelector('#scan-pick').addEventListener('click', () => file.click());
  file.addEventListener('change', () => { if (file.files[0]) measure(file.files[0]); file.value = ''; });
  extras.querySelector('#scan-sample').addEventListener('click', async () => {
    const response = await fetch('/assets/panel-prueba.glb');
    measure(await response.blob(), 'Panel sintético de prueba. No es un auto real.');
  });
  extras.querySelector('#open-learning').addEventListener('click', () => { location.hash = '#evidencia'; });

  const place = () => {
    if (/evaluación completada/i.test(result.textContent) && !result.contains(extras)) result.appendChild(extras);
  };
  new MutationObserver(place).observe(result, { childList: true });
  place();
})();
