from pathlib import Path
import json,re,html,shutil
from urllib.parse import urlsplit,unquote
from bs4 import BeautifulSoup, NavigableString, Tag
root=Path(__file__).resolve().parent;src=root;out=root
esc=html.escape
cases=json.loads((root/'reading_cases.json').read_text(encoding='utf-8'))
board_map=json.loads((root/'board_map.json').read_text(encoding='utf-8'))
# 分析服务：与 build_site.py 的 analytics_head() 保持逐字一致（前台外壳首页/板块页亦需统计；改一处须同步另一处）
ANALYTICS = {}
try:
    ANALYTICS = json.loads((root/'analytics.json').read_text(encoding='utf-8'))
except Exception as _e:
    print("WARN analytics.json 读取失败，按 none 处理:", _e)

def analytics_head():
    p = str(ANALYTICS.get("provider", "none")).strip().lower()
    i = str(ANALYTICS.get("id", "")).strip()
    if not i or p in ("", "none"):
        return ""
    if p == "goatcounter":
        # 自托管 goatcounter.js：gc.zgo.at 在本机/大陆网络实测连接超时；计数端点仍走官方
        return ('<script data-goatcounter="https://' + html.escape(i, quote=True) +
                '.goatcounter.com/count" async src="goatcounter.js"></script>')
    if p == "umami":
        return ('<script async src="https://cloud.umami.is/script.js" data-website-id="' +
                html.escape(i, quote=True) + '"></script>')
    if p == "baidu":
        return ('<script>(function(){var hm=document.createElement("script");hm.src="https://hm.baidu.com/hm.js?' +
                html.escape(i, quote=True) + '";var s=document.getElementsByTagName("script")[0];s.parentNode.insertBefore(hm,s);})();</script>')
    if p == "51la":
        ck = str(ANALYTICS.get("ck") or i).strip()
        if not re.fullmatch(r"[A-Za-z0-9]+", i) or not re.fullmatch(r"[A-Za-z0-9]+", ck):
            return ""
        # 异步加载 + onload 初始化：sdk.51.la 慢/被拦时不阻塞页面、不抛 LA is not defined
        return ('<script>(function(){var s=document.createElement("script");'
                's.id="LA_COLLECT";s.charset="UTF-8";s.async=true;'
                's.src="https://sdk.51.la/js-sdk-pro.min.js";'
                's.onload=function(){try{if(window.LA&&window.LA.init)'
                'window.LA.init({id:"' + i + '",ck:"' + ck + '"})}catch(e){}};'
                'document.head.appendChild(s);})();</script>')
    if p == "cloudflare":
        # Cloudflare Web Analytics beacon：token 即站点标识，公开嵌在页面里；与控制台给的代码片段逐字一致
        return ('<!-- Cloudflare Web Analytics --><script type=\'module\' src=\'https://static.cloudflareinsights.com/beacon.min.js\' data-cf-beacon=\'{"token": "' +
                html.escape(i, quote=True) + '"}\'></script><!-- End Cloudflare Web Analytics -->')
    return ""
def _merge_strings(el):
 for ch in list(el.children):
  if isinstance(ch,Tag):_merge_strings(ch)
 run=[]
 def flush():
  if len(run)>1:
   merged=''.join(str(x) for x in run)
   for x in run[1:]:x.extract()
   run[0].replace_with(NavigableString(merged))
 for ch in list(el.contents):
  if isinstance(ch,NavigableString):run.append(ch)
  else:flush();run=[]
 flush()
entries={}
for p in sorted(src.glob('*.html')):
 if not re.fullmatch(r'202\d|undated(?:_\d+)?',p.stem):continue
 soup=BeautifulSoup(p.read_text(encoding='utf-8'),'html.parser')
 for d in soup.select('details.entry[id]'):
  if d['id'] in entries:continue
  _h2=d.find('h2');_tm=_h2.find('span',class_='t-main')
  if _tm is not None:
   _tq=_h2.find('span',class_='t-meta')
   title=_tm.get_text('',strip=False).strip()+'｜'+(_tq.get_text('',strip=False).strip() if _tq is not None else '')
   _h2.clear();_h2.append(title)
  else:
   title=_h2.get_text('',strip=False).strip()
   _h2.clear();_h2.append(title)
  for el in d.select('iframe,video,audio,img,script,button,style'):el.decompose()
  # p18 接着读与 p32 路线行是条目末尾的导航层，不计入正文文本（阅读时长/钩子/按问题找评分须与改前一致）
  for el in d.select('.next-read,.route-next'):el.decompose()
  for a in d.select('a[href]'):
   if any(x in a['href'] for x in ['youtu','douyin','tiktok']):a.decompose()
  for a in d.select('a[href]'):
   u=urlsplit(a['href'])
   if u.scheme or u.netloc or not u.path:continue
   if u.path=='feedback.html':
    a['href']='https://oceanwards.com/'+a['href']
   elif u.path.startswith('media/'):
    asset=(src/unquote(u.path)).resolve()
    if not asset.is_relative_to(src.resolve()) or not asset.is_file():raise ValueError('Missing source asset: '+u.path)
    target=out/unquote(u.path);target.parent.mkdir(parents=True,exist_ok=True);
    if asset.resolve()!=target.resolve():shutil.copyfile(asset,target)
  for _w in d.select('wbr'):_w.decompose()
  for _sp in d.select('span.nb'):_sp.unwrap()
  # p35 术语小卡：.gterm 只是一层点开标记，拆掉时须把词拼回相邻文本，否则
  # get_text(' ') 会在词两侧各插一个空格，改写钩子／阅读时长／检索摘要。
  # 只合并该词前后的相邻文本串，不动其它边界（与改前逐字一致）。
  for _sp in d.select('span.gterm'):
   _pr=_sp.previous_sibling;_nx=_sp.next_sibling;_tx=_sp.get_text()
   if isinstance(_pr,NavigableString) and isinstance(_nx,NavigableString):
    _pr.replace_with(NavigableString(str(_pr)+_tx+str(_nx)));_nx.extract();_sp.extract()
   elif isinstance(_pr,NavigableString):
    _pr.replace_with(NavigableString(str(_pr)+_tx));_sp.extract()
   elif isinstance(_nx,NavigableString):
    _nx.replace_with(NavigableString(_tx+str(_nx)));_sp.extract()
   else:
    _sp.replace_with(NavigableString(_tx))
  for _hd in d.select('h3,h4,h5'):_merge_strings(_hd)
  entries[d['id']]={'id':d['id'],'title':title,'raw':title,'body':str(d),'text':d.get_text(' ',strip=True),'page':p.name}
meta={}
for f in sorted(src.glob('search_index_*.json'))+sorted(src.glob('search_shared.json')):
 try:data=json.loads(f.read_text(encoding='utf-8'))
 except Exception:continue
 for e in data.get('entries',[]):
  if e['id'] not in meta:meta[e['id']]={'date':e.get('date',''),'text':e.get('text','')}
def clean_title(t):
 m=re.match(r'^EP\s?\d+\s+(.{1,14}?)·\s*(.+)$',t)
 if m:return m.group(2)
 return re.sub(r'^EP\s?\d+\s+','',t)
HOOK_BAD=['大家好','点赞','关注','订阅','谢谢观看','下期见','直播间','评论区','视频里']
HOOK_SKIP=re.compile(r'^(开场|开头|导语|摘要|本期|这一期|首先)|\d{4}[-/年]\d{1,2}|·\s*\d+:\d{2}')
def make_hook(e):
 t=e['text']
 raw=e.get('raw',e['title'])
 if t.startswith(raw):t=t[len(raw):]
 t=t.strip()
 t=re.sub(r'^\d{4}[-/年]\d{1,2}([-/月]\d{1,2}日?)?\s*(·\s*\d+:\d{2}(:\d{2})?)?\s*','',t)
 cands=[]
 for s in re.split(r'(?<=[。！？])',t):
  s=s.strip().strip(' " "「」『』')
  s=re.sub(r'^[\s💡🔸🔹🎯\-—·•"“”\'（(]+','',s)
  if 12<=len(s)<=70 and not any(b in s for b in HOOK_BAD) and not HOOK_SKIP.search(s[:14]):
   cands.append(s)
 for s in cands:
  if len(s)<=48:return s
 for s in cands:
  cut=max(s.rfind(p,0,48) for p in '，；：、——')
  return (s[:cut+1]+'…') if cut>=16 else (s[:48]+'…')
 return (t[:44]+'…') if len(t)>44 else t
for eid,e in entries.items():
 e['date']=meta.get(eid,{}).get('date','')
 e['board']=board_map[eid]['board'] if eid in board_map else 0
 e['title']=clean_title(e['title'])
 e['hook']=make_hook(e)
 e['mins']=max(1,round(len(e['text'])/400))
missing=[eid for eid in entries if eid not in board_map]
assert not missing,'board_map missing entries: '+str(missing)
extra=[eid for eid in board_map if eid not in entries]
# p84: board_map 可领先源稿（活站手术版新篇先登记板块、guihailu.md 后同步），多出只警告不拦构建；缺失仍硬拦。
if extra:print('WARN board_map ahead of source entries:',extra)
# 入门先读路线（p32，用户 2026-11-18 13:39 核准选篇）：每板块 10 篇，顺序即核准清单顺序，勿改。
ROUTE_MAP={1:['ghl-000018','ghl-000022','ghl-000020','ghl-000021','ghl-000005','ghl-000030','ghl-000028','ghl-000059','ghl-000060','ghl-000033'],
2:['ghl-000031','ghl-000106','ghl-000070','ghl-000088','ghl-000091','ghl-000087','ghl-000071','ghl-000089','ghl-000072','ghl-000050'],
3:['ghl-000003','ghl-000002','ghl-000123','ghl-000010','ghl-000012','ghl-000042','ghl-000051','ghl-000092','ghl-000037','ghl-000105'],
4:['ghl-000024','ghl-000026','ghl-000014','ghl-000076','ghl-000077','ghl-000062','ghl-000104','ghl-000055','ghl-000078','ghl-000102']}
for _bn,_ids in ROUTE_MAP.items():
 assert len(_ids)==10 and len(set(_ids))==10,'route map board '+str(_bn)
 for _rid in _ids:assert _rid in entries and entries[_rid]['board']==_bn,'route map drift: '+_rid
assert len({i for v in ROUTE_MAP.values() for i in v})==40,'route map must hold 40 distinct articles'
# 人生问题合集（p34，用户 2026-11-19 10:42 核准提案《人生问题合集_提案_待核.md》）：
# 3 个合集、23 篇；合集名／选篇／原话钩子逐字照提案，勿改。
# 钩子为文章原文逐字引用（提案逐字核对 guihailu.md；原文粗体标记不计入显示文本）；
# 标题显示取 entries 清洗后标题（与板块列表同口径；ghl-000004 换行处浏览器折为空格，与提案一致）。
COLLECTIONS=[
 {'name':'夜里睡不踏实','items':[
  ('ghl-000104','反过来，不做梦很多时候是心静下来的一种表现。'),
  ('ghl-000110','她说，那是一种“梦境照进现实”的感觉。'),
  ('ghl-000037','如果家里没有结界，晚上阴气重，念经就像在黑暗森林点火把，会招引周围的精灵鬼怪来听经（它们也想闻正法）。'),
  ('ghl-000051','又过了几个月，忽然有一天，他又给我托梦，大概意思就又来哭穷。'),
  ('ghl-000101','孩子表达不出来，只剩下哭闹、拒奶、睡不安稳。'),
  ('ghl-000105','网上很多人说，他们村里就有人在当活人阴差：白天就是个普通人，该上班上班，该种地种地；到了夜里，人一睡，他的魂就跟着真的阴差出去执行任务，去索别人的魂。'),
  ('ghl-000116','不是所有的头疼、失眠、情绪低落，都是法界攻击。'),
 ]},
 {'name':'怕失去','items':[
  ('ghl-000031','生死不是两端而是闭环，因果是一张网。'),
  ('ghl-000106','那时候我二十多岁，最怕的一件事是死。'),
  ('ghl-000070','今天我们来聊一个所有人都避之不及、却又不得不面对的终极话题：回光返照，和迎接死亡。'),
  ('ghl-000071','这就是我所说的“规则”：投胎是需要成本的。'),
  ('ghl-000089','我就要盯着我的仇人破产。'),
  ('ghl-000032','认知停留在人间的斗争与抢夺，导致他冲得越高，精神容器承受的暗物质阻力（负能量）就越大，最终被压垮。'),
  ('ghl-000013','包括弄出了这么大的烂摊子以后，他们失去的其实也不仅仅只是钱：朋友的钱要还，公众看他们的眼光也变了，夫妻之间原来的信任一定会受到影响。'),
  ('ghl-000109','救助站里那个患脑癌的孩子，牵出一段修仙邪道的前世；去世的亲人为何大多还没投胎，超度为什么越来越难，双魂压体与“病结”又意味着什么，都在这一场里说到了。'),
 ]},
 {'name':'想转运','items':[
  ('ghl-000004','不知道大家身边有没有这样一种人：年轻的时候比猴都精，干什么成什么，谁见了他都说脑子好使。'),
  ('ghl-000028','命运的绳索不是一下子勒紧的，而是一点点收紧的。'),
  ('ghl-000035','普通人唯一的破局之道，就是修出一点‘通透心’，在危机来临前，比别人跑得更快一点。'),
  ('ghl-000085','在他看来，破局的第一步不是「再想明白一点」，而是先把散出去的力气收回来，找到一个值得长期投入的方向。'),
  ('ghl-000042','这种光照耀得越强，你的气域扭曲得越厉害，那你受的影响就越大。'),
  ('ghl-000036','时间长了，自己的贵人就会越来越少。'),
  ('ghl-000019','一个人真正特别好的上升运，在一生当中基本也就十年左右。'),
  ('ghl-000006','在国内被关了门的人，七八年后在另一片土地又做出成绩、被当成贵宾——这跟范冰冰是什么底色的人，关系很大。'),
 ]},
]
for _c in COLLECTIONS:
 assert 5<=len(_c['items'])<=8,'collection size: '+_c['name']
 for _rid,_hook in _c['items']:
  assert _rid in entries,'collection unknown article: '+_rid
  assert _hook,'collection empty hook: '+_rid
assert len(COLLECTIONS)==3
assert len({_rid for _c in COLLECTIONS for _rid,_h in _c['items']})==23,'collections must hold 23 distinct articles'
def datauri(fname,mime):
 # p15 首页瘦身（2026-11-09 公开前改造一）：图片改外链独立文件（assets/boards/ 下与 .b64 并存的解码原件），不再内嵌 data URI；回退＝恢复下方两行原实现。
 return 'assets/boards/'+fname+'?v=20261113p20'
