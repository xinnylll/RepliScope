'use strict';
const $ = (selector, base = document) => base.querySelector(selector);
const D = JSON.parse($('#study').textContent);
const chapters = {overview:'Overview', audit:'Source audit', log:'Run log', plan:'Program',
                  points:'Point errors', controls:'Controls', tests:'Hidden tests', limits:'Limits'};
const armNames = {static:'Rules', first:'First pass', reviewed:'Reviewed'};
const families = {stat:'Citation statistic', order:'Operation order', population:'Eligibility', coverage:'Interval level'};
const actions = {
  select:'Choose evidence', audit:'Audit sources', referee:'Check dependencies',
  resolution:'Resolve claims', program:'Write expressions', diagnostic_choice:'Choose a diagnostic',
  write:'Draft findings', editor:'Edit findings', locked:'Lock the program', computed:'Save estimates',
  benchmark_access:'Open worksheet', compared:'Calculate errors', diagnosed:'Complete 200 draws'
};
const key = (obj, name, fallback) => Object.hasOwn(obj, name) ? name : fallback;
const pad = n => String(n).padStart(2,'0');
const esc = x => String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const num = x => Number(x).toLocaleString('en-US');
const fix = (x, places = 3) => x == null ? '—' : x.toFixed(places);
const signed = (x, places = 3) => (x >= 0 ? '+' : '−') + fix(Math.abs(x), places);
const text = obj => '<pre>'+esc(typeof obj === 'string' ? obj : JSON.stringify(obj,null,2))+'</pre>';
const url = path => location.protocol === 'file:' && /\/deliverables\/RepliScope-Evidence\.html$/i.test(location.pathname)
  ? '../'+path : 'https://github.com/xinnylll/RepliScope/blob/v1.2.0/'+path;
const external = (path, title) => `<a href="${esc(url(path))}" target="_blank" rel="noopener noreferrer">${esc(title)} ↗</a>`;
const badge = (s, warn = false) => `<b class="badge ${warn ? 'warn' : ''}">${esc(s)}</b>`;
const more = (heading, content, open = false) => `<details${open?' open':''}><summary>${heading}</summary>${content}</details>`;
const mono = str => `<code>${esc(str)}</code>`;
const btn = (action, label, value = '', extra = '') =>
  `<button type="button" class="link ${extra}" data-act="${action}" data-id="${esc(value)}">${label}</button>`;
const clip = (number, lo, hi) => Math.min(hi, Math.max(lo, Math.trunc(Number(number) || lo)));
const json = item => JSON.parse(item.text);
let name, tab, run, args, team = 4, arm = 'reviewed', selectedCase = null;
const item = id => run.calls.find(c => c.call === id);
const stage = label => run.calls.filter(c => c.label === label && !c.error && !c.correction).at(-1);
const series = id => run.points.summary.find(s => s.id === id);
const rows = id => run.points.points.filter(p => p.id === id).sort((a,b) => a.team - b.team);
const href = part => '#'+name+'/'+part;
const link = (part, s, cls = '') => `<a class="${cls}" href="${href(part)}">${s}</a>`;
const ref = label => link('log/'+stage(label).call, 'Call '+stage(label).call+' →', 'inline');
const chip = (target, s, current) =>
  `<a href="${href(target)}"${current?' aria-current="true"':''}>${esc(s)}</a>`;
const head = (eyebrow, title, lead = '') =>
  `<div class="pagehead"><div class="eyebrow">${eyebrow}</div><h1>${title}</h1>${lead?'<p class="lead">'+lead+'</p>':''}</div>`;
const origin = () => `${esc(run.model)} <i>/</i> Program ${mono(run.program.slice(0,8))}`;
const count = (x, all) => `<strong>${x}</strong><span class="of">/${all}</span>`;
const testTag = 'Historical evaluation <i>/</i> Same across run selections';

function dialog(title, body) {
  $('#detailTitle').textContent = title;
  $('#detailBody').innerHTML = body;
  if (!$('#detail').open) $('#detail').showModal();
  $('#detail').scrollTop = 0;
}

function finding(f) {
  return `<div class="finding">
      <div class="spread"><b>${esc(f.subject || 'Finding')}</b>${badge(f.status, f.status === 'conflict')}</div>
      <p><b>Text</b> ${esc(f.paper ?? 'Unspecified')}</p><p><b>Code</b> ${esc(f.code ?? 'Unspecified')}</p>
      ${f.consequence?`<p><b>Model explanation</b> ${esc(f.consequence)}</p>`:''}
      <div class="small">${f.evidence.map(mono).join(' · ')}</div></div>`;
}

function evidenceLines() {
  const code = esc(D.code.C12L03).replace('np.mean(v)','<mark class="mean">np.mean(v)</mark>');
  return `<div class="excerpts">
    <div class="source"><div class="tiny">Caption <i>·</i> p. 380 <i>/</i> P05</div>
      <blockquote>“…${esc(D.article).replace('median citations','<mark>median citations</mark>')}…”</blockquote></div>
    <div class="source"><div class="tiny">Notebook <i>·</i> cell 12, line 3 <i>/</i> C12L03</div>
      <pre class="code">${code}</pre></div></div>`;
}

