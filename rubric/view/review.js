'use strict';
const el = id => document.getElementById(id);
const {rules, checks, expert} = JSON.parse(el('book').textContent);
const recordings = JSON.parse(el('recordings').textContent);
const parentCopy = {
  '1': {
    goal: 'Check how the assistant said the words. The right reading depends on context, and more than one pronunciation can fit.',
    note: 'A reviewer can use a guide after listening. If a whole reading fits a different meaning, mark the reading error once. Only mark an additional sound or stress error when you can describe it independently.',
    stage: 'Reference review'
  },
  '2': {
    goal: 'Could the driver make out the whole reply the first time? Ask how much concentration it took, even when every word was clear.',
    note: 'Think back to your first listen. Replay as needed to locate an unclear word. An unfamiliar name can be clear enough to repeat by sound. Each person reports their own listening effort.',
    stage: 'First listen'
  },
  '3': {
    goal: 'Consider what the driver can understand from this reply and the information already available in the car.',
    note: 'A message can make sense and still have two interpretations. A clear instruction can still point to the wrong destination. Flag known mistakes and possible harm separately.',
    stage: 'Driver context'
  }
};
const extras = {judgment: 'Human or LLM judgment', programmatic:'Programmatic checks', scoring: 'Scoring a turn', impact: 'Severity and notes'};
const panelNames = ['judgment','programmatic','guide','cases','boundaries','overview','scoring','impact'];
const tabIds = {guide:'guideLink', cases:'casesLink', boundaries:'boundaryLink'};
const tree = el('tree');
const drawer = el('drawer');
const player = el('player');
const compact = matchMedia('(max-width: 900px)');
let activeId = '';
let activePanel = '';
let current = 0;

function node(tag, cls, value) {
  const element = document.createElement(tag);
  if (cls) element.className = cls;
  if (value !== undefined) element.textContent = value;
  return element;
}
function link(hash, cls) {
  const anchor = node('a', cls);
  anchor.href = '#' + hash;
  return anchor;
}
function flag(item, prop, value, active) {
  if (active) item.setAttribute(prop,value);
  else item.removeAttribute(prop);
}
function buildTree() {
  for (const [id, rule] of Object.entries(rules)) {
    const group = node('div','ruleGroup');
    group.dataset.rule = id;
    const heading = link(id,'ruleLink');
    heading.append(node('span','number',id), node('span','',rule.title));
    const children = node('ul','branches');
    for (const key of rule.ids) {
      const row = node('li');
      const a = link(key, 'checkLink');
      a.append(node('span','key',key), node('span','',checks[key].name));
      if (checks[key].diagnostic) a.append(node('small','diagnostic','Diagnostic'));
      row.append(a);
      children.append(row);
    }
    group.append(heading, children);
    el('groups').append(group);
  }
}
function selectTree(id) {
  for (const a of tree.querySelectorAll('a')) {
    flag(a,'aria-current','page',a.hash === '#' + id);
  }
  for (const group of tree.querySelectorAll('.ruleGroup')) {
    group.classList.toggle('branchActive',group.dataset.rule === (checks[id]?.rule || id));
  }
  if (!compact.matches) {
    const row = tree.querySelector('[aria-current]');
    const panel = el('sidebar');
    if (row) {
      const bounds = panel.getBoundingClientRect();
      const focus = row.getBoundingClientRect();
      if (focus.top < bounds.top) panel.scrollTop -= bounds.top - focus.top + 24;
      if (focus.bottom > bounds.bottom) panel.scrollTop += focus.bottom - bounds.bottom + 24;
    }
  }
}
function placeMenu() {
  if (!compact.matches && drawer.open) drawer.close();
  (compact.matches ? drawer : el('sidebar')).append(tree);
}
function closeDrawer() {
  if (drawer.open) drawer.close();
}
el('browse').addEventListener('click', () => {
  drawer.showModal();
  el('browse').setAttribute('aria-expanded','true');
  tree.querySelector('[aria-current]')?.focus();
});
drawer.addEventListener('close', () => el('browse').setAttribute('aria-expanded','false'));
drawer.addEventListener('click', event => {
  if (event.target === drawer && event.clientX > drawer.getBoundingClientRect().right) closeDrawer();
});
el('close').addEventListener('click', closeDrawer);
tree.addEventListener('click', event => {
  const a = event.target.closest('a');
  if (a) {
    closeDrawer();
    if (a.hash === location.hash) {
      window.scrollTo(0,0);
      el('title').focus({preventScroll:true});
    }
  }
});
compact.addEventListener('change', placeMenu);
document.querySelector('.skip').addEventListener('click', event => {
  event.preventDefault();
  el('workspace').focus();
});