IMG1=datauri('board1-nixiu.webp','image/webp')
IMG2=datauri('board2-linghun.webp','image/webp')
IMG3=datauri('board3-fajie.webp','image/webp')
IMG4=datauri('board4-daofa.webp','image/webp')
IMG1B=datauri('board1-nixiu-banner.webp','image/webp')
IMG2B=datauri('board2-linghun-banner.webp','image/webp')
IMG3B=datauri('board3-fajie-banner.webp','image/webp')
IMG4B=datauri('board4-daofa-banner.webp','image/webp')
HERO_IMG=datauri('hero-fajie.webp','image/webp')
SEAL_IMG=datauri('seal.png','image/png')
SEAL_WIDE_IMG=datauri('seal-wide.png','image/png')
FAVICON=datauri('favicon.png','image/png')
SITEDESC='志远行空讲课内容的整理站：{n} 篇讲课整理分成四部——逆修觉者、灵魂觉者、法界天机、道法自然，每部都有故事案例、讲课原声和小动画。'
TITLE_GUIHAI=datauri('title-guihai.webp','image/webp')
TITLE_SUB=datauri('title-brandsub.webp','image/webp')
TITLE_ZHE=datauri('title-zhe.webp','image/webp')
WMIMG={1:datauri('title-wm1.webp','image/webp'),2:datauri('title-wm2.webp','image/webp'),3:datauri('title-wm3.webp','image/webp'),4:datauri('title-wm4.webp','image/webp')}
TITLES={1:datauri('title-nixiu.webp','image/webp'),2:datauri('title-linghun.webp','image/webp'),3:datauri('title-fajie.webp','image/webp'),4:datauri('title-daofa.webp','image/webp')}
NAVTITLES={1:datauri('title-nixiu-sm.webp','image/webp'),2:datauri('title-linghun-sm.webp','image/webp'),3:datauri('title-fajie-sm.webp','image/webp'),4:datauri('title-daofa-sm.webp','image/webp')}
NAVLIB=datauri('title-lib-sm.webp','image/webp')
TITLE_LIB=datauri('title-lib.webp','image/webp')
BOARDS=[
 {'n':1,'cn':'一','wm':'壹','name':'逆修觉者','img':IMG1,'banner':IMG1B,
  'plain':'日子照过活法换一种<br>在红尘里把自己修回来',
  'desc':'这一部讲的是普通人的修行：为什么修、修行到底是什么、从哪儿开始。福报怎么做、话怎么说、事怎么做，逆修自查一条条对着自己量。离生活最近的一部，先从这里进门。',
  'first':'ghl-000018'},
 {'n':2,'cn':'二','wm':'貳','name':'灵魂觉者','img':IMG2,'banner':IMG2B,
  'plain':'人除了身体还有一个<br>「自己」在水底下',
  'desc':'这一部讲灵魂这一层：灵魂是怎么回事，洗灵有什么用，人在镜子里外是怎样两个样子。听着玄，其实讲的都是为什么你明明想做好、却总是做不到。',
  'first':'ghl-000070'},
 {'n':3,'cn':'三','wm':'叁','name':'法界天机','img':IMG3,'banner':IMG3B,
  'plain':'看不见的那一界<br>也有它的规矩和账本',
  'desc':'这一部讲看不见的世界怎么运作：三界是怎么分的，阴间也有经济学，烧纸为什么有讲究、怎么做才对。好奇心最重的人，通常是从这一部被勾住的。',
  'first':'ghl-000051'},
 {'n':4,'cn':'四','wm':'肆','name':'道法自然','img':IMG4,'banner':IMG4B,
  'plain':'道理听完要落回<br>一日三餐里',
  'desc':'这一部最落地：前面听懂的道理，怎么用在过日子上——对家人、对工作、对钱、对脾气。修行不在山上，在你每天怎么活。',
  'first':'ghl-000026'},
]
# 板页引言语义分段（2026-11-14，窄屏孤字修）：每段拼回须等于 desc 原文，
# 断点只落在语义气口；板页 <p> 内的 span 由 .board-hero p .nb 锁行内不断。
BOARD_DESC_SEGS={
 1:['这一部讲的是普通人的修行：','为什么修、修行到底是什么、从哪儿开始。','福报怎么做、话怎么说、事怎么做，','逆修自查一条条对着自己量。','离生活最近的一部，','先从这里进门。'],
 2:['这一部讲灵魂这一层：','灵魂是怎么回事，','洗灵有什么用，','人在镜子里外是怎样两个样子。','听着玄，其实讲的都是为什么','你明明想做好、却总是做不到。'],
 3:['这一部讲看不见的世界怎么运作：','三界是怎么分的，','阴间也有经济学，','烧纸为什么有讲究、怎么做才对。','好奇心最重的人，','通常是从这一部被勾住的。'],
 4:['这一部最落地：','前面听懂的道理，','怎么用在过日子上——','对家人、对工作、对钱、对脾气。','修行不在山上，','在你每天怎么活。'],
}
def nb_segs(segs): return ''.join('<span class="nb">'+s+'</span>' for s in segs)
def board_entries(n):
 es=[e for e in entries.values() if e['board']==n]
 es=sorted(es,key=lambda e:(e['date'] or '0000',e['id']),reverse=True)
 es.sort(key=lambda e:0 if 'video' in e else 1)
 return es