function overview() {
  const mean = series('S1'), median = series('S2'), dis = series('S3');
  const errors = run.calls.filter(c => c.error).length;
  const route = [
    ['select', 'Select materials', 'Read the caption, source code and table profile from a fixed catalog.'],
    ['resolution','Resolve claims','Trace the disagreement to two lines before scoring.'],
    ['program','Write the formulas',`Lock ${run.plan.series.length} candidate expressions under the same seed.`],
    ['diagnostic_choice','Check the residual',`Request ${run.diagnostics.repeats} reference draws after opening the worksheet.`]
  ];
  return `<div class="intro">${head(origin(), 'Which statistic did Fig. 2a plot?')}
    <div class="meta">${link('log', run.calls.length+' calls · '+errors+' ID '+(errors===1?'retry':'retries')+' →')}</div></div>
  <div class="duo story">
    <article>
      <p class="deck">The caption says <b class="rust">median</b>. The notebook computes the <b class="teal">mean</b>, which closely tracks the published points.</p>
      ${evidenceLines()}
      <div class="toolbar">${link('audit','Follow the finding →','solid')}${btn('instruction','Read the audit prompt')}</div>
    </article>
    <figure>
      <figcaption class="figureTitle"><b>Citations by team size</b><span class="small">10 published points</span></figcaption>
      ${plot(['S1','S2'], true)}
      <div class="readout" id="readout" aria-live="polite">${readout(team)}</div>
      <div class="chartFoot"><span>Mean absolute error</span>
        ${link('points/S1/'+team,'Mean &nbsp; <b>'+fix(mean.mae)+'</b>','teal')}
        ${link('points/S2/'+team,'Median &nbsp; <b>'+fix(median.mae)+'</b>','rust')}</div>
    </figure>
  </div>
  <section class="chapter">
    <div class="spread"><h2>Four agent decisions</h2>${link('log','See the full call log →')}</div>
    <div class="steps">${route.map(([label,title,desc]) =>
      link('log/'+stage(label).call, `<span class="tiny">Call ${stage(label).call} ↗</span><strong>${title}</strong><span>${desc}</span>`)).join('')}</div>
  </section>
  <div class="pair below">
    <div><h3>Where the agent helped</h3><p>It located evidence and proposed alternative readings. All three comparison methods produced the same 20 primary estimates. In the synthetic test, rules passed ${D.tests[0].scores.static.exact}/20 cases and the reviewed agent passed ${D.tests[0].scores.reviewed.exact}/20. ${link('tests/0/different','Inspect the six disagreements →')}</p></div>
    <div><h3>Where the fit breaks down</h3><p>Disruption fell from ${fix(dis.first,2)} to ${fix(dis.last,2)} percentile points. The largest gap was +${fix(dis.max_abs,2)} at four authors. Its cause is unresolved. ${link('points/S3/4','Examine the 200 draws →')}</p></div>
  </div>
  <p class="note">The team had seen the workbook in a pilot. Each recorded run shows a reproduction with delayed scoring. ${link('limits','Study limits →')}</p>`;
}

function audit() {
  const stages = ['audit','referee','resolution'].map(stage);
  const index = clip(args[0] ?? 2, 0, 2);
  const relate = c => json(c).findings.filter(f => f.evidence.includes('P05') && f.evidence.includes('C12L03'));
  const selected = stages[index];
  const all = json(selected).findings;
  return head('Source audit <i>/</i> '+origin(), 'Follow the claim to the plotted array.',
    'The model received a caption excerpt, notebook cells with outputs removed and a table profile. The audit instruction names neither citation statistic.')+
    `<div class="duo audit"><article>${evidenceLines()}
    ${Object.entries(D.code).slice(1).map(([id,line])=>`<div class="source"><div class="tiny">${id === 'C12L06'?'Interval calculation':'Plotted curve'} <i>/</i> ${id}</div><pre class="code">${esc(line)}</pre></div>`).join('')}
    <p class="muted">The variable <code>yimpPaper</code> carries the computed value to the line plot. The interval helper separately specifies the mean.</p>
    ${btn('instruction','Inspect the audit instruction →')}</article>
    <article><h2>How the labels changed</h2><p class="muted">Every label below cites both P05 and C12L03. Choose a stage to read its evidence.</p>
      <div class="auditStages">${stages.map((c,i)=>`<a href="${href('audit/'+i)}" ${index===i?'aria-current="true"':''}><span class="tiny">${c.call}</span> <strong>${['Audit','Referee','Resolution'][i]}</strong><span>${relate(c).map(f=>badge(f.status,f.status==='conflict')).join(' ')}</span></a>`).join('')}</div>
      ${relate(selected).map(finding).join('')}
      ${more('Other findings at this stage',all.filter(f=>!relate(selected).some(s=>s.subject===f.subject&&s.status===f.status)).map(finding).join(''))}
      <p>${link('log/'+selected.call,'Read call '+selected.call+' in the log →')}</p>
    </article></div>
    <p class="note">The harness tells the model to use active code for the primary calculation and to derive defensible alternatives from the article. The model identifies the disagreement and writes each expression. ${ref('program')}</p>`;
}

function instruction(c) {
  return `<h3>Task given to the model</h3>${text(run.task)}
    <h3>System instruction</h3>${text(run.system)}
    <h3>Stage instruction</h3>${text(c.task)}
    <h3>Attached fields</h3><p>${c.fields.map(mono).join(' · ')}</p>
    <p class="small">Names of fields in the user message. Rebuild the complete request with the original cache and ${mono('python replay.py --run '+name+' --data cache')}.</p>
    <div class="tiny">Request SHA-256</div>${text(c.request)}`;
}

function readout(t) {
  const p=rows('S1')[t-1], q=rows('S2')[t-1];
  return `<strong>${t} ${t===1?'author':'authors'}</strong><span class="value pub">Published <b>${fix(p.source,2)}</b></span><span class="value teal">Mean <b>${fix(p.estimate,2)}</b></span><span class="value rust">Median <b>${fix(q.estimate,2)}</b></span>`;
}


