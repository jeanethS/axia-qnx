// Inspection cues combine the reported symptom and a measured change, never the repair label.
function inspection(symptom,[before,after]){
  if(symptom==='engine' && before.pulseHz>0 && !after.pulseHz){
    return {zone:'guide',title:'Cadena de distribución y guía',
      reason:'Con el traqueteo de motor se detectó una variación de volumen de '+before.pulseHz.toFixed(1).replace('.',',')+' Hz que desaparece después. Las RPM cambiaron.',
      check:'Pide al taller revisar el desgaste de la guía y el recorrido del tensor, y comprobar la sincronización del árbol de levas.'};
  }
  if(symptom==='rolling' && before.db-after.db>=3){
    return {zone:'wheels',title:'Rodamientos de rueda',
      reason:'El zumbido en marcha perdió prominencia. La grabación mono no indica eje ni lado.',
      check:'Pide comparar el ruido y la holgura de los cuatro cubos. Conviene descartar desgaste irregular de los neumáticos.'};
  }
  return {zone:'',title:'Sin pieza localizada',
    reason:'El cambio acústico no permite priorizar una pieza.',
    check:symptom==='rolling'?'Pide comparar las vibraciones de cada cubo a la misma velocidad y revisar los neumáticos.':'Pide otra medición con las mismas RPM y posición de micrófono.'};
}
if(typeof module!=='undefined') module.exports=inspection;