css='''*{box-sizing:border-box}
:root{--bg:#f3ecd9;--ink:#1b2f3c;--sub:#44545f;--card:#fffaf0;--card2:#f7efdb;--line:#d8cba6;--gold:#8a6a24;--gold2:#7c5c13;--chip:#fffaf0;--shadow:rgba(90,70,20,.18)}
html.dark{--bg:#0a141f;--ink:#ede4cd;--sub:#a7b5ba;--card:#101f2c;--card2:#0e1e2e;--line:#2c4353;--gold:#c9a55f;--gold2:#f0d48a;--chip:transparent;--shadow:rgba(0,0,0,.4)}
html.sepia{--bg:#efe3c8;--ink:#43301b;--sub:#6b563a;--card:#f7ecd4;--card2:#f3e7cb;--line:#d3bf96;--gold:#8a6a24;--gold2:#7c5c13;--chip:#f7ecd4;--shadow:rgba(90,70,20,.18)}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font-family:"PingFang SC","Microsoft YaHei",sans-serif;overflow-x:hidden;transition:background .4s,color .4s}
body{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 52'%3E%3Cg fill='none' stroke='%23c9a55f' stroke-opacity='.032' stroke-width='2'%3E%3Cpath d='M32 6C39 17 39 27 32 37C25 27 25 17 32 6Z'/%3E%3Cpath d='M15 13C23 19 25 29 23 38C15 34 11 23 15 13Z'/%3E%3Cpath d='M49 13C41 19 39 29 41 38C49 34 53 23 49 13Z'/%3E%3Cpath d='M8 44C20 49 44 49 56 44'/%3E%3C/g%3E%3C/svg%3E");background-size:168px auto}
html.dark body{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 52'%3E%3Cg fill='none' stroke='%23c9a55f' stroke-opacity='.026' stroke-width='2'%3E%3Cpath d='M32 6C39 17 39 27 32 37C25 27 25 17 32 6Z'/%3E%3Cpath d='M15 13C23 19 25 29 23 38C15 34 11 23 15 13Z'/%3E%3Cpath d='M49 13C41 19 39 29 41 38C49 34 53 23 49 13Z'/%3E%3Cpath d='M8 44C20 49 44 49 56 44'/%3E%3C/g%3E%3C/svg%3E")}
a{color:inherit;text-decoration:none}
button{font:inherit;cursor:pointer}
::selection{background:#c9a55f;color:#101f2c}
header{position:fixed;inset:0 0 auto 0;z-index:60;display:flex;justify-content:space-between;align-items:center;padding:16px max(4vw,20px);transition:transform .38s ease,opacity .38s ease,background .35s ease,box-shadow .35s ease}
header.solid{background:rgba(243,236,217,.88);-webkit-backdrop-filter:blur(14px) saturate(1.25);backdrop-filter:blur(14px) saturate(1.25);box-shadow:0 10px 30px rgba(90,70,20,.10);border-bottom:1px solid rgba(216,203,166,.7)}
html.dark header.solid{background:rgba(10,20,31,.86);border-bottom-color:rgba(44,67,83,.8);box-shadow:0 10px 30px rgba(0,0,0,.35)}
html.sepia header.solid{background:rgba(239,227,200,.88);border-bottom-color:rgba(211,191,150,.8);box-shadow:0 10px 30px rgba(90,70,20,.18)}
header.hidden{transform:translateY(-115%);opacity:0;pointer-events:none}
header .brand,header nav a{text-shadow:0 1px 12px rgba(4,10,16,.35),0 0 3px rgba(4,10,16,.18)}
html.dark header .brand,html.dark header nav a{text-shadow:0 1px 12px rgba(4,10,16,.9),0 0 3px rgba(4,10,16,.65)}
html:not(.dark) header .brand,html:not(.dark) header nav a{text-shadow:0 1px 12px rgba(250,244,226,.95),0 0 3px rgba(250,244,226,.9)}
header.over-hero .brand img,header.over-hero nav a .navimg{filter:drop-shadow(0 2px 12px rgba(0,0,0,.62))}
html:not(.dark) header.over-hero .brand img,html:not(.dark) header.over-hero nav a .navimg{filter:drop-shadow(0 2px 12px rgba(0,0,0,.62))}
header.over-hero + #theme-toggle{color:#f3ecd9;border-color:rgba(243,236,217,.55)}
.brand{font-family:"STXingkai","华文行楷","Xingkai SC","Kaiti SC","STKaiti","KaiTi",serif;font-size:29px;font-weight:700;display:block;width:160px;color:var(--ink)}
.brand img{display:block}
.brand .bimg1{width:100%;height:auto;display:block}
.brand .bimg2{width:100%;height:auto;display:block;margin-top:4px}
.overseas-mark{display:table;align-self:center;margin:6px auto 0;padding:2px 10px 2px 13px;border:1px solid rgba(201,165,95,.85);border-radius:999px;background:rgba(10,20,31,.75);color:#f0d48a;font-size:11px;line-height:1.6;letter-spacing:.3em;font-family:"Songti SC","STSong",SimSun,serif;white-space:nowrap;text-shadow:0 1px 2px rgba(8,12,6,.9)}
html:not(.dark) .brand img{filter:invert(1) brightness(.85)}
nav{display:flex;gap:16px;align-items:center}
nav a{opacity:.92;font-family:"Songti SC","STSong",SimSun,serif;font-size:16.5px;font-weight:700;letter-spacing:2.5px;position:relative;color:var(--ink);padding:7px 13px;border:1px solid transparent;border-radius:999px;transition:border-color .25s ease,background .25s ease}
nav a .navimg{height:26px;width:auto;display:block}
html:not(.dark) nav a .navimg{filter:invert(1) brightness(.82)}
nav a:hover{opacity:1;border-color:rgba(201,165,95,.9);background:rgba(201,165,95,.22);box-shadow:0 0 0 1px rgba(201,165,95,.35),0 4px 14px rgba(0,0,0,.18)}
#theme-toggle{position:fixed;top:42px;right:max(4vw,20px);z-index:65;border:1px solid #b6a378;background:transparent;color:var(--ink);border-radius:999px;width:48px;height:32px;display:grid;place-items:center;padding:0;line-height:1;cursor:pointer}#theme-toggle svg{display:block}.theme-slot{width:48px;height:32px;flex:none}
#to-top{position:fixed;right:22px;bottom:22px;z-index:55;background:#c9a55f;color:#101f2c;border:0;border-radius:999px;padding:12px 17px;font-weight:700;box-shadow:0 10px 26px rgba(0,0,0,.3)}
.hero{position:relative;min-height:100svh;display:grid;place-items:center;text-align:center;overflow:hidden}
.hero .bg{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 35%;animation:kb 30s ease-in-out infinite alternate}
@keyframes kb{from{transform:scale(1.02)}to{transform:scale(1.06)}}
.hero::before{content:'';position:absolute;inset:0;background:linear-gradient(180deg,rgba(4,10,16,.34),rgba(4,10,16,0) 26%),radial-gradient(ellipse at 50% 42%,rgba(0,0,0,0) 30%,rgba(4,10,16,.38) 100%);z-index:1}
.hero .bg,.hero .rays,.hero .dust,.hero::before{-webkit-mask-image:linear-gradient(180deg,#000 74%,transparent 98%);mask-image:linear-gradient(180deg,#000 74%,transparent 98%)}
.hero .rays{position:absolute;inset:0;z-index:1;pointer-events:none;opacity:0;background:conic-gradient(from 180deg at 50% -12%,transparent 40%,rgba(255,214,120,.30) 47%,rgba(255,226,150,.42) 50%,rgba(255,214,120,.30) 53%,transparent 60%),conic-gradient(from 180deg at 50% -12%,transparent 30%,rgba(255,220,140,.20) 36%,transparent 43%),conic-gradient(from 180deg at 50% -12%,transparent 58%,rgba(255,220,140,.20) 64%,transparent 71%),radial-gradient(ellipse 62% 34% at 50% 0%,rgba(255,222,140,.5),transparent 70%);filter:blur(12px);animation:sway 11s ease-in-out infinite alternate,pulse 6.5s ease-in-out infinite alternate;transition:opacity 1.2s}
html:not(.dark) .hero .rays{opacity:.85}
@keyframes sway{from{transform:rotate(-1.6deg) scale(1.15)}to{transform:rotate(1.6deg) scale(1.15)}}
@keyframes pulse{from{filter:blur(12px) brightness(1)}to{filter:blur(12px) brightness(1.28)}}
.hero .dust{position:absolute;inset:0;z-index:1;pointer-events:none}
.hero .dust span{position:absolute;border-radius:50%;background:radial-gradient(circle,rgba(255,230,160,.95),rgba(255,230,160,0) 70%);animation:floatup linear infinite}
@keyframes floatup{from{transform:translateY(26px);opacity:0}18%{opacity:.9}82%{opacity:.7}to{transform:translateY(-120px);opacity:0}}
.hero-seal{position:absolute;top:86px;right:4vw;width:clamp(56px,7vw,92px);z-index:4;filter:drop-shadow(0 8px 22px rgba(0,0,0,.4))}
.hero .inner{position:relative;padding:120px 20px 90px;max-width:900px;z-index:3}
.hero h1{margin:10px 0 6px;line-height:1.1}
.hero h1 img{height:clamp(100px,16.5vw,168px);width:auto;max-width:88vw;filter:drop-shadow(0 6px 44px rgba(0,0,0,.55))}
html:not(.dark) .hero h1 img{filter:invert(1) brightness(.88) drop-shadow(0 0 26px rgba(255,236,170,.9))}
.title-img{display:block}
.part h2 .title-img{height:clamp(50px,7vw,80px);width:auto;max-width:100%;margin:0 auto}
html:not(.dark) .part h2 .title-img{filter:invert(1) brightness(.82)}
.board-hero h1 .title-img{height:clamp(58px,8.5vw,96px);width:auto;max-width:100%;margin:0 auto}
html:not(.dark) .board-hero h1 .title-img{filter:invert(1) brightness(.82)}
.hero .sub{position:relative;color:#f8f0d4;font-size:clamp(15.5px,2.05vw,19.5px);line-height:2.05;font-weight:500;background:linear-gradient(165deg,rgba(9,16,25,.78),rgba(9,16,25,.56));backdrop-filter:blur(9px) saturate(1.15);-webkit-backdrop-filter:blur(9px) saturate(1.15);border:1px solid rgba(230,197,120,.5);border-radius:16px;padding:30px 42px 24px;box-shadow:0 26px 60px rgba(0,0,0,.5),0 0 90px rgba(240,205,120,.10),inset 0 1px 0 rgba(255,240,200,.14);text-shadow:0 1px 2px rgba(8,12,6,.9)}
.hero .sub::before{content:'';position:absolute;inset:7px;border:1px solid rgba(230,197,120,.30);border-radius:10px;pointer-events:none}
.hero .sub .hl{position:relative;z-index:1}
.hero .sub .cnr{position:absolute;width:36px;height:36px;color:rgba(230,197,120,.9);pointer-events:none;z-index:2}
.hero .sub .cnr svg{width:100%;height:100%;display:block}
.hero .sub .cnr.tl{top:5px;left:5px}
.hero .sub .cnr.tr{top:5px;right:5px;transform:scaleX(-1)}
.hero .sub .cnr.bl{bottom:5px;left:5px;transform:scaleY(-1)}
.hero .sub .cnr.br{bottom:5px;right:5px;transform:scale(-1,-1)}
.hero .sub .lotus-chip{position:absolute;top:-14px;left:50%;transform:translateX(-50%);background:#0d1826;border:1px solid rgba(230,197,120,.55);border-radius:999px;padding:5px 13px 3px;line-height:0;z-index:3}
.hero .sub .lotus-chip svg{height:17px;width:auto;display:block}
.hero .sub .lotus-bg{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;pointer-events:none;opacity:.08;z-index:0}
.hero .sub .lotus-bg svg{height:225px;width:auto}
.hero .sub .hl:first-child{font-size:1.15em;font-weight:700;letter-spacing:.05em;color:#fdf6dd}
.hero .sub .hl span{color:#f0cd7d;font-weight:700}
.hero .sub .hl:last-child{font-size:.94em;letter-spacing:.22em;color:#eadfc0}
.hl{display:block}
.cta{margin-top:30px;display:flex;gap:14px;justify-content:center;flex-wrap:wrap}
.overseas-note{display:inline-block;margin:22px 0 0;padding:8px 22px 8px 26px;border:0;border-radius:999px;background:rgba(10,20,31,.72);backdrop-filter:blur(6px) saturate(1.1);-webkit-backdrop-filter:blur(6px) saturate(1.1);color:#f0d48a;font-size:13.5px;line-height:1.6;letter-spacing:.35em;font-family:"Songti SC","STSong",SimSun,serif;white-space:nowrap;text-shadow:0 1px 2px rgba(8,12,6,.9)}
@media(max-width:820px){.overseas-note{font-size:12.5px;padding:7px 18px 7px 22px;margin-top:18px}}
.btn{display:inline-block;border:1px solid #c9a55f;padding:13px 26px;border-radius:999px;background:rgba(10,20,31,.42);color:#f0d48a;font-weight:700;font-family:"Songti SC","STSong",SimSun,serif;letter-spacing:.1em;transition:transform .25s ease,filter .25s ease,background .25s ease}
.btn.ghost{background:rgba(10,20,31,.42);color:#f0d48a}
.btn:hover{transform:translateY(-2px);filter:brightness(1.07);background:rgba(201,165,95,.18)}
.scrollcue{display:inline-flex;align-items:center;gap:12px;margin-top:46px;padding:14px 30px;border:1px solid rgba(201,165,95,.75);border-radius:999px;background:rgba(10,20,31,.42);color:#f0d48a;font-size:17px;letter-spacing:6px;font-family:"Songti SC","STSong",SimSun,serif;font-weight:700;box-shadow:0 10px 30px rgba(0,0,0,.35);transition:transform .25s ease}
.scrollcue:hover{transform:translateY(-2px)}
.scrollcue .arr{animation:bob 1.8s ease-in-out infinite}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(5px)}}
main{max-width:1180px;margin:0 auto;padding:10px 22px 30px}
.intro{max-width:760px;margin:56px auto 0;text-align:center;position:relative;z-index:2}
.intro p{font-size:17.5px;line-height:2.1;color:var(--sub);font-family:"Songti SC","STSong",SimSun,serif}
.intro p.lede{position:relative;font-size:clamp(17px,2.3vw,20.5px);line-height:1.95;color:var(--ink);padding-top:30px}
.intro p.lede::after{content:'';position:absolute;top:7px;left:50%;transform:translateX(-50%);width:min(360px,72%);height:1px;background:linear-gradient(90deg,transparent,var(--line) 20%,var(--line) 80%,transparent)}
.intro p.lede::before{content:'◆';position:absolute;top:0;left:50%;transform:translateX(-50%);color:var(--gold);font-size:11px;background:var(--bg);padding:0 12px;z-index:1;line-height:1.4}
.searchbar{display:flex;flex-wrap:wrap;gap:10px;max-width:560px;margin:26px auto 0;position:relative}
.searchbar input{flex:1;padding:14px 18px;border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--ink);font-size:15px}
.searchbar button{border:1px solid #c9a55f;background:#c9a55f;color:#101f2c;border-radius:999px;padding:0 22px;font-weight:600}
.qchips{display:flex;gap:8px;flex-wrap:wrap;justify-content:center;align-items:center;margin-top:14px}
.qchips-lab{font-size:13px;color:var(--sub)}
.qchips button{border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:999px;padding:6px 14px;font-size:13.5px;cursor:pointer;transition:opacity .45s ease}
.qchips.fading button{opacity:0}
.qchips button:hover{border-color:var(--gold);color:var(--gold2)}
.sresults{max-width:680px;margin:14px auto 0;text-align:left}
.sresults .hit{display:block;padding:11px 14px;border:1px solid var(--line);border-radius:10px;margin-top:8px;background:var(--card)}
.sresults .hit b{font-weight:600}
.sresults .hit span{display:block;font-size:12.5px;color:var(--sub);margin-top:3px;line-height:1.6}
.sresults .hit mark{background:rgba(201,165,95,.35);color:inherit;border-radius:2px;padding:0 1px}
.sresults .hit-group-h{display:flex;justify-content:space-between;align-items:baseline;margin:14px 2px 0;padding-bottom:4px;border-bottom:1px solid var(--line);font-size:13px;font-weight:600;color:var(--gold2)}
.sresults .hit-group-n{font-weight:400;font-size:12.5px;color:var(--sub)}
.sresults .none{color:var(--sub);font-size:14px;text-align:center;padding:8px}
.sresults .qsugg{padding:6px 4px 4px;font-size:13.5px;line-height:1.9;color:var(--sub);text-align:left}
.sresults .qsugg-lab{display:block;font-weight:600;color:var(--ink);margin:8px 0 4px}
.sresults .qsugg button{border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:999px;padding:6px 14px;font-size:13.5px;cursor:pointer;margin:2px 4px 2px 0}
.sresults .qsugg button:hover{border-color:var(--gold);color:var(--gold2)}
.sresults .qsugg-link{display:block;margin-top:10px}
.sresults .qsugg-link a{color:var(--gold2)}
.sugg{flex:0 0 100%;min-width:0;background:var(--card);border:1px solid var(--line);border-radius:14px;box-shadow:0 18px 44px var(--shadow);padding:6px;text-align:left}
.sugg[hidden]{display:none}
.sugg .sg-row{display:flex;align-items:center;gap:8px;width:100%;text-align:left;background:none;border:0;color:var(--ink);font-size:14.5px;font-weight:400;padding:10px 12px;border-radius:9px;cursor:pointer;white-space:nowrap;overflow:hidden}
.sugg .sg-row .sg-t{overflow:hidden;text-overflow:ellipsis}
.sugg .sg-row:hover,.sugg .sg-row.on{background:var(--card2);color:var(--gold2)}
.sugg .sg-tag{margin-left:auto;font-size:12px;color:var(--sub);flex:none}
.sugg .sg-clear{display:block;width:100%;text-align:center;background:none;border:0;border-top:1px solid var(--line);color:var(--sub);font-size:12.5px;font-weight:400;padding:8px 12px 6px;margin-top:4px;cursor:pointer;border-radius:0}
.part{display:grid;grid-template-columns:1.15fr 1fr;gap:clamp(22px,4vw,54px);margin-top:110px;align-items:start;scroll-margin-top:84px;position:relative}
.part.flip{grid-template-columns:1fr 1.15fr}
.part ~ .part::after{content:'';position:absolute;top:-58px;left:50%;transform:translateX(-50%);width:min(430px,62%);height:1px;background:linear-gradient(90deg,transparent,rgba(201,165,95,.55),transparent)}
.artwrap{position:sticky;top:96px;z-index:1}.part .art{position:relative}.part .wm{display:none}
html:not(.dark) .part .wm{filter:invert(1) brightness(.85);opacity:.24}
.part.flip .wm{grid-column:2}
.part .art{position:relative;border-radius:18px;overflow:hidden;box-shadow:0 24px 60px var(--shadow);z-index:1;background:#0d1826;min-height:180px}
.part .art::after{content:'';position:absolute;inset:11px;border:1px solid rgba(240,212,138,.38);border-radius:9px;pointer-events:none}
.part .art img{display:block;width:100%;height:auto}
.reveal .art img{transform:scale(1.045);transition:transform 1.4s ease}
.reveal.in .art img{transform:scale(1)}
.part .art:hover img{transform:scale(1.03)}
.part .txt{align-self:center;position:relative;z-index:1}
.part .tag{display:inline-block;border:1px solid var(--gold);color:var(--gold2);background:var(--chip);border-radius:999px;padding:5px 13px;font-size:12px;letter-spacing:2px;font-weight:600}
.part .txt .tag{position:absolute;top:-12px;left:50%;transform:translateX(-50%);background:var(--card);white-space:nowrap;z-index:2}
.part h2{font-family:"STXingkai","华文行楷","Xingkai SC","Kaiti SC","STKaiti","KaiTi",serif;font-weight:600;font-size:clamp(42px,6vw,68px);letter-spacing:.06em;margin:16px 0 6px;line-height:1.15}
.part h2{text-align:center}
.part .plain{font-size:clamp(19px,2.6vw,24px);color:var(--gold2);line-height:1.6;font-family:"Songti SC",SimSun,serif;text-align:center}
.part .txt{border:1px solid var(--line);border-radius:18px;padding:clamp(32px,3.8vw,44px) clamp(24px,3.2vw,38px) clamp(24px,3.2vw,38px);background:var(--card);box-shadow:0 18px 44px var(--shadow)}
.part .art{box-shadow:0 0 0 1px var(--line),0 24px 60px var(--shadow)}
.part .desc{color:var(--sub);line-height:2;font-size:15.5px}
.part .desc .dropcap{float:left;height:52px;width:auto;margin:4px 10px 0 0}
html:not(.dark) .part .desc .dropcap{filter:invert(1) brightness(.82)}
.firstread{background:var(--card);border:1px solid var(--line);border-left:3px solid #c9a55f;border-radius:12px;padding:18px 20px;margin-top:20px;transition:transform .35s ease,border-color .35s ease,box-shadow .35s ease}
.firstread:hover{transform:translateY(-3px);border-color:rgba(201,165,95,.7);box-shadow:0 16px 36px var(--shadow)}
.firstread .lab{color:var(--gold2);font-size:12px;letter-spacing:2px;margin-bottom:8px;font-weight:600}
.firstread h3{margin:0 0 8px;font-size:18.5px;line-height:1.55}
.firstread p{margin:0;color:var(--sub);font-size:14px;line-height:1.85}
.casewall{margin-top:12px;display:flex;flex-wrap:wrap;gap:8px}
.casewall button{border:1px solid var(--line);background:var(--chip);color:var(--gold2);border-radius:999px;padding:7px 13px;font-size:13px;font-weight:600}
.casewall button.on{background:#f3e5bd;border-color:#c9a55f;color:#7c5c13}
html.dark .casewall button.on{background:#243843;color:#f0d48a}
.rot-fade{transition:opacity .45s ease}
.rot-fade.out{opacity:0}
.rot-open{margin-top:10px;background:none;border:0;color:var(--gold2);font-size:14.5px;padding:0;font-weight:600}
.doors{margin-top:20px;display:flex;gap:10px;flex-wrap:wrap;justify-content:center}
.doors a{border:1px solid var(--line);border-radius:999px;padding:9px 16px;font-size:13.5px;color:var(--gold2);background:var(--chip);font-weight:600}
.stage{position:relative;aspect-ratio:4/3;background:#183544;border-radius:10px;overflow:hidden;margin-top:10px}
.stage>button{position:absolute;inset:0;width:100%;height:100%;padding:0;border:0;background:#183544;cursor:pointer}
.stage>button img{width:100%;height:100%;object-fit:cover;display:block}
.stage .play{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:54px;height:54px;border-radius:50%;background:rgba(201,165,95,.94);color:#101f2c;display:grid;place-items:center;font-size:20px}
.stage iframe{width:100%;height:100%;border:0;display:block}
.vopen{margin:9px 2px 0;color:var(--sub);font-size:13.5px}
.vopen a{color:var(--gold2);text-decoration:underline;text-underline-offset:3px}
.vibechips{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}
.vibechips button{border:1px solid var(--line);background:var(--chip);color:var(--gold2);border-radius:999px;padding:7px 13px;font-size:13px;font-weight:600}
.vibechips button.on{background:#f3e5bd;border-color:#c9a55f;color:#7c5c13}
html.dark .vibechips button.on{background:#243843;color:#f0d48a}
.boardlist{margin-top:22px;border-top:1px solid var(--line)}
.boardlist .first{margin-top:16px}
.boardlist h4{margin:20px 0 4px;font-size:13px;letter-spacing:2px;color:var(--gold);font-weight:600}
.alist a{display:flex;justify-content:space-between;gap:14px;padding:10px 4px;border-bottom:1px solid var(--line);font-size:15px;line-height:1.6}
.alist a:hover{color:var(--gold2)}
.alist .tx{display:flex;flex-direction:column;gap:2px;min-width:0}
.alist .hook{color:var(--sub);font-size:13px;line-height:1.55}
.alist .vchip{cursor:pointer;display:inline-block;background:#a52a21;color:#fff;font-size:11px;line-height:1;padding:3px 8px;border-radius:999px;margin-left:8px;vertical-align:2px;white-space:nowrap;letter-spacing:1px}
.alist .d{color:var(--sub);font-size:12.5px;white-space:nowrap;padding-top:3px;text-align:right}
.route{margin-top:34px;border:1px solid var(--line);border-radius:18px;background:var(--card);padding:26px 28px 12px;box-shadow:0 18px 44px var(--shadow)}
.route h2{margin:0;font-family:"Songti SC","STSong",SimSun,serif;font-size:22px;text-align:center}
.route-intro{margin:8px 0 0;color:var(--sub);font-size:14px;line-height:1.8;text-align:center}
.route-list{margin:14px 0 0;padding:0;list-style:none}
.route-list a{display:flex;gap:12px;align-items:flex-start;padding:11px 4px;border-top:1px solid var(--line);font-size:16px;line-height:1.6}
.route-list a:hover{color:var(--gold2)}
.route-num{flex:none;width:26px;height:26px;margin-top:1px;border:1px solid var(--gold);border-radius:999px;color:var(--gold2);font-size:13px;line-height:24px;text-align:center}
.route-t{font-family:"Songti SC","STSong",SimSun,serif;font-weight:600}
.route-list a.done .route-t::after{content:" ✓";color:var(--gold2);font-size:13px}
.alist a.done .tx>span:first-child::after,.coll-list a.done .tx>span:first-child::after{content:" ✓";color:var(--gold2);font-weight:700}
.read-chip{flex:none;padding:5px 12px;border:1px solid rgba(201,165,95,.85);border-radius:999px;background:rgba(10,20,31,.72);color:#f0d48a;font-size:12px;line-height:1.6;letter-spacing:.12em;font-family:"Songti SC","STSong",SimSun,serif;white-space:nowrap;text-shadow:0 1px 2px rgba(8,12,6,.9)}
.readprog{max-width:560px;margin:30px auto 0;border:1px solid var(--line);border-radius:16px;background:var(--card);padding:18px 22px 16px;box-shadow:0 12px 30px var(--shadow);text-align:left}
.readprog-total{margin:0;font-size:16px;line-height:1.8;color:var(--ink)}
.readprog-total b{color:var(--gold2);font-size:19px}
.readprog-rows{margin-top:10px;display:grid;gap:8px}
.readprog-row{display:grid;grid-template-columns:76px minmax(0,1fr) 52px;gap:10px;align-items:center;font-size:13.5px}
.readprog-name{font-family:"Songti SC","STSong",SimSun,serif;font-weight:700;white-space:nowrap}
.readprog-bar{display:block;height:6px;border-radius:999px;background:var(--card2);border:1px solid var(--line);overflow:hidden}
.readprog-bar i{display:block;height:100%;width:0%;background:#c9a55f;border-radius:999px;transition:width .4s ease}
.readprog-count{text-align:right;color:var(--sub);font-size:12.5px;white-space:nowrap}
@media(max-width:820px){.read-chip{display:none}.readprog{padding:16px 18px 14px}.readprog-row{grid-template-columns:70px minmax(0,1fr) 48px}}
@media(max-width:820px){.route{padding:22px 18px 8px}.route-list a{font-size:15px}}
.colls{margin-top:110px;scroll-margin-top:84px}
.colls>h2{font-family:"Songti SC","STSong",SimSun,serif;font-size:clamp(24px,3.4vw,32px);text-align:center;margin:0 0 6px}
.coll{margin-top:22px;border:1px solid var(--line);border-radius:18px;background:var(--card);padding:26px 28px 12px;box-shadow:0 18px 44px var(--shadow)}
.coll h3{margin:0;font-family:"Songti SC","STSong",SimSun,serif;font-size:22px;text-align:center}
.coll-list{margin:14px 0 0;padding:0;list-style:none}
.coll-list a{display:block;padding:11px 4px;border-top:1px solid var(--line);font-size:16px;line-height:1.6}
.coll-list a:hover{color:var(--gold2)}
.coll-list .tx{display:flex;flex-direction:column;gap:2px;min-width:0}
.coll-list .hook{color:var(--sub);font-size:13px;line-height:1.55}
@media(max-width:820px){.coll{padding:22px 18px 8px}.coll-list a{font-size:15px}}
.more{display:inline-block;margin-top:16px;border:1px solid #c9a55f;color:var(--gold2);border-radius:999px;padding:10px 20px;font-size:14px;background:var(--chip)}
.library{scroll-margin-top:84px;margin:120px auto 0;max-width:1180px;border:1px solid var(--line);border-radius:18px;padding:clamp(26px,4vw,44px);background:linear-gradient(135deg,var(--card2),var(--card));display:grid;grid-template-columns:1.25fr 1fr;gap:26px;align-items:center}
.library h2{font-family:"Songti SC",SimSun,serif;font-size:clamp(24px,3.4vw,34px);margin:0 0 10px}
.library p{color:var(--sub);line-height:1.95;margin:0}
.library .years{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.library .years a{border:1px solid var(--line);border-radius:12px;padding:15px;text-align:center;background:var(--card)}
.library .years b{display:block;font-size:19px;margin-bottom:3px}
.library .years span{font-size:12px;color:var(--sub)}
.board-hero{max-width:1180px;margin:0 auto;padding:130px 22px 0;text-align:center}
.board-hero .board-art{background:#0d1826;width:min(880px,100%);max-height:330px;object-fit:cover;border-radius:18px;margin:24px auto 4px;display:block;box-shadow:0 24px 60px var(--shadow)}
.board-hero picture{display:block}
.topics-h1{font-family:"STXingkai","华文行楷","Xingkai SC","Kaiti SC","STKaiti","KaiTi",serif;font-size:clamp(42px,6vw,60px);margin:14px 0 6px}
.topic{margin:46px 0 8px}
.topic h2{font-family:"Songti SC","STSong",SimSun,serif;font-size:clamp(22px,3vw,28px);margin:0 0 4px}
.topic .tdesc{color:var(--sub);margin:0 0 8px;line-height:1.8}
.concept-h{font-family:"Songti SC","STSong",SimSun,serif;font-size:19px;margin:22px 0 2px}
.concept-h:first-of-type{margin-top:14px}
.concept-note{color:var(--sub);margin:0 0 4px;line-height:1.8;font-size:14px}
.board-hero p .nb,.topic .tdesc .nb{white-space:nowrap}
.board-hero h1{font-family:"STXingkai","华文行楷","Xingkai SC","Kaiti SC","STKaiti","KaiTi",serif;font-size:clamp(46px,7vw,76px);margin:14px 0 8px;letter-spacing:.06em}
.board-hero .plain{font-size:clamp(18px,2.4vw,23px);color:var(--gold2);font-family:"Songti SC",SimSun,serif;line-height:1.6}
.board-hero p{color:var(--sub);line-height:2;max-width:720px;margin:14px auto 0}
.board-main{max-width:900px;margin:0 auto;padding:26px 22px 20px}
.board-main .alist a{font-size:16.5px;padding:13px 4px}
footer{text-align:center;color:var(--sub);font-size:12.5px;padding:44px 10px 50px;position:relative}
.foot-echo{margin-top:8px;letter-spacing:.25em}
::selection{background:rgba(201,165,95,.32)}
html{scrollbar-color:rgba(201,165,95,.55) transparent}
::-webkit-scrollbar{width:10px;height:10px}
::-webkit-scrollbar-thumb{background:rgba(201,165,95,.45);border-radius:8px}
::-webkit-scrollbar-track{background:transparent}
.foot-orn{display:flex;align-items:center;gap:12px;justify-content:center;margin:0 auto 18px;color:#b3862c;max-width:420px}
.foot-orn i{flex:1;height:1px;background:linear-gradient(90deg,transparent,var(--line))}
.foot-orn i:last-child{background:linear-gradient(90deg,var(--line),transparent)}
html.dark .foot-orn{color:#e6c578}
.orn-div{display:flex;align-items:center;gap:14px;justify-content:center;max-width:760px;margin:26px auto 6px;padding:0 22px;color:#b3862c}
.orn-div i{flex:1;height:1px;background:linear-gradient(90deg,transparent,var(--line))}
.orn-div i:last-child{background:linear-gradient(90deg,var(--line),transparent)}
html.dark .orn-div{color:#e6c578}\n.partdiv{display:flex;align-items:center;gap:clamp(16px,2.6vw,40px);margin:clamp(28px,3.6vw,50px) 0 -34px;color:#b3862c}\nhtml.dark .partdiv{color:#e6c578}\n.pd-plate{flex:1 1 0;min-width:0;line-height:0}\n.pd-plate svg{width:100%;height:auto;display:block}\n.pd-plate.flip{transform:scaleX(-1)}\n.pd-wm{height:clamp(168px,18vw,236px);width:auto;opacity:.3;user-select:none}\nhtml:not(.dark) .pd-wm{filter:invert(1) brightness(.82);opacity:.34}\n@media(max-width:820px){.partdiv{display:none}}
.footwm{user-select:none}
.footwm img{height:clamp(80px,12vw,150px);width:auto;opacity:.16}
html:not(.dark) .footwm img{filter:invert(1) brightness(.85);opacity:.13}
.flinks{margin:14px 0 10px;display:flex;gap:10px;justify-content:center;flex-wrap:wrap}
.flinks a{border:1px solid var(--gold);color:var(--gold2);background:var(--chip);border-radius:999px;padding:9px 16px;font-size:13.5px}
dialog{max-width:720px;width:calc(100% - 32px);max-height:85vh;border:0;background:var(--card);padding:32px;color:var(--ink);border-radius:14px}
dialog::backdrop{background:rgba(9,18,28,.72)}
dialog p{line-height:2}
dialog .src{color:var(--sub);font-size:12.5px;border-top:1px solid var(--line);padding-top:10px}
#close{border:1px solid var(--line);background:transparent;color:var(--ink);border-radius:999px;padding:8px 15px}
.reveal{opacity:0;transform:translateY(26px);transition:opacity .9s ease,transform .9s ease;animation:revealSafe .8s ease 1.6s forwards}
@keyframes revealSafe{to{opacity:1;transform:none}}
.reveal.in{opacity:1;transform:none}
[hidden]{display:none!important}
a:focus-visible,button:focus-visible{outline:3px solid #aa8036;outline-offset:3px}
@media(prefers-reduced-motion:reduce){.hero .rays{animation:none}.scrollcue .arr{animation:none}.hero .bg{animation:none}.hero .dust span{animation:none}.reveal{transition:none;opacity:1;transform:none}}
@media(max-width:820px){.part,.part.flip{grid-template-columns:1fr}.part .art{position:static}.artwrap{position:static;order:-1}.part .wm,.part.flip .wm{display:block;position:absolute;top:-140px;bottom:auto;left:auto;right:10px;height:150px;transform:none;margin:0}.part .txt{text-align:center}.part .firstread{text-align:left}.part .doors{justify-content:center}.library{grid-template-columns:1fr;text-align:center}.brand{font-size:20px;width:134px}header{flex-wrap:wrap;row-gap:4px}nav{order:3;width:100%;flex-wrap:nowrap;justify-content:space-between;gap:6px;margin-top:2px}nav a{font-size:12.5px;letter-spacing:1px}nav a .navimg{height:19px;width:auto}.themebtn{margin-left:auto}header.over-hero{background:linear-gradient(180deg,rgba(8,12,18,.40),rgba(8,12,18,0))}.board-hero{padding-top:158px}.hero-seal{top:118px}.hero .sub{font-size:14.5px;padding:24px 18px 18px}}
@media(max-width:820px){nav a .navimg{height:17.5px}nav a{padding:5px 4px}#theme-toggle{position:fixed;top:15px;right:16px;margin:0}.theme-slot{display:none}}
.sutra-bg{position:fixed;inset:0;z-index:0;overflow:hidden;pointer-events:none;writing-mode:vertical-rl;font-family:"Songti SC","STSong",SimSun,serif;font-size:24px;line-height:2.4;letter-spacing:.4em;color:#1d1b16;opacity:.05}
html.dark .sutra-bg{color:#d9a441;opacity:.06}
html.sepia .sutra-bg{color:#6b4f2a;opacity:.05}
.board-hero,.orn-div,main,footer{position:relative;z-index:1}
@media print{:root,html.dark,html.sepia{--bg:#fff;--ink:#111;--sub:#333;--card:#fff;--card2:#fff;--line:#bbb;--gold:#555;--gold2:#333;--chip:#fff;--shadow:none}html,body{background:#fff!important;color:#111!important}body{background-image:none!important}header,#theme-toggle,#to-top,.sutra-bg,footer,dialog,.searchbar,.sugg,.scrollcue{display:none!important}h1,h2,h3{break-after:avoid;break-inside:avoid}p{orphans:3;widows:3}img,figure{break-inside:avoid;max-width:100%}}
'''
css += '''
/* p76 小按钮统一 + 手机四板块导航放大 */
.qchips button,.casewall button,.doors a,.vibechips button,.more,.flinks a{font:inherit;font-size:.92em;font-weight:400;padding:.35em 1em;border-radius:999px;border:1px solid currentColor;background:transparent;color:inherit;cursor:pointer;opacity:.85;text-decoration:none;display:inline-block}
.qchips button:hover,.casewall button:hover,.doors a:hover,.vibechips button:hover,.more:hover,.flinks a:hover{opacity:1;background:transparent;border-color:currentColor;color:inherit}
.vibechips button.on,html.dark .vibechips button.on{opacity:1;background:rgba(201,165,95,.18);border-color:currentColor;color:inherit}
#theme-toggle{border:1px solid currentColor;background:transparent;color:inherit;opacity:.85}
@media(max-width:820px){
  nav{flex-wrap:wrap;justify-content:flex-start;gap:4px}
  nav a{padding:5px 6px;flex:none}
  nav a .navimg{height:24px;width:auto;max-width:none}
}
'''
css += '''
/* p77 手机端：导航单行不叠标题、hero避让顶栏、底部不截、顶栏隐藏时日夜钮同步隐藏 */
#theme-toggle{padding:0;transition:transform .38s ease,opacity .38s ease}
#theme-toggle svg{margin:auto;flex:none}
header.hidden + #theme-toggle{transform:translateY(-90px);opacity:0;pointer-events:none}
@media(max-width:820px){
  header{padding:10px 12px;row-gap:2px}
  .brand{width:112px}
  nav{flex-wrap:nowrap;justify-content:space-between;gap:2px;margin-top:0}
  nav a{padding:4px 3px;flex:none}
  nav a .navimg{height:20px;width:auto;max-width:none}
  #theme-toggle{top:12px;right:12px}
  .hero .inner{padding:150px 16px 64px}
  .hero h1 img{height:88px}
  .hero-seal{top:150px;width:52px}
  .hero .sub{padding:22px 16px 18px}
  .scrollcue{margin-top:28px}
  .hero .bg,.hero .rays,.hero .dust,.hero::before{-webkit-mask-image:linear-gradient(180deg,#000 90%,transparent 99.5%);mask-image:linear-gradient(180deg,#000 90%,transparent 99.5%)}
}
'''
css+='''
/* p86 topics 混排徽标+入口：与展开/收起同套（透明底+currentColor描边+999圆角） */
.alist .mixrow{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:5px}
.alist .mixbadge{display:inline-block;padding:1px 9px;border:1px solid currentColor;border-radius:999px;background:transparent;font-size:11.5px;opacity:.75;white-space:nowrap}
.alist .mixchip{display:inline-block;padding:2px 12px;border:1px solid currentColor;border-radius:999px;background:transparent;font-size:12px;cursor:pointer;white-space:nowrap}
'''
css+='''
/* p94 阅读页跳到正文：与内容页 .skip 同款，键盘聚焦才现形，平时不可见 */
.skip{position:absolute;left:-9999px;top:auto;width:1px;height:1px;overflow:hidden}
.skip:focus{left:12px;top:12px;width:auto;height:auto;padding:9px 15px;background:var(--card);color:var(--gold2);border:1px solid var(--gold);border-radius:8px;z-index:9999;font-size:14px;text-decoration:none}
main:focus{outline:none}
'''
css+='''
/* p97 小点击目标达标：有视频签/故事按钮/混排签/视频外链高不足 24px，手机难点中；只加内边距不改配色字号 */
.alist .vchip{padding:7px 10px}
.rot-open{padding:6px 2px;min-height:32px}
.alist .mixchip{padding:6px 12px}
.vopen a{display:inline-block;padding:4px 0}
'''
(out/'reading.css').write_text(css,encoding='utf-8')
def article_href(article_id):
 e=entries.get(article_id)
 return (e['page']+'#'+article_id) if e else ('all.html#'+article_id)