// SVG coordinates use a shared scale for all visible series. Data remain in the HTML.
function plot(ids, home = false, selected = team) {
  const data = ids.map(rows), primary = data[0], metric = series(ids[0]).metric;
  const values = [...primary.map(p=>p.source), ...data.flat().map(p=>p.estimate)];
  const spread = Math.max(...values)-Math.min(...values);
  const step = [0.2, 0.5, 1, 2, 5, 10, 20, 25, 50].find(d=>spread/d<=5.8) || 50;
  const lo=Math.floor((Math.min(...values)-step*.14)/step)*step;
  const hi=Math.ceil((Math.max(...values)+step*.14)/step)*step;
  const X=i=>40+i*54, Y=v=>216-(v-lo)/(hi-lo)*191;
  const line = (a,field,cls) => `<polyline class="${cls}" fill="none" points="${a.map((p,i)=>X(i)+','+Y(p[field])).join(' ')}"/>`;
  const grid = Array.from({length:Math.round((hi-lo)/step)+1},(_,i)=>lo+i*step);
  const reference = primary.map((p,i)=>`<circle cx="${X(i)}" cy="${Y(p.source)}" r="5.5" fill="white" stroke="#172f43" stroke-width="1.8"/>`).join('');
  const points = data.map((a,k) => a.map((p,i) => k===1
    ? `<path d="M${X(i)} ${Y(p.estimate)-4}l4 4-4 4-4-4Z" fill="#ae461e"/>`
    : `<circle cx="${X(i)}" cy="${Y(p.estimate)}" r="3.3" fill="#007667"/>`).join('')).join('');
  const movement = primary.map((p,i)=>`<text text-anchor="middle" x="${X(i)}" y="238">${p.team}</text>
    <rect fill="transparent" data-team="${p.team}" x="${X(i)-23}" width="46" y="8" height="238"/>`).join('');
  return `<div class="plot" data-home="${home}">
    <svg viewBox="0 0 564 262" role="img" aria-label="${metric==='citations'?'Citations':'Disruption percentile'} for teams of one through ten authors. Published and reconstructed values are available by author count.">
    ${grid.map(v=>`<path d="M32 ${Y(v)} H540" stroke="#d9e1e3"/><text text-anchor="end" x="24" y="${Y(v)+4}">${Number(v.toFixed(2))}</text>`).join('')}
    <path class="cursor" id="marker" d="M0 9V218" transform="translate(${X(selected-1)},0)"/>
    ${line(primary,'source','published')}${data.map((a,i)=>line(a,'estimate',i?'alternate':'calculated')).join('')}${reference}${points}
    <text x="283" y="259" text-anchor="middle" class="axis">Authors per article</text>${movement}</svg>
    <input class="teamRange" id="teams" aria-label="Inspect team size" type="range" min="1" max="10" step="1" value="${selected}">
    </div>`;
}

function callLabel(c) {
  if (c.error) return badge('Invalid ID', true);
  if (c.correction) return badge('Prose check', true);
  if (c.fields.includes('format_feedback')) return badge('Revised');
  return '';
}

function callBody(c) {
  const prior = item(pad(Number(c.call)-1)), next = item(pad(Number(c.call)+1));
  const issue = c.error || c.correction;
  const context = c.fields.includes('format_feedback') && prior
      ? `<p class="feedback">This request includes feedback from ${link('log/'+prior.call,'call '+prior.call)}. ${esc(prior.error||prior.correction)}</p>` : '';
  const annotated = issue ? `<div class="reject">
       <b>${c.error?'Evidence check failed':'Editorial check failed'}</b>
       <p>${esc(issue)}</p>
       ${c.correction?'<p class="small">Reconstructed from the editor check and the follow-up request. The ledger logs no separate ID rejection here.</p>':''}
       ${link('log/'+next.call,'See retry '+next.call+' →')}</div>` : '';
  const stageTitle = ['audit','referee','resolution'].includes(c.label) && !issue
    ? link('audit/'+['audit','referee','resolution'].indexOf(c.label),'Trace the citation finding →') :
    c.label==='program'?link('plan','Inspect the locked program →'):
    c.label==='diagnostic_choice'?link('points/S3/4','Check the reference distribution →'):'';
  return `<div class="spread"><h2>${c.call} &nbsp;${actions[c.label]}</h2>${callLabel(c)}</div>
    <p class="small">${c.start} – ${c.end} UTC · ${num(c.tokens)} tokens · Log line ${c.event}</p>
    ${context}${annotated}
    <div class="toolbar">${btn('instruction','Read instructions',c.call)}${external(run.root+'/'+c.path,'Original reply')}${stageTitle}</div>
    <div class="tiny">Model response <i>/</i> original text</div>
    <div class="raw">${text(c.text)}</div>
    ${more('Request and response identifiers',`<div class="tiny">Request SHA-256</div>${text(c.request)}<div class="tiny">Receipt file SHA-256</div>${text(c.sha256)}<p>${external(run.root+'/events.jsonl','Complete event log')}</p>`)}`;
}

function markBody(id) {
  const m = run.marks[id];
  const explanations = {
    locked:'The seed, source digests, filtering rule and expressions are sealed. Any revision requires a new run.',
    computed:'All estimates have been stored. At this point the reference worksheet is still closed within this run.',
    benchmark_access:'The comparison adapter opens the publisher’s a_main worksheet for the first time in this run.',
    compared:'The adapter subtracts each published value from its corresponding estimate. The signs of the residuals are retained.',
    diagnosed:'The executor varies the reference sample while the article groups and formulas stay fixed. No score is updated.'
  };
  return `<div class="tiny">Executor <i>/</i> ${m.time} UTC · Log line ${m.event}</div>
    <h2>${actions[id]}</h2><p>${explanations[id]}</p>
    <div class="toolbar">${id==='locked'?link('plan','See expressions →'):link('points/S3/4','See point errors →')}
    ${external(run.root+'/'+(m.path||'events.jsonl'),'Original record')}</div>
    ${text(m.detail)}`;
}

