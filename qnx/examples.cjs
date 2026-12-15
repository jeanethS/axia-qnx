// Export non-playable measurements from paired four-second excerpts.
const {execFileSync}=require('node:child_process');
const {join}=require('node:path');
const {features}=require('./classifier.js');
const {tone}=require('./iphone/tone.js');

function measure(name,start=0){
  const raw=execFileSync('ffmpeg',['-v','error','-ss',String(start),'-i',join(process.argv[2],name+'.wav'),
    '-t','4','-ar','16000','-ac','1','-f','s16le','-']);
  if(raw.length!==128000) throw Error('Expected 4 s of PCM: '+name);
  const pcm=new Int16Array(raw.buffer,raw.byteOffset,64000);
  const peaks=Buffer.alloc(800);
  for(let i=0;i<pcm.length;i++){
    const bin=Math.floor(i/80);
    peaks[bin]=Math.max(peaks[bin],Math.min(255,Math.round(Math.abs(pcm[i])*255/32768)));
  }
  const trace=Buffer.concat([Buffer.from('AX01'),Buffer.from([0,0,0,40]),peaks,Buffer.alloc(400),Buffer.alloc(1200,255)]);
  const {count,hz}=JSON.parse(execFileSync('./dist/axia',[],{input:trace}));
  const level=Array.from({length:100},(_,i)=>Math.max(...peaks.subarray(i*8,i*8+8)));
  const windows=[0,24000].map(start=>features(Float32Array.from(pcm.subarray(start,start+24000),v=>v/32768)));
  const peak=tone({rate:16000},pcm);
  const rmsDb=10*Math.log10(pcm.reduce((sum,x)=>sum+x*x,0)/pcm.length/32768**2);
  return {name,start,level,count,pulseHz:hz,windows,hz:peak.hz,db:peak.db,rmsDb};
}

const pairs=[[measure('a1',16),measure('a2',32)],[measure('w1'),measure('w2')],[measure('au1'),measure('au2')]];
console.log(JSON.stringify(pairs,(_,x)=>typeof x==='number'?Number(x.toFixed(7)):x));
