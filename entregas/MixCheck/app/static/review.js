'use strict';

const toneGuides = {
  energia_subgrave_pct: ['Subgrave', '20–60 Hz',
    ['Aísla bombo y bajo por separado. Fíjate en la cola y comprueba si ambos dejan energía cuando ya terminó el golpe.',
     'Si una sola pista sostiene la cola, acorta primero su envolvente. Si sobra energía incluso en las notas útiles, prueba un shelf suave alrededor de 40–50 Hz en esa pista.',
     'Alterna el ajuste en mono y a volumen igualado. Conserva el peso de la nota más baja y comprueba que el golpe siguiente gana definición.'],
    ['Comprueba en un sistema que reproduzca subgrave si falta la fundamental o si el bajo conserva peso gracias a sus armónicos.',
     'Si la fundamental está filtrada, compara el filtro paso alto con su frecuencia de corte algo más baja. Si la fuente ya es audible, prueba su fader antes de reforzar el bus.',
     'Comprueba que se recupera peso en las notas bajas sin generar una cola que tape el bombo.']],
  energia_grave_pct: ['Grave', '60–250 Hz',
    ['Identifica qué cambia al silenciar brevemente bombo y bajo por separado. Si se tapan entre sí, comprueba cuándo coinciden sus colas.',
     'Si sobra cuerpo constante, barre en la fuente entre 90 y 180 Hz y prueba un recorte ancho de 0,5–1,5 dB solo si localizas la zona. Si el choque es puntual, prueba acortar la cola o automatizar esos golpes.',
     'Compara el estribillo completo a sonoridad igualada. Mantén el ajuste si mejora la separación entre bombo y bajo sin adelgazar el ritmo.'],
    ['Distingue si falta cuerpo en el golpe o en la nota sostenida. Compara el pasaje en mono a sonoridad igualada.',
     'Revisa el fader y el filtro paso alto de la fuente afectada. Si su nivel ya encaja, prueba un ajuste ancho y pequeño donde la fundamental aporte cuerpo.',
     'Comprueba que la nota recupera definición sin tapar la pegada del bombo ni reducir demasiado el margen de pico.']],
  energia_medio_bajo_pct: ['Medios bajos', '250–500 Hz',
    ['Escucha si varias capas se acumulan en las notas sostenidas. Alterna teclas, guitarras, pads y reverbs según el material disponible.',
     'Si una capa secundaria enmascara el motivo, prueba a bajar su fader o un recorte ancho y leve alrededor de 300–400 Hz. Si el exceso viene de la reverb, filtra el retorno antes de tocar la pista seca.',
     'El elemento principal debe ganar espacio y conservar cuerpo. Si la mezcla empieza a sonar hueca, reduce el recorte.'],
    ['Escucha si el pasaje suena hueco o si simplemente tiene menos capas que la referencia.',
     'Desactiva temporalmente recortes anchos entre 250 y 500 Hz en la pista que debería aportar cuerpo. Si el problema es de nivel, recupera antes algo de fader.',
     'Compara a sonoridad igualada. La restitución debe aportar cuerpo sin devolver el enmascaramiento.']],
  energia_medio_pct: ['Medios', '500 Hz–2 kHz',
    ['Comprueba si el motivo domina de forma intencional o si aparece una resonancia nasal que distrae en un altavoz pequeño.',
     'Si hay una resonancia repetible, localízala por oído en la pista responsable y prueba un recorte pequeño. Si el problema es toda la capa, empieza por el fader.',
     'Conserva inteligibilidad y textura. Si el motivo pierde definición en mono, reduce el ajuste.'],
    ['Comprueba si el elemento principal sigue siendo reconocible a bajo volumen y en un altavoz pequeño.',
     'Recupera primero nivel en la pista protagonista o atenúa la capa que la tapa. Si ya hay un recorte ancho en esta zona, compáralo con el bypass.',
     'El motivo debe ganar lectura sin hacerse nasal en el estribillo.']],
  energia_presencia_pct: ['Presencia', '2–6 kHz',
    ['Escucha si la dureza aparece solo en ataques, consonantes o golpes determinados.',
     'Si detectas picos intermitentes en una pista, prueba automatización o EQ dinámica en la zona que localices. Empieza con 1–2 dB de reducción durante el evento y compara.',
     'Conserva ataque e inteligibilidad a volumen igualado. Si el pasaje queda apagado, reduce la acción del procesador.'],
    ['Escucha si los ataques pierden lectura al entrar el grave o al pasar a mono.',
     'Si hay enmascaramiento, despeja o baja antes la capa que tapa el ataque. Si falta definición en una pista aislada, prueba un realce ancho de hasta 1 dB en la zona que identifiques.',
     'Comprueba que recuperas definición sin endurecer consonantes, platos o transitorios.']],
  energia_agudo_pct: ['Agudos', '6–20 kHz',
    ['Distingue una sibilancia puntual de un brillo constante en platos, hats o retornos.',
     'Para eventos puntuales, prueba de-esser o EQ dinámica en la pista. Para una capa constantemente brillante, compara bajar su fader o un shelf suave sobre 8–12 kHz.',
     'Escucha al mismo nivel y comprueba que baja la fatiga mientras se conserva el aire y el detalle.'],
    ['Comprueba si realmente falta aire o si la referencia solo tiene más hats o una reverb más brillante.',
     'Revisa filtros paso bajo y de-essing en la pista que aporta el detalle. Si confirmas que falta aire, prueba un shelf de 0,5–1 dB sobre 10–12 kHz en esa fuente.',
     'Mantén el ajuste solo si mejora el detalle a igual sonoridad sin levantar siseo, ruido o platos.']]
};