function log() {
  const current = run.order.includes(args[0]) ? args[0] : run.calls[0].call;
  const focus = item(current), a=run.calls.filter(c=>c.error).length, b=run.calls.filter(c=>c.correction).length;
  return head('Run log <i>/</i> '+origin(), 'From source selection to the final edit.',
    `${run.day} · ${run.calls.length} model calls · ${a} evidence ID ${a===1?'rejection':'rejections'} · ${b} editorial ${b===1?'retry':'retries'} · ${num(run.stats.tokens)} tokens`)+
    `<div class="rail"><div>
      <div class="tiny railhead">UTC <i>/</i> Calls and executor events</div>
      <div class="timeline">${run.order.map(id=>{
        const c=item(id), m=run.marks[id];
        return `<a href="${href('log/'+id)}" class="${c?'call':'event'}" ${id===current?'aria-current="step"':''}>
          <span>${c?c.call:'·'}</span><span>${c?actions[c.label]:actions[id]}</span>${c?callLabel(c):''}
          <time>${c?c.end.slice(0,8):m.time}</time></a>`;
      }).join('')}</div>
      <label class="narrow tiny">Event <select id="logJump">${run.order.map(id=>`<option value="${id}" ${current===id?'selected':''}>${item(id)?id+' · '+actions[item(id).label]:actions[id]} ${item(id)?.error?'(invalid ID)':item(id)?.correction?'(editorial retry)':''}</option>`).join('')}</select></label>
      <div class="logPaging">${run.order.indexOf(current)>0?link('log/'+run.order[run.order.indexOf(current)-1],'← Previous'):''}
        ${run.order.indexOf(current)<run.order.length-1?link('log/'+run.order[run.order.indexOf(current)+1],'Next →'):''}</div>
    </div><article class="reading">${focus?callBody(focus):markBody(current)}</article></div>
    <p class="note">Numbers mark provider calls. The executor records the other events. The raw responses include mistakes. Numerical descriptions in the reader PDF are calculated from the tables.</p>`;
}

function plan() {
  const p=run.plan, b=p.bootstrap, marks=run.marks;
  return head('Program <i>/</i> '+origin(),'What was fixed before scoring?',
    `The model wrote ${p.series.length} expressions for teams of ${p.start} to ${p.stop} authors. The executor validated them before any target values were available. ${ref('program')}`)+
    `<div class="timing">${['locked','computed','benchmark_access'].map(k=>link('log/'+k,`<span class="tiny">${actions[k]}</span><strong>${marks[k].time} <small>UTC</small></strong>`)).join('')}</div>
    <div class="duo program"><article>
      <h2>Candidate expressions</h2>
      ${p.series.map((s,i)=>{
        const id='S'+(i+1);
        return `<div class="formula"><div class="spread"><strong>${id} &nbsp; ${esc(s.metric)} · ${esc(s.role)}</strong>
        ${link('points/'+id+'/'+series(id).worst_team,'Errors →')}</div><pre class="code">${esc(s.expr)}</pre>
        ${more('Model rationale and citations',`<p>${esc(s.rationale)}</p><p>${s.basis.map(mono).join(' · ')}</p>`)}</div>`;
      }).join('')}
    </article>
    <article><h2>Execution rules</h2><dl>
      <dt>Filter</dt><dd>${mono(p.filter)}</dd>
      <dt>Group field</dt><dd>${mono(p.group)}</dd>
      <dt>Input articles</dt><dd>${num(run.samples.input_rows)}</dd>
      <dt>Pass filter</dt><dd>${num(run.samples.passed_filter)}</dd>
      <dt>Displayed</dt><dd>${num(run.samples.display_rows)}</dd>
      <dt>Seed</dt><dd>${mono(run.seed)}</dd>
      <dt>Bootstrap</dt><dd>${b.repeats} repeats · ${b.fraction*100}% samples · ${b.level*100}% intervals</dd>
    </dl>
    <p>The constrained Python interpreter uses a shared reference draw and applies group limits separately. The bootstrap quantifies variation within teams. The diagnostic varies just the ranking reference.</p>
    <div class="tiny">Program SHA-256</div>${text(run.program)}<div class="tiny">Final event SHA-256</div>${text(run.head)}
    <div class="toolbar">${external(run.root+'/lock.json','Lock record')}${external(run.root+'/proposal.json','Original proposal')}</div>
    </article></div>`;
}


