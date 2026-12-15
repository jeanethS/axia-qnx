const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path');
const {pathToFileURL}=require('node:url');

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM,args:['--mute-audio','--enable-unsafe-swiftshader']});
  try{
    const p=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
    p.setDefaultTimeout(15000);
    const errors=[];
    p.on('pageerror',e=>{errors.push(e.message);console.error(e.message.slice(0,120))});
    p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.isNavigationRequest())errors.push(r.url())});
    p.on('popup',()=>errors.push('popup'));
    const shot=async name=>{if(process.env.SHOTS)await p.screenshot({path:path.join(process.env.SHOTS,name+'.png'),fullPage:true})};
    await p.goto(process.env.SITE||pathToFileURL(path.resolve('dist/demo/casos.html')).href);
    await p.waitForSelector('#model');
    await shot('start');
    for(let i=0;i<3;i++){
      await p.locator('nav button').nth(i).click();
      for(let j=0;j<2;j++){
        await p.locator('article button').nth(j).click();
        await p.waitForFunction(()=>audio && audio.currentTime>.1);
        const [duration,local]=await p.evaluate(()=>[audio.duration,audio.src.startsWith('blob:')]);
        assert.equal(duration,4);assert.ok(local);
        console.log(i,j,'4 s');
        if(process.env.FULL)await p.waitForFunction(()=>active===-1);
      }
      await p.click('#run');
      await p.waitForSelector('#results');
      assert.ok(await p.evaluate(()=>typeof engine?.inspect==='function' && !el('method').textContent.includes('No se pudo')));
      assert.ok(await p.evaluate(()=>clips[current].every((pcm,i)=>{
        const value=readClip(pcm),stored=measurements[current][i];
        return ['count','pulseHz','db','hz','rmsDb'].every(k=>Math.abs(value[k]-stored[k])<1e-5);
      })));
      assert.match(await p.innerText('#piece'),[/Cadena/,/Rodamientos/,/Sin pieza/][i]);
      assert.match(await p.innerText('#finding'),i===0?/ralentí/:/abstuvo/);
      assert.ok(await p.innerText('#check'));
      await shot('case'+i);
      if(i===0)await p.click('#zoom');
      await p.click('#shell');await p.press('#model','ArrowRight');await p.click('#home');await p.click('#shell');
      await p.click('summary');
      await p.waitForSelector('#hint[data-report=true]');
      assert.match(await p.innerText('#piece'),[/Distribución/,/trasero/,/delantero derecho/][i]);
      await shot('repair'+i);
      await p.click('summary');
      await p.waitForSelector('#hint[data-report=false]');
      assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    }
    await p.setViewportSize({width:1150,height:880});
    await p.locator('nav button').first().click();await p.click('#run');await shot('desktop');
    assert.deepEqual(errors,[]);
    console.log('PASS');
  }finally{await browser.close()}
})().catch(e=>{console.error(String(e).slice(0,500));process.exitCode=1});
