const cases=[{"id": "case-01", "title": "赈济灾民的王爷", "intro": "遇到旱灾，国库又拿不出足够的钱。一位年轻王爷决定挨家募捐，让救济真正落到灾民身上。", "paragraphs": ["原案例讲述，一位出身王府的年轻人，从小心地善良，学习各种技艺也很快。长大后，他继承了父亲的王位。", "有一年发生旱灾，粮食歉收，许多百姓流离失所。当时国库空虚，能够用于赈灾的银子有限。皇帝鼓励大臣捐款，但一些富有的官员担心财产来路暴露，募款收效很小。", "他不忍看灾民挨饿，主动请求到各个大臣府中募捐，并得到皇帝授予的权力。之后，他设法让官员和富商匿名捐助，帮助灾民渡过难关。", "原答复将这一段经历与受询者今生的福报联系起来，并称没有特别的使命或任务。"]}, {"id": "case-02", "title": "把饭馆当成自己家", "intro": "他从饭馆伙计做到了管事，凡事认真、处处操心。老板很欣赏他，同事却并不喜欢他的管理方式。", "paragraphs": ["原案例讲述，一个在饭馆打工的人，凭着勤快当上了管事，负责收钱和照看店里的工作人员。", "他看店就像看自己家一样，盯着所有人，不让他们偷懒。这让老板很喜欢他，却也让员工对他不满。他并不在意，只想多挣些钱。", "原答复把聪明、勤奋、爱操心和责任心视为延续下来的特点，也提到照顾家人的长处。与此同时，答复指出，与家人相处时过于强势、爱挑毛病，是需要改善的地方；没有特别的任务。"]}, {"id": "case-03", "title": "把零用钱攒给受灾的人", "intro": "一位家境优裕的少年，没有拿身份胡作非为。他把零用钱存起来，听说哪里受灾，就买物资赶去帮助。", "paragraphs": ["原案例讲述，一位出身富裕家庭的少年，并没有借着身份胡作非为，而是把平时的零用钱存了起来。", "听说哪里受灾，他就用积攒的钱购买物资，尽快去帮助受灾的人。", "原答复将善良、真诚、厚道和值得信赖，视为这段经历留下的特点，并描述受询者的事业与家庭较稳定，没有特别的任务。答复同时提醒，思想散漫、做事不积极和懒惰，需要调整。"]}, {"id": "case-04", "title": "经营生意，也延续善意", "intro": "接手家族生意之后，他既把生意经营好，也继续做长辈做过的慈善。原案例随后谈到领导能力与性格中的棱角。", "paragraphs": ["原案例讲述，一位家族显赫的富家少爷，一生把家族生意经营得很好，也继承了长辈的善意，默默做慈善。", "原答复把对生活品位的追求、较高的认知，以及领导和组织能力，视为延续下来的特点和天赋，并称没有特别的任务。", "答复也指出，性格太耿直、容易发脾气和倔强，是需要留意和改善的地方。"]}, {"id": "case-05", "title": "一笔本钱，开出一条新商路", "intro": "父亲拿出一笔钱考验几个儿子。最小的儿子没有只守着旧生意，而是利用此前建立的联系，把丝绸卖向草原。", "paragraphs": ["原案例讲述，一位做布匹买卖的富商，家中最小的儿子从小聪明伶俐。随着父亲年纪渐长，他想锻炼孩子，便给了一笔钱。", "这个儿子拿到钱后，请管家帮助购进一批上等丝绸。此前几年，他已与北方一个部落建立联系，对方能够保障货物在草原运输的安全。如今有了本钱，他终于能够把想法付诸行动。", "几个月后，父亲召集几个儿子，宣布由他接班。面对其他人的惊讶和不服，父亲解释：他不仅拿本钱做成了买卖、获得盈利，更重要的是开辟了一条新的赚钱渠道。", "原答复将做事有方法、有手段视为这段经历留下的天赋，并称没有特别的任务。"]}, {"id": "case-06", "title": "爱护动物，也要面对自己的脾气", "intro": "她常买下小动物放归自然，却会因别人吃动物而发火，甚至让人动手。故事里的善意，与急躁同时存在。", "paragraphs": ["原案例讲述，一位家境很好的女子，经常去市场买小动物，再将它们放归自然。", "但遇到吃小动物的人，她就很生气，会让手下打对方一顿，随后赔钱。原叙述说，她这样做是为了让自己消气。", "原答复描述了善心、责任心、执着、事业心以及对生活品位的追求，同时指出，遇事容易发火、性格急躁，是需要改善的方面。"]}];
let SEARCH=null;let searchPromise=null;