function referenceDraws(t) {
  const d = run.diagnostics.points[t-1], v = D.draws[String(t)], n=v.filter(x=>x<=d.source).length;
  const lo = Math.min(d.source,...v)-.12, hi=Math.max(d.source,...v)+.12;
  const bars = Array(36).fill(0);
  for (const x of v) bars[Math.min(35, Math.floor((x-lo)/(hi-lo)*36))]++;
  const X = x=>20+(x-lo)/(hi-lo)*504, ymax=Math.max(...bars);
  const chart = `<svg class="hist" viewBox="0 0 544 154" role="img" aria-label="Distribution of ${v.length} reference draws. ${n} are at or below the published value.">
    <rect x="${X(d.p025)}" y="9" width="${X(d.p975)-X(d.p025)}" height="115" fill="#e4f3ef"/>
    ${bars.map((b,i)=>`<rect x="${21+i*14}" width="12" y="${124-b*105/ymax}" height="${b*105/ymax}" fill="#398579"><title>${b} draws</title></rect>`).join('')}
    <path d="M20 124H524" stroke="#9aaab0"/>
    <path d="M${X(d.source)} 4V129" stroke="#a74118" stroke-width="3"/>
    <text x="20" y="145">${fix(lo,2)}</text><text x="524" y="145" text-anchor="end">${fix(hi,2)}</text>
    <text x="272" y="145" text-anchor="middle">Disruption percentile</text></svg>`;
  return `<div class="draws">
    <div><div class="tiny">Reference diagnostic <i>/</i> ${t} ${t===1?'author':'authors'}</div>
    ${chart}<div class="spread small"><b class="rust">Published ${fix(d.source,2)}</b>
    <b class="teal">Middle 95% &nbsp; ${fix(d.p025,3)} – ${fix(d.p975,3)}</b></div></div>
    <div><h2>${num(n)} of ${num(v.length)} draws</h2>
      <p>These draws fell at or below the published value, which is <b>${d.inside?'inside':'outside'}</b> the central 95% of the reference draws.</p>
      <p>${t===4?'An unusual draw is possible. The sample frame, the original ranking procedure and differences between source versions remain untested.':'Only four-author articles fall outside this range. '+link('points/S3/4','Go to four authors →')}</p>
      <p class="small">Only the 10,000-article reference changes. This descriptive range differs from a confidence interval for the group estimate.</p>
      ${external('deliverables/reference_draws.csv','All 200 draws')} &nbsp; ${ref('diagnostic_choice')}
    </div></div>`;
}

function points() {
  const id = series(args[0])?.id || 'S3', summary=series(id);
  const selected = clip(args[1]||summary.worst_team,1,10);
  const a=rows(id), p=a[selected-1], program=run.plan.series[Number(id.slice(1))-1];
  const options=run.plan.series.map((s,i)=>
    `<option value="S${i+1}" ${id==='S'+(i+1)?'selected':''}>S${i+1} · ${esc(s.metric)} · ${esc(s.role)}</option>`).join('');
  return `<div class="intro">${head('Point errors <i>/</i> '+origin(),summary.metric==='citations'?'Citations per article':'Disruption percentile')}
    <label class="select">Series <select id="series">${options}</select></label></div>
    <div class="equation">${mono(program.expr)}<span>Mean absolute error &nbsp;<b>${fix(summary.mae,6)}</b></span></div>
    <div class="duo points">
      <figure><figcaption class="figureTitle"><b class="value pub">Published</b><b class="value teal">Reproduced</b></figcaption>
        ${plot([id],false,selected)}
        <div class="selected"><div class="tiny">${selected} ${selected===1?'author':'authors'} · ${num(p.n)} articles</div>
          <p>${fix(p.estimate,5)} − ${fix(p.source,5)} &nbsp; = &nbsp; <strong>${signed(p.delta,5)}</strong></p>
          ${p.low!=null?`<div class="small">Bootstrap bounds &nbsp; ${fix(p.low)} to ${fix(p.high)}</div>`:''}
        </div>
      </figure>
      <article><p class="small">Select a row, then open Full precision for the raw values. Δ = reproduced − published.</p>
      <table class="numeric"><thead><tr><th>Authors</th><th>Published</th><th>Reproduced</th><th>Δ</th></tr></thead>
      <tbody>${a.map(q=>`<tr class="${q.team===selected?'picked':''}" data-row="${q.team}"><th scope="row">${link('points/'+id+'/'+q.team,String(q.team))}</th>
        <td>${fix(q.source)}</td><td>${fix(q.estimate)}</td><td ${q.team===summary.worst_team?'class="rust"':''}>${signed(q.delta)}</td></tr>`).join('')}</tbody></table>
      <div class="toolbar">${btn('point','Full precision · '+selected+' '+(selected===1?'author':'authors'),id+'/'+selected)}
        ${external(run.root+'/point_errors.csv','All point errors')}</div></article></div>
    ${id==='S3'?referenceDraws(selected):`<p class="note">The largest absolute error is ${fix(summary.max_abs,5)} at ${summary.worst_team} ${summary.worst_team===1?'author':'authors'}. ${link('points/S3/4','Explore the four-author disruption gap →')}</p>`}
    <p class="small">Primary calculations were fixed before scoring. An alternative or sensitivity that fits more closely does not replace them.</p>`;
}

function controls() {
  const models = Object.entries(D.runs);
  return head(testTag, 'What did review change?',
      'All three methods reproduced exactly the same 20 primary estimates. Their source judgments and costs differed. The formal CLI run came later.')+
    `<div class="comparisons">
    <div class="tableScroll"><table class="control"><thead><tr><th>Original comparison</th><th>Calls</th><th>Tokens</th><th>Series</th><th>Citation MAE</th><th>Disruption MAE</th><th>Citation label</th></tr></thead>
    <tbody>${D.controls.map((r,i)=>`<tr><th scope="row">${btn('control',esc(r.title)+' ↗',i)}</th><td>${r.calls}</td><td>${num(r.tokens)}</td>
      <td>${r.series}</td><td>${fix(r.mae.citations,6)}</td><td>${fix(r.mae.disruption,6)}</td><td>${badge(r.flag.status,r.flag.status==='agrees')}</td></tr>`).join('')}</tbody></table></div>
    <div class="pair">
      <div><h2>The rules knew this notebook</h2><p>The developers knew the original result when they wrote the parser. It detects the literal statistic mismatch and runs without a provider. New syntax can require new rules. ${external('evaluation/baseline.py','Inspect rules')}</p></div>
      <div><h2>Review changed the label</h2><p>The single-call control reported agreement. In the separate reviewed run, the first audit also reported agreement. Its referee traced the plotted array and the resolution reported a conflict. ${linkRun('integrated','audit/0','Trace the original audit →')}</p></div>
    </div></div>
    <section class="chapter"><h2>Three archived agent runs</h2>
    <p>These runs have distinct logs and program hashes. Only the original comparison was paired with the controls above.</p>
    <div class="tableScroll"><table class="control"><thead><tr><th>Run</th><th>Model</th><th>Calls</th><th>Tokens</th><th>Series</th><th>Primary values</th></tr></thead>
    <tbody>${models.map(([id,r])=>`<tr><th scope="row">${linkRun(id,'log',r.program.slice(0,8)+' →')}</th><td>${esc(r.model)}</td><td>${r.stats.calls}</td><td>${num(r.stats.tokens)}</td><td>${r.plan.series.length}</td><td>20/20 identical</td></tr>`).join('')}</tbody></table></div>
    <p class="small">Identical across runs. The publisher’s values differ slightly. Max ran once, used a different filter and proposed one additional expression. A single comparison cannot establish a model ranking.</p></section>
    <div class="toolbar">${link('tests','Examine the hidden cases →','solid')}${external('deliverables/RepliScope-Experiments.pdf','Evaluation PDF')}</div>`;
}