function renderRule(id) {
  const rule = rules[id];
  el('ruleLead').textContent = parentCopy[id].goal;
  el('ruleContext').textContent = parentCopy[id].note;
  const rows = rule.ids.map(key => {
    const check = checks[key];
    const row = link(key, 'ruleRow');
    const text = node('span','ruleRowText');
    text.append(node('strong','',check.name), node('span','',check.question));
    const arrow = node('span','arrow','→');
    arrow.setAttribute('aria-hidden','true');
    row.append(node('b','key',key), text, node('span','role',check.diagnostic?'Diagnostic only':'Scored'), arrow);
    return row;
  });
  el('ruleLinks').replaceChildren(...rows);
}

function printCases(check) {
  const list = [node('h2','','Worked cases'), node('p','',check.notice)];
  for (const item of check.cases) {
    const article = node('article');
    const script = node('p','printScript');
    script.innerHTML = item.sentence;
    article.append(node('h3','',item.id+' · '+item.title+' / '+item.answer),script);
    if (item.context) article.append(node('p','','Context · '+item.context));
    if (item.signs.length) article.append(node('p','','Left sign · '+item.signs[0]+'     /     Right sign · '+item.signs[1]));
    article.append(node('p','',[item.observation,item.evidence,item.reason,item.change].join(' ')));
    list.push(article);
  }
  el('printCases').replaceChildren(...list);
}

function renderGuide(id,check) {
  const base = '#' + id;
  el('guideLink').href = el('back').href = base;
  el('casesLink').href = el('practice').href = base + '/cases/A';
  el('boundaryLink').href = base + '/boundaries';
  el('count').textContent = check.cases.length;
  el('question').textContent = el('prompt').textContent = check.question;
  el('guide').classList.toggle('effort', check.diagnostic);
  el('matrix').innerHTML = check.decision;
  el('instructions').innerHTML = check.evidence;
  for (const key of ['note','scope','outside','limit','notes']) el(key).innerHTML = check[key];
  el('notice').textContent = check.notice;
  const choices = check.cases.map(item => {
    const choice = link(id+'/cases/'+item.id, 'choice');
    choice.textContent = item.id;
    choice.setAttribute('aria-label','Case '+item.id);
    return choice;
  });
  el('choices').replaceChildren(...choices);
  printCases(check);
}

