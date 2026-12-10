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
const REFERENCE_DURATION=20;
const referenceSeconds=new Intl.NumberFormat('es-ES',{maximumFractionDigits:2,useGrouping:false});
const referenceInterval=(start,end)=>`${referenceSeconds.format(start)}–${referenceSeconds.format(end)} s`;
const TONE_LEVELS=[
  {limit:5, color:'purple', label:'Coincidencia muy alta', range:'≤5 %'},
  {limit:15, color:'green', label:'Cerca', range:'>5–15 %'},
  {limit:35, color:'orange', label:'Diferencia moderada', range:'>15–35 %'},
  {limit:Infinity, color:'red', label:'Lejos', range:'>35 %'}
];
let report=null, personalReferences=null, experimentalDetail=null, busy=false, revision=0, selected=null, rowCounter=0;

let audioContext=null, playbackSource=null, playbackGain=null, playbackToken=0, analyzedAudio=null, decodedClip=null, activePlayer=null;
const reviewedFindings=new Set();
let waveformRevision=0, waveformQueue=Promise.resolve();
let tooltipOwner=null, tooltipArea=null;

function hideTooltip(owner=tooltipOwner) {
  if(owner!==tooltipOwner) return;
  $('metric-tooltip').hidden=true;
  tooltipOwner=null;
  tooltipArea=null;
}
function showTooltip(button,text,area=button) {
  const tooltip=$('metric-tooltip');
  tooltipOwner=button;
  tooltipArea=area;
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
  hoverArea.addEventListener('pointerenter',()=>showTooltip(button,text,hoverArea));
  hoverArea.addEventListener('pointerleave',()=>{if(document.activeElement!==button)hideTooltip(button);});
  button.addEventListener('focus',()=>showTooltip(button,text));
  button.addEventListener('blur',()=>hideTooltip(button));
  button.addEventListener('click',()=>showTooltip(button,text));
  container.append(button,description);
}
document.addEventListener('keydown',event=>{if(event.key==='Escape')hideTooltip();});
window.addEventListener('resize',()=>hideTooltip());
window.addEventListener('scroll',()=>{
  if(tooltipOwner?.isConnected&&(tooltipOwner===document.activeElement||tooltipArea.matches(':hover'))) {
    showTooltip(tooltipOwner,$('metric-tooltip').textContent,tooltipArea);
  } else hideTooltip();
},{passive:true});

function stopPlayback() {
  playbackToken++;
  if(playbackSource) {
    playbackSource.onended=null;
    playbackSource.stop();
    playbackSource.disconnect();
    playbackSource=null;
  }
  playbackGain?.disconnect();
  playbackGain=null;
  if(activePlayer) {
    const {button,status,label}=activePlayer;
    button.textContent=label;
    button.setAttribute('aria-pressed','false');
    status.textContent='';
    activePlayer=null;
  }
}
async function playClip(file,startSeconds,clipDuration,button,status,label,attenuation=1,mono=false) {
  const wasActive=activePlayer?.button===button;
  stopPlayback();
  if(wasActive) return;
  const token=playbackToken;
  activePlayer={button,status,label};
  button.textContent='Detener';
  button.setAttribute('aria-pressed','true');
  status.textContent='Preparando audio…';
  try {
    audioContext??=new AudioContext();
    await audioContext.resume();
    const buffer=decodedClip?.file===file?decodedClip.buffer:await audioContext.decodeAudioData(await file.arrayBuffer());
    if(token!==playbackToken) return;
    decodedClip={file,buffer};
    // Use sample-aligned bounds and let the audio clock stop the source.
    const start=Math.round(startSeconds*buffer.sampleRate)/buffer.sampleRate;
    const duration=Math.min(clipDuration,buffer.duration-start);
    if(duration<=0) throw Error('Intervalo fuera del audio reproducible');
    const source=audioContext.createBufferSource();
    source.buffer=buffer;
    if(attenuation<1||mono) {
      playbackGain=audioContext.createGain();
      playbackGain.gain.value=attenuation;
      if(mono) {
        playbackGain.channelCount=1;
        playbackGain.channelCountMode='explicit';
      }
      source.connect(playbackGain).connect(audioContext.destination);
    } else source.connect(audioContext.destination);
    source.onended=()=>stopPlayback();
    source.start(0,start,duration);
    playbackSource=source;
    status.textContent='Reproduciendo pasaje.';
  } catch {
    if(token!==playbackToken) return;
    stopPlayback();
    status.textContent='El navegador no pudo reproducir este archivo.';
  }
}
function selectedPassage() {
  return report?.pasajes.find(p=>p.pasaje_id===selected);
}
function playSelected(button,status,attenuation=1,mono=false) {
  const passage=selectedPassage();
  if(!analyzedAudio||!passage||!Object.keys(passage.metricas).length) return;
  playClip(analyzedAudio,passage.inicio_s,passage.duracion_s,button,status,'Escuchar pasaje',attenuation,mono);
}
function selectedAudioReference() {
  const choice=$('reference-choice').value;
  if(!personalReferences?.n_validas||choice==='mediana') return null;
  const ref=personalReferences.pistas[Number(choice)];
  const file=$('references').files[Number(choice)];
  return ref&&file?{ref,file}:null;
}
function playbackLevels(reference) {
  return reference&&$('ab-level').checked?
    comparisonAttenuation(selectedPassage().metricas.lufs_i,reference.ref.metricas.lufs_i):[1,1];
}
$('play-passage').addEventListener('click',()=>playSelected($('play-passage'),$('playback-message'),
  playbackLevels(selectedAudioReference())[0],$('audition-mono').checked));
