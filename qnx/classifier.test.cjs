const assert = require('node:assert/strict');
const {test} = require('node:test');
const {features,rankWindow,classify,describeMatch} = require('./classifier.js');
const model = require('./model.json');

test('rechaza silencio, recorte, datos inválidos y clips incompletos',()=>{
  for(const v of [0,1,NaN]) assert.equal(classify(model,new Float32Array(24000).fill(v)),null);
  assert.equal(classify(model,new Float32Array(23999).fill(.2)),null);
});

test('cada centro conserva su etiqueta y requiere la situación correcta',()=>{
  assert.equal(new Set(model.classes.map(r=>r.label)).size,9);
  for(const row of model.classes){
    const x=row.center.map((v,i)=>v*model.scale[i]+model.mean[i]);
    assert.deepEqual(rankWindow(model,x),{row,accepted:true});
    assert.ok(describeMatch(row,row.phase).includes(row.name));
    for(const phase of ['', 'other']) assert.ok(!describeMatch(row,phase).includes(row.name));
  }
});

test('una ventana inválida impide mostrar una coincidencia parcial',()=>{
  const wave=Float32Array.from({length:24000},(_,i)=>.2*Math.sin(i*.3));
  const x=features(wave);
  assert.equal(x.length,model.mean.length);
  const row={w:x.map(()=>0),b:4,center:x,radius2:1};
  const fixture={mean:x.map(()=>0),scale:x.map(()=>1),classes:[row,{...row,b:0}]};
  assert.equal(classify(fixture,wave),row);
  const pair=new Float32Array(48000);
  pair.set(wave);
  assert.equal(classify(fixture,pair),null);
  assert.equal(classify(model,wave),null);
});

test('los seis fragmentos de reparación usan el modelo sin la etiqueta del taller',()=>{
  const {classifyWindows}=require('./classifier.js');
  const pairs=require('./examples.json');
  const labels=pairs.flat().map(({windows,level})=>{
    assert.equal(level.length,100);
    assert.equal(windows.length,2);
    return classifyWindows(model,windows)?.label;
  });
  assert.deepEqual(labels,[undefined,'normal_engine_idle',undefined,undefined,undefined,undefined]);
});

test('las pistas requieren contexto y cambio acústico, sin usar la reparación',()=>{
  const inspect=require('./inspection.js');
  const [motor,road,audi]=require('./examples.json');
  assert.equal(inspect('engine',motor).zone,'guide');
  assert.equal(inspect('rolling',road).zone,'wheels');
  assert.equal(inspect('rolling',audi).zone,'');
  assert.equal(inspect('engine',road).zone,'');
  assert.equal(inspect('engine',[...motor].reverse()).zone,'');
  assert.equal(inspect('rolling',[road[0],road[0]]).zone,'');
});

const {matchSound,segments}=require('./blind.js');
test('solo acepta tres ventanas concordantes, cercanas y sin empate',()=>{
  const bank={scale:[1],refs:[{label:'belt',x:[0]},{label:'rod',x:[1]}]};
  const run=xs=>matchSound(bank,xs.map(v=>[v])).pick;
  assert.equal(run([0,.1,.2]),'belt');
  assert.equal(run([0,0,.6]),null);
  assert.equal(run([.5,.5,.5]),null);
  assert.equal(run([4,4,4]),null);
  assert.equal(matchSound(bank,segments(new Float32Array(64000),features)).pick,null);
  assert.deepEqual(segments(new Float32Array(95000),x=>x.byteOffset/4),[0,20000,40000]);
});
