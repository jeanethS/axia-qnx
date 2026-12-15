function unpack(base){return Uint8Array.from(atob(base),c=>c.charCodeAt(0))}
function wav(rate,bytes){
 const h=new DataView(new ArrayBuffer(44));
 function tag(at,s){for(let i=0;i<s.length;i++)h.setUint8(at+i,s.charCodeAt(i))}
 tag(0,'RIFF');tag(8,'WAVEfmt ');tag(36,'data');
 for(const [i,v] of [[4,36+bytes.length],[16,16],[24,rate],[28,2*rate],[40,bytes.length]])h.setUint32(i,v,true);
 for(const [i,v] of [[20,1],[22,1],[32,2],[34,16]])h.setUint16(i,v,true);
 return new Blob([h,bytes],{type:'audio/wav'});
}
function analyze(shot,engine){
 const {clip}=shot;
 const {rate,tenths,motion}=clip, bytes=unpack(clip.pcm16le);
 const pcm=new Int16Array(bytes.buffer);
 const trace=new Uint8Array(engine.memory.buffer,engine.buffer(),2408);
 trace.fill(0);trace.fill(255,1208);trace.set([65,88,48,49]);
 new DataView(trace.buffer,trace.byteOffset).setUint16(4,Number(shot.rpm),true);
 trace[6]=[1,3].includes(shot.mode)?1:0;trace[7]=tenths;
 let sum=0;
 for(let i=0;i<pcm.length;i++){
   const x=pcm[i]/32768,k=8+Math.floor(i*200/rate);
   trace[k]=Math.max(trace[k],Math.min(255,Math.round(Math.abs(x)*255)));
   sum+=x*x;
 }
 const acc=[],gyro=[];
 for(const [ms,x,y,z,a,b,c] of motion){
   if([x,y,z].every(Number.isFinite)){
     const magnitude=Math.hypot(x,y,z);
     acc.push(magnitude);
     trace[1208+Math.floor(ms/5)]=Math.min(254,Math.round(100*magnitude));
   }
   if([a,b,c].every(Number.isFinite))gyro.push(Math.hypot(a,b,c));
 }
 const [code,count,mhz,,overlap]=tenths<40?[0,0,0,0,-1]:new Int32Array(engine.memory.buffer,engine.inspect(),5);
 const rms=values=>values.length?Math.sqrt(values.reduce((s,v)=>s+v*v,0)/values.length):null;
 return {code,count,mhz,overlap,tone:code===1||code===2?null:tone(clip,pcm),acc:rms(acc),gyro:rms(gyro),motionCount:motion.length,
         db:sum?10*Math.log10(sum/pcm.length):null,trace:trace.slice(),bytes};
}