const hdr=document.querySelector('header');
const heroEl=document.querySelector('.hero');
let lastY=0;
const toTop=document.querySelector('#to-top');
function onScroll(){
  const y=window.scrollY;
  if(hdr){const oh=heroEl?(y<heroEl.offsetHeight-120):false;hdr.classList.toggle('over-hero',oh);hdr.classList.toggle('solid',!oh&&y>30)}
  if(hdr){ if(y>140&&y>lastY+4){hdr.classList.add('hidden');} else if(y<lastY-4||y<=140){hdr.classList.remove('hidden');} }
  lastY=y;
  if(toTop)toTop.hidden=y<600;
}
window.addEventListener('scroll',onScroll,{passive:true});onScroll();
if(toTop)toTop.onclick=()=>window.scrollTo({top:0,behavior:(matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth')});
const themeBtn=document.querySelector('#theme-toggle');
const MOON='<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';const SUN='<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4.2"/><path d="M12 2v2.6M12 19.4V22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M2 12h2.6M19.4 12H22M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/></svg>';const SEPIA='<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="10" r="4.2"/><path d="M4 17h16M7 20.5h10"/></svg>';const AUTO='<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor" stroke="none"/></svg>';const THEME_ORDER=['light','dark','sepia','system'];const _sysDark=(window.matchMedia?window.matchMedia('(prefers-color-scheme: dark)'):null);function _sysTheme(){return (_sysDark&&_sysDark.matches)?'dark':'light'}function savedTheme(){try{const v=localStorage.getItem('ghl_theme');return (v==='light'||v==='dark'||v==='sepia'||v==='system')?v:'system'}catch(e){return 'system'}}function curTheme(){return savedTheme()}function resolveTheme(t){return t==='system'?_sysTheme():t}function applyTheme(t){const c=document.documentElement.classList;const r=resolveTheme(t);c.remove('dark','sepia');if(r!=='light')c.add(r);try{localStorage.setItem('ghl_theme',t)}catch(e){}}function paintTheme(){if(themeBtn){const nx=THEME_ORDER[(THEME_ORDER.indexOf(savedTheme())+1)%4];themeBtn.innerHTML=nx==='dark'?MOON:(nx==='sepia'?SEPIA:(nx==='system'?AUTO:SUN));themeBtn.setAttribute('aria-label',nx==='dark'?'切换晚上模式':(nx==='sepia'?'切换米色模式':(nx==='system'?'切换跟随系统模式':'切换白天模式')))}}
if(themeBtn){applyTheme(savedTheme());if(_sysDark&&_sysDark.addEventListener){_sysDark.addEventListener('change',()=>{if(savedTheme()==='system')applyTheme('system')})}themeBtn.onclick=()=>{applyTheme(THEME_ORDER[(THEME_ORDER.indexOf(savedTheme())+1)%4]);paintTheme()};paintTheme()}
const dustBox=document.getElementById('dust');
if(dustBox){for(let i=0;i<16;i++){const s=document.createElement('span');const sz=3+Math.random()*6;s.style.width=sz+'px';s.style.height=sz+'px';s.style.left=(18+Math.random()*64)+'%';s.style.top=(12+Math.random()*62)+'%';s.style.animationDuration=(9+Math.random()*14)+'s';s.style.animationDelay=(-Math.random()*16)+'s';dustBox.appendChild(s)}}
const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}}),{threshold:0.12});
document.querySelectorAll('.reveal').forEach(el=>io.observe(el));
const dialog=document.querySelector('#reader');
function openCase(c){
  if(!c||!dialog)return;
  document.querySelector('#reader-title').textContent=c.title;
  const body=document.querySelector('#reader-body');
  body.replaceChildren(...c.paragraphs.map(t=>{const p=document.createElement('p');p.textContent=t;return p}));
  if(!dialog.open)dialog.showModal();
}
if(dialog){document.querySelector('#close').onclick=()=>dialog.close();dialog.addEventListener('close',()=>history.replaceState(null,'',location.pathname+location.search))}
function route(){const id=location.hash.slice(1);const c=cases.find(c=>c.id===id);if(c)openCase(c)}
window.addEventListener('hashchange',route);route();
document.querySelectorAll('[data-rot]').forEach(box=>{
  const title=box.querySelector('.rot-title'),intro=box.querySelector('.rot-intro'),wall=box.querySelector('.casewall'),open=box.querySelector('.rot-open');
  let idx=parseInt(box.dataset.start||'0',10)%cases.length;
  function paint(fade){
    const c=cases[idx];
    const apply=()=>{title.textContent='《'+c.title+'》';intro.textContent=c.intro;[...wall.children].forEach((b,i)=>b.classList.toggle('on',cases[i].id===c.id));title.classList.remove('out');intro.classList.remove('out')};
    if(fade){title.classList.add('out');intro.classList.add('out');setTimeout(apply,450)}else apply();
  }
  cases.forEach((c,i)=>{const b=document.createElement('button');b.type='button';b.textContent=c.title;b.onclick=()=>{idx=i;paint(true)};wall.appendChild(b)});
  if(open)open.onclick=()=>openCase(cases[idx]);
  box._next=()=>{idx=(idx+1)%cases.length;paint(true)};
  paint(false);
  setInterval(()=>{if(!document.hidden)box._next()},5200);
});
document.querySelectorAll('[data-shuffle]').forEach(a=>{a.addEventListener('click',ev=>{const sec=a.closest('section');const box=sec&&sec.querySelector('[data-rot]');if(box&&box._next){ev.preventDefault();box._next()}})});
function playInto(stage,vid,title){
  const f=document.createElement('iframe');f.src='https://www.youtube.com/embed/'+vid+'?autoplay=1&playsinline=1';f.title=title||'视频';f.allow='autoplay; encrypted-media; fullscreen; picture-in-picture';f.allowFullscreen=true;f.referrerPolicy='strict-origin-when-cross-origin';stage.replaceChildren(f);
}
document.querySelectorAll('.stage>button[data-video]').forEach(b=>{b.onclick=()=>playInto(b.parentElement,b.dataset.video,b.getAttribute('aria-label'))});
document.querySelectorAll('[data-replay]').forEach(a=>{a.addEventListener('click',ev=>{ev.preventDefault();location.reload()})});
const vibeStage=document.getElementById('vibe-stage'),vibeTitle=document.getElementById('vibe-title');
document.querySelectorAll('[data-vibe]').forEach(ch=>{
  ch.onclick=()=>{
    document.querySelectorAll('[data-vibe]').forEach(x=>x.classList.remove('on'));ch.classList.add('on');
    if(vibeTitle)vibeTitle.textContent='《'+ch.dataset.t+'》';
    const vo=document.getElementById('vibe-open');if(vo)vo.href='https://youtu.be/'+ch.dataset.vibe;
    if(vibeStage){const old=vibeStage.querySelector('button');if(old){old.dataset.video=ch.dataset.vibe;old.setAttribute('aria-label','播放：'+ch.dataset.t);const img=old.querySelector('img');if(img){img.removeAttribute('data-fb');img.src='https://i.ytimg.com/vi/'+ch.dataset.vibe+'/hqdefault.jpg'}}else{playInto(vibeStage,ch.dataset.vibe,ch.dataset.t)}}
  };
});
/* p75 加载瘦身（清单⑤）：reading_search.json 全站只取一次——搜索/续读/收藏/最近看过共用同一 Promise 与同一版本号，此前四个不同 ?v= 各抓一份 106KB。 */
var __ghlSearchPromise=null;
function __ghlSearchData(){if(!__ghlSearchPromise){__ghlSearchPromise=fetch('reading_search.json?v=20261225p101').then(function(r){if(!r.ok)throw new Error('http '+r.status);return r.json()}).catch(function(e){__ghlSearchPromise=null;throw e})}return __ghlSearchPromise}
const sForm=document.getElementById('search-form'),sInput=document.getElementById('search-input'),sBox=document.getElementById('search-results');
function ensureSearch(){if(SEARCH)return Promise.resolve(SEARCH);if(!searchPromise){searchPromise=__ghlSearchData().then(d=>{SEARCH=d;return d}).catch(()=>{SEARCH=[];return SEARCH})}return searchPromise}
function hlText(el,text,q){
  if(!q){el.textContent=text;return;}
  const low=text.toLowerCase();let i=0;
  for(;;){const j=low.indexOf(q,i);if(j<0)break;if(j>i)el.appendChild(document.createTextNode(text.slice(i,j)));const m=document.createElement('mark');m.textContent=text.slice(j,j+q.length);el.appendChild(m);i=j+q.length;}
  if(i<text.length)el.appendChild(document.createTextNode(text.slice(i)));
}
const BOARD_NAMES={1:'逆修觉者',2:'灵魂觉者',3:'法界天机',4:'道法自然'};
/* p47 搜索升级方案 A：断一断（破万法认知引擎）。只许点按钮才调 API，不随打字自动跑。
   库 pwf-engine.js 懒加载（点按钮才取），PWF.analyze 调已有 Cloudflare Worker，PWF.render 渲染 verdict 卡片。 */
