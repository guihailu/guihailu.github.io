
// Load a platform player only after an explicit click; keep outbound fallbacks visible.
document.querySelectorAll('.video-play').forEach(function(button){
 button.addEventListener('click',function(){
  var id=button.getAttribute('data-video-id');
  if(!/^[A-Za-z0-9_-]{11}$/.test(id))return;
  var frame=document.createElement('iframe');
  frame.src='https://www.youtube.com/embed/'+id+'?autoplay=1&playsinline=1';
  frame.title=button.getAttribute('aria-label');
  frame.allow='autoplay; encrypted-media; picture-in-picture; fullscreen';
  frame.allowFullscreen=true;
  frame.referrerPolicy='strict-origin-when-cross-origin';
  button.parentElement.classList.add('is-playing');
  button.replaceWith(frame);
  frame.focus();
 });
});

// Play the full source in the same card, with an explicit return to the clip.
document.querySelectorAll('.source-video-play').forEach(function(link){
 link.addEventListener('click',function(event){
  var source=new URL(link.href), id=source.searchParams.get('v');
  if(!/^(www\.)?youtube\.com$/.test(source.hostname)||!/^[A-Za-z0-9_-]{11}$/.test(id))return;
  event.preventDefault();
  var stage=link.closest('.video-card').querySelector('.video-stage');
  var full=link.dataset.mode!=='full';
  var frame=document.createElement('iframe');
  frame.src='https://www.youtube.com/embed/'+(full?id:link.dataset.clipVideo)+'?autoplay=1&playsinline=1';
  frame.title=full?'完整视频':'视频片段';
  frame.allow='autoplay; encrypted-media; picture-in-picture; fullscreen';
  frame.allowFullscreen=true;
  frame.referrerPolicy='strict-origin-when-cross-origin';
  stage.replaceChildren(frame);
  stage.classList.add('is-playing');
  stage.style.aspectRatio=full?'16 / 9':'9 / 16';
  link.dataset.mode=full?'full':'clip';
  link.textContent=full?'返回片段':'观看完整视频';
  stage.scrollIntoView({block:'nearest'});
  frame.focus();
 });
});

