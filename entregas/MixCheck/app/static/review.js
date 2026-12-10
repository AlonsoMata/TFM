'use strict';

const reviewGuides = {
  energia_subgrave_pct: ['Subgrave', 'Comprueba si las colas graves ocultan ataques o si las notas más bajas pierden peso.'],
  energia_grave_pct: ['Grave', 'Escucha si puedes distinguir el ataque del bombo y las notas del bajo cuando coinciden.'],
  energia_medio_bajo_pct: ['Medios bajos', 'Comprueba si el cuerpo del arreglo tapa al elemento principal en las secciones densas.'],
  energia_medio_pct: ['Medios', 'Comprueba si puedes seguir el motivo principal cuando entra el arreglo completo.'],
  energia_presencia_pct: ['Presencia', 'Escucha si los ataques sobresalen o quedan enterrados al comparar pasajes equivalentes.'],
  energia_agudo_pct: ['Agudos', 'Escucha la definición de los detalles brillantes y si llega a resultar fatigante.']
};
const reviewNumber = new Intl.NumberFormat('es-ES', {maximumFractionDigits:2});
function signedReview(value) {
  return (value>0?'+':'')+reviewNumber.format(value);
}

function reviewPlan(passage, personal, model, focus) {
  const m=passage.metricas;
  const signals=[];
  if(m.true_peak_dbtp>=0) {
    signals.push({id:'true-peak', priority:100, label:'Comprueba el margen de pico',
      evidence:`Pico verdadero estimado de ${signedReview(m.true_peak_dbtp)} dBTP en este pasaje.`,
      action:'Revisa los picos en la exportación del DAW. Prueba a bajar el nivel de salida, vuelve a exportar y mide otra vez. Escucha si el original presenta distorsión.'});
  }
  if(personal && Math.abs(m.lufs_i-personal.lufs_i)>=3) {
    signals.push({id:'loudness', priority:focus==='mastering'?85:57, label:'Compara a sonoridad igualada',
      evidence:`Diferencia de ${signedReview(m.lufs_i-personal.lufs_i)} LU frente al pasaje de referencia.`,
      action:'Iguala el nivel de escucha antes de decidir sobre EQ o limitación. Vuelve a comparar ataques y cuerpo con ambos pasajes a un nivel parecido.'});
  }
  const tonal=[];
  for(const [key,[label,listen]] of Object.entries(reviewGuides)) {
    const r=passage.diferencias[key];
    if(!personal&&!r) continue;
    const center=personal?personal[key]:r.mediana_perfil;
    const value=m[key], delta=value-center;
    const excess=personal?Math.abs(delta):Math.max(r.p05_perfil-value,value-r.p95_perfil);
    if(excess<(personal?2:1)) continue;
    tonal.push({id:key, priority:(focus==='mezcla'?60:33)+Math.min(excess,18), label:`${label} ${delta>0?'por encima':'por debajo'} de la comparación`,
      evidence:`${signedReview(delta)} pp frente a ${personal?'tu referencia':'la mediana del perfil'}.${personal?'':` Rango observado de ${reviewNumber.format(r.p05_perfil)} a ${reviewNumber.format(r.p95_perfil)} %.`}`,
      action:`${listen} Si interfiere con tu intención, compara una versión con un ajuste suave en la pista que identifiques.`});
  }
  tonal.sort((a,b)=>b.priority-a.priority);
  signals.push(...tonal.slice(0,1));
  for(const [key,label] of [['cresta_db','Factor de cresta'],['rango_rms_db','Variación de nivel']]) {
    const r=passage.diferencias[key];
    if(!personal&&!r) continue;
    const delta=m[key]-(personal?personal[key]:r.mediana_perfil);
    const outside=personal?Math.abs(delta)>=3:m[key]<r.p05_perfil||m[key]>r.p95_perfil;
    if(!outside) continue;
    signals.push({id:key, priority:(focus==='dinamica'?76:42)+Math.min(Math.abs(delta),8), label,
      evidence:`${signedReview(delta)} dB frente a ${personal?'tu referencia':'la mediana del perfil'}.`,
      action:key==='cresta_db'?'Iguala el nivel y escucha si los ataques pierden pegada o sobresalen demasiado. Si detectas el efecto, compara un ajuste de compresión o ganancia de clip en la fuente que lo produce.':
        'Escucha si los cambios de intensidad acompañan al arreglo. Si algún cambio distrae, prueba automatización puntual y compara en contexto.'});
  }
  if(model) {
    signals.push({id:`modelo-${model.dimension}`, priority:passage.marca_ml?79:47, label:`Modelo · ${model.etiqueta}`,
      evidence:`Perfil fijo. Distancia ${reviewNumber.format(passage.puntuacion_ml)} → ${reviewNumber.format(model.distancia_simulada)} al simular esa medida.`,
      action:`${model.escucha} ${model.prueba}`});
  }
  return signals.sort((a,b)=>b.priority-a.priority).slice(0,3);
}

function comparisonAttenuation(target, reference) {
  // Match to the quieter passage, so the browser never boosts either file.
  const quiet=Math.min(target,reference);
  return [10**((quiet-target)/20),10**((quiet-reference)/20)];
}