let pwfPromise=null;
function loadPWF(){
  if(window.PWF)return Promise.resolve(window.PWF);
  if(!pwfPromise){pwfPromise=new Promise((res,rej)=>{const s=document.createElement('script');s.src='pwf-engine.js?v=20261126p52';s.onload=()=>res(window.PWF);s.onerror=()=>rej(new Error('load fail'));document.head.appendChild(s);}).catch(e=>{pwfPromise=null;throw e;});}
  return pwfPromise;
}
function appendAIRow(){
  const row=document.createElement('div');row.className='ai-row';
  const btn=document.createElement('button');btn.type='button';btn.className='ai-btn';btn.textContent='断一断';
  const hint=document.createElement('span');hint.className='ai-hint';hint.textContent='断一断这段话值不值得花时间：该学、能忽略、要警惕还是该扔掉';
  const priv=document.createElement('span');priv.className='ai-privacy';priv.textContent='点「断一断」会把输入的文字发给 AI 分析，请不要填写电话、姓名等私密信息。';
  row.append(btn,hint,priv);
  const out=document.createElement('div');out.className='ai-out';out.hidden=true;
  btn.onclick=()=>{
    const text=(sInput.value||'').trim();
    if(!text)return;
    btn.disabled=true;btn.textContent='正在断…';out.hidden=true;out.replaceChildren();
    loadPWF().then(()=>PWF.analyze(text)).then(r=>{
      if(!document.contains(out))return;
      out.hidden=false;PWF.render(out,r);
    }).catch(()=>{
      if(!document.contains(out))return;
      const d=document.createElement('div');d.className='ai-err';d.textContent='AI 分析引擎暂时不可用，请稍后再试。';
      out.replaceChildren(d);out.hidden=false;
    }).finally(()=>{btn.disabled=false;btn.textContent='断一断';});
  };
  sBox.append(row,out);
}
function doSearch(rec){
  if(!sBox)return;
  const raw=(sInput.value||'').trim();
  const q=raw.toLowerCase();
  if(!q){sBox.replaceChildren();return;}
  if(!SEARCH){ensureSearch().then(()=>{doSearch(rec)});return;}
  sBox.replaceChildren();
  const hits=SEARCH.filter(e=>(e.t+' '+e.x).toLowerCase().includes(q)).slice(0,8);
  if(!hits.length){
    const d=document.createElement('div');d.className='none';d.textContent='没找到「'+q+'」';sBox.appendChild(d);
    const POOL=['修行','因果','福报','轮回','孩子','菩萨','鬼','投胎','灵魂','事业','父母','健康','去世','财运','婚姻','天眼','超度','阴债','烧纸','风水','祖先','冤亲','改命','做梦'];
    const hit=w=>SEARCH.some(e=>(e.t+' '+e.x).toLowerCase().includes(w));
    const sim=[];for(const w of POOL){if(w===q)continue;let n=0;for(const ch of w){if(q.includes(ch))n++;}if(n>0&&hit(w))sim.push([n,w]);}
    sim.sort((a,b)=>b[0]-a[0]);
    const simW=sim.slice(0,4).map(x=>x[1]);
    const hot=[];for(const w of POOL){if(hot.length>=6)break;if(simW.indexOf(w)<0&&w!==q&&hit(w))hot.push(w);}
    for(const w of POOL){if(hot.length>=6)break;if(simW.indexOf(w)<0&&w!==q&&hot.indexOf(w)<0)hot.push(w);}
    const sg=document.createElement('div');sg.className='qsugg';
    const mk=(lab,ws)=>{if(!ws.length)return;const s=document.createElement('span');s.className='qsugg-lab';s.textContent=lab;sg.appendChild(s);ws.forEach(w=>{const b=document.createElement('button');b.type='button';b.textContent=w;b.onclick=()=>{sInput.value=w;doSearch(true);sInput.focus();hideSugg();};sg.appendChild(b);});};
    mk('相近的词，点一下就搜：',simW);
    mk('大家常搜：',hot);
    const lk=document.createElement('span');lk.className='qsugg-link';const a=document.createElement('a');a.href='all.html';a.textContent='去资料库用全文搜索 →';lk.appendChild(a);sg.appendChild(lk);
    sBox.appendChild(sg);appendAIRow();return;
  }
  if(rec&&hits.length)saveHist(raw);
  const addHit=e=>{const a=document.createElement('a');a.className='hit';a.href=e.p+'#'+e.id;const b=document.createElement('b');hlText(b,e.t,q);const s=document.createElement('span');hlText(s,(e.d?e.d+' · ':'')+e.x,q);a.append(b,s);sBox.appendChild(a)};
  if(!hits.some(e=>e.b)){hits.forEach(addHit);appendAIRow();return;}
  [1,2,3,4].forEach(bn=>{const g=hits.filter(e=>e.b===bn);if(!g.length)return;const h=document.createElement('div');h.className='hit-group-h';const nm=document.createElement('span');nm.textContent=BOARD_NAMES[bn];const ct=document.createElement('span');ct.className='hit-group-n';ct.textContent=g.length+' 篇';h.append(nm,ct);sBox.appendChild(h);g.forEach(addHit)});
  hits.filter(e=>!e.b).forEach(addHit);
  appendAIRow();
}
const HOTWORDS=['修行','因果','福报','轮回','孩子','菩萨','鬼','投胎','灵魂','事业','父母','去世','财运','婚姻','天眼','超度','阴债','烧纸','风水','祖先','冤亲','改命'];
const HIST_KEY='ghl_search_hist';
function loadHist(){try{const v=JSON.parse(localStorage.getItem(HIST_KEY)||'[]');return Array.isArray(v)?v.filter(x=>typeof x==='string'):[]}catch(e){return[]}}
function saveHist(term){term=(term||'').trim();if(!term||term.length>24)return;try{const h=loadHist().filter(x=>x!==term);h.unshift(term);localStorage.setItem(HIST_KEY,JSON.stringify(h.slice(0,8)))}catch(e){}}
function clearHist(){try{localStorage.removeItem(HIST_KEY)}catch(e){}}
const sPanel=document.getElementById('search-sugg');
let sgHi=-1;
let suggOpenedAt=0;
let userScrollAt=0;
function markUserScroll(){userScrollAt=Date.now();}
function suggList(){
  const q=(sInput.value||'').trim().toLowerCase();
  const hist=loadHist();
  const out=[];
  const push=w=>{if(w&&out.length<5&&out.indexOf(w)<0)out.push(w)};
  const hitW=w=>!SEARCH||!SEARCH.length||SEARCH.some(e=>(e.t+' '+e.x).toLowerCase().includes(w.toLowerCase()));
  if(!q){hist.forEach(push);for(const w of HOTWORDS){if(out.length>=5)break;if(hitW(w))push(w);}return out;}
  hist.filter(h=>h.toLowerCase().includes(q)).slice(0,2).forEach(push);
  for(const w of HOTWORDS){if(out.length>=5)break;if(w.toLowerCase().includes(q)&&hitW(w))push(w);}
  if(SEARCH){for(const e of SEARCH){if(out.length>=5)break;if(e.t.toLowerCase().includes(q))push(e.t);}}
  return out;
}
function renderSugg(){
  if(!sPanel||!sForm)return;
  const q=(sInput.value||'').trim();
  const list=suggList();
  sPanel.replaceChildren();
  sgHi=-1;
  if(!list.length){hideSugg();return;}
  const hist=loadHist();
  list.forEach(w=>{
    const b=document.createElement('button');b.type='button';b.className='sg-row';b.setAttribute('role','option');
    const t=document.createElement('span');t.className='sg-t';t.textContent=w;b.appendChild(t);
    if(hist.indexOf(w)>=0){const tag=document.createElement('span');tag.className='sg-tag';tag.textContent='历史';b.appendChild(tag);}
    b.addEventListener('click',()=>{sInput.value=w;hideSugg();doSearch(true);sInput.focus();});
    sPanel.appendChild(b);
  });
  if(!q&&hist.length){
    const c=document.createElement('button');c.type='button';c.className='sg-clear';c.textContent='清除搜索记录';
    c.addEventListener('click',()=>{clearHist();renderSugg();sInput.focus();});
    sPanel.appendChild(c);
  }
  sPanel.hidden=false;
  suggOpenedAt=Date.now();
  userScrollAt=0;
  sInput.setAttribute('aria-expanded','true');
}
function hideSugg(){if(!sPanel)return;sPanel.hidden=true;sgHi=-1;if(sInput)sInput.setAttribute('aria-expanded','false');}
function refreshSugg(){if(document.activeElement===sInput)renderSugg();}
if(sForm){
  sForm.addEventListener('submit',ev=>{ev.preventDefault();hideSugg();doSearch(true)});
  sInput.addEventListener('input',()=>{doSearch(false);refreshSugg()});
  sInput.addEventListener('focus',()=>{renderSugg();ensureSearch().then(()=>refreshSugg())});
  sInput.addEventListener('keydown',ev=>{
    if(!sPanel||sPanel.hidden)return;
    const rows=[...sPanel.querySelectorAll('.sg-row')];
    if(ev.key==='Escape'){ev.preventDefault();hideSugg();return;}
    if(ev.key==='ArrowDown'||ev.key==='ArrowUp'){ev.preventDefault();if(!rows.length)return;sgHi=ev.key==='ArrowDown'?(sgHi+1)%rows.length:(sgHi-1+rows.length)%rows.length;rows.forEach((r,i)=>r.classList.toggle('on',i===sgHi));return;}
    if(ev.key==='Enter'&&sgHi>=0&&rows[sgHi]){ev.preventDefault();rows[sgHi].click();}
  });
  sForm.addEventListener('focusout',ev=>{if(!sForm.contains(ev.relatedTarget))hideSugg();});
  if(sPanel)sPanel.addEventListener('mousedown',ev=>ev.preventDefault());
  document.addEventListener('click',ev=>{if(!ev.target.closest('#search-form'))hideSugg();});
  window.addEventListener('wheel',markUserScroll,{passive:true});
  window.addEventListener('touchmove',markUserScroll,{passive:true});
  window.addEventListener('keydown',ev=>{if(ev.target!==sInput&&['ArrowDown','ArrowUp','PageDown','PageUp','Home','End',' '].indexOf(ev.key)>=0)markUserScroll();});
  window.addEventListener('scroll',()=>{if(sPanel&&!sPanel.hidden&&Date.now()-suggOpenedAt>400&&userScrollAt&&Date.now()-userScrollAt<1500)hideSugg();},{passive:true});
}
document.querySelectorAll('[data-q]').forEach(b=>b.addEventListener('click',()=>{if(sInput){sInput.value=b.getAttribute('data-q');doSearch(true);sInput.focus();hideSugg()}}));
document.addEventListener('click',e=>{const c=e.target.closest?e.target.closest('.vchip[data-v]'):null;if(c){e.preventDefault();e.stopPropagation();location.href=c.getAttribute('data-v')}},true);
const pageSearch=document.querySelector('#search');
if(pageSearch&&!sInput){const rows=[...document.querySelectorAll('details.entry')];function filter(){let n=0;for(const r of rows){r.hidden=!r.textContent.toLowerCase().includes(pageSearch.value.trim().toLowerCase());if(!r.hidden)n++}const c=document.querySelector('#count');if(c)c.textContent=n+' 篇';const em=document.querySelector('#empty');if(em)em.hidden=n!==0}pageSearch.oninput=filter;filter()}
;(function(){var POOL=['修行','因果','福报','轮回','孩子','菩萨','鬼','投胎','灵魂','事业','父母','健康','去世','财运','婚姻','天眼','超度','阴债','烧纸','风水','祖先','冤亲','改命','做梦'];var wrap=document.querySelector('.qchips');if(!wrap)return;var btns=[].slice.call(wrap.querySelectorAll('button[data-q]'));if(!btns.length)return;function pick(){var p=POOL.slice();for(var i=p.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=p[i];p[i]=p[j];p[j]=t}return p.slice(0,btns.length)}function apply(w){btns.forEach(function(b,i){b.textContent=w[i];b.setAttribute('data-q',w[i])})}apply(pick());setInterval(function(){var inp=document.getElementById('search-input');if(inp&&inp.value.trim())return;wrap.classList.add('fading');setTimeout(function(){apply(pick());wrap.classList.remove('fading')},480)},12000)})();
var GHL_READMAP={"ghl-000001": 4, "ghl-000002": 3, "ghl-000003": 3, "ghl-000004": 1, "ghl-000005": 1, "ghl-000006": 3, "ghl-000007": 1, "ghl-000008": 1, "ghl-000009": 1, "ghl-000010": 3, "ghl-000011": 3, "ghl-000012": 3, "ghl-000013": 1, "ghl-000014": 4, "ghl-000015": 3, "ghl-000016": 2, "ghl-000017": 1, "ghl-000018": 1, "ghl-000019": 1, "ghl-000020": 1, "ghl-000021": 1, "ghl-000022": 1, "ghl-000023": 1, "ghl-000024": 4, "ghl-000025": 1, "ghl-000026": 4, "ghl-000027": 1, "ghl-000028": 1, "ghl-000029": 1, "ghl-000030": 1, "ghl-000031": 2, "ghl-000032": 1, "ghl-000033": 1, "ghl-000034": 1, "ghl-000035": 1, "ghl-000036": 1, "ghl-000037": 3, "ghl-000038": 3, "ghl-000039": 1, "ghl-000040": 3, "ghl-000041": 3, "ghl-000042": 3, "ghl-000043": 3, "ghl-000044": 1, "ghl-000045": 4, "ghl-000046": 4, "ghl-000047": 1, "ghl-000048": 3, "ghl-000049": 3, "ghl-000050": 2, "ghl-000051": 3, "ghl-000052": 3, "ghl-000053": 3, "ghl-000054": 3, "ghl-000055": 4, "ghl-000056": 1, "ghl-000057": 1, "ghl-000058": 1, "ghl-000059": 1, "ghl-000060": 1, "ghl-000061": 1, "ghl-000062": 4, "ghl-000063": 3, "ghl-000064": 1, "ghl-000065": 1, "ghl-000066": 1, "ghl-000067": 1, "ghl-000068": 3, "ghl-000069": 2, "ghl-000070": 2, "ghl-000071": 2, "ghl-000072": 2, "ghl-000073": 2, "ghl-000074": 2, "ghl-000075": 1, "ghl-000076": 4, "ghl-000077": 4, "ghl-000078": 4, "ghl-000079": 3, "ghl-000080": 1, "ghl-000081": 3, "ghl-000082": 3, "ghl-000083": 1, "ghl-000084": 2, "ghl-000085": 1, "ghl-000086": 3, "ghl-000087": 2, "ghl-000088": 2, "ghl-000089": 2, "ghl-000090": 3, "ghl-000091": 2, "ghl-000092": 3, "ghl-000093": 4, "ghl-000094": 3, "ghl-000095": 2, "ghl-000096": 3, "ghl-000097": 3, "ghl-000098": 2, "ghl-000099": 3, "ghl-000100": 1, "ghl-000101": 3, "ghl-000102": 4, "ghl-000103": 2, "ghl-000104": 4, "ghl-000105": 3, "ghl-000106": 2, "ghl-000107": 4, "ghl-000108": 1, "ghl-000109": 2, "ghl-000110": 1, "ghl-000111": 3, "ghl-000112": 1, "ghl-000113": 1, "ghl-000114": 3, "ghl-000115": 1, "ghl-000116": 3, "ghl-000117": 2, "ghl-000118": 3, "ghl-000119": 3, "ghl-000120": 3, "ghl-000121": 1, "ghl-000122": 1, "ghl-000123": 3, "ghl-000124": 3, "ghl-000125": 3, "ghl-000126": 1, "ghl-000127": 3, "ghl-000128": 3, "ghl-000129": 3, "ghl-000130": 3};
var GHL_BOARDTOTALS={"1": 49, "2": 20, "3": 45, "4": 15};