/* 事件钩子（A/B/C）：未接分析服务时静默；接 GoatCounter/Umami/百度/51LA 后自动上报 */
window.ghlTrack=function(name,data){try{
  if(window.goatcounter&&window.goatcounter.count)window.goatcounter.count({path:name,title:name,event:true});
  if(window.umami&&window.umami.track)window.umami.track(name,data||{});
  if(window._hmt)window._hmt.push(['_trackEvent',name,'click',JSON.stringify(data||{})]);
}catch(e){}};
(function(){var p=document.getElementById('progress');function upd(){var h=document.documentElement;var d=h.scrollHeight-h.clientHeight;p.style.width=(d>0?(h.scrollTop/d)*100:0)+'%';}document.addEventListener('scroll',upd,{passive:true});upd();})();
(function(){var b=document.getElementById('toggle');if(!b)return;var MOON='<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';var SUN='<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4.2"/><path d="M12 2v2.6M12 19.4V22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M2 12h2.6M19.4 12H22M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/></svg>';var SEPIA='<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="10" r="4.2"/><path d="M4 17h16M7 20.5h10"/></svg>';var AUTO='<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor" stroke="none"/></svg>';var ORDER=['light','dark','sepia','system'];var _sd=(window.matchMedia?window.matchMedia('(prefers-color-scheme: dark)'):null);function _sys(){return (_sd&&_sd.matches)?'dark':'light'}function saved(){try{var v=localStorage.getItem('ghl_theme');return (v==='light'||v==='dark'||v==='sepia'||v==='system')?v:'system'}catch(e){return 'system'}}function cur(){return saved()}function resolve(t){return t==='system'?_sys():t}function apply(t){var c=document.documentElement.classList;var r=resolve(t);c.remove('dark','sepia');if(r!=='light')c.add(r);try{localStorage.setItem('ghl_theme',t)}catch(e){}}function sync(){var nx=ORDER[(ORDER.indexOf(saved())+1)%4];b.innerHTML=nx==='dark'?MOON:(nx==='sepia'?SEPIA:(nx==='system'?AUTO:SUN));b.setAttribute('aria-label',nx==='dark'?'切换晚上模式':(nx==='sepia'?'切换米色模式':(nx==='system'?'切换跟随系统模式':'切换白天模式')))}apply(saved());if(_sd&&_sd.addEventListener){_sd.addEventListener('change',function(){if(saved()==='system')apply('system')})}b.addEventListener('click',function(){apply(ORDER[(ORDER.indexOf(saved())+1)%4]);sync()});sync();})();
var GHL_READIDS=["ghl-000001", "ghl-000002", "ghl-000003", "ghl-000004", "ghl-000005", "ghl-000006", "ghl-000007", "ghl-000008", "ghl-000009", "ghl-000010", "ghl-000011", "ghl-000012", "ghl-000013", "ghl-000014", "ghl-000015", "ghl-000016", "ghl-000017", "ghl-000018", "ghl-000019", "ghl-000020", "ghl-000021", "ghl-000022", "ghl-000023", "ghl-000024", "ghl-000025", "ghl-000026", "ghl-000027", "ghl-000028", "ghl-000029", "ghl-000030", "ghl-000031", "ghl-000032", "ghl-000033", "ghl-000034", "ghl-000035", "ghl-000036", "ghl-000037", "ghl-000038", "ghl-000039", "ghl-000040", "ghl-000041", "ghl-000042", "ghl-000043", "ghl-000044", "ghl-000045", "ghl-000046", "ghl-000047", "ghl-000048", "ghl-000049", "ghl-000050", "ghl-000051", "ghl-000052", "ghl-000053", "ghl-000054", "ghl-000055", "ghl-000056", "ghl-000057", "ghl-000058", "ghl-000059", "ghl-000060", "ghl-000061", "ghl-000062", "ghl-000063", "ghl-000064", "ghl-000065", "ghl-000066", "ghl-000067", "ghl-000068", "ghl-000069", "ghl-000070", "ghl-000071", "ghl-000072", "ghl-000073", "ghl-000074", "ghl-000075", "ghl-000076", "ghl-000077", "ghl-000078", "ghl-000079", "ghl-000080", "ghl-000081", "ghl-000082", "ghl-000083", "ghl-000084", "ghl-000085", "ghl-000086", "ghl-000087", "ghl-000088", "ghl-000089", "ghl-000090", "ghl-000091", "ghl-000092", "ghl-000093", "ghl-000094", "ghl-000095", "ghl-000096", "ghl-000097", "ghl-000098", "ghl-000099", "ghl-000100", "ghl-000101", "ghl-000102", "ghl-000103", "ghl-000104", "ghl-000105", "ghl-000106", "ghl-000107", "ghl-000108", "ghl-000109", "ghl-000110", "ghl-000111", "ghl-000112", "ghl-000113", "ghl-000114", "ghl-000115", "ghl-000116", "ghl-000117", "ghl-000118", "ghl-000119", "ghl-000120", "ghl-000121", "ghl-000122", "ghl-000123", "ghl-000124", "ghl-000125", "ghl-000126", "ghl-000127", "ghl-000128", "ghl-000129", "ghl-000130"];
(function(){var LG=(window.__GHL_LEGACY__||{});var read=[];try{read=JSON.parse(localStorage.getItem('ghl_read')||'[]')}catch(e){}
/* 已读态一次性迁移（10-14）：旧 sec-NN → ghl；无法映射即丢弃（可接受损失） */
var mig=[],chg=false;for(var mi=0;mi<read.length;mi++){var mv=read[mi];var nv=/^ghl-[0-9]+$/.test(mv)?mv:(LG[mv]||null);if(nv){mig.push(nv);}if(nv!==mv){chg=true;}}
if(chg){read=mig;try{localStorage.setItem('ghl_read',JSON.stringify(read))}catch(e){}}
/* p37 全站已读进度：页眉角标显示已读总数（与阅读线同键 ghl_read；只计库内编号） */
function refreshProgress(){var c=document.getElementById('read-chip');if(!c)return;var n=0;read.forEach(function(id){if(GHL_READIDS.indexOf(id)>-1)n++});c.textContent='已读 '+n+'/'+GHL_READIDS.length;}
window.__ghlRefreshProgress=refreshProgress;
window.addEventListener('storage',function(e){if(e.key==='ghl_read'){try{read=JSON.parse(e.newValue||'[]')}catch(err){read=[]}refreshProgress();}});
refreshProgress();
document.addEventListener('click',function(){setTimeout(refreshProgress,0);});
var cur=null;
document.querySelectorAll('.toc a[href^="#ghl-"]').forEach(function(a){
  var id=a.getAttribute('href').slice(1);
  if(read.indexOf(id)>-1){a.classList.add('done')}
  a.addEventListener('click',function(){
    var d=document.getElementById(id);
    if(d){d.open=true;try{localStorage.setItem('ghl_last',id)}catch(e){}if(read.indexOf(id)<0){read.push(id);try{localStorage.setItem('ghl_read',JSON.stringify(read))}catch(e){}}}
    document.querySelectorAll('.toc a.here').forEach(function(x){x.classList.remove('here')});
    a.classList.add('here');a.classList.add('done');
    cur=id;
  });
});
/* p18 接着读：同页推荐点开即展开目标条目（与目录链接同行为）；跨页链接本页无目标、放行导航，由目标页加载时展开 */
document.querySelectorAll('.next-read a[href*="#ghl-"]').forEach(function(a){
  a.addEventListener('click',function(){
    var id=a.getAttribute('href').split('#')[1];
    var d=id&&document.getElementById(id);
    if(d){d.open=true;try{localStorage.setItem('ghl_last',id)}catch(e){}if(read.indexOf(id)<0){read.push(id);try{localStorage.setItem('ghl_read',JSON.stringify(read))}catch(e){}}}
  });
});
/* p32 入门先读：路线下一篇链点击即记目标已读（同键同格式；与接着读不同：跨页目标本页无 details 也照记，否则跨页步骤永不打勾）；同页目标同时展开；本篇已读则行内打勾 */
document.querySelectorAll('.route-next a[href*="#ghl-"]').forEach(function(a){
  a.addEventListener('click',function(){
    var id=a.getAttribute('href').split('#')[1];
    if(!id||!/^ghl-[0-9]+$/.test(id))return;
    try{localStorage.setItem('ghl_last',id)}catch(e){}
    if(read.indexOf(id)<0){read.push(id);try{localStorage.setItem('ghl_read',JSON.stringify(read))}catch(e){}}
    var d=document.getElementById(id);
    if(d){d.open=true;}
  });
});
document.querySelectorAll('.route-next').forEach(function(r){
  var e=r.closest?r.closest('.entry'):null;
  if(e&&e.id&&read.indexOf(e.id)>-1)r.classList.add('done');
});
/* p19 年份页月份定位：点月份跳到该月首篇并展开（与目录链接同行为；只定位，不记已读） */
document.querySelectorAll('.month-nav a[href^="#ghl-"]').forEach(function(a){
  a.addEventListener('click',function(){
    var d=document.getElementById(a.getAttribute('href').slice(1));
    if(d){d.open=true;}
  });
});
document.querySelectorAll('.entry summary').forEach(function(s){
  s.addEventListener('click',function(){var e=s.parentElement;if(e&&e.id){cur=e.id;try{localStorage.setItem('ghl_last',e.id)}catch(err){}window.ghlTrack('entry_open',{id:e.id});}});
});
function findCur(){var best=null;document.querySelectorAll('.entry').forEach(function(e){var r=e.getBoundingClientRect();if(r.top<=120){best=e;}});if(best){cur=best.id;var a=document.querySelector('.toc a[href="#'+cur+'"]');if(a&&!a.classList.contains('here')){document.querySelectorAll('.toc a.here').forEach(function(x){x.classList.remove('here')});a.classList.add('here');}}return cur;}
document.getElementById('toTop').addEventListener('click',function(){window.scrollTo({top:0,behavior:(matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth')});});
function curOpenArticle(){
  // 当前文章 = 已展开(details[open])且其标题已滚出视口上方的卡片；取距视口顶最近的一张
  var best=null;
  document.querySelectorAll('.entry[open]').forEach(function(e){
    var s=e.querySelector('summary');
    if(!s)return;
    var b=s.getBoundingClientRect().bottom;
    if(b<=0&&(!best||b>best.b)){best={id:e.id,b:b};}
  });
  return best?best.id:null;
}
function updateNav(){
  var btn=document.getElementById('toReading');
  if(!btn)return;
  if(curOpenArticle()){btn.classList.add('nav-on');}else{btn.classList.remove('nav-on');}
}
document.getElementById('toReading').addEventListener('click',function(){
  var id=curOpenArticle();
  if(id){var el=document.getElementById(id);if(el){var s=el.querySelector('summary');window.scrollTo({top:s.getBoundingClientRect().top+window.scrollY-16,behavior:(matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth')});return;}}
  window.scrollTo({top:0,behavior:(matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth')});
});
document.addEventListener('toggle',function(ev){if(ev.target&&ev.target.classList&&ev.target.classList.contains('entry')){updateNav();}},true);
var SCROLL_KEY='ghl_scroll_'+(window.__GHL_PAGE__||'index.html');
var saved=0;try{saved=parseInt(localStorage.getItem(SCROLL_KEY)||'0',10)}catch(e){}
if(saved>0&&!location.hash){window.scrollTo(0,saved)}
var t;document.addEventListener('scroll',function(){clearTimeout(t);t=setTimeout(function(){try{localStorage.setItem(SCROLL_KEY,String(window.scrollY))}catch(e){}},400);findCur();updateNav();},{passive:true});
})();
/* 跨页锚点（10-19 分页）：旧 #sec-NN / #ghl 若不在本页，按 id→page 表重定向（保留原 hash） */
(function(){var h=(location.hash||'').slice(1);if(!h)return;if(document.getElementById(h))return;var LG=(window.__GHL_LEGACY__||{});var t=/^sec-[0-9]+$/.test(h)?LG[h]:h;if(!t||!/^ghl-[0-9]+$/.test(t))return;var pg=(window.__GHL_IDPAGE__||{})[t];if(pg&&pg!==(window.__GHL_PAGE__||''))location.replace(pg+'#'+h);})();
/* 旧 #sec-NN / 新 #ghl 直链（10-14）：载入时展开命中条目（原生锚点负责滚动，这里补展开） */
(function(){var LG=(window.__GHL_LEGACY__||{});var h=(location.hash||'').slice(1);if(!h)return;var t=/^sec-[0-9]+$/.test(h)?LG[h]:h;if(!t)return;var base=t.replace(/-video$/,'');if(!/^ghl-[0-9]+$/.test(base))return;var d=document.getElementById(base);if(d){d.open=true;try{localStorage.setItem('ghl_last',base)}catch(e){}if(h!==base){var v=document.getElementById(h);if(v)setTimeout(function(){v.scrollIntoView({block:'center'})},80)}}})();
(function(){var d=document.querySelector('details.tocm');if(d){var wide=null;function sync(){var now=window.innerWidth>960;if(now!==wide){d.open=now;wide=now;}}sync();window.addEventListener('resize',sync);}})();
(function(){var p=document.querySelector('.intro p');if(p&&p.firstChild&&p.firstChild.nodeType===3){p.firstChild.textContent=p.firstChild.textContent.replace('💜 ','');}})();
/* ---- 全文检索 v2（10-17 施工窗 2）：简繁归一 + 多字段排序 + 问题入口引导 ---- */
(function(){var box=document.getElementById('q'),res=document.getElementById('qres');if(!box||!res)return;var idx=null;var p=null;var restP=null;var active=-1;
function fetchJson(u){return fetch(u).then(function(r){if(!r.ok)throw 0;return r.json();}).catch(function(){return null;});}
function shardForPage(){
 var pg=window.__GHL_PAGE__||'index.html';
 if(pg==='2025.html')return 'search_index_2025.json';
 if(pg==='2024.html')return 'search_index_2024.json';
 if(pg==='undated.html')return 'search_index_undated.json';
 return 'search_index_2026.json';
}
function mergeEntries(list){
 if(!idx)return;
 if(!idx._map)idx._map={};
 for(var i=0;i<list.length;i++){var e=list[i];if(!e||!e.id||idx._map[e.id])continue;idx._map[e.id]=1;idx.entries.push(e);}
 idx.count=idx.entries.length;
}
function getIdx(){
 if(p)return p;
 if(window.__GHL_INDEX__){p=Promise.resolve(window.__GHL_INDEX__);return p;}
 var ss=window.__GHL_SHARDS__||[];
 var cur=shardForPage();
 var order=[cur];
 for(var i=0;i<ss.length;i++){if(ss[i]!==cur)order.push(ss[i]);}
 p=Promise.all([fetchJson('search_shared.json'),fetchJson(cur)]).then(function(a){
  var sh=a[0]||{};
  idx={generated:sh.generated||'',count:0,guide:sh.guide||[],t2s:sh.t2s||'',entries:[],_map:{},_rest:order.slice(1)};
  if(a[1]&&a[1].entries)mergeEntries(a[1].entries);
  if(!idx.entries.length&&order.length)throw 0;
  return idx;
 }).catch(function(){return {entries:[],count:0,err:1};});
 return p;
}
function loadRest(){
 if(restP)return restP;
 if(!idx||!idx._rest||!idx._rest.length)return Promise.resolve(idx);
 restP=Promise.all(idx._rest.map(fetchJson)).then(function(list){
  for(var i=0;i<list.length;i++){if(list[i]&&list[i].entries)mergeEntries(list[i].entries);}
  idx._rest=[];
  return idx;
 });
 return restP;
}
function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}
var _t2s=null;
function norm(s){if(!_t2s){_t2s={};var pr=(idx&&idx.t2s)||'';for(var i=0;i<pr.length;i+=2)_t2s[pr[i]]=pr[i+1];}var o='';for(var j=0;j<s.length;j++){o+=(_t2s[s[j]]||s[j]);}return o;}
function cnt(h,n){var c=0,i=0;if(!n)return 0;for(;;){i=h.indexOf(n,i);if(i<0)return c;c++;i+=n.length;}}
function has4(a,b){if(a.length<4||b.length<4)return false;for(var i=0;i+4<=a.length;i++){if(b.indexOf(a.slice(i,i+4))>-1)return true;}return false;}
function thit(qs,s){if(!s||s.length<2||qs.length<2)return false;if(s.indexOf(qs)>-1)return true;if(qs.indexOf(s)>-1)return true;return has4(qs,s);}
function hl(orig,nq,lw){var i=nq.indexOf(lw);if(i<0)return esc(orig);return esc(orig.slice(0,i))+'<mark>'+esc(orig.slice(i,i+lw.length))+'</mark>'+esc(orig.slice(i+lw.length));}
function snipH(orig,nq,lw){var i=nq.indexOf(lw);var s=i<0?0:Math.max(0,i-15);var e0=Math.min(orig.length,s+60);var frag;if(i>=0&&i<e0){var i2=i-s;var mEnd=Math.min(i2+lw.length,e0-s);frag=esc(orig.slice(s,s+i2))+'<mark>'+esc(orig.slice(s+i2,s+mEnd))+'</mark>'+esc(orig.slice(s+mEnd,e0));}else{frag=esc(orig.slice(s,e0));}return (s>0?'…':'')+frag+(e0<orig.length?'…':'');}
function prep(){if(!idx)return;var es=idx.entries||[];for(var i=0;i<es.length;i++){var e=es[i];if(e._warmed)continue;var bt=String(e.title||''),bx=String(e.text||'');
if(e.titleN)bt=e.titleN;else if(e.titleP){var at=bt.split('');for(var p=0;p<e.titleP.length;p++){at[e.titleP[p][0]]=e.titleP[p][1];}bt=at.join('');}
if(e.textN)bx=e.textN;else if(e.textP){var ax=bx.split('');for(var q=0;q<e.textP.length;q++){ax[e.textP[q][0]]=e.textP[q][1];}bx=ax.join('');}
e._tl=bt.toLowerCase();e._xl=bx.toLowerCase();e._warmed=1;}}
function renderNow(q,pending){
 active=-1;
 if(idx&&idx.err){res.innerHTML='<div class="qnone">检索数据加载失败，刷新页面重试</div>';res.classList.add('on');box.setAttribute('aria-expanded','true');return;}
 prep();var es=(idx&&idx.entries)||[];var qs=norm(q).toLowerCase();if(!qs)return;
 var i,k,out=[],byId={};
 for(i=0;i<es.length;i++){var e=es[i];byId[e.id]=e;e._s=0;e._bg=null;
  if(e._tl.indexOf(qs)>-1)e._s+=120;
  var c=cnt(e._xl,qs);if(c)e._s+=Math.min(c,12)*4;
  if(e.aliases){for(k=0;k<e.aliases.length;k++){if(thit(qs,String(e.aliases[k]).toLowerCase()))e._s+=180;}}
 }
 var gh=(idx&&idx.guide)||[];
 for(i=0;i<gh.length;i++){var g=gh[i],hitg=false;
  for(k=0;k<g.questions.length;k++){if(thit(qs,norm(g.questions[k]).toLowerCase())){hitg=true;break;}}
  if(hitg){for(k=0;k<g.reads.length;k++){var re=byId[g.reads[k].id];if(re)re._s+=(k===0?90:45);}}
 }
 var soft=false;
 for(i=0;i<es.length;i++){if(es[i]._s>0){es[i]._i=i;out.push(es[i]);}}
 if(!out.length&&qs.length>=3){
  var bgs=[],seen={};
  for(i=0;i+2<=qs.length;i++){var bg=qs.slice(i,i+2);if(!/^[一-鿿]{2}$/.test(bg))continue;if(!seen[bg]){seen[bg]=1;bgs.push(bg);}}
  if(bgs.length>=2){for(i=0;i<es.length;i++){var e2=es[i],hn=0,sc=0,bb=null,bc=0;
    for(k=0;k<bgs.length;k++){var c4=cnt(e2._tl,bgs[k])*3+cnt(e2._xl,bgs[k]);if(c4>0){hn++;sc+=Math.min(c4,6);if(c4>bc){bc=c4;bb=bgs[k];}}}
    if(hn>=2){e2._s=sc;e2._bg=bb;e2._i=i;out.push(e2);soft=true;}}}
 }
 if(!out.length){
  if(pending){res.innerHTML='<div class="qnone">正在加载全部年份…</div>';res.classList.add('on');box.setAttribute('aria-expanded','true');return;}
  var gg=(function(){
   var HOTW=['修行','因果','福报','轮回','孩子','菩萨','鬼','投胎','灵魂','事业','父母','健康','去世','财运','婚姻','天眼','超度','阴债','烧纸','风水','祖先','冤亲','改命','做梦'];
   function hit(w){for(var i=0;i<es.length;i++){var e=es[i];if(e._tl.indexOf(w)>-1)return true;if(cnt(e._xl,w)>0)return true;}return false;}
   var sim=[],i,j,n;
   for(i=0;i<HOTW.length;i++){var w=HOTW[i];if(w===qs)continue;n=0;for(j=0;j<w.length;j++){if(qs.indexOf(w[j])>-1)n++;}if(n>0&&hit(w))sim.push([n,w]);}
   sim.sort(function(a,b){return b[0]-a[0];});
   var simW=sim.slice(0,4).map(function(x){return x[1];});
   var hot=[];for(i=0;i<HOTW.length&&hot.length<6;i++){if(simW.indexOf(HOTW[i])<0&&HOTW[i]!==qs&&hit(HOTW[i]))hot.push(HOTW[i]);}
   for(i=0;i<HOTW.length&&hot.length<6;i++){if(simW.indexOf(HOTW[i])<0&&HOTW[i]!==qs&&hot.indexOf(HOTW[i])<0)hot.push(HOTW[i]);}
   function chips(ws){return ws.map(function(w){return '<button type="button" class="qchip" data-q="'+w+'">'+w+'</button>';}).join('');}
   var h='';
   if(simW.length)h+='<span class="qsugg-lab">相近的词，点一下就搜：</span>'+chips(simW);
   if(hot.length)h+='<span class="qsugg-lab">大家常搜：</span>'+chips(hot);
   h+='<span class="qsugg-link">不知道搜什么？<a href="topics.html">按问题找 →</a></span>';
   return '<div class="qsugg">'+h+'</div>';
  })();
  var fb='<div class="qfeedback"><a href="feedback.html?type=search&q='+encodeURIComponent(q)+'">没找到？告诉我们你想找什么</a></div>';
  window.ghlTrack('search_zero',{q:q});
  res.innerHTML='<div class="qnone">没有找到与「'+esc(q)+'」相关的内容</div>'+gg+fb;res.classList.add('on');box.setAttribute('aria-expanded','true');return;
 }
 out.sort(function(a,b){return (b._s-a._s)||(a._i-b._i);});
 var h='';
 if(pending)h+='<div class="qnote">正在加载全部年份…</div>';
 if(soft)h+='<div class="qnote">没有与「'+esc(q)+'」完全匹配的内容，以下按关键词近似检索：</div>';
 h+='<div class="qcount">'+out.length+' 条结果'+(soft?'（近似）':'')+'</div>';
 for(i=0;i<out.length;i++){var e3=out[i];var lw=(soft&&e3._bg)?e3._bg:qs;
  h+='<div class="qitem" role="option" tabindex="-1" aria-selected="false" data-id="'+e3.id+'" data-page="'+esc(e3.page||'')+'"><div class="qhead"><span class="qt">'+hl(String(e3.title||''),e3._tl,lw)+'</span><span class="qd">'+esc(e3.date||'')+'</span></div><div class="qs">'+snipH(String(e3.text||''),e3._xl,lw)+'</div></div>';
 }
 res.innerHTML=h;res.classList.add('on');box.setAttribute('aria-expanded','true');
}
function render(q){q=q.trim();if(!q){res.classList.remove('on');res.innerHTML='';box.setAttribute('aria-expanded','false');return;}
 var myq=q;
 getIdx().then(function(j){if(j)idx=j;
  if(idx&&idx.err){renderNow(myq,false);return;}
  var pending=!!(idx&&idx._rest&&idx._rest.length);
  renderNow(myq,pending);
  if(pending){loadRest().then(function(){if(box.value.trim()===myq)renderNow(myq,false);});}
 });
}
box.addEventListener('input',function(){render(box.value)});
box.addEventListener('focus',function(){if(box.value.trim())render(box.value)});
box.addEventListener('keydown',function(e){
 var a=[].slice.call(res.querySelectorAll('.qitem'));
 if(e.key==='ArrowDown'){if(!a.length)return;e.preventDefault();active=active+1>=a.length?0:active+1;}
 else if(e.key==='ArrowUp'){if(!a.length)return;e.preventDefault();active=active-1<0?a.length-1:active-1;}
 else if(e.key==='Enter'){if(active>=0&&a[active]){e.preventDefault();a[active].click();}return;}
 else if(e.key==='Escape'){res.classList.remove('on');box.setAttribute('aria-expanded','false');active=-1;return;}
 else{return;}
 a.forEach(function(el,i){el.classList.toggle('active',i===active);el.setAttribute('aria-selected',i===active?'true':'false');});
 if(a[active])a[active].scrollIntoView({block:'nearest'});
});
res.addEventListener('click',function(ev){var n=ev.target;
while(n&&n!==res&&!(n.classList&&(n.classList.contains('qitem')||n.classList.contains('qgr'))))n=n.parentNode;
if(!n||n===res)return;
if(n.classList.contains('qgr')){res.classList.remove('on');box.setAttribute('aria-expanded','false');var ft=document.getElementById('firsttime');if(ft){ft.scrollIntoView({behavior:(matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'),block:'start'});}else{location.href='index.html#firsttime';}return;}
var id=n.getAttribute('data-id');var pg=n.getAttribute('data-page')||'';res.classList.remove('on');box.setAttribute('aria-expanded','false');var el=document.getElementById(id);
if(!el&&pg&&pg!==(window.__GHL_PAGE__||'')){location.href=pg+'#'+id;return;}
var a=document.querySelector('.toc a[href="#'+id+'"]');if(a)a.click();if(el){setTimeout(function(){el.scrollIntoView({behavior:(matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'),block:'start'});},60);}});
document.addEventListener('click',function(ev){var n=ev.target;while(n){if(n.classList&&n.classList.contains('searchbar'))return;n=n.parentNode;}res.classList.remove('on');box.setAttribute('aria-expanded','false');});
document.querySelectorAll('.ft-chip').forEach(function(b){b.addEventListener('click',function(){box.value=b.getAttribute('data-q');render(box.value);box.scrollIntoView({behavior:(matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'),block:'center'});try{box.focus({preventScroll:true})}catch(e){}});});
})();
/* 「第一次来」区文章链接（10-17 施工窗 2）：点击时展开对应条目（原生锚点负责滚动） */
(function(){document.querySelectorAll('.firsttime a[href^="#ghl-"]').forEach(function(a){a.addEventListener('click',function(){var d=document.getElementById(a.getAttribute('href').slice(1));if(d)d.open=true;});});})();
/* 10-22 P0：移动端浮动按钮滚动后才出现，避免遮挡卡片摘要 */
(function(){var ns=document.querySelector('.navstack');if(!ns)return;function v(){ns.classList.toggle('show',window.scrollY>600);}window.addEventListener('scroll',v,{passive:true});v();})();

(()=>{
const area=document.querySelector('.story-carousel');if(!area)return;
const slides=Array.from(area.children),toggle=document.querySelector('#story-toggle'),next=document.querySelector('#story-next'),position=document.querySelector('#story-position');
for(let i=slides.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[slides[i],slides[j]]=[slides[j],slides[i]];}
let index=0,paused=matchMedia('(prefers-reduced-motion: reduce)').matches;
try{const previous=sessionStorage.getItem('ghl-last-story');if(slides.length>1&&slides[0].querySelector('h3 a').href===previous){slides.push(slides.shift());}}catch(e){}
slides.forEach(s=>area.append(s));
function show(){slides.forEach((s,i)=>{s.hidden=i!==index;});position.textContent=(index+1)+' / '+slides.length;try{sessionStorage.setItem('ghl-last-story',slides[index].querySelector('h3 a').href);}catch(e){}}
function update(){toggle.textContent=paused?'自动轮换':'暂停轮换';toggle.setAttribute('aria-pressed',String(paused));}
next.addEventListener('click',()=>{index=(index+1)%slides.length;show();});toggle.addEventListener('click',()=>{paused=!paused;update();});
setInterval(()=>{if(!paused&&!document.hidden&&!area.matches(':hover')&&!area.contains(document.activeElement)){index=(index+1)%slides.length;show();}},9000);
show();update();
})();

document.querySelectorAll('.intro-toggle').forEach(button=>{
 const intro=button.previousElementSibling;
 function measure(){button.hidden=!intro.classList.contains('is-expanded')&&intro.scrollHeight<=intro.clientHeight+1;}
 button.addEventListener('click',()=>{const expanded=intro.classList.toggle('is-expanded');button.setAttribute('aria-expanded',String(expanded));button.textContent=expanded?'收起':'展开全文';measure();});
 new ResizeObserver(measure).observe(intro);measure();
});

(function(){var b=document.getElementById('fsbtn');if(!b)return;var order=['','l','xl'];function cur(){var c=document.documentElement.classList;return c.contains('fs-xl')?'xl':(c.contains('fs-l')?'l':'');}b.addEventListener('click',function(){var n=order[(order.indexOf(cur())+1)%order.length];document.documentElement.classList.remove('fs-l','fs-xl');if(n)document.documentElement.classList.add('fs-'+n);try{localStorage.setItem('ghl_fs',n)}catch(e){}});})();

(function(){var g=document.querySelector('.fsgrp');if(!g)return;var btns=[].slice.call(g.querySelectorAll('[data-fs]'));function apply(n,save){var c=document.documentElement.classList;c.remove('fs-s','fs-l','fs-xl');if(n)c.add('fs-'+n);btns.forEach(function(b){b.setAttribute('aria-pressed',String(b.getAttribute('data-fs')===n))});if(save){try{localStorage.setItem('ghl_fs',n)}catch(e){}}}var cur='';var cl=document.documentElement.classList;if(cl.contains('fs-s'))cur='s';else if(cl.contains('fs-l')||cl.contains('fs-xl'))cur='l';apply(cur,false);btns.forEach(function(b){b.addEventListener('click',function(){apply(b.getAttribute('data-fs'),true)})});})();

(function(){var b=document.getElementById('printbtn');if(b)b.addEventListener('click',function(){window.print()});})();

(function(){var b=document.getElementById('lhbtn');if(!b)return;function sync(){b.setAttribute('aria-pressed',String(document.documentElement.classList.contains('lh-loose')))}b.addEventListener('click',function(){var on=document.documentElement.classList.toggle('lh-loose');try{localStorage.setItem('ghl_lh',on?'loose':'')}catch(e){}sync()});sync();})();
(function(){if(!document.querySelector('.entry-body'))return;var bar=document.createElement('div');bar.id='ghl-progress';bar.setAttribute('aria-hidden','true');document.body.appendChild(bar);function upd(){var h=document.documentElement;var max=h.scrollHeight-h.clientHeight;bar.style.width=(max>0?Math.min(100,Math.max(0,window.scrollY/max*100)):0)+'%'}document.addEventListener('scroll',upd,{passive:true});window.addEventListener('resize',upd);upd();})();
(function(){document.addEventListener('click',function(e){var img=e.target.closest?e.target.closest('.entry-body img'):null;if(!img)return;var ov=document.createElement('div');ov.className='ghl-lightbox';ov.setAttribute('role','dialog');ov.setAttribute('aria-label','大图');var big=document.createElement('img');big.src=img.currentSrc||img.src;big.alt=img.alt||'';ov.appendChild(big);document.body.appendChild(ov);function close(){ov.remove();document.removeEventListener('keydown',onKey)}function onKey(ev){if(ev.key==='Escape')close()}ov.addEventListener('click',close);document.addEventListener('keydown',onKey);});})();

window.__GHL_GLOSSARY__={"修行": "日常过日子里改自己、面对真实，不是躲起来空谈。站内说，修行不能脱离对真实世界的了解；连最起码的品德都没有，再谈修行都是空谈。", "天道": "天上运行的那套道理和法则，跟人间的道理不一样。人常把自己揣测的人间道理当成天道法则，一代一代传下去，就会越传越歪。", "因果": "以前做的事，会在后面结出对应的结果，像一张网一样连着，谁也绕不开。站内说，生死不是两端而是闭环，因果就是那张网。", "轮回": "人去世后，灵魂不是就没了，而是要再走一轮：过一道有时限的门，重新投胎做人。同一类日子过久了，还会在里面打转，站内叫它轮回惯性。", "福报": "人以前攒下的福分，体现在日子顺不顺、条件好不好上；福报厚的人顺顺利利、波折少。但认知配不上福报，错误也会拖得更久。", "前世": "这一世之前的某一世。比如一篇里说，一个孩子的病，牵出一段前世的事；前世做过的事，会连到今生来。", "法界": "看不见的那一界；那一边也有自己的规矩和账本。不过站内也提醒，不是所有的头疼、失眠、情绪低落，都是法界攻击。", "功德": "日常行善、帮人一点点攒下的好，会记下来。站内还讨论过，它能不能转送给别人。", "投胎": "人去世后，灵魂重新进一个新身体、再做一世人。站内说，这要过一道门，还要付成本；走错了，会投错地方。", "仙家": "另一界的同行者，常被问到怎么跟它沟通、怎么感恩。站内说，仙家是同行者，不是工具。"};

(function(){
var G=window.__GHL_GLOSSARY__||{};
if(!Object.keys(G).length)return;
var card=null,cur=null,openedAt=0;
function close(){if(card)card.hidden=true;if(cur){cur.setAttribute('aria-expanded','false');cur=null;}}
function open(btn){
var t=btn.getAttribute('data-term');
if(!t||!G[t])return;
if(!card){
card=document.createElement('div');
card.id='gcard';card.className='gcard';card.setAttribute('role','dialog');card.hidden=true;
card.innerHTML='<div class="gcard-t"><span class="gcard-term"></span><button type="button" class="gcard-x" aria-label="关闭释义">×</button></div><p class="gcard-d"></p>';
document.body.appendChild(card);
card.querySelector('.gcard-x').addEventListener('click',function(e){e.stopPropagation();close();});
card.addEventListener('click',function(e){e.stopPropagation();});
}
if(cur===btn&&!card.hidden){close();return;}
if(cur)cur.setAttribute('aria-expanded','false');
cur=btn;btn.setAttribute('aria-expanded','true');
card.querySelector('.gcard-term').textContent=t;
card.querySelector('.gcard-d').textContent=G[t];
card.hidden=false;
openedAt=Date.now();
var r=btn.getBoundingClientRect();
var cw=card.offsetWidth,ch=card.offsetHeight;
var vw=window.innerWidth,vh=window.innerHeight;
var left=Math.max(8,Math.min(r.left,vw-cw-8));
var top=(r.bottom+8+ch<=vh)?r.bottom+8:Math.max(8,r.top-ch-8);
card.style.left=left+'px';card.style.top=top+'px';
}
document.addEventListener('click',function(e){
var b=e.target&&e.target.closest?e.target.closest('.gterm'):null;
if(b){open(b);return;}
if(card&&!card.hidden)close();
});
document.addEventListener('keydown',function(e){
if(e.key==='Escape'){close();return;}
var b=e.target&&e.target.closest?e.target.closest('.gterm'):null;
if(b&&(e.key==='Enter'||e.key===' ')){e.preventDefault();open(b);}
});
window.addEventListener('scroll',function(){if(card&&!card.hidden&&Date.now()-openedAt>500)close();},true);
window.addEventListener('resize',function(){if(card&&!card.hidden)close();});
})();

(function(){document.addEventListener('click',function(e){var b=e.target.closest?e.target.closest('[data-ev]'):null;if(b){var f=document.createElement('iframe');f.src='https://www.youtube.com/embed/'+b.getAttribute('data-ev')+'?autoplay=1&playsinline=1';f.title='视频';f.allow='autoplay; encrypted-media; fullscreen; picture-in-picture';f.allowFullscreen=true;f.referrerPolicy='strict-origin-when-cross-origin';b.replaceWith(f);return}var c=e.target.closest?e.target.closest('.qchip'):null;if(c){var q=document.getElementById('q');if(q){q.value=c.getAttribute('data-q');q.dispatchEvent(new Event('input',{bubbles:true}));q.focus()}}});})();

(function(){document.addEventListener('click',function(e){var b=e.target.closest?e.target.closest('[data-share]'):null;if(!b)return;var d=b.closest('details.entry');var sid=d?d.id:'';var url=location.href.split('#')[0]+(sid?'#'+sid:'');var title=b.getAttribute('data-title')||document.title;var done=function(){var t=b.textContent;b.textContent='已复制';setTimeout(function(){b.textContent=t;},1500);};if(navigator.share){navigator.share({title:title,text:title,url:url}).catch(function(){});return;}function fb(){try{var ta=document.createElement('textarea');ta.value=url;ta.style.position='fixed';ta.style.opacity='0';document.body.appendChild(ta);ta.select();document.execCommand('copy');ta.remove();done();}catch(err){}}if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(url).then(done,fb);}else{fb();}});})();

(function(){var POOL=['修行','因果','福报','轮回','孩子','菩萨','鬼','投胎','灵魂','事业','父母','健康','去世','财运','婚姻','天眼','超度','阴债','烧纸','风水','祖先','冤亲','改命','做梦'];var chips=[].slice.call(document.querySelectorAll('.search-hint .qchip'));if(!chips.length)return;function pick(){var p=POOL.slice();for(var i=p.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=p[i];p[i]=p[j];p[j]=t}return p}function apply(){var w=pick();chips.forEach(function(c,i){var v=w[i%w.length];c.textContent=v;c.setAttribute('data-q',v);c.style.opacity=''})}apply();setInterval(function(){var q=document.getElementById('q');if(q&&q.value.trim())return;chips.forEach(function(c){c.style.opacity='0'});setTimeout(apply,480)},12000)})();

(function(){
document.querySelectorAll('.tts-player').forEach(function(root){
var audio=root.querySelector('audio');
var playBtn=root.querySelector('.tts-play');
var progress=root.querySelector('.tts-progress');
var trackwrap=root.querySelector('.tts-trackwrap');
var fill=root.querySelector('.tts-fill');
var thumb=root.querySelector('.tts-thumb');
var curEl=root.querySelector('.tts-cur');
var durEl=root.querySelector('.tts-dur');
var voiceBtns=root.querySelectorAll('.tts-voice-btn');
var voiceBox=root.querySelector('.tts-voice');
var speedBtns=root.querySelectorAll('.tts-speed');
var nowVoice=root.querySelector('.tts-now-voice');
var nowRate=root.querySelector('.tts-now-rate');
var sources={female:root.getAttribute('data-female'),male:root.getAttribute('data-male')};
var labels={female:'女声',male:'男声'};
var rate=1.25;
audio.playbackRate=rate;
function fmt(s){if(!isFinite(s))return '--:--';s=Math.max(0,Math.floor(s));var m=Math.floor(s/60),r=s%60;return m+':'+(r<10?'0':'')+r;}
function render(){
durEl.textContent=fmt(audio.duration);
var ratio=(isFinite(audio.duration)&&audio.duration>0)?(audio.currentTime/audio.duration):0;
fill.style.width=(ratio*100)+'%';
thumb.style.left=(ratio*100)+'%';
curEl.textContent=fmt(audio.currentTime);
progress.setAttribute('aria-valuenow',Math.round(ratio*100));
}
var wantPlay=false,retries=0,lastFail=0;
function setState(){root.classList.toggle('is-playing',!audio.paused&&!audio.ended);playBtn.setAttribute('aria-label',audio.paused?'播放':'暂停');}
function onFail(){if(!wantPlay)return;var now=Date.now();if(now-lastFail<800)return;lastFail=now;
if(retries<2){retries++;var s=sources[voiceBox.getAttribute('data-active')||'female']||audio.getAttribute('src');
audio.src=s+(s.indexOf('?')>-1?'&':'?')+'r='+retries;audio.playbackRate=rate;audio.load();
setTimeout(function(){if(wantPlay){var p=audio.play();if(p&&p.catch)p.catch(onFail);}},600);}
else{wantPlay=false;root.classList.remove('is-loading','is-playing');root.classList.add('is-error');setState();}}
function tryPlay(){wantPlay=true;root.classList.remove('is-error');root.classList.add('is-loading');
var p;try{p=audio.play();}catch(e){onFail();return;}if(p&&p.catch)p.catch(onFail);}
audio.addEventListener('loadedmetadata',render);
audio.addEventListener('timeupdate',render);
audio.addEventListener('playing',function(){retries=0;root.classList.remove('is-loading','is-error');setState();});
audio.addEventListener('pause',function(){root.classList.remove('is-loading');setState();});
audio.addEventListener('waiting',function(){if(wantPlay)root.classList.add('is-loading');});
audio.addEventListener('error',function(){onFail();},true);
audio.addEventListener('ended',function(){wantPlay=false;root.classList.remove('is-playing','is-loading');setState();});
playBtn.addEventListener('click',function(){
if(audio.paused){if(root.classList.contains('is-error'))retries=0;tryPlay();}
else{wantPlay=false;audio.pause();}
});
function seekFromEvent(e){
var rect=trackwrap.getBoundingClientRect();
var ratio=(e.clientX-rect.left)/rect.width;
ratio=Math.max(0,Math.min(1,ratio));
if(isFinite(audio.duration)){audio.currentTime=ratio*audio.duration;}
render();
}
progress.addEventListener('pointerdown',function(e){
progress.setPointerCapture(e.pointerId);
seekFromEvent(e);
function move(ev){seekFromEvent(ev);}
function up(){progress.removeEventListener('pointermove',move);progress.removeEventListener('pointerup',up);progress.removeEventListener('pointercancel',up);}
progress.addEventListener('pointermove',move);
progress.addEventListener('pointerup',up);
progress.addEventListener('pointercancel',up);
});
progress.addEventListener('keydown',function(e){
if(!isFinite(audio.duration))return;
if(e.key==='ArrowRight'){audio.currentTime=Math.min(audio.duration,audio.currentTime+5);e.preventDefault();}
if(e.key==='ArrowLeft'){audio.currentTime=Math.max(0,audio.currentTime-5);e.preventDefault();}
});
voiceBtns.forEach(function(btn){
btn.addEventListener('click',function(){
var v=btn.getAttribute('data-voice');
var wasPlaying=!audio.paused;
audio.src=sources[v];
audio.playbackRate=rate;
audio.load();
if(wasPlaying){tryPlay();}
nowVoice.textContent=labels[v];
voiceBox.setAttribute('data-active',v);
voiceBtns.forEach(function(b){b.classList.remove('active');});
btn.classList.add('active');
render();
});
});
speedBtns.forEach(function(btn){
btn.addEventListener('click',function(){
rate=parseFloat(btn.getAttribute('data-rate'));
audio.playbackRate=rate;
nowRate.textContent=btn.textContent;
speedBtns.forEach(function(b){b.classList.remove('active');});
btn.classList.add('active');
});
});
render();
});
})();

/* p63 收藏/稍后读（用户 2026-12-04 点选候选 A）：每篇展开区顶部加收藏钮，
   本地 ghl_fav 数组保存；首页「我的收藏」条与资料库「只看收藏」共用此键。 */
(function(){var fav=[];try{fav=JSON.parse(localStorage.getItem('ghl_fav')||'[]')}catch(e){}
function save(){try{localStorage.setItem('ghl_fav',JSON.stringify(fav))}catch(e){}}
function paint(b,id){var on=fav.indexOf(id)>-1;b.classList.toggle('on',on);b.setAttribute('aria-pressed',String(on));b.textContent=on?'★ 已收藏':'☆ 收藏';}
document.querySelectorAll('details.entry').forEach(function(e){
 if(!/^ghl-[0-9]+$/.test(e.id))return;
 var body=e.querySelector('.entry-body');if(!body||body.querySelector('.fav-btn'))return;
 var b=document.createElement('button');b.type='button';b.className='fav-btn';paint(b,e.id);
 b.addEventListener('click',function(){
  var i=fav.indexOf(e.id);
  if(i>-1)fav.splice(i,1);else fav.push(e.id);
  save();paint(b,e.id);
 });
 body.insertBefore(b,body.firstChild);
});
window.addEventListener('storage',function(ev){if(ev.key==='ghl_fav'){try{fav=JSON.parse(ev.newValue||'[]')}catch(e){fav=[]}
 document.querySelectorAll('details.entry').forEach(function(e){var b=e.querySelector('.fav-btn');if(b)paint(b,e.id);});}});
})();

/* p70 年份页「展开全部 / 收起全部」：本页篇目多于 1 篇时在正文顶部注入控制条；
   分帧开合（每帧 8 篇）避免长页卡死；收起时滚回控制条位置。 */
(function(){var entries=[].slice.call(document.querySelectorAll('main.content details.entry'));
if(entries.length<2)return;
var bar=document.createElement('div');bar.className='expand-bar';
bar.innerHTML='<button type="button" id="expand-all">展开全部</button><button type="button" id="collapse-all">收起全部</button><span class="expand-count"></span>';
var main=document.querySelector('main.content');
main.insertBefore(bar,main.firstChild);
var count=bar.querySelector('.expand-count');
function refresh(){var open=entries.filter(function(e){return e.open}).length;
 count.textContent='已展开 '+open+' / '+entries.length+' 篇';}
function setAll(open){var i=0;
 (function step(){var end=Math.min(i+8,entries.length);
  for(;i<end;i++)entries[i].open=open;
  refresh();
  if(i<entries.length)requestAnimationFrame(step);})();}
bar.querySelector('#expand-all').addEventListener('click',function(){setAll(true);});
bar.querySelector('#collapse-all').addEventListener('click',function(){setAll(false);
 bar.scrollIntoView({block:'start'});});
entries.forEach(function(e){e.addEventListener('toggle',refresh);});
refresh();})();

/* p71 原视频链接+音频批量挂站（用户 2026-12-10 令）：91篇high+巴菲特挂油管原视频与R2原音，
   18篇无视频挂TTS女声（R2），ghl-000010保留原播放器，15篇low不挂。 */
(function(){var R2='https://pub-b829187d2f4144bf9b42b746b99805b6.r2.dev/';var M={"ghl-000001":["MYvtQoh1RwU","o"],"ghl-000002":["0V8OzZVaX_c","o"],"ghl-000003":["oodtyxwu8Go","o"],"ghl-000004":["j-e46RH8LGk","o"],"ghl-000005":["gLwxKXvXQws","o"],"ghl-000006":["xHdYJWUKCw8","o"],"ghl-000007":["Qd9ul3e5-os","o"],"ghl-000008":["Ao-W1XvKz1c","o"],"ghl-000009":["_dKa5E6qq0Q","o"],"ghl-000011":["gFXCnoNw6BA","o"],"ghl-000012":["","t"],"ghl-000013":["xvRbE16qPY8","o"],"ghl-000014":["FtAhiJdn9TQ","o"],"ghl-000015":["t7FUyb43x_M","o"],"ghl-000016":["","t"],"ghl-000017":["e20PrGr1pgk","o"],"ghl-000018":["KwmuMHqPjn8","o"],"ghl-000019":["H3nK8JGzL9M","o"],"ghl-000020":["iXIYN3CbFlM","o"],"ghl-000021":["diXg7WX2K3o","o"],"ghl-000022":["","t"],"ghl-000023":["","t"],"ghl-000024":["","t"],"ghl-000025":["","t"],"ghl-000026":["","t"],"ghl-000027":["qgRiZrp1VQM","o"],"ghl-000028":["kvfj6CElqlU","o"],"ghl-000029":["ucmQoIkw4rE","o"],"ghl-000030":["PNAEQyRmvJs","o"],"ghl-000031":["MyWzroX5jN4","o"],"ghl-000032":["XzNdn3wjAM0","o"],"ghl-000033":["AdbCVWVqGD4","o"],"ghl-000034":["ZBOxZFOXOAQ","o"],"ghl-000035":["R917BzrEeNQ","o"],"ghl-000036":["","t"],"ghl-000037":["BSzOnhRT8u4","o"],"ghl-000038":["xgSOBLgX2LI","o"],"ghl-000039":["","t"],"ghl-000040":["","t"],"ghl-000041":["","t"],"ghl-000042":["","t"],"ghl-000043":["","t"],"ghl-000044":["wk7XhVi43hA","o"],"ghl-000045":["UvKZxKs8vbg","o"],"ghl-000046":["RPyT1WYxhX8","o"],"ghl-000047":["","t"],"ghl-000048":["","t"],"ghl-000049":["","t"],"ghl-000050":["","t"],"ghl-000051":["vT7D46KLEm0","o"],"ghl-000052":["","t"],"ghl-000053":["","t"],"ghl-000054":["","t"],"ghl-000055":["rpkxMau0c_8","o"],"ghl-000056":["nmsKG09zDDI","o"],"ghl-000057":["","t"],"ghl-000058":["","t"],"ghl-000059":["","t"],"ghl-000060":["","t"],"ghl-000061":["","t"],"ghl-000062":["","t"],"ghl-000063":["","t"],"ghl-000064":["","t"],"ghl-000065":["","t"],"ghl-000067":["AOh1DKV0DVo","o"],"ghl-000068":["7I8kx-lNqAg","o"],"ghl-000069":["WL5QpvANQj4","o"],"ghl-000070":["LRcvWenpnNk","o"],"ghl-000071":["SGoy7PJOfv8","o"],"ghl-000073":["yP89fquF_oA","o"],"ghl-000074":["LoT1VDKD64k","o"],"ghl-000075":["lDp0i0r8dm8","o"],"ghl-000076":["tHXRYYDDubw","o"],"ghl-000077":["vPjEO3YI_TQ","o"],"ghl-000078":["-ZauO2yGaCc","o"],"ghl-000079":["v3plaR7rzKY","o"],"ghl-000080":["7aTU7SKxAMw","o"],"ghl-000081":["3Qyy_azhfP4","o"],"ghl-000082":["BsylJIw5YV4","o"],"ghl-000083":["QtungZDBzRc","o"],"ghl-000084":["c8jU5hiNtf4","o"],"ghl-000085":["TPAdRuRyuv8","o"],"ghl-000086":["lojbnsVUl20","o"],"ghl-000087":["vrtMdOQF7xY","o"],"ghl-000088":["tFGJ2gKQeng","o"],"ghl-000089":["FkvFbabvrsQ","o"],"ghl-000090":["uqBZMS_0P-I","o"],"ghl-000091":["dNZUQS_nK1U","o"],"ghl-000092":["c-uG7bx6zu0","o"],"ghl-000093":["kBRduupmdmI","o"],"ghl-000094":["byssCfXa4Y0","o"],"ghl-000095":["xYqjsCfPfSQ","o"],"ghl-000096":["wnNwo4zNnQU","o"],"ghl-000097":["H7aRGi6lRj8","o"],"ghl-000098":["oVsZgyojhmk","o"],"ghl-000099":["PYb92OZjfTI","o"],"ghl-000100":["WJzShzUYRlk","o"],"ghl-000101":["HzqWfYU_itQ","o"],"ghl-000102":["Y0QE2a6p6CI","o"],"ghl-000103":["8y_KBC49ND0","o"],"ghl-000104":["lwqzgzG3MXE","o"],"ghl-000105":["mooU3r_zFpQ","o"],"ghl-000106":["q7YjiSHoWsA","o"],"ghl-000107":["esEFAfuTEIc","o"],"ghl-000108":["bGq34rC8JYU","o"],"ghl-000109":["oEbRfVs-bdI","o"],"ghl-000110":["7fk-qa2Md6A","o"],"ghl-000111":["LOutE_kILEE","o"],"ghl-000112":["eN4DXMjEL80","o"],"ghl-000113":["t1DZXmSCrwc","o"],"ghl-000114":["aYGgmaRIrNk","o"],"ghl-000115":["AvdxQoFkU2Y","o"],"ghl-000116":["q9aQ6A9daZo","o"],"ghl-000117":["KZHUhaGU1r0","o"],"ghl-000118":["ihDmV6urooE","o"],"ghl-000120":["nH8SIOFS06k","o"],"ghl-000122":["k1NJDMpE4zg","o"],"ghl-000123":["yS_JJtXqLas","o"],"ghl-000124":["aQ26r5rQw0Y","o"],"ghl-000125":["q2C8r1y0usA","o"],"ghl-000126":["3p15UhbFH2U","o"],"ghl-000127":["v3dKR_XRJH0","o"],"ghl-000128":["e8T5J5oYjlM","o"],"ghl-000129":["zIvjLMaKIUw","o","ghl-000130"],"ghl-000130":["szx03ij9gks","o","ghl-000129"]};
document.querySelectorAll('details.entry').forEach(function(e){
 var m=M[e.id];if(!m)return;
 var body=e.querySelector('.entry-body');if(!body||body.querySelector('.media-bar'))return;
 var old=body.querySelector('.tts-player');if(old)old.remove();
 var bar=document.createElement('div');bar.className='media-bar';
 var html='';
 if(m[0])html+='<a class="media-video" href="https://www.youtube.com/watch?v='+m[0]+'" target="_blank" rel="noopener">▶ 看原视频</a>';
 if(m[1]==='o')html+='<span class="media-label">听原音</span><audio controls preload="none" src="'+R2+(m[2]||e.id)+'.mp3"></audio>';
 else if(m[1]==='t')html+='<span class="media-label">听朗读</span><audio controls preload="none" src="'+R2+(m[2]||e.id)+'_tts.mp3"></audio>';
 bar.innerHTML=html;
 var fav=body.querySelector('.fav-btn');
 if(fav&&fav.nextSibling)body.insertBefore(bar,fav.nextSibling);
 else if(fav)body.appendChild(bar);
 else body.insertBefore(bar,body.firstChild);
});})();

/* p72 暂无对应影像备注（用户 2026-12-10 点选）：15篇low标题下加克制小备注。 */
(function(){var N={"ghl-000023":1,"ghl-000036":1,"ghl-000039":1,"ghl-000040":1,"ghl-000041":1,"ghl-000042":1,"ghl-000043":1,"ghl-000052":1,"ghl-000057":1,"ghl-000064":1,"ghl-000065":1,"ghl-000066":1,"ghl-000072":1,"ghl-000119":1,"ghl-000121":1};
document.querySelectorAll('details.entry').forEach(function(e){
 if(!N[e.id])return;
 var body=e.querySelector('.entry-body');if(!body||body.querySelector('.media-note'))return;
 var note=document.createElement('div');note.className='media-note';note.textContent='暂无对应影像';
 var fav=body.querySelector('.fav-btn');
 if(fav&&fav.nextSibling)body.insertBefore(note,fav.nextSibling);
 else if(fav)body.appendChild(note);
 else body.insertBefore(note,body.firstChild);
});})();

/* p73 今日一练互链（用户 2026-12-10 批准）：17对已发布短片挂文章底部，7对未发布不上。 */
(function(){var P={"ghl-000004": [["顺风顺水的时候，停下来问一句：这条路，是不是太顺了？", "聪明人走进死局", "EP02", "7702694461725248822"]], "ghl-000022": [["下一步棋之前，先看清整盘棋，再落子。", "人生如棋，别做那个臭棋篓子", "EP03", "7703099351211593001"]], "ghl-000026": [["忙之前先问一句：这件事，选对方向了吗？", "选择大于努力", "EP04", "7703144551220923690"]], "ghl-000024": [["情绪上来的时候，先别做决定。把这支两分钟的短片看完，再回来处理那件事。", "别让一次情绪崩溃，毁掉你所有进步", "EP05", "7703986070265810210"]], "ghl-000020": [["灵机一动想走捷径时，先停三秒，想想代价谁来付。", "蠢人的灵机一动，比坏人的算计更可怕", "EP06", "7704864129823165746"]], "ghl-000080": [["又在同一个地方栽倒时，先找脑子里那堵没拆的墙。", "年年栽在同一个地方，是脑子里有一堵没拆的墙", "EP14", "7710977947968032040"]], "ghl-000083": [["每一步都对却越走越偏时，停下来核对最初的方向。", "每一步都对，为什么最后还是错了", "EP15", "7708617825635650850"]], "ghl-000017": [["被人让路时，先分清：让的是你，还是你身后的东西。", "森林里让路的，不是你，是你身后的狮子", "EP20", "7706736758548958483"]], "ghl-000062": [["逼孩子之前，先想想三年后剩下的是成绩还是关系。", "逼孩子学三年，换来的可能只是关系更坏", "EP21", "7707564980593380659"]], "ghl-000034": [["只给不回的关系，先停下来看看自己还剩多少。", "只给不回，再聪明也会耗干", "EP25", "7709477865951104296"]], "ghl-000033": [["遇到难局，先别急着破，先看清自己身在什么局。", "破万法（一）：先看清你身在什么局", "EP07", "7705420489677638955"], ["一件事反复不成，先找那根一直没换的梁。", "生意黄了两回，他换了所有东西，唯独没换那根梁", "EP08", "7705842517127843098"], ["人人都心动的时候，先问一句：退路在哪扇门？", "一桌人都心动了，他先问的却是从哪扇门出去", "EP09", "7706192561496460582"]], "ghl-000067": [["遇到难局，先别急着破，先看清自己身在什么局。", "破万法（一）：先看清你身在什么局", "EP07", "7705420489677638955"], ["一件事反复不成，先找那根一直没换的梁。", "生意黄了两回，他换了所有东西，唯独没换那根梁", "EP08", "7705842517127843098"], ["人人都心动的时候，先问一句：退路在哪扇门？", "一桌人都心动了，他先问的却是从哪扇门出去", "EP09", "7706192561496460582"]], "ghl-000052": [["有人让你不敢怀疑时，先把怀疑请回来。", "骗子最狠的不是骗钱，是让你不敢怀疑", "EP19", "7706882206492331299"]], "ghl-000053": [["有人让你不敢怀疑时，先把怀疑请回来。", "骗子最狠的不是骗钱，是让你不敢怀疑", "EP19", "7706882206492331299"]], "ghl-000054": [["有人让你不敢怀疑时，先把怀疑请回来。", "骗子最狠的不是骗钱，是让你不敢怀疑", "EP19", "7706882206492331299"]], "ghl-000069": [["把一个愿望拆成今天能做的一小步。", "天天想没用，愿望拆不成步骤，就只是妄念", "EP22", "7707639193706466614"], ["想证明自己的时候，先问：这判断是我自己的吗？", "总想证明自己，说明你的判断长在别人身上", "EP23", "7707909961711471923"], ["和父母相处，留一个刺猬的距离，近而不扎。", "和父母之间，要留一个刺猬的距离", "EP24", "7708364652412931368"]]};
document.querySelectorAll('details.entry').forEach(function(e){
 var items=P[e.id];if(!items)return;
 var body=e.querySelector('.entry-body');if(!body||body.querySelector('.practice-box'))return;
 var box=document.createElement('div');box.className='practice-box';
 var html='<div class="practice-title">今日一练</div>';
 items.forEach(function(it){
  html+='<p class="practice-action">'+it[0]+'</p><p class="practice-link"><a href="https://www.douyin.com/video/'+it[3]+'" target="_blank" rel="noopener">▶ 《'+it[1]+'》（讲堂号 '+it[2]+'）</a></p>';
 });
 box.innerHTML=html;body.appendChild(box);
});})();


/* p76 C11莲花播放器恢复（用户 2026-12-10）：p71原生控件改回C11美化版，
   加后退/快进15秒、倍速、进度条底色与背景一致；旧C11播放器补±15秒。 */
(function(){
var LOTUS='<svg viewBox="0 0 48 30" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M24 2.5 C27.6 7.5 28 12.5 26 17.2 C25.2 18.9 24.6 19.9 24 20.6 C23.4 19.9 22.8 18.9 22 17.2 C20 12.5 20.4 7.5 24 2.5 Z"/><path d="M13.2 5.2 C17.8 7.2 20.6 11 21.2 15.4 C21.4 17 21.2 18.4 20.7 19.6 C19.2 19.1 17.6 18 16.3 16.4 C13.6 13.3 12.4 9.4 13.2 5.2 Z"/><path d="M34.8 5.2 C30.2 7.2 27.4 11 26.8 15.4 C26.6 17 26.8 18.4 27.3 19.6 C28.8 19.1 30.4 18 31.7 16.4 C34.4 13.3 35.6 9.4 34.8 5.2 Z"/><path d="M4.2 13 C8.4 13.3 12 15.3 13.8 18.6 C14.5 20 14.7 21.3 14.5 22.5 C12.8 22.4 11 21.7 9.6 20.5 C7 18.4 5.4 15.9 4.2 13 Z"/><path d="M43.8 13 C39.6 13.3 36 15.3 34.2 18.6 C33.5 20 33.3 21.3 33.5 22.5 C35.2 22.4 37 21.7 38.4 20.5 C41 18.4 42.6 15.9 43.8 13 Z"/><path d="M9 25 C13.8 27.4 18.8 28.5 24 28.5 C29.2 28.5 34.2 27.4 39 25"/></svg>';
function fmt(s){if(!isFinite(s))return '--:--';s=Math.max(0,Math.floor(s));var m=Math.floor(s/60),r=s%60;return m+':'+(r<10?'0':'')+r;}
function skipBtns(root,audio){
 var tr=root.querySelector('.tts-transport');if(!tr||tr.querySelector('.tts-skip'))return;
 var back=document.createElement('button');back.type='button';back.className='tts-skip';back.textContent='−15秒';back.setAttribute('aria-label','后退15秒');
 var fwd=document.createElement('button');fwd.type='button';fwd.className='tts-skip';fwd.textContent='+15秒';fwd.setAttribute('aria-label','快进15秒');
 back.addEventListener('click',function(){audio.currentTime=Math.max(0,audio.currentTime-15);});
 fwd.addEventListener('click',function(){if(isFinite(audio.duration))audio.currentTime=Math.min(audio.duration,audio.currentTime+15);});
 var play=tr.querySelector('.tts-play');
 tr.insertBefore(back,play);tr.insertBefore(fwd,play.nextSibling);
}
function wire(root){
 var audio=root.querySelector('audio');if(!audio)return;
 skipBtns(root,audio);
 if(root.dataset.p76wired)return;root.dataset.p76wired='1';
 var playBtn=root.querySelector('.tts-play'),progress=root.querySelector('.tts-progress'),
     trackwrap=root.querySelector('.tts-trackwrap'),fill=root.querySelector('.tts-fill'),
     thumb=root.querySelector('.tts-thumb'),curEl=root.querySelector('.tts-cur'),
     durEl=root.querySelector('.tts-dur'),speedBtns=root.querySelectorAll('.tts-speed'),
     nowRate=root.querySelector('.tts-now-rate'),rate=1.25;
 audio.playbackRate=rate;
 var wantPlay=false,retries=0,lastFail=0,baseSrc=audio.getAttribute('src');
 function setState(){root.classList.toggle('is-playing',!audio.paused&&!audio.ended);playBtn.setAttribute('aria-label',audio.paused?'播放':'暂停');}
 function onFail(){if(!wantPlay)return;var now=Date.now();if(now-lastFail<800)return;lastFail=now;
  if(retries<2){retries++;audio.src=baseSrc+(baseSrc.indexOf('?')>-1?'&':'?')+'r='+retries;audio.playbackRate=rate;audio.load();
   setTimeout(function(){if(wantPlay){var p=audio.play();if(p&&p.catch)p.catch(onFail);}},600);}
  else{wantPlay=false;root.classList.remove('is-loading','is-playing');root.classList.add('is-error');setState();}}
 function tryPlay(){wantPlay=true;root.classList.remove('is-error');root.classList.add('is-loading');
  var p;try{p=audio.play();}catch(e){onFail();return;}if(p&&p.catch)p.catch(onFail);}
 audio.addEventListener('playing',function(){retries=0;root.classList.remove('is-loading','is-error');setState();});
 audio.addEventListener('pause',function(){root.classList.remove('is-loading');setState();});
 audio.addEventListener('waiting',function(){if(wantPlay)root.classList.add('is-loading');});
 audio.addEventListener('error',function(){onFail();},true);
 function render(){durEl.textContent=fmt(audio.duration);
  var ratio=(isFinite(audio.duration)&&audio.duration>0)?audio.currentTime/audio.duration:0;
  fill.style.width=(ratio*100)+'%';thumb.style.left=(ratio*100)+'%';
  curEl.textContent=fmt(audio.currentTime);progress.setAttribute('aria-valuenow',Math.round(ratio*100));}
 audio.addEventListener('loadedmetadata',render);
 audio.addEventListener('timeupdate',render);
 audio.addEventListener('ended',function(){wantPlay=false;root.classList.remove('is-playing','is-loading');setState();});
 playBtn.addEventListener('click',function(){
  if(audio.paused){if(root.classList.contains('is-error'))retries=0;tryPlay();}
  else{wantPlay=false;audio.pause();}});
 function seek(e){var rect=trackwrap.getBoundingClientRect();
  var ratio=Math.max(0,Math.min(1,(e.clientX-rect.left)/rect.width));
  if(isFinite(audio.duration))audio.currentTime=ratio*audio.duration;render();}
 progress.addEventListener('pointerdown',function(e){progress.setPointerCapture(e.pointerId);seek(e);
  function move(ev){seek(ev);}
  function up(){progress.removeEventListener('pointermove',move);progress.removeEventListener('pointerup',up);progress.removeEventListener('pointercancel',up);}
  progress.addEventListener('pointermove',move);progress.addEventListener('pointerup',up);progress.addEventListener('pointercancel',up);});
 progress.addEventListener('keydown',function(e){if(!isFinite(audio.duration))return;
  if(e.key==='ArrowRight'){audio.currentTime=Math.min(audio.duration,audio.currentTime+5);e.preventDefault();}
  if(e.key==='ArrowLeft'){audio.currentTime=Math.max(0,audio.currentTime-5);e.preventDefault();}});
 speedBtns.forEach(function(btn){btn.addEventListener('click',function(){
  rate=parseFloat(btn.getAttribute('data-rate'));audio.playbackRate=rate;
  if(nowRate)nowRate.textContent=btn.textContent;
  speedBtns.forEach(function(b){b.classList.remove('active');});btn.classList.add('active');});});
 render();
}
function playerHTML(label,src){
 var full=(label==='文章朗读');
 return '<div class="tts-player'+(full?'':' simple-player')+'" data-p76="1">'
 +(full?'<div class="tts-topword" aria-hidden="true">歸海錄</div><div class="tts-kicker">'+LOTUS+'<span>'+label+'</span></div>':'<div class="tts-kicker">'+LOTUS+'<span>'+label+'</span></div>')
 +'<div class="tts-transport"><button class="tts-play" type="button" aria-label="播放">'
 +'<svg class="tts-ic-play" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>'
 +'<svg class="tts-ic-pause" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6 5h4v14H6zM14 5h4v14h-4z"/></svg></button>'
 +'<div class="tts-progress" role="slider" aria-label="播放进度" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0" tabindex="0">'
 +'<div class="tts-trackwrap"><div class="tts-track"></div><div class="tts-fill"></div>'
 +'<div class="tts-thumb">'+LOTUS+'</div></div></div>'
 +'<span class="tts-time"><span class="tts-cur">0:00</span> / <span class="tts-dur">--:--</span></span></div>'
 +(full?'<div class="tts-emblem"><div class="tts-buddha" aria-hidden="true"></div></div>':'')
 +'<div class="tts-row"><span class="tts-label">倍速</span>'
 +'<button class="tts-speed" data-rate="0.75" type="button" aria-pressed="false">0.75×</button>'
 +'<button class="tts-speed" data-rate="1" type="button" aria-pressed="false">1×</button>'
 +'<button class="tts-speed active" data-rate="1.25" type="button" aria-pressed="true">1.25×</button>'
 +'<button class="tts-speed" data-rate="1.5" type="button" aria-pressed="false">1.5×</button>'
 +'<button class="tts-speed" data-rate="2" type="button" aria-pressed="false">2×</button></div>'
 +'<div class="tts-now">当前：<span class="tts-now-rate">1.25×</span></div>'
 +'<audio preload="none" src="'+src+'"></audio></div>';
}
document.querySelectorAll('.media-bar').forEach(function(bar){
 var audio=bar.querySelector('audio');if(!audio)return;
 var labelEl=bar.querySelector('.media-label');
 var label=labelEl?(labelEl.textContent.indexOf('朗读')>-1?'文章朗读':'文章原音'):'文章原音';
 var wrap=document.createElement('div');wrap.innerHTML=playerHTML(label,audio.getAttribute('src'));
 var player=wrap.firstChild;
 if(labelEl)labelEl.remove();
 audio.replaceWith(player);
 wire(player);
});
document.querySelectorAll('.tts-player').forEach(function(root){
 var audio=root.querySelector('audio');if(audio)skipBtns(root,audio);
});
})();

/* p77 顶栏下滑自动隐藏、上滑/回顶出现 */
(function(){var bar=document.querySelector('.sitebar');if(!bar)return;var lastY=window.scrollY;
window.addEventListener('scroll',function(){var y=window.scrollY;
if(y>140&&y>lastY+4)bar.classList.add('bar-hidden');
else if(y<lastY-4||y<=140)bar.classList.remove('bar-hidden');
lastY=y;},{passive:true});})();

/* p81 对标落地（2026-12-11）：篇尾常驻块（Sadhguru）+ 卡片微观证据徽标（Insight Timer） */
(function(){var V=["ghl-000001", "ghl-000002", "ghl-000003", "ghl-000004", "ghl-000005", "ghl-000006", "ghl-000007", "ghl-000008", "ghl-000009", "ghl-000010", "ghl-000011", "ghl-000013", "ghl-000014", "ghl-000015", "ghl-000017", "ghl-000018", "ghl-000019", "ghl-000020", "ghl-000021", "ghl-000027", "ghl-000028", "ghl-000029", "ghl-000030", "ghl-000031", "ghl-000032", "ghl-000033", "ghl-000034", "ghl-000035", "ghl-000037", "ghl-000038", "ghl-000044", "ghl-000045", "ghl-000046", "ghl-000051", "ghl-000055", "ghl-000056", "ghl-000067", "ghl-000068", "ghl-000069", "ghl-000070", "ghl-000071", "ghl-000073", "ghl-000074", "ghl-000075", "ghl-000076", "ghl-000077", "ghl-000078", "ghl-000079", "ghl-000080", "ghl-000081", "ghl-000082", "ghl-000083", "ghl-000084", "ghl-000085", "ghl-000086", "ghl-000087", "ghl-000088", "ghl-000089", "ghl-000090", "ghl-000091", "ghl-000092", "ghl-000093", "ghl-000094", "ghl-000095", "ghl-000096", "ghl-000097", "ghl-000098", "ghl-000099", "ghl-000100", "ghl-000101", "ghl-000102", "ghl-000103", "ghl-000104", "ghl-000105", "ghl-000106", "ghl-000107", "ghl-000108", "ghl-000109", "ghl-000110", "ghl-000111", "ghl-000112", "ghl-000113", "ghl-000114", "ghl-000115", "ghl-000116", "ghl-000117", "ghl-000118", "ghl-000120", "ghl-000122", "ghl-000123", "ghl-000124", "ghl-000125", "ghl-000126", "ghl-000127"],A=["ghl-000001", "ghl-000002", "ghl-000003", "ghl-000004", "ghl-000005", "ghl-000006", "ghl-000007", "ghl-000008", "ghl-000009", "ghl-000011", "ghl-000012", "ghl-000013", "ghl-000014", "ghl-000015", "ghl-000016", "ghl-000017", "ghl-000018", "ghl-000019", "ghl-000020", "ghl-000021", "ghl-000022", "ghl-000023", "ghl-000024", "ghl-000025", "ghl-000026", "ghl-000027", "ghl-000028", "ghl-000029", "ghl-000030", "ghl-000031", "ghl-000032", "ghl-000033", "ghl-000034", "ghl-000035", "ghl-000036", "ghl-000037", "ghl-000038", "ghl-000039", "ghl-000044", "ghl-000045", "ghl-000046", "ghl-000047", "ghl-000048", "ghl-000049", "ghl-000050", "ghl-000051", "ghl-000053", "ghl-000054", "ghl-000055", "ghl-000056", "ghl-000058", "ghl-000059", "ghl-000060", "ghl-000061", "ghl-000062", "ghl-000063", "ghl-000067", "ghl-000068", "ghl-000069", "ghl-000070", "ghl-000071", "ghl-000073", "ghl-000074", "ghl-000075", "ghl-000076", "ghl-000077", "ghl-000078", "ghl-000079", "ghl-000080", "ghl-000081", "ghl-000082", "ghl-000083", "ghl-000084", "ghl-000085", "ghl-000086", "ghl-000087", "ghl-000088", "ghl-000089", "ghl-000090", "ghl-000091", "ghl-000092", "ghl-000093", "ghl-000094", "ghl-000095", "ghl-000096", "ghl-000097", "ghl-000098", "ghl-000099", "ghl-000100", "ghl-000101", "ghl-000102", "ghl-000103", "ghl-000104", "ghl-000105", "ghl-000106", "ghl-000107", "ghl-000108", "ghl-000109", "ghl-000110", "ghl-000111", "ghl-000112", "ghl-000113", "ghl-000114", "ghl-000115", "ghl-000116", "ghl-000117", "ghl-000118", "ghl-000120", "ghl-000122", "ghl-000123", "ghl-000124", "ghl-000125", "ghl-000126", "ghl-000127"];
document.querySelectorAll('details.entry').forEach(function(e){
 var body=e.querySelector('.entry-body');if(!body||body.querySelector('.tail-next'))return;
 var box=document.createElement('div');box.className='tail-next';
 box.innerHTML='<div class="tail-next-title">接着看</div><div class="tail-next-links">'
 +'<a href="topics.html">按问题找</a><a href="newcomer.html">新人入口</a><a href="all.html">全部条目</a></div>';
 body.appendChild(box);});
document.querySelectorAll('.cat-item').forEach(function(it){
 if(it.querySelector('.cat-badge'))return;
 var a=it.querySelector('a[href*="#ghl-"]');if(!a)return;
 var id=a.getAttribute('href').split('#')[1];var tags=[];
 if(V.indexOf(id)>-1)tags.push('有视频');
 if(A.indexOf(id)>-1)tags.push('可听');
 if(!tags.length)return;
 var sp=document.createElement('span');sp.className='cat-badge';sp.textContent=tags.join(' · ');
 var t=it.querySelector('.cat-time');
 if(t&&t.nextSibling)it.insertBefore(sp,t.nextSibling);else it.appendChild(sp);});
})();

/* p89 恢复注入表时保留 evideo 点击加载（其余4篇内嵌块仍用） */
// 文章内嵌视频（evideo）：点击后再加载 YouTube iframe，未点击不请求播放器
document.querySelectorAll('.evideo-play').forEach(function(button){
 button.addEventListener('click',function(){
  var id=button.getAttribute('data-ev');
  if(!/^[A-Za-z0-9_-]{11}$/.test(id))return;
  var frame=document.createElement('iframe');
  frame.src='https://www.youtube.com/embed/'+id+'?autoplay=1&playsinline=1';
  frame.title=button.getAttribute('aria-label')||'播放本篇视频';
  frame.allow='autoplay; encrypted-media; picture-in-picture; fullscreen';
  frame.allowFullscreen=true;
  frame.referrerPolicy='strict-origin-when-cross-origin';
  frame.style.cssText='width:100%;aspect-ratio:16/9;border:0;border-radius:14px;display:block;background:#0a141f';
  button.replaceWith(frame);
 });
});

/* p106 播放器切换组 aria-pressed 同步：女声/男声与倍速此前只有视觉 .active，
   读屏听不到当前选中项。载入时按 .active 初始化，点击后在冒泡阶段复核同组。 */
(function(){function syncGroup(btns){btns.forEach(function(b){
 b.setAttribute('aria-pressed',String(b.classList.contains('active')));});}
function syncAll(root){syncGroup([].slice.call(root.querySelectorAll('.tts-voice-btn')));
 syncGroup([].slice.call(root.querySelectorAll('.tts-speed')));}
syncAll(document);
document.addEventListener('click',function(e){
 var b=e.target.closest?e.target.closest('.tts-voice-btn,.tts-speed'):null;
 if(!b)return;var p=b.closest('.tts-player');if(p)syncAll(p);});})();
