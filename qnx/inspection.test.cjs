const assert = require('node:assert/strict');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');

function pulses() {
  const wav = Buffer.alloc(44 + 16000 * 2 * 6);
  wav.write('RIFF');
  wav.writeUInt32LE(wav.length - 8, 4);
  wav.write('WAVEfmt ', 8);
  wav.writeUInt32LE(16, 16);
  wav.writeUInt16LE(1, 20);
  wav.writeUInt16LE(1, 22);
  wav.writeUInt32LE(16000, 24);
  wav.writeUInt32LE(32000, 28);
  wav.writeUInt16LE(2, 32);
  wav.writeUInt16LE(16, 34);
  wav.write('data', 36);
  wav.writeUInt32LE(wav.length - 44, 40);
  for (let i = 800; i < 96000; i += 3200) wav.writeInt16LE(20000, 44 + i * 2);
  return { name: 'pulsos.wav', mimeType: 'audio/wav', buffer: wav };
}

(async () => {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM});
  try {
    const page = await browser.newPage({viewport:{width:390,height:844}, reducedMotion:'reduce'});
    page.setDefaultTimeout(4000);
    await page.goto(pathToFileURL(__dirname+'/dist/audio.html').href);
    await page.waitForFunction(() => document.querySelector('#file').onchange !== null);
    await page.setInputFiles('#file', pulses());
    await page.waitForSelector('#save');
    await page.selectOption('#mode','2');
    assert.match(await page.innerText('#title'), /giro/);
    assert.equal(await page.locator('#peak-picker').count(), 1);
    assert.equal(await page.getAttribute('#peak-picker', 'max'), '30');
    await page.press('#peak-picker', 'ArrowRight');
    assert.match(await page.innerText('#peak-time'), /0[.,]250/);
    assert.equal(await page.locator('[data-zone=fr]').count(), 1);
    const trace = () => page.evaluate(async () => [...new Uint8Array(await (await fetch(document.querySelector('#save').href)).arrayBuffer())]);
    const before = await trace();
    await page.press('[data-zone=fr]', 'Enter');
    assert.equal(await page.getAttribute('[data-zone=fr]', 'aria-pressed'), 'true');
    assert.match(await page.innerText('#brief'), /derech/i);
    assert.deepEqual(await trace(), before);
    await page.fill('#inspection-fee','125.50');
    await page.selectOption('#verdict','confirmed');
    await page.fill('#finding','Junta exterior derecha');
    await page.fill('#parts','1000.10');
    await page.fill('#labor','200.30');
    await page.fill('#previous','1300');
    const amount = async id => (await page.innerText(id)).replaceAll(',', '');
    assert.match(await amount('#total'), /1325\.90/);
    assert.match(await amount('#delta'), /25\.90/);
    for (const invalid of ['', '-1','5.999']) {
      await page.fill('#parts', invalid);
      assert.doesNotMatch(await amount('#total'), /1325\.90/);
      assert.doesNotMatch(await amount('#delta'), /25\.90/);
    }
    await page.fill('#parts','0');
    assert.match(await amount('#total'), /325\.80/);
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= 390));
    await page.fill('#finding','Otro alcance');
    assert.equal(await page.inputValue('#parts'),'');
    assert.equal(await page.inputValue('#labor'),'');
    assert.equal(await page.inputValue('#previous'),'1300');
    await page.fill('#parts','1');
    await page.click('[data-zone=unknown]');
    assert.equal(await page.inputValue('#verdict'),'pending');
    assert.equal(await page.inputValue('#parts'),'');
    await page.setInputFiles('#file', pulses());
    await page.waitForSelector('#save');
    assert.equal(await page.inputValue('#inspection-fee'),'');
    assert.equal(await page.locator('[aria-pressed=true]').count(),0);
    await page.fill('#rpm','20');
    assert.equal(await page.isVisible('#insp'), false);
    await page.fill('#rpm','300');
    await page.selectOption('#mode','1');
    assert.equal(await page.isVisible('#ref-eng'),true);
    await page.click('[data-zone=rr]');
    assert.match(await page.innerText('#brief'), /no coincide/i);
    await page.selectOption('#verdict','rejected');
    assert(await page.isDisabled('#parts'));
    await page.selectOption('#mode','2');
    await page.fill('#rpm','900');
    await page.goto('about:blank');
    await page.goBack();
    await page.waitForFunction(() => document.querySelector('#file').onchange !== null);
    assert.equal(await page.inputValue('#mode'),'0');
    assert.equal(await page.inputValue('#rpm'),'');
    assert.equal(await page.inputValue('#verdict'),'pending');
    console.log('Inspección, traza y cotización verificadas.');
  } finally {
    await browser.close();
  }
})();