/* p37 全站已读进度可见化（p32 路线打勾的扩展，同键 ghl_read、同格式 JSON 数组）：
   点任一篇目链接（板块列表／合集／路线／搜索结果）即记已读；页眉角标＋首页进度块
   （总数＋四部计数／进度条）实时刷新；已读链接行内打勾（与内容线目录同语义）。 */
(function(){var read=[];try{read=JSON.parse(localStorage.getItem('ghl_read')||'[]')}catch(e){}read=read.filter(function(id){return GHL_READMAP.hasOwnProperty(id)});
function save(){try{localStorage.setItem('ghl_read',JSON.stringify(read))}catch(e){}}
function refresh(){
  var chip=document.getElementById('read-chip');
  if(chip)chip.textContent='已读 '+read.length+'/'+Object.keys(GHL_READMAP).length;
  var n=document.getElementById('readprog-n');
  if(n)n.textContent=read.length;
  document.querySelectorAll('.readprog-row').forEach(function(row){
    var bn=row.getAttribute('data-board');var tot=GHL_BOARDTOTALS[bn]||0;
    var c=0;read.forEach(function(id){if(String(GHL_READMAP[id])===bn)c++});
    var cnt=row.querySelector('.readprog-count');if(cnt)cnt.textContent=c+'/'+tot;
    var bar=row.querySelector('.readprog-bar i');if(bar)bar.style.width=(tot?Math.round(c/tot*100):0)+'%';
  });
  document.querySelectorAll('a[href*="#ghl-"]').forEach(function(a){
    var id=(a.getAttribute('href').split('#')[1]||'').split('?')[0];
    if(id&&read.indexOf(id)>-1)a.classList.add('done');
  });
}
window.__ghlRefreshProgress=refresh;
document.addEventListener('click',function(e){
  var a=e.target.closest?e.target.closest('a[href*="#ghl-"]'):null;
  if(!a)return;
  var id=(a.getAttribute('href').split('#')[1]||'').split('?')[0];
  if(!id||!/^ghl-[0-9]+$/.test(id)||!GHL_READMAP.hasOwnProperty(id))return;
  if(read.indexOf(id)<0){read.push(id);save();}
  try{localStorage.setItem('ghl_last',id)}catch(e){}
  a.classList.add('done');refresh();
});
window.addEventListener('storage',function(e){if(e.key==='ghl_read'){try{read=JSON.parse(e.newValue||'[]')}catch(err){read=[]}read=read.filter(function(id){return GHL_READMAP.hasOwnProperty(id)});refresh();}});
refresh();
})();

