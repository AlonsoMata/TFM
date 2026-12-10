'use strict';
const $ = id => document.getElementById(id);
const BANDS = [
  ['energia_subgrave_pct','Subgrave','20–60 Hz'],['energia_grave_pct','Grave','60–250 Hz'],
  ['energia_medio_bajo_pct','Medios bajos','250–500 Hz'],['energia_medio_pct','Medios','500–2.000 Hz'],
  ['energia_presencia_pct','Presencia','2.000–6.000 Hz'],['energia_agudo_pct','Agudo','6.000–20.000 Hz']
];
const CONTEXT = [['lufs_i','Sonoridad integrada','LUFS'],['true_peak_dbtp','Pico verdadero','dBTP'],['cresta_db','Factor de cresta','dB'],['rango_rms_db','Rango RMS','dB']];
const LABELS = Object.fromEntries([...BANDS.map(([k,n,f])=>[k,{name:n,unit:'%',frequency:f}]),...CONTEXT.map(([k,n,u])=>[k,{name:n,unit:u}])]);
const METRIC_HELP = {
  energia_subgrave_pct:'Proporción de energía entre 20 y 60 Hz. Describe el extremo inferior del espectro.',
  energia_grave_pct:'Proporción de energía entre 60 y 250 Hz. Describe el peso de los graves del pasaje.',
  energia_medio_bajo_pct:'Proporción de energía entre 250 y 500 Hz. Describe cuánto peso tienen los medios bajos.',
  energia_medio_pct:'Proporción de energía entre 500 Hz y 2 kHz. Describe el peso de la zona media.',
  energia_presencia_pct:'Proporción de energía entre 2 y 6 kHz. Describe el peso de la zona de presencia.',
  energia_agudo_pct:'Proporción de energía entre 6 y 20 kHz. Describe cuánto peso tiene el extremo agudo.',
  lufs_i:'Sonoridad percibida durante los 20 segundos analizados. Un valor menos negativo indica mayor sonoridad.',
  true_peak_dbtp:'Pico estimado de la señal reconstruida. Un valor por encima de 0 dBTP no demuestra por sí solo saturación audible.',
  cresta_db:'Diferencia entre el pico de muestra y el nivel RMS de los bloques activos. Un valor mayor indica que el pico destaca más respecto al nivel medio.',
  rango_rms_db:'Diferencia entre los percentiles 90 y 10 del nivel RMS de los bloques activos. Un valor mayor indica más variación de nivel dentro del pasaje.'
};
const STATES = {comparacion_valida:'Comparación disponible',audio_invalido:'Pasaje no válido',sin_perfil_disponible:'Mediciones sin perfil',sin_perfil_comparable:'Contexto no comparable',audio_del_ajuste:'Audio usado en el perfil'};
const fmt = (n,sign=false)=>new Intl.NumberFormat('es-ES',{minimumFractionDigits:2,maximumFractionDigits:2,useGrouping:false,signDisplay:sign?'always':'auto'}).format(n).replace('-','−');
let report=null, personalReferences=null, busy=false, revision=0, selected=null, rowCounter=0;

let audioContext=null, playbackSource=null, playbackToken=0, analyzedAudio=null, decodedAudio=null;
let tooltipOwner=null;