LARK='https://u78zyhf3gaz.jp.larksuite.com/docx/QKYtdsvHzoH1aIxuGhrjD81EpWf'
# --- sutra-bg V1 (user-approved 2026-11-15): faint full-viewport sutra texture on subpages ---
import math as _sutra_math
_SUTRA_SRC={'board1':'如是我聞：一時，佛在舍衛國祇樹給孤獨園，與大比丘眾千二百五十人俱。爾時，世尊食時，著衣持鉢，入舍衛大城乞食。於其城中，次第乞已，還至本處。飯食訖，收衣鉢，洗足已，敷座而坐。','board2':'時，長老須菩提在大眾中即從座起，偏袒右肩，右膝著地，合掌恭敬而白佛言：「希有世尊！如來善護念諸菩薩，善付囑諸菩薩。世尊！善男子、善女人，發阿耨多羅三藐三菩提心，應云何住？云何降伏其心？」佛言：「善哉，善哉！須菩提！如汝所說：『如來善護念諸菩薩，善付囑諸菩薩。』汝今諦聽，當為汝說。善男子、善女人，發阿耨多羅三藐三菩提心，應如是住，如是降伏其心。」「唯然。世尊！願樂欲聞。」','board3':'佛告須菩提：「諸菩薩摩訶薩應如是降伏其心：『所有一切眾生之類，若卵生、若胎生、若濕生、若化生，若有色、若無色，若有想、若無想、若非有想非無想，我皆令入無餘涅槃而滅度之。』如是滅度無量、無數、無邊眾生，實無眾生得滅度者。何以故？須菩提！若菩薩有我相、人相、眾生相、壽者相，即非菩薩。','board4':'「復次，須菩提！菩薩於法應無所住行於布施，所謂不住色布施，不住聲、香、味、觸、法布施。須菩提！菩薩應如是布施，不住於相。何以故？若菩薩不住相布施，其福德不可思量。「須菩提！於意云何？東方虛空可思量不？」「不也，世尊！」「須菩提！南、西、北方，四維、上、下虛空可思量不？」「不也，世尊！」「須菩提！菩薩無住相布施，福德亦復如是不可思量。須菩提！菩薩但應如所教住。','topics':'爾時，無盡意菩薩即從座起，偏袒右肩，合掌向佛而作是言：「世尊！觀世音菩薩以何因緣名觀世音？」佛告無盡意菩薩：「善男子！若有無量百千萬億眾生受諸苦惱，聞是觀世音菩薩，一心稱名，觀世音菩薩即時觀其音聲，皆得解脫。若有持是觀世音菩薩名者，設入大火，火不能燒，由是菩薩威神力故。若為大水所漂，稱其名號，即得淺處。若有百千萬億眾生，為求金、銀、琉璃、車璩、馬瑙、珊瑚、虎珀、真珠等寶，入於大海。假使黑風吹其船舫，飄墮羅剎鬼國，其中若有，乃至一人，稱觀世音菩薩名者，是諸人等皆得解脫羅剎之難。以是因緣，名觀世音。若復有人臨當被害，稱觀世音菩薩名者，彼所執刀杖尋段段壞，而得解脫。若三千大千國土滿中夜叉、羅剎欲來惱人，聞其稱觀世音菩薩名者，是諸惡鬼尚不能以惡眼視之，況復加害。設復有人，若有罪、若無罪，杻械、枷鎖檢繫其身，稱觀世音菩薩名者，皆悉斷壞，即得解脫。若三千大千國土滿中怨賊，有一商主將諸商人，齎持重寶經過嶮路。其中一人作是唱言：『諸善男子！勿得恐怖！汝等應當一心稱觀世音菩薩名號。是菩薩能以無畏施於眾生。汝等若稱名者，於此怨賊當得解脫。』眾商人聞，俱發聲言：『南無觀世音菩薩。』稱其名故，即得解脫。「無盡意！觀世音菩薩摩訶薩威神之力，巍巍如是。若有眾生多於婬欲，常念恭敬觀世音菩薩，便得離欲。若多瞋恚，常念恭敬觀世音菩薩，便得離瞋。若多愚癡，常念恭敬觀世音菩薩，便得離癡。「無盡意！觀世音菩薩有如是等大威神力，多所饒益。是故眾生常應心念。若有女人，設欲求男，禮拜供養觀世音菩薩，便生福德智慧之男；設欲求女，便生端正有相之女。宿殖德本，眾人愛敬。「無盡意！觀世音菩薩有如是力。若有眾生恭敬禮拜觀世音菩薩，福不唐捐。是故眾生皆應受持觀世音菩薩名號。「無盡意！若有人受持六十二億恒河沙菩薩名字，復盡形供養飲食、衣服、臥具、醫藥。於汝意云何？是善男子、善女人，功德多不？」無盡意言：「甚多，世尊！」佛言：「若復有人受持觀世音菩薩名號，乃至一時禮拜、供養。是二人福，正等無異，於百千萬億劫不可窮盡。無盡意！受持觀世音菩薩名號，得如是無量無邊福德之利。」無盡意菩薩白佛言：「世尊！觀世音菩薩云何遊此娑婆世界？云何而為眾生說法？方便之力，其事云何？」佛告無盡意菩薩：「善男子！若有國土眾生應以佛身得度者，觀世音菩薩即現佛身而為說法；應以辟支佛身得度者，即現辟支佛身而為說法；應以聲聞身得度者，即現聲聞身而為說法；應以梵王身得度者，即現梵王身而為說法；應以帝釋身得度者，即現帝釋身而為說法；應以自在天身得度者，即現自在天身而為說法；應以大自在天身得度者，即現大自在天身而為說法；應以天大將軍身得度者，即現天大將軍身而為說法；應以毘沙門身得度者，即現毘沙門身而為說法；應以小王身得度者，即現小王身而為說法；應以長者身得度者，即現長者身而為說法；應以居士身得度者，即現居士身而為說法；應以宰官身得度者，即現宰官身而為說法；應以婆羅門身得度者，即現婆羅門身而為說法；應以比丘、比丘尼、優婆塞、優婆夷身得度者，即現比丘、比丘尼、優婆塞、優婆夷身而為說法；應以長者、居士、宰官、婆羅門婦女身得度者，即現婦女身而為說法；應以童男、童女身得度者，即現童男、童女身而為說法；應以天、龍、夜叉、乾闥婆、阿修羅、迦樓羅、緊那羅、摩睺羅伽、人非人等身得度者，即皆現之而為說法；應以執金剛身得度者，即現執金剛身而為說法。「無盡意！是觀世音菩薩成就如是功德，以種種形，遊諸國土，度脫眾生。是故汝等應當一心供養觀世音菩薩。是觀世音菩薩摩訶薩於怖畏急難之中能施無畏，是故此娑婆世界皆號之為施無畏者。」無盡意菩薩白佛言：「世尊！我今當供養觀世音菩薩。」即解頸眾寶珠、瓔珞，價直百千兩金，而以與之，作是言：「仁者！受此法施珍寶瓔珞。」時觀世音菩薩不肯受之。無盡意復白觀世音菩薩言：「仁者！愍我等故，受此瓔珞。」爾時佛告觀世音菩薩：「當愍此無盡意菩薩及四眾，天、龍、夜叉、乾闥婆、阿修羅、迦樓羅、緊那羅、摩睺羅伽、人非人等故，受是瓔珞。」即時觀世音菩薩愍諸四眾，及於天、龍、人非人等，受其瓔珞，分作二分，一分奉釋迦牟尼佛，一分奉多寶佛塔。「無盡意！觀世音菩薩有如是自在神力，遊於娑婆世界。」爾時無盡意菩薩以偈問曰：「世尊妙相具， 我今重問彼，佛子何因緣， 名為觀世音？具足妙相尊， 偈答無盡意：『汝聽觀音行， 善應諸方所，弘誓深如海， 歷劫不思議，侍多千億佛， 發大清淨願。我為汝略說， 聞名及見身，心念不空過， 能滅諸有苦。假使興害意， 推落大火坑，念彼觀音力， 火坑變成池。或漂流巨海， 龍魚諸鬼難，念彼觀音力， 波浪不能沒。或在須彌峯， 為人所推墮，念彼觀音力， 如日虛空住。或被惡人逐， 墮落金剛山，念彼觀音力， 不能損一毛。或值怨賊繞， 各執刀加害，念彼觀音力， 咸即起慈心。或遭王難苦， 臨刑欲壽終，念彼觀音力， 刀尋段段壞。或囚禁枷鎖， 手足被杻械，念彼觀音力， 釋然得解脫。呪詛諸毒藥， 所欲害身者，念彼觀音力， 還著於本人。或遇惡羅剎、 毒龍諸鬼等，念彼觀音力， 時悉不敢害。若惡獸圍遶， 利牙爪可怖，念彼觀音力， 疾走無邊方。蚖蛇及蝮蠍， 氣毒煙火燃，念彼觀音力， 尋聲自迴去。雲雷鼓掣電， 降雹澍大雨，念彼觀音力， 應時得消散。眾生被困厄， 無量苦逼身，觀音妙智力， 能救世間苦。具足神通力， 廣修智方便，十方諸國土， 無剎不現身。種種諸惡趣， 地獄鬼畜生，生老病死苦， 以漸悉令滅。真觀清淨觀， 廣大智慧觀，悲觀及慈觀， 常願常瞻仰。無垢清淨光， 慧日破諸闇，能伏災風火， 普明照世間。悲體戒雷震， 慈意妙大雲，澍甘露法雨， 滅除煩惱焰。諍訟經官處， 怖畏軍陣中，念彼觀音力， 眾怨悉退散。妙音觀世音， 梵音海潮音，勝彼世間音， 是故須常念，念念勿生疑。 觀世音淨聖，於苦惱死厄， 能為作依怙，具一切功德， 慈眼視眾生，福聚海無量， 是故應頂禮。』」爾時持地菩薩即從座起，前白佛言：「世尊！若有眾生聞是觀世音菩薩品自在之業、普門示現神通力者，當知是人功德不少。」佛說是普門品時，眾中八萬四千眾生，皆發無等等阿耨多羅三藐三菩提心。','vibe':'爾時，無盡意菩薩即從座起，偏袒右肩，合掌向佛而作是言：「世尊！觀世音菩薩以何因緣名觀世音？」佛告無盡意菩薩：「善男子！若有無量百千萬億眾生受諸苦惱，聞是觀世音菩薩，一心稱名，觀世音菩薩即時觀其音聲，皆得解脫。若有持是觀世音菩薩名者，設入大火，火不能燒，由是菩薩威神力故。若為大水所漂，稱其名號，即得淺處。若有百千萬億眾生，為求金、銀、琉璃、車璩、馬瑙、珊瑚、虎珀、真珠等寶，入於大海。假使黑風吹其船舫，飄墮羅剎鬼國，其中若有，乃至一人，稱觀世音菩薩名者，是諸人等皆得解脫羅剎之難。以是因緣，名觀世音。若復有人臨當被害，稱觀世音菩薩名者，彼所執刀杖尋段段壞，而得解脫。若三千大千國土滿中夜叉、羅剎欲來惱人，聞其稱觀世音菩薩名者，是諸惡鬼尚不能以惡眼視之，況復加害。設復有人，若有罪、若無罪，杻械、枷鎖檢繫其身，稱觀世音菩薩名者，皆悉斷壞，即得解脫。若三千大千國土滿中怨賊，有一商主將諸商人，齎持重寶經過嶮路。其中一人作是唱言：『諸善男子！勿得恐怖！汝等應當一心稱觀世音菩薩名號。是菩薩能以無畏施於眾生。汝等若稱名者，於此怨賊當得解脫。』眾商人聞，俱發聲言：『南無觀世音菩薩。』稱其名故，即得解脫。「無盡意！觀世音菩薩摩訶薩威神之力，巍巍如是。若有眾生多於婬欲，常念恭敬觀世音菩薩，便得離欲。若多瞋恚，常念恭敬觀世音菩薩，便得離瞋。若多愚癡，常念恭敬觀世音菩薩，便得離癡。「無盡意！觀世音菩薩有如是等大威神力，多所饒益。是故眾生常應心念。若有女人，設欲求男，禮拜供養觀世音菩薩，便生福德智慧之男；設欲求女，便生端正有相之女。宿殖德本，眾人愛敬。「無盡意！觀世音菩薩有如是力。若有眾生恭敬禮拜觀世音菩薩，福不唐捐。是故眾生皆應受持觀世音菩薩名號。「無盡意！若有人受持六十二億恒河沙菩薩名字，復盡形供養飲食、衣服、臥具、醫藥。於汝意云何？是善男子、善女人，功德多不？」無盡意言：「甚多，世尊！」佛言：「若復有人受持觀世音菩薩名號，乃至一時禮拜、供養。是二人福，正等無異，於百千萬億劫不可窮盡。無盡意！受持觀世音菩薩名號，得如是無量無邊福德之利。」無盡意菩薩白佛言：「世尊！觀世音菩薩云何遊此娑婆世界？云何而為眾生說法？方便之力，其事云何？」佛告無盡意菩薩：「善男子！若有國土眾生應以佛身得度者，觀世音菩薩即現佛身而為說法；應以辟支佛身得度者，即現辟支佛身而為說法；應以聲聞身得度者，即現聲聞身而為說法；應以梵王身得度者，即現梵王身而為說法；應以帝釋身得度者，即現帝釋身而為說法；應以自在天身得度者，即現自在天身而為說法；應以大自在天身得度者，即現大自在天身而為說法；應以天大將軍身得度者，即現天大將軍身而為說法；應以毘沙門身得度者，即現毘沙門身而為說法；應以小王身得度者，即現小王身而為說法；應以長者身得度者，即現長者身而為說法；應以居士身得度者，即現居士身而為說法；應以宰官身得度者，即現宰官身而為說法；應以婆羅門身得度者，即現婆羅門身而為說法；應以比丘、比丘尼、優婆塞、優婆夷身得度者，即現比丘、比丘尼、優婆塞、優婆夷身而為說法；應以長者、居士、宰官、婆羅門婦女身得度者，即現婦女身而為說法；應以童男、童女身得度者，即現童男、童女身而為說法；應以天、龍、夜叉、乾闥婆、阿修羅、迦樓羅、緊那羅、摩睺羅伽、人非人等身得度者，即皆現之而為說法；應以執金剛身得度者，即現執金剛身而為說法。「無盡意！是觀世音菩薩成就如是功德，以種種形，遊諸國土，度脫眾生。是故汝等應當一心供養觀世音菩薩。是觀世音菩薩摩訶薩於怖畏急難之中能施無畏，是故此娑婆世界皆號之為施無畏者。」無盡意菩薩白佛言：「世尊！我今當供養觀世音菩薩。」即解頸眾寶珠、瓔珞，價直百千兩金，而以與之，作是言：「仁者！受此法施珍寶瓔珞。」時觀世音菩薩不肯受之。無盡意復白觀世音菩薩言：「仁者！愍我等故，受此瓔珞。」爾時佛告觀世音菩薩：「當愍此無盡意菩薩及四眾，天、龍、夜叉、乾闥婆、阿修羅、迦樓羅、緊那羅、摩睺羅伽、人非人等故，受是瓔珞。」即時觀世音菩薩愍諸四眾，及於天、龍、人非人等，受其瓔珞，分作二分，一分奉釋迦牟尼佛，一分奉多寶佛塔。「無盡意！觀世音菩薩有如是自在神力，遊於娑婆世界。」爾時無盡意菩薩以偈問曰：「世尊妙相具， 我今重問彼，佛子何因緣， 名為觀世音？具足妙相尊， 偈答無盡意：『汝聽觀音行， 善應諸方所，弘誓深如海， 歷劫不思議，侍多千億佛， 發大清淨願。我為汝略說， 聞名及見身，心念不空過， 能滅諸有苦。假使興害意， 推落大火坑，念彼觀音力， 火坑變成池。或漂流巨海， 龍魚諸鬼難，念彼觀音力， 波浪不能沒。或在須彌峯， 為人所推墮，念彼觀音力， 如日虛空住。或被惡人逐， 墮落金剛山，念彼觀音力， 不能損一毛。或值怨賊繞， 各執刀加害，念彼觀音力， 咸即起慈心。或遭王難苦， 臨刑欲壽終，念彼觀音力， 刀尋段段壞。或囚禁枷鎖， 手足被杻械，念彼觀音力， 釋然得解脫。呪詛諸毒藥， 所欲害身者，念彼觀音力， 還著於本人。或遇惡羅剎、 毒龍諸鬼等，念彼觀音力， 時悉不敢害。若惡獸圍遶， 利牙爪可怖，念彼觀音力， 疾走無邊方。蚖蛇及蝮蠍， 氣毒煙火燃，念彼觀音力， 尋聲自迴去。雲雷鼓掣電， 降雹澍大雨，念彼觀音力， 應時得消散。眾生被困厄， 無量苦逼身，觀音妙智力， 能救世間苦。具足神通力， 廣修智方便，十方諸國土， 無剎不現身。種種諸惡趣， 地獄鬼畜生，生老病死苦， 以漸悉令滅。真觀清淨觀， 廣大智慧觀，悲觀及慈觀， 常願常瞻仰。無垢清淨光， 慧日破諸闇，能伏災風火， 普明照世間。悲體戒雷震， 慈意妙大雲，澍甘露法雨， 滅除煩惱焰。諍訟經官處， 怖畏軍陣中，念彼觀音力， 眾怨悉退散。妙音觀世音， 梵音海潮音，勝彼世間音， 是故須常念，念念勿生疑。 觀世音淨聖，於苦惱死厄， 能為作依怙，具一切功德， 慈眼視眾生，福聚海無量， 是故應頂禮。』」爾時持地菩薩即從座起，前白佛言：「世尊！若有眾生聞是觀世音菩薩品自在之業、普門示現神通力者，當知是人功德不少。」佛說是普門品時，眾中八萬四千眾生，皆發無等等阿耨多羅三藐三菩提心。'}
assert (len(_SUTRA_SRC['board1']),len(_SUTRA_SRC['board2']),len(_SUTRA_SRC['board3']),len(_SUTRA_SRC['board4']),len(_SUTRA_SRC['topics']))==(86,186,140,180,2498)
_SUTRA_TEXT={k:v*_sutra_math.ceil(4000/len(v)) for k,v in _SUTRA_SRC.items()}
def sutra_bg(key): return '<!-- sutra-bg V1 --><div class="sutra-bg" aria-hidden="true">'+_SUTRA_TEXT[key]+'</div>'
# p96: 给 <img> 补 width/height（本地图读文件头、ytimg 海报 480x360），浏览器据此预留宽高比、消除图片晚到时的版面跳动（CLS）
import struct as _struct, base64 as _b64
from pathlib import Path as _Path
from urllib.parse import urlsplit as _urlsplit, unquote as _unquote
def _img_size_bytes(d):
    try:
        if d[:8] == b'\x89PNG\r\n\x1a\n':
            return _struct.unpack('>II', d[16:24])
        if d[:6] in (b'GIF87a', b'GIF89a'):
            return _struct.unpack('<HH', d[6:10])
        if d[:4] == b'RIFF' and d[8:12] == b'WEBP':
            t = d[12:16]
            if t == b'VP8X':
                return (int.from_bytes(d[24:27], 'little') + 1, int.from_bytes(d[27:30], 'little') + 1)
            if t == b'VP8L':
                b0, b1, b2, b3 = d[21], d[22], d[23], d[24]
                return (((b1 & 0x3F) << 8 | b0) + 1, ((b3 & 0x0F) << 10 | b2 << 2 | b1 >> 6) + 1)
            if t == b'VP8 ':
                return (_struct.unpack('<H', d[26:28])[0] & 0x3FFF, _struct.unpack('<H', d[28:30])[0] & 0x3FFF)
        if d[:2] == b'\xff\xd8':
            i = 2
            while i + 9 < len(d):
                if d[i] != 0xFF:
                    i += 1; continue
                m = d[i + 1]
                if m in (0xC0, 0xC1, 0xC2):
                    h, w = _struct.unpack('>HH', d[i + 5:i + 9]); return (w, h)
                i += 2 + _struct.unpack('>H', d[i + 2:i + 4])[0]
    except Exception:
        pass
    return None