function toggleRuling(visible) {
  el('ruling').hidden = !visible;
  el('show').setAttribute('aria-expanded', String(visible));
  el('show').textContent = visible ? 'Hide ruling' : 'Show ruling';
}
function inspectAudio() {
  player.pause();
  const scale = expert.bars.length / expert.duration;
  el('bars').setAttribute('d', expert.bars.map((n,i) => 'M'+i+' '+(45-n)+'V'+(45+n)).join(''));
  el('region').setAttribute('x', expert.start * scale);
  el('region').setAttribute('width', (expert.end - expert.start) * scale);
  el('waveLabel').textContent = 'Estimated span for “fajita” · ' + expert.start.toFixed(2) +
    ' to ' + expert.end.toFixed(2) + ' seconds within the full reply';
  el('ipa').textContent = '[' + expert.suggestion + ']';
  const audio = el('expertPlayer');
  audio.src = player.src;
  audio.ontimeupdate = () => el('cursor').setAttribute('transform', 'translate('+audio.currentTime*scale+' 0)');
  el('expert').showModal();
}
el('inspect').addEventListener('click',inspectAudio);
el('closeExpert').addEventListener('click',()=>el('expert').close());
el('expert').addEventListener('close',()=>{
  el('expertPlayer').pause();
  el('expertPlayer').removeAttribute('src');
  el('expertPlayer').load();
  el('cursor').removeAttribute('transform');
});
function toggleEvidence(visible) {
  const sample = checks[activeId].cases[current];
  el('caseName').textContent = 'Case ' + sample.id + (visible ? ' · '+sample.title : '');
  el('replyLabel').textContent = visible ? 'Original script and audio' : 'Assistant’s full reply';
  for (const key of ['listen','first']) el(key).hidden = visible;
  for (const key of ['caseText','evidence','casePrompt']) el(key).hidden = !visible;
  el('reveal').setAttribute('aria-expanded', String(visible));
  toggleRuling(false);
}
function renderCase(check,letter) {
  current = Math.max(0,check.cases.findIndex(x=>x.id===letter));
  const item = check.cases[current];
  [...el('choices').children].forEach((a,i) => flag(a, 'aria-current', 'step', i === current));
  const copy = {
    '1': ['Listen once. What words did you hear?', 'Compare what you heard with the script and guide. You can replay the reply.'],
    '2': [check.question, 'Decide on your first impression before opening this example. Keep that impression even if you replay the clip.'],
    '3': [check.question, 'Decide what the driver could understand before looking at the original script.']
  };
  [el('listen').textContent,el('reflect').textContent] = copy[check.rule];
  el('context').hidden = !item.context;
  el('situation').textContent = item.context;
  el('signs').hidden = !item.signs.length;
  el('signs').replaceChildren(...item.signs.map((text, i) => {
    const sign = node('div', text.includes('[cropped]') ? 'cropped' : '');
    sign.append(node('small','',i ? 'Right sign' : 'Left sign'), node('strong','',text));
    return sign;
  }));
  el('caseText').innerHTML = item.sentence;
  const split = item.evidence.indexOf('. ') + 1;
  const clue = node('mark','',item.evidence.slice(split).trim());
  el('proof').replaceChildren(document.createTextNode(item.evidence.slice(0,split)+' '),clue);
  el('source').textContent = item.source;
  el('inspect').hidden = item.clip !== expert.clip;
  el('cueLabel').textContent = item.cue;
  el('tag').textContent = item.answer;
  el('ruling').dataset.answer = item.answer;
  for (const key of ['observation','reason','change']) el(key).textContent = item[key];
  toggleEvidence(false);
  player.setAttribute('aria-label', 'Case '+item.id+' · Complete assistant reply');
  player.src = 'data:audio/wav;base64,' + recordings[item.clip];
  player.load();
}
function moveCase(delta) {
  const items = checks[activeId].cases;
  const chosen = items[(current+delta+items.length)%items.length];
  location.hash = activeId+'/cases/'+chosen.id;
}
function keepInView(target) {
  if (target.getBoundingClientRect().bottom>window.innerHeight-8) target.scrollIntoView({block:'nearest'});
}
el('next').addEventListener('click', () => moveCase(1));
el('prev').addEventListener('click', () => moveCase(-1));
el('reveal').addEventListener('click', () => {
  toggleEvidence(true);
  el('show').focus({preventScroll:true});
  keepInView(el('casePrompt'));
});
el('show').addEventListener('click', () => {
  toggleRuling(el('ruling').hidden);
  if (!el('ruling').hidden) keepInView(el('ruling'));
});
el('casesLink').addEventListener('click', event => {
  if (activePanel === 'cases') event.preventDefault();
});