/* p61 首页「上次读到」续读条：ghl_last 优先，无则用 ghl_read 末条兜底旧记录；
   无有效记录保持隐藏、不取数。有记录才取 reading_search.json 查标题与所在页
   （不把 125 篇标题表塞进 reading.js 胀包）；点链接即跳该篇锚点并自动展开（既有深链行为）。 */
(function(){var sec=document.getElementById('resume');if(!sec)return;
var id=null;try{id=localStorage.getItem('ghl_last')}catch(e){}
if(!id||!GHL_READMAP.hasOwnProperty(id)){var read=[];try{read=JSON.parse(localStorage.getItem('ghl_read')||'[]')}catch(e){}
 id=null;for(var i=read.length-1;i>=0;i--){if(GHL_READMAP.hasOwnProperty(read[i])){id=read[i];break}}}
if(!id)return;
__ghlSearchData().then(function(d){
 var hit=null;for(var i=0;i<d.length;i++){if(d[i].id===id){hit=d[i];break}}
 if(!hit)return;
 var link=document.getElementById('resume-link'),ttl=document.getElementById('resume-title');
 if(!link||!ttl)return;
 link.setAttribute('href',hit.p+'#'+id);
 ttl.textContent=hit.t;
 sec.hidden=false;
}).catch(function(){});
})();