_IMG_DIMS_CACHE = {}
def _img_dims(page_html):
    def repl(m):
        tag = m.group(0)
        if ' width=' in tag and ' height=' in tag:
            return tag
        sm = re.search(r'src="([^"]+)"', tag)
        if not sm:
            return tag
        src = sm.group(1)
        if src not in _IMG_DIMS_CACHE:
            size = None
            if 'i.ytimg.com' in src and 'hqdefault' in src:
                size = (480, 360)
            elif src.startswith('data:') and ';base64,' in src:
                try:
                    size = _img_size_bytes(_b64.b64decode(src.split(';base64,', 1)[1][:4096]))
                except Exception:
                    size = None
            elif not src.startswith(('http://', 'https://')):
                p = _Path(_unquote(_urlsplit(src).path))
                if p.is_file():
                    with open(p, 'rb') as fh:
                        size = _img_size_bytes(fh.read(65536))
            _IMG_DIMS_CACHE[src] = size
        size = _IMG_DIMS_CACHE[src]
        if not size:
            return tag
        wm = re.search(r' width="(\d+)"', tag)
        if wm:
            return tag[:-1] + ' height="%d">' % round(int(wm.group(1)) * size[1] / size[0])
        return tag[:-1] + ' width="%d" height="%d">' % size
    return re.sub(r'<img\b[^>]*>', repl, page_html)

def shell(title,body,home=False,sutra=None,path=''):
 seo=''
 if True:
  canonical='https://oceanwards.com/'+path
  ld=json.dumps({'@context':'https://schema.org','@type':'WebSite','name':'归海录 · 志远行空','url':canonical,'description':'归海录：志远行空的公开分享与 YouTube 视频讲法合集','inLanguage':'zh-CN'},ensure_ascii=False)
  seo=('<link rel="canonical" href="'+canonical+'">'
       '<meta property="og:url" content="'+canonical+'">'
       '<meta property="og:image" content="https://oceanwards.com/cover.jpg">'
       '<meta name="twitter:card" content="summary_large_image">'
       '<meta name="theme-color" media="(prefers-color-scheme: light)" content="#f3ecd9">'
       '<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#0a141f">'
       '<link rel="manifest" href="manifest.json">'
       '<link rel="alternate" type="application/atom+xml" title="归海录" href="feed.xml">'
       '<meta property="og:locale" content="zh_CN">'
       +(('<script type="application/ld+json">'+ld+'</script>') if home else ''))
 navp='' if home else 'index.html'
 nav=''.join(f'<a href="{navp}#part{b["n"]}" aria-label="{b["name"]}"><img class="navimg" src="{NAVTITLES[b["n"]]}" alt="{b["name"]}"></a>' for b in BOARDS)
 return _img_dims('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
 '<title>'+esc(title)+'</title>'
 f'<link rel="icon" type="image/png" href="{FAVICON}">'
 f'<meta name="description" content="{SITEDESC.format(n=len(entries))}">'
 f'<meta property="og:type" content="website"><meta property="og:site_name" content="归海录"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{SITEDESC.format(n=len(entries))}">'
 +seo+
 '<script>try{var t=localStorage.getItem(\'ghl_theme\');if(t===\'dark\')document.documentElement.classList.add(\'dark\');else if(t===\'sepia\')document.documentElement.classList.add(\'sepia\');else if(!t&&window.matchMedia(\'(prefers-color-scheme: dark)\').matches)document.documentElement.classList.add(\'dark\')}catch(e){}</script>'
 '<link rel="stylesheet" href="reading.css?v=20261221p97">'+analytics_head()+'</head><body>'
 +'<a class="skip" href="#main-content">跳到正文</a>'
 +(sutra_bg(sutra) if sutra else '')+
 f'<header><a class="brand" href="index.html" aria-label="归海录 首页"><img class="bimg1" src="{TITLE_GUIHAI}" alt="归海录">'
 f'<img class="bimg2" src="{TITLE_SUB}" alt="志远行空·讲课整理">'+('' if home else '<span class="overseas-mark">海外发布</span>')+'</a>'
 '<nav>'+nav+'<a href="all.html" aria-label="资料库"><img class="navimg" src="'+NAVLIB+'" alt="资料库"></a><span class="read-chip" id="read-chip">已读 0/'+str(len(entries))+'</span><span class="theme-slot" aria-hidden="true"></span></nav></header><button id="theme-toggle" type="button" aria-label="切换晚上模式"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg></button>'
 +body+
 f'<footer><div class="foot-orn"><i></i>'+_LOTUS_CC+'<i></i></div>'+f'<div class="footwm" aria-hidden="true"><img src="{TITLE_GUIHAI}" alt="" width="220" loading="lazy"></div><div class="flinks"><a href="'+LARK+'" target="_blank" rel="noopener">📿 归海录 · Lark 源文档</a></div>归海录 · 志远行空公开分享整理'+('' if not home else '<div class="foot-echo">本站在海外发布</div>')+'</footer>'
 '<button id="to-top" type="button" aria-label="回到顶部" hidden>↑ 顶部</button>'
 '<dialog id="reader"><button id="close" type="button">关闭阅读 ×</button><h2 id="reader-title"></h2><div id="reader-body"></div><p class="src">这里是故事梗概，完整原文在资料库里。</p></dialog>'
 '<script src="reading.js?v=20261225p101"></script></body></html>')