function hideTooltip(owner=tooltipOwner) {
  if(owner!==tooltipOwner) return;
  $('metric-tooltip').hidden=true;
  tooltipOwner=null;
}
function showTooltip(button,text) {
  const tooltip=$('metric-tooltip');
  tooltipOwner=button;
  tooltip.textContent=text;
  tooltip.hidden=false;
  const target=button.getBoundingClientRect();
  const maxLeft=document.documentElement.clientWidth-tooltip.offsetWidth-8;
  tooltip.style.left=Math.max(8,Math.min(target.left,maxLeft))+'px';
  const below=target.bottom+8;
  const top=below+tooltip.offsetHeight<=window.innerHeight-8?below:target.top-tooltip.offsetHeight-8;
  tooltip.style.top=Math.max(8,top)+'px';
}
function addMetricHelp(container,label,text,hoverArea=container) {
  const button=document.createElement('button');
  button.type='button';
  button.className='metric-help';
  button.textContent='?';
  button.setAttribute('aria-label','Qué significa '+label);
  // A persistent description also works when the shared visual tooltip is closed.
  const description=document.createElement('span');
  description.className='sr-only';
  description.id='ayuda-'+label.toLowerCase().replaceAll(/[^a-z0-9]+/g,'-');
  description.textContent=text;
  button.setAttribute('aria-describedby',description.id);
  hoverArea.addEventListener('pointerenter',()=>showTooltip(button,text));
  hoverArea.addEventListener('pointerleave',()=>{if(document.activeElement!==button)hideTooltip(button);});
  button.addEventListener('focus',()=>showTooltip(button,text));
  button.addEventListener('blur',()=>hideTooltip(button));
  button.addEventListener('click',()=>showTooltip(button,text));
  container.append(button,description);
}
document.addEventListener('keydown',event=>{if(event.key==='Escape')hideTooltip();});
window.addEventListener('resize',()=>hideTooltip());
window.addEventListener('scroll',()=>hideTooltip(),{passive:true});

function stopPlayback() {
  playbackToken++;
  if(playbackSource) {
    playbackSource.onended=null;
    playbackSource.stop();
    playbackSource.disconnect();
    playbackSource=null;
  }
  $('play-passage').textContent='Escuchar pasaje';
  $('play-passage').setAttribute('aria-pressed','false');
  $('playback-message').textContent='';
}
async function playPassage() {
  const button=$('play-passage');
  if(button.getAttribute('aria-pressed')==='true') {
    stopPlayback();
    return;
  }
  const passage=report?.pasajes.find(p=>p.pasaje_id===selected);
  if(!analyzedAudio||!passage||!Object.keys(passage.metricas).length) return;
  const token=++playbackToken, file=analyzedAudio;
  button.textContent='Detener';
  button.setAttribute('aria-pressed','true');
  $('playback-message').textContent='Preparando audio…';
  try {
    audioContext??=new AudioContext();
    await audioContext.resume();
    const buffer=decodedAudio??await audioContext.decodeAudioData(await file.arrayBuffer());
    if(token!==playbackToken) return;
    decodedAudio=buffer;
    // Use sample-aligned bounds and let the audio clock stop the source.
    const start=Math.round(passage.inicio_s*buffer.sampleRate)/buffer.sampleRate;
    const duration=Math.min(passage.duracion_s,buffer.duration-start);
    if(duration<=0) throw Error('Intervalo fuera del audio reproducible');
    const source=audioContext.createBufferSource();
    source.buffer=buffer;
    source.connect(audioContext.destination);
    source.onended=()=>stopPlayback();
    source.start(0,start,duration);
    playbackSource=source;
    $('playback-message').textContent='Reproduciendo pasaje.';
  } catch {
    if(token!==playbackToken) return;
    stopPlayback();
    $('playback-message').textContent='El navegador no pudo reproducir este archivo. Prueba con un WAV estéreo.';
  }
}
$('play-passage').addEventListener('click',playPassage);
addMetricHelp($('help-measured'),'valor medido','Porcentaje de la energía analizada del pasaje en esta banda. Las seis bandas suman 100 %.');
addMetricHelp($('help-median'),'mediana','Valor central de esta banda en las canciones de ajuste del perfil.');
addMetricHelp($('help-range'),'rango P05–P95','Entre los percentiles 5 y 95 del corpus de ajuste. Describe ese conjunto de pistas.');
addMetricHelp($('help-delta'),'diferencia frente a la mediana','Valor medido menos mediana, en puntos porcentuales. Por ejemplo, 20 % frente a 15 % equivale a +5 pp.');