/* p63 首页「我的收藏」：ghl_fav 为收藏编号数组（内容页收藏钮写入）；
   无收藏保持隐藏、不取数。有收藏才取 reading_search.json 查标题与所在页。 */
(function(){var sec=document.getElementById('favs');if(!sec)return;
var fav=[];try{fav=JSON.parse(localStorage.getItem('ghl_fav')||'[]')}catch(e){}
fav=fav.filter(function(id){return GHL_READMAP.hasOwnProperty(id)});
if(!fav.length)return;
__ghlSearchData().then(function(d){
 var byId={};d.forEach(function(e){byId[e.id]=e});
 var list=document.getElementById('fav-list');if(!list)return;
 var n=0;
 fav.slice().reverse().forEach(function(id){var hit=byId[id];if(!hit)return;
  var a=document.createElement('a');a.setAttribute('href',hit.p+'#'+id);
  var tx=document.createElement('span');tx.className='tx';
  var t=document.createElement('span');t.textContent=hit.t;tx.appendChild(t);
  var dd=document.createElement('span');dd.className='d';dd.textContent=hit.d||'';
  a.appendChild(tx);a.appendChild(dd);list.appendChild(a);n++;});
 if(n)sec.hidden=false;
}).catch(function(){});
})();
var GHL_PAGES={"ghl-000001": "2026.html", "ghl-000002": "2026.html", "ghl-000003": "2026.html", "ghl-000004": "2026.html", "ghl-000005": "2026.html", "ghl-000006": "2026.html", "ghl-000007": "2026.html", "ghl-000008": "2026.html", "ghl-000009": "2026.html", "ghl-000010": "2026.html", "ghl-000011": "2026.html", "ghl-000012": "2026.html", "ghl-000013": "2026.html", "ghl-000014": "2026.html", "ghl-000015": "2026.html", "ghl-000016": "2026.html", "ghl-000017": "2026.html", "ghl-000018": "2026.html", "ghl-000019": "2026.html", "ghl-000020": "2026.html", "ghl-000021": "2026.html", "ghl-000022": "2026.html", "ghl-000023": "2026.html", "ghl-000024": "2026.html", "ghl-000025": "2026.html", "ghl-000026": "2026.html", "ghl-000027": "2026.html", "ghl-000028": "2026.html", "ghl-000029": "2026.html", "ghl-000030": "2026.html", "ghl-000031": "2026.html", "ghl-000032": "2026.html", "ghl-000033": "2026.html", "ghl-000034": "2026.html", "ghl-000035": "2026.html", "ghl-000036": "2025.html", "ghl-000037": "2025.html", "ghl-000038": "2025.html", "ghl-000039": "2025.html", "ghl-000040": "2024.html", "ghl-000041": "2024.html", "ghl-000042": "2024.html", "ghl-000043": "2024.html", "ghl-000044": "2024.html", "ghl-000045": "2024.html", "ghl-000046": "undated.html", "ghl-000047": "undated.html", "ghl-000048": "undated.html", "ghl-000049": "undated.html", "ghl-000050": "undated.html", "ghl-000051": "undated.html", "ghl-000052": "undated.html", "ghl-000053": "undated.html", "ghl-000054": "undated.html", "ghl-000055": "undated.html", "ghl-000056": "undated.html", "ghl-000057": "undated.html", "ghl-000058": "undated.html", "ghl-000059": "undated.html", "ghl-000060": "undated.html", "ghl-000061": "undated.html", "ghl-000062": "undated.html", "ghl-000063": "undated.html", "ghl-000064": "undated.html", "ghl-000065": "undated.html", "ghl-000066": "undated.html", "ghl-000067": "undated.html", "ghl-000068": "2026.html", "ghl-000069": "2026.html", "ghl-000070": "2025.html", "ghl-000071": "2025.html", "ghl-000072": "2024.html", "ghl-000073": "2026.html", "ghl-000074": "2025.html", "ghl-000075": "2024.html", "ghl-000076": "2024.html", "ghl-000077": "2025.html", "ghl-000078": "2024.html", "ghl-000079": "2024.html", "ghl-000080": "2026.html", "ghl-000081": "2024.html", "ghl-000082": "2024.html", "ghl-000083": "2025.html", "ghl-000084": "2024.html", "ghl-000085": "2024.html", "ghl-000086": "2026.html", "ghl-000087": "2026.html", "ghl-000088": "2026.html", "ghl-000089": "2026.html", "ghl-000090": "2026.html", "ghl-000091": "2026.html", "ghl-000092": "2024.html", "ghl-000093": "2024.html", "ghl-000094": "2024.html", "ghl-000095": "2024.html", "ghl-000096": "2025.html", "ghl-000097": "2025.html", "ghl-000098": "2024.html", "ghl-000099": "2024.html", "ghl-000100": "undated.html", "ghl-000101": "undated.html", "ghl-000102": "undated.html", "ghl-000103": "undated.html", "ghl-000104": "undated.html", "ghl-000105": "2026.html", "ghl-000106": "undated.html", "ghl-000107": "undated.html", "ghl-000108": "undated.html", "ghl-000109": "undated.html", "ghl-000110": "undated.html", "ghl-000111": "undated.html", "ghl-000112": "undated.html", "ghl-000113": "undated.html", "ghl-000114": "undated.html", "ghl-000115": "2026.html", "ghl-000116": "undated.html", "ghl-000117": "undated.html", "ghl-000118": "undated.html", "ghl-000119": "2025.html", "ghl-000120": "undated.html", "ghl-000121": "undated.html", "ghl-000122": "2026.html", "ghl-000123": "2026.html", "ghl-000124": "2026.html", "ghl-000125": "2026.html", "ghl-000126": "2026.html"};
/* p65 首页「随手翻一篇」：全库随机，有已读记录时优先未读，全部读完则全库随机；
   跳现有页面锚点（内容页深链自动展开），并记 ghl_read/ghl_last 与点链接同语义。 */
