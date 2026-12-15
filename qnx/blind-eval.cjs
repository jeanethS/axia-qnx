const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const assert=require('node:assert/strict');
const {features}=require('./classifier.js');
const {matchSound,segments}=require('./blind.js');
const dir=process.argv[2];
const rows=JSON.parse(fs.readFileSync(path.join(dir,'manifest.json')));
const hashes=new Set();
function read(row){
  assert.match(row.id,/^[A-Za-z0-9_-]{11,16}$/);
  assert.match(row.label,/^[a-z]+$/);
  assert.ok(['fit','reserved','external'].includes(row.split));
  const buf=fs.readFileSync(path.join(dir,'pcm',row.id));
  assert.equal(crypto.createHash('sha256').update(buf).digest('hex'),row.pcmhash);
  if(row.split!=='fit')assert.equal(buf.length,128000);
  const x=new Int16Array(buf.buffer,buf.byteOffset,buf.length/2);
  const hash=crypto.createHash('sha256').update(buf.subarray(0,48000)).digest('hex');
  assert(!hashes.has(hash),'Repeated first window');
  hashes.add(hash);
  return segments(Float32Array.from(x,v=>v/32768),features);
}
const refs=[];
for(const row of rows.filter(r=>r.split==='fit')){
  const parts=read(row);
  if(!parts.length||parts.includes(null))continue;
  const x=parts[0].map((_,i)=>parts.reduce((s,p)=>s+p[i],0)/parts.length);
  refs.push({label:row.label,x});
}
const scale=refs[0].x.map((_,i)=>{
  const mean=refs.reduce((s,p)=>s+p.x[i],0)/refs.length;
  return Math.max(.25,Math.sqrt(refs.reduce((s,p)=>s+(p.x[i]-mean)**2,0)/refs.length));
});
const json=JSON.stringify({refs,scale},(_,v)=>typeof v==='number'?+v.toFixed(6):v);
const bank=JSON.parse(json);
console.log('Fit',refs.length, [...new Set(refs.map(x=>x.label))]);
const out=[];
for(const row of rows.filter(r=>r.split!=='fit')){
  const {rank,pick}=matchSound(bank,read(row));
  const result={id:row.id,split:row.split,truth:row.label,top:rank[0]?.key||'',pick:pick||'',covered:refs.some(r=>r.label===row.label)};
  console.log(Object.values(result).join(' | '));
  out.push(result);
}
fs.writeFileSync(path.join(dir,'bank.json'),json+'\n');
fs.writeFileSync(path.join(dir,'results.csv'),[Object.keys(out[0]),...out.map(Object.values)].map(a=>a.join(',')).join('\n')+'\n');