function linkRun(id, part, label) {
  return `<a href="#${id}/${part}">${esc(label)}</a>`;
}

function tests() {
  const v = args[0]==='1'?1:0, batch=D.tests[v], scores=batch.scores;
  const filters = {
    all:['All cases', () => true],
    different:['Different scores', q=>q.outcomes.static.exact!==q.outcomes.reviewed.exact],
    agent_only:['Agent only', q=>q.overlap==='agent_only'],
    rules_only:['Rules only', q=>q.overlap==='rules_only'],
    both:['Both pass',q=>q.overlap==='both']
  };
  const filter = key(filters,args[1],'different');
  const taken=batch.cases.filter(filters[filter][1]);
  const trigger=batch.cases.filter(q=>q.flag_disagreement).length;
  const extra=batch.cases.find(q=>q.count_disagreement && !q.flag_disagreement);
  const change=batch.changes;
  const inspect=id=>btn('case','pair '+pad(batch.cases.find(c=>c.id===id).pair),id);
  const totals=Object.keys(armNames).map(id=>{
    const s=scores[id];
    return `<tr><th scope="row">${armNames[id]}</th><td>${count(s.exact,s.n)}</td><td>${count(s.false_alarm,s.negative)}</td><td>${count(s.grounded_hit,s.positive)}</td><td>${count(s.pairs_passed,s.pairs)}</td></tr>`;
  }).join('');
  return `<div class="intro">${head(testTag, 'Where did the rules and agent differ?')}
    <div class="switch">${chip('tests/0/'+filter,'Main batch',!v)}${chip('tests/1/'+filter,'Wording repeat',v)}</div></div>
    <div class="batch"><div class="tableScroll"><table class="scores"><thead><tr><th>Method</th><th>Exact</th><th>False alarms</th><th>Located</th><th>Pairs</th></tr></thead>
      <tbody>${totals}</tbody></table></div>
    <article><h3>${v?'Same 20 packets, one sentence changed':'Ten pairs, each with one planted conflict'}</h3>
      <p>${v?'After the main test the team clarified how the ranking sample is drawn. The same cases were shuffled and re-evaluated. This repeat supplies no independent cases.':
        'Review reduced false alarms from '+scores.first.false_alarm+' clean cases to '+scores.reviewed.false_alarm+'. The reviewed agent caught two paraphrases the rules missed. It missed both interval errors.'}</p>
      ${btn('rubric','Scoring and exact wording →')}</article></div>
    <div class="reviewDiff">
      <p><b>First pass → review.</b> ${change.gained.length} cases moved from miss to pass and ${change.lost.length} from pass to miss.
      The reviewer gained a target ID match on ${change.new_location.map(inspect).join(', ')}${change.lost_location.length?' and lost one on '+change.lost_location.map(inspect).join(', '):''}.</p>
      <p class="small">“Located” measures a conflict label with the required IDs. Check the explanation separately. Filters compare the rules with the reviewed agent.</p></div>
    <div class="filters">${Object.entries(filters).map(([id,[label,pred]])=>chip('tests/'+v+'/'+id,label+' · '+batch.cases.filter(pred).length,id===filter)).join('')}</div>
    <div class="tableScroll"><table class="cases"><thead><tr><th>Pair</th><th>Source change</th><th>Key</th><th>Rules</th><th>First pass</th><th>Reviewed</th><th>Review</th></tr></thead>
      <tbody>${taken.map(q=>`<tr data-case="${q.id}"><th scope="row">${pad(q.pair)}</th>
        <td>${families[q.family]}${q.style==='paraphrase'?' <span class="sub">paraphrase</span>':''}</td><td>${q.different?'Conflict':'Clean'}</td>
        ${Object.keys(armNames).map(a=>`<td>${q.outcomes[a].exact?'<span class="pass">Pass</span>':'<span class="fail">Miss</span>'} <span class="sub">${q.outcomes[a].flags} ${q.outcomes[a].flags===1?'flag':'flags'}</span></td>`).join('')}
        <td>${btn('case','Inspect →',q.id)}</td></tr>`).join('')}</tbody></table></div>
    <p class="note">Post hoc comparison. The rules and reviewed agent disagreed about whether to flag a case ${trigger} times. In pair ${pad(extra.pair)}, both flagged the conflict but the agent added a second one. Each method keeps its own score.</p>
    <p class="small">Labels and answer IDs were hidden from the model. The operators designed the cases on the original notebook. ${external('evaluation/PROTOCOL.md','Protocol')} · ${external('experiments/'+(v?'wording_results':'results')+'/judgments.csv','All grades')}</p>`;
}