(function(){var link=document.getElementById('random-link');if(!link)return;
link.addEventListener('click',function(ev){ev.preventDefault();
 var pool=Object.keys(GHL_PAGES);if(!pool.length)return;
 var read=[];try{read=JSON.parse(localStorage.getItem('ghl_read')||'[]')}catch(e){}
 var unread=pool.filter(function(id){return read.indexOf(id)<0});
 var src=unread.length?unread:pool;
 var id=src[Math.floor(Math.random()*src.length)];
 if(read.indexOf(id)<0){read.push(id);try{localStorage.setItem('ghl_read',JSON.stringify(read))}catch(e){}}
 try{localStorage.setItem('ghl_last',id)}catch(e){}
 window.location.href=GHL_PAGES[id]+'#'+id;
});})();

/* p70 首页「最近看过」：ghl_read 末尾 5 篇（最近在前）；无记录保持隐藏、不取数。
   点站内篇目链接时把该篇移到 ghl_read 末尾并记 ghl_last，使顺序即最近顺序。 */
(function(){var sec=document.getElementById('recent');
document.addEventListener('click',function(e){
  var a=e.target.closest?e.target.closest('a[href*="#ghl-"]'):null;if(!a)return;
  var id=(a.getAttribute('href').split('#')[1]||'').split('?')[0];
  if(!id||!/^ghl-[0-9]+$/.test(id))return;
  try{var read=JSON.parse(localStorage.getItem('ghl_read')||'[]');
  read=read.filter(function(x){return x!==id});read.push(id);
  localStorage.setItem('ghl_read',JSON.stringify(read));
  localStorage.setItem('ghl_last',id);}catch(err){}
});
if(!sec)return;
var read=[];try{read=JSON.parse(localStorage.getItem('ghl_read')||'[]')}catch(e){}
var seen={},ids=[];
for(var i=read.length-1;i>=0&&ids.length<5;i--){var id=read[i];
  if(seen[id]||!(typeof GHL_PAGES!=='undefined'&&GHL_PAGES.hasOwnProperty(id)))continue;seen[id]=1;ids.push(id);}
if(!ids.length)return;
__ghlSearchData().then(function(d){
 var byId={};d.forEach(function(e){byId[e.id]=e});
 var list=document.getElementById('recent-list');if(!list)return;
 var n=0;
 ids.forEach(function(id){var hit=byId[id];if(!hit)return;
  var a=document.createElement('a');a.setAttribute('href',hit.p+'#'+id);
  var tx=document.createElement('span');tx.className='tx';
  var t=document.createElement('span');t.textContent=hit.t;tx.appendChild(t);
  var dd=document.createElement('span');dd.className='d';dd.textContent=hit.d||'';
  a.appendChild(tx);a.appendChild(dd);list.appendChild(a);n++;});
 if(n)sec.hidden=false;
}).catch(function(){});
})();