# p86 topics 混排媒体映射（与 main.v5.js p71 M 同源：[视频id, o原音/t朗读]）
MEDIA={"ghl-000001":["MYvtQoh1RwU","o"],"ghl-000002":["0V8OzZVaX_c","o"],"ghl-000003":["oodtyxwu8Go","o"],"ghl-000004":["j-e46RH8LGk","o"],"ghl-000005":["gLwxKXvXQws","o"],"ghl-000006":["xHdYJWUKCw8","o"],"ghl-000007":["Qd9ul3e5-os","o"],"ghl-000008":["Ao-W1XvKz1c","o"],"ghl-000009":["_dKa5E6qq0Q","o"],"ghl-000011":["gFXCnoNw6BA","o"],"ghl-000012":["","t"],"ghl-000013":["xvRbE16qPY8","o"],"ghl-000014":["FtAhiJdn9TQ","o"],"ghl-000015":["t7FUyb43x_M","o"],"ghl-000016":["","t"],"ghl-000017":["e20PrGr1pgk","o"],"ghl-000018":["KwmuMHqPjn8","o"],"ghl-000019":["H3nK8JGzL9M","o"],"ghl-000020":["iXIYN3CbFlM","o"],"ghl-000021":["diXg7WX2K3o","o"],"ghl-000022":["","t"],"ghl-000023":["","t"],"ghl-000024":["","t"],"ghl-000025":["","t"],"ghl-000026":["","t"],"ghl-000027":["qgRiZrp1VQM","o"],"ghl-000028":["kvfj6CElqlU","o"],"ghl-000029":["ucmQoIkw4rE","o"],"ghl-000030":["PNAEQyRmvJs","o"],"ghl-000031":["MyWzroX5jN4","o"],"ghl-000032":["XzNdn3wjAM0","o"],"ghl-000033":["AdbCVWVqGD4","o"],"ghl-000034":["ZBOxZFOXOAQ","o"],"ghl-000035":["R917BzrEeNQ","o"],"ghl-000036":["","t"],"ghl-000037":["BSzOnhRT8u4","o"],"ghl-000038":["xgSOBLgX2LI","o"],"ghl-000039":["","t"],"ghl-000040":["","t"],"ghl-000041":["","t"],"ghl-000042":["","t"],"ghl-000043":["","t"],"ghl-000044":["wk7XhVi43hA","o"],"ghl-000045":["UvKZxKs8vbg","o"],"ghl-000046":["RPyT1WYxhX8","o"],"ghl-000047":["","t"],"ghl-000048":["","t"],"ghl-000049":["","t"],"ghl-000050":["","t"],"ghl-000051":["vT7D46KLEm0","o"],"ghl-000052":["","t"],"ghl-000053":["","t"],"ghl-000054":["","t"],"ghl-000055":["rpkxMau0c_8","o"],"ghl-000056":["nmsKG09zDDI","o"],"ghl-000057":["","t"],"ghl-000058":["","t"],"ghl-000059":["","t"],"ghl-000060":["","t"],"ghl-000061":["","t"],"ghl-000062":["","t"],"ghl-000063":["","t"],"ghl-000064":["","t"],"ghl-000065":["","t"],"ghl-000067":["AOh1DKV0DVo","o"],"ghl-000068":["7I8kx-lNqAg","o"],"ghl-000069":["WL5QpvANQj4","o"],"ghl-000070":["LRcvWenpnNk","o"],"ghl-000071":["SGoy7PJOfv8","o"],"ghl-000073":["yP89fquF_oA","o"],"ghl-000074":["LoT1VDKD64k","o"],"ghl-000075":["lDp0i0r8dm8","o"],"ghl-000076":["tHXRYYDDubw","o"],"ghl-000077":["vPjEO3YI_TQ","o"],"ghl-000078":["-ZauO2yGaCc","o"],"ghl-000079":["v3plaR7rzKY","o"],"ghl-000080":["7aTU7SKxAMw","o"],"ghl-000081":["3Qyy_azhfP4","o"],"ghl-000082":["BsylJIw5YV4","o"],"ghl-000083":["QtungZDBzRc","o"],"ghl-000084":["c8jU5hiNtf4","o"],"ghl-000085":["TPAdRuRyuv8","o"],"ghl-000086":["lojbnsVUl20","o"],"ghl-000087":["vrtMdOQF7xY","o"],"ghl-000088":["tFGJ2gKQeng","o"],"ghl-000089":["FkvFbabvrsQ","o"],"ghl-000090":["uqBZMS_0P-I","o"],"ghl-000091":["dNZUQS_nK1U","o"],"ghl-000092":["c-uG7bx6zu0","o"],"ghl-000093":["kBRduupmdmI","o"],"ghl-000094":["byssCfXa4Y0","o"],"ghl-000095":["xYqjsCfPfSQ","o"],"ghl-000096":["wnNwo4zNnQU","o"],"ghl-000097":["H7aRGi6lRj8","o"],"ghl-000098":["oVsZgyojhmk","o"],"ghl-000099":["PYb92OZjfTI","o"],"ghl-000100":["WJzShzUYRlk","o"],"ghl-000101":["HzqWfYU_itQ","o"],"ghl-000102":["Y0QE2a6p6CI","o"],"ghl-000103":["8y_KBC49ND0","o"],"ghl-000104":["lwqzgzG3MXE","o"],"ghl-000105":["mooU3r_zFpQ","o"],"ghl-000106":["q7YjiSHoWsA","o"],"ghl-000107":["esEFAfuTEIc","o"],"ghl-000108":["bGq34rC8JYU","o"],"ghl-000109":["oEbRfVs-bdI","o"],"ghl-000110":["7fk-qa2Md6A","o"],"ghl-000111":["LOutE_kILEE","o"],"ghl-000112":["eN4DXMjEL80","o"],"ghl-000113":["t1DZXmSCrwc","o"],"ghl-000114":["aYGgmaRIrNk","o"],"ghl-000115":["AvdxQoFkU2Y","o"],"ghl-000116":["q9aQ6A9daZo","o"],"ghl-000117":["KZHUhaGU1r0","o"],"ghl-000118":["ihDmV6urooE","o"],"ghl-000120":["nH8SIOFS06k","o"],"ghl-000122":["k1NJDMpE4zg","o"],"ghl-000123":["yS_JJtXqLas","o"],"ghl-000124":["aQ26r5rQw0Y","o"],"ghl-000125":["q2C8r1y0usA","o"],"ghl-000126":["3p15UhbFH2U","o"],"ghl-000127":["v3dKR_XRJH0","o"],"ghl-000128":["e8T5J5oYjlM","o"],"ghl-000129":["zIvjLMaKIUw","o","ghl-000130"],"ghl-000130":["szx03ij9gks","o","ghl-000129"]}
R2A='https://pub-b829187d2f4144bf9b42b746b99805b6.r2.dev/'
def mixrow(eid):
 if eid not in MEDIA:return ''
 vid,typ,*_ov=MEDIA[eid];_aud=_ov[0] if _ov else eid
 badge='有视频 · 可听' if vid else '可听'
 audio=R2A+_aud+('.mp3' if typ=='o' else '_tts.mp3')
 h=f'<span class="mixrow"><span class="mixbadge">{badge}</span>'
 h+=f'<span class="mixchip" role="link" tabindex="0" data-open="{audio}">▶ 听音频</span>'
 if vid:h+=f'<span class="mixchip" role="link" tabindex="0" data-open="https://www.youtube.com/watch?v={vid}">▶ 看视频</span>'
 return h+'</span>'
def alist_rows(es,mix=False):
 rows=''
 for e in es:
  meta_line=f'{esc(e["date"])}<br>约 {e["mins"]} 分钟' if e['date'] else f'约 {e["mins"]} 分钟'
  chip=('<span class="vchip" data-v="'+article_href(e["id"])+'-video" role="link" tabindex="0">▶ 有视频</span>') if 'video' in e else ''
  rows+=f'<a href="{article_href(e["id"])}"><span class="tx"><span>{esc(e["title"])}{chip}</span><span class="hook">{esc(e["hook"])}</span>{mixrow(e["id"]) if mix else ""}</span><span class="d">{meta_line}</span></a>'
 return rows
def rotator(start):
 return (f'<div data-rot data-start="{start}"><div class="lab">故事案例 · 一则接一则随机播</div>'
 '<h3 class="rot-title rot-fade"></h3><p class="rot-intro rot-fade"></p>'
 '<button class="rot-open" type="button">看看这个故事 →</button>'
 '<div class="casewall"></div></div>')
vibes=json.loads((src/'vibe_cards.json').read_text(encoding='utf-8'))['cards']
vibes=sorted((c for c in vibes if c.get('status')=='published' and c.get('youtube_url')),key=lambda x:x['published_at'])
clips=json.loads((src/'video_cards.json').read_text(encoding='utf-8'))['cards']
clips=sorted((c for c in clips if c.get('status')=='published' and c.get('youtube_url')),key=lambda x:x['published_at'],reverse=True)
# 文章↔Vibe视频对照（逐条按标题/正文核对后写死；新增视频先核对再加行，勿自动猜配）
VIDEO_MAP={'ghl-000018':('li_zfTRp690','卡车司机理论'),'ghl-000004':('jvRbI_nnxxM','聪明人走进死局'),'ghl-000022':('boVkmwiauS4','人生如棋，别做那个臭棋篓子'),'ghl-000026':('q6wj4WzT1XE','选择大于努力')}
_vibe_urls={c['youtube_url'].rsplit('/',1)[-1] for c in vibes}
for _eid,(_vid,_vt) in VIDEO_MAP.items():
 assert _vid in _vibe_urls,'VIDEO_MAP video not in published vibe cards: '+_vid
 assert _eid in entries,'VIDEO_MAP unknown article: '+_eid
 entries[_eid]['video']=(_vid,_vt)
def vid_of(c):return c['youtube_url'].rstrip('/').split('/')[-1].split('?')[0]
def poster_of(c):
 v=vid_of(c)
 return c.get('poster') or ('https://i.ytimg.com/vi/'+v+'/hqdefault.jpg')
# p17 失效兜底：外站海报（i.ytimg.com）加载失败时换成本地归海印章，不留破图；data-fb 防兜底图自身失败时死循环。
POSTER_FB=' onerror="if(!this.dataset.fb){this.dataset.fb=1;this.src=\''+SEAL_WIDE_IMG+'\'}"'
def video_block():
 c=clips[0];v=vid_of(c)
 return ('<div class="lab">讲课原声 · 先听一段</div>'
 f'<h3>《{esc(c["title"])}》· 志远行空原声</h3><p>{esc(c.get("description",""))}</p>'
 f'<div class="stage" id="clip-stage"><button type="button" data-video="{v}" aria-label="播放：{esc(c["title"])}"><img src="{poster_of(c)}" alt="" loading="lazy"{POSTER_FB}><span class="play">▶</span></button></div>'
 f'<p class="vopen">这里播不了的话，<a href="https://youtu.be/{v}" target="_blank" rel="noopener">去 YouTube 看这一条 ↗</a></p>')
def vibe_block():
 c0=vibes[0];v0=vid_of(c0)
 chips=''.join(f'<button type="button" data-vibe="{vid_of(c)}" data-t="{esc(c["title"])}"{" class=\"on\"" if i==0 else ""}>《{esc(c["title"])}》</button>' for i,c in enumerate(vibes))
 return ('<div class="lab">知识大赏 · 小动画</div>'
 f'<h3 id="vibe-title">《{esc(c0["title"])}》</h3>'
 f'<div class="stage" id="vibe-stage"><button type="button" data-video="{v0}" aria-label="播放：{esc(c0["title"])}"><img src="{poster_of(c0)}" alt="" loading="lazy"{POSTER_FB}><span class="play">▶</span></button></div>'
 f'<p class="vopen">这里播不了的话，<a id="vibe-open" href="https://youtu.be/{v0}" target="_blank" rel="noopener">去 YouTube 看这一条 ↗</a></p>'
 f'<div class="vibechips">{chips}</div>')
def first_block(b):
 if b['n']==1:return rotator(3)
 if b['n']==2:return rotator(5)
 if b['n']==3:return video_block()
 return vibe_block()
def doors(b):
 if b['n']==1:return '<a href="#part1" data-shuffle>换一则案例</a><a href="#library">本部原文（资料库）</a>'
 if b['n']==2:return '<a href="#part2" data-shuffle>换一则案例</a><a href="#part3">听一段原声</a>'
 if b['n']==3:return '<a href="#part3" data-replay>再播一遍</a><a href="clips.html">切片合集</a>'
 return '<a href="#library">本部原文（资料库）</a><a href="#part1">回到第一部</a>'
def part_section(b):
 es=board_entries(b['n'])
 fe=entries[b['first']]
 fechip=('<span class="vchip" data-v="'+article_href(fe["id"])+'-video" role="link" tabindex="0">▶ 有视频</span>') if 'video' in fe else ''
 prev=[e for e in es if e['id']!=b['first']][:5]
 blist=('<div class="boardlist"><h4>本部文章 · 共 '+str(len(es))+' 篇</h4>'
 f'<div class="alist"><a href="{article_href(fe["id"])}"><span>从这一篇开始 · {esc(fe["title"])}{fechip}</span></a>'
 +alist_rows(prev)+'</div>'
 f'<a class="more" href="board{b["n"]}.html">本部全部 {len(es)} 篇 →</a></div>')
 txt=(f'<div class="txt"><span class="tag">第{b["cn"]}部</span><h2><img class="title-img" src="{TITLES[b["n"]]}" alt="{b["name"]}" loading="lazy"></h2>'
 f'<div class="plain">{b["plain"]}</div><p class="desc"><img class="dropcap" src="{TITLE_ZHE}" alt="" loading="lazy">{b["desc"][1:]}</p>'
 f'<div class="firstread">{first_block(b)}</div>'
 f'<div class="doors">{doors(b)}</div>{blist}</div>')
 art=f'<div class="artwrap"><div class="art"><img src="{b["img"]}" alt="{b["name"]}" loading="lazy"></div></div><img class="wm" src="{WMIMG[b["n"]]}" alt="" aria-hidden="true" loading="lazy">'
 inner=(txt+art) if b['n']%2==0 else (art+txt)
 cls='part flip reveal' if b['n']%2==0 else 'part reveal'
 return f'<section class="{cls}" id="part{b["n"]}">'+inner+'</section>'