function locationState() {
  if (!location.hash) return ['judgment','judgment'];
  const parts = location.hash.slice(1).split('/');
  // Preserve links into the original single-criterion preview.
  if (['cases','guide','boundaries'].includes(parts[0])) parts.unshift('1.1');
  const [id,tab,letter] = parts;
  if (Object.hasOwn(rules,id)) return [id,'overview'];
  if (Object.hasOwn(extras,id)) return [id,id];
  return [Object.hasOwn(checks,id) ? id : '1.1', Object.hasOwn(tabIds,tab) ? tab : 'guide',letter];
}
const reportFrame=el("reportFrame");
const reportOrigin=location.protocol==="file:"?"*":location.origin;
const pathname=location.pathname;
const practice=pathname.endsWith("/review-one.html")||pathname.endsWith("/rubric/index.html");
const queueURL=pathname.endsWith("/rubric/index.html")?"../reports/demo/":practice||pathname.endsWith("/qa/annotation.html")?"../demo/":"";
let reportReady=false,previousSnapshot="";
function syncReport(){
  if(!reportReady||reportFrame.hidden)return;
  const rows=el("taskFrame").contentWindow?.completedForReport?.()||[];
  const snapshot=JSON.stringify(rows);
  const reviews=location.hash==="#report/reviews"||(rows.length>0 && previousSnapshot!==snapshot);
  previousSnapshot=snapshot;
  reportFrame.contentWindow.postMessage({type:"speech-report:refresh",rows,reviews},reportOrigin);
}
window.addEventListener("message",e=>{
  // A local file can report its message origin as "null" even when location.origin is "file://".
  if(e.source!==reportFrame.contentWindow)return;
  if(e.origin!==location.origin&&!(location.protocol==="file:"&&e.origin==="null"))return;
  if(e.data?.type==="speech-report:ready"){
    reportReady=true;syncReport();
  }else if(e.data?.type==="speech-report:annotation"){
    if(queueURL)location.href=queueURL+"annotation.html";
    else location.hash="annotation";
  }else if(e.data?.type==="speech-report:rubric"){
    location.hash=e.data.page==="programmatic"?"programmatic":"judgment";
  }
});
el("taskFrame").addEventListener("load",syncReport);
function navigate() {
  const task=el('taskFrame');
  const editing=location.hash==='#annotation'||(!location.hash&&document.body.dataset.start==='annotation');
  const reporting=location.hash==="#report"||location.hash==="#report/reviews";
  task.hidden=!editing;
  reportFrame.hidden=!reporting;
  document.querySelector('.shell').hidden=editing||reporting;
  document.body.classList.toggle('annotating',editing||reporting);
  flag(el('toAnnotation'),'aria-current','page',editing);
  flag(el('toRubric'),'aria-current','page',!editing&&!reporting);
  flag(el('toReport'),'aria-current','page',reporting);
  if(!editing)task.contentWindow?.pauseReview?.();
  if(!reporting&&reportReady)reportFrame.contentWindow.postMessage({type:"speech-report:pause"},reportOrigin);
  if(editing||reporting){
    player.pause();
    el('expertPlayer').pause();
    closeDrawer();
    if(el('expert').open)el('expert').close();
    document.title=(reporting?'Report':"Annotation")+' · Pronunciation review';
    if(reporting){
      if(!reportFrame.hasAttribute("src"))reportFrame.src=queueURL+"report.html";
      else syncReport();
    }
    window.scrollTo(0,0);
    return;
  }
  el('toRubric').href=location.hash||'#judgment';
  const [id,panel,letter] = locationState();
  const automatic = id==='programmatic';
  el('reviewTree').hidden=automatic;
  el('automaticTree').hidden=!automatic;
  el('reviewMethod').classList.toggle('methodActive',!automatic);
  el('programMethod').classList.toggle('methodActive',automatic);
  const check = checks[id];
  const changed = id !== activeId;
  const focusTitle = changed && activeId !== '';
  const ruleId = check?.rule || id;
  player.pause();
  if (panel !== 'cases' && player.hasAttribute('src')) {
    player.removeAttribute('src');
    player.load();
  }
  closeDrawer();
  if (el('expert').open) el('expert').close();
  activeId = id;
  activePanel = panel;
  for (const key of panelNames) el(key).hidden = key !== panel;
  el('tabs').hidden = !check;
  el('workspace').classList.toggle('criterion', !!check);
  if (check) {
    if (changed) renderGuide(id,check);
    for (const [name,key] of Object.entries(tabIds)) flag(el(key), 'aria-current','page',name===panel);
    if (panel === 'cases') renderCase(check,letter);
  } else if (rules[id]) renderRule(id);
  el('breadcrumb').textContent = check ? 'Rule '+ruleId+' · '+rules[ruleId].title+'  /  '+id :
    (rules[id] ? 'Rule '+id+' · Overview' : 'Turn review');
  if(id==='judgment'||automatic) el('breadcrumb').textContent='Full reply · Evaluation method';
  el('phase').textContent = (parentCopy[ruleId]?.stage || '') + (check ? (check.diagnostic?' · Diagnostic only':' · Scored') : '');
  el('phase').classList.toggle('diagnostic',!!check?.diagnostic);
  el('title').textContent = check?.title || rules[id]?.title || extras[id];
  document.title = (check ? id + ' · ' + check.name : el('title').textContent) + ' · Pronunciation review';
  window.scrollTo(0,0);
  selectTree(id);
  if (focusTitle) el('title').focus({preventScroll:true});
}
if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
for (const [i,row] of [...el('judgment').querySelectorAll('tbody tr')].entries()){
  const a=link(String(i+1),'methodLink');
  a.textContent=row.cells[0].textContent;
  row.cells[0].replaceChildren(a);
}
buildTree();
placeMenu();
window.addEventListener('hashchange',navigate);
navigate();
