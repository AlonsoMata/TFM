'use strict';
const $ = id => document.getElementById(id);
const BANDS = [
  ['energia_subgrave_pct','Subgrave','20–60 Hz'],['energia_grave_pct','Grave','60–250 Hz'],
  ['energia_medio_bajo_pct','Medios bajos','250–500 Hz'],['energia_medio_pct','Medios','500–2.000 Hz'],
  ['energia_presencia_pct','Presencia','2.000–6.000 Hz'],['energia_agudo_pct','Agudo','6.000–20.000 Hz']
];
const CONTEXT = [['lufs_i','Sonoridad integrada','LUFS'],['true_peak_dbtp','Pico verdadero','dBTP'],['cresta_db','Factor de cresta','dB'],['rango_rms_db','Rango RMS','dB']];
const LABELS = Object.fromEntries([...BANDS.map(([k,n,f])=>[k,{name:n,unit:'%',frequency:f}]),...CONTEXT.map(([k,n,u])=>[k,{name:n,unit:u}])]);
const STATES = {comparacion_valida:'Comparación disponible',audio_invalido:'Pasaje no válido',sin_perfil_disponible:'Mediciones sin perfil',sin_perfil_comparable:'Contexto no comparable',audio_del_ajuste:'Audio usado en el perfil'};
const fmt = (n,sign=false)=>new Intl.NumberFormat('es-ES',{minimumFractionDigits:2,maximumFractionDigits:2,useGrouping:false,signDisplay:sign?'always':'auto'}).format(n).replace('-','−');
let report=null, busy=false, revision=0, selected=null, rowCounter=0;

function message(text,error=false) { $('message').textContent=text; $('message').hidden=false; $('message').classList.toggle('error',error); }
function invalidate() {
  revision++; report=null; selected=null; $('result').hidden=true; $('status').textContent='Sin analizar';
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
  return {archivo:file.name,etapa:$('stage').value,pasajes:passages,experimental:$('experimental-mode').checked};
}
function renderPassage(id) {
  const p=report.pasajes.find(p=>p.pasaje_id===id); selected=id;
  document.documentElement.dataset.passage=p.nombre; document.documentElement.dataset.state=p.estado;
  for(const button of $('passage-tabs').children) button.setAttribute('aria-pressed',String(button.dataset.id===id));
  $('status').textContent=STATES[p.estado];
  const hasMetrics=Object.keys(p.metricas).length>0, hasComparison=Object.keys(p.diferencias).length>0;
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
      $('bands').append(row);
    }
    for(const [key,label,unit] of CONTEXT) {
      const card=document.createElement('div'); card.className='metric-card'; card.dataset.metric=key;
      card.innerHTML=`<h3>${label}</h3><div class="metric-value">${fmt(p.metricas[key],key==='true_peak_dbtp')} <span>${unit}</span></div>`; $('context').append(card);
    }
  }
  $('listening-title').textContent=`Qué escuchar · ${p.nombre}, ${p.inicio_s}–${p.fin_s} s`;
  const key=p.metricas_a_escuchar.find(k=>LABELS[k]&&p.metricas[k]!==undefined&&p.diferencias[k]);
  if(key) {
    const info=LABELS[key], d=p.diferencias[key];
    $('listening-text').textContent=`${info.name}${info.frequency?' ('+info.frequency+')':''}: ${fmt(p.metricas[key])} ${info.unit}, ${fmt(d.delta,true)} ${d.unidad_delta} respecto a la mediana. Escucha ${p.inicio_s}–${p.fin_s} s y valora si esta diferencia encaja con tu intención. No identifica un instrumento ni prescribe una corrección.`;
  } else $('listening-text').textContent=`Escucha el intervalo ${p.inicio_s}–${p.fin_s} s y consulta sus mediciones. Sin un perfil comparable no se interpreta una desviación respecto al corpus.`;
  const scored=typeof p.puntuacion_ml==='number'; $('experimental').hidden=!scored;
  $('experimental-score').textContent=scored?`${p.nombre}: ${fmt(p.puntuacion_ml)} · ${p.marca_ml?'con marca empírica':'sin marca empírica'}.`:'';
  $('experimental-order').textContent=report.orden_escucha_sugerido?`Orden exploratorio: ${report.orden_escucha_sugerido.map(i=>{const cut=report.pasajes.find(q=>q.pasaje_id===i);return `${cut.nombre} (${cut.inicio_s}–${cut.fin_s} s)`;}).join(' → ')}`:'';
}
function render(response) {
  report=response.informe; $('result').hidden=false; $('message').hidden=true;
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
$('add-passage').addEventListener('click',()=>{addPassage(`Pasaje ${rowCounter+1}`,0);invalidate();});
$('analysis-form').addEventListener('submit',async event=>{
  event.preventDefault(); if(busy) return;
  let config; const file=$('audio').files[0];
  try { config=inputConfig(file); } catch(error) { invalidate();message(error.message,true);return; }
  invalidate();const current=revision;busy=true;$('form-fields').disabled=true;$('analysis-form').setAttribute('aria-busy','true');$('status').textContent='Analizando…';message('Analizando pasajes… El formulario se conserva.');
  try {
    const response=await fetch('/api/analyze',{method:'POST',headers:{'Content-Type':'application/octet-stream','X-MixCheck-Config':encodeURIComponent(JSON.stringify(config))},body:file});
    const body=await response.json();if(!response.ok) throw Error(body.error||'No se pudo analizar el archivo.');
    if(current===revision) render(body);
  } catch(error) {report=null;$('result').hidden=true;$('status').textContent='Análisis no disponible';message(error.message||'No hay conexión con el servicio local.',true);}
  finally {busy=false;$('form-fields').disabled=false;$('analysis-form').setAttribute('aria-busy','false');}
});
addPassage('A',0);addPassage('B',20);
fetch('/api/health').then(r=>{if(!r.ok)throw Error();return r.json();}).then(info=>{$('service-status').textContent=`Servicio local listo · ${info.perfil_disponible?'perfil verificado':'sin perfil'}`;}).catch(()=>{message('No se puede conectar con el servicio. Arranca MixCheck con iniciar_mvp.ps1.',true);$('service-status').textContent='Servicio no disponible';});