_LOTUS_CC='<svg width="22" height="18" viewBox="0 0 64 52" fill="none" stroke="currentColor" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"><path d="M32 6 C39 17 39 27 32 37 C25 27 25 17 32 6 Z"/><path d="M15 13 C23 19 25 29 23 38 C15 34 11 23 15 13 Z"/><path d="M49 13 C41 19 39 29 41 38 C49 34 53 23 49 13 Z"/><path d="M3 25 C11 27 15 33 16 40 C9 40 4 34 3 25 Z"/><path d="M61 25 C53 27 49 33 48 40 C55 40 60 34 61 25 Z"/><path d="M8 44 C20 49 44 49 56 44"/></svg>'
ORN_DIV='<div class="orn-div" aria-hidden="true"><i></i>'+_LOTUS_CC+'<i></i></div>'
_PD_PLATE='<svg viewBox="0 0 560 120" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="0" y1="57" x2="118" y2="57" stroke-width="1.4" opacity=".55"/><line x1="0" y1="64" x2="118" y2="64" stroke-width=".8" opacity=".35"/><path d="M138 51 l9 9 -9 9 -9 -9 Z" fill="currentColor" stroke="none" opacity=".85"/><circle cx="222" cy="60" r="31" stroke-width="2.2"/><path d="M222 29 V91 M191 60 H253 M200 38 L244 82 M244 38 L200 82" stroke-width="1.6"/><circle cx="222" cy="60" r="7" stroke-width="2"/><g transform="translate(322,33)" stroke-width="3"><path d="M32 6 C39 17 39 27 32 37 C25 27 25 17 32 6 Z"/><path d="M15 13 C23 19 25 29 23 38 C15 34 11 23 15 13 Z"/><path d="M49 13 C41 19 39 29 41 38 C49 34 53 23 49 13 Z"/><path d="M3 25 C11 27 15 33 16 40 C9 40 4 34 3 25 Z"/><path d="M61 25 C53 27 49 33 48 40 C55 40 60 34 61 25 Z"/><path d="M8 44 C20 49 44 49 56 44"/></g><g transform="translate(428,26) scale(1.55)" stroke-width="1.8"><path d="M18.5 18.5 q6.5 0 6.5 6.5 q0 5.5 -5.5 5.5 q-4.5 0 -4.5 -4.5 q0 -3.5 3.5 -3.5"/></g><path d="M492 51 l9 9 -9 9 -9 -9 Z" fill="currentColor" stroke="none" opacity=".85"/><line x1="512" y1="57" x2="560" y2="57" stroke-width="1.4" opacity=".55"/><line x1="512" y1="64" x2="560" y2="64" stroke-width=".8" opacity=".35"/></svg>'
def part_divider(b):
    return f'<div class="partdiv" aria-hidden="true"><span class="pd-plate">{_PD_PLATE}</span><img class="pd-wm" src="{WMIMG[b["n"]]}" alt="" loading="lazy"><span class="pd-plate flip">{_PD_PLATE}</span></div>'
def route_section(b):
 lis=''
 for i,rid in enumerate(ROUTE_MAP[b['n']],1):
  e=entries[rid]
  lis+=f'<li><a href="{article_href(rid)}" data-route-id="{rid}"><span class="route-num">{i}</span><span class="route-t">{esc(e["title"])}</span></a></li>'
 return ('<section class="route" aria-label="入门先读"><h2>入门先读</h2>'
 '<p class="route-intro">第一次来这一部，按这个顺序读，从入门到进阶。</p>'
 f'<ol class="route-list">{lis}</ol></section>')
def collection_section():
 secs=''
 for c in COLLECTIONS:
  lis=''
  for rid,hook in c['items']:
   e=entries[rid]
   lis+=f'<li><a href="{article_href(rid)}"><span class="tx"><span>{esc(e["title"])}</span><span class="hook">{esc(hook)}</span></span></a></li>'
  secs+=f'<section class="coll"><h3>{esc(c["name"])}</h3><ol class="coll-list">{lis}</ol></section>'
 return ('<section class="colls" aria-label="人生问题合集"><h2>人生问题合集</h2>'
 f'{secs}</section>')
def board_page(b):
 assert ''.join(BOARD_DESC_SEGS[b['n']])==b['desc'], 'desc segs drifted'
 es=board_entries(b['n'])
 body=(f'<section class="board-hero"><span class="tag">第{b["cn"]}部</span><h1><img class="title-img" src="{TITLES[b["n"]]}" alt="{b["name"]}"></h1>'
 f'<picture><source media="(min-width:821px)" srcset="{b["banner"]}"><img class="board-art" src="{b["img"]}" alt="" loading="lazy"></picture>'
 f'<div class="plain">{b["plain"]}</div><p>{nb_segs(BOARD_DESC_SEGS[b["n"]])}</p>'
 f'<p>本部共 {len(es)} 篇：有视频版的排在前面，其余按时间从新到旧，点开就是完整原文。</p></section>'+ORN_DIV+
 f'<main class="board-main" id="main-content" tabindex="-1"><div class="alist">{alist_rows(es)}</div>'+route_section(b)+
 '<p style="margin-top:26px"><a class="more" href="index.html">← 回到首页</a> <a class="more" href="all.html">完整资料库 →</a></p></main>')
 return shell(f'归海录 · {b["name"]}',body,sutra='board%d'%b['n'],path='board%d.html'%b['n'])
PROBLEMS=[
 {'name':'钱和生意','desc':'赚钱、花钱、做生意栽过跟头，先看看这笔账在讲什么。','kw':['钱','财','生意','经商','创业','投资','股票','赚钱','老板','财富']},
 {'name':'工作和前途','desc':'换工作、考学、走仕途，卡住的时候先看清局势再动。','kw':['工作','职业','事业','跳槽','职场','上班','考试','高考','体制','当官','行业','转行','辞职','中年危机','适合干什么']},
 {'name':'家人和关系','desc':'父母、孩子、夫妻之间过不去的坎，先看看别人的故事。','kw':['父母','孩子','夫妻','婚姻','家庭','亲子','婆婆','子女','儿女']},
 {'name':'身体和心里','desc':'身体出了问题、心静不下来，讲清背后的道理再谈怎么办。','kw':['身体','生病','健康','癌症','医院','焦虑','失眠','情绪','脾气','抑郁']},
 {'name':'命运和选择','desc':'站在岔路口不知道怎么选，先看懂这盘棋再落子。','kw':['命运','改命','运气','选择','算命','占卜','八字','风水','大运','命里']},
]
def problem_entries(p):
 scored=[]
 for e in entries.values():
  th=sum(1 for k in p['kw'] if k in e['title'])
  tx=len({k for k in p['kw'] if k in e['text']})
  lead=len({k for k in p['kw'] if k in e['text'][:600]})
  s=3*th+tx
  if s>=3 and (th>=1 or s>=5):scored.append((s+lead,e['date'] or '0000',e))
 scored.sort(key=lambda x:(x[0],x[1]),reverse=True)
 es=[e for s,d,e in scored]
 es.sort(key=lambda e:0 if 'video' in e else 1)
 return es
# p37-3 topics 页加核心概念组：8 个站内高频概念，均在 p35 术语小卡 10 词
# （修行/天道/因果/轮回/福报/前世/法界/功德/投胎/仙家）之外；每概念一句本站自己的话
# 作引导（指针式、不释义、不贴原文）＋按标题命中优先、再正文提及数、再日期倒序选出的
# 前 3 篇（要求标题命中或正文提及 ≥2 次；正文提及数已逐项验实，见 verify_p37c.py）。
# 概念组放在 5 个问题分类之前，现有分类与 URL 一字未动。
CONCEPTS=[
 {'name':'天眼','note':'从能不能开、到跟脑机接口的对照，这一门的来龙去脉都在这三篇里。','ids':['ghl-000086','ghl-000002','ghl-000005']},
 {'name':'阴债','note':'欠下的账怎么算、跟法器仙符是什么关系，先从这三篇看起。','ids':['ghl-000063','ghl-000084','ghl-000101']},
 {'name':'超度','note':'超度到底是在做什么、谁能做、做错了会怎样，这三篇讲得最直接。','ids':['ghl-000109','ghl-000088','ghl-000111']},
 {'name':'婴灵','note':'堕胎之后的事、投胎的门票、送走的后果，这三篇是站内讲得最全的。','ids':['ghl-000071','ghl-000089','ghl-000072']},
 {'name':'太岁','note':'犯太岁到底是怎么回事、那一年要注意什么，先从这篇专讲太岁的访谈看起。','ids':['ghl-000042','ghl-000116','ghl-000063']},
 {'name':'烧纸','note':'烧纸是招阴还是尽孝、门道在哪，三篇各讲一面。','ids':['ghl-000118','ghl-000051','ghl-000048']},
 {'name':'风水','note':'从阴宅到阳宅、再到赌场的风水局，风水在这站里是这么讲的。','ids':['ghl-000049','ghl-000043','ghl-000001']},
 {'name':'冤亲债主','note':'年底要处理的那笔账、跟运势的关系，先从这三篇看起。','ids':['ghl-000038','ghl-000091','ghl-000109']},
]
assert all(len(c['ids'])==3 and len(set(c['ids']))==3 for c in CONCEPTS),'concept ids must be 3 distinct'
assert all(i in entries for c in CONCEPTS for i in c['ids']),'concept id missing from entries'
assert not ({'修行','天道','因果','轮回','福报','前世','法界','功德','投胎','仙家'} & {c['name'] for c in CONCEPTS}),'concept overlaps p35 glossary'
def concept_section():
 blocks=''
 for c in CONCEPTS:
  es=[entries[i] for i in c['ids']]
  blocks+=(f'<h3 class="concept-h">{c["name"]}</h3><p class="concept-note">{c["note"]}</p>'
  f'<div class="alist">{alist_rows(es,mix=True)}</div>')
 return (f'<section class="topic"><h2>核心概念</h2><p class="tdesc"><span class="nb">不知道自己的问题怎么问，</span><span class="nb">先从概念逛进去：</span><span class="nb">每个概念只给三篇，点开就是完整原文。</span></p>'
  f'{blocks}</section>')
def topics_page():
 secs=''
 for p in PROBLEMS:
  es=problem_entries(p)
  _a,_b=p['desc'].split('，',1)
  secs+=(f'<section class="topic"><h2>{p["name"]}</h2><p class="tdesc"><span class="nb">{_a}，</span><span class="nb">{_b}</span><span class="nb">这一类共选出 {len(es)} 篇，先读靠前的几篇。</span></p>'
  f'<div class="alist">{alist_rows(es,mix=True)}</div></section>')
 body=('<section class="board-hero"><span class="tag">资料库</span><h1 class="topics-h1">按问题找</h1>'
 '<p><span class="nb">不用先弄懂四部是什么。</span><span class="nb">带着你现在最头疼的问题来，</span><span class="nb">从下面挑一篇开始读，就是入口。</span></p></section>'
 f'<main class="board-main" id="main-content" tabindex="-1">{concept_section()}{secs}'
 '<p style="margin-top:26px"><a class="more" href="index.html">← 回到首页</a> <a class="more" href="all.html">完整资料库 →</a></p></main>')
 return shell('归海录 · 按问题找',body+"<script>/* p86 topics 混排入口 */document.addEventListener('click',function(e){var c=e.target.closest?e.target.closest('.mixchip[data-open]'):null;if(c){e.preventDefault();e.stopPropagation();window.open(c.getAttribute('data-open'),'_blank','noopener')}},true);document.addEventListener('keydown',function(e){if(e.key!=='Enter')return;var c=e.target.closest?e.target.closest('.mixchip[data-open]'):null;if(c){e.preventDefault();window.open(c.getAttribute('data-open'),'_blank','noopener')}});</script>",sutra='topics',path='topics.html')
search_entries=[]
for e in sorted(entries.values(),key=lambda x:x['id']):
 t=' '.join(meta.get(e['id'],{}).get('text','').split())
 # p91：旧分片 text 可能带播放器/内嵌视频条噪声前缀，剥掉再截 240（与 build_site _plain 同口径）
 t=re.sub(r'^歸海錄 文章(?:朗读|原音) 0:00 / --:-- (?:声音 女声 男声 )?倍速 0\.75× 1× 1\.25× 1\.5× 2× 当前： (?:女声 · )?1\.25× ','',t)
 t=re.sub(r'^▶ 播放本篇视频 看不了内嵌播放？ 在 YouTube 打开 ↗ ','',t)
 t=t[:240]
 search_entries.append({'id':e['id'],'t':e['title'],'p':e['page'],'d':e['date'],'x':t,'b':e['board']})
assert all(e['b'] in (1,2,3,4) for e in search_entries),'search board field missing'
_PLAQUE_ORN=('<span class="lotus-bg"><svg width="276" height="225" viewBox="0 0 64 52" fill="none" stroke="#e6c578" stroke-width="0.9" stroke-linejoin="round" stroke-linecap="round"><path d="M32 6 C39 17 39 27 32 37 C25 27 25 17 32 6 Z"/><path d="M15 13 C23 19 25 29 23 38 C15 34 11 23 15 13 Z"/><path d="M49 13 C41 19 39 29 41 38 C49 34 53 23 49 13 Z"/><path d="M3 25 C11 27 15 33 16 40 C9 40 4 34 3 25 Z"/><path d="M61 25 C53 27 49 33 48 40 C55 40 60 34 61 25 Z"/><path d="M8 44 C20 49 44 49 56 44"/></svg></span><span class="lotus-chip"><svg width="21" height="17" viewBox="0 0 64 52" fill="none" stroke="#e6c578" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"><path d="M32 6 C39 17 39 27 32 37 C25 27 25 17 32 6 Z"/><path d="M15 13 C23 19 25 29 23 38 C15 34 11 23 15 13 Z"/><path d="M49 13 C41 19 39 29 41 38 C49 34 53 23 49 13 Z"/><path d="M3 25 C11 27 15 33 16 40 C9 40 4 34 3 25 Z"/><path d="M61 25 C53 27 49 33 48 40 C55 40 60 34 61 25 Z"/><path d="M8 44 C20 49 44 49 56 44"/></svg></span>'+'<span class="cnr tl"><svg width="36" height="36" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M5 43 V16 Q5 5 16 5 H43"/><path d="M11.5 43 V20 Q11.5 11.5 20 11.5 H43"/><path d="M18.5 18.5 q6.5 0 6.5 6.5 q0 5.5 -5.5 5.5 q-4.5 0 -4.5 -4.5 q0 -3.5 3.5 -3.5"/><path d="M43 2.6 l2.4 2.4 -2.4 2.4 -2.4 -2.4 Z" fill="currentColor" stroke="none"/><path d="M2.6 43 l2.4 2.4 -2.4 2.4 -2.4 -2.4 Z" fill="currentColor" stroke="none"/></svg></span><span class="cnr tr"><svg width="36" height="36" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M5 43 V16 Q5 5 16 5 H43"/><path d="M11.5 43 V20 Q11.5 11.5 20 11.5 H43"/><path d="M18.5 18.5 q6.5 0 6.5 6.5 q0 5.5 -5.5 5.5 q-4.5 0 -4.5 -4.5 q0 -3.5 3.5 -3.5"/><path d="M43 2.6 l2.4 2.4 -2.4 2.4 -2.4 -2.4 Z" fill="currentColor" stroke="none"/><path d="M2.6 43 l2.4 2.4 -2.4 2.4 -2.4 -2.4 Z" fill="currentColor" stroke="none"/></svg></span><span class="cnr bl"><svg width="36" height="36" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M5 43 V16 Q5 5 16 5 H43"/><path d="M11.5 43 V20 Q11.5 11.5 20 11.5 H43"/><path d="M18.5 18.5 q6.5 0 6.5 6.5 q0 5.5 -5.5 5.5 q-4.5 0 -4.5 -4.5 q0 -3.5 3.5 -3.5"/><path d="M43 2.6 l2.4 2.4 -2.4 2.4 -2.4 -2.4 Z" fill="currentColor" stroke="none"/><path d="M2.6 43 l2.4 2.4 -2.4 2.4 -2.4 -2.4 Z" fill="currentColor" stroke="none"/></svg></span><span class="cnr br"><svg width="36" height="36" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M5 43 V16 Q5 5 16 5 H43"/><path d="M11.5 43 V20 Q11.5 11.5 20 11.5 H43"/><path d="M18.5 18.5 q6.5 0 6.5 6.5 q0 5.5 -5.5 5.5 q-4.5 0 -4.5 -4.5 q0 -3.5 3.5 -3.5"/><path d="M43 2.6 l2.4 2.4 -2.4 2.4 -2.4 -2.4 Z" fill="currentColor" stroke="none"/><path d="M2.6 43 l2.4 2.4 -2.4 2.4 -2.4 -2.4 Z" fill="currentColor" stroke="none"/></svg></span>')
hero=('<section class="hero">'
 f'<img class="bg" src="{HERO_IMG}" alt="" aria-hidden="true"><div class="rays" aria-hidden="true"></div><div class="dust" id="dust" aria-hidden="true"></div>'
 f'<img class="hero-seal" src="{SEAL_IMG}" alt="归海">'
 f'<div class="inner"><h1><img src="{TITLE_GUIHAI}" alt="归海录"></h1>'
 '<p class="sub">'+_PLAQUE_ORN+'<span class="hl">这里是志远行空讲课内容的整理站</span>'
 '<span class="hl">全部内容分成四部&ensp;<span style="white-space:nowrap">逆修觉者</span>&ensp;<span style="white-space:nowrap">灵魂觉者</span>&ensp;<span style="white-space:nowrap">法界天机</span>&ensp;<span style="white-space:nowrap">道法自然</span></span>'
 '<span class="hl">每一部里都有故事案例、讲课原声和小动画，点开就能看</span>'
 '<span class="hl">第一次来，从第一部开始往下看</span></p>'
 '<p class="overseas-note">本站在海外发布</p>'
 '<div class="cta"><a class="btn" href="#part1">从第一部开始</a><a class="btn ghost" href="#library">直接查资料库</a></div>'
 '<a class="scrollcue" href="#part1"><span class="arr">↓</span> 向 下 逛 <span class="arr">↓</span></a></div></section>')
counts={y:0 for y in ['2026','2025','2024']}
for e in entries.values():
 if e['date'][:4] in counts:counts[e['date'][:4]]+=1