const contextLabels = {
  lufs_i:['Sonoridad integrada','LUFS','LU'],
  true_peak_dbtp:['Pico verdadero','dBTP','dB'],
  cresta_db:['Factor de cresta','dB','dB'],
  rango_rms_db:['Rango RMS','dB','dB']
};
const reviewNumber = new Intl.NumberFormat('es-ES', {maximumFractionDigits:2});
function signedReview(value) {
  return (value>0?'+':'')+reviewNumber.format(value);
}
function reviewComparison(passage, personal, key) {
  const range=personal?null:passage.diferencias[key];
  const center=personal?.[key]??range?.mediana_perfil;
  const measured=passage.metricas[key];
  return {measured,center,delta:center===undefined?null:measured-center,range,
    outside:range?Math.max(0,range.p05_perfil-measured,measured-range.p95_perfil):0};
}
function evidenceText(comparison, personal, unit, deltaUnit) {
  const {measured,center,delta,range}=comparison;
  const value=`${reviewNumber.format(measured)} ${unit}`;
  if(center===undefined) return `Pasaje ${value}.`;
  const source=personal?'referencia elegida':'mediana del perfil';
  const span=range?` · P05–P95 ${reviewNumber.format(range.p05_perfil)} a ${reviewNumber.format(range.p95_perfil)} ${unit}`:'';
  return `Pasaje ${value} · ${source} ${reviewNumber.format(center)} ${unit} · ${signedReview(delta)} ${deltaUnit}${span}`;
}
function tonalChecks(passage, personal, focus) {
  return Object.entries(toneGuides).map(([id,[label,frequency,high,low]])=>{
    const comparison=reviewComparison(passage,personal,id);
    const {delta,range,outside}=comparison;
    const relative=delta===null?0:100*Math.abs(delta)/Math.max(comparison.center,1);
    // Keep tiny proportional changes or departures within the profile descriptive.
    const actionNeeded=personal?Math.abs(delta)>=1&&relative>15:outside>=0.1;
    const direction=delta>0?'por encima':'por debajo';
    const directional=delta>0?high:low;
    const [listen,trial,verify]=actionNeeded?directional:delta!==null&&Math.abs(delta)>=0.35&&relative>15?[
      directional[0],
      `Prueba opcional si la diferencia se oye y quieres acercarte a la comparación. ${directional[1]}`,
      directional[2]
    ]:[
      delta===null?'Compara secciones con una función similar y al mismo nivel.':directional[0],
      delta!==null?'Conserva el ajuste si el balance funciona de oído y encaja con el arreglo.':
        'Añade una referencia comparable para orientar una decisión de EQ.',
      'Escucha el paso al siguiente pasaje para comprobar que la sección conserva su intención.'
    ];
    const status=delta===null?'Sin referencia':range?(outside>0?`Fuera del rango · ${direction}`:'Dentro del rango observado'):
      relative<=5?'Coincidencia muy alta':relative<=15?'Cerca de la referencia':direction==='por encima'?'Más energía':'Menos energía';
    const priority=actionNeeded?(focus==='mezcla'?60:33)+Math.min(personal?Math.abs(delta):outside,18):0;
    return {id,label:`${label} · ${frequency}`,status,priority,direction:delta===null||delta===0?null:delta>0?'alto':'bajo',delta,
      evidence:evidenceText(comparison,personal,'%', 'pp'),listen,trial,verify};
  });
}
function contextChecks(passage, personal, focus, stage) {
  const loudness=reviewComparison(passage,personal,'lufs_i');
  const peak=reviewComparison(passage,personal,'true_peak_dbtp');
  const projected=peak.measured-loudness.delta;
  const truePeakLimit=peak.center===undefined?0:Math.min(0,peak.center);
  const recentPeak=peak.measured>=0;
  const loudnessGap=loudness.delta!==null&&Math.abs(loudness.delta)>=1;
  return Object.entries(contextLabels).map(([id,[label,unit,deltaUnit]])=>{
    const comparison=reviewComparison(passage,personal,id);
    const {delta,outside}=comparison;
    let status=delta===null?'Sin referencia':outside>0?'Fuera del rango observado':'Comparación medida';
    let priority=0, listen, trial, verify;
    if(id==='lufs_i') {
      priority=loudnessGap?(focus==='mastering'?85:53):0;
      listen=delta===null?'Escucha cómo cambia la intensidad entre secciones y cuál es su función en el arreglo.':
        'Iguala la sonoridad en reproducción y comprueba si lo que parecía mejor era solo el nivel.';
      if(delta===null) trial='Añade una referencia de la misma etapa para decidir si el nivel acompaña la intención de publicación.';
      else if(delta>=1) trial=`Para acercarte a la comparación, prueba atenuar la salida ${reviewNumber.format(delta)} dB y volver a medir. Si estás verificando pegada, compara también el bypass del limitador a nivel igualado.`;
      else if(delta<=-1&&projected>truePeakLimit) {
        status=projected>0?'Subir ganancia superaría 0 dBTP':'Subir ganancia superaría el pico de la comparación';
        trial=`Igualar solo con ganancia requeriría aproximadamente +${reviewNumber.format(-delta)} dB y llevaría el pico a ${signedReview(projected)} dBTP. Revisa primero qué transitorios sobresalen y vuelve a medir. Si buscas más nivel de salida, prueba una limitación gradual en una copia.`;
      } else if(delta<=-1) trial=`Prueba un incremento de salida menor que la diferencia de ${reviewNumber.format(-delta)} LU y vuelve a medir el pico verdadero tras exportar.`;
      else trial='La diferencia de sonoridad es menor de 1 LU. Prioriza balance y transitorios antes de ajustar nivel.';
      if(stage==='mezcla'&&delta<=-1) {
        trial=`Si tu referencia está masterizada, iguala el nivel solo en la escucha. Conserva margen en la mezcla y aplaza la decisión de sonoridad final hasta el máster. ${projected>truePeakLimit?`Igualar por ganancia llevaría el pico a ${signedReview(projected)} dBTP.`:''}`.trim();
      }
      verify='Mide también la exportación completa y conserva la diferencia si responde a la intención del arreglo o del máster.';
    } else if(id==='true_peak_dbtp') {
      priority=recentPeak?100:peak.measured>=-1?(focus==='mastering'?89:63):delta>0&&outside>0?58:0;
      if(recentPeak) status='Pico estimado de 0 dBTP o más';
      else if(peak.measured>=-1) status='Poco margen antes de 0 dBTP';
      listen='Busca los ataques más altos en el medidor de pico verdadero del DAW y comprueba si coinciden con distorsión audible.';
      trial=peak.measured>=-1?'Mide una exportación con algo menos de ganancia de salida o con un techo de limitador ajustado al formato de destino. Si solo sobresalen unos golpes, prueba ganancia de clip antes de limitar todo el bus.':
        'Conserva el margen si los ataques funcionan. Si cambias EQ o nivel, vuelve a medir el pico verdadero en el archivo exportado.';
      verify='Compara la exportación y, si vas a codificar, una versión decodificada. Un pico parecido al de la referencia no garantiza una exportación limpia.';
    } else if(id==='cresta_db') {
      priority=delta!==null&&(outside>0||personal&&Math.abs(delta)>=2)?(focus==='dinamica'?77:54):0;
      listen=delta===null?'Escucha cuánto destacan los ataques sobre el cuerpo del pasaje.':
        delta>0?'Escucha si unos pocos golpes destacan por encima del cuerpo del pasaje.':'Comprueba a igual sonoridad si el ataque ha perdido pegada respecto a la referencia.';
      trial=delta>0?'Si se trata de golpes aislados, prueba a bajar 1–2 dB con la ganancia de clip en esos eventos. Si sucede de forma repetida, compara compresión leve en la fuente antes de tocar el bus principal.':
        delta===null?'Escucha el bypass de la dinámica a igual sonoridad para valorar hasta qué punto quieres conservar los ataques.':
        'Compara el limitador o el compresor con menos reducción de ganancia. Si recuperas demasiado pico a la vez, vuelve a ajustar salida y mide de nuevo.';
      if(delta!==null&&!priority) trial=Math.abs(delta)>=2?`La diferencia tiene menor prioridad. ${trial}`:
        'Conserva los transitorios si encajan con el arreglo.';
      verify='El ataque debe encajar con el resto del pasaje. Revisa el pico verdadero después del cambio y valora el resultado a igual sonoridad.';
    } else {
      priority=delta!==null&&(outside>0||personal&&Math.abs(delta)>=2)?(focus==='dinamica'?76:51):0;
      listen=delta>0?'Escucha si los cambios de intensidad son parte del arreglo o si algunas frases desaparecen.':'Escucha si los golpes y las frases tienen la separación de nivel que buscas.';
      trial=delta>0?'Si una frase queda enterrada, corrige solo ese tramo con automatización de volumen antes de aumentar la compresión global.':
        delta===null?'Compara los cambios de intensidad entre frases y secciones con el objetivo musical en mente.':
        'Si el pasaje perdió contraste, compara con menos compresión de bus o recupera las diferencias entre frases mediante automatización puntual.';
      if(delta!==null&&!priority) trial=Math.abs(delta)>=2?`La diferencia tiene menor prioridad. ${trial}`:
        'Conserva el contraste si la intención musical se entiende.';
      verify='Compara varios fragmentos equivalentes. Evalúa el contraste dentro de cada pasaje por separado de su sonoridad media y de su pico más alto.';
    }
    return {id,label,status,priority,direction:delta===null||delta===0?null:delta>0?'alto':'bajo',
      evidence:evidenceText(comparison,personal,unit,deltaUnit),listen,trial,verify};
  });
}

