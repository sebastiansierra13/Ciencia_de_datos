'use strict';
(() => {
  const data = window.PORTAL_DATA;
  if (!data) return;
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => [...document.querySelectorAll(s)];
  const fmt = (n, digits = 0) => Number(n).toLocaleString('es-CO', {maximumFractionDigits: digits, minimumFractionDigits: digits});
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const url = (p) => p.split('/').map(encodeURIComponent).join('/');
  const repo = 'https://github.com/sebastiansierra13/Ciencia_de_datos/blob/main/';
  const labels = {ecv:'Brecha digital', energia:'Energía', salud:'Salud', fundamentos:'Fundamentos', archivo:'Respaldos'};
  const size = n => n >= 1e6 ? `${fmt(n / 1e6, 1)} MB` : `${fmt(n / 1e3, 1)} KB`;
  const norm = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  let project = 'all', page = 1, lab = 'ecv';
  const pageSize = 10;
  let previewController;
  $('#file-count').textContent = fmt(data.resources.length);
  $('#nav-count').textContent = data.resources.length;
  $('#energy-card-count').textContent = `${fmt(data.energy.rows)} registros preparados`;
  $('#hero-stat').innerHTML = `${fmt(data.ecv.national.diario_pct, 2)}<span>%</span>`;
  $('#hero-chart').innerHTML = data.ecv.ages.map(r => `<div class="hero-col" style="height:${r.diario_pct}%" title="${esc(r.grupo_edad)} años: ${fmt(r.diario_pct, 2)} %"><span class="bar-value">${fmt(r.diario_pct, 1)}%</span><span class="bar-label">${esc(r.grupo_edad)}</span></div>`).join('');

  function bars(rows, max = 100, unit = '%') {
    return `<div class="horizontal-bars">${rows.map(r => `<div class="bar-row"><span>${esc(r.label)}</span><div class="bar-track"><div class="bar-fill" style="width:${Math.max(0, Math.min(100, r.value / max * 100))}%"></div></div><strong>${fmt(r.value, 1)}${unit === '%' ? ' %' : ''}</strong></div>`).join('')}</div>`;
  }
  function labPanel() {
    const panel = $('#lab-panel');
    panel.setAttribute('aria-labelledby', `tab-${lab}`);
    if (lab === 'ecv') {
      panel.innerHTML = `<div class="lab-info"><h3>¿Quiénes se conectan cada día?</h3><p>Compara la frecuencia de uso de internet por edad o territorio en la población de 5 años o más cubierta por la encuesta.</p><div class="lab-stat"><strong>${fmt(data.ecv.national.diario_pct, 2)} %</strong><span>uso diario nacional ponderado</span></div><a href="Tarea1/ECV2025_Brecha_Digital/PROYECTO_ECV2025.html">Consultar informe y metodología ↗</a></div><div class="lab-chart"><div class="chart-controls"><label>Agrupar por<select id="ecv-group"><option value="ages">Grupo de edad</option><option value="departments">Departamento</option><option value="sex">Sexo al nacer</option></select></label><label>Indicador<select id="ecv-metric"><option value="diario_pct">Uso diario</option><option value="uso_pct">Cualquier uso</option></select></label></div><p class="chart-unit" id="ecv-chart-title"></p><div id="ecv-bars"></div><p class="chart-note">Fuente: tablas agregadas de la ECV 2025 · DANE. Porcentajes ponderados por FEX_C, incluyendo a quienes no usan internet. Estimaciones puntuales sin intervalos de confianza. San Andrés: cobertura de cabecera.</p></div>`;
      const draw = () => {
        const group = $('#ecv-group').value, metric = $('#ecv-metric').value;
        const records = data.ecv[group].map(r => ({label:r.grupo_edad || r.departamento || r.sexo || r.sexo_al_nacer || 'Grupo', value:r[metric]}));
        if (group === 'departments') records.sort((a,b) => b.value - a.value);
        $('#ecv-chart-title').textContent = `${metric === 'diario_pct' ? 'Uso diario' : 'Cualquier uso'} de internet · porcentaje de personas${group === 'ages' ? ' · grupos en años' : ''}`;
        $('#ecv-bars').innerHTML = bars(records);
      };
      $('#ecv-group').addEventListener('change', draw); $('#ecv-metric').addEventListener('change', draw); draw();
    } else if (lab === 'energia') {
      panel.innerHTML = `<div class="lab-info"><h3>El ritmo de una sede universitaria.</h3><p>Consumo medio en los registros preparados de la sede Duitama. Explora su variación por hora o su distribución entre dependencias.</p><div class="lab-stat"><strong>${fmt(data.energy.rows)}</strong><span>registros del dataset preparado<br>${data.energy.columns} variables</span></div><a href="notebooks/clase3__notebooks__taller_preparacion_datos.html">Seguir el proceso de preparación ↗</a></div><div class="lab-chart"><div class="chart-controls"><label>Perspectiva<select id="energy-view"><option value="hourly">Consumo total por hora</option><option value="sectors">Consumo por dependencia</option></select></label></div><p class="chart-unit">Promedio por registro · kWh</p><div id="energy-bars"></div><p class="chart-note">Calculado desde consumos_duitama_preparado.csv. Los valores representan promedios de los registros disponibles después de la limpieza e imputación; no son totales de facturación.</p></div>`;
      const draw = () => {
        const hourly = $('#energy-view').value === 'hourly';
        const records = hourly ? data.energy.hourly.map(r => ({label:`${String(r.hour).padStart(2, '0')}:00`, value:r.value})) : data.energy.sectors;
        $('#energy-bars').innerHTML = bars(records, Math.max(...records.map(r=>r.value)) * 1.1, 'kWh');
      };
      $('#energy-view').addEventListener('change', draw); draw();
    } else {
      panel.innerHTML = `<div class="lab-info"><h3>Tres preguntas.<br>Tres modelos.</h3><p>Consulta el desempeño guardado de los pipelines y compáralo con su línea base. La partición de entrenamiento y prueba separa los pacientes.</p><div class="lab-stat"><strong>0</strong><span>pacientes compartidos entre<br>entrenamiento y prueba</span></div><a href="notebooks/clase4__taller_salud__taller_salud.html">Ver evaluación completa ↗</a></div><div class="lab-chart"><div class="chart-controls"><label>Modelo<select id="health-model"><option value="citas">Cancelación de citas</option><option value="riesgo">Nivel de riesgo</option><option value="costo">Costo de atención</option></select></label></div><div id="health-metrics"></div><p class="chart-note">Fuente: modelos/metricas.json. Evaluación académica sobre datos del taller. La clasificación de riesgo no constituye un diagnóstico. Streamlit requiere ejecutarse con Python; GitHub Pages muestra los resultados guardados.</p></div>`;
      const draw = () => {
        const key = $('#health-model').value, m = data.health[key];
        const metrics = key === 'costo' ? [['R²', 'R2', false], ['Error absoluto medio', 'MAE', false]] : [['Exactitud', 'accuracy', true], [key === 'citas' ? 'ROC AUC' : 'F1 macro', key === 'citas' ? 'ROC_AUC' : 'F1_macro', false]];
        $('#health-metrics').innerHTML = `<p class="chart-unit">${esc(m.algoritmo)} · ${fmt(m.entrenamiento)} registros de entrenamiento / ${fmt(m.prueba)} de prueba</p><div class="metric-grid">${metrics.map(([label,k,pct])=>`<div class="metric-card"><small>${label}</small><strong>${fmt(m.metricas[k] * (pct ? 100 : 1), pct ? 1 : k==='MAE' ? 0 : 3)}${pct ? ' %' : ''}</strong><p>Línea base: ${fmt(m.linea_base[k] * (pct ? 100 : 1), pct ? 1 : k==='MAE' ? 0 : 3)}${pct ? ' %' : ''}</p></div>`).join('')}</div><div class="health-conclusion">${key==='citas' ? 'Capacidad predictiva limitada: el ROC AUC es cercano a 0,5 y la exactitud no supera la línea base. Consulta el análisis antes de interpretar las predicciones.' : key==='riesgo' ? 'El desempeño corresponde al conjunto de prueba del taller. No demuestra validez clínica ni generalización a otras poblaciones.' : 'La estimación usa la duración realizada de atención. La divisa no está declarada en la base; hubo 3 predicciones negativas en prueba, fuera del dominio válido.'}</div>`;
      };
      $('#health-model').addEventListener('change', draw); draw();
    }
  }
  $$('.lab-tabs button').forEach((button, i, buttons) => {
    button.addEventListener('click', () => {
      lab = button.dataset.lab;
      buttons.forEach(b => {b.setAttribute('aria-selected', String(b === button)); b.tabIndex = b===button ? 0 : -1;});
      labPanel();
    });
    button.addEventListener('keydown', e => {
      if (['ArrowLeft','ArrowRight','Home','End'].includes(e.key)) {
        e.preventDefault();
        const next = e.key === 'Home' ? 0 : e.key === 'End' ? buttons.length-1 : (i + (e.key === 'ArrowRight' ? 1 : -1) + buttons.length) % buttons.length;
        buttons[next].focus(); buttons[next].click();
      }
    });
  });
  labPanel();

  function resources() {
    const query = norm($('#search').value.trim()), type = $('#type-filter').value;
    const found = data.resources.filter(r => (project === 'all' || r.project === project) && (type==='all' || r.type===type) && norm(`${r.name} ${r.path} ${labels[r.project]} ${r.type}`).includes(query));
    const pages = Math.max(1, Math.ceil(found.length / pageSize));
    page = Math.min(page, pages);
    $('#result-count').textContent = `${fmt(found.length)} ${found.length===1?'recurso':'recursos'}` + (project === 'all' ? ' en el archivo' : ` · ${labels[project]}`);
    $('#resource-list').innerHTML = found.length ? found.slice((page-1)*pageSize,page*pageSize).map(r=>`<div class="resource-row"><div class="resource-name"><span class="file-icon" aria-hidden="true">${esc(r.name.split('.').pop().slice(0,4).toUpperCase())}</span><div><strong title="${esc(r.name)}">${esc(r.name)}</strong><small title="${esc(r.path)}">${esc(r.path)}</small></div></div><span class="resource-type">${esc(r.type)}</span><span class="resource-size">${size(r.size)}</span><div class="resource-actions"><button data-preview="${esc(r.path)}" aria-label="Ver ${esc(r.name)}">${r.view || r.type==='Informe' ? 'Abrir ↗' : 'Ver →'}</button><a href="${url(r.path)}" download aria-label="Descargar ${esc(r.name)}" title="Descargar">↓</a><a href="${repo+url(r.path)}" target="_blank" rel="noopener" aria-label="Ver ${esc(r.name)} en GitHub" title="Ver en GitHub">↗</a></div></div>`).join('') : '<div class="empty">No encontramos archivos con estos filtros.<br>Prueba con otro término o limpia los filtros.</div>';
    $('#page-count').textContent = `${page} / ${pages}`;
    $('#prev').disabled = page===1; $('#next').disabled = page===pages || !found.length;
    $$('#resource-list [data-preview]').forEach(b=>b.addEventListener('click',()=>openResource(b.dataset.preview)));
  }
  function filter(value) {
    project = value; page = 1;
    $$('[data-filter]').forEach(b=>{b.classList.toggle('active',b.dataset.filter===project);b.setAttribute('aria-pressed',String(b.dataset.filter===project));});
    resources();
  }
  $$('[data-filter]').forEach(b=>b.addEventListener('click',()=>filter(b.dataset.filter)));
  $$('[data-project]').forEach(b=>b.addEventListener('click',()=>{
    $('#search').value='';$('#type-filter').value='all';filter(b.dataset.project);$('#recursos').scrollIntoView({behavior:'smooth'});
  }));
  $('#search').addEventListener('input',()=>{page=1;resources();});
  $('#type-filter').addEventListener('change',()=>{page=1;resources();});
  $('#reset').addEventListener('click',()=>{$('#search').value='';$('#type-filter').value='all';filter('all');});
  $('#prev').addEventListener('click',()=>{page--;resources();});
  $('#next').addEventListener('click',()=>{page++;resources();});
  document.addEventListener('keydown',e=>{if(e.key==='/' && !['INPUT','TEXTAREA','SELECT'].includes(document.activeElement.tagName) && !$('#preview').open){e.preventDefault();$('#search').focus();}});
  resources();

  function parseCSV(text, separator) {
    const rows=[], row=[]; let value='', quoted=false;
    for(let i=0;i<text.length;i++) {
      const c=text[i];
      if(c==='"'){if(quoted&&text[i+1]==='"'){value+='"';i++;}else quoted=!quoted;}
      else if(c===separator&&!quoted){row.push(value);value='';}
      else if(c==='\n'&&!quoted){row.push(value.replace(/\r$/,''));rows.push(row.splice(0));value='';if(rows.length>=51)break;}
      else value+=c;
    }
    if(value&&rows.length<51){row.push(value.replace(/\r$/,''));rows.push(row);}
    return rows;
  }
  async function openResource(path) {
    const r=data.resources.find(x=>x.path===path);if(!r)return;
    if(r.view || r.type==='Informe'){window.location.href=url(r.view || r.path);return;}
    previewController?.abort();previewController=new AbortController();
    const signal=previewController.signal;
    $('#preview-title').textContent=r.name;
    $('#preview-type').textContent=`${labels[r.project]} / ${r.type}`;
    $('#preview-path').textContent=r.path;
    $('#preview-content').textContent='Cargando vista previa…';
    $('#preview-actions').innerHTML=`<a class="button dark" href="${url(r.path)}" download>Descargar archivo ↓</a><a class="button outline" href="${repo+url(r.path)}" target="_blank" rel="noopener">Ver en GitHub ↗</a>`;
    $('#preview').showModal();
    try {
      const ext=r.name.split('.').pop().toLowerCase();
      if(['png','jpg','jpeg','svg'].includes(ext)){$('#preview-content').innerHTML=`<img src="${url(r.path)}" alt="${esc(r.name)}">`;return;}
      if(ext==='pdf'){$('#preview-content').innerHTML=`<p>Documento PDF. Ábrelo en el navegador para leerlo completo.</p><a class="button outline" target="_blank" rel="noopener" href="${url(r.path)}">Abrir documento PDF ↗</a>`;return;}
      if(r.size>2e6 || ['joblib','rproj'].includes(ext)){$('#preview-content').textContent='Este archivo está disponible para descargar o consultar en GitHub. Su tamaño o formato no permite una vista previa aquí.';return;}
      const response=await fetch(url(r.path),{signal});if(!response.ok)throw new Error('No se pudo cargar el archivo');
      const text=await response.text(); if(signal.aborted)return;
      if(ext==='csv') {
        const separator=text.split('\n')[0].includes(';')?';':',';
        const records=parseCSV(text,separator);
        $('#preview-content').innerHTML='<p>Vista previa: hasta 50 filas de datos. Descarga el archivo para consultar el contenido completo.</p><table><thead><tr>'+records[0].map(c=>`<th scope="col">${esc(c)}</th>`).join('')+'</tr></thead><tbody>'+records.slice(1).map(row=>'<tr>'+row.map(c=>`<td>${esc(c)}</td>`).join('')+'</tr>').join('')+'</tbody></table>';
      } else { $('#preview-content').innerHTML=`<pre><code>${esc(text.slice(0,90000))}</code></pre>`; }
    }catch(error){if(error.name!=='AbortError')$('#preview-content').textContent='No se pudo cargar la vista previa. Puedes usar los enlaces de descarga o de GitHub.';}
  }
  $$('[data-resource]').forEach(b=>b.addEventListener('click',()=>openResource(b.dataset.resource)));
  $('#close-preview').addEventListener('click',()=>$('#preview').close());
  $('#preview').addEventListener('close',()=>previewController?.abort());
  $('#preview').addEventListener('click',e=>{if(e.target===$('#preview')){const rect=e.target.getBoundingClientRect();if(e.clientX<rect.left||e.clientX>rect.right||e.clientY<rect.top||e.clientY>rect.bottom)e.target.close();}});
})();