total=len(entries)
# p37 全站已读进度可见化：首页进度块（总数＋四部各自计数／进度条），
# 数字由 reading.js 按 ghl_read 实时填；静态初值构建时取 len(entries)。
_prog_rows=''.join(
 f'<div class="readprog-row" data-board="{b["n"]}"><span class="readprog-name">{b["name"]}</span><span class="readprog-bar"><i style="width:0%"></i></span><span class="readprog-count">0/{len(board_entries(b["n"]))}</span></div>'
 for b in BOARDS)
readprog=(f'<section class="readprog" id="readprog" aria-label="阅读进度"><p class="readprog-total">你已读过 <b id="readprog-n">0</b> / {total} 篇</p><div class="readprog-rows">{_prog_rows}</div></section>')
intro=('<section class="intro reveal" id="firsttime"><p class="lede">不用从头读起。先挑一部顺眼的，<br>读一则故事、听一段原声，觉得对味，再往深处走。</p>'
 +readprog+
 '<form class="searchbar" id="search-form"><input id="search-input" type="search" placeholder="搜一搜：天眼、烧纸、轮回…" aria-label="搜索站内文章" autocomplete="off" aria-expanded="false" aria-controls="search-sugg"><button type="submit">搜索</button><div class="sugg" id="search-sugg" role="listbox" aria-label="搜索建议" hidden></div></form><div class="qchips"><span class="qchips-lab">点一下就搜：</span><button type="button" data-q="天眼">天眼</button><button type="button" data-q="烧纸">烧纸</button><button type="button" data-q="福报">福报</button><button type="button" data-q="轮回">轮回</button><button type="button" data-q="改命">改命</button><button type="button" data-q="怎么看人">怎么看人</button></div>'
 '<div class="sresults" id="search-results" aria-live="polite" aria-label="搜索结果"></div></section>')
library=(f'<section class="library reveal" id="library"><div><h2>完整资料库</h2>'
 f'<p>四部之外的全部原文都在这里：{total} 篇讲课整理，按年份排好，带全文搜索。想查什么，直接去资料库里找。</p></div>'
 '<div class="years">'
 f'<a href="2026.html"><b>2026 年</b><span>{counts["2026"]} 篇</span></a>'
 f'<a href="2025.html"><b>2025 年</b><span>{counts["2025"]} 篇</span></a>'
 f'<a href="2024.html"><b>2024 年</b><span>{counts["2024"]} 篇</span></a>'
 f'<a href="all.html"><b>全部文章</b><span>{total} 篇 · 全文搜索</span></a>'
 '<a href="topics.html" style="grid-column:1/-1"><b>按问题找</b><span>钱 · 工作 · 家人 · 身体 · 命运——按你带着来的问题选篇</span></a></div></section>')
parts_html=''.join(part_section(b)+(part_divider(b) if i<3 else '') for i,b in enumerate(BOARDS))
index_body=hero+'<main id="main-content" tabindex="-1">'+intro+collection_section()+parts_html+ORN_DIV+library+'</main>'
(out/'index.html').write_text(shell('归海录 · 志远行空讲课整理',index_body,home=True,sutra='board1'),encoding='utf-8')
for b in BOARDS:
 (out/f'board{b["n"]}.html').write_text(board_page(b),encoding='utf-8')
(out/'topics.html').write_text(topics_page(),encoding='utf-8')
(out/'domestic.html').write_text('<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=all.html"><title>归海录 · 完整资料库</title><p>正在进入<a href="all.html">完整资料库</a>…</p>',encoding='utf-8')
related=('<section class="board-hero"><span class="tag">知识大赏</span><h1>换个角度看人生</h1><p><span class="nb">小动画对应的完整原文都在这里，</span><span class="nb">点开就是全文。</span></p></section>'
 '<main class="board-main" id="main-content" tabindex="-1"><div class="alist">'
 +''.join(f'<a href="{article_href(c["article_id"])}"><span>{esc(c["title"])}</span></a>' for c in vibes)
 +'</div><p style="margin-top:26px"><a class="more" href="index.html#part4">← 回到道法自然</a></p></main>')
(out/'vibe.html').write_text(shell('归海录 · 人生观察相关阅读',related,sutra='vibe',path='vibe.html'),encoding='utf-8')
js='const cases='+json.dumps(cases,ensure_ascii=False)+';\n'
js+='let SEARCH=null;let searchPromise=null;\n'
js+=r'''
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
if(toTop)toTop.onclick=()=>window.scrollTo({top:0,behavior:'smooth'});
const themeBtn=document.querySelector('#theme-toggle');
const MOON='<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';const SUN='<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4.2"/><path d="M12 2v2.6M12 19.4V22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M2 12h2.6M19.4 12H22M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/></svg>';const SEPIA='<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="10" r="4.2"/><path d="M4 17h16M7 20.5h10"/></svg>';const THEME_ORDER=['light','dark','sepia'];function curTheme(){const c=document.documentElement.classList;return c.contains('dark')?'dark':(c.contains('sepia')?'sepia':'light')}function applyTheme(t){const c=document.documentElement.classList;c.remove('dark','sepia');if(t!=='light')c.add(t);try{localStorage.setItem('ghl_theme',t)}catch(e){}}function paintTheme(){if(themeBtn){const nx=THEME_ORDER[(THEME_ORDER.indexOf(curTheme())+1)%3];themeBtn.innerHTML=nx==='dark'?MOON:(nx==='sepia'?SEPIA:SUN);themeBtn.setAttribute('aria-label',nx==='dark'?'切换晚上模式':(nx==='sepia'?'切换米色模式':'切换白天模式'))}}
if(themeBtn){try{const st=localStorage.getItem('ghl_theme');if(st==='dark'||st==='sepia')applyTheme(st)}catch(e){}themeBtn.onclick=()=>{applyTheme(THEME_ORDER[(THEME_ORDER.indexOf(curTheme())+1)%3]);paintTheme()};paintTheme()}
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
    sBox.appendChild(sg);return;
  }
  if(rec&&hits.length)saveHist(raw);
  const addHit=e=>{const a=document.createElement('a');a.className='hit';a.href=e.p+'#'+e.id;const b=document.createElement('b');hlText(b,e.t,q);const s=document.createElement('span');hlText(s,(e.d?e.d+' · ':'')+e.x,q);a.append(b,s);sBox.appendChild(a)};
  if(!hits.some(e=>e.b)){hits.forEach(addHit);return;}
  [1,2,3,4].forEach(bn=>{const g=hits.filter(e=>e.b===bn);if(!g.length)return;const h=document.createElement('div');h.className='hit-group-h';const nm=document.createElement('span');nm.textContent=BOARD_NAMES[bn];const ct=document.createElement('span');ct.className='hit-group-n';ct.textContent=g.length+' 篇';h.append(nm,ct);sBox.appendChild(h);g.forEach(addHit)});
  hits.filter(e=>!e.b).forEach(addHit);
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
'''
# p37 全站已读进度：篇目→板块映射（构建期写死，与 board_map 同源）
js+='var GHL_READMAP='+json.dumps({eid:e['board'] for eid,e in sorted(entries.items())},ensure_ascii=False)+';\n'
js+='var GHL_BOARDTOTALS='+json.dumps({str(b['n']):len(board_entries(b['n'])) for b in BOARDS})+';\n'
js+=r'''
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
  a.classList.add('done');refresh();
});
window.addEventListener('storage',function(e){if(e.key==='ghl_read'){try{read=JSON.parse(e.newValue||'[]')}catch(err){read=[]}read=read.filter(function(id){return GHL_READMAP.hasOwnProperty(id)});refresh();}});
refresh();
})();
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
'''
# p101 注入块回灌：续读/我的收藏/最近看过（此前只在手术版 reading.js，构建即洗）
if 'ghl_fav' not in js:
 js += '\n/* p61 首页「上次读到」续读条：ghl_last 优先，无则用 ghl_read 末条兜底旧记录；\n   无有效记录保持隐藏、不取数。有记录才取 reading_search.json 查标题与所在页\n   （不把 125 篇标题表塞进 reading.js 胀包）；点链接即跳该篇锚点并自动展开（既有深链行为）。 */\n(function(){var sec=document.getElementById(\'resume\');if(!sec)return;\nvar id=null;try{id=localStorage.getItem(\'ghl_last\')}catch(e){}\nif(!id||!GHL_READMAP.hasOwnProperty(id)){var read=[];try{read=JSON.parse(localStorage.getItem(\'ghl_read\')||\'[]\')}catch(e){}\n id=null;for(var i=read.length-1;i>=0;i--){if(GHL_READMAP.hasOwnProperty(read[i])){id=read[i];break}}}\nif(!id)return;\n__ghlSearchData().then(function(d){\n var hit=null;for(var i=0;i<d.length;i++){if(d[i].id===id){hit=d[i];break}}\n if(!hit)return;\n var link=document.getElementById(\'resume-link\'),ttl=document.getElementById(\'resume-title\');\n if(!link||!ttl)return;\n link.setAttribute(\'href\',hit.p+\'#\'+id);\n ttl.textContent=hit.t;\n sec.hidden=false;\n}).catch(function(){});\n})();\n\n/* p63 首页「我的收藏」：ghl_fav 为收藏编号数组（内容页收藏钮写入）；\n   无收藏保持隐藏、不取数。有收藏才取 reading_search.json 查标题与所在页。 */\n(function(){var sec=document.getElementById(\'favs\');if(!sec)return;\nvar fav=[];try{fav=JSON.parse(localStorage.getItem(\'ghl_fav\')||\'[]\')}catch(e){}\nfav=fav.filter(function(id){return GHL_READMAP.hasOwnProperty(id)});\nif(!fav.length)return;\n__ghlSearchData().then(function(d){\n var byId={};d.forEach(function(e){byId[e.id]=e});\n var list=document.getElementById(\'fav-list\');if(!list)return;\n var n=0;\n fav.slice().reverse().forEach(function(id){var hit=byId[id];if(!hit)return;\n  var a=document.createElement(\'a\');a.setAttribute(\'href\',hit.p+\'#\'+id);\n  var tx=document.createElement(\'span\');tx.className=\'tx\';\n  var t=document.createElement(\'span\');t.textContent=hit.t;tx.appendChild(t);\n  var dd=document.createElement(\'span\');dd.className=\'d\';dd.textContent=hit.d||\'\';\n  a.appendChild(tx);a.appendChild(dd);list.appendChild(a);n++;});\n if(n)sec.hidden=false;\n}).catch(function(){});\n})();\nvar GHL_PAGES={"ghl-000001": "2026.html", "ghl-000002": "2026.html", "ghl-000003": "2026.html", "ghl-000004": "2026.html", "ghl-000005": "2026.html", "ghl-000006": "2026.html", "ghl-000007": "2026.html", "ghl-000008": "2026.html", "ghl-000009": "2026.html", "ghl-000010": "2026.html", "ghl-000011": "2026.html", "ghl-000012": "2026.html", "ghl-000013": "2026.html", "ghl-000014": "2026.html", "ghl-000015": "2026.html", "ghl-000016": "2026.html", "ghl-000017": "2026.html", "ghl-000018": "2026.html", "ghl-000019": "2026.html", "ghl-000020": "2026.html", "ghl-000021": "2026.html", "ghl-000022": "2026.html", "ghl-000023": "2026.html", "ghl-000024": "2026.html", "ghl-000025": "2026.html", "ghl-000026": "2026.html", "ghl-000027": "2026.html", "ghl-000028": "2026.html", "ghl-000029": "2026.html", "ghl-000030": "2026.html", "ghl-000031": "2026.html", "ghl-000032": "2026.html", "ghl-000033": "2026.html", "ghl-000034": "2026.html", "ghl-000035": "2026.html", "ghl-000036": "2025.html", "ghl-000037": "2025.html", "ghl-000038": "2025.html", "ghl-000039": "2025.html", "ghl-000040": "2024.html", "ghl-000041": "2024.html", "ghl-000042": "2024.html", "ghl-000043": "2024.html", "ghl-000044": "2024.html", "ghl-000045": "2024.html", "ghl-000046": "undated.html", "ghl-000047": "undated.html", "ghl-000048": "undated.html", "ghl-000049": "undated.html", "ghl-000050": "undated.html", "ghl-000051": "undated.html", "ghl-000052": "undated.html", "ghl-000053": "undated.html", "ghl-000054": "undated.html", "ghl-000055": "undated.html", "ghl-000056": "undated.html", "ghl-000057": "undated.html", "ghl-000058": "undated.html", "ghl-000059": "undated.html", "ghl-000060": "undated.html", "ghl-000061": "undated.html", "ghl-000062": "undated.html", "ghl-000063": "undated.html", "ghl-000064": "undated.html", "ghl-000065": "undated.html", "ghl-000066": "undated.html", "ghl-000067": "undated.html", "ghl-000068": "2026.html", "ghl-000069": "2026.html", "ghl-000070": "2025.html", "ghl-000071": "2025.html", "ghl-000072": "2024.html", "ghl-000073": "2026.html", "ghl-000074": "2025.html", "ghl-000075": "2024.html", "ghl-000076": "2024.html", "ghl-000077": "2025.html", "ghl-000078": "2024.html", "ghl-000079": "2024.html", "ghl-000080": "2026.html", "ghl-000081": "2024.html", "ghl-000082": "2024.html", "ghl-000083": "2025.html", "ghl-000084": "2024.html", "ghl-000085": "2024.html", "ghl-000086": "2026.html", "ghl-000087": "2026.html", "ghl-000088": "2026.html", "ghl-000089": "2026.html", "ghl-000090": "2026.html", "ghl-000091": "2026.html", "ghl-000092": "2024.html", "ghl-000093": "2024.html", "ghl-000094": "2024.html", "ghl-000095": "2024.html", "ghl-000096": "2025.html", "ghl-000097": "2025.html", "ghl-000098": "2024.html", "ghl-000099": "2024.html", "ghl-000100": "undated.html", "ghl-000101": "undated.html", "ghl-000102": "undated.html", "ghl-000103": "undated.html", "ghl-000104": "undated.html", "ghl-000105": "2026.html", "ghl-000106": "undated.html", "ghl-000107": "undated.html", "ghl-000108": "undated.html", "ghl-000109": "undated.html", "ghl-000110": "undated.html", "ghl-000111": "undated.html", "ghl-000112": "undated.html", "ghl-000113": "undated.html", "ghl-000114": "undated.html", "ghl-000115": "2026.html", "ghl-000116": "undated.html", "ghl-000117": "undated.html", "ghl-000118": "undated.html", "ghl-000119": "2025.html", "ghl-000120": "undated.html", "ghl-000121": "undated.html", "ghl-000122": "2026.html", "ghl-000123": "2026.html", "ghl-000124": "2026.html", "ghl-000125": "2026.html", "ghl-000126": "2026.html"};\n/* p65 首页「随手翻一篇」：全库随机，有已读记录时优先未读，全部读完则全库随机；\n   跳现有页面锚点（内容页深链自动展开），并记 ghl_read/ghl_last 与点链接同语义。 */\n(function(){var link=document.getElementById(\'random-link\');if(!link)return;\nlink.addEventListener(\'click\',function(ev){ev.preventDefault();\n var pool=Object.keys(GHL_PAGES);if(!pool.length)return;\n var read=[];try{read=JSON.parse(localStorage.getItem(\'ghl_read\')||\'[]\')}catch(e){}\n var unread=pool.filter(function(id){return read.indexOf(id)<0});\n var src=unread.length?unread:pool;\n var id=src[Math.floor(Math.random()*src.length)];\n if(read.indexOf(id)<0){read.push(id);try{localStorage.setItem(\'ghl_read\',JSON.stringify(read))}catch(e){}}\n try{localStorage.setItem(\'ghl_last\',id)}catch(e){}\n window.location.href=GHL_PAGES[id]+\'#\'+id;\n});})();\n\n'
(out/'reading.js').write_text(js,encoding='utf-8')
(out/'reading_search.json').write_text(json.dumps(search_entries,ensure_ascii=False),encoding='utf-8')
print('Preview created:',len(entries),'full original articles;',len(cases),'anonymous samples')
assert len(entries)>=100
assert sum(1 for e in entries.values() if e['board'])==len(entries)
for b in BOARDS:
 assert len(board_entries(b['n']))>=10,b['name']
 assert b['first'] in entries
idx=(out/'index.html').read_text(encoding='utf-8')
assert 'douyin' not in idx.lower()
assert '未编年' not in idx
for page in ['index.html','board1.html','board2.html','board3.html','board4.html','vibe.html','topics.html']:
 soup=BeautifulSoup((out/page).read_text(encoding='utf-8'),'html.parser')
 for a in soup.select('a[href]'):
  href=a['href'].split('#')[0]
  if not href or href.startswith('http'):continue
  assert (out/href).exists(),page+' -> missing '+href
 for im in soup.select('img[src]'):
  s=im['src'].split('?')[0]
  if s.startswith('http') or s.startswith('data:'):continue
  assert (out/s).exists(),page+' -> missing img '+s
print('PASS: boards cover all',len(entries),'articles; all local links and images exist; no Douyin links')