function reviewPlan(passage, personal, model, focus, stage) {
  const bands=tonalChecks(passage,personal,focus), context=contextChecks(passage,personal,focus,stage);
  const signals=[...bands,...context].filter(item=>item.priority>0).map(item=>({
    ...item, sources:[item.id==='true_peak_dbtp'&&passage.metricas.true_peak_dbtp>=-1?'Medición del pasaje':
      personal?'Tu referencia':'Perfil fijo']
  }));
  let modelCard;
  if(model) {
    const guidance=experimentalGuidance(passage,model);
    const priority=passage.marca_ml?88:47;
    modelCard=signals.find(item=>item.id===guidance.checkId&&item.direction===model.direccion);
    if(modelCard) {
      modelCard.priority=Math.max(modelCard.priority,priority);
      modelCard.sources.push('Modelo de anomalías');
    } else {
      modelCard={id:`modelo-${model.dimension}`,priority,label:model.etiqueta,sources:['Modelo de anomalías'],
        relatedCheckId:[...bands,...context].find(item=>item.id===guidance.checkId&&item.direction===model.direccion)?.id,
        evidence:'Hallazgo frente al perfil fijo de hip-hop instrumental.',
        listen:guidance.listen,trial:guidance.trial,verify:guidance.verify};
      signals.push(modelCard);
    }
  }
  const priorities=signals.sort((a,b)=>b.priority-a.priority).slice(0,3);
  if(passage.marca_ml&&modelCard&&!priorities.includes(modelCard)) priorities[2]=modelCard;
  return {bands,context,priorities,modelCard};
}
function experimentalGuidance(passage, finding) {
  const groups={
    subgrave:['energia_subgrave_pct'],grave:['energia_grave_pct'],
    medios:['energia_medio_bajo_pct','energia_medio_pct'],
    presencia_agudo:['energia_presencia_pct','energia_agudo_pct']
  };
  const fallback={listen:finding.escucha,trial:finding.prueba,
    verify:'Compara el resultado a igual sonoridad. La intervención estadística describe un cambio en las mediciones.'};
  const group=groups[finding.dimension];
  if(!group) {
    const match=contextChecks(passage,null,'dinamica').find(check=>check.id===finding.dimension);
    return match?.priority&&match.direction===finding.direccion?{...match,checkId:match.id}:fallback;
  }
  const match=tonalChecks(passage,null,'mezcla').filter(check=>group.includes(check.id)&&check.direction===finding.direccion)
    .sort((a,b)=>Math.abs(b.delta)-Math.abs(a.delta))[0];
  if(!match) return fallback;
  const [listen,trial,verify]=toneGuides[match.id][finding.direccion==='alto'?2:3];
  return {checkId:match.id,listen,trial,verify};
}

function comparisonAttenuation(target, reference) {
  // Match to the quieter passage, so the browser never boosts either file.
  const quiet=Math.min(target,reference);
  return [10**((quiet-target)/20),10**((quiet-reference)/20)];
}
