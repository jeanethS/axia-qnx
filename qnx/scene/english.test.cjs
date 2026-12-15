// Run from qnx after make demo. DEMO can point at a packaged workshop build.
const assert = require('node:assert/strict');
const {readFileSync, existsSync} = require('node:fs');
const {resolve} = require('node:path');
const {pathToFileURL} = require('node:url');
const {test} = require('node:test');
const {chromium} = require('playwright');
const dir = resolve(process.env.DEMO || 'dist/demo');
const page = name => resolve(dir, name + '.html');
const read = name => readFileSync(page(name), 'utf8');

test('English pages preserve Spanish, audio excerpts and the WebAssembly module', () => {
  for (const name of ['casos', 'audio', 'iphone']) {
    assert.ok(existsSync(page('en/' + name)), 'missing English ' + name);
    const original = read(name);
    let en = read('en/' + name);
    assert.ok(original.includes('lang="es"') && en.includes('lang="en"'));
    assert.deepEqual(en.match(/[A-Za-z0-9+/]{1000,}/g), original.match(/[A-Za-z0-9+/]{1000,}/g));
    // Base64 audio can contain currency codes by chance. Check the UI separately.
    en = en.replace(/[A-Za-z0-9+/]{1000,}/g, '');
    assert.ok(!/Analizar solo el antes|Estetoscopio|Sin coincidencia|MXN|Grabación activa/.test(en));
  }
  const config = JSON.parse(readFileSync(resolve(dir, 'vercel.json')));
  assert.ok(config.rewrites.some(r => r.source === '/en/casos' && r.destination === '/en/casos.html'));
});

test('English demo keeps the blind result separate from the owner report', async () => {
  const browser = await chromium.launch({args:['--enable-unsafe-swiftshader']});
  try {
    const p = await browser.newPage({reducedMotion:'reduce', offline:true});
    p.setDefaultTimeout(7000);
    const errors = [];
    p.on('pageerror', e => errors.push(e.message));
    const visit = name => p.goto(pathToFileURL(page('en/' + name)).href);
    await visit('casos');
    await p.selectOption('#pick','2');
    assert.ok(await p.isDisabled('#after'));
    await p.click('#run');
    assert.match(await p.innerText('#piece'), /no clear match/i);
    await p.click('#report');
    assert.match(await p.innerText('#piece'), /front right wheel bearing/i);
    await p.click('#after');
    assert.match(await p.innerText('#source'), /after repair/i);
    await p.click('#results');
    assert.match(await p.innerText('#modal'), /0 of 14/);
    await p.keyboard.press('Escape');
    await p.click('#show-methods');
    assert.match(await p.innerText('#methods'), /camera[\s\S]*LiDAR[\s\S]*resonance/i);
    await p.keyboard.press('Escape');
    for (const name of ['casos','iphone','audio']) {
      await visit(name);
      for (const width of [320,390,820,1440]) {
        await p.setViewportSize({width, height:844});
        assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), name+' at '+width);
      }
    }
    assert.deepEqual(errors, []);
  } finally { await browser.close(); }
});