$('play-comparison').addEventListener('click',()=>{
  const reference=selectedAudioReference();
  if(reference) playClip(reference.file,reference.ref.inicio_s,reference.ref.fin_s-reference.ref.inicio_s,
    $('play-comparison'),$('playback-message'),'Escuchar referencia',playbackLevels(reference)[1],$('audition-mono').checked);
});
$('ab-level').addEventListener('change',stopPlayback);
$('audition-mono').addEventListener('change',stopPlayback);
addMetricHelp($('help-measured'),'valor medido','Porcentaje de la energía analizada del pasaje en esta banda. Las seis bandas suman 100 %.');
addMetricHelp($('help-median'),'valor de comparación','Energía de la referencia elegida o mediana de las referencias. Con el perfil fijo se usa la mediana de sus canciones de ajuste.');
addMetricHelp($('help-range'),'rango P05–P95','Entre los percentiles 5 y 95 del corpus de ajuste. Describe ese conjunto de pistas.');
addMetricHelp($('help-delta'),'diferencia','Valor medido menos el valor de comparación, en puntos porcentuales. Por ejemplo, 20 % frente a 15 % equivale a +5 pp.');
for(const level of TONE_LEVELS) {
  const item=document.createElement('li');
  item.dataset.tone=level.color;
  item.textContent=`${level.label} · ${level.range}`;
  $('similarity-legend').append(item);
}