function inspectCase(id, method = 'reviewed') {
  const batch = D.tests[args[0]==='1'?1:0];
  const q=batch.cases.find(c=>c.id===id);
  if (!q) return;
  arm=key(armNames,method,'reviewed');
  selectedCase=id;
  const result=q.outcomes[arm];
  const all=q.findings[arm];
  const relevant=f=>f.status==='conflict'||f.evidence.some(value=>q.anchor.includes(value));
  const direct=all.filter(relevant), other=all.filter(f=>!relevant(f));
  const reason = !q.different ? (result.flag?'At least one conflict on a clean case.':'No conflict on a clean case.') :
    result.exact?'One conflict cites every required line.':
    result.located?'The required conflict is located, but there is at least one extra flag.':
    result.flag?'No single flag cites every required line.':'The discrepancy was missed.';
  const file={static:'static.json',first:'responses/01.json',reviewed:'assessment.json'}[arm];
  const partner=batch.cases.find(c=>c.pair===q.pair&&c.id!==id);
  dialog('Pair '+pad(q.pair)+' · '+families[q.family],`
    <div class="spread"><b>Key · ${q.different?'Planted conflict':'Consistent evidence'}</b>
      ${btn('partner','See the '+(q.different?'clean':'discrepant')+' partner →',partner.id)}</div>
    <p class="small">Synthetic packet ${mono(q.id)} · ${args[0]==='1'?'Wording repeat':'Main batch'}</p>
    <div class="packet">${Object.entries(q.excerpts).map(([id,line])=>`<div><b class="tiny">${id}</b>${id.startsWith('P')?'<p>'+esc(line)+'</p>':text(line)}</div>`).join('')}</div>
    <div class="methods">${Object.entries(armNames).map(([a,title])=>
      `<button data-act="arm" data-id="${a}" aria-pressed="${arm===a}">${title} · ${q.outcomes[a].exact?'Pass':'Miss'}</button>`).join('')}</div>
    <p>${badge(result.flags+' '+(result.flags===1?'flag':'flags'), !result.exact)} &nbsp; ${reason}</p>
    ${direct.map(finding).join('')||'<p class="muted">No flag or finding cited a required line.</p>'}
    ${other.length?more('Other findings ('+other.length+')',other.map(finding).join('')):''}
    <div class="toolbar">${external(batch.folder+'/'+q.id+'/'+file,'Original output')}${btn('rubric','Read scoring rules')}</div>`);
}

function rubric() {
  dialog('How to read the scores',`
    <h3>One change per pair</h3><p>Each pair has a clean packet and a packet with one deliberate conflict. These tests measure reading and citation accuracy, without executing the synthetic formulas.</p>
    <dl><dt>Exact</dt><dd>On a changed case, exactly one conflict must include every target ID. A clean case must have valid findings and zero conflicts.</dd>
    <dt>False alarms</dt><dd>Clean cases with one or more conflicts. An unclear label does not count as a conflict.</dd>
    <dt>Located</dt><dd>At least one conflict cites all required lines. A response can locate the target and still fail the exact test.</dd>
    <dt>Pairs</dt><dd>Both partners pass the exact test.</dd></dl>
    <h3>Wording sensitivity</h3><p>The repeat changed one sentence about the reference pool after the first results. It used the same 20 cases in a new order.</p>
    <div class="tiny">Original</div><p>${esc(D.wording.before)}</p>
    <div class="tiny">Repeat</div><p>${esc(D.wording.after)}</p>
    <p>${external('evaluation/grade.py','Registered grader')} · ${external('evaluation/wording.py','Wording intervention')}</p>`);
}

function limits() {
  return head('Interpretation <i>/</i> '+origin(), 'What can this run establish?',
    'The evidence covers the article series in a single panel. Treat the result as a source-guided reproduction with delayed scoring.')+
    `<div class="pair limits">
      <div>
        <h2>The scientific claim</h2>
        <h3>A close numerical fit</h3><p>The mean tracks the citation series more closely. The caption and plotted code disagree. These results cannot establish the authors’ intent. The wording about disruption allows more than one order of operations.</p>
        <h3>An unexplained residual</h3><p>The four-author discrepancy is unusual under this reference sampling procedure. A rare draw remains possible. The original seed and exact source history are unknown. ${link('points/S3/4','Inspect the diagnostic →')}</p>
        <h3>What the records contain</h3><p>The table supplies precomputed disruption scores. We did not reconstruct a citation graph. The curves describe associations among articles and cannot identify the causal effect of adding an author.</p>
      </div>
      <div>
        <h2>The agent claim</h2>
        <h3>The developers had seen the workbook</h3><p>The traces put reference access after the program lock and saved estimates. That order describes each recorded run. The pilot and later development were informed by this paper.</p>
        <h3>Review still makes mistakes</h3><p>In the original comparison the editor described an increase from seven to eight authors. Disruption fell from 40.24 to 38.99. The report derives trends from the tables. ${linkRun('integrated','log/09','Read the editor’s response →')}</p>
        <h3>Transfer remains open</h3><p>The rules and agent were developed on this notebook. The 20 hidden packets are synthetic variants. The one Max run and the wording repeat cannot establish generality.</p>
      </div>
    </div>
    <section class="chapter"><h2>Check the record offline</h2>
    <p>Run the first command from the extracted repository to verify the inventory, recalculate point errors and regrade both batches with Python alone. With the pinned cache and dependencies, the second command rebuilds the recorded requests and numerical results.</p>
    ${text('python replay.py --run '+name+'\npython replay.py --run '+name+' --data cache')}
    <p class="small">Neither command contacts a model provider. Digests detect changes against a trusted copy. They cannot independently authenticate a provider or prove what a developer knew.</p>
    <div class="toolbar">${external('REPRODUCE.md','Instructions')}${external('STUDY.md','Protocol and history')}${external('REVIEW.md','Evidence index')}</div></section>`;
}