function message(text,error=false) { $('message').textContent=text; $('message').hidden=false; $('message').classList.toggle('error',error); }
function invalidate() {
  stopPlayback();hideTooltip();analyzedAudio=null;decodedAudio=null;
  revision++; report=null; personalReferences=null; selected=null; $('result').hidden=true; $('status').textContent='Sin analizar';
  $('bands').replaceChildren(); $('context').replaceChildren(); $('experimental').open=false;
  $('file-name').textContent=$('audio').files[0]?.name||'Sin archivo';
  if(!busy) message('Configuración actualizada. Pulsa Analizar para obtener un informe nuevo.');
}
function addPassage(name='',start=0) {
  if($('passage-inputs').children.length>=12) return;
  const row=document.createElement('div'); row.className='passage-input'; const id=++rowCounter;
  const label=document.createElement('input'); label.value=name; label.required=true; label.maxLength=60; label.className='passage-name'; label.setAttribute('aria-label',`Nombre del pasaje ${id}`);
  const time=document.createElement('input'); time.value=start; time.type='number'; time.min='0'; time.max='86400'; time.step='any'; time.required=true; time.className='passage-start'; time.setAttribute('aria-label',`Inicio en segundos del pasaje ${id}`);
  const remove=document.createElement('button'); remove.type='button'; remove.className='remove'; remove.textContent='×'; remove.setAttribute('aria-label',`Quitar pasaje ${id}`);
  remove.addEventListener('click',()=>{row.remove();invalidate();});
  row.append(label,time,remove); $('passage-inputs').append(row);
}
function inputConfig(file) {
  const passages=[...$('passage-inputs').children].map(row=>({nombre:row.querySelector('.passage-name').value.trim(),inicio_s:Number(row.querySelector('.passage-start').value)}));
  if(!file||file.size===0||file.size>50*1024*1024) throw Error('Elige un archivo de entre 1 byte y 50 MiB.');
  if(!passages.length||new Set(passages.map(p=>p.nombre)).size!==passages.length||passages.some(p=>!p.nombre||!Number.isFinite(p.inicio_s)||p.inicio_s<0||p.inicio_s>86400)) throw Error('Añade pasajes con nombres únicos e inicios válidos.');
  const config={archivo:file.name,etapa:$('stage').value,grupo:$('group').value,pasajes:passages,experimental:$('experimental-mode').checked};
  const files=[...$('references').files];
  if(files.length>5) throw Error('Selecciona hasta cinco referencias MP3.');
  if(files.some(ref=>!ref.name.toLowerCase().endsWith('.mp3')||ref.size===0||ref.size>25*1024*1024)) throw Error('Cada referencia debe ser un MP3 de entre 1 byte y 25 MiB.');
  if(file.size+files.reduce((sum,ref)=>sum+ref.size,0)>150*1024*1024) throw Error('El conjunto de archivos supera los 150 MiB.');
  if(files.length) {
    const starts=[...$('reference-inputs').querySelectorAll('input')].map(input=>input.valueAsNumber);
    if(starts.some(start=>!Number.isFinite(start)||start<0||start>86400)) throw Error('Indica un inicio válido para cada referencia.');
    config.referencias=files.map((ref,index)=>({archivo:ref.name,inicio_s:starts[index],bytes:ref.size}));
  }
  return {config,body:files.length?new Blob([file,...files]):file};
}
function updateReferenceInputs() {
  const inputs=$('reference-inputs'), files=[...$('references').files];
  inputs.replaceChildren();
  $('clear-references').hidden=!files.length;
  for(const [index,file] of files.slice(0,5).entries()) {
    const label=document.createElement('label');
    label.textContent=file.name+' · Inicio (s)';
    const input=document.createElement('input');
    input.type='number'; input.min='0'; input.max='86400'; input.step='any'; input.required=true; input.value='0';
    input.setAttribute('aria-label',`Inicio en segundos de la referencia ${index+1}: ${file.name}`);
    label.append(input);
    inputs.append(label);
  }
}
function setupPersonalComparison(data) {
  personalReferences=data;
  $('personal-comparison').hidden=!data;
  if(!data) return;
  const statuses=$('reference-statuses'), choice=$('reference-choice');
  statuses.replaceChildren(); choice.replaceChildren();
  const options=[];
  if(data.n_validas>1) options.push(['mediana','Mediana de las referencias válidas']);
  for(const [index,ref] of data.pistas.entries()) {
    const row=document.createElement('li');
    row.textContent=`${ref.archivo} · ${ref.inicio_s}–${ref.fin_s} s${ref.motivo?' · '+ref.motivo:''}`;
    statuses.append(row);
    if(!ref.motivo) options.push([String(index),`${ref.archivo} · ${ref.inicio_s}–${ref.fin_s} s`]);
  }
  for(const [value,label] of options) choice.add(new Option(label,value));
  $('personal-summary').textContent=data.n_validas?`${data.n_validas} de ${data.pistas.length} referencias válidas. Las diferencias describen estos pasajes. El modelo del perfil fijo se mantiene separado.`:'Ninguna referencia válida. Consulta el motivo junto a cada pista.';
}
function renderPersonalMetrics(passage) {
  if(!personalReferences) return;
  const table=$('personal-metrics'), choice=$('reference-choice');
  table.replaceChildren();
  const valid=personalReferences.n_validas>0&&Object.keys(passage.metricas).length>0;
  $('personal-table-container').hidden=!valid;
  if(!valid) return;
  const combined=choice.value==='mediana';
  const center=combined?personalReferences.medianas:personalReferences.pistas[Number(choice.value)].metricas;
  $('personal-center-label').textContent=combined?'Mediana':'Referencia';
  for(const [key,metric] of Object.entries(LABELS)) {
    const row=document.createElement('tr'); row.dataset.metric=key;
    const value=passage.metricas[key], baseline=center[key];
    const deltaUnit=metric.unit==='%'?'pp':key==='lufs_i'?'LU':'dB';
    for(const text of [metric.name,fmt(value)+' '+metric.unit,fmt(baseline)+' '+metric.unit,fmt(value-baseline,true)+' '+deltaUnit]) {
      const cell=document.createElement('td');
      cell.textContent=text;
      row.append(cell);
    }
    table.append(row);
  }
}
function renderPassage(id) {
  stopPlayback();hideTooltip();
  const p=report.pasajes.find(p=>p.pasaje_id===id); selected=id;
  renderPersonalMetrics(p);
  document.documentElement.dataset.passage=p.nombre; document.documentElement.dataset.state=p.estado;
  for(const button of $('passage-tabs').children) button.setAttribute('aria-pressed',String(button.dataset.id===id));
  $('status').textContent=STATES[p.estado];
  const hasMetrics=Object.keys(p.metricas).length>0, hasComparison=Object.keys(p.diferencias).length>0;
  $('playback-interval').textContent=hasMetrics?`${p.nombre} · ${p.inicio_s}–${p.fin_s} s`:'';
  $('measurements').hidden=!hasMetrics; $('legend').hidden=!hasComparison;
  $('passage-notice').hidden=p.estado==='comparacion_valida';
  $('passage-notice').textContent=`${STATES[p.estado]}. ${p.motivo||'Las mediciones se conservan; no hay una comparación disponible.'}`;
  $('tonal-title').textContent=`Balance tonal · ${p.nombre} · ${p.inicio_s}–${p.fin_s} s`;
  $('range-note').textContent=hasComparison?`Rango observado en ${report.perfil.canciones_ajuste} canciones de ajuste. No es un objetivo de mezcla. Δ en puntos porcentuales (pp).`:'Sin comparación: — significa no disponible, nunca cero. Las mediciones se conservan.';
  $('bands').replaceChildren(); $('context').replaceChildren();
  if(hasMetrics) {
    for(const [key,label,frequency] of BANDS) {
      const value=p.metricas[key], d=p.diferencias[key], row=document.createElement('tr'); row.dataset.metric=key; row.dataset.value=value;
      const note=d && value>d.p95_perfil?'Sobre P95 observado':d && value<d.p05_perfil?'Bajo P05 observado':'';
      row.innerHTML=`<td><span class="band-name">${label}</span><span class="frequency">${frequency}</span><span class="observed-note">${note}</span></td><td><div class="track" aria-hidden="true">${d?`<span class="observed-range" style="left:${d.p05_perfil}%;width:${d.p95_perfil-d.p05_perfil}%"></span><span class="median-marker" style="left:${d.mediana_perfil}%"></span>`:''}<span class="measured-marker" style="left:${value}%"></span></div></td><td class="measured-value">${fmt(value)} %</td><td>${d?fmt(d.mediana_perfil)+' %':'—'}</td><td class="range-value">${d?fmt(d.p05_perfil)+'–'+fmt(d.p95_perfil)+' %':'—'}</td><td class="delta-value">${d?fmt(d.delta,true)+' pp':'—'}</td>`;
      addMetricHelp(row.querySelector('.band-name'),label,METRIC_HELP[key],row);
      $('bands').append(row);
    }
    for(const [key,label,unit] of CONTEXT) {
      const card=document.createElement('div'); card.className='metric-card'; card.dataset.metric=key;
      card.innerHTML=`<h3>${label}</h3><div class="metric-value">${fmt(p.metricas[key],key==='true_peak_dbtp')} <span>${unit}</span></div>`;
      addMetricHelp(card.querySelector('h3'),label,METRIC_HELP[key],card);
      const comparison=p.diferencias[key];
      if(comparison) {
        const reference=document.createElement('dl');
        reference.className='metric-reference';
        const showSign=key==='true_peak_dbtp';
        const values=[
          ['Mediana del perfil', fmt(comparison.mediana_perfil,showSign)+' '+unit],
          ['Rango P05–P95', fmt(comparison.p05_perfil,showSign)+' a '+fmt(comparison.p95_perfil,showSign)+' '+unit],
          ['Diferencia', fmt(comparison.delta,true)+' '+comparison.unidad_delta]
        ];
        for(const [name,value] of values) {
          const term=document.createElement('dt'), definition=document.createElement('dd');
          term.textContent=name; definition.textContent=value;
          reference.append(term,definition);
        }
        card.append(reference);
      }
      $('context').append(card);
    }
  }
  $('listening-title').textContent=`Qué escuchar · ${p.nombre}, ${p.inicio_s}–${p.fin_s} s`;
  const key=p.metricas_a_escuchar.find(k=>LABELS[k]&&p.metricas[k]!==undefined&&p.diferencias[k]);
  if(key) {
    const info=LABELS[key], d=p.diferencias[key];
    $('listening-text').textContent=`${info.name}${info.frequency?' ('+info.frequency+')':''}: ${fmt(p.metricas[key])} ${info.unit}, ${fmt(d.delta,true)} ${d.unidad_delta} respecto a la mediana. Escucha ${p.inicio_s}–${p.fin_s} s y valora si esta diferencia encaja con tu intención. No identifica un instrumento ni prescribe una corrección.`;
  } else $('listening-text').textContent=`Escucha el intervalo ${p.inicio_s}–${p.fin_s} s y consulta sus mediciones.${personalReferences?.n_validas?' Puedes contrastarlas con tus referencias en el panel inferior.':''}`;
  const scored=typeof p.puntuacion_ml==='number'; $('experimental').hidden=!scored;
  $('experimental-score').textContent=scored?`${p.nombre}: ${fmt(p.puntuacion_ml)} · ${p.marca_ml?'con marca empírica':'sin marca empírica'}.`:'';
  $('experimental-order').textContent=report.orden_escucha_sugerido?`Orden exploratorio: ${report.orden_escucha_sugerido.map(i=>{const cut=report.pasajes.find(q=>q.pasaje_id===i);return `${cut.nombre} (${cut.inicio_s}–${cut.fin_s} s)`;}).join(' → ')}`:'';
}
function render(response) {
  report=response.informe; $('result').hidden=false; $('message').hidden=true;
  setupPersonalComparison(response.referencias_usuario);
  $('profile-counts').textContent=report.perfil.canciones_ajuste?`${report.perfil.canciones_ajuste} canciones de ajuste · ${report.perfil.productores_ajuste} catálogos · ${report.perfil.canciones_calibracion} de calibración`:'Perfil no disponible: se conservan las mediciones.';
  $('report-file').textContent=report.archivo; $('profile-version').textContent=`Perfil: ${response.perfil_version}`;
  $('passage-tabs').replaceChildren();
  for(const p of report.pasajes) {
    const button=document.createElement('button'); button.type='button'; button.className='passage-tab'; button.dataset.id=p.pasaje_id;
    const label=document.createElement('strong'); label.textContent=p.nombre;
    const interval=document.createElement('span'); interval.textContent=`${p.inicio_s}–${p.fin_s} s · ${STATES[p.estado]}`;
    button.append(label,interval); button.addEventListener('click',()=>renderPassage(p.pasaje_id)); $('passage-tabs').append(button);
  }
  renderPassage((report.pasajes.find(p=>Object.keys(p.metricas).length)||report.pasajes[0]).pasaje_id);
}
$('analysis-form').addEventListener('input',invalidate);
$('audio').addEventListener('change',invalidate);
$('references').addEventListener('change',()=>{updateReferenceInputs();invalidate();});
$('clear-references').addEventListener('click',()=>{$('references').value='';updateReferenceInputs();invalidate();$('references').focus();});
$('reference-choice').addEventListener('change',()=>{if(report)renderPersonalMetrics(report.pasajes.find(p=>p.pasaje_id===selected));});
$('add-passage').addEventListener('click',()=>{addPassage(`Pasaje ${rowCounter+1}`,0);invalidate();});
$('analysis-form').addEventListener('submit',async event=>{
  event.preventDefault(); if(busy) return;
  let request; const file=$('audio').files[0];
  try { request=inputConfig(file); } catch(error) { invalidate();message(error.message,true);return; }
  invalidate();const current=revision;busy=true;$('form-fields').disabled=true;$('analysis-form').setAttribute('aria-busy','true');$('status').textContent='Analizando…';message('Analizando pasajes… El formulario se conserva.');
  try {
    const response=await fetch('/api/analyze',{method:'POST',headers:{'Content-Type':'application/octet-stream','X-MixCheck-Config':encodeURIComponent(JSON.stringify(request.config))},body:request.body});
    const body=await response.json();if(!response.ok) throw Error(body.error||'No se pudo analizar el archivo.');
    if(current===revision) {analyzedAudio=file;render(body);}
  } catch(error) {report=null;$('result').hidden=true;$('status').textContent='Análisis no disponible';message(error.message||'No hay conexión con el servicio local.',true);}
  finally {busy=false;$('form-fields').disabled=false;$('analysis-form').setAttribute('aria-busy','false');}
});
addPassage('A',0);addPassage('B',20);
fetch('/api/health').then(r=>{if(!r.ok)throw Error();return r.json();}).then(info=>{$('service-status').textContent=`Servicio local listo · ${info.perfil_disponible?'perfil verificado':'sin perfil'}`;}).catch(()=>{message('No se puede conectar con el servicio. Arranca MixCheck con iniciar_mvp.ps1.',true);$('service-status').textContent='Servicio no disponible';});