function message(text,error=false) { $('message').textContent=text; $('message').hidden=false; $('message').classList.toggle('error',error); }
function invalidate() {
  stopPlayback();hideTooltip();analyzedAudio=null;
  revision++; report=null; personalReferences=null; experimentalDetail=null; selected=null; $('result').hidden=true; $('status').textContent='Sin analizar';
  reviewedFindings.clear();
  $('bands').replaceChildren(); $('context').replaceChildren();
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
    const starts=[...$('reference-inputs').querySelectorAll('.reference-start')].map(input=>input.valueAsNumber);
    if(starts.some(start=>!Number.isFinite(start)||start<0||start>86400)) throw Error('Indica un inicio válido para cada referencia.');
    config.referencias=files.map((ref,index)=>({archivo:ref.name,inicio_s:starts[index],bytes:ref.size}));
  }
  return {config,body:files.length?new Blob([file,...files]):file};
}
function drawWaveform(canvas,buffer) {
  const context=canvas.getContext('2d');
  const channels=Array.from({length:buffer.numberOfChannels},(_,index)=>buffer.getChannelData(index));
  const middle=canvas.height/2;
  context.fillStyle='#387d70';
  for(let x=0;x<canvas.width;x++) {
    const first=Math.floor(x*buffer.length/canvas.width);
    const end=Math.floor((x+1)*buffer.length/canvas.width);
    let min=0, max=0;
    for(const channel of channels) {
      for(let i=first;i<end;i++) {
        min=Math.min(min,channel[i]);
        max=Math.max(max,channel[i]);
      }
    }
    context.fillRect(x,middle*(1-max),1,Math.max(1,middle*(max-min)));
  }
}
function referenceCard(file,index) {
  const card=$('reference-card').content.firstElementChild.cloneNode(true);
  const find=selector=>card.querySelector(selector);
  const input=find('.reference-start'), slider=find('.reference-slider');
  const wave=find('.reference-wave'), region=find('.reference-region');
  const play=find('.reference-play'), interval=find('.reference-interval');
  const status=find('.reference-message'), playbackStatus=find('.reference-playback-message');
  const description=`referencia ${index+1}: ${file.name}`;
  let duration=0, maxStart=0, dragOffset=0;
  find('h3').textContent=file.name;
  input.setAttribute('aria-label',`Inicio en segundos de la ${description}`);
  slider.setAttribute('aria-label',`Desplazar pasaje de la ${description}`);
  play.setAttribute('aria-label',`Escuchar pasaje de la ${description}`);
  function updateSelection() {
    const start=input.valueAsNumber;
    const valid=Number.isFinite(start)&&start>=0&&start<=maxStart&&duration>=REFERENCE_DURATION;
    if(duration) {
      const position=Math.min(maxStart,Math.max(0,start||0));
      region.style.left=100*position/duration+'%';
      region.style.width=100*Math.min(REFERENCE_DURATION,duration)/duration+'%';
      slider.value=position;
    }
    const label=Number.isFinite(start)?referenceInterval(start,start+REFERENCE_DURATION):'';
    interval.textContent=label;
    slider.setAttribute('aria-valuetext',label);
    play.disabled=!valid;
  }
  function moveSelection(start) {
    const snapped=Math.min(maxStart,Math.max(0,Math.round(start*100)/100));
    if(snapped===input.valueAsNumber) return;
    input.value=snapped;
    updateSelection();
    invalidate();
  }
  function timeAt(event) {
    const bounds=wave.getBoundingClientRect();
    return (event.clientX-bounds.left)/bounds.width*duration;
  }
  wave.addEventListener('pointerdown',event=>{
    if(busy||!event.isPrimary||event.button!==0||!maxStart) return;
    const time=timeAt(event), start=input.valueAsNumber;
    dragOffset=time>=start&&time<=start+REFERENCE_DURATION?time-start:REFERENCE_DURATION/2;
    wave.setPointerCapture(event.pointerId);
    moveSelection(time-dragOffset);
  });
  wave.addEventListener('pointermove',event=>{
    if(!busy&&wave.hasPointerCapture(event.pointerId)) moveSelection(timeAt(event)-dragOffset);
  });
  slider.addEventListener('input',()=>moveSelection(slider.valueAsNumber));
  input.addEventListener('input',()=>{updateSelection();invalidate();});
  play.addEventListener('click',()=>playClip(file,input.valueAsNumber,REFERENCE_DURATION,play,playbackStatus,'Escuchar referencia'));
  updateSelection();
  return {card, async load(decoder,current) {
    if(!current()) return;
    try {
      if(!/\.mp3$/i.test(file.name)||!file.size||file.size>25*1024*1024) throw Error();
      const buffer=await decoder.decodeAudioData(await file.arrayBuffer());
      if(!current()) return;
      duration=buffer.duration;
      maxStart=Math.min(86400,Math.max(0,Math.floor((duration-REFERENCE_DURATION)*100)/100));
      drawWaveform(find('canvas'),buffer);
      wave.hidden=false;
      slider.hidden=false;
      slider.disabled=!maxStart;
      slider.max=maxStart;
      input.max=maxStart;
      updateSelection();
      if(duration<REFERENCE_DURATION) interval.textContent='';
      status.textContent=duration<REFERENCE_DURATION?'Esta pista dura menos de 20 s.':`Duración · ${referenceSeconds.format(duration)} s`;
    } catch {
      if(current()) status.textContent='Forma de onda no disponible. Puedes indicar el inicio manualmente.';
    }
  }};
}
function updateReferenceInputs() {
  const files=[...$('references').files];
  const inputs=$('reference-inputs');
  inputs.querySelectorAll('.reference-card').forEach(card=>card.remove());
  $('reference-editor').hidden=!files.length;
  $('clear-references').hidden=!files.length;
  decodedClip=null;
  const request=++waveformRevision;
  const current=()=>request===waveformRevision;
  const refs=files.slice(0,5).map((file,index)=>referenceCard(file,index));
  inputs.append(...refs.map(ref=>ref.card));
  waveformQueue=waveformQueue.then(async()=>{
    if(!refs.length||!current()) return;
    let decoder;
    try { decoder=new OfflineAudioContext(1,1,16000); } catch { /* Cada tarjeta muestra su alternativa manual. */ }
    for(const ref of refs) await ref.load(decoder,current);
  });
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
    const label=`${ref.archivo} · ${referenceInterval(ref.inicio_s,ref.fin_s)}`;
    row.textContent=label+(ref.motivo?' · '+ref.motivo:'');
    statuses.append(row);
    if(!ref.motivo) options.push([String(index),label]);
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
  const center=personalCenter();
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
function personalCenter() {
  if(!personalReferences?.n_validas) return null;
  const choice=$('reference-choice').value;
  return choice==='mediana'?personalReferences.medianas:personalReferences.pistas[Number(choice)].metricas;
}
function tonalCloseness(value,reference) {
  const distance=100*Math.abs(value-reference)/Math.max(reference,1);
  return {...TONE_LEVELS.find(level=>distance<=level.limit),distance};
}
function renderTonal(passage) {
  const personal=personalCenter();
  const hasProfile=Object.keys(passage.diferencias).length>0;
  const hasMetrics=Object.keys(passage.metricas).length>0;
  const hasPersonal=Boolean(personal&&hasMetrics);
  const referenceLabel=$('reference-choice').value==='mediana'?'Mediana propia':'Referencia';
  $('tonal-table').dataset.personal=String(hasPersonal);
  $('tonal-reference-controls').hidden=!hasPersonal&&!hasProfile;
  $('tonal-personal-choice').hidden=!hasPersonal;
  $('legend').hidden=!hasProfile||hasPersonal;
  $('tonal-center-label').textContent=hasPersonal?referenceLabel:'Mediana';
  $('tonal-delta-label').textContent=hasPersonal?'Δ referencia':'Δ mediana';
  const colorNote=`El color indica cercanía a ${hasPersonal?'la referencia seleccionada':'la mediana del perfil'}, con un mínimo de 1 pp en el denominador. Δ en puntos porcentuales (pp).`;
  $('range-note').textContent=hasPersonal?colorNote:
    hasProfile?`${colorNote} P05–P95 es el rango observado en ${report.perfil.canciones_ajuste} canciones de ajuste.`:'Sin comparación: — significa no disponible, nunca cero. Las mediciones se conservan.';
  $('bands').replaceChildren();
  if(!hasMetrics) return;
  for(const [key,label,frequency] of BANDS) {
    const value=passage.metricas[key], fixed=passage.diferencias[key];
    const center=hasPersonal?personal[key]:fixed?.mediana_perfil;
    const row=document.createElement('tr'); row.dataset.metric=key; row.dataset.value=value;
    const range=hasPersonal?null:fixed;
    const tone=center!==undefined?tonalCloseness(value,center):null;
    if(tone) row.dataset.tone=tone.color;
    const distanceNote=tone?`<span class="similarity-note">${tone.label} · ${fmt(tone.distance)} %</span>`:'';
    const rangeNote=range&&value>range.p95_perfil?'Sobre P95 observado':range&&value<range.p05_perfil?'Bajo P05 observado':'';
    const bandRange=range?`<span class="observed-range" style="left:${range.p05_perfil}%;width:${range.p95_perfil-range.p05_perfil}%"></span>`:'';
    const marker=center!==undefined?`<span class="median-marker" style="left:${center}%"></span>`:'';
    row.innerHTML=`<td><span class="band-name">${label}</span><span class="frequency">${frequency}</span>${distanceNote}${rangeNote?`<span class="observed-note">${rangeNote}</span>`:''}</td><td><div class="track" aria-hidden="true">${bandRange}${marker}<span class="measured-marker" style="left:${value}%"></span></div></td><td class="measured-value">${fmt(value)} %</td><td>${center!==undefined?fmt(center)+' %':'—'}</td><td>${range?fmt(range.p05_perfil)+'–'+fmt(range.p95_perfil)+' %':'—'}</td><td class="delta-value">${center!==undefined?fmt(value-center,true)+' pp':'—'}</td>`;
    addMetricHelp(row.querySelector('.band-name'),label,METRIC_HELP[key],row);
    $('bands').append(row);
  }
}
function passageStatus(passage) {
  if(personalReferences?.n_validas&&Object.keys(passage.metricas).length) return 'Comparación con referencia';
  return STATES[passage.estado];
}
function technicalDetails(check, summaryLabel, showEvidence, priorityId) {
  const details=document.createElement('details'), summary=document.createElement('summary');
  details.className='technical-detail'; details.dataset.check=check.id;
  const heading=document.createElement('strong'), status=document.createElement('span');
  heading.textContent=summaryLabel; status.textContent=check.status;
  summary.append(heading,status); details.append(summary);
  if(showEvidence) {
    const evidence=document.createElement('p');
    evidence.className='technical-evidence'; evidence.textContent=check.evidence;
    details.append(evidence);
  }
  if(priorityId) {
    const link=document.createElement('a');
    link.className='review-link';
    link.href='#revision-'+priorityId;
    link.textContent='Ver recomendación en el asistente';
    details.append(link);
    return details;
  }
  const actions=document.createElement('dl');
  for(const [label,text] of [['Qué escuchar',check.listen],['Qué probar',check.trial],['Cómo comprobarlo',check.verify]]) {
    const term=document.createElement('dt'), description=document.createElement('dd');
    term.textContent=label; description.textContent=text;
    actions.append(term,description);
  }
  details.append(actions);
  return details;
}
function renderDetailedReview(passage,plan,personal) {
  const bands=$('band-reviews'), context=$('context');
  const openChecks=new Set([...bands.querySelectorAll('details[open]'),...context.querySelectorAll('details[open]')]
    .map(detail=>detail.dataset.check));
  const priorityFor=new Map(plan.priorities.map(item=>[item.relatedCheckId??item.id,item.id]));
  $('band-review-source').textContent=personal?'Comparación con la referencia seleccionada.':
    Object.keys(passage.diferencias).length?'Comparación con la mediana y el rango observado del perfil fijo.':
      'Añade una referencia comparable para contrastar estas mediciones.';
  bands.replaceChildren();
  for(const check of plan.bands) {
    const detail=technicalDetails(check,check.label,true,priorityFor.get(check.id));
    detail.open=openChecks.has(check.id);
    bands.append(detail);
  }
  context.replaceChildren();
  for(const [key,label,unit] of CONTEXT) {
    const card=document.createElement('div'); card.className='metric-card'; card.dataset.metric=key;
    const measured=passage.metricas[key], showSign=key==='true_peak_dbtp';
    card.innerHTML=`<h3>${label}</h3><div class="metric-value">${fmt(measured,showSign)} <span>${unit}</span></div>`;
    addMetricHelp(card.querySelector('h3'),label,METRIC_HELP[key],card);
    const comparison=reviewComparison(passage,personal,key);
    if(comparison.center!==undefined) {
      const reference=document.createElement('dl');
      reference.className='metric-reference';
      const values=[[personal?'Referencia seleccionada':'Mediana del perfil', fmt(comparison.center,showSign)+' '+unit]];
      if(comparison.range) values.push(['Rango P05–P95',fmt(comparison.range.p05_perfil,showSign)+' a '+fmt(comparison.range.p95_perfil,showSign)+' '+unit]);
      values.push(['Diferencia',fmt(comparison.delta,true)+' '+contextLabels[key][2]]);
      for(const [name,value] of values) {
        const term=document.createElement('dt'), definition=document.createElement('dd');
        term.textContent=name; definition.textContent=value;
        reference.append(term,definition);
      }
      card.append(reference);
    }
    const detail=technicalDetails(plan.context.find(check=>check.id===key),'Cómo revisarlo',false,priorityFor.get(key));
    detail.open=openChecks.has(key);
    card.append(detail);
    context.append(card);
  }
}
function modelDetails(passage, findings, label) {
  const details=document.createElement('details'), summary=document.createElement('summary');
  details.className='model-evidence';
  summary.textContent=label;
  details.append(summary);
  const score=document.createElement('p');
  const threshold=experimentalDetail?` · umbral ${fmt(experimentalDetail.umbral)}`:'';
  score.textContent=`Perfil fijo de hip-hop instrumental publicado · distancia ${fmt(passage.puntuacion_ml)}${threshold} · ${passage.marca_ml?'por encima del umbral':'dentro del umbral'}`;
  details.append(score);
  if(report.orden_escucha_sugerido?.length>1) {
    const order=document.createElement('p');
    order.textContent='Orden de escucha · '+report.orden_escucha_sugerido.map(id=>{
      const cut=report.pasajes.find(item=>item.pasaje_id===id);
      return `${cut.nombre} (${referenceInterval(cut.inicio_s,cut.fin_s)})`;
    }).join(' → ');
    details.append(order);
  }
  if(findings.length) {
    const list=document.createElement('dl');
    for(const finding of findings) {
      const term=document.createElement('dt'), description=document.createElement('dd');
      const unit=finding.unidad_delta==='pp'?'%':finding.unidad_delta;
      term.textContent=finding.etiqueta;
      description.textContent=`Pasaje ${fmt(finding.medido)} ${unit} · centro del modelo ${fmt(finding.centro_modelo)} ${unit}. Distancia simulada de ${fmt(passage.puntuacion_ml)} a ${fmt(finding.distancia_simulada)} · baja ${fmt(finding.reduccion)}.`;
      list.append(term,description);
    }
    const method=document.createElement('p');
    method.textContent='La simulación cambia los descriptores del pasaje. El audio sigue sonando igual.';
    details.append(list,method);
  } else {
    const notice=document.createElement('p');
    notice.textContent=passage.marca_ml?'Ninguna de las simulaciones disponibles explica por sí sola una reducción suficiente de la distancia.':
      'El modelo no señala este pasaje para una revisión prioritaria.';
    details.append(notice);
  }
  return details;
}
function renderReview(passage) {
  if(!Object.keys(passage.metricas).length) return;
  const personal=personalCenter(), reference=selectedAudioReference();
  $('play-comparison').hidden=$('ab-level-control').hidden=!reference;
  $('comparison-playback-info').textContent=reference?
    `${reference.ref.archivo} · ${referenceInterval(reference.ref.inicio_s,reference.ref.fin_s)}`:
    personal?'Elige una pista individual para escuchar A/B.':'';
  const detail=experimentalDetail?.pasajes[passage.pasaje_id];
  const findings=detail?.hallazgos.length?detail.hallazgos:detail?.pistas_modelo??[];
  const model=findings[0];
  const focus=$('review-focus').value;
  const plan=reviewPlan(passage,personal,model,focus,report.etapa_declarada);
  renderDetailedReview(passage,plan,personal);
  $('review-source').textContent=personal?`Comparación con tus referencias${model?' · observación adicional del modelo fijo':''}`:
    model?'Perfil fijo · inferencia y mediciones':Object.keys(passage.diferencias).length?'Perfil fijo · comparación descriptiva':'Mediciones del archivo';
  const list=$('review-findings');
  list.replaceChildren();
  const modelSummary=$('review-model-summary');
  modelSummary.replaceChildren();
  const progress=[];
  const display=plan.priorities.length?plan.priorities:[{id:'contexto',label:'Escucha en contexto',evidence:'Las comprobaciones de este enfoque no señalan una diferencia prioritaria.',
    sources:['Medición del pasaje'],trial:'Escucha el paso al siguiente tramo y comprueba si el nivel, el ataque y el balance acompañan al arreglo.'}];
  for(const finding of display) {
    const key=`${passage.pasaje_id}|${personal?$('reference-choice').value:'perfil'}|${finding.id}`;
    const row=document.createElement('li'), title=document.createElement('h3');
    row.id='revision-'+finding.id;
    row.tabIndex=-1;
    title.textContent=finding.label;
    const sources=document.createElement('div'), evidence=document.createElement('p');
    sources.className='review-source-labels';
    for(const source of finding.sources) {
      const badge=document.createElement('span');
      badge.textContent=source; sources.append(badge);
    }
    evidence.className='review-evidence'; evidence.textContent=finding.evidence;
    row.append(sources,title,evidence);
    for(const [caption,text] of [['Qué escuchar',finding.listen],['Qué probar',finding.trial],['Cómo comprobarlo',finding.verify]]) {
      if(!text) continue;
      const line=document.createElement('p'), heading=document.createElement('strong');
      heading.textContent=caption+' · ';
      line.append(heading,text);
      row.append(line);
    }
    if(finding===plan.modelCard) row.append(modelDetails(passage,findings,'Por qué lo ha destacado el modelo'));
    const label=document.createElement('label'), check=document.createElement('input');
    check.type='checkbox'; check.checked=reviewedFindings.has(key);
    check.setAttribute('aria-label',`Marcar como revisado: ${finding.label}`);
    label.append(check,' Revisado');
    row.append(label); list.append(row);
    progress.push(check);
    check.addEventListener('change',()=>{
      if(check.checked) reviewedFindings.add(key); else reviewedFindings.delete(key);
      updateProgress();
    });
  }
  if(typeof passage.puntuacion_ml==='number'&&!display.includes(plan.modelCard)) {
    modelSummary.append(modelDetails(passage,findings,'Ver puntuación del modelo'));
  }
  function updateProgress() {
    $('review-progress').textContent=`${progress.filter(check=>check.checked).length} de ${progress.length} revisadas en este pasaje`;
  }
  updateProgress();
  const order=report.orden_escucha_sugerido??report.pasajes.filter(p=>Object.keys(p.metricas).length).map(p=>p.pasaje_id);
  const next=order[order.indexOf(passage.pasaje_id)+1];
  const button=$('review-next');
  button.hidden=!next||next===passage.pasaje_id;
  button.onclick=()=>renderPassage(next);
}
function renderPassage(id) {
  stopPlayback();hideTooltip();
  const p=report.pasajes.find(p=>p.pasaje_id===id); selected=id;
  renderTonal(p);
  renderPersonalMetrics(p);
  document.documentElement.dataset.passage=p.nombre; document.documentElement.dataset.state=p.estado;
  for(const button of $('passage-tabs').children) button.setAttribute('aria-pressed',String(button.dataset.id===id));
  const hasMetrics=Object.keys(p.metricas).length>0, hasPersonal=hasMetrics&&personalReferences?.n_validas>0;
  $('status').textContent=passageStatus(p);
  $('playback-interval').textContent=hasMetrics?`${p.nombre} · ${p.inicio_s}–${p.fin_s} s`:'';
  $('measurements').hidden=!hasMetrics;
  $('passage-notice').hidden=p.estado==='comparacion_valida'||hasPersonal;
  $('passage-notice').textContent=`${STATES[p.estado]}. ${p.motivo||'Las mediciones se conservan; no hay una comparación disponible.'}`;
  $('tonal-title').textContent=`Balance tonal · ${p.nombre} · ${p.inicio_s}–${p.fin_s} s`;
  renderReview(p);
}
function render(response) {
  report=response.informe; $('result').hidden=false; $('message').hidden=true;
  experimentalDetail=response.detalle_experimental??null;
  setupPersonalComparison(response.referencias_usuario);
  $('profile-counts').textContent=report.perfil.canciones_ajuste?`${report.perfil.canciones_ajuste} canciones de ajuste · ${report.perfil.productores_ajuste} catálogos · ${report.perfil.canciones_calibracion} de calibración`:'Perfil no disponible: se conservan las mediciones.';
  $('report-file').textContent=report.archivo; $('profile-version').textContent=`Perfil: ${response.perfil_version}`;
  $('passage-tabs').replaceChildren();
  for(const p of report.pasajes) {
    const button=document.createElement('button'); button.type='button'; button.className='passage-tab'; button.dataset.id=p.pasaje_id;
    const label=document.createElement('strong'); label.textContent=p.nombre;
    const interval=document.createElement('span'); interval.textContent=`${p.inicio_s}–${p.fin_s} s · ${passageStatus(p)}`;
    button.append(label,interval); button.addEventListener('click',()=>renderPassage(p.pasaje_id)); $('passage-tabs').append(button);
  }
  renderPassage((report.pasajes.find(p=>Object.keys(p.metricas).length)||report.pasajes[0]).pasaje_id);
}
$('analysis-form').addEventListener('input',invalidate);
$('audio').addEventListener('change',()=>{decodedClip=null;invalidate();});
$('references').addEventListener('change',()=>{updateReferenceInputs();invalidate();});
$('clear-references').addEventListener('click',()=>{$('references').value='';updateReferenceInputs();invalidate();$('references').focus();});
$('reference-choice').addEventListener('change',()=>{
  if(!report) return;
  stopPlayback();
  const passage=report.pasajes.find(p=>p.pasaje_id===selected);
  hideTooltip();
  renderTonal(passage);
  renderPersonalMetrics(passage);
  renderReview(passage);
});
$('review-focus').addEventListener('change',()=>{if(report) renderReview(selectedPassage());});
$('add-passage').addEventListener('click',()=>{addPassage(`Pasaje ${rowCounter+1}`,0);invalidate();});
$('analysis-form').addEventListener('submit',async event=>{
  event.preventDefault(); if(busy) return;
  let request; const file=$('audio').files[0];
  try { request=inputConfig(file); } catch(error) { invalidate();message(error.message,true);return; }
  invalidate();const current=revision;busy=true;$('form-fields').disabled=true;$('reference-inputs').disabled=true;$('analysis-form').setAttribute('aria-busy','true');$('status').textContent='Analizando…';message('Analizando pasajes… El formulario se conserva.');
  try {
    const response=await fetch('/api/analyze',{method:'POST',headers:{'Content-Type':'application/octet-stream','X-MixCheck-Config':encodeURIComponent(JSON.stringify(request.config))},body:request.body});
    const body=await response.json();if(!response.ok) throw Error(body.error||'No se pudo analizar el archivo.');
    if(current===revision) {analyzedAudio=file;render(body);}
  } catch(error) {report=null;$('result').hidden=true;$('status').textContent='Análisis no disponible';message(error.message||'No hay conexión con el servicio local.',true);}
  finally {busy=false;$('form-fields').disabled=false;$('reference-inputs').disabled=false;$('analysis-form').setAttribute('aria-busy','false');}
});
addPassage('A',0);addPassage('B',20);
fetch('/api/health').then(r=>{if(!r.ok)throw Error();return r.json();}).then(info=>{$('service-status').textContent=`Servicio local listo · ${info.perfil_disponible?'perfil verificado':'sin perfil'}`;}).catch(()=>{message('No se puede conectar con el servicio. Arranca MixCheck con iniciar_mvp.ps1.',true);$('service-status').textContent='Servicio no disponible';});