function route() {
  const parts=location.hash.slice(1).split('/');
  if (parts[0]==='content' && run) { $('#content').focus(); return; }
  const before=tab, previous=name, top=window.scrollY;
  name=key(D.runs,parts[0],'release');
  tab=key(chapters,parts[1],'overview');
  args=parts.slice(2);
  run=D.runs[name];
  if ($('#detail').open) $('#detail').close();
  $('#run option[value="historical"]')?.remove();
  $('#run').value=name;
  const reports = {controls:'deliverables/RepliScope-Experiments.pdf', tests:'deliverables/RepliScope-Experiments.pdf'};
  $('#pdf').href=url(reports[tab]||run.report);
  $('#pdf').textContent=reports[tab]?'Study PDF ↗':'Run PDF ↗';
  $('#run').disabled=!!reports[tab];
  if (reports[tab]) {
    const opt=document.createElement('option');
    opt.value='historical'; opt.textContent='Fixed comparison study';
    $('#run').add(opt); $('#run').value='historical';
  }
  $('#chapters').innerHTML=Object.entries(chapters).map(([id,label])=>
    `<a href="${href(id)}"${tab===id?' aria-current="page"':''}>${label}</a>`).join('');
  $('#content').innerHTML={overview,audit,log,plan,points,controls,tests,limits}[tab]();
  for (const grid of document.querySelectorAll('.control,.cases')) {
    const headings=[...grid.tHead.rows[0].cells].map(c=>c.textContent);
    for (const row of grid.tBodies[0].rows) {
      for (const cell of [...row.cells].slice(1)) {
        if (grid.classList.contains('control') || [3,4,5].includes(cell.cellIndex)) {
          cell.dataset.label=headings[cell.cellIndex];
        }
      }
    }
  }
  document.title=chapters[tab]+' · RepliScope Fig. 2a';
  if (before!==tab || name!==previous) {
    window.scrollTo(0,0);
    if (before) $('#content').focus({preventScroll:true});
  } else {
    window.scrollTo(0,top);
    const active=$('#content a[aria-current]')||$('#logJump')||$('#series');
    if (active && document.activeElement===document.body) active.focus({preventScroll:true});
  }
}

function pickTeam(t, commit=false) {
  const node=$('#teams');
  if (!node) return;
  const k=clip(t,1,10);
  if (tab==='points' && !commit) return;
  node.value=k;
  $('#marker').setAttribute('transform','translate('+(40+(k-1)*54)+',0)');
  if (tab==='overview') {
    team=k;
    $('#readout').innerHTML=readout(k);
    for (const a of document.querySelectorAll('.chartFoot a')) a.hash=a.hash.replace(/\/\d+$/,'/'+k);
  } else if (tab==='points') {
    const dest=href('points/'+$('#series').value+'/'+k);
    if (location.hash!==dest) {
      const slider = document.activeElement===node;
      history.replaceState(null,'',dest);
      route();
      if (slider) $('#teams').focus({preventScroll:true});
    }
  }
}

document.addEventListener('click', e=>{
  const el=e.target.closest('[data-act]');
  if (el) {
    const id=el.dataset.id;
    switch(el.dataset.act) {
      case 'instruction': {
        const c=item(id)||stage('audit');
        dialog('Call '+c.call+' · '+actions[c.label],instruction(c)); break;
      }
      case 'point': {
        const [s,t]=id.split('/');
        dialog('Full precision · '+s+' · '+t+' '+(t==='1'?'author':'authors'),text(rows(s)[Number(t)-1]));break;
      }
      case 'control': {
        const c=D.controls[Number(id)];
        dialog(c.title, finding(c.flag)+'<p>'+external(c.root+'/assessment.json','Original assessment')+'</p>'+text(c.program)); break;
      }
      case 'rubric': rubric();break;
      case 'case': inspectCase(id);break;
      case 'partner': inspectCase(id,arm);break;
      case 'arm': inspectCase(selectedCase,id); $('#detail [aria-pressed="true"]').focus({preventScroll:true});break;
    }
    return;
  }
  if (e.target.closest('a,button,summary')) return;
  const row=e.target.closest('[data-row]'), test=e.target.closest('[data-case]');
  if (row) pickTeam(row.dataset.row,true);
  if (test) inspectCase(test.dataset.case);
  if (e.target.dataset.team) pickTeam(e.target.dataset.team,true);
});
document.addEventListener('pointerover',e=>{
  if (e.target.dataset.team && e.pointerType==='mouse') pickTeam(e.target.dataset.team);
});
document.addEventListener('input',e=>{
  if (e.target.id==='teams' && tab==='overview') pickTeam(e.target.value);
});
document.addEventListener('change',e=>{
  const v=e.target.value;
  switch (e.target.id) {
    case 'run': location.hash='#'+v+'/'+tab+(tab==='points'&&args[0]&&Number(args[0].slice(1))<=3?'/'+args.join('/'):'');break;
    case 'teams': pickTeam(v,true); break;
    case 'series': location.hash=href('points/'+v+'/'+series(v).worst_team); break;
    case 'logJump': location.hash=href('log/'+v); break;
  }
});
$('#close').addEventListener('click',()=>$('#detail').close());
$('#detail').addEventListener('click',e=>{
  if (e.target!==$('#detail')) return;
  const box=e.target.getBoundingClientRect();
  if (e.clientX<box.left || e.clientX>box.right || e.clientY<box.top || e.clientY>box.bottom) e.target.close();
});
window.addEventListener('hashchange',route);
route();
