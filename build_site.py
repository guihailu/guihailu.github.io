# -*- coding: utf-8 -*-
"""归海录静态站构建：guihailu.md -> index.html（pandoc 转换）
设计语言（照抄顶级站手法）：Apple CN 超大标题+留白 / Medium 衬线窄栏阅读 / VitePress 侧栏目录"""
import re, pathlib, subprocess, sys, json, hashlib, html as _html, urllib.parse
from guide_data import GUIDE, ALIASES

_ENTRY_VIDEO = {'ghl-000018': 'li_zfTRp690', 'ghl-000004': 'jvRbI_nnxxM',
                'ghl-000022': 'boVkmwiauS4', 'ghl-000026': 'q6wj4WzT1XE'}  # 与 build_reading_front 的 VIDEO_MAP 保持一致  # 问题入口数据（10-17 施工窗 2）

HERE = pathlib.Path(__file__).parent
SRC = HERE / "guihailu.md"

# 繁→简归一表（10-17 施工窗 2）：t2s.json（pair 串，构建端与前端共用）；缺失时降级为空表仅 WARN
try:
    _t2s_pairs = json.loads((HERE / "t2s.json").read_text(encoding="utf-8"))["pairs"]
    T2S = {_t2s_pairs[i]: _t2s_pairs[i + 1] for i in range(0, len(_t2s_pairs), 2)}
except Exception as _e:
    print("WARN t2s.json 读取失败，简繁归一降级:", _e)
    _t2s_pairs, T2S = "", {}

def norm_s(s):
    return "".join(T2S.get(c, c) for c in s)

# 分析服务（A/B/C）：默认 none，不加载任何第三方；填 analytics.json 后构建即启用
ANALYTICS = {}
try:
    ANALYTICS = json.loads((HERE / "analytics.json").read_text(encoding="utf-8"))
except Exception as _e:
    print("WARN analytics.json 读取失败，按 none 处理:", _e)

def analytics_head():
    p = str(ANALYTICS.get("provider", "none")).strip().lower()
    i = str(ANALYTICS.get("id", "")).strip()
    if not i or p in ("", "none"):
        return ""
    if p == "goatcounter":
        # 自托管 goatcounter.js：gc.zgo.at 在本机/大陆网络实测连接超时；计数端点仍走官方
        return ('<script data-goatcounter="https://' + _html.escape(i, quote=True) +
                '.goatcounter.com/count" async src="goatcounter.js"></script>')
    if p == "umami":
        return ('<script async src="https://cloud.umami.is/script.js" data-website-id="' +
                _html.escape(i, quote=True) + '"></script>')
    if p == "baidu":
        return ('<script>(function(){var hm=document.createElement("script");hm.src="https://hm.baidu.com/hm.js?' +
                _html.escape(i, quote=True) + '";var s=document.getElementsByTagName("script")[0];s.parentNode.insertBefore(hm,s);})();</script>')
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
                _html.escape(i, quote=True) + '"}\'></script><!-- End Cloudflare Web Analytics -->')
    return ""

md = SRC.read_text(encoding="utf-8")

# 1) 去掉 <title> 行
md = re.sub(r"<title>.*?</title>\n", "", md)

# 1.5) 前置元数据清理（09-19 Eli 令）：以下三类块在 Lark 中位于条目标题之前，
# 站点卡片切分时会落入前一张卡片尾部造成孤行/错位——构建时跳过，不碰 Lark 源、不改文字。
# ① 日期头 h2（与各条目 📌 callout 内容重复）
md = re.sub(r'^## 日期不详 · 内部分享\n+', '', md, flags=re.M)
# ② 「主题：」裸行（条目 h1 标题已含主题）
md = re.sub(r'^主题：[^\n]+\n+', '', md, flags=re.M)
# ③ 💜 前置日期 callout（「日期行+主题行」形态；正文/前言中的 💜 不含日期行，不匹配）
md = re.sub(r'<callout emoji="💜">\n\*\*20\d{2}-\d{2}-\d{2}[^*]*\*\*\n\*\*主题：[^*]*\*\*\n</callout>\n*', '', md)

# 1.7) 简介结缘语（🌿…🌹）：保证独立段落与三行换行——Lark 的 <br/> 在 callout→blockquote 的 rstrip 下会丢，这里显式补回
md = md.replace('持续更新。\n🌿 学到知识以后', '持续更新。\n\n🌿 学到知识以后')
md = md.replace('缘分。  \n这是对善知识的回应', '缘分。<br>\n这是对善知识的回应')
md = md.replace('善链接。  \n能够帮助您', '善链接。<br>\n能够帮助您')

# 2) callout -> blockquote（每行加 "> "；列表行前插空行防止与上文合并成段落）
def callout_to_bq(m):
    emoji, body = m.group(1), m.group(2)
    lines = [f"> {emoji}"]
    prev_list = False
    for l in body.split("\n"):
        l = l.rstrip()
        if not l.strip():
            lines.append(">")
            prev_list = False
            continue
        is_list = l.strip().startswith("- ")
        if is_list and not prev_list:
            lines.append(">")
        lines.append("> " + l)
        prev_list = is_list
    return "\n".join(lines)

md = re.sub(r'<callout emoji="([^"]+)">(.*?)</callout>', callout_to_bq, md, flags=re.S)

# 2.5) 去除「日期不详」标记（Eli 09-15 定：早期文档不再标注）
md = md.replace(" ｜ 日期不详", "")
md = md.replace("日期不详 · 内部分享", "内部分享")

# 2.6) 合并相邻同 URL 的链接段（此前对 TOC 链接文本做 str_replace 时，
# Lark 会把一段链接拆成多段同 URL 链接；此处规范化回单段，保住 TOC 解析）
merge_seg = re.compile(r'\[([^\]]*)\]\((https://[^)]+)\)\[([^\]]*)\]\(\2\)')
while True:
    md2 = merge_seg.sub(r'[\1\3](\2)', md)
    if md2 == md:
        break
    md = md2

# 3) 收集 TOC 条目与正文标题，建立锚点映射（精确匹配优先，其次公共前缀>=6字）
toc_pat = re.compile(r'^- \[([^\]]+)\]\(https://[^)]+#(doxjp\w+)\)', re.M)
toc_items = [(m.group(1), m.group(2)) for m in toc_pat.finditer(md)]
print(f"TOC 条目: {len(toc_items)}")

head_pat = re.compile(r'^(#{1,2}) (.+)$', re.M)
headings = [(m.start(), m.group(1), m.group(2).strip()) for m in head_pat.finditer(md)]
headings = [(p, lv, t) for p, lv, t in headings if t != "📋 目录"]
print(f"正文标题: {len(headings)}")

def norm(s):
    return s.replace("“", '"').replace("”", '"').replace(" ", "")

def common_prefix(a, b):
    n = 0
    for x, y in zip(a, b):
        if x == y:
            n += 1
        else:
            break
    return n

# 3.1) 永久 ID 注册表（10-14 迁移）：键=doxjp block id，值=ghl-NNNNNN；只增不删不重用；内容决定、幂等
IDMAP_F = HERE / "id_map.json"
LEGACY_F = HERE / "legacy_anchors.json"
id_map = {}
if IDMAP_F.exists():
    try:
        id_map = json.loads(IDMAP_F.read_text(encoding="utf-8"))
    except Exception as e:
        print("WARN id_map.json 解析失败，按空表处理:", e)
        id_map = {}
_maxnum = 0
for _v in id_map.values():
    _m = re.fullmatch(r"ghl-(\d+)", str(_v or ""))
    if _m:
        _maxnum = max(_maxnum, int(_m.group(1)))
_legacy_existed = LEGACY_F.exists()
migration_legacy = {}
print(f"永久ID: 注册表 {len(id_map)} 条（最大号 ghl-{_maxnum:06d}）｜legacy {'已读取（冻结）' if _legacy_existed else '待生成（迁移首跑）'}")

id_of_title = {}   # 标题原文 -> 永久 id（ghl-NNNNNN）
used = set()
unmatched = []
_seen_bids = set()
for i, (text, bid) in enumerate(toc_items, 1):
    t = norm(text.split(" ｜ ")[0].strip())
    # 永久 ID：以 doxjp 为键发号/取号（新键=当前最大+1，只增不删不重用）
    if bid in _seen_bids:
        print("  WARN 目录重复 doxjp:", bid)
    _seen_bids.add(bid)
    if bid not in id_map:
        _maxnum += 1
        id_map[bid] = f"ghl-{_maxnum:06d}"
    sid = id_map[bid]
    old_sid = f"sec-{i:02d}"   # 旧顺序锚：仅迁移首跑用于冻结 legacy 表
    hit = None
    for pos, lv, ht in headings:
        if pos in used:
            continue
        if norm(ht) == t:
            hit = (pos, lv, ht)
            break
    if hit is None:
        for pos, lv, ht in headings:
            if pos in used:
                continue
            if common_prefix(norm(ht), t) >= 6:
                hit = (pos, lv, ht)
                break
    if hit is None:
        unmatched.append(text)
        continue
    pos, lv, ht = hit
    used.add(pos)
    id_of_title[ht] = sid
    if not _legacy_existed:
        migration_legacy[old_sid] = sid

if unmatched:
    print("  UNMATCHED:", *unmatched, sep="\n    ")

# 3.2) 注册表落盘：id_map 只增不删；legacy 迁移首跑冻结后只读（10-14）
if _legacy_existed:
    try:
        legacy_map = json.loads(LEGACY_F.read_text(encoding="utf-8"))
    except Exception as e:
        print("WARN legacy_anchors.json 解析失败，按空表处理:", e)
        legacy_map = {}
else:
    legacy_map = migration_legacy
    LEGACY_F.write_text(
        json.dumps(dict(sorted(legacy_map.items())), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n")
    print(f"OK: legacy_anchors.json 已生成并冻结（迁移快照 {len(legacy_map)} 条）")
_ids_sorted = sorted(id_map.items(), key=lambda kv: int(kv[1].split("-")[1]))
_idmap_txt = json.dumps(dict(_ids_sorted), ensure_ascii=False, indent=2) + "\n"
if (not IDMAP_F.exists()) or IDMAP_F.read_text(encoding="utf-8") != _idmap_txt:
    IDMAP_F.write_text(_idmap_txt, encoding="utf-8", newline="\n")
    print(f"OK: id_map.json 写入（{len(id_map)} 条）")
else:
    print(f"OK: id_map.json 未变（{len(id_map)} 条）")
legacy_json = json.dumps(legacy_map, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

# TOC 链接 -> 页内锚点
def toc_repl(m):
    text, bid = m.group(1), m.group(2)
    t = norm(text.split(" ｜ ")[0].strip())
    # 精确匹配优先（两遍式）——避免「…（上/中/下）」等同前缀标题全部命中最早一条（10-14 修正旧缺陷）
    for ht, sid in id_of_title.items():
        if norm(ht) == t:
            return f"- [{text}](#{sid})"
    for ht, sid in id_of_title.items():
        if common_prefix(norm(ht), t) >= 6:
            return f"- [{text}](#{sid})"
    return f"- [{text}](#top)"

md = toc_pat.sub(toc_repl, md)

# 3.3) 目录日期回退表（10-22 P0）：无 📌 callout 的老条目，用目录日期补卡片日期
TOC_DATE_BY_SID = {}
for _text, _bid in toc_items:
    _sid = id_map.get(_bid)
    _m = re.search(r'(20\d{2}-\d{2}(?:-\d{2})?)', _text)
    if _sid and _m:
        TOC_DATE_BY_SID.setdefault(_sid, _m.group(1))

# 正文标题加锚点（按标题原文唯一替换；id 随 doxjp 注册，永不漂移）
_injected = set()
for ht, sid in id_of_title.items():
    if sid in _injected:
        continue   # 防御：目录重复 doxjp 时同一 id 不重复注入
    pat = re.compile(rf'^(#{{1,2}}) ({re.escape(ht)})$', re.M)
    md = pat.sub(rf'\1 \2 {{#{sid}}}', md, count=1)
    _injected.add(sid)

# 4) pandoc 转 HTML
pre = HERE / "guihailu_pre.md"
pre.write_text(md, encoding="utf-8")
res = subprocess.run(
    ["pandoc", str(pre), "-f", "markdown+east_asian_line_breaks", "-t", "html5",
     "--shift-heading-level-by=1"],
    capture_output=True, text=True, encoding="utf-8",
)
if res.returncode != 0:
    print(res.stderr)
    sys.exit(1)
body_html = res.stdout

# 4.1) 图片 alt（10-22 P0）：Lark 导出的图片无 alt，按图片内容补可读说明；未知图给通用兜底
_IMG_ALT = {
    "media/ff592852be3dd91e6f93.webp": "破万法思维模型配图 1：四象限与十五格示意",
    "media/4cf9ecaef13902f8be4d.webp": "破万法思维模型配图 2：四阶段与十五格示意",
    "media/57b7241e0386910443d4.jpg": "破万法思维模型配图 3：遇人遇事的判断方法示意",
    "media/54fab1e95a6ec900f46f.png": "破万法思维模型配图 4：逆行与核心叮嘱示意",
    "media/28805e6eb4d7d6829123.webp": "破万法思维模型配图 5：信息减法示意",
}
_FEISHU_ALT = {
    "FMz4b0Gt1ocKX5xGymvjJdtHpUf": "破万法思维模型配图 1：四象限与十五格示意",
    "MQWbb1mVToVb3zxLxX0jprQTpcd": "破万法思维模型配图 2：四阶段与十五格示意",
    "ROYpb7RsKoDC8bxVFR8jfMVFpjg": "破万法思维模型配图 3：遇人遇事的判断方法示意",
    "UiImbvHBDo2EiRxIlMujwOKvpJf": "破万法思维模型配图 4：逆行与核心叮嘱示意",
    "ABLhbyfAGohUWkxkKBiju4s6pXF": "破万法思维模型配图 5：信息减法示意",
}
# p40：线上年份页的飞书查看页地址当 <img> src 加载失败，改成本地 media/；
# 命名与 mirror_media.py 一致（media/<sha256(飞书ID)[:20]>.*，单命中才换）。
def _fix_feishu_src(html):
    # 与 mirror_media.py 同款输出（src 改本地＋包 <a 打开原图>＋补 loading/decoding），
    # 只是不下载：未镜像的图留给 mirror_media.py 处理。
    def _rep(m):
        _begin, _tok, _end = m.group(1), m.group(2), m.group(3)
        _stem = hashlib.sha256(_tok.encode('ascii')).hexdigest()[:20]
        _cand = [p for p in (HERE / "media").glob(_stem + '.*')
                 if p.suffix.lower() in {'.png', '.jpg', '.jpeg', '.webp', '.gif'}]
        if len(_cand) != 1:
            return m.group(0)
        _path = 'media/' + _cand[0].name
        if 'loading=' not in _end:
            _end = _end.replace(' />', ' loading="lazy" decoding="async" />')
        _img = _begin + _path + _end
        return f'<a href="{_path}" target="_blank" rel="noopener" aria-label="打开原图">{_img}</a>'
    return re.sub(r'(<img\b[^>]*?\bsrc=")https://feishu\.cn/file/([A-Za-z0-9]+)("[^>]*>)', _rep, html)
def _add_img_alt(m):
    tag = m.group(0)
    if re.search(r'\balt=', tag, re.I):
        return tag
    sm = re.search(r'\bsrc="([^"]+)"', tag, re.I)
    alt = "归海录文章配图"
    if sm:
        src = sm.group(1)
        alt = _IMG_ALT.get(src, alt)
        fm = re.search(r'https://feishu\.cn/file/([A-Za-z0-9]+)', src)
        if fm:
            alt = _FEISHU_ALT.get(fm.group(1), alt)
    add = f' alt="{_html.escape(alt, quote=True)}"'
    if tag.endswith("/>"):
        return tag[:-2].rstrip() + add + " />"
    return tag[:-1].rstrip() + add + ">"
body_html = re.sub(r'<img\b[^>]*>', _add_img_alt, body_html)

# 4.4) 目录开头包进 layout+aside（闭合在 4.6 处理）
body_html = body_html.replace(
    '<h2 id="目录">📋 目录</h2>',
    '<div class="layout"><aside class="toc"><details class="tocm"><summary>📋 目录</summary>', 1)

# 4.5) 每条目包成折叠卡片：id 移到 details 上，日期徽章 + 2 行摘要（h2/h3 两种锚点都处理）
# 10-22 P0：旧版把整个 📌 callout 塞进 span.date，导致 span 内出现 <p>；现拆成 date / excerpt 两个 phrasing 元素。
def _clean_p_text(phtml):
    t = re.sub(r'<br\s*/?>', '\n', phtml or '', flags=re.I)
    t = re.sub(r'<[^>]+>', '', t)
    return _html.unescape(t)

def _meta_parts(block_html):
    """从 📌 blockquote 取 (date, duration, excerpt)。"""
    inner = re.sub(r'^<blockquote[^>]*>\s*', '', block_html, flags=re.S)
    inner = re.sub(r'\s*</blockquote>$', '', inner, flags=re.S)
    lines = []
    for p in re.findall(r'<p[^>]*>(.*?)</p>', inner, re.S):
        for line in _clean_p_text(p).split('\n'):
            line = re.sub(r'\s+', ' ', line).strip()
            if line and line != '📌':
                lines.append(line)
    text = ' '.join(lines)
    date_m = re.search(r'20\d{2}-\d{2}(?:-\d{2})?', text)
    dur = ''
    pm = re.search(r'[（(]([^）)]+)[）)]', text)
    if pm:
        tm = re.search(r'(?:约\s*)?\d{1,2}:\d{2}(?::\d{2})?|(?:约\s*)?\d+(?:\.\d+)?\s*小时(?:\s*\d+\s*分钟)?|(?:约\s*)?\d+(?:\.\d+)?\s*分钟', pm.group(1))
        dur = tm.group(0) if tm else ''
    # 摘要：截到第一个右括号（通常是时长）；没有括号则尝试去掉「归海录 · 日期 ·」前缀
    desc = text
    close = min([x for x in (text.find('）'), text.find(')')) if x >= 0] or [-1])
    if 0 <= close <= 100:
        desc = text[close + 1:].lstrip(' ·-—')
    else:
        pm2 = re.match(r'^归海录\s*·\s*20\d{2}-\d{2}-\d{2}\s*·\s*', text)
        if pm2:
            desc = text[pm2.end():]
    desc = re.sub(r'版权归属[:：].*$', '', desc).strip()
    desc = re.sub(r'转载请注明来源。?\s*$', '', desc).strip()
    return (date_m.group(0) if date_m else ''), dur, desc

def _first_para_text(html):
    for m in re.finditer(r'<p[^>]*>(.*?)</p>', html, re.S):
        t = re.sub(r'\s+', ' ', _clean_p_text(m.group(1))).strip()
        if t and t != '📌':
            return t
    return ''

# p17 失效兜底：外站海报（i.ytimg.com）加载失败时换成本地归海印章，不留破图；data-fb 防兜底图自身失败时死循环。
_POSTER_FB = ' onerror="if(!this.dataset.fb){this.dataset.fb=1;this.src=\'assets/boards/seal-wide.png?v=20261123p40\'}"'

# ---- Heading typography system (2026-11-13, user-approved combined version) ----
# Deterministic semantic segmentation for entry titles (h2) and section headings
# (h3/h4/h5): breaks only at punctuation breath points; bracketed units, names,
# quotes, numbers+units and trailing punctuation stay unbroken (<span class="nb">);
# break candidates are <wbr> between segments. v4 adds an unbreakable-run cap
# (13 chars): emergency cuts keep every line inside the narrowest content box
# (360px) so nothing is clipped by .entry{overflow:hidden}. Provenance:
# evidence/splitter_v4.py + evidence/heading_segment_v4.py (sandbox-measured
# over all 122 titles and 1435 headings at 360/390/768/1440).
# _ghl_esc uses quote=False to match pandoc text escaping (only & < >).
_ghl_esc = lambda s: _html.escape(s, quote=False)
_HEAD_RE = re.compile(r'<h([345])\b([^>]*)>(.*?)</h\1>', re.S)

STRONG_AFTER = set('\uff1f\uff01\u3002\uff1b\uff1a')
SECOND_AFTER = set('\uff0c\u3001\u00b7\u2026')
DASH = '\u2014'
OPENERS = {'\uff08': '\uff09', '(': ')', '\u300a': '\u300b', '\u300c': '\u300d', '\u201c': '\u201d', '\u2018': '\u2019'}
CLOSERS = set(OPENERS.values())
LONG_BRACKET_CUTS = set('\u00b7\uff1a\u3001\uff0c')

def _bracket_spans(s):
    spans = []
    stack = []
    for idx, ch in enumerate(s):
        if ch in OPENERS:
            stack.append((ch, idx))
        elif ch in CLOSERS:
            for j in range(len(stack) - 1, -1, -1):
                if OPENERS[stack[j][0]] == ch:
                    _, oi = stack.pop(j)
                    spans.append((oi, idx + 1))
                    break
    return spans

def _inside_sets(s):
    spans = _bracket_spans(s)
    short_in, long_in = set(), set()
    for a, b in spans:
        tgt = long_in if (b - a) > 14 else short_in
        for k in range(a, b):
            tgt.add(k)
    return short_in, long_in

def split_segments(text):
    n = len(text)
    short_in, long_in = _inside_sets(text)
    cuts = set()
    for i, ch in enumerate(text):
        if ch in OPENERS and i > 0 and (i - 1) not in short_in and (i - 1) not in long_in:
            cuts.add(i - 1)
        if i in short_in:
            continue
        if i in long_in:
            if ch in LONG_BRACKET_CUTS:
                cuts.add(i)
            continue
        if ch in STRONG_AFTER or ch in SECOND_AFTER:
            cuts.add(i)
        elif ch == DASH:
            if i + 1 >= n or text[i + 1] != DASH:
                cuts.add(i)
        elif ch == '>':
            cuts.add(i)
    segs, start = [], 0
    for i in range(n):
        if i in cuts and i + 1 < n:
            segs.append(text[start:i + 1])
            start = i + 1
    segs.append(text[start:])
    merged = []
    for s in segs:
        if merged and len(s.strip()) <= 2 and not (s and s[0] in OPENERS):
            merged[-1] += s
        else:
            merged.append(s)
    return [s for s in merged if s]

_SUB_AFTER = set('\u4e0e\u548c\u53ca\u7684\u4e4b\u5728\u662f\u4e3a\u5bf9\u4ece\u5411\u628a\u88ab\u8ba9\u7ed9')
_SUB_PUNCT = set('\u00b7\uff1a\u3001\uff0c')

def _is_bracket_unit(seg):
    t = seg.strip()
    return len(t) >= 2 and t[0] in OPENERS and OPENERS[t[0]] == t[-1]

def _sub_split(seg):
    """Split one overlong segment into 2 at the best internal point. Returns [seg] if no good point."""
    n = len(seg)
    if n <= 4:
        return [seg]
    bracket_unit = _is_bracket_unit(seg)
    cands = []
    for i in range(3, n - 4):
        ch = seg[i]
        nxt = seg[i + 1]
        if nxt in STRONG_AFTER or nxt in SECOND_AFTER or nxt in CLOSERS:
            continue
        ok = False
        if ch in (' ', '\n', '\t'):
            ok = True
        elif ch in _SUB_PUNCT:
            ok = True
        elif not bracket_unit and ch in _SUB_AFTER:
            ok = True
        elif not bracket_unit and ch in '\u5e74\u6708\u65e5' and i > 0 and seg[i - 1].isdigit():
            ok = True
        if ok:
            cands.append(i)
    if cands:
        mid = n / 2.0
        best = min(cands, key=lambda i: (abs((i + 1) - mid), -(i + 1)))
        return [seg[:best + 1], seg[best + 1:]]
    # fallback: exact middle, nudged off punctuation
    i = n // 2 - 1
    for _ in range(3):
        if seg[i + 1] in STRONG_AFTER or seg[i + 1] in SECOND_AFTER or seg[i + 1] in CLOSERS:
            i += 1
        else:
            break
    return [seg[:i + 1], seg[i + 1:]]

def split_part(text):
    segs = split_segments(text)
    sole = len(segs) == 1
    out = []
    for s in segs:
        if len(s) > 16 or (sole and len(s) > 14):
            parts = _sub_split(s)
            # one more pass if a part is still overlong
            refined = []
            for p in parts:
                if len(p) > 16:
                    refined.extend(_sub_split(p))
                else:
                    refined.append(p)
            out.extend(refined)
        else:
            out.append(s)
    return _cap_segments(out)

def _protection_spans(seg):
    spans = []
    stack = []
    for idx, ch in enumerate(seg):
        if ch in OPENERS:
            stack.append((ch, idx))
        elif ch in CLOSERS:
            for j in range(len(stack) - 1, -1, -1):
                if OPENERS[stack[j][0]] == ch:
                    _, oi = stack.pop(j)
                    spans.append((oi, idx + 1))
                    break
    for q in ('"', "'"):
        idxs = [k for k, c in enumerate(seg) if c == q]
        if len(idxs) >= 2 and len(idxs) % 2 == 0:
            for a, b in zip(idxs[::2], idxs[1::2]):
                content = seg[a + 1:b]
                if 0 < len(content) <= 8 and not any(c in STRONG_AFTER | SECOND_AFTER for c in content):
                    spans.append((a, b + 1))
    if '\u201c' not in seg:
        idxs = [k for k, c in enumerate(seg) if c == '\u201d']
        if len(idxs) >= 2 and len(idxs) % 2 == 0:
            for a, b in zip(idxs[::2], idxs[1::2]):
                content = seg[a + 1:b]
                if 0 < len(content) <= 8 and not any(c in STRONG_AFTER | SECOND_AFTER for c in content):
                    spans.append((a, b + 1))
    for m in re.finditer(r'\d+%?\s+[\u4e00-\u9fff]{1,3}', seg):
        spans.append((m.start(), m.end()))
    for m in re.finditer(r'(?<![A-Za-z0-9])[A-Za-z]\s+[\u4e00-\u9fff]{1,2}', seg):
        spans.append((m.start(), m.end()))
    for m in re.finditer(r'[A-Za-z]{2,}\s+[A-Za-z]{2,}', seg):
        if m.end() - m.start() <= 12:
            spans.append((m.start(), m.end()))
    # F1: / &-name runs
    for m in re.finditer(r'[\u4e00-\u9fffA-Za-z0-9]+(?:[/&\uff0b+][\u4e00-\u9fffA-Za-z0-9]+)+', seg):
        if m.end() - m.start() <= 14:
            spans.append((m.start(), m.end()))
    # F2: trailing separator stays with previous word
    m = re.search(r'([A-Za-z0-9]{1,8}|[\u4e00-\u9fff]{1,2})\s*([\u00b7>])\s*$', seg)
    if m and (m.end() - m.start()) <= 10:
        spans.append((m.start(), m.end()))
    m = re.search(r'([A-Za-z0-9]{1,8}|[\u4e00-\u9fff]{1,2})(\u2014+)\s*$', seg)
    if m and (m.end() - m.start()) <= 10:
        spans.append((m.start(), m.end()))
    m = re.search(r'([A-Za-z0-9]{1,8}|[\u4e00-\u9fff]{1,2}|[\)\uff09\u300b\u300d\u201d\u2019])\s*([\uff1f\uff01\u3002\uff1b\uff1a\uff0c\u3001\u2026])\s*$', seg)
    if m and (m.end() - m.start()) <= 10:
        spans.append((m.start(), m.end()))
    spans = sorted(set(spans))
    merged_spans = []
    for a, b in spans:
        if b - a > 14:
            continue
        if merged_spans and a < merged_spans[-1][1]:
            merged_spans[-1] = (merged_spans[-1][0], max(merged_spans[-1][1], b))
        else:
            merged_spans.append((a, b))
    return merged_spans


def _protect_units(seg):
    merged_spans = _protection_spans(seg)
    out, pos, n = [], 0, len(seg)
    for a, b in merged_spans:
        if a > pos:
            out.append(_ghl_esc(seg[pos:a]))
        out.append('<span class="nb">' + _ghl_esc(seg[a:b]) + '</span>')
        pos = b
    if pos < n:
        out.append(_ghl_esc(seg[pos:]))
    return ''.join(out) if out else _ghl_esc(seg)


# ---- v4 run cap ----
_CAP = 13
_OPP_AFTER = STRONG_AFTER | SECOND_AFTER | set('\u2014> \n\t')
_UNITS = set('\u5e74\u6708\u65e5\u65f6\u5206\u79d2\uff05%\u4e2a\u5c81\u500d\u5143\u70b9')
_CONNECTORS = set('/&+')
# Prefer emergency cuts right after a function word / particle: the break
# then lands between phrases instead of inside a word. Worth 2 chars of
# middle-distance when choosing among candidates.
_SOFT_AFTER = _SUB_AFTER | set('\u4e5f\u90fd\u5c31\u8fd8\u4e0d\u53c8\u518d\u66f4\u6700\u5f88\u4f1a\u80fd\u53ef\u8981\u7740\u4e86\u8fc7\u5f97\u5730\u5417\u5462\u554a\u5427\u5440\u4e48\u6709\u6ca1\u6216\u4f46\u800c\u6bd4\u8ddf\u540c\u5f53\u7528\u4ee5\u82e5\u5982\u5219\u624d\u771f\u597d\u4e0a\u4e0b\u91cc\u5916\u4e2d\u95f4\u524d\u540e')

def _same_quote_spans(s):
    spans = []
    for q, opener in (('"', None), ("'", None), ('\u201d', '\u201c'), ('\u2019', '\u2018')):
        if opener is not None and opener in s:
            continue
        idxs = [k for k, c in enumerate(s) if c == q]
        if len(idxs) >= 2 and len(idxs) % 2 == 0:
            for a, b in zip(idxs[::2], idxs[1::2]):
                spans.append((a, b + 1))
    return spans

def _cap_one(seg):
    if len(seg) <= _CAP:
        return [seg]
    intervals = _protection_spans(seg) + _bracket_spans(seg) + _same_quote_spans(seg)
    bad = set()
    for a, b in intervals:
        for p in range(a + 1, b):
            bad.add(p)
    n = len(seg)

    def safe(p):
        if p <= 0 or p >= n or p in bad:
            return False
        a, b = seg[p - 1], seg[p]
        if a in OPENERS or b in CLOSERS:
            return False
        if a in _CONNECTORS or b in _CONNECTORS:
            return False
        if a.isdigit() and (b.isdigit() or b in _UNITS):
            return False
        if (a in '.,' and b.isdigit()) or (a.isdigit() and b in '.,'):
            return False
        if a.isascii() and a.isalnum() and b.isascii() and b.isalnum():
            return False
        return True

    opp = [p for p in range(1, n) if seg[p - 1] in _OPP_AFTER and safe(p)]
    bounds = [0] + opp + [n]
    runs = [(bounds[i], bounds[i + 1]) for i in range(len(bounds) - 1)]
    if all(e - s <= _CAP for s, e in runs):
        return [seg]
    cuts = set()

    def split_run(s, e):
        if e - s <= _CAP:
            return
        cands = [p for p in range(s + 4, e - 3) if safe(p)]
        if not cands:
            return
        mid = (s + e) / 2
        p = min(cands, key=lambda x: (abs(x - mid) - (2.0 if seg[x - 1] in _SOFT_AFTER else 0.0), x))
        cuts.add(p)
        split_run(s, p)
        split_run(p, e)

    for s, e in runs:
        split_run(s, e)
    if not cuts:
        return [seg]
    out = []
    prev = 0
    for p in sorted(cuts):
        out.append(seg[prev:p])
        prev = p
    out.append(seg[prev:])
    return [x for x in out if x]

def _cap_segments(segs):
    out = []
    for s in segs:
        out.extend(_cap_one(s))
    return out

def segment_html(text):
    segs = split_part(text)
    parts = [_protect_units(s) for s in segs]
    return '<wbr>'.join(parts), segs

_TAG_RE = re.compile(r'<[^>]+>')

def _tokenize(inner):
    tokens = []
    pos = 0
    for m in _TAG_RE.finditer(inner):
        if m.start() > pos:
            tokens.append(('text', _html.unescape(inner[pos:m.start()])))
        tokens.append(('tag', m.group(0)))
        pos = m.end()
    if pos < len(inner):
        tokens.append(('text', _html.unescape(inner[pos:])))
    return tokens

def _is_label(seg):
    t = seg.strip()
    if len(t) > 9 or not t.endswith('\uff1a'):
        return False
    head = t[:-1]
    head = re.sub(r'^[^\u4e00-\u9fffA-Za-z0-9]+', '', head)
    head = re.sub(r'^[\u4e00-\u9fff0-9]{1,3}[\u3001\uff0e.]', '', head)
    return 1 <= len(head) <= 5 and all('\u4e00' <= c <= '\u9fff' for c in head)


def _merge_labels(segs):
    out = []
    i = 0
    while i < len(segs):
        if (i + 1 < len(segs) and _is_label(segs[i])
                and len(segs[i]) + len(segs[i + 1]) <= 16):
            out.append(segs[i] + segs[i + 1])
            i += 2
        else:
            out.append(segs[i])
            i += 1
    return out


def _whole_text_quote_spans(plain):
    spans = []
    for q, opener in (('"', None), ("'", None), ('\u201d', '\u201c'), ('\u2019', '\u2018')):
        if opener is not None and opener in plain:
            continue
        idxs = [k for k, c in enumerate(plain) if c == q]
        if len(idxs) >= 2 and len(idxs) % 2 == 0:
            for a, b in zip(idxs[::2], idxs[1::2]):
                content = plain[a + 1:b]
                if 0 < len(content) <= 8 and not any(c in STRONG_AFTER | SECOND_AFTER for c in content):
                    spans.append((a, b + 1))
    return spans


def segment_heading_html(inner):
    """Segment a heading's inner HTML (may contain <strong>) into wbr/.nb markup.

    Returns (new_inner_html, segments). Plain text is preserved exactly.
    """
    tokens = _tokenize(inner)
    plain = ''.join(t for k, t in tokens if k == 'text')
    if not plain.strip():
        return inner, [plain]
    segs = _merge_labels(split_part(plain))
    bounds = []
    acc = 0
    for s in segs:
        acc += len(s)
        bounds.append(acc)
    bound_set = set(bounds[:-1])
    prot = []
    off = 0
    for s in segs:
        for a, b in _protection_spans(s):
            prot.append((off + a, off + b))
        off += len(s)
    for a, b in _whole_text_quote_spans(plain):
        prot.append((a, b))
        bound_set = {x for x in bound_set if not (a < x < b)}
    out = []
    gi = 0
    for kind, val in tokens:
        if kind == 'tag':
            out.append(val)
            continue
        edges = {0, len(val)}
        for b in bound_set:
            if gi < b < gi + len(val):
                edges.add(b - gi)
        for a, b in prot:
            if gi < a < gi + len(val):
                edges.add(a - gi)
            if gi < b < gi + len(val):
                edges.add(b - gi)
        pts = sorted(edges)
        for x, y in zip(pts, pts[1:]):
            piece = val[x:y]
            g0, g1 = gi + x, gi + y
            is_prot = any(a <= g0 and g1 <= b for a, b in prot)
            esc = _ghl_esc(piece)
            if is_prot:
                out.append('<span class="nb">' + esc + '</span>')
            else:
                out.append(esc)
            if g1 in bound_set:
                out.append('<wbr>')
        gi += len(val)
    return ''.join(out), segs

# TTS 朗读播放器（2026-11-25）：莲花只留轮廓线（细描边、淡金、小而简），共两处——标题旁点缀＋进度条滑块。
_TTS_LOTUS_SVG = ('<svg viewBox="0 0 48 30" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M24 2.5 C27.6 7.5 28 12.5 26 17.2 C25.2 18.9 24.6 19.9 24 20.6 C23.4 19.9 22.8 18.9 22 17.2 C20 12.5 20.4 7.5 24 2.5 Z"/>'
    '<path d="M13.2 5.2 C17.8 7.2 20.6 11 21.2 15.4 C21.4 17 21.2 18.4 20.7 19.6 C19.2 19.1 17.6 18 16.3 16.4 C13.6 13.3 12.4 9.4 13.2 5.2 Z"/>'
    '<path d="M34.8 5.2 C30.2 7.2 27.4 11 26.8 15.4 C26.6 17 26.8 18.4 27.3 19.6 C28.8 19.1 30.4 18 31.7 16.4 C34.4 13.3 35.6 9.4 34.8 5.2 Z"/>'
    '<path d="M4.2 13 C8.4 13.3 12 15.3 13.8 18.6 C14.5 20 14.7 21.3 14.5 22.5 C12.8 22.4 11 21.7 9.6 20.5 C7 18.4 5.4 15.9 4.2 13 Z"/>'
    '<path d="M43.8 13 C39.6 13.3 36 15.3 34.2 18.6 C33.5 20 33.3 21.3 33.5 22.5 C35.2 22.4 37 21.7 38.4 20.5 C41 18.4 42.6 15.9 43.8 13 Z"/>'
    '<path d="M9 25 C13.8 27.4 18.8 28.5 24 28.5 C29.2 28.5 34.2 27.4 39 25"/>'
    '</svg>')

def _tts_player_html(sid):
    return (
        f'<div class="tts-player" data-female="audio/{sid}_female.mp3" data-male="audio/{sid}_male.mp3">'
        '<div class="tts-topword" aria-hidden="true">歸海錄</div>'
        f'<div class="tts-kicker">{_TTS_LOTUS_SVG}<span>文章朗读</span></div>'
        '<div class="tts-transport">'
        '<button class="tts-play" type="button" aria-label="播放朗读">'
        '<svg class="tts-ic-play" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>'
        '<svg class="tts-ic-pause" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6 5h4v14H6zM14 5h4v14h-4z"/></svg>'
        '</button>'
        '<div class="tts-progress" role="slider" aria-label="播放进度" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0" tabindex="0">'
        f'<div class="tts-trackwrap"><div class="tts-track"></div><div class="tts-fill"></div><div class="tts-thumb">{_TTS_LOTUS_SVG}</div></div>'
        '</div>'
        '<span class="tts-time"><span class="tts-cur">0:00</span> / <span class="tts-dur">--:--</span></span>'
        '</div>'
        '<div class="tts-emblem"><div class="tts-buddha" aria-hidden="true"></div></div>'
        '<div class="tts-row"><span class="tts-label">声音</span>'
        '<div class="tts-voice" data-active="female"><div class="tts-slider"></div>'
        '<button class="tts-voice-btn active" data-voice="female" type="button" aria-pressed="true">女声</button>'
        '<button class="tts-voice-btn" data-voice="male" type="button" aria-pressed="false">男声</button>'
        '</div></div>'
        '<div class="tts-row"><span class="tts-label">倍速</span>'
        '<button class="tts-speed" data-rate="0.75" type="button" aria-pressed="false">0.75×</button>'
        '<button class="tts-speed" data-rate="1" type="button" aria-pressed="false">1×</button>'
        '<button class="tts-speed active" data-rate="1.25" type="button" aria-pressed="true">1.25×</button>'
        '<button class="tts-speed" data-rate="1.5" type="button" aria-pressed="false">1.5×</button>'
        '<button class="tts-speed" data-rate="2" type="button" aria-pressed="false">2×</button>'
        '</div>'
        '<div class="tts-now">当前：<span class="tts-now-voice">女声</span> · <span class="tts-now-rate">1.25×</span></div>'
        f'<audio preload="none" src="audio/{sid}_female.mp3"></audio>'
        '</div>')

def wrap_entries(b):
    pat = re.compile(r'<h([23])\s+id="(ghl-\d+)">(.*?)</h\1>\n', re.S)
    matches = list(pat.finditer(b))
    if not matches:
        return b
    out = [b[:matches[0].start()]]
    for idx, m in enumerate(matches):
        lv, sid, title = m.group(1), m.group(2), m.group(3)
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(b)
        chunk = b[m.end():end]
        date_txt = TOC_DATE_BY_SID.get(sid, '')
        dur_txt = ''
        excerpt = ''
        db = re.search(r'<blockquote[^>]*>\s*<p>📌.*?</blockquote>', chunk, re.S)
        if db:
            date_txt, dur_txt, excerpt = _meta_parts(db.group(0))
            date_txt = date_txt or TOC_DATE_BY_SID.get(sid, '')
            chunk = chunk[:db.start()] + chunk[db.end():]
        if not excerpt:
            excerpt = _first_para_text(chunk)
        badge = date_txt or '未编年'
        if dur_txt:
            badge += ' · ' + dur_txt
        date_html = f'<span class="date">{_html.escape(badge)}</span>'
        ex_html = f'<span class="excerpt">{_html.escape(excerpt)}</span>' if excerpt else ''
        _title_text = _html.unescape(re.sub(r'<[^>]+>', '', title)).strip()
        _fb_url = 'feedback.html?title=' + urllib.parse.quote(_title_text, safe='')
        chunk += (f'<p class="entry-feedback"><a href="{_fb_url}">📮 这篇有错字或问题？反馈一下</a>'
                  f'<button type="button" class="share-btn" data-share data-title="{_html.escape(_title_text, quote=True)}">🔗 分享这篇</button></p>')
        _vid = _ENTRY_VIDEO.get(sid)
        if _vid:
            chunk = (f'<div class="evideo" id="{sid}-video"><button type="button" class="evideo-play" data-ev="{_vid}" aria-label="播放本篇视频">'
                     f'<img src="https://i.ytimg.com/vi/{_vid}/hqdefault.jpg" alt="" loading="lazy"{_POSTER_FB}><span class="evideo-btn">▶ 播放本篇视频</span></button>'
                     f'<p class="evideo-alt">看不了内嵌播放？<a href="https://www.youtube.com/watch?v={_vid}" target="_blank" rel="noopener">在 YouTube 打开 ↗</a></p></div>') + chunk
        # TTS 朗读播放器（2026-11-25）：仅当该篇女声音频文件已存在时注入，置于 entry-body 顶部；无音频不注入。
        if (HERE / 'audio' / f'{sid}_female.mp3').is_file():
            chunk = _tts_player_html(sid) + chunk
        chunk = _HEAD_RE.sub(lambda m: '<h%s%s>%s</h%s>' % (m.group(1), m.group(2), segment_heading_html(m.group(3))[0], m.group(1)), chunk)
        if re.search(r'<[a-zA-Z/]', title):
            print(f"WARN title contains tags, left unsegmented: {sid}")
            if '｜' in title:
                _t_main, _t_meta = title.split('｜', 1)
                title_html = f'<span class="t-main">{_t_main.strip()}</span><span class="t-meta">{_t_meta.strip()}</span>'
            else:
                title_html = title
        elif '｜' in _title_text:
            _t_main, _t_meta = _title_text.split('｜', 1)
            title_html = f'<span class="t-main">{segment_html(_t_main.strip())[0]}</span><span class="t-meta">{segment_html(_t_meta.strip())[0]}</span>'
        else:
            title_html = segment_html(_title_text)[0]
        out.append(
            f'<details class="entry" id="{sid}">'
            f'<summary><h2>{title_html}</h2>{date_html}{ex_html}</summary>'
            f'<div class="entry-body">' + chunk + '</div></details>')
    return ''.join(out)

body_html = wrap_entries(body_html)

# 4.55) 站点条目顺序 = 目录时间线（2026-10-18）：按 TOC 顺序重排 <details class="entry">
# 背景：Lark 正文里 Phase 3 回填条目仍在 10-18 之后；目录已按时间归位，站点正文也跟随目录。
def reorder_entries(b, order):
    pat = re.compile(r'<details class="entry" id="(ghl-\d+)">.*?</details>', re.S)
    matches = list(pat.finditer(b))
    if not matches:
        return b
    blocks = {m.group(1): m.group(0) for m in matches}
    prefix, suffix = b[:matches[0].start()], b[matches[-1].end():]
    ordered = [blocks[i] for i in order if i in blocks]
    seen = set(order)
    ordered += [m.group(0) for m in matches if m.group(1) not in seen]
    return prefix + ''.join(ordered) + suffix

_desired_order = [id_map[bid] for _text, bid in toc_items if bid in id_map]
body_html = reorder_entries(body_html, _desired_order)
print(f"OK: 条目顺序按目录重排（{len(_desired_order)} 条）")

# 4.6) 闭合 aside.toc，开启 main.content（4.5 之后才能定位条目起点）
j = body_html.find('<details class="entry"')
if j > 0:
    body_html = body_html[:j] + '</details></aside><main class="content">' + body_html[j:]
    body_html += '</main></div>'
else:
    body_html += '</details></aside></div>'

# 4.65) 旧锚兼容空 span（10-14）：按冻结的 legacy 映射在对应条目前注入 <span id="sec-NN" class="lanchor">，
# 锚随条目走、永不漂移；空 span 位于闭卡之外——无 JS 时浏览器原生跳转亦可命中
_rev_legacy = {}
for _k, _v in legacy_map.items():
    _rev_legacy.setdefault(_v, []).append(_k)
def inject_lanchors(b):
    def _rep(m):
        return ''.join(f'<span id="{k}" class="lanchor"></span>'
                       for k in sorted(_rev_legacy.get(m.group(1), []))) + m.group(0)
    return re.sub(r'<details class="entry" id="(ghl-\d+)">', _rep, b)
body_html = inject_lanchors(body_html)

# 4.7) 文档自带的 💜 简介 callout -> 引言段落（去重：页面标题下不再重复放简介）
def intro_repl(m):
    title, _, body = m.group(1).partition('</strong>')
    body = body.replace('每一段语音', '</p><p class="intro-copy">每一段语音', 1)
    body = body.replace('此合集按时间倒序整理', '</p><p class="intro-note">此合集按时间倒序整理', 1)
    extra = (m.group(2) or '').strip()
    extra_html = f'<p class="intro-copy">{extra}</p>' if extra else ''
    return f'<div class="intro"><p class="intro-title">{title}</strong></p><p class="intro-copy">{body}</p>{extra_html}</div>'

body_html = re.sub(
    r'<blockquote>\s*<p>💜</p>\s*<p>(<strong>归海2026.*?)</p>\s*(?:<p>(.*?)</p>\s*)?</blockquote>',
    intro_repl, body_html, count=1, flags=re.S)

# 4.8) 页脚「内容更新至」日期（10-14）：取全部条目徽章中最大合法日期——内容决定、保持幂等
_latest_date = ""
for _dspan in re.finditer(r'<span class="date">(.*?)</span>', body_html, re.S):
    for _dv in re.findall(r'20\d{2}-\d{2}-\d{2}', _dspan.group(1)):
        if _dv > _latest_date:
            _latest_date = _dv
_footer_date = f" ｜ 内容更新至 {_latest_date}" if _latest_date else ""
print(f"页脚日期: {_latest_date or '(未取到，省略)'}")

# 4.85) 术语点开小卡（p35，用户 2026-11-19 11:11 核准《术语点开小卡_词表提案_待核.md》）：
# 词表与释义逐字照核准表，不许改词、不许改释义、不许增减词；备选神通／天眼本次不做。
# 包词规则：只包 <div class="entry-body"> 内的 <p> 段落（不包标题、目录、链接文字、
# 「接着读」与路线行——两者在 _with_next_read 才注入，包词时尚未进入 block——、
# 合集钩子、页眉页脚、条目反馈行）；链接 <a> 内的文字不包；每篇文章每个词只包首次出现。
# 边界 guard（从语料实际出现定，见 /tmp/scan_terms.py 实查）：后一字／前一字落入下表即不包，
# 因该词已是更长复合词／专名／成词的一部分（如「修行者／修行人」里不包「修行」、
# 「法界天机／法界攻击／法界生物／法界师傅」里不包「法界」、「前世今生／前世因果」、
# 「因果轮回／前世因果／功德福报」成词时两边都不包）；其余如「天道法则／天道智慧／
# 因果层面／轮回体系／修行方法」属「术语＋另起一词」，照常包。跨标签断开的出现（如
# 修<strong>行</strong>）本次跳过不包，由后续出现补位；统计见构建日志。
_GLOSSARY = {
    '修行': '日常过日子里改自己、面对真实，不是躲起来空谈。站内说，修行不能脱离对真实世界的了解；连最起码的品德都没有，再谈修行都是空谈。',
    '天道': '天上运行的那套道理和法则，跟人间的道理不一样。人常把自己揣测的人间道理当成天道法则，一代一代传下去，就会越传越歪。',
    '因果': '以前做的事，会在后面结出对应的结果，像一张网一样连着，谁也绕不开。站内说，生死不是两端而是闭环，因果就是那张网。',
    '轮回': '人去世后，灵魂不是就没了，而是要再走一轮：过一道有时限的门，重新投胎做人。同一类日子过久了，还会在里面打转，站内叫它轮回惯性。',
    '福报': '人以前攒下的福分，体现在日子顺不顺、条件好不好上；福报厚的人顺顺利利、波折少。但认知配不上福报，错误也会拖得更久。',
    '前世': '这一世之前的某一世。比如一篇里说，一个孩子的病，牵出一段前世的事；前世做过的事，会连到今生来。',
    '法界': '看不见的那一界；那一边也有自己的规矩和账本。不过站内也提醒，不是所有的头疼、失眠、情绪低落，都是法界攻击。',
    '功德': '日常行善、帮人一点点攒下的好，会记下来。站内还讨论过，它能不能转送给别人。',
    '投胎': '人去世后，灵魂重新进一个新身体、再做一世人。站内说，这要过一道门，还要付成本；走错了，会投错地方。',
    '仙家': '另一界的同行者，常被问到怎么跟它沟通、怎么感恩。站内说，仙家是同行者，不是工具。',
}
_GLOSS_NEXT_GUARD = {
    '修行': {'者', '人'}, '天道': set(), '因果': {'故', '业', '轮'},
    '轮回': {'门', '惯', '优'}, '福报': set(), '前世': {'今', '因'},
    '法界': {'天', '攻', '生', '师'}, '功德': {'福', '寿', '光'},
    '投胎': {'序'}, '仙家': set(),
}
_GLOSS_PREV_GUARD = {
    '修行': set(), '天道': set(), '因果': {'世'}, '轮回': {'果'},
    '福报': {'德'}, '前世': set(), '法界': set(), '功德': set(),
    '投胎': set(), '仙家': set(),
}
_GLOSS_SKIP_P_CLASS = ('entry-feedback', 'evideo-alt', 'next-read-note', 'next-read-more')
_GLOSS_STATS = {'wrapped': {}, 'guarded': {}, 'split': 0, 'entries_with': {}}

def _wrap_glossary_para(inner, seen):
    """包一个 <p> 段落内的术语（首次出现／每词每篇一次）。inner 为段落 inner HTML。"""
    _toks = list(re.finditer(r'<[^>]+>|[^<]+', inner))
    _segs = []  # (tok_idx, text, wrappable)
    _plain = []
    _a_depth = 0
    for _ti, _tk in enumerate(_toks):
        _s = _tk.group(0)
        if _s.startswith('<'):
            _m = re.match(r'</?\s*([A-Za-z][A-Za-z0-9]*)', _s)
            _tag = _m.group(1).lower() if _m else ''
            if _tag == 'a':
                _a_depth += 0 if _s.startswith('</') else 1
                if _s.startswith('</'):
                    _a_depth = max(0, _a_depth - 1)
            _segs.append((_ti, '', False))
        else:
            _segs.append((_ti, _s, _a_depth == 0))
            _plain.append(_s)
    _text = ''.join(_plain)
    if not _text:
        return inner
    # plain offset -> (seg list idx, offset in seg)
    _bounds = []
    _pos = 0
    for _si, (_ti, _s, _w) in enumerate(_segs):
        if _s:
            _bounds.append((_pos, _pos + len(_s), _si))
            _pos += len(_s)
    _chosen = []  # (start, end, term, seg_idx)
    for _term in _GLOSSARY:
        if _term in seen:
            continue
        _at = 0
        while True:
            _j = _text.find(_term, _at)
            if _j < 0:
                break
            _k = _j + len(_term)
            _pc = _text[_j - 1] if _j > 0 else None
            _nc = _text[_k] if _k < len(_text) else None
            if _pc in _GLOSS_PREV_GUARD[_term] or _nc in _GLOSS_NEXT_GUARD[_term]:
                _GLOSS_STATS['guarded'][_term] = _GLOSS_STATS['guarded'].get(_term, 0) + 1
                _at = _k
                continue
            _seg = None
            for (_a, _b, _si) in _bounds:
                if _a <= _j and _k <= _b:
                    _seg = _si
                    break
            if _seg is None:
                _GLOSS_STATS['split'] += 1
                _at = _k
                continue
            if not _segs[_seg][2]:
                _at = _k
                continue
            _chosen.append((_j, _k, _term, _seg))
            seen.add(_term)
            break
    if not _chosen:
        return inner
    _chosen.sort()
    _out = []
    for _si, (_ti, _s, _w) in enumerate(_segs):
        if not _s:
            _out.append(_toks[_ti].group(0))
            continue
        _rel = [c for c in _chosen if c[3] == _si]
        if not _rel:
            _out.append(_s)
            continue
        _start = _bounds[[x[2] for x in _bounds].index(_si)][0]
        _buf = []
        _cur = 0
        for (_j, _k, _term, _sg) in sorted(_rel):
            _rs, _re = _j - _start, _k - _start
            _buf.append(_s[_cur:_rs])
            _buf.append('<span class="gterm" role="button" tabindex="0" data-term="'
                        + _term + '" aria-expanded="false">' + _term + '</span>')
            _GLOSS_STATS['wrapped'][_term] = _GLOSS_STATS['wrapped'].get(_term, 0) + 1
            _cur = _re
        _buf.append(_s[_cur:])
        _out.append(''.join(_buf))
    return ''.join(_out)

def _wrap_glossary_block(block):
    """包一个条目 block 的 entry-body 内各 <p> 段落；每词每篇只包首次出现。"""
    _m = re.search(r'(<div class="entry-body">)(.*)(</div></details>\s*)$', block, re.S)
    if not _m:
        return block
    _inner = _m.group(2)
    _seen = set()
    def _prep(_pm):
        _tag, _body = _pm.group(1), _pm.group(2)
        if any(_c in _tag for _c in _GLOSS_SKIP_P_CLASS):
            return _pm.group(0)
        return '<p' + _tag + '>' + _wrap_glossary_para(_body, _seen) + '</p>'
    _new = re.sub(r'<p([^>]*)>(.*?)</p>', _prep, _inner, flags=re.S)
    for _t in _seen:
        _GLOSS_STATS['entries_with'][_t] = _GLOSS_STATS['entries_with'].get(_t, 0) + 1
    return block[:_m.start()] + _m.group(1) + _new + _m.group(3) + block[_m.end():]

# 4.9) 分页构建（2026-10-19 施工）：抽取条目 → 按年份分页；首页/年份页/离线版分别组装。
# 旧单页 layout 脚手架在此丢弃；离线版仍用全集单页（不受 500KB 网页传输线约束）。
_ENTRY_RE = re.compile(
    r'((?:<span id="sec-[0-9]+" class="lanchor"></span>)*'
    r'<details class="entry" id="(ghl-\d+)">.*?</details>)', re.S)
_entry_blocks = [(m.group(2), m.group(0)) for m in _ENTRY_RE.finditer(body_html)]
if not _entry_blocks:
    print("WARN 未抽取到条目，分页构建将为空")
print(f"OK: 抽取条目 {len(_entry_blocks)} 条")
_entry_blocks = [(sid, _wrap_glossary_block(block)) for sid, block in _entry_blocks]
print(f"OK: 术语小卡包词 {_GLOSS_STATS['wrapped']} | 有包词篇数 {_GLOSS_STATS['entries_with']} | guard 跳过 {_GLOSS_STATS['guarded']} | 跨标签跳过 {_GLOSS_STATS['split']} 处")
assert len(_GLOSS_STATS['entries_with']) == 10, 'glossary must wrap in at least one entry per term'

def _entry_fields(block):
    tm = re.search(r'<h2>(.*?)</h2>', block, re.S)
    dm = re.search(r'<span class="date">(.*?)</span>', block, re.S)
    # 标题分行（t-main/t-meta 两 span）只改显示：抽标题时先把 span 交界复原为 ｜，下游 JSON-LD/feed/检索/接着读拿到的标题与改前逐字一致。
    _h2 = re.sub(r'</span>\s*<span class="t-meta">', '｜', tm.group(1)) if tm else ''
    title = _html.unescape(re.sub(r'<[^>]+>', '', _h2)).strip() if tm else ''
    meta = _html.unescape(re.sub(r'<[^>]+>', '', dm.group(1))).strip() if dm else ''
    return title, meta

_toc_text_by_sid = {}
for _text, _bid in toc_items:
    _sid = id_map.get(_bid)
    if _sid and _sid not in _toc_text_by_sid:
        _toc_text_by_sid[_sid] = _text

def _entry_year(sid, meta):
    m = re.search(r'(20\d{2})', meta)
    if m:
        return m.group(1)
    _tail = _toc_text_by_sid.get(sid, '').split('｜')[-1].strip()
    m = re.search(r'(20\d{2})', _tail)
    return m.group(1) if m else 'NODATE'

def _entry_date(sid, meta):
    m = re.search(r'20\d{2}-\d{2}(?:-\d{2})?', meta)
    if m:
        return m.group(0)
    _tail = _toc_text_by_sid.get(sid, '').split('｜')[-1].strip()
    m = re.search(r'20\d{2}-\d{2}(?:-\d{2})?|20\d{2}年', _tail)
    return m.group(0) if m else ''

_YEAR_LABEL = {'NODATE': '未编年'}

def _page_for_year(y):
    """年份页文件名：任意 20xx 自动生成；无日期统一 undated.html（10-19 动态化，防未来年份落错页）。"""
    return f"{y}.html" if re.fullmatch(r"20\d{2}", str(y)) else 'undated.html'

_entries = []
for _sid, _block in _entry_blocks:
    _title, _meta = _entry_fields(_block)
    _year = _entry_year(_sid, _meta)
    _entries.append({
        'id': _sid, 'block': _block, 'title': _title, 'meta': _meta,
        'year': _year, 'date': _entry_date(_sid, _meta),
        'page': _page_for_year(_year),
    })
def _series_for_title(t):
    if "独家访谈" in t: return "独家访谈"
    if "因果故事会" in t: return "因果故事会"
    if "100个职业" in t: return "100个职业"
    if "阴阳师漫谈" in t: return "阴阳师漫谈"
    if "奥德赛" in t: return "奥德赛专题"
    if "香包" in t: return "香包专题"
    if "景甜" in t or "孙宇晨" in t: return "景甜/孙宇晨"
    if "婴灵" in t or "堕胎" in t or "试管" in t: return "婴灵/堕胎"
    if "太岁" in t: return "太岁/流年"
    return "单篇/其他"

def _entry_chars(block):
    bm = re.search(r'<div class="entry-body">(.*)$', block, re.S)
    if not bm: return 0
    txt = re.sub(r'<p class="entry-feedback">.*?</p>', '', bm.group(1), flags=re.S)
    txt = _html.unescape(re.sub(r'<[^>]+>', '', txt))
    return len(re.sub(r'\s+', '', txt))

for _e in _entries:
    _e['series'] = _series_for_title(_e['title'])
    _e['chars'] = _entry_chars(_e['block'])
    _e['minutes'] = max(1, round(_e['chars'] / 400))

# 接着读（p18 清单①）：每条目末尾推同板块＋同系列的后续 2 篇。
# 数据只用现成的 board_map.json（板块）与 _series_for_title（系列标签）；不改 URL 与锚点结构。
_BOARD_MAP = {}
try:
    _BOARD_MAP = json.loads((HERE / "board_map.json").read_text(encoding="utf-8"))
except Exception as _bm_e:
    print("WARN board_map.json 读取失败，接着读跳过:", _bm_e)
_NR_N = len(_entries)
for _i, _e in enumerate(_entries):
    _bm = _BOARD_MAP.get(_e['id']) or {}
    _e['board'] = _bm.get('board')
    _e['board_name'] = _bm.get('board_name', '')
    _recs = []
    if _e['board']:
        _cands = []
        for _j, _x in enumerate(_entries):
            if _x['id'] == _e['id']:
                continue
            if (_BOARD_MAP.get(_x['id']) or {}).get('board') != _e['board']:
                continue
            _same_series = 1 if (_x['series'] == _e['series'] and _e['series'] != '单篇/其他') else 0
            _cands.append((_same_series, (_j - _i) % _NR_N, _x))
        _cands.sort(key=lambda t: (-t[0], t[1]))
        _recs = [c[2] for c in _cands[:2]]
    _e['next_reads'] = _recs
print(f"OK: 接着读 {sum(1 for _e in _entries if _e['next_reads'])} / {len(_entries)} 篇有推荐（同板块＋同系列优先、按目录顺序取后续）")

# 入门先读路线（p32，用户 2026-11-18 13:39 核准选篇）：每板块 10 篇，顺序即核准清单顺序，勿改。
# 与 build_reading_front.py 的 ROUTE_MAP 须逐字一致；标题取条目原文并去 EP 系列前缀（同 clean_title 口径），与核准清单逐字一致。
_ROUTE_MAP = {1: ['ghl-000018', 'ghl-000022', 'ghl-000020', 'ghl-000021', 'ghl-000005', 'ghl-000030', 'ghl-000028', 'ghl-000059', 'ghl-000060', 'ghl-000033'],
              2: ['ghl-000031', 'ghl-000106', 'ghl-000070', 'ghl-000088', 'ghl-000091', 'ghl-000087', 'ghl-000071', 'ghl-000089', 'ghl-000072', 'ghl-000050'],
              3: ['ghl-000003', 'ghl-000002', 'ghl-000123', 'ghl-000010', 'ghl-000012', 'ghl-000042', 'ghl-000051', 'ghl-000092', 'ghl-000037', 'ghl-000105'],
              4: ['ghl-000024', 'ghl-000026', 'ghl-000014', 'ghl-000076', 'ghl-000077', 'ghl-000062', 'ghl-000104', 'ghl-000055', 'ghl-000078', 'ghl-000102']}
_ROUTE_BY_ID = {e['id']: e for e in _entries}
_ROUTE_POS = {}
for _bn, _ids in _ROUTE_MAP.items():
    assert len(_ids) == 10 and len(set(_ids)) == 10, 'route map board ' + str(_bn)
    for _i, _rid in enumerate(_ids):
        assert _rid in _ROUTE_BY_ID and _ROUTE_BY_ID[_rid]['board'] == _bn, 'route map drift: ' + _rid
        _ROUTE_POS[_rid] = (_bn, _i + 1, _ids[_i + 1] if _i + 1 < 10 else None)
assert len(_ROUTE_POS) == 40, 'route map must hold 40 distinct articles'

# p47 搜索升级方案 A：破万法认知引擎外链（2026-11-17 评估结论，只挂 ghl-000033 文末「接着读」位置）。
# 数据字段：篇 id → (链接, 文案)。素净外链，新标签页打开，不嵌 iframe。只此一篇，不扩到别处。
_EXT_LINKS = {}  # p49: p47 外链不进活站（云端样稿保留）

def _route_title(t):
    _m = re.match(r'^EP\s?\d+\s+(.{1,14}?)·\s*(.+)$', t)
    if _m:
        return _m.group(2)
    return re.sub(r'^EP\s?\d+\s+', '', t)

def _route_next_html(e, href_for):
    _rp = _ROUTE_POS.get(e['id'])
    if not _rp:
        return ''
    _bn, _pos, _nxt = _rp
    _label = f'入门先读 · 第 {_pos}/10 篇'
    if _nxt:
        _nt = _ROUTE_BY_ID[_nxt]['title']
        return ('<div class="route-next" data-route-pos="' + str(_pos) + '">'
                '<span class="route-next-label">' + _label + '</span>'
                '<a href="' + href_for(_nxt) + '">下一篇：' + _html.escape(_route_title(_nt)) + ' →</a></div>')
    return ('<div class="route-next route-end" data-route-pos="10">'
            '<span class="route-next-label">' + _label + '</span>'
            '<span class="route-next-end">这一部的入门路线读完了。</span></div>')

_id_page = {e['id']: e['page'] for e in _entries}

_pages = {}
for _e in _entries:
    _pages.setdefault(_e['year'], []).append(_e)
print("OK: 分页 " + " / ".join(f"{_YEAR_LABEL.get(y, y)} {len(v)} 条" for y, v in _pages.items()))

# 简介（首页/离线版保留；年份页不重复放）
_m_intro = re.search(r'<div class="intro">.*?</div>', body_html, re.S)
_intro_html = _m_intro.group(0) if _m_intro else ''
if _m_intro:
    body_html = body_html.replace(_m_intro.group(0), '', 1)

def _toc_ul(items):
    return '<ul>' + "".join(
        f'<li><a href="#{e["id"]}">{_html.escape(_toc_text_by_sid.get(e["id"], e["title"]))}</a></li>'
        for e in items) + '</ul>'

def _month_nav_html(items):
    # p19 年份页长页定位：按月份跳到该月首篇（只用现有 #ghl-xxx 锚点，不新增锚点、不改 URL）
    _months = {}
    _order = []
    for e in items:
        _d = e.get('date') or ''
        if len(_d) < 7 or not re.fullmatch(r'20\d{2}-\d{2}', _d[:7]):
            continue
        _m = _d[:7]
        if _m not in _months:
            _months[_m] = [1, e['id']]
            _order.append(_m)
        else:
            _months[_m][0] += 1
    if len(_order) < 2:
        return ''
    _chips = ''.join(
        f'<a href="#{_months[_m][1]}">{int(_m[5:])}月 · {_months[_m][0]}篇</a>'
        for _m in _order)
    return ('<nav class="month-nav" aria-label="按月份定位">'
            '<span class="month-nav-label">按月份定位</span>' + _chips + '</nav>')

def _next_read_html(e, href_for):
    _recs = e.get('next_reads') or []
    if not _recs:
        return ''
    _lis = ''
    for r in _recs:
        _meta = ' · '.join([p for p in [r.get('date') or '',
                                        r['series'] if r['series'] != '单篇/其他' else '',
                                        e['board_name']] if p])
        _lis += ('<li><a href="' + href_for(r['id']) + '">' + _html.escape(r['title']) + '</a>'
                 '<span>' + _html.escape(_meta) + '</span></li>')
    _ext = ''
    if e['id'] in _EXT_LINKS:
        _url, _label = _EXT_LINKS[e['id']]
        _ext = ('<p class="next-read-ext"><a href="' + _url + '" target="_blank" rel="noopener">'
                + _html.escape(_label) + ' →</a></p>')
    return ('<div class="next-read"><h3>接着读</h3>'
            '<p class="next-read-note">同属「' + _html.escape(e['board_name']) + '」的后续篇目</p><ul>' + _lis + '</ul>'
            '<p class="next-read-more"><a href="board' + str(e['board']) + '.html">看「'
            + _html.escape(e['board_name']) + '」全部文章 →</a></p>' + _ext + '</div>')

def _with_next_read(block, e, href_for):
    _nr = _next_read_html(e, href_for)
    _rt = _route_next_html(e, href_for)
    if not _nr and not _rt:
        return block
    _head, _sep, _tail = block.rpartition('</div></details>')
    if not _sep:
        print(f"WARN 接着读注入点缺失: {e['id']}")
        return block
    return _head + _rt + _nr + '</div></details>' + _tail

def _layout_html(items, href_for=None):
    _hf = href_for or _online_href
    return ('<div class="layout"><aside class="toc"><details class="tocm">'
            '<summary>📋 目录</summary>' + _toc_ul(items) +
            '</details></aside><main class="content">' +
            "".join(_with_next_read(e['block'], e, _hf) for e in items) + '</main></div>')

def _latest_section(n=10):
    lis = []
    for e in _entries[:n]:
        _disp = e['date'] or _YEAR_LABEL.get(e['year'], e['year'] if e['year'] != 'NODATE' else '')
        lis.append(
            '<li class="latest-item"><a href="' + e['page'] + '#' + e['id'] + '">'
            '<span class="latest-date">' + _html.escape(_disp) + '</span>'
            '<span class="latest-title">' + _html.escape(e['title']) + '</span></a></li>')
    return ('<section class="latest" id="latest"><h2>最新更新</h2>'
            '<ul class="latest-list">' + "".join(lis) + '</ul></section>')

def _years_section():
    cards = []
    _ys = sorted((y for y in _pages if y != 'NODATE'), reverse=True)
    if 'NODATE' in _pages:
        _ys.append('NODATE')
    for y in _ys:
        cards.append(
            '<a class="year-card" href="' + _page_for_year(y) + '">'
            '<strong>' + _YEAR_LABEL.get(y, y) + '</strong>'
            '<span>' + str(len(_pages[y])) + ' 篇</span></a>')
    return ('<section class="years" id="years"><h2>按年份浏览</h2>'
            '<div class="year-grid">' + "".join(cards) + '</div>'
            '<p class="years-more"><a href="all.html">查看全部 ' + str(len(_entries)) + ' 篇 →</a></p></section>')

def _guide_section(href_for):
    try:
        _known_ids = set(id_map.values())
        _miss = sorted({r["id"] for g in GUIDE for r in g["reads"]} - _known_ids |
                       {k for k in ALIASES if k not in _known_ids})
        if _miss:
            print("WARN guide/aliases 引用缺失 id:", _miss)
        _min = {e["id"]: e.get("minutes") for e in _entries}
        _cards = []
        for _gi, g in enumerate(GUIDE, 1):
            _reads = [r for r in g["reads"] if r["id"] in _known_ids]
            if not _reads:
                continue
            _chips = "".join(
                f'<button type="button" class="ft-chip" data-q="{_html.escape(c, quote=True)}">{_html.escape(c)}</button>'
                for c in g["chips"])
            def _ritem(r):
                _m = _min.get(r["id"])
                _ms = f'<span class="ft-min">约{_m}分钟阅读</span>' if _m else ""
                return (f'<li><span class="ft-r">{_html.escape(r["role"])}</span>'
                        f'<a href="{href_for(r["id"])}">{_html.escape(r["label"])}</a>{_ms}</li>')
            _ritems = "".join(_ritem(r) for r in _reads)
            _cards.append(
                f'<article class="ftcard"><span class="ft-num">第{_gi}条</span><h3 class="ft-t">{_html.escape(g["title"])}</h3>'
                f'<p class="ft-scene">{_html.escape(g["scene"])}</p>'
                f'<blockquote class="ft-quote"><p>{_html.escape(g["quote"])}</p>'
                f'<cite>— <a href="{href_for(_reads[0]["id"])}">{_html.escape(_reads[0]["label"])}</a></cite></blockquote>'
                f'<div class="ft-chips">{_chips}</div>'
                f'<ul class="ft-reads">{_ritems}</ul>'
                f'<p class="ft-notice">{_html.escape(g["notice"])}</p></article>')
        if not _cards:
            return ""
        _primary = "".join(_cards)
        _more = ""
        print(f"OK: 「第一次来」区 {len(_cards)} 卡")
        return ('<section class="firsttime" id="firsttime"><h2 class="ft-h">第一次来？从这里出发</h2>'
                '<p class="ft-sub">按场景导航 · 推荐与提示为编辑整理，非原典内容 · 顺序为编辑建议，可跳读</p>'
                '<div class="ftcards">' + _primary + '</div>' + _more + '</section>')
    except Exception as e:
        print("WARN 「第一次来」区生成失败:", e)
        return ""

def _online_href(sid):
    return _id_page.get(sid, 'index.html') + '#' + sid

def _offline_href(sid):
    return '#' + sid

_guide_online = _guide_section(_online_href)
_guide_offline = _guide_section(_offline_href)

# 首页/年份页正文
_NEWCOMER_HTML = (
    '<section class="newcomer"><h2>第一次打开归海录？</h2>'
    f'<p><strong>归海录是什么：</strong>志远行空日常分享与视频讲法的文字合集，'
    f'共 {len(_entries)} 篇，按时间倒序更新。</p>'
    '<p><strong>给谁看：</strong>第一次接触的新人，不需要任何前置知识。</p>'
    '<p><strong>从哪开始（三步）：</strong>1. 在下面 11 条问题路线里选一条最像你现状的；'
    '2. 先读每条路线里标“先读”的那篇；'
    '3. 再去“最新更新”看看最近在讲什么。</p>'
    '<p class="newcomer-note">以上为编辑整理的新人指引，非原典内容。</p></section>'
)
# 新人前门（试点 10 篇）：编辑整理层，与正文源 guihailu.md 分离。
# 数据只用试点选材表的篇目信息（标题、目录日期、挑选理由方向）；不编造原文没有的情节、
# 不编播放量与链接；全文链接层一律写“发布时由站内目录对应填入”。
_NEWCOMER_DOOR_HTML = (
    '<p class="newcomer-note">新人入口：<a href="newcomer.html">10 篇试点新人页 →</a>'
    '（看完视频后的下一站，不是视频文字的重播）</p>'
)
_NEWCOMER_PAGES = [
    {
        "title": "普通人能修炼开天眼吗？马斯克的脑机接口、诺贝尔奖离天眼还差多远｜天眼和法眼详解",
        "date": "2026-10-20",
        "anchor": "你刚看的那支视频：志远行空 2026-10-20《普通人能修炼开天眼吗？马斯克的脑机接口、诺贝尔奖离天眼还差多远｜天眼和法眼详解》（视频原长 23:49）。这一页是那支视频的下一站，不是视频文字的重播。",
        "hook": "普通人能修炼开天眼吗？从诺贝尔奖的光控脑细胞、马斯克的脑机接口讲起，讲到天眼的一天和识破假菩萨的法眼，最后结论却不浪漫——先天的神通，靠后天是练不出来的。",
        "taste_q": "一个问题：科学都快摸到玄学了，普通人是不是很快就能人人开天眼？",
        "taste_story": "故事梗概：讲述者先拿科学实验打比方——光点亮老鼠脑细胞、脑机接口靠意念打字，再讲到天眼的一天：街上穿人的鬼、寺庙半空的招聘启事、饭桌上每个人身上冒的光，最后讲到连顶级天眼也看不穿的幻境。",
        "heart": "一句心性落点：把神通看明白了，不依赖它，也不向往它——这才是这一期真正想留下的东西。",
        "points": [
            "科学那边是光点亮脑细胞、脑机接口靠意念打字，讲述者把这和法界的“打念”放在一起比较，但这只是他体系内的比较，不是科学结论。",
            "天眼有“有迹可查”的验证说法（信封里的字、隔空写的字都能看出来），而“有感觉”“眼前有亮光”不算开天眼，市面上的开天眼课程在他看来很可疑。",
            "法眼看的不是更远，而是“规则成像”，并且能识破幻化成菩萨样子的幻境；但先天的天眼、法眼靠后天练不出来，感觉不等于神通，练习得来的敏锐感知也不能当成神通去给人看事。",
        ],
        "related": [
            ("普通人还可以修仙吗？动物、鬼又是怎么修炼的？｜阴阳师聊六道诸界", "2026-10-10"),
            ("你遇到的鬼，最多只是“高启强”——认知层级与法界资源", "2026-09-12"),
        ],
        "self_q": "你有没有把“有感觉”当成过“有能力”？在哪件事上？先写下来，不用急着下结论。",
        "source": "内容整理自志远行空分享，编辑整理部分非原典内容。来源：归海录主文档《普通人能修炼开天眼吗？马斯克的脑机接口、诺贝尔奖离天眼还差多远｜天眼和法眼详解》一节（目录日期 2026-10-20，志远行空 YouTube 视频，原长 23:49）。",
        "tier": "公开层（前门味道层 + 路径层）。本页涉及法界天机类内容，只给味道，不写任何“如何开天眼”的操作步骤，不写符箓、法器使用细节。",
        "boundary": "文中关于天眼、法眼、打念、幻境的说法，属于讲述者个人经验与信仰解释，不是科学结论。本页为故事与修行分享整理，不构成医疗、财务或人生决策建议；编辑整理部分非原典内容。若持续出现幻视、幻听、失眠、焦虑或被害感，请优先寻求精神科、心理或医疗专业帮助。",
        "draft": False,
    },
    {
        "title": "马斯克会飞的车，能让人类更好吗？偷梅艳芳骨灰，真能借运？｜文明的两面 · 九月九登天门 · 三魂七魄",
        "date": "2026-10-18",
        "anchor": "你刚看的那支视频：志远行空 2026-10-18《马斯克会飞的车，能让人类更好吗？偷梅艳芳骨灰，真能借运？｜文明的两面 · 九月九登天门 · 三魂七魄》。这一页是那支视频的下一站，不是视频文字的重播。",
        "hook": "马斯克会飞的车，能让人类更好吗？再追问一句：偷骨灰真能借运吗？两个问题放在一起，问的其实是同一件事——外面的东西变好了，人就变好了吗？",
        "taste_q": "一个问题：东西越新、越快，人是不是就过得越好？",
        "taste_story": "故事梗概（草稿方向）：从马斯克与文明话题这些离新人生活近的现代锚点出发，再落到借运传闻的边界；具体故事细节待编辑对照原文审定后补齐。",
        "heart": "一句心性落点（草稿方向）：先看清自己在求什么，再谈外面的东西好不好。",
        "points": [
            "要点方向：从“飞车”这个现代锚点出发，先把“能让人类更好吗”这个问题讲清楚。",
            "要点方向：借运类传闻只讲问题与边界，不给判断与处置。",
            "要点方向（心性落点）：追问之前，先看自己在求什么——想要“更好”的那份心先安放好。",
        ],
        "related": [
            ("为什么我能跳出人生脚本，你却一再重演？", "2026-09-29"),
            ("三个人一场局：从景甜、孙宇晨、胡锡进看懂人、运、局与轮回", "2026-09-17"),
        ],
        "self_q": "你有没有把“更新的东西”等同于“更好的生活”？在哪件事上？",
        "source": "内容整理自志远行空分享，编辑整理部分非原典内容。来源：归海录主文档该篇（目录日期 2026-10-18）。",
        "tier": "公开层（味道层 + 路径层）。",
        "boundary": "文中关于文明、借运、法界的说法，属于讲述者个人经验与信仰解释，不是科学结论。本页为故事与修行分享整理，不构成医疗、财务或人生决策建议；编辑整理部分非原典内容。",
        "draft": True,
    },
    {
        "title": "缅北“活人祭天”，天收不收？修仙者讲打生桩、发毒誓和借运挪运｜主神意志",
        "date": "2026-10-17",
        "anchor": "你刚看的那支视频：志远行空 2026-10-17《缅北“活人祭天”，天收不收？修仙者讲打生桩、发毒誓和借运挪运｜主神意志》。这一页是那支视频的下一站，不是视频文字的重播。",
        "hook": "缅北“活人祭天”，天收不收？打生桩、发毒誓、借运挪运这些词，新人会主动追问——这一页只讲问题与边界，不讲做法。",
        "taste_q": "一个问题：拿活人去换运，天到底收不收？",
        "taste_story": "故事梗概（草稿方向）：围绕标题里的追问词展开——打生桩、发毒誓、借运挪运先讲清是“问题”，不是方法；具体故事细节待编辑对照原文审定后补齐。",
        "heart": "一句心性落点（草稿方向）：猎奇的问题走到头，还是要回到自己：我到底在怕什么、在求什么。",
        "points": [
            "要点方向：打生桩、发毒誓、借运挪运这些词先讲清是“问题”，不是方法。",
            "要点方向：主神意志类话题只给味道，不给完整操作细节与个人判断处置。",
            "要点方向（心性落点）：从追问回到心性自问——恐惧和欲求才是要先看清的东西。",
        ],
        "related": [
            ("普通人能修炼开天眼吗？马斯克的脑机接口、诺贝尔奖离天眼还差多远｜天眼和法眼详解", "2026-10-20"),
            ("你遇到的鬼，最多只是“高启强”——认知层级与法界资源", "2026-09-12"),
        ],
        "self_q": "听到这类传闻时，你第一反应是害怕、好奇，还是想试试？先诚实写下来。",
        "source": "内容整理自志远行空分享，编辑整理部分非原典内容。来源：归海录主文档该篇（目录日期 2026-10-17）。",
        "tier": "公开层（仅味道层，不给操作细节）。",
        "boundary": "文中关于祭天、打生桩、发毒誓、借运的说法，属于讲述者个人经验与信仰解释，不是科学结论；不写任何操作步骤、法器符箓细节与个人判断处置。本页为故事与修行分享整理，不构成医疗、财务或人生决策建议；编辑整理部分非原典内容。",
        "draft": True,
    },
    {
        "title": "在澳门、东南亚顶级赌场工作有多幸福？接待王储、收高额小费，连「小鬼」都有业绩考核｜3 位赌场从业者亲述潜规则",
        "date": "2026-10-11",
        "anchor": "你刚看的那支视频：志远行空 2026-10-11《在澳门、东南亚顶级赌场工作有多幸福？接待王储、收高额小费，连「小鬼」都有业绩考核｜3 位赌场从业者亲述潜规则》。这一页是那支视频的下一站，不是视频文字的重播。",
        "hook": "在顶级赌场工作有多幸福？三位从业者亲述潜规则——不用玄学背景就能读，读完再想想：看着光鲜的日子，里面到底是什么。",
        "taste_q": "一个问题：看着最光鲜的工作，过得就最幸福吗？",
        "taste_story": "故事梗概（草稿方向）：以三位从业者亲述的现实故事为入口；具体故事细节待编辑对照原文审定后补齐。",
        "heart": "一句心性落点（草稿方向）：从猎奇转向看自己的欲求与选择——羡慕的东西，拿到了又怎样。",
        "points": [
            "要点方向：三位从业者的现实故事是入口，不用玄学背景就能读。",
            "要点方向：“小鬼”也有业绩考核这类细节只当故事听，不展开法界解释。",
            "要点方向（心性落点）：从“看着幸福”转向问自己：我羡慕的到底是什么。",
        ],
        "related": [
            ("聪明人为什么会突然变蠢？一年亏掉 6 个亿，败运来临时，人会亲手走进死局", "2026-09-30"),
            ("三个人一场局：从景甜、孙宇晨、胡锡进看懂人、运、局与轮回", "2026-09-17"),
        ],
        "self_q": "有没有一份你曾经很羡慕的工作或生活？现在再看，你羡慕的是它本身，还是它带来的感觉？",
        "source": "内容整理自志远行空分享，编辑整理部分非原典内容。来源：归海录主文档该篇（目录日期 2026-10-11）。",
        "tier": "公开层（味道层 + 路径层）。",
        "boundary": "文中关于法界、因果的说法，属于讲述者个人经验与信仰解释，不是科学结论。本页为故事与修行分享整理，不构成医疗、财务或人生决策建议；编辑整理部分非原典内容。",
        "draft": True,
    },
    {
        "title": "普通人还可以修仙吗？动物、鬼又是怎么修炼的？｜阴阳师聊六道诸界",
        "date": "2026-10-10",
        "anchor": "你刚看的那支视频：志远行空 2026-10-10《普通人还可以修仙吗？动物、鬼又是怎么修炼的？｜阴阳师聊六道诸界》。这一页是那支视频的下一站，不是视频文字的重播。",
        "hook": "普通人还可以修仙吗？这是新人最常问的入门问题——这一页直接回答它，再往前一步问：动物、鬼又是怎么修炼的。",
        "taste_q": "一个问题：普通人到底能不能修？",
        "taste_story": "故事梗概（草稿方向）：以“普通人能不能修”这个入门问题为入口，再把动物、鬼的修炼放在六道诸界的框架里讲；具体细节待编辑对照原文审定后补齐。",
        "heart": "一句心性落点（草稿方向）：修不修先问自己为什么想修——答案不在方法里，在动机里。",
        "points": [
            "要点方向：普通人到底能不能修，先把问题本身讲清楚。",
            "要点方向：动物、鬼的修炼放在六道诸界的框架里讲，不展开细节。",
            "要点方向（心性落点）：修不修先问自己为什么想修。",
        ],
        "related": [
            ("普通人能修炼开天眼吗？马斯克的脑机接口、诺贝尔奖离天眼还差多远｜天眼和法眼详解", "2026-10-20"),
            ("你遇到的鬼，最多只是“高启强”——认知层级与法界资源", "2026-09-12"),
        ],
        "self_q": "如果普通人真的能修，你最想先修掉自己身上的哪一点？",
        "source": "内容整理自志远行空分享，编辑整理部分非原典内容。来源：归海录主文档该篇（目录日期 2026-10-10）。",
        "tier": "公开层（味道层 + 路径层）。",
        "boundary": "文中关于修仙、六道诸界的说法，属于讲述者个人经验与信仰解释，不是科学结论。本页为故事与修行分享整理，不构成医疗、财务或人生决策建议；编辑整理部分非原典内容。",
        "draft": True,
    },
    {
        "title": "聪明人为什么会突然变蠢？一年亏掉 6 个亿，败运来临时，人会亲手走进死局",
        "date": "2026-09-30",
        "anchor": "你刚看的那支视频：志远行空 2026-09-30《聪明人为什么会突然变蠢？一年亏掉 6 个亿，败运来临时，人会亲手走进死局》。这一页是那支视频的下一站，不是视频文字的重播。",
        "hook": "聪明人为什么会突然变蠢？一年亏掉 6 个亿——败运来临时，人会亲手走进死局。这一页贴近现实焦虑，读完转到心性落点。",
        "taste_q": "一个问题：明明很聪明的人，怎么会亲手把自己送进死局？",
        "taste_story": "故事梗概（草稿方向）：以败运与人生转折为入口；具体故事细节待编辑对照原文审定后补齐。",
        "heart": "一句心性落点（草稿方向）：转折处先看自己的选择——局是走进去的，也就能走出来。",
        "points": [
            "要点方向：败运来临时人会亲手走进死局，先讲故事层面的问题。",
            "要点方向：从“亏掉 6 个亿”看转折，不做个人财运判断。",
            "要点方向（心性落点）：转折处先看自己的选择。",
        ],
        "related": [
            ("为什么我能跳出人生脚本，你却一再重演？", "2026-09-29"),
            ("三个人一场局：从景甜、孙宇晨、胡锡进看懂人、运、局与轮回", "2026-09-17"),
        ],
        "self_q": "回想一次你明知不对还是做了的决定，当时是什么推了你一把？",
        "source": "内容整理自志远行空分享，编辑整理部分非原典内容。来源：归海录主文档该篇（目录日期 2026-09-30）。",
        "tier": "公开层（味道层 + 路径层）。",
        "boundary": "文中关于败运、因果的说法，属于讲述者个人经验与信仰解释，不是科学结论。本页为故事与修行分享整理，不构成医疗、财务或人生决策建议；编辑整理部分非原典内容。",
        "draft": True,
    },
    {
        "title": "为什么我能跳出人生脚本，你却一再重演？",
        "date": "2026-09-29",
        "anchor": "你刚看的那支视频：志远行空 2026-09-29《为什么我能跳出人生脚本，你却一再重演？》。这一页是那支视频的下一站，不是视频文字的重播。",
        "hook": "为什么我能跳出人生脚本，你却一再重演？人生脚本与重复模式是心性类题目——这一页是漏斗里“从好奇转向自己”的路标页。",
        "taste_q": "一个问题：同样的人生，为什么有人跳出来了，有人一再重演？",
        "taste_story": "故事梗概（草稿方向）：以“人生脚本”与“重演”这两个词为入口；具体细节待编辑对照原文审定后补齐。",
        "heart": "一句心性落点（草稿方向）：跳出脚本先从看见模式开始——看不见，就只能重演。",
        "points": [
            "要点方向：什么是“人生脚本”与“重演”，先把问题本身讲清楚。",
            "要点方向：从重演里找自己的模式，不给个人诊断。",
            "要点方向（心性落点）：跳出脚本先从看见模式开始。",
        ],
        "related": [
            ("聪明人为什么会突然变蠢？一年亏掉 6 个亿，败运来临时，人会亲手走进死局", "2026-09-30"),
            ("普通人还可以修仙吗？动物、鬼又是怎么修炼的？｜阴阳师聊六道诸界", "2026-10-10"),
        ],
        "self_q": "你人生里有没有一再重演的一幕？把它写下来，不用急着解释。",
        "source": "内容整理自志远行空分享，编辑整理部分非原典内容。来源：归海录主文档该篇（目录日期 2026-09-29）。",
        "tier": "公开层（味道层 + 路径层）。",
        "boundary": "文中关于人生脚本、轮回的说法，属于讲述者个人经验与信仰解释，不是科学结论。本页为故事与修行分享整理，不构成医疗、财务或人生决策建议；编辑整理部分非原典内容。",
        "draft": True,
    },
    {
        "title": "范冰冰为什么还能翻身：借《地母》说透降头、阴牌与古曼童",
        "date": "2026-09-27",
        "anchor": "你刚看的那支视频：志远行空 2026-09-27《范冰冰为什么还能翻身：借《地母》说透降头、阴牌与古曼童》。这一页是那支视频的下一站，不是视频文字的重播。",
        "hook": "范冰冰为什么还能翻身？借《地母》说透降头、阴牌与古曼童——名人话题带法界内容，好奇心强，这一页只给味道。",
        "taste_q": "一个问题：名人的翻身，和降头、阴牌、古曼童到底有没有关系？",
        "taste_story": "故事梗概（草稿方向）：以名人话题为入口，降头、阴牌、古曼童只讲问题与边界；具体故事细节待编辑对照原文审定后补齐。",
        "heart": "一句心性落点（草稿方向）：猎奇的问题走到头，还是要回到自己：我到底在羡慕什么、在怕什么。",
        "points": [
            "要点方向：名人话题是入口，降头、阴牌、古曼童只讲问题与边界。",
            "要点方向：不给任何操作细节与个人判断处置。",
            "要点方向（心性落点）：从猎奇转向心性自问。",
        ],
        "related": [
            ("三个人一场局：从景甜、孙宇晨、胡锡进看懂人、运、局与轮回", "2026-09-17"),
            ("你遇到的鬼，最多只是“高启强”——认知层级与法界资源", "2026-09-12"),
        ],
        "self_q": "看到名人翻身的故事时，你第一反应是羡慕、怀疑，还是想学？先诚实写下来。",
        "source": "内容整理自志远行空分享，编辑整理部分非原典内容。来源：归海录主文档该篇（目录日期 2026-09-27）。",
        "tier": "公开层（仅味道层，不给操作细节）。",
        "boundary": "文中关于降头、阴牌、古曼童的说法，属于讲述者个人经验与信仰解释，不是科学结论；不写任何操作步骤、法器符箓细节与个人判断处置。本页为故事与修行分享整理，不构成医疗、财务或人生决策建议；编辑整理部分非原典内容。",
        "draft": True,
    },
    {
        "title": "三个人一场局：从景甜、孙宇晨、胡锡进看懂人、运、局与轮回",
        "date": "2026-09-17",
        "anchor": "你刚看的那支视频：志远行空 2026-09-17《三个人一场局：从景甜、孙宇晨、胡锡进看懂人、运、局与轮回》。这一页是那支视频的下一站，不是视频文字的重播。",
        "hook": "三个人一场局：从景甜、孙宇晨、胡锡进看懂人、运、局与轮回——具体人物讲抽象概念，新人不用先补概念就能对上号。",
        "taste_q": "一个问题：什么叫“局”？人、运、局、轮回之间到底是什么关系？",
        "taste_story": "故事梗概（草稿方向）：以三个人一场局为入口；具体人物与事件细节待编辑对照原文审定后补齐。",
        "heart": "一句心性落点（草稿方向）：看局先看自己在局里的位置——位置看清了，局就松动了。",
        "points": [
            "要点方向：从三个人一场局讲清“局”这个词的问题。",
            "要点方向：人、运、局、轮回四个词先分清，不做个人命运判断。",
            "要点方向（心性落点）：看局先看自己在局里的位置。",
        ],
        "related": [
            ("为什么我能跳出人生脚本，你却一再重演？", "2026-09-29"),
            ("聪明人为什么会突然变蠢？一年亏掉 6 个亿，败运来临时，人会亲手走进死局", "2026-09-30"),
        ],
        "self_q": "你现在有没有觉得自己正在某个“局”里？那个局里，你的位置在哪里？",
        "source": "内容整理自志远行空分享，编辑整理部分非原典内容。来源：归海录主文档该篇（目录日期 2026-09-17）。",
        "tier": "公开层（味道层 + 路径层）。",
        "boundary": "文中关于人、运、局、轮回的说法，属于讲述者个人经验与信仰解释，不是科学结论。本页为故事与修行分享整理，不构成医疗、财务或人生决策建议；编辑整理部分非原典内容。",
        "draft": True,
    },
    {
        "title": "你遇到的鬼，最多只是“高启强”——认知层级与法界资源",
        "date": "2026-09-12",
        "anchor": "你刚看的那支视频：志远行空 2026-09-12《你遇到的鬼，最多只是“高启强”——认知层级与法界资源》。这一页是那支视频的下一站，不是视频文字的重播。",
        "hook": "你遇到的鬼，最多只是“高启强”——这个比方把猎奇话题转回认知层级，适合当漏斗的转折页：从“看热闹”转向“看自己的认知”。",
        "taste_q": "一个问题：遇到的东西可不可怕，到底取决于它，还是取决于你的认知在第几层？",
        "taste_story": "故事梗概（草稿方向）：以“高启强”这个比方为认知层级的入口；具体细节待编辑对照原文审定后补齐。",
        "heart": "一句心性落点（草稿方向）：从看热闹转向看自己的认知——层级上去了，东西还是那个东西，看法不一样了。",
        "points": [
            "要点方向：“高启强”这个比方是认知层级的入口。",
            "要点方向：法界资源话题只讲问题与边界。",
            "要点方向（心性落点）：从看热闹转向看自己的认知。",
        ],
        "related": [
            ("普通人能修炼开天眼吗？马斯克的脑机接口、诺贝尔奖离天眼还差多远｜天眼和法眼详解", "2026-10-20"),
            ("普通人还可以修仙吗？动物、鬼又是怎么修炼的？｜阴阳师聊六道诸界", "2026-10-10"),
        ],
        "self_q": "有没有一件事，换个认知层级再看，感觉完全不一样了？是哪件事？",
        "source": "内容整理自志远行空分享，编辑整理部分非原典内容。来源：归海录主文档该篇（目录日期 2026-09-12）。",
        "tier": "公开层（味道层 + 路径层）。",
        "boundary": "文中关于鬼、认知层级、法界资源的说法，属于讲述者个人经验与信仰解释，不是科学结论。本页为故事与修行分享整理，不构成医疗、财务或人生决策建议；编辑整理部分非原典内容。",
        "draft": True,
    },
]


def _newcomer_page_body(p):
    e = _html.escape
    points = "".join(f"<li>{e(x)}</li>" for x in p["points"])
    related = "".join(f"<li>{e(t)}（{e(d)}）</li>" for t, d in p["related"])
    draft_note = ("<p class=\"newcomer-note\">本页为内部草稿，内容待审，试读三问未做。</p>"
                  if p.get("draft") else
                  "<p class=\"newcomer-note\">本页试读三问未做，记账未做。</p>")
    draft_banner = ("<p class=\"newcomer-note\">内部草稿：要点为方向性草稿，细节待编辑对照原文审定后补齐。</p>"
                    if p.get("draft") else "")
    return (
        f'<div class="yearhead"><a class="back" href="newcomer.html">← 新人入口</a>'
        f'<h1>{e(p["title"])}</h1><p>{e(p["date"])} · 新人页 · 约 3 分钟</p></div>'
        '<section class="newcomer">'
        + draft_banner +
        f'<h2>视频锚点</h2><p>{e(p["anchor"])}</p>'
        f'<h2>钩子</h2><p>{e(p["hook"])}</p>'
        '<h2>第 1 层：30 秒味道层</h2>'
        f'<p>{e(p["taste_q"])}</p><p>{e(p["taste_story"])}</p><p>{e(p["heart"])}</p>'
        '<h2>第 2 层：3 分钟路径层</h2><ol>' + points + '</ol>'
        + (f'<p>相关条目：</p><ul>{related}</ul>' if related else '')
        + (f'<p>一个可做的小自问：{e(p["self_q"])}</p>' if p.get("self_q") else '')
        + '<h2>下一步</h2><p>主按钮：读完本页第 2 层（3 分钟路径层）即完成本页。</p>'
        '<p>次选：进群讨论、提问；或点上面相关条目继续。</p>'
        '<h2>时间标尺</h2><p>本页路径层约 3 分钟读完；全文在第三层，不在本页平铺；页内分钟数是按字数估算的阅读时长，不是视频时长。</p>'
        f'<h2>来源标注</h2><p>{e(p["source"])}</p>'
        f'<h2>分层标记</h2><p>{e(p["tier"])}</p>'
        f'<h2>边界说明</h2><p>{e(p["boundary"])}</p>'
        '<h2>全文链接层</h2><p>全文链接：发布时由站内目录对应填入（本页不编造链接地址，不指向需登录的 Lark 原文）。</p>'
        + draft_note +
        '<p>学了一段时间、想直接查全文？去<a href="all.html">全部条目复习</a>。</p>'
        '<p class="newcomer-note">以上为编辑整理的新人页，非原典内容。</p></section>'
    )


# p108 新人入口 C 问题卡片（用户 2026-12-30 选 C）：短题/副题/标签为编辑拟写，
# 顺序与链接与 _NEWCOMER_PAGES 一一对应，原题保留在 aria-label 与内页。
_NEWCOMER_CARDS = [('能开天眼吗？', '普通人离天眼，到底有多远', '天眼 · 法眼'), ('文明的两面', '飞行的车、借运，与三魂七魄', '文明 · 借运'), ('天收不收？', '打生桩、毒誓，背后是谁在管', '主神意志'), ('赌场里的潜规则', '澳门赌场从业者，亲口讲', '人间法'), ('普通人能修仙吗？', '动物和鬼，又是怎么修炼的', '六道诸界'), ('聪明人为何变蠢', '一年亏掉六个亿的那一步', '败运'), ('跳出人生脚本', '为什么你总在一再重演', '脚本 · 重演'), ('她为何还能翻身', '借《地母》看降头与古曼童', '翻身'), ('人、运、局', '从三个人，看懂轮回', '人运局'), ('你遇到的“鬼”', '多半只是“高启强”', '认知层级')]


def _newcomer_index_body():
    e = _html.escape
    cards = "".join(
        f'<a class="nc-card" href="newcomer-{i + 1:02d}.html" '
        f'aria-label="问题 {i + 1:02d} {e(t)}（原题：{e(p["title"])}）">'
        f'<span class="nc-no">问题 {i + 1:02d}</span><h2>{e(t)}</h2>'
        f'<p>{e(s)}</p><span class="nc-tag">{e(g)} · 约3分钟 →</span></a>'
        for i, ((t, s, g), p) in enumerate(zip(_NEWCOMER_CARDS, _NEWCOMER_PAGES)))
    return (
        '<section class="nc-wrap">'
        '<a class="nc-back" href="index.html">← 返回首页</a>'
        '<div class="nc-hero"><div><small>你心里那个问题</small>'
        '<h1>挑一个问题，<br>开始读。</h1></div>'
        '<div class="nc-side"><b>怎么读？</b><br>不用按顺序。哪张卡片戳中你，就点哪张。'
        '每篇先给味道（30秒），再给路径（3分钟）。</div></div>'
        '<p class="nc-q">十个问题 · 任选其一</p>'
        '<div class="nc-grid">' + cards + '</div>'
        '<div class="nc-foot">读完十篇，想查全文？<a href="all.html">去全部条目 →</a>'
        '<span class="newcomer-note">以上为编辑整理的新人指引，非原典内容。试点页为内部草稿，内容待审。</span>'
        '</div></section>'
    )

_home_search = ('<div class="searchbar" id="searchbar" role="search"><div class="searchwrap">'
                '<input id="q" type="search" placeholder="搜索全文… 试试：怎么看人 / 烧纸 / 改命" autocomplete="off" '
                'aria-label="搜索全文" role="combobox" aria-autocomplete="list" aria-controls="qres" aria-expanded="false">'
                '<div id="qres" aria-live="polite" aria-label="搜索结果"></div>'
                '<p class="search-hint">试试搜：<button type="button" class="qchip" data-q="修行">修行</button><button type="button" class="qchip" data-q="因果">因果</button><button type="button" class="qchip" data-q="福报">福报</button><button type="button" class="qchip" data-q="轮回">轮回</button><button type="button" class="qchip" data-q="孩子">孩子</button><button type="button" class="qchip" data-q="菩萨">菩萨</button></p></div></div>')

# 首页编辑选读：短题与导读为编辑拟写，原题和原文不变。
_HOME_READINGS = [
    ('ghl-000009', '停下比赛，救一个对手', '赛场上的救援', '但这场比赛最让全世界记住的，不是明星，也不是冠军，而是一辆烧起来的法拉利，和一个放弃比赛、冲进火场救人的年轻车手。'),
    ('ghl-000105', '采药女与戍边士兵', '讲述中的前世故事', '一段山林里的相遇，如何串起讲述者对前世与今生的理解？'),
    ('ghl-000018', '身份不同，人性就不同吗？', '一位朋友的观察', '从卡车司机群聊到精英交流群，看看原文怎样讨论身份与判断。'),
]

def _home_reading(item, featured=False):
    sid, title, context, text = item
    entry = next(e for e in _entries if e['id'] == sid)
    if featured:
        source = _html.unescape(re.sub(r'<[^>]+>', '', entry['block']))
        if re.sub(r'\s+', '', text) not in re.sub(r'\s+', '', source):
            raise ValueError('首页摘录与原典不一致: ' + sid)
    href = entry['page'] + '#' + sid
    heading = 'h2' if featured else 'h3'
    body = ('<blockquote><p>' + _html.escape(text) + '</p></blockquote>' if featured
            else '<p class="reading-intro">' + _html.escape(text) + '</p>')
    return (
        '<article class="home-reading' + (' home-reading-featured' if featured else '') + '">'
        '<p class="reading-label">' + ('从这个故事开始 · ' if featured else '') + context + '</p>'
        '<' + heading + '><a href="' + href + '">' + _html.escape(title) + '</a></' + heading + '>'
        + body +
        ('<p class="reading-source">以上为原文摘录</p>' if featured else '') +
        '<a class="reading-link" href="' + href + '" aria-label="阅读完整原文：' +
        _html.escape(entry['title'], quote=True) + '">' + ('读这个故事' if featured else '阅读全文') +
        ' <span aria-hidden="true">→</span></a></article>'
    )

_home_recent = ''.join(
    '<li><span class="recent-date">' + _html.escape(e['date'] or '公开分享') + '</span>'
    '<a href="' + e['page'] + '#' + e['id'] + '">' + _html.escape(e['title']) + '</a></li>'
    for e in _entries[:3]
)
# 仅收录从 Muse 唯一链接表“已上线”区核实的切片；视频不入库。
def _published_cards(data, allow_original_subtitles=False):
    cards = data.get('cards', []) if isinstance(data, dict) else []
    return sorted((c for c in cards if str(c.get('status', '')).lower() == 'published' and c.get('audio_language') == 'zh' and (allow_original_subtitles or c.get('subtitle_language') in ('zh', 'none'))),
                  key=lambda c: (str(c.get('published_at') or ''), str(c.get('id') or '')), reverse=True)

def _safe_external_url(value):
    url = str(value or '').strip()
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != 'https' or not parsed.netloc:
        raise ValueError('外部视频链接必须是 HTTPS URL: ' + url)
    return url

_video_data = json.loads((HERE / 'video_cards.json').read_text(encoding='utf-8'))
_all_video_cards = _published_cards(_video_data, allow_original_subtitles=True)
_video_cards = _all_video_cards[:6]
try:
    _vibe_data = json.loads((HERE / 'vibe_cards.json').read_text(encoding='utf-8'))
except FileNotFoundError:
    _vibe_data = {'cards': []}
_all_vibe_cards = _published_cards(_vibe_data)
_vibe_cards = _all_vibe_cards[:6]
def _video_card(card):
    entry = next((e for e in _entries if e['id'] == card.get('article_id')), None)
    video_id = card['youtube_url'].rstrip('/').split('/')[-1]
    if not re.fullmatch(r'[A-Za-z0-9_-]{11}', video_id):
        raise ValueError('无效YouTube视频ID: ' + card['id'])
    _ds = card.get('duration_seconds')
    seconds = round(_ds) if _ds else 0
    duration = f'{seconds // 60}:{seconds % 60:02d}' if seconds else ''
    esc = _html.escape
    poster = card.get('poster')
    cover = ('<img src="' + esc(_safe_external_url(poster), quote=True) + '" alt="" width="480" height="360" loading="lazy"' + _POSTER_FB + '>'
             if poster else '<span class="clip-cover-title">' + esc(card.get('title', '志远行空原声精选')) + '</span>')
    return (
        '<article class="video-card" data-clip-id="' + esc(card['id'], quote=True) + '">'
        '<div class="video-stage"><button type="button" class="video-play" data-video-id="' + video_id + '" '
        'aria-label="播放：' + esc(card['title'], quote=True) + '">' + cover
        + '<span class="video-play-icon" aria-hidden="true">▶</span>' + ('<span class="video-duration">' + duration + '</span>' if duration else '')
        + '</button></div><div class="video-copy"><p class="reading-label">志远行空 · 视频选段</p>'
        '<h2>' + esc(card['title']) + '</h2><p class="video-intro">' + esc((card.get('intro') or card.get('description') or card['title']).removeprefix('本段讲述：')) + '</p>'
        '<button class="intro-toggle" type="button" aria-expanded="false" hidden>展开全文</button>'
        '<div class="video-links">' + (('<a href="' + entry['page'] + '#' + entry['id'] + '">阅读完整原文</a>') if entry else '')
        + (('<a href="' + esc(_safe_external_url(card['source_video_url']), quote=True) + '" class="source-video-play" data-clip-video="' + video_id + '">观看完整视频</a>') if card.get('source_video_url') else '') + '</div>'
        '</div></article>'
    )

def _vibe_card(card):
    esc = _html.escape
    entry = next((e for e in _entries if e['id'] == card.get('article_id')), None)
    if not entry:
        return ''
    return ('<article class="video-card"><div class="video-copy"><h2>'
            + esc(card.get('title', '')) + '</h2><p>'
            + esc(card.get('description', '')) + '</p><a href="'
            + entry['page'] + '#' + entry['id'] + '">阅读相关原文 →</a></div></article>')


def _gallery_section(section_id, eyebrow, title, description, view_href, view_label, cards, renderer):
    if not cards:
        return ''
    return ('<section class="home-videos" id="' + section_id + '" aria-label="' + _html.escape(title, quote=True) + '">'
            '<div class="gallery-heading"><div><p class="reading-label">' + _html.escape(eyebrow) + '</p><h2>' + _html.escape(title) + '</h2><p>' + _html.escape(description) + '</p></div>'
            '<a href="' + _html.escape(view_href, quote=True) + '">' + _html.escape(view_label) + '</a></div><div class="video-grid">'
            + (''.join(renderer(c) for c in cards) if cards else '<p>这里将陆续收录中文分享，先去首页看看其他内容。</p>') + '</div></section>')

_home_vibe = _gallery_section('vibe', '精选专栏 · 人生观察', '换个角度看人生', '用一个故事，换个角度看人生。', 'vibe.html', '查看全部 →', _vibe_cards, _vibe_card)
_home_videos = _gallery_section('video-clips', '精选专栏 · 志远行空原声', '从一个片段，走进完整分享', '《佛家六通》选段 · 点击试看，随时回到完整原文。', 'clips.html', '查看全部 →', _video_cards, _video_card)

_home_body = (
    '<section class="home-welcome">'
    '<p class="home-copy">随意看看，找到你感兴趣的那一段。</p>'
    '<nav class="home-quick-links" aria-label="快捷入口">'
    + ('<a href="#vibe">换个角度看人生</a>' if _vibe_cards else '<a href="vibe.html">换个角度看人生</a>')
    + ('<a href="#video-clips">原声精选</a>' if _video_cards else '') + '<a href="#stories">故事与阅读</a><a href="#searchbar">查找完整原文</a>'
    '</nav></section>'
    + (_home_vibe or '') + (_home_videos or '') +
    '<section class="home-stories" id="stories" aria-labelledby="stories-title">'
    '<div class="home-section-head"><h2 id="stories-title">也许你还想读</h2></div>'
    '<div class="story-controls"><button type="button" id="story-toggle" aria-pressed="false">暂停轮换</button><button type="button" id="story-next">换个故事 →</button><span id="story-position"></span></div><div class="home-reading-grid story-carousel">' + ''.join(_home_reading(i) for i in _HOME_READINGS) + '</div>'
    '<p class="home-editor-note">短标题与导读为编辑整理，完整原题与内容见原文。</p></section>'
    '<section class="recent-topics" id="recent-topics" aria-labelledby="recent-title">'
    '<details class="home-disclosure"><summary id="recent-title">最近在讲<span>最新完整分享</span></summary>'
    '<ul class="home-recent-list">' + _home_recent + '</ul>'
    '</details></section>'
    '<section class="home-archive" id="archive" aria-labelledby="archive-title">'
    '<h2 id="archive-title">完整资料库</h2><p>找原话、按年份翻阅，或看看全部分享。</p>' + _home_search +
    '<div class="home-archive-links"><a href="all.html">进入完整资料库 →</a></div>'
    '<details class="home-disclosure archive-years"><summary>按年份浏览</summary>' + _years_section() + '</details>'
    '</section>'
)

_year_bodies = {}
_yearch_head = {}
for _y, _items in _pages.items():
    _label = _YEAR_LABEL.get(_y, _y)
    _yearch_head[_y] = ('<div class="yearhead"><a class="back" href="index.html">← 返回首页</a>'
                        f'<h1>{_label}</h1><p>共 {len(_items)} 篇 · 按时间倒序</p></div>')
    _year_bodies[_y] = _yearch_head[_y] + _month_nav_html(_items) + _layout_html(_items)
# p40：线上年份页 feishu 图源改本地 media/（离线版另有 feishu→绝对地址解析，不动）
for _y in _year_bodies:
    _year_bodies[_y] = _fix_feishu_src(_year_bodies[_y])
_offline_body = _intro_html + _guide_offline + _layout_html(_entries, _offline_href)

# 5) 组装 index.html（Apple CN 排版 + Medium 阅读 + 侧栏目录）
css = """
:root{
  --bg:#f3ecd9;--ink:#1b2f3c;--sub:#44545f;--card:#fffaf0;--card2:#f7efdb;
  --line:#d8cba6;--gold:#8a6a24;--gold2:#7c5c13;--chip:#fffaf0;--shadow:rgba(90,70,20,.18);
  --paper:#fffaf0;--paper2:#f7efdb;--muted:#44545f;--link:#8b3d34;--quote:#51483a;
  --cin:#a03028;--deep:#0a141f;--red:#b3402a;
}
html.dark{
  --bg:#0a141f;--ink:#ede4cd;--sub:#a7b5ba;--card:#101f2c;--card2:#0e1e2e;
  --line:#2c4353;--gold:#c9a55f;--gold2:#f0d48a;--chip:#101f2c;--shadow:rgba(0,0,0,.4);
  --paper:#101f2c;--paper2:#0e1e2e;--muted:#a7b5ba;--link:#e0a49c;--quote:#cec5b5;
  --cin:#d0604f;
}
html.sepia{
  --bg:#efe3c8;--ink:#43301b;--sub:#6b563a;--card:#f7ecd4;--card2:#f3e7cb;
  --line:#d3bf96;--gold:#8a6a24;--gold2:#7c5c13;--chip:#f7ecd4;--shadow:rgba(90,70,20,.18);
  --paper:#f7ecd4;--paper2:#f3e7cb;--muted:#6b563a;--link:#8b3d34;--quote:#5d4c36;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font-family:"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;-webkit-font-smoothing:antialiased;transition:background .4s,color .4s}
body{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 52'%3E%3Cg fill='none' stroke='%23c9a55f' stroke-opacity='.032' stroke-width='2'%3E%3Cpath d='M32 6C39 17 39 27 32 37C25 27 25 17 32 6Z'/%3E%3Cpath d='M15 13C23 19 25 29 23 38C15 34 11 23 15 13Z'/%3E%3Cpath d='M49 13C41 19 39 29 41 38C49 34 53 23 49 13Z'/%3E%3Cpath d='M8 44C20 49 44 49 56 44'/%3E%3C/g%3E%3C/svg%3E");background-size:168px auto}
html.dark body{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 52'%3E%3Cg fill='none' stroke='%23c9a55f' stroke-opacity='.026' stroke-width='2'%3E%3Cpath d='M32 6C39 17 39 27 32 37C25 27 25 17 32 6Z'/%3E%3Cpath d='M15 13C23 19 25 29 23 38C15 34 11 23 15 13Z'/%3E%3Cpath d='M49 13C41 19 39 29 41 38C49 34 53 23 49 13Z'/%3E%3Cpath d='M8 44C20 49 44 49 56 44'/%3E%3C/g%3E%3C/svg%3E")}
::selection{background:rgba(201,165,95,.32)}
html{scrollbar-color:rgba(201,165,95,.55) transparent}
::-webkit-scrollbar{width:10px;height:10px}
::-webkit-scrollbar-thumb{background:rgba(201,165,95,.45);border-radius:8px}
::-webkit-scrollbar-track{background:transparent}
.foot-orn{display:flex;align-items:center;gap:12px;justify-content:center;margin:0 auto 18px;color:#b3862c;max-width:420px}
.foot-orn i{flex:1;height:1px;background:linear-gradient(90deg,transparent,var(--line))}
.foot-orn i:last-child{background:linear-gradient(90deg,var(--line),transparent)}
html.dark .foot-orn{color:#e6c578}
.skip{position:absolute;left:-9999px;top:auto;width:1px;height:1px;overflow:hidden}
.skip:focus{left:12px;top:12px;width:auto;height:auto;padding:9px 15px;background:var(--deep);color:var(--gold2);border:1px solid var(--gold);border-radius:8px;z-index:9999;font-size:14px;text-decoration:none}
button,a,summary{-webkit-tap-highlight-color:transparent}
button:focus-visible,a:focus-visible,summary:focus-visible{outline:2px solid var(--gold);outline-offset:4px}
a{color:var(--link)}
#progress{position:fixed;top:0;left:0;height:2px;width:0;background:var(--gold);z-index:120}
/* ---- 顶栏（与门面同款：磨砂底、书法字图） ---- */
.sitebar{position:sticky;top:0;z-index:110;display:flex;justify-content:space-between;align-items:center;gap:16px;padding:10px max(4vw,20px);background:rgba(243,236,217,.9);-webkit-backdrop-filter:blur(14px) saturate(1.25);backdrop-filter:blur(14px) saturate(1.25);border-bottom:1px solid rgba(216,203,166,.7);box-shadow:0 8px 24px rgba(90,70,20,.08)}
html.dark .sitebar{background:rgba(10,20,31,.88);border-bottom-color:rgba(44,67,83,.8);box-shadow:0 8px 24px rgba(0,0,0,.3)}
html.sepia .sitebar{background:rgba(239,227,200,.9);border-bottom-color:rgba(211,191,150,.7);box-shadow:0 8px 24px rgba(90,70,20,.12)}
.sitebar .brand{display:flex;flex-direction:column;gap:3px;width:132px;flex:none;text-decoration:none}
.sitebar .bimg1{width:100%;height:auto;display:block}
.sitebar .bimg2{width:100%;height:auto;display:block;opacity:.92}
.overseas-mark{display:table;align-self:center;margin:6px auto 0;padding:2px 10px 2px 13px;border:1px solid rgba(201,165,95,.85);border-radius:999px;background:rgba(10,20,31,.75);color:#f0d48a;font-size:11px;line-height:1.6;letter-spacing:.3em;font-family:"Songti SC","STSong",SimSun,serif;white-space:nowrap;text-shadow:0 1px 2px rgba(8,12,6,.9)}
html:not(.dark) .sitebar .bimg1,html:not(.dark) .sitebar .bimg2,html:not(.dark) .sitebar .navimg{filter:invert(1) brightness(.82)}
.sitebar nav{display:flex;gap:6px;align-items:center}
.sitebar nav a{display:flex;align-items:center;padding:6px 10px;border:1px solid transparent;border-radius:999px;transition:border-color .25s,background .25s}
.sitebar nav a:hover{border-color:rgba(201,165,95,.9);background:rgba(201,165,95,.22);box-shadow:0 0 0 1px rgba(201,165,95,.35),0 4px 14px rgba(0,0,0,.18)}
.sitebar .navimg{height:22px;width:auto;display:block}
.fsgrp{display:inline-flex;border:1px solid var(--line);border-radius:999px;overflow:hidden;margin-left:8px;flex:none}
.fsgrp button{border:0;background:var(--chip);color:var(--gold2);padding:7px 10px;font-size:13px;font-weight:600;cursor:pointer;line-height:1.2}
.fsgrp button+button{border-left:1px solid var(--line)}
.fsgrp button[aria-pressed="true"]{background:rgba(201,165,95,.28)}
/* 旧版字号钮兼容：2026/undated 两页未随本次构建更新，保留其样式与行为 */
#fsbtn{border:1px solid var(--line);background:var(--chip);color:var(--gold2);border-radius:999px;padding:7px 13px;font-size:13px;font-weight:600;cursor:pointer;margin-left:8px}
#toggle{width:36px;height:36px;flex:none;display:grid;place-items:center;border:1px solid var(--line);border-radius:50%;background:var(--chip);color:var(--gold2);cursor:pointer;margin-left:2px}
#toggle svg{display:block}
#toggle:hover{border-color:var(--gold)}
#printbtn{border:1px solid var(--line);background:var(--chip);color:var(--gold2);border-radius:999px;padding:7px 13px;font-size:13px;font-weight:600;cursor:pointer;margin-left:8px;flex:none}
#printbtn:hover{border-color:var(--gold)}
.paper{background:transparent;min-height:60vh}
/* ---- 搜索 ---- */
.searchbar{max-width:680px;margin:0 auto;padding:26px 24px 4px}
.searchwrap{position:relative}
#q{width:100%;padding:14px 20px;border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--ink);font-size:15.5px;box-shadow:0 10px 26px var(--shadow);outline:none}
#q::placeholder{color:var(--sub);opacity:.75}
#q:focus{border-color:var(--gold)}
#q::-webkit-search-cancel-button{display:none}
#qres{display:none;position:absolute;left:0;right:0;top:calc(100% + 8px);max-height:60vh;overflow-y:auto;background:var(--card);border:1px solid var(--line);border-radius:16px;box-shadow:0 24px 60px var(--shadow);z-index:90;text-align:left}
#qres.on{display:block}
#qres mark{background:rgba(201,165,95,.35);color:inherit;border-radius:2px;padding:0 1px}
.search-hint{margin:10px 0 0;text-align:center;color:var(--sub);font-size:12.5px}
.qchip,.cat-sug{border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:999px;padding:3px 12px;font-size:13px;cursor:pointer;margin:2px;transition:opacity .45s ease}
.qchip:hover,.cat-sug:hover{border-color:var(--gold);color:var(--gold2)}
.cat-sug-lab{font-weight:600;color:var(--ink)}
.qitem{display:block;padding:12px 16px;border-bottom:1px solid var(--line);color:var(--ink);text-decoration:none}
.qitem:last-child{border-bottom:0}
.qitem:hover,.qitem.active{background:var(--card2)}
.qitem .qt{display:block;font-family:"Songti SC",SimSun,serif;font-size:15.5px;font-weight:600;line-height:1.5}
.qitem .qs{display:block;margin-top:3px;color:var(--sub);font-size:12.5px;line-height:1.6}
.qitem .qd{display:block;margin-top:2px;color:var(--gold2);font-size:11.5px}
.qhead,.qgr{display:block;padding:10px 16px;color:var(--gold2);font-size:12px;font-weight:700;letter-spacing:2px;background:var(--card2);border-bottom:1px solid var(--line);text-decoration:none}
.qgr:hover{background:var(--line)}
.qnone{padding:16px;color:var(--sub);font-size:14px;line-height:1.7}
.qnote{padding:10px 16px;border-bottom:1px solid var(--line);color:var(--sub);font-size:12.5px;line-height:1.7}
.qcount{padding:8px 16px;color:var(--sub);font-size:12px;border-bottom:1px solid var(--line)}
.qfeedback{padding:12px 16px;font-size:13px;color:var(--sub)}
.qfeedback a{color:var(--gold2)}
/* 搜索无结果时的出路（p9）：相近词＋热词＋按问题找， chips 点即重搜 */
.qsugg{padding:2px 16px 14px;font-size:13px;line-height:1.8;color:var(--sub)}
.qsugg-lab{display:block;font-weight:600;color:var(--ink);margin:8px 0 4px}
.qsugg .qchip{margin:2px 4px 2px 0}
.qsugg-link{display:block;margin-top:10px}
.qsugg-link a{color:var(--gold2)}
.cat-empty .cat-sug{margin:2px 4px 2px 0}
.qguide{padding:6px 0}
/* ---- 页头（年份页/反馈页等） ---- */
.yearhead{max-width:820px;margin:0 auto;padding:44px 24px 8px;text-align:center}
.yearhead .back{display:inline-block;color:var(--gold2);font-size:13.5px;font-weight:600;text-decoration:none;border:1px solid var(--line);background:var(--chip);border-radius:999px;padding:7px 15px}
.yearhead .back:hover{border-color:var(--gold)}
.yearhead h1{font-family:"Songti SC",SimSun,serif;font-size:clamp(30px,5vw,42px);margin:20px 0 10px;letter-spacing:.04em;line-height:1.35}
.yearhead p{margin:0;color:var(--sub);font-size:14.5px;line-height:1.9}
/* ---- 年份页月份定位（p19：长页页内定位，点月份跳该月首篇） ---- */
.month-nav{max-width:820px;margin:12px auto 0;padding:0 24px;display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:center}
.month-nav-label{color:var(--sub);font-size:13px;font-weight:600;margin-right:2px}
.month-nav a{display:inline-block;color:var(--gold2);font-size:13.5px;font-weight:600;text-decoration:none;border:1px solid var(--line);background:var(--chip);border-radius:999px;padding:6px 13px}
.month-nav a:hover{border-color:var(--gold);background:rgba(201,165,95,.14)}
/* ---- 年份页版式：目录 + 正文 ---- */
.layout{display:grid;grid-template-columns:224px minmax(0,1fr);gap:clamp(28px,4vw,56px);align-items:start;max-width:1180px;margin:0 auto;padding:26px 32px 110px}
aside.toc{position:sticky;top:86px;max-height:calc(100vh - 110px);overflow-y:auto;scrollbar-width:thin;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px 16px;box-shadow:0 14px 34px var(--shadow)}
.tocm>summary{display:block;margin:0 0 12px;list-style:none;cursor:pointer;font-size:0;line-height:1.5}
.tocm>summary::-webkit-details-marker,.entry>summary::-webkit-details-marker{display:none}
.tocm>summary::before{content:"目录";color:var(--ink);font-family:"Songti SC",SimSun,serif;font-size:16px;font-weight:700;letter-spacing:.14em}
.tocm>summary::after{content:"⌄";color:var(--gold);font-size:20px;line-height:1;float:right;transition:transform .25s}
.tocm[open]>summary::after{transform:rotate(180deg)}
.toc ul{margin:0;padding:0;list-style:none;border-left:1px solid var(--line)}
.toc li{margin:0}
.toc a{display:block;margin-left:-1px;padding:7px 10px;border-left:2px solid transparent;color:var(--sub);font-size:13px;font-weight:500;line-height:1.55;text-decoration:none;overflow-wrap:anywhere;transition:color .2s,border-color .2s}
.toc a:hover{color:var(--ink)}
.toc a.here{border-left-color:var(--cin);color:var(--cin);font-weight:700}
.toc a.done::after{content:" ✓";color:var(--cin);font-size:11px}
.read-chip{flex:none;padding:4px 11px;border:1px solid rgba(201,165,95,.85);border-radius:999px;background:rgba(10,20,31,.72);color:#f0d48a;font-size:12px;line-height:1.6;letter-spacing:.1em;font-family:"Songti SC","STSong",SimSun,serif;white-space:nowrap}
main.content{min-width:0;max-width:760px;width:100%;justify-self:center}
/* ---- 条目（文章） ---- */
.entry{margin:0 0 16px;background:var(--card);border:1px solid var(--line);border-radius:18px;box-shadow:0 12px 30px var(--shadow);scroll-margin-top:86px;overflow:hidden}
.entry>summary{display:grid;grid-template-columns:20px minmax(0,1fr);column-gap:13px;align-items:start;padding:20px 22px;list-style:none;cursor:pointer}
.entry>summary::before{content:"+";grid-column:1;grid-row:1;color:var(--gold);font-size:21px;font-weight:300;line-height:1.5}
.entry[open]>summary::before{content:"−"}
.entry>summary h2{margin:0;font-family:"Songti SC",SimSun,serif;font-size:20.5px;line-height:1.5;font-weight:700;letter-spacing:.01em;text-align:center;text-wrap:balance;line-break:strict;word-break:keep-all}
.entry>summary h2 .t-main{display:block;text-wrap:balance;line-break:strict;word-break:keep-all}
.entry>summary h2 .t-meta{display:block;text-wrap:balance;line-break:strict;word-break:keep-all}
.entry>summary h2 .nb,.entry-body h3 .nb,.entry-body h4 .nb,.entry-body h5 .nb{white-space:nowrap}
.entry>summary:hover h2{color:var(--gold2)}
.entry>summary .date{grid-column:2;grid-row:2;justify-self:start;max-width:100%;margin-top:9px;padding:2px 10px;border-radius:999px;background:var(--card2);color:var(--sub);font-size:12px;font-weight:500;letter-spacing:.02em;line-height:1.65;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.entry>summary .date p{display:inline;margin:0}
.entry>summary .date strong{color:var(--gold2);font-weight:600}
.entry>summary .excerpt{grid-column:2;grid-row:3;margin:9px 0 0;color:var(--sub);font-size:13.5px;line-height:1.75;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.entry-body{padding:4px 26px 26px;border-top:1px solid var(--line);font-size:16.5px;line-height:2.0;color:var(--ink)}
html.fs-s .entry-body{font-size:15px}
html.fs-l .entry-body{font-size:18px}
html.fs-xl .entry-body{font-size:19.5px}
.entry-body p{margin:0 0 1.1em}
.evideo{margin:6px 0 20px}
.evideo-play{position:relative;display:block;width:100%;max-width:560px;aspect-ratio:4/3;padding:0;border:1px solid var(--line);border-radius:14px;overflow:hidden;background:#0a141f;cursor:pointer}
.evideo-play img{display:block;width:100%;aspect-ratio:4/3;object-fit:cover;opacity:.92}
.evideo-btn{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);background:rgba(10,18,28,.85);color:#f4cf74;border:1px solid rgba(244,207,116,.6);padding:10px 20px;border-radius:999px;font-size:15px;font-weight:600;white-space:nowrap}
.evideo iframe{display:block;width:100%;max-width:560px;aspect-ratio:16/9;border:0;border-radius:14px}
.evideo-alt{font-size:13px;color:var(--sub);margin-top:8px}
.entry-body a{color:var(--link);text-underline-offset:4px}
.entry-body a:hover{color:var(--gold2)}
.entry-body h3{font-family:"Songti SC",SimSun,serif;font-size:20px;line-height:1.5;margin:1.5em 0 .6em;color:var(--ink);text-align:center;text-wrap:balance;line-break:strict;word-break:keep-all}
.entry-body h4{font-family:"Songti SC",SimSun,serif;font-size:17.5px;margin:1.3em 0 .5em;color:var(--gold2);text-align:center;text-wrap:balance;line-break:strict;word-break:keep-all}
.entry-body h5{text-align:center;text-wrap:balance;line-break:strict;word-break:keep-all}
.entry-body blockquote{margin:1.2em 0;padding:14px 20px;border-left:3px solid var(--gold);background:var(--card2);border-radius:0 12px 12px 0;color:var(--quote);font-family:"Songti SC",SimSun,serif}
.entry-body blockquote p{margin:0 0 .6em}
.entry-body blockquote p:last-child{margin-bottom:0}
.entry-body ul,.entry-body ol{margin:0 0 1.1em;padding-left:1.5em}
.entry-body li{margin:.3em 0}
.entry-body img{max-width:100%;height:auto;border-radius:12px}
.entry-body hr{border:0;border-top:1px solid var(--line);margin:1.6em 0}
.entry-body pre{overflow-x:auto;background:var(--card2);border:1px solid var(--line);border-radius:12px;padding:14px 16px;font-size:13.5px;line-height:1.7}
.entry-body table{border-collapse:collapse;width:100%;margin:1.2em 0;font-size:14.5px;line-height:1.7}
.entry-body th,.entry-body td{border:1px solid var(--line);padding:8px 12px;text-align:left}
.entry-body th{background:var(--card2);font-family:"Songti SC",SimSun,serif}
.entry-feedback{padding:0 26px 20px;color:var(--sub);font-size:12.5px}
.entry-feedback a{color:var(--gold2)}
/* ---- 分享这篇（p44 清单②）：条目末尾分享钮，金边描金圆角小 pill ---- */
.entry-feedback{display:flex;flex-wrap:wrap;align-items:center;gap:6px 16px}
.share-btn{border:1px solid var(--gold);background:transparent;color:var(--gold2);border-radius:999px;padding:6px 14px;font-size:13px;font-weight:700;cursor:pointer;font-family:inherit}
.share-btn:hover{background:rgba(201,165,95,.18)}
/* ---- 接着读（p18 清单①）：条目末尾同板块＋同系列后续篇目 ---- */
.next-read{margin:22px 0 4px;padding:18px 20px 16px;border-top:1px solid var(--line);background:var(--card2);border-radius:14px}
.entry-body .next-read h3{margin:0 0 4px;font-size:17px;text-align:left;text-wrap-style:auto}
.entry-body .next-read p{margin:0}
.next-read-note{color:var(--sub);font-size:12.5px;line-height:1.7}
.next-read ul{margin:10px 0 12px;padding:0;list-style:none}
.next-read li{padding:10px 0;border-top:1px solid var(--line)}
.next-read li:first-child{border-top:0}
.next-read li a{display:block;color:var(--ink);font-family:"Songti SC",SimSun,serif;font-size:16px;font-weight:600;line-height:1.55;text-decoration:none}
.next-read li a:hover{color:var(--gold2)}
.next-read li span{display:block;margin-top:2px;color:var(--sub);font-size:12.5px;line-height:1.7}
.next-read-more{font-size:13.5px}
.next-read-more a{color:var(--gold2);font-weight:600}
/* ---- 入门先读路线行（p32）：条目末尾路线进度＋下一篇链，贴在接着读之上 ---- */
.route-next{margin:22px 0 0;padding:13px 20px;border:1px solid var(--line);border-left:3px solid #c9a55f;border-radius:12px;background:var(--card);display:flex;flex-wrap:wrap;gap:6px 14px;align-items:baseline}
.route-next-label{color:var(--gold2);font-size:13px;letter-spacing:2px;font-weight:600;white-space:nowrap}
.route-next.done .route-next-label::after{content:" ✓";color:var(--gold2)}
.entry-body .route-next a{color:var(--ink);font-family:"Songti SC",SimSun,serif;font-size:16px;font-weight:600;line-height:1.55;text-decoration:none}
.entry-body .route-next a:hover{color:var(--gold2)}
.route-next-end{color:var(--sub);font-size:14px;line-height:1.7}
.lanchor{display:block;width:0;height:0;overflow:hidden;scroll-margin-top:86px}
/* ---- 术语点开小卡（p35）：正文术语点开释义，复用站内金色卡片语言 ---- */
.gterm{font:inherit;color:inherit;background:none;border:0;padding:0;margin:0;cursor:pointer;border-bottom:1px dotted var(--gold2);border-radius:2px}
.gterm:hover{color:var(--gold2)}
.gterm:focus-visible{outline:2px solid var(--gold2);outline-offset:2px}
.gcard{position:fixed;z-index:60;max-width:320px;max-width:min(320px,calc(100vw - 16px));background:var(--card);border:1px solid var(--line);border-left:3px solid #c9a55f;border-radius:12px;box-shadow:0 8px 28px var(--shadow);padding:12px 14px 13px;color:var(--ink)}
.gcard-t{display:flex;align-items:baseline;justify-content:space-between;gap:12px;margin-bottom:4px}
.gcard-term{font-family:"Songti SC",SimSun,serif;font-size:17px;font-weight:700;color:var(--gold2)}
.gcard-x{background:none;border:0;color:var(--sub);font-size:18px;line-height:1;cursor:pointer;padding:2px 4px}
.gcard-x:hover{color:var(--ink)}
.gcard-d{margin:0;font-size:14.5px;line-height:1.75;color:var(--ink)}
@media (max-width:640px){.gcard{padding:11px 13px 12px}.gcard-d{font-size:14px}}
/* ---- 全部条目（目录页） ---- */
.catalog-wrap{max-width:900px;margin:0 auto;padding:10px 24px 100px}
.catalog-controls{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:18px 0 6px}
#cat-q{flex:1 1 220px;padding:11px 18px;border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--ink);font-size:14.5px;outline:none}
#cat-q:focus{border-color:var(--gold)}
#cat-series{padding:11px 14px;border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--ink);font-size:14px}
.cat-series{color:var(--sub);font-size:12px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.cat-years{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 4px}
.cat-year-btn{border:1px solid var(--line);background:var(--chip);color:var(--gold2);border-radius:999px;padding:7px 15px;font-size:13px;font-weight:600;cursor:pointer}
.cat-year-btn.on{background:#f3e5bd;border-color:#c9a55f;color:#7c5c13}
html.dark .cat-year-btn.on{background:#243843;color:#f0d48a}
.cat-note,.cat-count{color:var(--sub);font-size:12.5px;margin:10px 0}
.cat-list{border-top:1px solid var(--line)}
.cat-item{display:grid;grid-template-columns:94px minmax(0,1fr) 110px 52px 58px;gap:12px;align-items:center;padding:12px 4px;border-bottom:1px solid var(--line);font-size:14px}
.cat-item[hidden]{display:none}
.cat-group{margin-top:28px}
.cat-group:first-child{margin-top:8px}
.cat-group[hidden]{display:none}
.cat-group-h{margin:0 0 4px;font-family:"Songti SC",SimSun,serif;font-size:20px;color:var(--ink)}
.cat-group-h .cat-group-n{color:var(--gold2);font-size:14px;margin-left:8px;font-family:"PingFang SC","Microsoft YaHei",sans-serif;font-weight:600}
.cat-group-note{margin:0 0 10px;color:var(--sub);font-size:13.5px;line-height:1.8}
.cat-title{font-family:"Songti SC",SimSun,serif;font-size:16.5px;font-weight:600;line-height:1.55}
.cat-title a{color:var(--ink);text-decoration:none}
.cat-title a:hover{color:var(--gold2)}
.cat-item .qs,.cat-item .cat-intro{grid-column:1;color:var(--sub);font-size:13px;line-height:1.7}
.cat-date{color:var(--sub);font-size:12.5px;white-space:nowrap}
.cat-time{color:var(--sub);font-size:12px;text-align:right;white-space:nowrap}
.cat-copy{border:1px solid var(--line);background:transparent;color:var(--gold2);border-radius:999px;padding:4px 9px;font-size:12px;font-weight:600;cursor:pointer}
.cat-copy:hover{border-color:var(--gold)}
.cat-empty{padding:26px 0;color:var(--sub);font-size:14px}
.cat-empty[hidden]{display:none}
/* ---- 第一次来 / 新人 ---- */
.intro{max-width:720px;margin:0 auto;padding:56px 24px 10px;text-align:center;color:var(--sub);font-size:15px;line-height:2.05}
.intro::before{content:"";display:block;width:38px;height:2px;margin:0 auto 24px;background:var(--gold)}
.intro p{margin:0}
.intro .intro-title{margin-bottom:14px}
.intro strong{display:block;color:var(--ink);font-family:"Songti SC",SimSun,serif;font-size:19px;font-weight:700}
.intro .intro-copy+.intro-copy{margin-top:12px}
.intro .intro-note{margin-top:16px;font-size:13px;line-height:1.8}
.intro .intro-note+.intro-copy{margin-top:14px}
.firsttime{max-width:1060px;margin:0 auto;padding:26px 24px 30px}
.ft-h{text-align:center;font-family:"Songti SC",SimSun,serif;font-size:24px;margin:10px 0 6px}
.ft-sub{text-align:center;color:var(--sub);font-size:14px;line-height:1.9;margin:0 0 22px}
.ftcards{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px}
.ftcard{display:block;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:20px;box-shadow:0 12px 28px var(--shadow);text-decoration:none;color:var(--ink);transition:border-color .2s,transform .2s}
.ftcard:hover{border-color:var(--gold);transform:translateY(-2px)}
.ft-num{color:var(--gold);font-family:"Songti SC",SimSun,serif;font-size:14px;letter-spacing:.2em}
.ft-t{display:block;font-family:"Songti SC",SimSun,serif;font-size:18.5px;font-weight:700;line-height:1.5;margin:8px 0 6px}
.ft-min,.ft-scene{color:var(--sub);font-size:12.5px;line-height:1.7}
.ft-quote{margin:26px auto 0;max-width:760px;background:var(--card2);border-left:3px solid var(--gold);border-radius:0 14px 14px 0;padding:18px 22px}
.ft-quote p{margin:0;font-family:"Songti SC",SimSun,serif;font-size:16.5px;line-height:1.9;color:var(--quote)}
.ft-quote cite{display:block;margin-top:10px;font-style:normal;font-size:12.5px;color:var(--sub)}
.ft-quote cite a{color:var(--gold2)}
.ft-quote cite a:hover{color:var(--ink)}
.ft-chips{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin:20px 0 4px}
.ft-chip{border:1px solid var(--line);background:var(--chip);color:var(--gold2);border-radius:999px;padding:7px 14px;font-size:13px;font-weight:600;text-decoration:none}
.ft-chip:hover{border-color:var(--gold)}
.ft-reads{max-width:760px;margin:22px auto 0;padding:0;list-style:none}
.ft-reads li{padding:13px 2px;border-bottom:1px solid var(--line)}
.ft-reads li:not(:first-child) .ft-r{margin-top:2px}
.ft-reads a{color:var(--ink);text-decoration:none;font-family:"Songti SC",SimSun,serif;font-size:16px;font-weight:600}
.ft-reads a:hover{color:var(--gold2)}
.ft-r{color:var(--sub);font-size:13px;line-height:1.7}
.ftmore{max-width:1060px;margin:0 auto;padding:0 24px 30px}
.ftmore summary{cursor:pointer;font-family:"Songti SC",SimSun,serif;font-size:17px;font-weight:700;padding:10px 0;list-style:none}
.ftmore summary::-webkit-details-marker{display:none}
.ftmore summary::before{content:"＋ ";color:var(--gold)}
.ftmore[open] summary::before{content:"－ "}
.ft-notice{max-width:760px;margin:0 auto 18px;color:var(--sub);font-size:13px;line-height:1.8;text-align:center}
.newcomer{max-width:820px;margin:0 auto;padding:20px 24px 90px}
.newcomer h2{font-family:"Songti SC",SimSun,serif;font-size:24px;margin:34px 0 12px}
.newcomer p{font-size:15.5px;line-height:2.0;color:var(--ink)}
.newcomer-note{color:var(--sub);font-size:13px;line-height:1.8}
/* ---- 视频画廊（clips 页） ---- */
.home-videos,.home-feature,.home-stories,.recent-topics,.home-archive{max-width:1060px;margin:0 auto;padding:10px 24px 30px}
.gallery-heading{display:flex;justify-content:space-between;align-items:end;gap:24px;margin:26px 0 20px}
.gallery-heading h2{font-family:"Songti SC",SimSun,serif;font-size:27px;line-height:1.45;margin:0 0 6px}
.gallery-heading p{color:var(--sub);font-size:14px;line-height:1.8;margin:6px 0 0}
.gallery-heading>a{white-space:nowrap;color:var(--gold2);font-size:14px;font-weight:600;text-decoration:none;padding-bottom:8px}
.video-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:22px}
.video-card{display:block;min-width:0;background:var(--card);border:1px solid var(--line);border-radius:16px;overflow:hidden;box-shadow:0 12px 28px var(--shadow)}
.video-stage{aspect-ratio:4/3;overflow:hidden;background:var(--deep);position:relative}
.video-stage.is-playing{aspect-ratio:9/16;max-height:70vh}
.video-stage iframe{display:block;width:100%;height:100%;border:0}
.video-play{display:block;width:100%;height:100%;padding:0;border:0;background:transparent;cursor:pointer;position:relative}
.video-play img{display:block;width:100%;height:100%;object-fit:cover;transition:filter .2s}
.video-play:hover img{filter:brightness(1.12)}
.video-play:focus-visible{outline:3px solid var(--gold);outline-offset:-4px}
.video-play-icon{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);display:grid;place-items:center;width:58px;height:58px;border-radius:50%;background:rgba(10,18,32,.85);border:1px solid #d9b878;color:#fff;font-size:21px;padding-left:4px}
.video-duration{position:absolute;right:10px;bottom:10px;padding:4px 8px;background:rgba(0,0,0,.72);color:#fff;font-size:12px;border-radius:6px}
.video-copy{padding:16px 18px 18px}
.video-copy h2{font-family:"Songti SC",SimSun,serif;font-size:19.5px;margin:0 0 8px;line-height:1.5}
.video-copy .reading-label{font-size:11.5px;margin:0 0 8px;color:var(--gold2);letter-spacing:.08em}
.reading-label{margin:0 0 10px;color:var(--gold2);font-size:12px;letter-spacing:.08em;line-height:1.7}
.video-intro{font-size:14px;line-height:1.85;color:var(--sub);margin:0 0 8px;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;overflow:hidden}
.video-grid .video-intro{-webkit-line-clamp:4}
.video-grid .video-intro.is-expanded{display:block;-webkit-line-clamp:unset;overflow:visible}
.intro-toggle{display:block;border:0;background:transparent;color:var(--gold2);font:inherit;font-size:13px;font-weight:600;padding:2px 0 8px;cursor:pointer;text-decoration:underline;text-underline-offset:3px}
.intro-toggle[hidden]{display:none}
.video-links{display:flex;flex-wrap:wrap;gap:8px 16px}
.video-links a{font-size:12.5px;color:var(--gold2);text-underline-offset:4px;padding:4px 0}
.video-help{font-size:11.5px;margin-top:6px;color:var(--sub);line-height:1.7}
.video-help a{color:var(--gold2)}
.video-status{color:var(--ink)}
.clip-play{display:block;position:relative;width:100%;height:100%;border:0;padding:24px;background:var(--card2);color:var(--ink);cursor:pointer;text-align:center}
.vibe-card .clip-play.has-cover{padding:0}
.vibe-card .clip-play.has-cover img{display:block;width:100%;height:100%;object-fit:cover}
.clip-cover-title{display:block;font-family:"Songti SC",SimSun,serif;font-size:22px;line-height:1.6;padding-bottom:60px}
.clip-play .video-play-icon{top:auto;bottom:16px;transform:translateX(-50%);width:48px;height:48px;font-size:18px}
.clip-play:focus-visible{outline:3px solid var(--gold);outline-offset:-4px}
.sibling-cover{display:flex;flex-direction:column;justify-content:space-between;gap:18px;min-height:230px;padding:24px;border:1px solid var(--line);border-radius:16px;background:var(--card);color:var(--ink);text-decoration:none;box-shadow:0 12px 28px var(--shadow)}
.sibling-cover:hover{border-color:var(--gold)}
.sibling-eyebrow{font-size:11px;letter-spacing:2px;color:var(--gold2)}
.sibling-cover strong{font-family:"Songti SC",SimSun,serif;font-size:22px;line-height:1.55}
.sibling-watch{font-size:13px;color:var(--gold2);font-weight:600}
.story-controls{display:flex;align-items:center;flex-wrap:wrap;gap:12px;margin:14px 0}
.story-controls button{border:1px solid var(--line);border-radius:999px;background:var(--chip);color:var(--gold2);font-weight:600;padding:8px 15px;cursor:pointer}
.story-controls span{font-size:12px;color:var(--sub)}
.story-carousel .home-reading{padding:20px 0;max-width:780px}
.story-carousel [hidden]{display:none!important}
/* ---- 首页旧体（被门面覆盖，仅离线/兜底） ---- */
.home-welcome{max-width:960px;margin:0 auto;padding:26px 24px 8px;text-align:center}
.home-copy{margin:0;color:var(--sub);font-size:15px;line-height:1.85}
.home-quick-links{display:flex;justify-content:center;flex-wrap:wrap;gap:10px 24px;margin-top:14px}
.home-quick-links a{padding:6px 0;color:var(--gold2);font-size:13.5px;font-weight:600;text-decoration:none;border-bottom:1px solid var(--line)}
.home-reading{padding:24px 0;border-top:1px solid var(--line)}
.home-reading-featured{padding:30px 34px;background:var(--card);border:1px solid var(--line);border-radius:18px;box-shadow:0 12px 30px var(--shadow)}
.home-reading h2,.home-reading h3{margin:0 0 14px;font-size:22px;line-height:1.5;font-weight:700;font-family:"Songti SC",SimSun,serif}
.home-reading h2{font-size:33px}
.home-reading h2 a,.home-reading h3 a{color:var(--ink);text-decoration:none}
.home-reading h2 a:hover,.home-reading h3 a:hover{color:var(--gold2)}
.home-reading blockquote{max-width:720px;margin:0;padding:0;border:0;font-family:"Songti SC",SimSun,serif;font-size:19.5px;line-height:1.9;color:var(--quote)}
.home-reading blockquote p{margin:0}
.reading-source{margin:12px 0 8px;color:var(--sub);font-size:12px}
.reading-intro{margin:0 0 14px;color:var(--sub);font-size:15px;line-height:1.85}
.reading-link{display:inline-block;padding:8px 0;color:var(--gold2);font-weight:600;font-size:14px;text-underline-offset:5px}
.home-reading-featured .reading-link{padding:11px 22px;background:var(--deep);border:1px solid var(--gold);border-radius:999px;color:var(--gold2);text-decoration:none}
.home-reading-grid{display:grid;grid-template-columns:1fr 1fr;gap:30px}
.home-section-head h2{margin:0 0 18px;font-family:"Songti SC",SimSun,serif;font-size:20px;letter-spacing:.03em}
.home-editor-note{margin:0;color:var(--sub);font-size:12px;line-height:1.8}
.home-disclosure{border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.home-disclosure>summary{padding:18px 0;color:var(--ink);font-size:16px;cursor:pointer}
.home-disclosure>summary span{margin-left:14px;color:var(--sub);font-size:12px}
.home-recent-list{margin:0;padding:0;list-style:none}
.home-recent-list li{display:grid;grid-template-columns:88px 1fr;gap:14px;padding:14px 0;border-top:1px solid var(--line)}
.recent-date{color:var(--sub);font-size:12px;line-height:1.8}
.home-recent-list a{color:var(--ink);font-size:15px;line-height:1.8;text-decoration:none}
.recent-placeholder{margin-bottom:18px;padding:14px 18px;background:var(--card2);border-radius:12px;color:var(--sub);font-size:13px;line-height:1.7}
.recent-placeholder p{margin:6px 0 0}
.latest{max-width:900px;margin:0 auto;padding:10px 24px 20px}
.latest h2{font-family:"Songti SC",SimSun,serif;font-size:21px;margin:16px 0 10px}
.latest-list{margin:0;padding:0;list-style:none}
.latest-item{padding:11px 0;border-bottom:1px solid var(--line)}
.latest-item a{color:var(--ink);text-decoration:none}
.latest-item a:hover .latest-title{color:var(--gold2)}
.latest-title{font-family:"Songti SC",SimSun,serif;font-size:16px;font-weight:600}
.latest-date{color:var(--sub);font-size:12px;margin-left:8px}
.years,.archive-years{max-width:900px;margin:0 auto;padding:8px 24px 20px}
.years h2,.archive-years .years>h2{font-family:"Songti SC",SimSun,serif;font-size:20px}
.year-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:14px;margin-top:14px}
.year-card{display:block;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px;text-decoration:none;color:var(--ink);box-shadow:0 10px 24px var(--shadow)}
.year-card:hover{border-color:var(--gold)}
.year-card strong{display:block;font-family:"Songti SC",SimSun,serif;font-size:21px}
.year-card span{color:var(--sub);font-size:12.5px}
.years-more{margin-top:12px}
.years-more a{color:var(--gold2);font-weight:600;font-size:13.5px}
.home-archive{text-align:center}
.home-archive h2{font-family:"Songti SC",SimSun,serif;font-size:21px;margin:0 0 10px}
.home-archive>p{margin:0;color:var(--sub);font-size:14px;line-height:1.85}
.home-archive .searchbar{margin:16px 0 8px;padding:10px 0}
.home-archive-links a{display:inline-block;padding:10px;color:var(--gold2);font-weight:600;font-size:14px;text-underline-offset:5px}
/* ---- 反馈页 ---- */
.feedback-wrap{max-width:720px;margin:0 auto;padding:16px 24px 100px}
.feedback-card{background:var(--card);border:1px solid var(--line);border-radius:18px;box-shadow:0 12px 30px var(--shadow);padding:24px}
.feedback-card .fld{margin-bottom:16px}
.feedback-card label{display:block;font-family:"Songti SC",SimSun,serif;font-size:15px;font-weight:700;margin-bottom:7px}
.feedback-card input,.feedback-card select,.feedback-card textarea{width:100%;padding:11px 14px;border:1px solid var(--line);border-radius:12px;background:var(--bg);color:var(--ink);font-size:14.5px;font-family:inherit;outline:none}
.feedback-card input:focus,.feedback-card select:focus,.feedback-card textarea:focus{border-color:var(--gold)}
.feedback-card textarea{min-height:110px;resize:vertical;line-height:1.7}
.feedback-card .hint{color:var(--sub);font-size:12.5px;line-height:1.7;margin-top:6px}
.feedback-actions{display:flex;gap:10px;flex-wrap:wrap;margin-top:6px}
.feedback-actions button{border:1px solid var(--gold);background:var(--deep);color:var(--gold2);border-radius:999px;padding:10px 20px;font-size:14px;font-weight:600;cursor:pointer}
.feedback-actions button.secondary{background:var(--chip);color:var(--gold2);border-color:var(--line)}
.feedback-status{margin-top:12px;color:var(--sub);font-size:13px;line-height:1.7}
/* ---- 页脚 ---- */
footer{text-align:center;color:var(--sub);font-size:12.5px;padding:46px 16px 54px;border-top:1px solid var(--line);margin-top:20px}
.flinks{margin:0 0 12px;display:flex;gap:10px;justify-content:center;flex-wrap:wrap}
.fbtn{border:1px solid var(--gold);color:var(--gold2);background:var(--chip);border-radius:999px;padding:9px 16px;font-size:13.5px;font-weight:600;text-decoration:none;display:inline-block}
.fbtn:hover{background:rgba(201,165,95,.14)}
.fmeta{color:var(--sub);font-size:12.5px}
/* ---- 悬浮导航 ---- */
.navstack{position:fixed;right:18px;bottom:20px;z-index:105;display:flex;flex-direction:column;gap:9px;opacity:0;pointer-events:none;transform:translateY(8px);transition:opacity .3s,transform .3s}
.navstack.show{opacity:1;pointer-events:auto;transform:none}
.navbtn{border:1px solid var(--gold);background:rgba(16,28,40,.88);color:#f0d48a;border-radius:999px;padding:10px 17px;font-size:13.5px;font-weight:700;cursor:pointer;box-shadow:0 12px 28px rgba(0,0,0,.28)}
html:not(.dark) .navbtn{background:rgba(255,250,240,.92);color:var(--gold2)}
.navbtn:hover{background:rgba(201,165,95,.22)}
.navbtn.nav-on{border-color:var(--cin);color:var(--cin)}
/* ---- 响应式 ---- */
@media(max-width:1020px){
  .layout{grid-template-columns:1fr;padding:20px 20px 90px}
  aside.toc{position:static;max-height:none}
  main.content{justify-self:stretch;max-width:820px;margin:0 auto}
  .video-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
}
@media(max-width:680px){
  .sitebar{padding:8px 12px;flex-wrap:wrap;row-gap:7px}
  .sitebar .brand{width:112px}
  .sitebar nav{gap:2px;width:100%;justify-content:space-between;order:2}
  .sitebar nav a{padding:5px 5px;min-width:0}
  .sitebar .navimg{height:17px;max-width:100%}
  .sitebar .read-chip{display:none}
  .entry{scroll-margin-top:128px}
  .lanchor{scroll-margin-top:128px}
  .fsgrp{margin-left:4px}
  .fsgrp button{padding:6px 8px;font-size:12px}
  #printbtn{padding:6px 10px;font-size:12px;margin-left:4px}
  #fsbtn{padding:6px 10px;font-size:12px;margin-left:4px}
  #toggle{width:32px;height:32px}
  .video-grid{grid-template-columns:1fr}
  .gallery-heading{display:block}
  .entry>summary{padding:17px 16px}
  .entry-body{padding:2px 17px 20px;font-size:16px}
  .next-read{padding:14px 16px 12px}
  .month-nav{padding:0 16px;gap:6px}
  .month-nav a{padding:5px 11px;font-size:13px}
  .entry>summary h2{font-size:19px}
  .home-reading-grid{grid-template-columns:1fr}
  .home-reading h2{font-size:27px}
  .home-recent-list li{grid-template-columns:1fr;gap:4px}
  .cat-item{grid-template-columns:66px minmax(0,1fr) 44px 56px;gap:8px;font-size:13.5px}
  .cat-series{display:none}
}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
@media print{
:root,html.dark,html.sepia{--bg:#fff;--ink:#111;--sub:#333;--card:#fff;--card2:#fff;--line:#bbb;--gold:#555;--gold2:#333;--chip:#fff;--shadow:none;--paper:#fff;--paper2:#fff;--muted:#333;--link:#111;--quote:#333;--cin:#111;--red:#111}
html,body{background:#fff!important;color:#111!important}
body{background-image:none!important}
.sitebar,#progress,.skip,.searchbar,.toc,.tocm,.month-nav,.next-read,.route-next,footer,.fbtn,.yearhead .back,.intro-toggle,.gcard,.tts-player,button{display:none!important}
.gterm{border-bottom:0!important}
.layout{grid-template-columns:1fr!important}
h1,h2,h3,.entry>summary{break-after:avoid;break-inside:avoid}
p{orphans:3;widows:3}
img,figure,blockquote,table{break-inside:avoid;max-width:100%}
}
/* TTS 朗读播放器（2026-11-25）：简约素雅，莲花只两处（标题旁＋进度滑块轮廓线），金色贴合站点暖金；光晕极轻、悬停只浮 1px */
:root{--tts-glow:rgba(138,106,36,.16);--tts-glow-soft:rgba(138,106,36,0)}
html.dark{--tts-glow:rgba(201,165,95,.18);--tts-glow-soft:rgba(201,165,95,0)}
.tts-player{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:20px 20px 16px;margin:0 0 22px;box-shadow:0 4px 16px var(--shadow)}
.tts-kicker{display:flex;align-items:center;gap:8px;font-size:12px;letter-spacing:.35em;color:var(--gold2);margin-bottom:14px;font-family:"Songti SC",SimSun,serif}
.tts-kicker svg{width:20px;height:13px;color:var(--gold);flex:none}
.tts-transport{display:flex;align-items:center;gap:12px;margin-bottom:14px}
.tts-play{width:44px;height:44px;flex:none;border-radius:50%;border:1px solid var(--gold);background:var(--gold);color:var(--card);display:grid;place-items:center;cursor:pointer;padding:0;transition:transform .12s ease,box-shadow .2s ease}
.tts-play:active{transform:scale(.94)}
.tts-play svg{width:20px;height:20px;display:block}
.tts-play .tts-ic-pause{display:none}
.tts-player.is-playing .tts-play .tts-ic-play{display:none}
.tts-player.is-playing .tts-play .tts-ic-pause{display:block}
.tts-progress{position:relative;flex:1;min-width:0;height:28px;cursor:pointer;touch-action:pan-y}
.tts-trackwrap{position:absolute;left:13px;right:13px;top:0;bottom:0}
.tts-track{position:absolute;left:0;right:0;top:50%;height:3px;margin-top:-1.5px;background:var(--line);border-radius:999px}
.tts-fill{position:absolute;left:0;top:50%;height:3px;margin-top:-1.5px;background:var(--gold);border-radius:999px;width:0}
.tts-thumb{position:absolute;left:0;top:50%;width:26px;color:var(--gold);transform:translate(-50%,-50%);pointer-events:none;line-height:0}
.tts-thumb svg{width:26px;height:17px;display:block}
.tts-time{font-size:13px;color:var(--sub);white-space:nowrap;font-variant-numeric:tabular-nums}
.tts-row{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:12px}
.tts-label{font-size:14px;color:var(--sub);margin-right:2px;min-width:36px}
.tts-voice{position:relative;display:inline-flex;border:1px solid var(--line);border-radius:999px;padding:3px;background:transparent;overflow:hidden}
.tts-voice .tts-slider{position:absolute;top:3px;bottom:3px;left:3px;width:calc(50% - 3px);border-radius:999px;background:var(--gold);transition:transform .35s cubic-bezier(.34,1.4,.64,1);z-index:0}
.tts-voice[data-active="male"] .tts-slider{transform:translateX(100%)}
.tts-voice-btn{position:relative;z-index:1;font-family:inherit;font-size:15px;line-height:1;min-height:44px;min-width:76px;padding:12px 20px;border:none;border-radius:999px;background:transparent;color:var(--ink);cursor:pointer;transition:color .25s ease,transform .12s ease}
.tts-voice-btn:active{transform:scale(.94)}
.tts-voice-btn.active{color:var(--card);animation:tts-pop .35s ease,tts-glow 2.4s ease-in-out infinite}
.tts-speed{font-family:inherit;font-size:15px;line-height:1;min-height:44px;padding:12px 16px;border:1px solid var(--line);border-radius:999px;background:transparent;color:var(--ink);cursor:pointer;transition:background .2s ease,border-color .2s ease,color .2s ease,transform .12s ease}
.tts-speed:active{transform:scale(.94)}
.tts-speed:hover{border-color:var(--gold)}
.tts-speed.active{background:var(--gold);border-color:var(--gold);color:var(--card);animation:tts-pop .35s ease,tts-glow 2.4s ease-in-out infinite}
.tts-now{font-size:13px;color:var(--sub);margin-top:2px}
@keyframes tts-pop{0%{transform:scale(.88)}55%{transform:scale(1.07)}100%{transform:scale(1)}}
@keyframes tts-glow{0%,100%{box-shadow:0 0 0 0 var(--tts-glow-soft)}50%{box-shadow:0 0 10px 1px var(--tts-glow)}}
@media (hover:hover){
.tts-voice-btn:hover,.tts-speed:hover{transform:translateY(-1px);box-shadow:0 3px 10px var(--tts-glow);border-color:var(--gold)}
.tts-play:hover{transform:translateY(-1px);box-shadow:0 3px 10px var(--tts-glow)}
}
@media (max-width:480px){
.tts-player{padding:16px 14px 14px;border-radius:14px}
.tts-voice-btn{min-height:46px;min-width:84px}
.tts-speed{min-height:46px}
.tts-time{font-size:12px}
}
/* TTS 播放器美化 C11「一笔佛·歸海錄」（2026-11-25）：顶部「歸海錄」淡影＋佛像正中居中 30px＋右下角莲台；佛像 base64 内联，不另建资产文件 */
/* === 变体 C「淡莲」开始：卡片右下角极淡大莲花水印，标题换更优雅衬线 === */
.tts-player{position:relative;overflow:hidden}
.tts-player::after{content:"";position:absolute;right:-66px;bottom:-20px;width:200px;height:150px;transform:rotate(-45deg);background-image:url("data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%27%20viewBox%3D%270%200%2048%2036%27%20fill%3D%27none%27%20stroke%3D%27%238a6a24%27%20stroke-width%3D%271.8%27%20stroke-linecap%3D%27round%27%20stroke-linejoin%3D%27round%27%3E%3Cpath%20d%3D%27M24%202.5%20C27.6%207.5%2028%2012.5%2026%2017.2%20C25.2%2018.9%2024.6%2019.9%2024%2020.6%20C23.4%2019.9%2022.8%2018.9%2022%2017.2%20C20%2012.5%2020.4%207.5%2024%202.5%20Z%27%2F%3E%3Cpath%20d%3D%27M13.2%205.2%20C17.8%207.2%2020.6%2011%2021.2%2015.4%20C21.4%2017%2021.2%2018.4%2020.7%2019.6%20C19.2%2019.1%2017.6%2018%2016.3%2016.4%20C13.6%2013.3%2012.4%209.4%2013.2%205.2%20Z%27%2F%3E%3Cpath%20d%3D%27M34.8%205.2%20C30.2%207.2%2027.4%2011%2026.8%2015.4%20C26.6%2017%2026.8%2018.4%2027.3%2019.6%20C28.8%2019.1%2030.4%2018%2031.7%2016.4%20C34.4%2013.3%2035.6%209.4%2034.8%205.2%20Z%27%2F%3E%3Cpath%20d%3D%27M4.2%2013%20C8.4%2013.3%2012%2015.3%2013.8%2018.6%20C14.5%2020%2014.7%2021.3%2014.5%2022.5%20C12.8%2022.4%2011%2021.7%209.6%2020.5%20C7%2018.4%205.4%2015.9%204.2%2013%20Z%27%2F%3E%3Cpath%20d%3D%27M43.8%2013%20C39.6%2013.3%2036%2015.3%2034.2%2018.6%20C33.5%2020%2033.3%2021.3%2033.5%2022.5%20C35.2%2022.4%2037%2021.7%2038.4%2020.5%20C41%2018.4%2042.6%2015.9%2043.8%2013%20Z%27%2F%3E%3Cpath%20d%3D%27M9%2025%20C13.8%2027.4%2018.8%2028.5%2024%2028.5%20C29.2%2028.5%2034.2%2027.4%2039%2025%27%2F%3E%3Cpath%20d%3D%27M12%2029%20C16.5%2030.8%2031.5%2030.8%2036%2029%27%2F%3E%3Cpath%20d%3D%27M17.5%2031.5%20C20.5%2032.6%2027.5%2032.6%2030.5%2031.5%27%2F%3E%3Cpath%20d%3D%27M14%2034%20C18.5%2035.4%2029.5%2035.4%2034%2034%27%2F%3E%3C%2Fsvg%3E");background-size:contain;background-repeat:no-repeat;opacity:.04;pointer-events:none;z-index:0}
html.dark .tts-player::after{opacity:.05;background-image:url("data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%27%20viewBox%3D%270%200%2048%2036%27%20fill%3D%27none%27%20stroke%3D%27%23c9a55f%27%20stroke-width%3D%271.8%27%20stroke-linecap%3D%27round%27%20stroke-linejoin%3D%27round%27%3E%3Cpath%20d%3D%27M24%202.5%20C27.6%207.5%2028%2012.5%2026%2017.2%20C25.2%2018.9%2024.6%2019.9%2024%2020.6%20C23.4%2019.9%2022.8%2018.9%2022%2017.2%20C20%2012.5%2020.4%207.5%2024%202.5%20Z%27%2F%3E%3Cpath%20d%3D%27M13.2%205.2%20C17.8%207.2%2020.6%2011%2021.2%2015.4%20C21.4%2017%2021.2%2018.4%2020.7%2019.6%20C19.2%2019.1%2017.6%2018%2016.3%2016.4%20C13.6%2013.3%2012.4%209.4%2013.2%205.2%20Z%27%2F%3E%3Cpath%20d%3D%27M34.8%205.2%20C30.2%207.2%2027.4%2011%2026.8%2015.4%20C26.6%2017%2026.8%2018.4%2027.3%2019.6%20C28.8%2019.1%2030.4%2018%2031.7%2016.4%20C34.4%2013.3%2035.6%209.4%2034.8%205.2%20Z%27%2F%3E%3Cpath%20d%3D%27M4.2%2013%20C8.4%2013.3%2012%2015.3%2013.8%2018.6%20C14.5%2020%2014.7%2021.3%2014.5%2022.5%20C12.8%2022.4%2011%2021.7%209.6%2020.5%20C7%2018.4%205.4%2015.9%204.2%2013%20Z%27%2F%3E%3Cpath%20d%3D%27M43.8%2013%20C39.6%2013.3%2036%2015.3%2034.2%2018.6%20C33.5%2020%2033.3%2021.3%2033.5%2022.5%20C35.2%2022.4%2037%2021.7%2038.4%2020.5%20C41%2018.4%2042.6%2015.9%2043.8%2013%20Z%27%2F%3E%3Cpath%20d%3D%27M9%2025%20C13.8%2027.4%2018.8%2028.5%2024%2028.5%20C29.2%2028.5%2034.2%2027.4%2039%2025%27%2F%3E%3Cpath%20d%3D%27M12%2029%20C16.5%2030.8%2031.5%2030.8%2036%2029%27%2F%3E%3Cpath%20d%3D%27M17.5%2031.5%20C20.5%2032.6%2027.5%2032.6%2030.5%2031.5%27%2F%3E%3Cpath%20d%3D%27M14%2034%20C18.5%2035.4%2029.5%2035.4%2034%2034%27%2F%3E%3C%2Fsvg%3E")}
.tts-player>*{position:relative;z-index:1}
.tts-kicker{font-family:"Noto Serif SC","Songti SC","STSong",serif;font-size:13px;letter-spacing:.45em}
/* === 变体 C「淡莲」结束 === */
/* === 变体 C11「一笔佛·歸海錄」开始：佛像放回独立徽标行、正中居中（C10 声音行版在用户手机上偏位，改回居中）；徽标行极紧凑（30px 佛像、上下共 6px），卡片不显空；右下角莲台保持 C7/C8 原样 === */
.tts-topword{display:block;text-align:center;font-family:"Noto Serif SC","Songti SC","STSong",serif;font-size:16px;line-height:1.2;letter-spacing:.35em;text-indent:.35em;white-space:nowrap;color:var(--ink);opacity:.1;pointer-events:none;margin-bottom:12px}
html.dark .tts-topword{color:var(--gold)}
.tts-emblem{display:flex;justify-content:center;padding:2px 0 4px}
.tts-buddha{width:30px;height:38px;flex:none;background:url("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAIgAAACtCAYAAABr2zfXAAAUuElEQVR4nO2de9xVVZnHv++L3BEEuUyCAwmaF4YCvKEEpFkq4yWoj2JqBiZoCWQz08ykZVaTYSalqOSUmPcxSZpoEhVHFBR0DAENGAZBsUREFEG5+L70x2+t2fsc37PP5d1nn7X3Wd/P53z23of97r04+7fX5VnP86yGGZcNwuMpRGOtC1AjOta6AGmhXgXyfsS/tU2sFCmgXgXSENrfP+/f9iZZENepJ4G0Ce2PAK4BNgLbgaeBz+Wd46G+BNJktocCNwNXAX9rvjsemAvMCX3noT4E0j60fxqwCvi4OX4PeAXYZY7PB34EDE2sdI5TDwLZbbZfAn4PtDPH/wJ0BvoDPYFbzffnAs8BZyZYRmepB4GAHvocs78aOAu4NvTvO4GvmfM2ot9lnvmuXn6jFqmH//yPgXvNfjNwEvDbFs5rAu5H4lluvrsRmF7d4rlN1gUyDfiG2V+PRil/KXCuHfq+gJqjO8zx9cAV1Sqg62RZIJ8BZpr9hcBAcjus+ewL7a8AJgEPmePrgZPjLV46yKpAuqOHCnrI9uHuJTCzdy1yjSbUJ1lojq8mWmBx4ZQtJqsCuQAYbPYvM9uuqA9izezbS7jObuB0YA0w0ly3mnQDhqCRlRNkUSD7A5eY/eEEfY6WBBE172L7JLuBS83+tFaXLppGc78Pqnyfktmv1gWoAkOBo4C1wJ+KnBs172L7JG2Bx4F1qFbqSmm1TyVsMx9nyGINcoDZLiV61rZUrIjmme1HY7hmasiiQHqb7eqYr7vObPvEfF2nyaJA7OhkTczXtc1Vl5iv6zRZFIjt4L0X83W35F2/LsiiQPaYbdxuhdY+kcWOfUGyKBBbc/SM+bq9zLZd5FkZI4sC2Wi2h8R8XetI9E7M13WaLArEjjYGxnxdO3p5JebrOk0WBfIacBdy+Okc43UPN9sXY7ym82RRIAD3ob7CsBivORh4G8cm06pNVgUyH9hKMIcSB0cDTxA4P9cFWRUIyP90AvG88eea7R9iuFaqyLJAfmq2k2K41nTkF/KfMVwrVWRZIP8DLAJm8+HouXI4AzgO+au+FkO5UkWWBQIw1WznULmB6/tmu7jVpUkhWRfIC8DdwDjgmAr+fhry8PoRdTa8tWRdIKBoufnAUwS1QSHCv8c45PR8GzCjKiVLAVkXiP3/XQA8A3wLuBM4sMD5zWY7FXgQhUrcBLxFbkaAuiHrAmlGHdRtwBeRG+L5wCYUzZ9PA/BzNAJaC3wBhUBAblhE3ZB1gQC8a7brgY8BXwc6oGj+pcCx6HeYikTxFSSgMcDzCZfVOepBICBjmY1pmQkMApYhcSxFnu8/Nd/fBhwMvE6dmdVbol4E0kQQ5Q/wBrK0WnqH9rea7T7qzKzeElkXSH4kXCMwHjU3V5vv5qFaxTo5/zNqYqaimqSuybpAbK1xAvBfyNvs18jb7AbkBDQB9UvGACciy2tf1OS8hCyyl1CnZF0gJyBv9MXAqahG+R0KrLoCeJUgdmYzsASYAnwaCagLchmYDawEzkmw7E6QRYEcAvwE9R8WI0efRSjavz2aW3mJaKfmx5CABgM/QG6Gg5GfyasosUyx4O9M4LpAyvFM7wvcAvwfajIaCab8RwOPII93OzIpJeruReBK5G54gbl2P5RY5mWUKTHT+cxcF0gpD/EkZErfhJoHkPVzCDAWvfVhKhmZ7EZujEcA/4hqlB4oU+LzyJFoVAXXdR7XBVKItmjy7QnUHJxuvp+JnJUvR32GuEIUupntXpTS6jjUzKw3348yZXkBOC/G+9acNAqkK2pKlhG8tbcAnVDTsp5g3mTPh/66MvJDHdYAs5AYxxIkmRmCZo8XohFR6kmbQK5BD2sSmme5HA1VLyO3OUpq3sT2c05GYrndfH8imj2+mZT3UdIikP4oldRV5nge+uFvQqOKWtEc2l8PTETimG++uxSVcXjC5YqNNAjkamADSk+5C7X/ZxPMsrrGEjQL/AmUkPcEs/1ZDctUMS4LpBGNSr5jjmcjcSyrWYlK533UYZ2GRleg5vAecud9nMdVgXRCpu5bzPHFSCwrSNcM6xJktX3KHE9AzU8nc+y8E5KrAvk+GkaCYlJ+Efq3tM2wbkfD8IfM8dHAr9BozHknJJcEYmuGi9BwFTQ6uN/sJ5GjtFq8C1wIPGCOxyODm/O4JJAmZNL+oTmeRGBfgFx/jrTRDolkOkFszZXIMus0Lggk3A5fCvwN8vL6ZW2KEzs9CAx2byKXRsuXky9OebggENsOH4rWcAH1+LPCW6H9Pcgv5QlzPDr54pSHCwKxNcg4VBXPAp5N8P7nJXgvy0/M9lgcz7vqgkBsDWLb42LZkeNkBPIW61XsxJjZQLAM2tiE710WLgjEMsJskzSEdUXVfNwJ74qxGrkPgIbxzq7V64pADgQOQ0uDvZTgfW1GxB0J3hPUF/md2T8ROCjh+5eMKwKxqaKeRCJJ+r61SI4bfhEOq8H9S8IVgdhlSp+KPCt+xpjtW1EnVYm3Q/vOhle4IhCbg3Rlwvfth+Z3amGE20NgH+lRg/uXhCsCsc7JmxO+b1fgzwnf0/IBQd/HWQ95VwRi52GS6AvY//OhqO1/OuKcatKboOZ4PYH7VYQrAulgtkn4SlgvsJPR/M8zEedUk3Cq8KRrzpJxRSDW9pGko+85yJnn8QTvGeb40H7cix/FhisCsct9fTKBezWipDJjUPMStW5dNTnBbJ8hWdtPWbgikJdRkPQQtOZtNWlGK2tDYKxKmnbIZxX0cjjrOOSKQEAiOQBN91cb66zzaAL3aomPEVhPF9SoDCXhkkDs22ybmWr5np6C7C73U7vO4ZFmuxlYXqMylIRLArkD2SQmmOM4fU/DYrOO0N+L8frlYi2nG0lmxFQpDS4JBOAbqPP4zZiva8X2rygCLunEuOHZ2u4Eq1DcnWAZyqUBaHRNIPehtNnXImeaOLCd3iNQro+3gOtiunaphEdKXySwgSxNuByl0gaJuptrAgGFL65FCW/jiJLfhuJQ5prjc1GiurhXxSwVW3vMwk2BNKKVPdvbA5ewsSJ/b7a7UWB2JVgBnIk6g4ejh/KI+T6OZdvLZRTqoK5HzZyLNKAapBHcE8h2s/1fFGw0G/gntFDhxWVeqxF4GNkZuiAPrmnxFLMijgLuNft3Utug80I0oNqjLapBursmkDDrUbjlJahJuA3VKnOI7p+ciayTO1BesuXASJRCqpZReZOQ7WMFygPvIvuhZr29+XRIwyrSC8xnBIojOQ3lW29CNc1mFJTUn8A6CRLGv5m/rfVat0OAyWbfZj9ylZwmJg0CsTxtPg2oZhiD+ionIrW/ieJfH0VLh7myvm0bZHPphLItLqptcSJpCn32kZIaJJ99qG/xMEGglWu0JRja/gdBs2cDpTqTrO9tOdghbntgRxoFkgb2oppuFgoI20Hu4oquimMfctrag5oY5yypaSMqnuU2ZPN4G0XvOTulH2IfEvcuJOJ9vgZpHWEL6f6os9wV2VqORT+yTQeeFpoJXD8/8DVI67G1yLsosd4KJI5V5IojTb91s/nsTFOhXWUv6tBNRFmX+6P0WaPJTbTn8qxtmCYCgez1TUzrGYhcFaw/7Y0oUUya2YuE0uAFUjk9gG8jw1cj6tidjYbfYcJD3jTRDOlqF2tBod9nCjLETTPn/BY1LVYc4dFNGsXx/1SzBmmgZWfcA5E/RAfkm2nPaUIzrFtQOMKb1CZmNoztNzSibMnnoCR7dt3d25EPy4LQec2kXBRhqikQ++Abgc+iOZSPo1nNQgsbWzYjoTyHRgNPIq/3JCfb9kfORkPRHNBZoX+bh2qN/Dxq4Y5ooRckVVRLIEPREG8KipYrN2Kuj/kMDn23CWUI3IJmd3eggKO/oEm7dQT5PsrhI6hG62/2B6CwzL7ITWCAOW8jWqbsUXPfYmJNvTggfoF0Q259X404Zyt6oBuR/4f9odsjI1NPVMN0Ijc8sZ/5FOJFZHPYgGqg99CD3ImsmbvMNQ9CI4+PmM/fEQQxtcRmNNk2K+KczBKXQIYhh+Dxed+/hLL6PYYe3NvISreLYEXsfNqgN9c+zC5oxNADvdWHoaZqgPk3y1Hm0xqWodnWlSigerfZb6kv1Ib0ZX0um9YIpB1607+CevPhHBd3IR/QRQQLFZdKE/LfeAc1Hy3RiGqrg1Gg1QBUu/REwVddkcvhSHPuHiTOP5vPNiTS7UgIq1ENtLHMcmaeSgXSBj2cP6DlzC0LgO+iJPbVpBk95G0UXhakM0E8TBNqcsrtF9hRSd1Sqh2kc97xlahTaMXxOop3/SzVF0ep7EQ1xHazX0mnsa7FAaULZCdBFpypBMuag0IYR6EVDDwZo5wmZjvwLbRUh2UK6m+46gDjGp2QfaU9av56oWfQwXzXhAyEm4A3alTGHMoRyCdR02L5GgpL8LRMG/TgP4GMbGdRfrrLucAf0epVy6lBqESpAukN/IYgVdTl1KldoAUORtmChpvPMApnLXwO+aauRqOq7miE9Y457oDWA/48moYYZz6WHeYaD6IZ5EKmgthomHHZoOJnKZb1H8z+TIIFf+oRa4LviGrRkeSGW4CWcF+F7Cp/Qg+1kre/LfLgvwh58eenDJ+CvNfW82HaE0N6z1IEMhBYjEzfC9BIpQ8OJ16rAn3RAzob5RexK3EvQnHEj5tPIbtNnAxBtqcLCQYOb6K+4RxijgEqRSAzCDLyDENtYr0wEPUdJhP0HxajEMolqJZIcuY2bL3tjHKpfAnVYiDBXoEmNmOhlGGuFceD1I84hqH/7zq0RNpiZN5vQA9jFvotkp7WD1tvdwL/jgYPw1GHdhRqzibm/V3Fq0kUE0g4LeUvCp6VDRrRXM496A0ch/pbx6Af3NWFnEG+sOORiPegZxV2RahYyMVGMTaX5xI06ZZWik2sDUXOP3ZRgdtRxzwcrpAG/44VqPN8F/Jh2Q/1VyrurBarQewP5nI8aRThuZiWGIuakedRf+M6lOBuIrnhCmkQB6gz3YwCtb6JMhpc25oLFqtBTjFbV+ZXyqUlYTSgWNkJyIUQ1JZPp2WLcJrmY14L7c9AGRGmI++3ijJKRwmkG0HO0qTXcakWI4CfodWvQRkPv4O81IrhcsB1IcajBSIXIt+Zsssf1cRYv9E30LR6mjkK5WFdgsTxGPrxphGII3/GOp+0iQNU+33e7E+OOrEQUQKxP1jVzblVpC9wK7JXjEWjk/Go6ZxLbu8+jQIohZeRL+31FH8JPkSUQIaa7a6Ic1zmFFRj2DfnKrQEyFzS0eGMkxtQ/+TKYifmE9UHsYvcJGE+jpO2KFbFTnLNQ4nw1ppj+1KkqfPZWl5Fo7Lji52YT1QNss5su0Sc4xpnImFbcUxDiVvWhs6xgcn1xkpkBe5Uzh9F1SAb0A95NDHNDFaBsAHsRjS7Cpo6H4KbqSZrxSb0vPuR+8JEElWDNKPh7X4EIxrXYnmtOJYTiGM2mo734sjFzvKWFRpS7IHbdI2Hm61rnbtj0OSUtfheinwkIJ403lnCDjYOiTwrj2ICsRbUL5itKwLphZxolqGZTFAH7Fbk0APBmrQe0d5syxrOFxPII6gaP40KxtBV5HtoQg3UnvYkSIyfZrtNNbGDjZfL+aNiAtmCJn36Ex2/mhSjUFyvtW18FZXLRu+51kdyCTt6KSvAvZQf9GaULKXWa6udjzIoD0Lt6adR2cKhnfU4fC0V69vzZDl/VIpA3kdDSAhGCpaGcm5WIQ3I8HUn8sG0q2M+lsC9s0JblEpjXrET8yk17OHHyE/iRuRB/Xvit420lMvrdNTXsPlFvktuVF8UvVBIwiCzbUJW4XXIqlhJLpG0ciEKcB8b+q4kH5dSwx4sr6GUDAMoLxK+XI5DQ1a7vu124FPIsSeKPsjr/svICz2KTcADqCZ6FnVua7HIUBI8iwyeZdf4pdYg3ZCh5RBkYd2AQgDKrrKKcChykp5E0PzdhAK1CjEaeU6NJjfTwGqCjESbUG3XF8WwHIYsil83n2aUy2QNGjr/BnWGs8BwJI5bip3YEuXUIJ1QtdwfCQTgJDS8bG113R9Nw18f+m4pEsazEX/XAwV02cWCVprPo8hJphAHoyazD3AGasrCabL2oA7xdWhY6EScbIU8gjr0h6MXoCzKbWIsvYD/Ruuv/RplF6rkjTsGrQIZXipsIao15lHaqMSmrirFKyyKvqhWOQK5Ip5qvt+KPN3vxs1FCKO4FZkELkae7mV7xVUqEMt89PaBYkV+QHH3gI6o5jmN3Fxmq1EMygO40RfojwxyZxFEsC1BabYfomVLrUtpqc5Don4Q/c4VRUK2ViANqA3/NkE44juoWViDFLsV9Sf6o7b/o+RaZeejCbancNe18UjUjE1BKa4+QGK5HPfiZdqhUebJSMz30oqar7UCCRdqIorBGFbC+atQZNp9yHCTFvN4X9QkXkgwK/o86js9THn52KrhQjEJ+aCeioTR6oUc4xJImB5o4mwIwUhkD0pdsAXZIV6I+6ZVph25TUoDGtFNJghNBTlG30B0Bzkuws3ZGSj+5UhzPBn4eRw3qYZA6o39UT/lfDTU7oBGeT9Eq05B/LPgB6EO/kXI3nOA+f46VHP8kWCBo1ZRTYGkdZWD1tAR+ByKtbHZAOahzm5rIu57o2HqZ9DS8gPz/n0mcA1V6MNVM1d7FsRRrJ/QgKbR7Zv6PhoS34MEMgVZgJ8L/c16lM+jEY0stiE/2m3megeiGqI7EkI/Al8OUFN3ExrtrUHulbaMsdQaYfx6MdEU60Tuo/ADWYtydYCMcp9CQ/uRRK8c3hKr0MhwPhqhFDIDxN7Z9wJJhldQTrE78r63ie5s6nGQKHcil4aaO4p7gdSWJiQGZ6P6vAeWJxIvEE8kXiCeSLxAPJF4gXgi8QLxROIF4onEC8QTiReIJxIvEE8kXiCeSLxAPJF4gXgi8QLxROIF4onEC8QTiReIJxIvEE8kXiCeSLxAPJF4gXgi8QLxROIF4onEC8QTiReIJxIvEE8kXiCeSLxAPJF4gXgi8QLxROIF4onEdYF0rHUB6h3XBdIW98uYaVzPMLS91gWod/zb6Ynkr5MiD1kbB/HFAAAAAElFTkSuQmCC") center/contain no-repeat;opacity:.85;pointer-events:none}
html.dark .tts-buddha{background-image:url("data:image/png;base64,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");opacity:.9}
/* === 变体 C11「一笔佛·歸海錄」结束 === */
"""

js = """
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
(function(){var b=document.getElementById('toggle');if(!b)return;var MOON='<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';var SUN='<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4.2"/><path d="M12 2v2.6M12 19.4V22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M2 12h2.6M19.4 12H22M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/></svg>';var SEPIA='<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="10" r="4.2"/><path d="M4 17h16M7 20.5h10"/></svg>';var ORDER=['light','dark','sepia'];function cur(){var c=document.documentElement.classList;return c.contains('dark')?'dark':(c.contains('sepia')?'sepia':'light')}function apply(t){var c=document.documentElement.classList;c.remove('dark','sepia');if(t!=='light')c.add(t);try{localStorage.setItem('ghl_theme',t)}catch(e){}}function sync(){var nx=ORDER[(ORDER.indexOf(cur())+1)%3];b.innerHTML=nx==='dark'?MOON:(nx==='sepia'?SEPIA:SUN);b.setAttribute('aria-label',nx==='dark'?'切换晚上模式':(nx==='sepia'?'切换米色模式':'切换白天模式'))}try{var st=localStorage.getItem('ghl_theme');if(st==='dark'||st==='sepia')apply(st)}catch(e){}b.addEventListener('click',function(){apply(ORDER[(ORDER.indexOf(cur())+1)%3]);sync()});sync();})();
var GHL_READIDS=_READIDS_PLACEHOLDER_;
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
    if(d){d.open=true;if(read.indexOf(id)<0){read.push(id);try{localStorage.setItem('ghl_read',JSON.stringify(read))}catch(e){}}}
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
    if(d){d.open=true;if(read.indexOf(id)<0){read.push(id);try{localStorage.setItem('ghl_read',JSON.stringify(read))}catch(e){}}}
  });
});
/* p32 入门先读：路线下一篇链点击即记目标已读（同键同格式；与接着读不同：跨页目标本页无 details 也照记，否则跨页步骤永不打勾）；同页目标同时展开；本篇已读则行内打勾 */
document.querySelectorAll('.route-next a[href*="#ghl-"]').forEach(function(a){
  a.addEventListener('click',function(){
    var id=a.getAttribute('href').split('#')[1];
    if(!id||!/^ghl-[0-9]+$/.test(id))return;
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
document.querySelectorAll('.month-nav a[href^=\"#ghl-\"]').forEach(function(a){
  a.addEventListener('click',function(){
    var d=document.getElementById(a.getAttribute('href').slice(1));
    if(d){d.open=true;}
  });
});
document.querySelectorAll('.entry summary').forEach(function(s){
  s.addEventListener('click',function(){var e=s.parentElement;if(e&&e.id){cur=e.id;window.ghlTrack('entry_open',{id:e.id});}});
});
function findCur(){var best=null;document.querySelectorAll('.entry').forEach(function(e){var r=e.getBoundingClientRect();if(r.top<=120){best=e;}});if(best){cur=best.id;var a=document.querySelector('.toc a[href="#'+cur+'"]');if(a&&!a.classList.contains('here')){document.querySelectorAll('.toc a.here').forEach(function(x){x.classList.remove('here')});a.classList.add('here');}}return cur;}
document.getElementById('toTop').addEventListener('click',function(){window.scrollTo({top:0,behavior:'smooth'});});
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
  if(id){var el=document.getElementById(id);if(el){var s=el.querySelector('summary');window.scrollTo({top:s.getBoundingClientRect().top+window.scrollY-16,behavior:'smooth'});return;}}
  window.scrollTo({top:0,behavior:'smooth'});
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
(function(){var LG=(window.__GHL_LEGACY__||{});var h=(location.hash||'').slice(1);if(!h)return;var t=/^sec-[0-9]+$/.test(h)?LG[h]:h;if(!t)return;var base=t.replace(/-video$/,'');if(!/^ghl-[0-9]+$/.test(base))return;var d=document.getElementById(base);if(d){d.open=true;if(h!==base){var v=document.getElementById(h);if(v)setTimeout(function(){v.scrollIntoView({block:'center'})},80)}}})();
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
if(n.classList.contains('qgr')){res.classList.remove('on');box.setAttribute('aria-expanded','false');var ft=document.getElementById('firsttime');if(ft){ft.scrollIntoView({behavior:'smooth',block:'start'});}else{location.href='index.html#firsttime';}return;}
var id=n.getAttribute('data-id');var pg=n.getAttribute('data-page')||'';res.classList.remove('on');box.setAttribute('aria-expanded','false');var el=document.getElementById(id);
if(!el&&pg&&pg!==(window.__GHL_PAGE__||'')){location.href=pg+'#'+id;return;}
var a=document.querySelector('.toc a[href="#'+id+'"]');if(a)a.click();if(el){setTimeout(function(){el.scrollIntoView({behavior:'smooth',block:'start'});},60);}});
document.addEventListener('click',function(ev){var n=ev.target;while(n){if(n.classList&&n.classList.contains('searchbar'))return;n=n.parentNode;}res.classList.remove('on');box.setAttribute('aria-expanded','false');});
document.querySelectorAll('.ft-chip').forEach(function(b){b.addEventListener('click',function(){box.value=b.getAttribute('data-q');render(box.value);box.scrollIntoView({behavior:'smooth',block:'center'});try{box.focus({preventScroll:true})}catch(e){}});});
})();
/* 「第一次来」区文章链接（10-17 施工窗 2）：点击时展开对应条目（原生锚点负责滚动） */
(function(){document.querySelectorAll('.firsttime a[href^="#ghl-"]').forEach(function(a){a.addEventListener('click',function(){var d=document.getElementById(a.getAttribute('href').slice(1));if(d)d.open=true;});});})();
/* 10-22 P0：移动端浮动按钮滚动后才出现，避免遮挡卡片摘要 */
(function(){var ns=document.querySelector('.navstack');if(!ns)return;function v(){ns.classList.toggle('show',window.scrollY>600);}window.addEventListener('scroll',v,{passive:true});v();})();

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

"""

# 6) 全文检索索引（先于页面组装：离线版要内嵌）——条目带 page 字段供跨页跳转
def _note(msg):
    with open(HERE / "sync_log.txt", "a", encoding="utf-8") as f:
        f.write(msg + "\n")

def _norm_extra(s):
    """10-17 施工窗 2：繁简归一差异补丁 [[位置,替换字],…]（位置按 UTF-16 码元计，与 JS 字符串索引一致，
    星平面字符出现前逐位补偿；替换字均为 BMP）。逐字符 1:1、与原文等长，保前端高亮定位。无差异返回 None。"""
    ns = norm_s(s)
    if ns == s:
        return None
    out, off = [], 0
    for i, (a, b) in enumerate(zip(s, ns)):
        if a != b:
            out.append([i + off, b])
        if ord(a) > 0xFFFF:
            off += 1
    return out

def _strip_player_divs(s):
    # p90: 播放器/媒体条是界面层，不进检索正文与 feed 摘要（此前摘要以「歸海錄 文章朗读 0:00…」开头）
    for cls in ('tts-player', 'media-bar', 'evideo'):  # p91 加 evideo：内嵌视频条同为界面层
        while True:
            m = re.search(r'<div class="' + cls + r'[^"]*"[^>]*>', s)
            if not m:
                break
            depth, i = 0, m.start()
            for t in re.finditer(r'</?div\b[^>]*>', s[m.start():]):
                depth += -1 if t.group(0).startswith('</') else 1
                if depth == 0:
                    i = m.start() + t.end()
                    break
            else:
                break
            s = s[:m.start()] + ' ' + s[i:]
    return s

def _plain(s):
    s = _strip_player_divs(s or '')
    s = re.sub(r'<wbr\s*/?>', '', s)
    s = re.sub(r'<span class="nb">(.*?)</span>', r'\1', s, flags=re.S)
    # p35 术语小卡：.gterm 只是一层点开标记，剥标记时须无缝拼回（同 .nb 口径），
    # 否则通用「标签换空格」会在词两侧各插一个空格，改写检索摘要／feed 摘要。
    s = re.sub(r'<span class="gterm"[^>]*>(.*?)</span>', r'\1', s, flags=re.S)
    s = re.sub(r'<[^>]+>', ' ', s)
    s = (s.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
           .replace('&quot;', '"').replace('&#39;', "'"))
    s = re.sub(r'\s+', ' ', s).strip()
    # p91 兜底：播放器/内嵌视频条文字若以纯文本形态残留（旧分片），剥掉前缀再进检索/feed
    s = re.sub(r'^歸海錄 文章(?:朗读|原音) 0:00 / --:-- (?:声音 女声 男声 )?倍速 0\.75× 1× 1\.25× 1\.5× 2× 当前： (?:女声 · )?1\.25× ', '', s)
    s = re.sub(r'^▶ 播放本篇视频 看不了内嵌播放？ 在 YouTube 打开 ↗ ', '', s)
    return s

_shards_json = "[]"
try:
    _items = []
    for _e in _entries:
        sid = _e['id']; blk = _e['block']
        bm = re.search(r'<div class="entry-body">(.*)$', blk, re.S)
        _title = _plain(_e['title'])
        # 10-14：date=首个合法 YYYY-MM-DD（不定则空，不伪造）；10-19 起徽章缺失时用目录日期补
        _meta = _plain(_e['meta']).replace('📌', '').strip()
        _dmm = (re.search(r'20\d{2}-\d{2}(?:-\d{2})?', _meta)
                or re.search(r'20\d{2}-\d{2}(?:-\d{2})?', _e['date']))
        _date = _dmm.group(0) if _dmm else ''
        # 反馈链接含长 percent-encoded 标题，不进检索正文（省体积、去噪）
        _bm_html = re.sub(r'<p class="entry-feedback">.*?</p>', '', bm.group(1) if bm else '', flags=re.S)
        _text = _plain(_bm_html)
        if sid and _title:
            _it = {"id": sid, "title": _title, "date": _date, "meta": _meta,
                   "text": _text, "page": _e['page'], "year": _e['year']}
            # 10-17 施工窗 2：简繁归一增量（差异补丁，见 _norm_extra）+ 检索别名
            _te = _norm_extra(_title)
            if _te:
                _it["titleP"] = _te
            _xe = _norm_extra(_text)
            if _xe:
                _it["textP"] = _xe
            _al = ALIASES.get(sid)
            if _al:
                _it["aliases"] = list(_al)
            _items.append(_it)
    # 顶层新增 guide / t2s（10-17 施工窗 2）；指纹覆盖全部内容（含 page/year），保幂等
    _payload = {"guide": GUIDE, "t2s": _t2s_pairs, "entries": _items}
    _fp = hashlib.sha256(json.dumps(_payload, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode('utf-8')).hexdigest()[:12]
    # 离线版内嵌完整索引（file:// 可搜索）；在线版按年分片（10-21 C 方案）
    _idx_json = json.dumps({"generated": _fp, "count": len(_items), "guide": GUIDE,
                            "t2s": _t2s_pairs, "entries": _items},
                           ensure_ascii=False, separators=(',', ':'))
    _shared_fp = hashlib.sha256(json.dumps({"guide": GUIDE, "t2s": _t2s_pairs},
                                           ensure_ascii=False, sort_keys=True,
                                           separators=(',', ':')).encode('utf-8')).hexdigest()[:12]
    _shared_obj = {"generated": _shared_fp, "guide": GUIDE, "t2s": _t2s_pairs}
    _shared_txt = json.dumps(_shared_obj, ensure_ascii=False, separators=(',', ':'))
    (HERE / "search_shared.json").write_text(_shared_txt + "\n", encoding="utf-8", newline="\n")
    _by_page = {}
    for _it in _items:
        _by_page.setdefault(_it.get("page") or "undated.html", []).append(_it)
    _shard_names, _manifest_shards = [], []
    _page_order = sorted(_by_page, key=lambda p: (p == "undated.html",
                                                  -int(p[:-5]) if p[:-5].isdigit() else 0))
    # 10-31：按体积拆分分片（首搜只拉 shared + 当前页首片，其余分片后台合并）。
    # 背景：单条长文入库后 2026 分片 gzip 首次越过 300KB 首搜门禁；按 ~420KB 原始体积切片，
    # 全量检索不变，首搜回到 300KB 以内。老分片文件在写完后统一清理，避免 _2 残留。
    _SHARD_MAX_BYTES = 420_000

    def _chunk_items(_items, _max):
        _chunks, _cur = [], []
        for _it in _items:
            _trial = _cur + [_it]
            _b = len(json.dumps({"generated": "", "count": len(_trial), "entries": _trial},
                                ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
            if _cur and _b > _max:
                _chunks.append(_cur)
                _cur = [_it]
            else:
                _cur = _trial
        if _cur:
            _chunks.append(_cur)
        return _chunks

    for _pg in _page_order:
        _slug = _pg[:-5] if _pg.endswith(".html") else _pg
        for _ci, _shard_items in enumerate(_chunk_items(_by_page[_pg], _SHARD_MAX_BYTES)):
            _fn = (f"search_index_{_slug}.json" if _ci == 0
                   else f"search_index_{_slug}_{_ci + 1}.json")
            _shard_fp = hashlib.sha256(json.dumps(_shard_items, ensure_ascii=False, sort_keys=True,
                                                  separators=(',', ':')).encode('utf-8')).hexdigest()[:12]
            _shard_obj = {"generated": _shard_fp, "count": len(_shard_items), "entries": _shard_items}
            _shard_txt = json.dumps(_shard_obj, ensure_ascii=False, separators=(',', ':'))
            (HERE / _fn).write_text(_shard_txt + "\n", encoding="utf-8", newline="\n")
            _shard_names.append(_fn)
            _manifest_shards.append({"file": _fn, "page": _pg, "count": len(_shard_items),
                                     "bytes": len(_shard_txt.encode("utf-8"))})
            print(f"OK: {_fn} {len(_shard_items)} entries, {len(_shard_txt.encode('utf-8'))} B")
    for _old_shard in HERE.glob("search_index_*.json"):
        if _old_shard.name not in _shard_names:
            _old_shard.unlink()
    _shards_json = json.dumps(_shard_names, ensure_ascii=False, separators=(',', ':'))
    _manifest = {"generated": _fp, "count": len(_items), "shared": "search_shared.json",
                 "shards": _manifest_shards}
    (HERE / "search_manifest.json").write_text(
        json.dumps(_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    _old_idx = HERE / "search_index.json"
    if _old_idx.exists():
        _old_idx.unlink()
    print(f"OK: search shards {len(_shard_names)} files, total {len(_items)} entries, fingerprint {_fp}")
except Exception as e:
    _note("WARN search shards 生成失败: %r" % (e,))
    print("WARN: search shards 生成失败:", e)
    _idx_json = json.dumps({"generated": "", "count": 0, "guide": GUIDE,
                            "t2s": _t2s_pairs, "entries": []}, ensure_ascii=False,
                           separators=(",", ":"))

# 5) 多页组装：首页 / 年份页 / 离线版（2026-10-19 分页施工）
_idpage_json = json.dumps(_id_page, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

def _datauri(fname, mime):
    _raw = (HERE / 'assets' / 'boards' / (fname + '.b64')).read_text(encoding='ascii')
    return 'data:' + mime + ';base64,' + ''.join(_raw.split())

_IMG_GUIHAI = _datauri('title-guihai-sm.webp', 'image/webp')
_IMG_SUB = _datauri('title-brandsub-sm.webp', 'image/webp')
_IMG_NAV1 = _datauri('title-nixiu-sm.webp', 'image/webp')
_IMG_NAV2 = _datauri('title-linghun-sm.webp', 'image/webp')
_IMG_NAV3 = _datauri('title-fajie-sm.webp', 'image/webp')
_IMG_NAV4 = _datauri('title-daofa-sm.webp', 'image/webp')
_IMG_LIB = _datauri('title-lib-sm.webp', 'image/webp')

def _sitebar():
    return ('<header class="sitebar">'
      '<a class="brand" href="index.html" aria-label="归海录 首页"><img class="bimg1" src="' + _IMG_GUIHAI + '" alt="归海录">'
      '<img class="bimg2" src="' + _IMG_SUB + '" alt="志远行空·讲课整理"><span class="overseas-mark">海外发布</span></a>'
      '<nav>'
      '<a href="board1.html" aria-label="逆修觉者"><img class="navimg" src="' + _IMG_NAV1 + '" alt="逆修觉者"></a>'
      '<a href="board2.html" aria-label="灵魂觉者"><img class="navimg" src="' + _IMG_NAV2 + '" alt="灵魂觉者"></a>'
      '<a href="board3.html" aria-label="法界天机"><img class="navimg" src="' + _IMG_NAV3 + '" alt="法界天机"></a>'
      '<a href="board4.html" aria-label="道法自然"><img class="navimg" src="' + _IMG_NAV4 + '" alt="道法自然"></a>'
      '<a href="all.html" aria-label="资料库"><img class="navimg" src="' + _IMG_LIB + '" alt="资料库"></a>'
      '<span class="read-chip" id="read-chip">已读 0/' + str(len(_entries)) + '</span>'
      '<span class="fsgrp" role="group" aria-label="字号"><button type="button" data-fs="s" aria-pressed="false" aria-label="小字号">A-</button><button type="button" data-fs="" aria-pressed="true" aria-label="标准字号">A</button><button type="button" data-fs="l" aria-pressed="false" aria-label="大字号">A+</button></span>'
      '<button id="toggle" type="button" aria-label="切换深浅色"></button>'
      '<button id="printbtn" type="button" aria-label="打印本文">打印</button>'
      '</nav></header>')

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

def _render_page(page_name, page_title, page_desc, body, *, compact=False, inline=False, ld_items=None, noindex=False):
    hero_cls = "hero compact" if compact else "hero"
    if inline:
        css_tag = "<style>\n" + css + "</style>"
        js_tag = ('<script>window.__GHL_INDEX__=' + _idx_json.replace('</', '<\\/') + ';</script>\n'
                  '<script>' + js + '</script>')
        dl_tag = '<span class="fbtn">📥 本页即离线版</span>'
        globals_tag = ''
    else:
        css_tag = '<link rel="stylesheet" href="style.v5.css?v=20261230p108">'
        js_tag = '<script src="main.v5.js?v=20261229p106" defer></script>'
        dl_tag = '<a class="fbtn" href="归海录_离线版.html" download>📥 离线版下载</a>'
        globals_tag = ('<script>window.__GHL_PAGE__=' + json.dumps(page_name, ensure_ascii=False) +
                       ';window.__GHL_IDPAGE__=' + _idpage_json +
                       ';window.__GHL_SHARDS__=' + _shards_json + ';</script>')
    _t = _html.escape(page_title, quote=True)
    _d = _html.escape(page_desc, quote=True)
    _base = "https://oceanwards.com/"
    if page_name == "index.html":
        _canonical = _base
    elif page_name in ("404.html", "归海录_离线版.html"):
        _canonical = ""
    else:
        _canonical = _base + page_name
    _ld = None
    if page_name == "index.html":
        _ld = {"@context": "https://schema.org", "@type": "WebSite",
               "name": "归海录 · 志远行空", "url": _base,
               "description": page_desc, "inLanguage": "zh-CN"}
    elif ld_items:
        _ld = {"@context": "https://schema.org", "@type": "CollectionPage",
               "name": page_title, "url": _canonical, "description": page_desc,
               "inLanguage": "zh-CN",
               "isPartOf": {"@type": "WebSite", "name": "归海录 · 志远行空", "url": _base},
               "mainEntity": {"@type": "ItemList", "numberOfItems": len(ld_items),
                              "itemListElement": [
                                  {"@type": "ListItem", "position": _i + 1,
                                   "name": _plain(_e["title"]),
                                   "url": f"{_base}{_e['page']}#{_e['id']}"}
                                  for _i, _e in enumerate(ld_items)]}}
    _ld_tag = ('<script type="application/ld+json">' +
               json.dumps(_ld, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") +
               '</script>') if _ld else ''
    _canon_tag = f'<link rel="canonical" href="{_canonical}">' if _canonical else ''
    _ogurl_tag = f'<meta property="og:url" content="{_canonical}">' if _canonical else ''
    _robots_tag = '<meta name="robots" content="noindex,follow">' if noindex else ''
    _paper_tag = 'div' if '<main' in body else 'main'  # p107
    _hero_sub = '志远行空公开分享整理' if page_name == 'index.html' else '归海2026 · 志远行空'
    return _img_dims(f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_t}</title>
<meta name="description" content="{_d}">
<meta name="author" content="志远行空">
<meta name="theme-color" media="(prefers-color-scheme: light)" content="#f3ecd9">
<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#0a141f">
{_canon_tag}
{_ogurl_tag}
{_robots_tag}
<meta property="og:title" content="{_t}">
<meta property="og:description" content="{_d}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="归海录 · 志远行空">
<meta property="og:locale" content="zh_CN">
<meta property="og:image" content="https://oceanwards.com/cover.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="450">
<meta property="og:image:alt" content="归海录 · 志远行空">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{_t}">
<meta name="twitter:description" content="{_d}">
<meta name="twitter:image" content="https://oceanwards.com/cover.jpg">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="icon" href="favicon.ico" sizes="32x32">
<link rel="manifest" href="manifest.json">
<link rel="alternate" type="application/atom+xml" title="归海录" href="feed.xml">
{_ld_tag}
{analytics_head()}
<script>try{{var _t=localStorage.getItem('ghl_theme');if(_t==='dark')document.documentElement.classList.add('dark');else if(_t==='sepia')document.documentElement.classList.add('sepia');var _f=localStorage.getItem('ghl_fs');if(_f==='xl')_f='l';if(_f)document.documentElement.classList.add('fs-'+_f)}}catch(e){{}}</script>
<script>window.__GHL_LEGACY__={legacy_json};</script>
{globals_tag}
{css_tag}
</head>
<body id="top"{' class="home-page"' if page_name == 'index.html' else ''}>
<a class="skip" href="#main-content">跳到正文</a>
<div id="progress"></div>
{_sitebar()}
{'' if page_name == 'index.html' else '<div class="searchbar" role="search"><div class="searchwrap"><input id="q" type="search" placeholder="搜索全文… 试试：怎么看人 / 烧纸 / 改命" autocomplete="off" aria-label="搜索全文" role="combobox" aria-autocomplete="list" aria-controls="qres" aria-expanded="false"><div id="qres" aria-live="polite" aria-label="搜索结果"></div><p class="search-hint">试试搜：<button type="button" class="qchip" data-q="修行">修行</button><button type="button" class="qchip" data-q="因果">因果</button><button type="button" class="qchip" data-q="福报">福报</button><button type="button" class="qchip" data-q="轮回">轮回</button><button type="button" class="qchip" data-q="孩子">孩子</button><button type="button" class="qchip" data-q="菩萨">菩萨</button></p></div></div>'}
<{_paper_tag} class="paper" id="main-content" tabindex="-1">
{body}
</{_paper_tag}>
<footer>
  <div class="foot-orn"><i></i><svg width="22" height="18" viewBox="0 0 64 52" fill="none" stroke="currentColor" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"><path d="M32 6 C39 17 39 27 32 37 C25 27 25 17 32 6 Z"/><path d="M15 13 C23 19 25 29 23 38 C15 34 11 23 15 13 Z"/><path d="M49 13 C41 19 39 29 41 38 C49 34 53 23 49 13 Z"/><path d="M3 25 C11 27 15 33 16 40 C9 40 4 34 3 25 Z"/><path d="M61 25 C53 27 49 33 48 40 C55 40 60 34 61 25 Z"/><path d="M8 44 C20 49 44 49 56 44"/></svg><i></i></div>
  <div class="flinks">
    <a class="fbtn" href="https://www.youtube.com/@zyxk999" target="_blank" rel="noopener">▶ 志远行空 YouTube 频道</a>
    <a class="fbtn" href="https://u78zyhf3gaz.jp.larksuite.com/docx/QKYtdsvHzoH1aIxuGhrjD81EpWf" target="_blank" rel="noopener">📿 归海录 · Lark 源文档</a>
    <a class="fbtn" href="all.html">📚 全部条目</a>
    <a class="fbtn" href="feedback.html">✉️ 反馈 / 报错</a>
    {dl_tag}
  </div>
  <div class="fmeta">归海录 · 志远行空公开分享整理 · 持续更新中{_footer_date}</div>
</footer>
<div class="navstack">
  <button class="navbtn" id="toReading" aria-label="回到本篇开头">↩ 本篇开头</button>
  <button class="navbtn" id="toTop" aria-label="回到文档顶部">↑ 顶部</button>
</div>
{js_tag}
</body>
</html>
""")

css += '''
/* p71 原视频/音频条 */
.media-bar{display:flex;align-items:center;gap:.7em;flex-wrap:wrap;margin:2px 0 16px;padding:10px 14px;border:1px solid var(--line);border-radius:12px;background:var(--card)}
.media-video{color:var(--gold2);font-weight:600;text-decoration:none;white-space:nowrap}
.media-video:hover{text-decoration:underline}
.media-label{font-size:.9em;opacity:.75;white-space:nowrap}
.media-bar audio{flex:1 1 220px;min-width:0;height:36px}
/* p72 暂无对应影像备注 */
.media-note{margin:2px 0 16px;padding:10px 14px;border:1px solid var(--line);border-radius:12px;background:var(--card);font-size:.9em;opacity:.65}
/* p73 今日一练 */
.practice-box{margin:22px 0 6px;padding:14px 16px;border:1px solid var(--line);border-radius:12px;background:var(--card)}
.practice-title{font-weight:700;margin-bottom:6px}
.practice-action{margin:6px 0}
.practice-link{margin:2px 0 8px}
.practice-link a{color:var(--gold2);font-weight:600;text-decoration:none}
.practice-link a:hover{text-decoration:underline}
'''
css += '''
/* p76 小按钮统一（与展开/收起全部同一套：透明底+currentColor描边+999圆角，日夜同规） */
.fav-btn,.cat-fav-btn,.lhbtn,#printbtn,#fsbtn,.share-btn,.cat-year-btn,.month-nav a,.yearhead .back,.ft-chip,.fbtn,.story-controls button,.qchip,.cat-sug,.cat-copy{font:inherit;font-size:.92em;font-weight:400;padding:.35em 1em;border-radius:999px;border:1px solid currentColor;background:transparent;color:inherit;cursor:pointer;opacity:.85}
.fav-btn:hover,.cat-fav-btn:hover,.lhbtn:hover,#printbtn:hover,#fsbtn:hover,.share-btn:hover,.cat-year-btn:hover,.month-nav a:hover,.yearhead .back:hover,.ft-chip:hover,.fbtn:hover,.story-controls button:hover,.qchip:hover,.cat-sug:hover,.cat-copy:hover{opacity:1;background:transparent;border-color:currentColor;color:inherit}
.fav-btn.on,.cat-fav-btn.on,.cat-year-btn.on,html.dark .fav-btn.on,html.dark .cat-fav-btn.on,html.dark .cat-year-btn.on,.lhbtn[aria-pressed="true"]{opacity:1;background:rgba(201,165,95,.18);border-color:currentColor;color:inherit}
.fsgrp{border:1px solid currentColor;background:transparent;opacity:.85}
.fsgrp button{font:inherit;font-size:.92em;font-weight:400;padding:.35em .8em;background:transparent;color:inherit;cursor:pointer}
.fsgrp button+button{border-left:1px solid currentColor}
.fsgrp button[aria-pressed="true"]{background:rgba(201,165,95,.18)}
#toggle{border:1px solid currentColor;background:transparent;color:inherit;opacity:.85}
#toggle:hover{opacity:1;border-color:currentColor}
@media(max-width:680px){
  .sitebar nav{gap:4px;justify-content:flex-start}
  .sitebar nav a{padding:5px 6px;flex:none}
  .sitebar .navimg{height:24px;width:auto;max-width:none}
  .lhbtn,#printbtn,#fsbtn{padding:.35em .8em;font-size:.92em}
  .fsgrp button{padding:.35em .7em;font-size:.92em}
}
'''
# p37：内容线已读总数用库内编号表过滤（构建期写死，与阅读线同源）
css += '''
/* p77 手机端：导航单行、日夜图标居中、卡标题换行不截、顶栏下滑隐藏 */
.sitebar{transition:transform .38s ease,opacity .38s ease}
.sitebar.bar-hidden{transform:translateY(-110%);opacity:0;pointer-events:none}
#toggle{padding:0}
#toggle svg{margin:auto;flex:none}
@media(max-width:680px){
  .sitebar nav{flex-wrap:nowrap;justify-content:space-between;gap:2px}
  .sitebar nav a{padding:4px 3px;flex:none}
  .sitebar .navimg{height:20px;width:auto;max-width:none}
  .entry>summary h2{font-size:18.5px;word-break:normal;overflow-wrap:break-word}
  .entry>summary h2 .t-main,.entry>summary h2 .t-meta{word-break:normal;overflow-wrap:break-word}
  .entry{scroll-margin-top:200px}
  .lanchor{scroll-margin-top:200px}
}
'''
js += '''
/* p77 顶栏下滑自动隐藏、上滑/回顶出现 */
(function(){var bar=document.querySelector('.sitebar');if(!bar)return;var lastY=window.scrollY;
window.addEventListener('scroll',function(){var y=window.scrollY;
if(y>140&&y>lastY+4)bar.classList.add('bar-hidden');
else if(y<lastY-4||y<=140)bar.classList.remove('bar-hidden');
lastY=y;},{passive:true});})();
'''
css += '''
@media(max-width:680px){
  .sitebar{justify-content:flex-start}
  .sitebar .fsgrp,.sitebar .lhbtn,.sitebar #toggle,.sitebar #printbtn{order:3}
  .sitebar .fsgrp{margin-left:0}
}
'''
css += '''
@media(max-width:680px){
  .sitebar nav{flex-wrap:wrap;justify-content:flex-start;row-gap:6px}
}
'''
css += '''
/* p78 紧凑播放器（对标播客类单行紧凑条：去淡影行、徽标缩小、控件36px、倍速/双声32px） */
.tts-player{padding:10px 12px;border-radius:12px;margin-bottom:12px}
.tts-topword{display:none}
.tts-emblem{padding:0}
.tts-buddha{width:20px;height:26px}
.tts-kicker{font-size:11px;margin-bottom:6px}
.tts-transport{gap:8px;margin-bottom:6px}
.tts-play{width:36px;height:36px}
.tts-play svg{width:16px;height:16px}
.tts-skip{font-size:.85em;padding:.25em .55em}
.tts-progress{height:22px}
.tts-time{font-size:12px}
.tts-row{gap:6px;margin-bottom:0}
.tts-label{font-size:13px;min-width:0}
.tts-voice-btn{font-size:13px;min-height:32px;min-width:56px;padding:6px 12px}
.tts-speed{font-size:13px;min-height:32px;padding:6px 10px}
.tts-now{font-size:12px;margin-top:4px}
.simple-player{padding:10px 12px}
.simple-player .tts-kicker{margin-bottom:6px}
@media(max-width:680px){
  .tts-player{padding:10px 10px}
  .tts-voice-btn{min-width:52px;padding:6px 10px}
  .tts-speed{padding:6px 8px}
}
'''
css += '''
/* p78b 播放器排版：进度条独占一行、倍速单行、去冗余标签/当前行 */
.tts-transport{flex-wrap:wrap}
.tts-progress{order:5;flex:1 1 100%}
.tts-time{margin-left:auto}
.tts-label{display:none}
.tts-now{display:none}
@media(max-width:680px){
  .tts-speed{font-size:12px;padding:5px 7px;min-height:30px}
  .tts-voice-btn{font-size:12px;min-height:30px;min-width:48px;padding:5px 8px}
  .tts-row{gap:5px}
}
'''
css += '''
/* p80 手机点播修复：播放键热区扩至52px（视觉不变）、加载/失败态可见反馈 */
.tts-play{position:relative}
.tts-play::after{content:"";position:absolute;inset:-8px;border-radius:50%}
.tts-player.is-loading .tts-play{opacity:.5}
.tts-player.is-error .tts-play{opacity:.5}
'''
css += '''
/* p98 内容页小点击目标达标：篇尾「看全部文章」/内嵌视频备用链/404 入口链只加内边距扩热区，不改配色字号 */
.next-read-more a{display:inline-block;padding:6px 2px}
.evideo-alt a{display:inline-block;padding:6px 2px}
.intro-copy a{display:inline-block;padding:4px 2px}
.fsgrp button{min-height:32px}
/* p107 跳到正文落点不描整页黑框（与阅读页 main:focus 同口径） */
#main-content:focus{outline:none}
/* p108 新人入口 C 问题卡片（用户 2026-12-30 选 C）：浅鼠尾草柔彩卡，
   日/夜/护眼同骨架只换卡色；短题上卡，原题在 aria-label 与内页。 */
.nc-wrap{max-width:1120px;margin:0 auto;padding:8px 24px 80px}
.nc-back{display:inline-block;color:var(--gold2);font-size:13.5px;font-weight:600;text-decoration:none}
.nc-hero{display:grid;grid-template-columns:1.3fr .7fr;gap:40px;align-items:end;padding:44px 0 42px}
.nc-hero small{color:var(--gold2);letter-spacing:.3em;font-size:13px}
.nc-hero h1{font-family:"Songti SC",SimSun,serif;font-size:clamp(40px,6vw,66px);line-height:1.15;margin:16px 0 0;color:var(--ink)}
.nc-side{background:var(--card);border:1px solid var(--line);border-radius:20px;padding:24px 26px;line-height:1.9;color:var(--sub);font-size:15px}
.nc-side b{color:var(--ink)}
.nc-q{font-size:15px;color:var(--sub);margin:0 0 20px;letter-spacing:.15em}
.nc-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
.nc-card{border-radius:22px;padding:28px 26px;text-decoration:none;color:var(--ink);min-height:214px;display:flex;flex-direction:column;transition:transform .2s,box-shadow .2s}
.nc-card:hover{transform:translateY(-3px);box-shadow:0 14px 30px var(--shadow)}
.nc-card:focus-visible{outline:3px solid var(--gold);outline-offset:2px}
.nc-card:nth-child(5n+1){background:#f3e9d2}
.nc-card:nth-child(5n+2){background:#e6ecdd}
.nc-card:nth-child(5n+3){background:#f6e3da}
.nc-card:nth-child(5n+4){background:#e2e9f0}
.nc-card:nth-child(5n+5){background:#efe6f2}
html.dark .nc-card:nth-child(5n+1){background:#2a2416}
html.dark .nc-card:nth-child(5n+2){background:#1d2a1e}
html.dark .nc-card:nth-child(5n+3){background:#2e201b}
html.dark .nc-card:nth-child(5n+4){background:#1a2733}
html.dark .nc-card:nth-child(5n+5){background:#261f30}
.nc-no{font-size:13px;letter-spacing:.25em;color:var(--gold2)}
.nc-card h2{font-family:"Songti SC",SimSun,serif;font-size:28px;line-height:1.35;margin:14px 0 10px}
.nc-card p{color:var(--sub);line-height:1.7;margin:0;font-size:15px}
.nc-tag{margin-top:auto;padding-top:18px;font-size:13px;color:var(--gold2)}
.nc-foot{text-align:center;color:var(--sub);line-height:2.1;padding-top:48px;font-size:15px}
.nc-foot a{color:var(--gold2);font-weight:600}
.nc-foot .newcomer-note{display:block;margin-top:6px}
@media(max-width:760px){.nc-hero{grid-template-columns:1fr;gap:24px;padding:32px 0 34px}.nc-grid{grid-template-columns:1fr}.nc-card{min-height:0}.nc-wrap{padding:8px 18px 64px}}
'''
# p101 注入块回灌：收藏/展开全部/原音原视频/备注/今日一练/莲花播放器/篇尾块/evideo
# 此前只在手术版 main.v5.js 里，生成器全量构建即洗（p87/p89/p101 三犯），现入模板。
if 'tail-next' not in js:
    js += '\n/* p63 收藏/稍后读（用户 2026-12-04 点选候选 A）：每篇展开区顶部加收藏钮，\n   本地 ghl_fav 数组保存；首页「我的收藏」条与资料库「只看收藏」共用此键。 */\n(function(){var fav=[];try{fav=JSON.parse(localStorage.getItem(\'ghl_fav\')||\'[]\')}catch(e){}\nfunction save(){try{localStorage.setItem(\'ghl_fav\',JSON.stringify(fav))}catch(e){}}\nfunction paint(b,id){var on=fav.indexOf(id)>-1;b.classList.toggle(\'on\',on);b.setAttribute(\'aria-pressed\',String(on));b.textContent=on?\'★ 已收藏\':\'☆ 收藏\';}\ndocument.querySelectorAll(\'details.entry\').forEach(function(e){\n if(!/^ghl-[0-9]+$/.test(e.id))return;\n var body=e.querySelector(\'.entry-body\');if(!body||body.querySelector(\'.fav-btn\'))return;\n var b=document.createElement(\'button\');b.type=\'button\';b.className=\'fav-btn\';paint(b,e.id);\n b.addEventListener(\'click\',function(){\n  var i=fav.indexOf(e.id);\n  if(i>-1)fav.splice(i,1);else fav.push(e.id);\n  save();paint(b,e.id);\n });\n body.insertBefore(b,body.firstChild);\n});\nwindow.addEventListener(\'storage\',function(ev){if(ev.key===\'ghl_fav\'){try{fav=JSON.parse(ev.newValue||\'[]\')}catch(e){fav=[]}\n document.querySelectorAll(\'details.entry\').forEach(function(e){var b=e.querySelector(\'.fav-btn\');if(b)paint(b,e.id);});}});\n})();\n\n/* p70 年份页「展开全部 / 收起全部」：本页篇目多于 1 篇时在正文顶部注入控制条；\n   分帧开合（每帧 8 篇）避免长页卡死；收起时滚回控制条位置。 */\n(function(){var entries=[].slice.call(document.querySelectorAll(\'main.content details.entry\'));\nif(entries.length<2)return;\nvar bar=document.createElement(\'div\');bar.className=\'expand-bar\';\nbar.innerHTML=\'<button type="button" id="expand-all">展开全部</button><button type="button" id="collapse-all">收起全部</button><span class="expand-count"></span>\';\nvar main=document.querySelector(\'main.content\');\nmain.insertBefore(bar,main.firstChild);\nvar count=bar.querySelector(\'.expand-count\');\nfunction refresh(){var open=entries.filter(function(e){return e.open}).length;\n count.textContent=\'已展开 \'+open+\' / \'+entries.length+\' 篇\';}\nfunction setAll(open){var i=0;\n (function step(){var end=Math.min(i+8,entries.length);\n  for(;i<end;i++)entries[i].open=open;\n  refresh();\n  if(i<entries.length)requestAnimationFrame(step);})();}\nbar.querySelector(\'#expand-all\').addEventListener(\'click\',function(){setAll(true);});\nbar.querySelector(\'#collapse-all\').addEventListener(\'click\',function(){setAll(false);\n bar.scrollIntoView({block:\'start\'});});\nentries.forEach(function(e){e.addEventListener(\'toggle\',refresh);});\nrefresh();})();\n\n/* p71 原视频链接+音频批量挂站（用户 2026-12-10 令）：91篇high+巴菲特挂油管原视频与R2原音，\n   18篇无视频挂TTS女声（R2），ghl-000010保留原播放器，15篇low不挂。 */\n(function(){var R2=\'https://pub-b829187d2f4144bf9b42b746b99805b6.r2.dev/\';var M={"ghl-000001":["MYvtQoh1RwU","o"],"ghl-000002":["0V8OzZVaX_c","o"],"ghl-000003":["oodtyxwu8Go","o"],"ghl-000004":["j-e46RH8LGk","o"],"ghl-000005":["gLwxKXvXQws","o"],"ghl-000006":["xHdYJWUKCw8","o"],"ghl-000007":["Qd9ul3e5-os","o"],"ghl-000008":["Ao-W1XvKz1c","o"],"ghl-000009":["_dKa5E6qq0Q","o"],"ghl-000011":["gFXCnoNw6BA","o"],"ghl-000012":["","t"],"ghl-000013":["xvRbE16qPY8","o"],"ghl-000014":["FtAhiJdn9TQ","o"],"ghl-000015":["t7FUyb43x_M","o"],"ghl-000016":["","t"],"ghl-000017":["e20PrGr1pgk","o"],"ghl-000018":["KwmuMHqPjn8","o"],"ghl-000019":["H3nK8JGzL9M","o"],"ghl-000020":["iXIYN3CbFlM","o"],"ghl-000021":["diXg7WX2K3o","o"],"ghl-000022":["","t"],"ghl-000023":["","t"],"ghl-000024":["","t"],"ghl-000025":["","t"],"ghl-000026":["","t"],"ghl-000027":["qgRiZrp1VQM","o"],"ghl-000028":["kvfj6CElqlU","o"],"ghl-000029":["ucmQoIkw4rE","o"],"ghl-000030":["PNAEQyRmvJs","o"],"ghl-000031":["MyWzroX5jN4","o"],"ghl-000032":["XzNdn3wjAM0","o"],"ghl-000033":["AdbCVWVqGD4","o"],"ghl-000034":["ZBOxZFOXOAQ","o"],"ghl-000035":["R917BzrEeNQ","o"],"ghl-000036":["","t"],"ghl-000037":["BSzOnhRT8u4","o"],"ghl-000038":["xgSOBLgX2LI","o"],"ghl-000039":["","t"],"ghl-000040":["","t"],"ghl-000041":["","t"],"ghl-000042":["","t"],"ghl-000043":["","t"],"ghl-000044":["wk7XhVi43hA","o"],"ghl-000045":["UvKZxKs8vbg","o"],"ghl-000046":["RPyT1WYxhX8","o"],"ghl-000047":["","t"],"ghl-000048":["","t"],"ghl-000049":["","t"],"ghl-000050":["","t"],"ghl-000051":["vT7D46KLEm0","o"],"ghl-000052":["","t"],"ghl-000053":["","t"],"ghl-000054":["","t"],"ghl-000055":["rpkxMau0c_8","o"],"ghl-000056":["nmsKG09zDDI","o"],"ghl-000057":["","t"],"ghl-000058":["","t"],"ghl-000059":["","t"],"ghl-000060":["","t"],"ghl-000061":["","t"],"ghl-000062":["","t"],"ghl-000063":["","t"],"ghl-000064":["","t"],"ghl-000065":["","t"],"ghl-000067":["AOh1DKV0DVo","o"],"ghl-000068":["7I8kx-lNqAg","o"],"ghl-000069":["WL5QpvANQj4","o"],"ghl-000070":["LRcvWenpnNk","o"],"ghl-000071":["SGoy7PJOfv8","o"],"ghl-000073":["yP89fquF_oA","o"],"ghl-000074":["LoT1VDKD64k","o"],"ghl-000075":["lDp0i0r8dm8","o"],"ghl-000076":["tHXRYYDDubw","o"],"ghl-000077":["vPjEO3YI_TQ","o"],"ghl-000078":["-ZauO2yGaCc","o"],"ghl-000079":["v3plaR7rzKY","o"],"ghl-000080":["7aTU7SKxAMw","o"],"ghl-000081":["3Qyy_azhfP4","o"],"ghl-000082":["BsylJIw5YV4","o"],"ghl-000083":["QtungZDBzRc","o"],"ghl-000084":["c8jU5hiNtf4","o"],"ghl-000085":["TPAdRuRyuv8","o"],"ghl-000086":["lojbnsVUl20","o"],"ghl-000087":["vrtMdOQF7xY","o"],"ghl-000088":["tFGJ2gKQeng","o"],"ghl-000089":["FkvFbabvrsQ","o"],"ghl-000090":["uqBZMS_0P-I","o"],"ghl-000091":["dNZUQS_nK1U","o"],"ghl-000092":["c-uG7bx6zu0","o"],"ghl-000093":["kBRduupmdmI","o"],"ghl-000094":["byssCfXa4Y0","o"],"ghl-000095":["xYqjsCfPfSQ","o"],"ghl-000096":["wnNwo4zNnQU","o"],"ghl-000097":["H7aRGi6lRj8","o"],"ghl-000098":["oVsZgyojhmk","o"],"ghl-000099":["PYb92OZjfTI","o"],"ghl-000100":["WJzShzUYRlk","o"],"ghl-000101":["HzqWfYU_itQ","o"],"ghl-000102":["Y0QE2a6p6CI","o"],"ghl-000103":["8y_KBC49ND0","o"],"ghl-000104":["lwqzgzG3MXE","o"],"ghl-000105":["mooU3r_zFpQ","o"],"ghl-000106":["q7YjiSHoWsA","o"],"ghl-000107":["esEFAfuTEIc","o"],"ghl-000108":["bGq34rC8JYU","o"],"ghl-000109":["oEbRfVs-bdI","o"],"ghl-000110":["7fk-qa2Md6A","o"],"ghl-000111":["LOutE_kILEE","o"],"ghl-000112":["eN4DXMjEL80","o"],"ghl-000113":["t1DZXmSCrwc","o"],"ghl-000114":["aYGgmaRIrNk","o"],"ghl-000115":["AvdxQoFkU2Y","o"],"ghl-000116":["q9aQ6A9daZo","o"],"ghl-000117":["KZHUhaGU1r0","o"],"ghl-000118":["ihDmV6urooE","o"],"ghl-000120":["nH8SIOFS06k","o"],"ghl-000122":["k1NJDMpE4zg","o"],"ghl-000123":["yS_JJtXqLas","o"],"ghl-000124":["aQ26r5rQw0Y","o"],"ghl-000125":["q2C8r1y0usA","o"],"ghl-000126":["3p15UhbFH2U","o"],"ghl-000127":["v3dKR_XRJH0","o"],"ghl-000128":["e8T5J5oYjlM","o"],"ghl-000129":["zIvjLMaKIUw","o","ghl-000130"],"ghl-000130":["szx03ij9gks","o","ghl-000129"]};\ndocument.querySelectorAll(\'details.entry\').forEach(function(e){\n var m=M[e.id];if(!m)return;\n var body=e.querySelector(\'.entry-body\');if(!body||body.querySelector(\'.media-bar\'))return;\n var old=body.querySelector(\'.tts-player\');if(old)old.remove();\n var bar=document.createElement(\'div\');bar.className=\'media-bar\';\n var html=\'\';\n if(m[0])html+=\'<a class="media-video" href="https://www.youtube.com/watch?v=\'+m[0]+\'" target="_blank" rel="noopener">▶ 看原视频</a>\';\n if(m[1]===\'o\')html+=\'<span class="media-label">听原音</span><audio controls preload="none" src="\'+R2+(m[2]||e.id)+\'.mp3"></audio>\';\n else if(m[1]===\'t\')html+=\'<span class="media-label">听朗读</span><audio controls preload="none" src="\'+R2+(m[2]||e.id)+\'_tts.mp3"></audio>\';\n bar.innerHTML=html;\n var fav=body.querySelector(\'.fav-btn\');\n if(fav&&fav.nextSibling)body.insertBefore(bar,fav.nextSibling);\n else if(fav)body.appendChild(bar);\n else body.insertBefore(bar,body.firstChild);\n});})();\n\n/* p72 暂无对应影像备注（用户 2026-12-10 点选）：15篇low标题下加克制小备注。 */\n(function(){var N={"ghl-000023":1,"ghl-000036":1,"ghl-000039":1,"ghl-000040":1,"ghl-000041":1,"ghl-000042":1,"ghl-000043":1,"ghl-000052":1,"ghl-000057":1,"ghl-000064":1,"ghl-000065":1,"ghl-000066":1,"ghl-000072":1,"ghl-000119":1,"ghl-000121":1};\ndocument.querySelectorAll(\'details.entry\').forEach(function(e){\n if(!N[e.id])return;\n var body=e.querySelector(\'.entry-body\');if(!body||body.querySelector(\'.media-note\'))return;\n var note=document.createElement(\'div\');note.className=\'media-note\';note.textContent=\'暂无对应影像\';\n var fav=body.querySelector(\'.fav-btn\');\n if(fav&&fav.nextSibling)body.insertBefore(note,fav.nextSibling);\n else if(fav)body.appendChild(note);\n else body.insertBefore(note,body.firstChild);\n});})();\n\n/* p73 今日一练互链（用户 2026-12-10 批准）：17对已发布短片挂文章底部，7对未发布不上。 */\n(function(){var P={"ghl-000004": [["顺风顺水的时候，停下来问一句：这条路，是不是太顺了？", "聪明人走进死局", "EP02", "7702694461725248822"]], "ghl-000022": [["下一步棋之前，先看清整盘棋，再落子。", "人生如棋，别做那个臭棋篓子", "EP03", "7703099351211593001"]], "ghl-000026": [["忙之前先问一句：这件事，选对方向了吗？", "选择大于努力", "EP04", "7703144551220923690"]], "ghl-000024": [["情绪上来的时候，先别做决定。把这支两分钟的短片看完，再回来处理那件事。", "别让一次情绪崩溃，毁掉你所有进步", "EP05", "7703986070265810210"]], "ghl-000020": [["灵机一动想走捷径时，先停三秒，想想代价谁来付。", "蠢人的灵机一动，比坏人的算计更可怕", "EP06", "7704864129823165746"]], "ghl-000080": [["又在同一个地方栽倒时，先找脑子里那堵没拆的墙。", "年年栽在同一个地方，是脑子里有一堵没拆的墙", "EP14", "7710977947968032040"]], "ghl-000083": [["每一步都对却越走越偏时，停下来核对最初的方向。", "每一步都对，为什么最后还是错了", "EP15", "7708617825635650850"]], "ghl-000017": [["被人让路时，先分清：让的是你，还是你身后的东西。", "森林里让路的，不是你，是你身后的狮子", "EP20", "7706736758548958483"]], "ghl-000062": [["逼孩子之前，先想想三年后剩下的是成绩还是关系。", "逼孩子学三年，换来的可能只是关系更坏", "EP21", "7707564980593380659"]], "ghl-000034": [["只给不回的关系，先停下来看看自己还剩多少。", "只给不回，再聪明也会耗干", "EP25", "7709477865951104296"]], "ghl-000033": [["遇到难局，先别急着破，先看清自己身在什么局。", "破万法（一）：先看清你身在什么局", "EP07", "7705420489677638955"], ["一件事反复不成，先找那根一直没换的梁。", "生意黄了两回，他换了所有东西，唯独没换那根梁", "EP08", "7705842517127843098"], ["人人都心动的时候，先问一句：退路在哪扇门？", "一桌人都心动了，他先问的却是从哪扇门出去", "EP09", "7706192561496460582"]], "ghl-000067": [["遇到难局，先别急着破，先看清自己身在什么局。", "破万法（一）：先看清你身在什么局", "EP07", "7705420489677638955"], ["一件事反复不成，先找那根一直没换的梁。", "生意黄了两回，他换了所有东西，唯独没换那根梁", "EP08", "7705842517127843098"], ["人人都心动的时候，先问一句：退路在哪扇门？", "一桌人都心动了，他先问的却是从哪扇门出去", "EP09", "7706192561496460582"]], "ghl-000052": [["有人让你不敢怀疑时，先把怀疑请回来。", "骗子最狠的不是骗钱，是让你不敢怀疑", "EP19", "7706882206492331299"]], "ghl-000053": [["有人让你不敢怀疑时，先把怀疑请回来。", "骗子最狠的不是骗钱，是让你不敢怀疑", "EP19", "7706882206492331299"]], "ghl-000054": [["有人让你不敢怀疑时，先把怀疑请回来。", "骗子最狠的不是骗钱，是让你不敢怀疑", "EP19", "7706882206492331299"]], "ghl-000069": [["把一个愿望拆成今天能做的一小步。", "天天想没用，愿望拆不成步骤，就只是妄念", "EP22", "7707639193706466614"], ["想证明自己的时候，先问：这判断是我自己的吗？", "总想证明自己，说明你的判断长在别人身上", "EP23", "7707909961711471923"], ["和父母相处，留一个刺猬的距离，近而不扎。", "和父母之间，要留一个刺猬的距离", "EP24", "7708364652412931368"]]};\ndocument.querySelectorAll(\'details.entry\').forEach(function(e){\n var items=P[e.id];if(!items)return;\n var body=e.querySelector(\'.entry-body\');if(!body||body.querySelector(\'.practice-box\'))return;\n var box=document.createElement(\'div\');box.className=\'practice-box\';\n var html=\'<div class="practice-title">今日一练</div>\';\n items.forEach(function(it){\n  html+=\'<p class="practice-action">\'+it[0]+\'</p><p class="practice-link"><a href="https://www.douyin.com/video/\'+it[3]+\'" target="_blank" rel="noopener">▶ 《\'+it[1]+\'》（讲堂号 \'+it[2]+\'）</a></p>\';\n });\n box.innerHTML=html;body.appendChild(box);\n});})();\n\n\n/* p76 C11莲花播放器恢复（用户 2026-12-10）：p71原生控件改回C11美化版，\n   加后退/快进15秒、倍速、进度条底色与背景一致；旧C11播放器补±15秒。 */\n(function(){\nvar LOTUS=\'<svg viewBox="0 0 48 30" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M24 2.5 C27.6 7.5 28 12.5 26 17.2 C25.2 18.9 24.6 19.9 24 20.6 C23.4 19.9 22.8 18.9 22 17.2 C20 12.5 20.4 7.5 24 2.5 Z"/><path d="M13.2 5.2 C17.8 7.2 20.6 11 21.2 15.4 C21.4 17 21.2 18.4 20.7 19.6 C19.2 19.1 17.6 18 16.3 16.4 C13.6 13.3 12.4 9.4 13.2 5.2 Z"/><path d="M34.8 5.2 C30.2 7.2 27.4 11 26.8 15.4 C26.6 17 26.8 18.4 27.3 19.6 C28.8 19.1 30.4 18 31.7 16.4 C34.4 13.3 35.6 9.4 34.8 5.2 Z"/><path d="M4.2 13 C8.4 13.3 12 15.3 13.8 18.6 C14.5 20 14.7 21.3 14.5 22.5 C12.8 22.4 11 21.7 9.6 20.5 C7 18.4 5.4 15.9 4.2 13 Z"/><path d="M43.8 13 C39.6 13.3 36 15.3 34.2 18.6 C33.5 20 33.3 21.3 33.5 22.5 C35.2 22.4 37 21.7 38.4 20.5 C41 18.4 42.6 15.9 43.8 13 Z"/><path d="M9 25 C13.8 27.4 18.8 28.5 24 28.5 C29.2 28.5 34.2 27.4 39 25"/></svg>\';\nfunction fmt(s){if(!isFinite(s))return \'--:--\';s=Math.max(0,Math.floor(s));var m=Math.floor(s/60),r=s%60;return m+\':\'+(r<10?\'0\':\'\')+r;}\nfunction skipBtns(root,audio){\n var tr=root.querySelector(\'.tts-transport\');if(!tr||tr.querySelector(\'.tts-skip\'))return;\n var back=document.createElement(\'button\');back.type=\'button\';back.className=\'tts-skip\';back.textContent=\'−15秒\';back.setAttribute(\'aria-label\',\'后退15秒\');\n var fwd=document.createElement(\'button\');fwd.type=\'button\';fwd.className=\'tts-skip\';fwd.textContent=\'+15秒\';fwd.setAttribute(\'aria-label\',\'快进15秒\');\n back.addEventListener(\'click\',function(){audio.currentTime=Math.max(0,audio.currentTime-15);});\n fwd.addEventListener(\'click\',function(){if(isFinite(audio.duration))audio.currentTime=Math.min(audio.duration,audio.currentTime+15);});\n var play=tr.querySelector(\'.tts-play\');\n tr.insertBefore(back,play);tr.insertBefore(fwd,play.nextSibling);\n}\nfunction wire(root){\n var audio=root.querySelector(\'audio\');if(!audio)return;\n skipBtns(root,audio);\n if(root.dataset.p76wired)return;root.dataset.p76wired=\'1\';\n var playBtn=root.querySelector(\'.tts-play\'),progress=root.querySelector(\'.tts-progress\'),\n     trackwrap=root.querySelector(\'.tts-trackwrap\'),fill=root.querySelector(\'.tts-fill\'),\n     thumb=root.querySelector(\'.tts-thumb\'),curEl=root.querySelector(\'.tts-cur\'),\n     durEl=root.querySelector(\'.tts-dur\'),speedBtns=root.querySelectorAll(\'.tts-speed\'),\n     nowRate=root.querySelector(\'.tts-now-rate\'),rate=1.25;\n audio.playbackRate=rate;\n var wantPlay=false,retries=0,lastFail=0,baseSrc=audio.getAttribute(\'src\');\n function setState(){root.classList.toggle(\'is-playing\',!audio.paused&&!audio.ended);playBtn.setAttribute(\'aria-label\',audio.paused?\'播放\':\'暂停\');}\n function onFail(){if(!wantPlay)return;var now=Date.now();if(now-lastFail<800)return;lastFail=now;\n  if(retries<2){retries++;audio.src=baseSrc+(baseSrc.indexOf(\'?\')>-1?\'&\':\'?\')+\'r=\'+retries;audio.playbackRate=rate;audio.load();\n   setTimeout(function(){if(wantPlay){var p=audio.play();if(p&&p.catch)p.catch(onFail);}},600);}\n  else{wantPlay=false;root.classList.remove(\'is-loading\',\'is-playing\');root.classList.add(\'is-error\');setState();}}\n function tryPlay(){wantPlay=true;root.classList.remove(\'is-error\');root.classList.add(\'is-loading\');\n  var p;try{p=audio.play();}catch(e){onFail();return;}if(p&&p.catch)p.catch(onFail);}\n audio.addEventListener(\'playing\',function(){retries=0;root.classList.remove(\'is-loading\',\'is-error\');setState();});\n audio.addEventListener(\'pause\',function(){root.classList.remove(\'is-loading\');setState();});\n audio.addEventListener(\'waiting\',function(){if(wantPlay)root.classList.add(\'is-loading\');});\n audio.addEventListener(\'error\',function(){onFail();},true);\n function render(){durEl.textContent=fmt(audio.duration);\n  var ratio=(isFinite(audio.duration)&&audio.duration>0)?audio.currentTime/audio.duration:0;\n  fill.style.width=(ratio*100)+\'%\';thumb.style.left=(ratio*100)+\'%\';\n  curEl.textContent=fmt(audio.currentTime);progress.setAttribute(\'aria-valuenow\',Math.round(ratio*100));}\n audio.addEventListener(\'loadedmetadata\',render);\n audio.addEventListener(\'timeupdate\',render);\n audio.addEventListener(\'ended\',function(){wantPlay=false;root.classList.remove(\'is-playing\',\'is-loading\');setState();});\n playBtn.addEventListener(\'click\',function(){\n  if(audio.paused){if(root.classList.contains(\'is-error\'))retries=0;tryPlay();}\n  else{wantPlay=false;audio.pause();}});\n function seek(e){var rect=trackwrap.getBoundingClientRect();\n  var ratio=Math.max(0,Math.min(1,(e.clientX-rect.left)/rect.width));\n  if(isFinite(audio.duration))audio.currentTime=ratio*audio.duration;render();}\n progress.addEventListener(\'pointerdown\',function(e){progress.setPointerCapture(e.pointerId);seek(e);\n  function move(ev){seek(ev);}\n  function up(){progress.removeEventListener(\'pointermove\',move);progress.removeEventListener(\'pointerup\',up);progress.removeEventListener(\'pointercancel\',up);}\n  progress.addEventListener(\'pointermove\',move);progress.addEventListener(\'pointerup\',up);progress.addEventListener(\'pointercancel\',up);});\n progress.addEventListener(\'keydown\',function(e){if(!isFinite(audio.duration))return;\n  if(e.key===\'ArrowRight\'){audio.currentTime=Math.min(audio.duration,audio.currentTime+5);e.preventDefault();}\n  if(e.key===\'ArrowLeft\'){audio.currentTime=Math.max(0,audio.currentTime-5);e.preventDefault();}});\n speedBtns.forEach(function(btn){btn.addEventListener(\'click\',function(){\n  rate=parseFloat(btn.getAttribute(\'data-rate\'));audio.playbackRate=rate;\n  if(nowRate)nowRate.textContent=btn.textContent;\n  speedBtns.forEach(function(b){b.classList.remove(\'active\');});btn.classList.add(\'active\');});});\n render();\n}\nfunction playerHTML(label,src){\n var full=(label===\'文章朗读\');\n return \'<div class="tts-player\'+(full?\'\':\' simple-player\')+\'" data-p76="1">\'\n +(full?\'<div class="tts-topword" aria-hidden="true">歸海錄</div><div class="tts-kicker">\'+LOTUS+\'<span>\'+label+\'</span></div>\':\'<div class="tts-kicker">\'+LOTUS+\'<span>\'+label+\'</span></div>\')\n +\'<div class="tts-transport"><button class="tts-play" type="button" aria-label="播放">\'\n +\'<svg class="tts-ic-play" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>\'\n +\'<svg class="tts-ic-pause" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6 5h4v14H6zM14 5h4v14h-4z"/></svg></button>\'\n +\'<div class="tts-progress" role="slider" aria-label="播放进度" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0" tabindex="0">\'\n +\'<div class="tts-trackwrap"><div class="tts-track"></div><div class="tts-fill"></div>\'\n +\'<div class="tts-thumb">\'+LOTUS+\'</div></div></div>\'\n +\'<span class="tts-time"><span class="tts-cur">0:00</span> / <span class="tts-dur">--:--</span></span></div>\'\n +(full?\'<div class="tts-emblem"><div class="tts-buddha" aria-hidden="true"></div></div>\':\'\')\n +\'<div class="tts-row"><span class="tts-label">倍速</span>\'\n +\'<button class="tts-speed" data-rate="0.75" type="button" aria-pressed="false">0.75×</button>\'\n +\'<button class="tts-speed" data-rate="1" type="button" aria-pressed="false">1×</button>\'\n +\'<button class="tts-speed active" data-rate="1.25" type="button" aria-pressed="true">1.25×</button>\'\n +\'<button class="tts-speed" data-rate="1.5" type="button" aria-pressed="false">1.5×</button>\'\n +\'<button class="tts-speed" data-rate="2" type="button" aria-pressed="false">2×</button></div>\'\n +\'<div class="tts-now">当前：<span class="tts-now-rate">1.25×</span></div>\'\n +\'<audio preload="none" src="\'+src+\'"></audio></div>\';\n}\ndocument.querySelectorAll(\'.media-bar\').forEach(function(bar){\n var audio=bar.querySelector(\'audio\');if(!audio)return;\n var labelEl=bar.querySelector(\'.media-label\');\n var label=labelEl?(labelEl.textContent.indexOf(\'朗读\')>-1?\'文章朗读\':\'文章原音\'):\'文章原音\';\n var wrap=document.createElement(\'div\');wrap.innerHTML=playerHTML(label,audio.getAttribute(\'src\'));\n var player=wrap.firstChild;\n if(labelEl)labelEl.remove();\n audio.replaceWith(player);\n wire(player);\n});\ndocument.querySelectorAll(\'.tts-player\').forEach(function(root){\n var audio=root.querySelector(\'audio\');if(audio)skipBtns(root,audio);\n});\n})();\n\n/* p77 顶栏下滑自动隐藏、上滑/回顶出现 */\n(function(){var bar=document.querySelector(\'.sitebar\');if(!bar)return;var lastY=window.scrollY;\nwindow.addEventListener(\'scroll\',function(){var y=window.scrollY;\nif(y>140&&y>lastY+4)bar.classList.add(\'bar-hidden\');\nelse if(y<lastY-4||y<=140)bar.classList.remove(\'bar-hidden\');\nlastY=y;},{passive:true});})();\n\n/* p81 对标落地（2026-12-11）：篇尾常驻块（Sadhguru）+ 卡片微观证据徽标（Insight Timer） */\n(function(){var V=["ghl-000001", "ghl-000002", "ghl-000003", "ghl-000004", "ghl-000005", "ghl-000006", "ghl-000007", "ghl-000008", "ghl-000009", "ghl-000010", "ghl-000011", "ghl-000013", "ghl-000014", "ghl-000015", "ghl-000017", "ghl-000018", "ghl-000019", "ghl-000020", "ghl-000021", "ghl-000027", "ghl-000028", "ghl-000029", "ghl-000030", "ghl-000031", "ghl-000032", "ghl-000033", "ghl-000034", "ghl-000035", "ghl-000037", "ghl-000038", "ghl-000044", "ghl-000045", "ghl-000046", "ghl-000051", "ghl-000055", "ghl-000056", "ghl-000067", "ghl-000068", "ghl-000069", "ghl-000070", "ghl-000071", "ghl-000073", "ghl-000074", "ghl-000075", "ghl-000076", "ghl-000077", "ghl-000078", "ghl-000079", "ghl-000080", "ghl-000081", "ghl-000082", "ghl-000083", "ghl-000084", "ghl-000085", "ghl-000086", "ghl-000087", "ghl-000088", "ghl-000089", "ghl-000090", "ghl-000091", "ghl-000092", "ghl-000093", "ghl-000094", "ghl-000095", "ghl-000096", "ghl-000097", "ghl-000098", "ghl-000099", "ghl-000100", "ghl-000101", "ghl-000102", "ghl-000103", "ghl-000104", "ghl-000105", "ghl-000106", "ghl-000107", "ghl-000108", "ghl-000109", "ghl-000110", "ghl-000111", "ghl-000112", "ghl-000113", "ghl-000114", "ghl-000115", "ghl-000116", "ghl-000117", "ghl-000118", "ghl-000120", "ghl-000122", "ghl-000123", "ghl-000124", "ghl-000125", "ghl-000126", "ghl-000127"],A=["ghl-000001", "ghl-000002", "ghl-000003", "ghl-000004", "ghl-000005", "ghl-000006", "ghl-000007", "ghl-000008", "ghl-000009", "ghl-000011", "ghl-000012", "ghl-000013", "ghl-000014", "ghl-000015", "ghl-000016", "ghl-000017", "ghl-000018", "ghl-000019", "ghl-000020", "ghl-000021", "ghl-000022", "ghl-000023", "ghl-000024", "ghl-000025", "ghl-000026", "ghl-000027", "ghl-000028", "ghl-000029", "ghl-000030", "ghl-000031", "ghl-000032", "ghl-000033", "ghl-000034", "ghl-000035", "ghl-000036", "ghl-000037", "ghl-000038", "ghl-000039", "ghl-000044", "ghl-000045", "ghl-000046", "ghl-000047", "ghl-000048", "ghl-000049", "ghl-000050", "ghl-000051", "ghl-000053", "ghl-000054", "ghl-000055", "ghl-000056", "ghl-000058", "ghl-000059", "ghl-000060", "ghl-000061", "ghl-000062", "ghl-000063", "ghl-000067", "ghl-000068", "ghl-000069", "ghl-000070", "ghl-000071", "ghl-000073", "ghl-000074", "ghl-000075", "ghl-000076", "ghl-000077", "ghl-000078", "ghl-000079", "ghl-000080", "ghl-000081", "ghl-000082", "ghl-000083", "ghl-000084", "ghl-000085", "ghl-000086", "ghl-000087", "ghl-000088", "ghl-000089", "ghl-000090", "ghl-000091", "ghl-000092", "ghl-000093", "ghl-000094", "ghl-000095", "ghl-000096", "ghl-000097", "ghl-000098", "ghl-000099", "ghl-000100", "ghl-000101", "ghl-000102", "ghl-000103", "ghl-000104", "ghl-000105", "ghl-000106", "ghl-000107", "ghl-000108", "ghl-000109", "ghl-000110", "ghl-000111", "ghl-000112", "ghl-000113", "ghl-000114", "ghl-000115", "ghl-000116", "ghl-000117", "ghl-000118", "ghl-000120", "ghl-000122", "ghl-000123", "ghl-000124", "ghl-000125", "ghl-000126", "ghl-000127"];\ndocument.querySelectorAll(\'details.entry\').forEach(function(e){\n var body=e.querySelector(\'.entry-body\');if(!body||body.querySelector(\'.tail-next\'))return;\n var box=document.createElement(\'div\');box.className=\'tail-next\';\n box.innerHTML=\'<div class="tail-next-title">接着看</div><div class="tail-next-links">\'\n +\'<a href="topics.html">按问题找</a><a href="newcomer.html">新人入口</a><a href="all.html">全部条目</a></div>\';\n body.appendChild(box);});\ndocument.querySelectorAll(\'.cat-item\').forEach(function(it){\n if(it.querySelector(\'.cat-badge\'))return;\n var a=it.querySelector(\'a[href*="#ghl-"]\');if(!a)return;\n var id=a.getAttribute(\'href\').split(\'#\')[1];var tags=[];\n if(V.indexOf(id)>-1)tags.push(\'有视频\');\n if(A.indexOf(id)>-1)tags.push(\'可听\');\n if(!tags.length)return;\n var sp=document.createElement(\'span\');sp.className=\'cat-badge\';sp.textContent=tags.join(\' · \');\n var t=it.querySelector(\'.cat-time\');\n if(t&&t.nextSibling)it.insertBefore(sp,t.nextSibling);else it.appendChild(sp);});\n})();\n\n/* p89 恢复注入表时保留 evideo 点击加载（其余4篇内嵌块仍用） */\n// 文章内嵌视频（evideo）：点击后再加载 YouTube iframe，未点击不请求播放器\ndocument.querySelectorAll(\'.evideo-play\').forEach(function(button){\n button.addEventListener(\'click\',function(){\n  var id=button.getAttribute(\'data-ev\');\n  if(!/^[A-Za-z0-9_-]{11}$/.test(id))return;\n  var frame=document.createElement(\'iframe\');\n  frame.src=\'https://www.youtube.com/embed/\'+id+\'?autoplay=1&playsinline=1\';\n  frame.title=button.getAttribute(\'aria-label\')||\'播放本篇视频\';\n  frame.allow=\'autoplay; encrypted-media; picture-in-picture; fullscreen\';\n  frame.allowFullscreen=true;\n  frame.referrerPolicy=\'strict-origin-when-cross-origin\';\n  frame.style.cssText=\'width:100%;aspect-ratio:16/9;border:0;border-radius:14px;display:block;background:#0a141f\';\n  button.replaceWith(frame);\n });\n});\n'
if 'p106' not in js:
    js += "\n/* p106 播放器切换组 aria-pressed 同步：女声/男声与倍速此前只有视觉 .active，\n   读屏听不到当前选中项。载入时按 .active 初始化，点击后在冒泡阶段复核同组。 */\n(function(){function syncGroup(btns){btns.forEach(function(b){\n b.setAttribute('aria-pressed',String(b.classList.contains('active')));});}\nfunction syncAll(root){syncGroup([].slice.call(root.querySelectorAll('.tts-voice-btn')));\n syncGroup([].slice.call(root.querySelectorAll('.tts-speed')));}\nsyncAll(document);\ndocument.addEventListener('click',function(e){\n var b=e.target.closest?e.target.closest('.tts-voice-btn,.tts-speed'):null;\n if(!b)return;var p=b.closest('.tts-player');if(p)syncAll(p);});})();\n"
js = js.replace("_READIDS_PLACEHOLDER_", json.dumps(sorted(e['id'] for e in _entries)), 1)
(HERE / "main.v5.js").write_text(js, encoding="utf-8", newline="\n")

# 7.5) 全部条目页（10-23 P1）：目录 + 年份/系列/标题筛选 + 阅读时长 + 复制链接
_catalog_items = sorted(_entries, key=lambda e: (e.get('date') or '0000-00-00'), reverse=True)
_series_counts = {}
for _e in _catalog_items:
    _series_counts[_e['series']] = _series_counts.get(_e['series'], 0) + 1
_series_opts = "".join(
    f'<option value="{_html.escape(k, quote=True)}">{_html.escape(k)}（{v}）</option>'
    for k, v in sorted(_series_counts.items(), key=lambda kv: (-kv[1], kv[0])))
_year_btns = '<button type="button" class="cat-year-btn on" data-year="">全部</button>'
for _y in sorted((y for y in _pages if y != 'NODATE'), reverse=True):
    _year_btns += f'<button type="button" class="cat-year-btn" data-year="{_y}">{_y}</button>'
if 'NODATE' in _pages:
    _year_btns += '<button type="button" class="cat-year-btn" data-year="NODATE">未编年</button>'
# p37-2 资料库按年份分组＋每组一句：每组一句为本站自己的话、从该年份篇目提炼的概括句，
# 不贴原文、不编造篇目；分组不改 URL 与锚点结构、不删篇目。文案逐字核对见 verify_p37b.py。
_YEAR_NOTES = {
 '2027': '这一年以元旦跨年直播开场：聊新加坡跨年、敲钟民俗、开光春联与年运卦，把「民俗」和「真正有用的东西」分开讲。',
 '2026': '这一年讲得最密：从看人看局的认知，到修仙、轮回、投胎、改命，再到名人的命运起落，都是拿身边的事把道理讲透。',
 '2025': '这一年多是长谈与答疑：贵人、念经的禁忌、临终、婴灵、算命、教育，问得越具体，答得越实在。',
 '2024': '这一年以访谈为主：太岁、投胎、香包、法器、夫妻与中年危机，边聊边把看不见的规矩讲明白。',
 'NODATE': '没标年份的旧整理与直播答疑：修行自查、箴言、语录、阴债、风水、梦境，想到哪讲到哪，都是能直接拿来用的话。',
}
def _cat_item_html(_e):
    _date = _e['date'] or '未编年'
    _href = _e['page'] + '#' + _e['id']
    _link = 'https://oceanwards.com/' + _href
    _search = _html.escape((_e['title'] + ' ' + _e['series'] + ' ' + _date).lower(), quote=True)
    return (
        '<div class="cat-item" data-year="' + _e['year'] + '" data-series="' + _html.escape(_e['series'], quote=True) +
        '" data-search="' + _search + '">'
        '<span class="cat-date">' + _html.escape(_date) + '</span>'
        '<span class="cat-title"><a href="' + _href + '">' + _html.escape(_e['title']) + '</a></span>'
        '<span class="cat-series">' + _html.escape(_e['series']) + '</span>'
        '<span class="cat-time">' + str(_e['minutes']) + '′</span>'
        '<button type="button" class="cat-copy" data-link="' + _html.escape(_link, quote=True) + '">复制</button></div>')
_cat_rows = []
_year_order = sorted((y for y in _pages if y != 'NODATE'), reverse=True) + (['NODATE'] if 'NODATE' in _pages else [])
for _y in _year_order:
    _gitems = [e for e in _catalog_items if e['year'] == _y]
    assert _gitems, 'empty year group: ' + str(_y)
    assert _y in _YEAR_NOTES, 'year group missing note: ' + str(_y)
    _ylabel = _YEAR_LABEL.get(_y, _y)
    _yhead = _ylabel + ' 年' if _y != 'NODATE' else _ylabel
    _cat_rows.append(
        '<section class="cat-group" data-year="' + str(_y) + '">'
        '<h2 class="cat-group-h">' + _html.escape(_yhead) + ' <span class="cat-group-n">' + str(len(_gitems)) + ' 篇</span></h2>'
        '<p class="cat-group-note">' + _html.escape(_YEAR_NOTES[_y]) + '</p>'
        + "".join(_cat_item_html(e) for e in _gitems) + '</section>')
assert sum(len([e for e in _catalog_items if e['year'] == y]) for y in _year_order) == len(_entries), 'year group total drift'
_catalog_tpl = '''<div class="yearhead"><a class="back" href="index.html">← 返回首页</a>
<h1>全部条目</h1><p>共 __TOTAL__ 篇 · 按标题 / 系列 / 年份筛选</p></div>
<div class="catalog-wrap">
<div class="catalog-controls">
<input id="cat-q" type="search" placeholder="筛选标题或系列… 试试：天眼 / 因果" autocomplete="off" aria-label="筛选条目">
<select id="cat-series" aria-label="按系列筛选"><option value="">全部系列</option>__SERIES__</select>
<div class="cat-years" role="group" aria-label="按年份筛选">__YEARS__</div>
<span class="cat-count" id="cat-count">__TOTAL__ 篇</span>
</div>
<p class="cat-note">时长为按字数估算的阅读时长（约 400 字 / 分钟），不是视频时长。</p>
<div class="cat-list" id="cat-list">__ROWS__</div>
<div class="cat-empty" id="cat-empty" hidden>没有匹配的条目，换个关键词试试。<br><span class="cat-sug-lab">大家常搜：</span>__HOT__</div>
</div>
<script>
(function(){
 var q=document.getElementById('cat-q'), sel=document.getElementById('cat-series');
 var items=[].slice.call(document.querySelectorAll('.cat-item'));
 var count=document.getElementById('cat-count'), empty=document.getElementById('cat-empty');
 var curYear='';
 function apply(){
  var term=(q.value||'').trim().toLowerCase(), sy=sel.value, n=0;
  items.forEach(function(el){
   var ok=(!curYear||el.getAttribute('data-year')===curYear)&&(!sy||el.getAttribute('data-series')===sy)&&(!term||el.getAttribute('data-search').indexOf(term)>-1);
   el.hidden=!ok; if(ok)n++;
  });
  count.textContent=n+' 篇'; empty.hidden=n>0;
  /* p37-2 年份分组：筛后空组整组隐藏、组头计数改为当前可见数 */
  document.querySelectorAll('.cat-group').forEach(function(g){
   var vis=0;g.querySelectorAll('.cat-item').forEach(function(el){if(!el.hidden)vis++;});
   g.hidden=vis===0;
   var cn=g.querySelector('.cat-group-n');if(cn)cn.textContent=vis+' 篇';
  });
 }
 q.addEventListener('input',apply); sel.addEventListener('change',apply);
 [].slice.call(document.querySelectorAll('.cat-year-btn')).forEach(function(b){
  b.addEventListener('click',function(){
   curYear=b.getAttribute('data-year');
   [].slice.call(document.querySelectorAll('.cat-year-btn')).forEach(function(x){x.classList.toggle('on',x===b);});
   apply();
  });
 });
 [].slice.call(document.querySelectorAll('#cat-empty .cat-sug')).forEach(function(b){
  b.addEventListener('click',function(){
   q.value=b.getAttribute('data-q');sel.value='';curYear='';
   [].slice.call(document.querySelectorAll('.cat-year-btn')).forEach(function(x){x.classList.toggle('on',x.getAttribute('data-year')==='');});
   apply();q.focus();
  });
 });
 var sp=new URLSearchParams(location.search), qq=sp.get('q'), ss=sp.get('series'), yy=sp.get('year');
 if(qq)q.value=qq; if(ss)sel.value=ss;
 if(yy){curYear=yy;[].slice.call(document.querySelectorAll('.cat-year-btn')).forEach(function(x){x.classList.toggle('on',x.getAttribute('data-year')===yy);});}
 apply();
 [].slice.call(document.querySelectorAll('.cat-copy')).forEach(function(b){
  b.addEventListener('click',function(){
   var link=b.getAttribute('data-link');
   function done(){b.textContent='已复制';setTimeout(function(){b.textContent='复制';},1200);}
   function fallback(){var t=document.createElement('textarea');t.value=link;document.body.appendChild(t);t.select();try{document.execCommand('copy');done();}catch(e){}t.remove();}
   if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(link).then(done,fallback);}else{fallback();}
  });
 });
})();
</script>'''
# p9：目录筛选无结果时的出路——热词取标题/系列里真实有命中的前 6 个（构建期算好，点即填词并清空系列/年份筛选）
_HOTW = ['修行','因果','福报','轮回','孩子','菩萨','鬼','投胎','灵魂','事业','父母','健康','去世','财运','婚姻','天眼','超度','阴债','烧纸','风水','祖先','冤亲','改命','做梦']
_cat_hot = [w for w in _HOTW if any(w in (_e['title'] + ' ' + _e['series']) for _e in _catalog_items)][:6]
_cat_hot_html = ''.join(f'<button type="button" class="cat-sug" data-q="{_html.escape(w, quote=True)}">{_html.escape(w)}</button>' for w in _cat_hot)
_catalog_body = (_catalog_tpl.replace('__TOTAL__', str(len(_entries)))
                 .replace('__SERIES__', _series_opts)
                 .replace('__YEARS__', _year_btns)
                 .replace('__HOT__', _cat_hot_html)
                 .replace('__ROWS__', "".join(_cat_rows)))

_HOME_DESC = ("归海录：志远行空的日常分享与 YouTube 视频讲法合集——每一段语音，一个故事，"
              "一个道理，润物无声。按时间倒序，持续更新。")
_HOME_TITLE = "📿 归海录 · 志远行空"
# Version homepage assets so returning visitors do not reuse pre-card CSS/JS.
import hashlib
_home_html = _render_page("index.html", _HOME_TITLE, _HOME_DESC, _home_body)
for _asset in ("style.v5.css", "main.v5.js"):
    _version = hashlib.sha256((HERE / _asset).read_bytes()).hexdigest()[:12]
    _home_html = _home_html.replace('"' + _asset + '"', '"' + _asset + '?v=' + _version + '"')
(HERE / "index.html").write_text(_home_html, encoding="utf-8", newline="\n")
print(f"OK: index.html {(HERE/'index.html').stat().st_size} B")

def _collection_body(title, eyebrow, description, cards, renderer):
    return ('<div class="yearhead"><a class="back" href="index.html">← 返回首页</a>'
            '<h1>' + _html.escape(title) + '</h1><p>' + _html.escape(description) + '</p></div>'
            '<section class="home-videos collection-page" aria-label="' + _html.escape(title, quote=True) + '">'
            '<div class="gallery-heading"><div><p class="reading-label">' + _html.escape(eyebrow) + '</p><h2>' + _html.escape(title) + '</h2></div>'
            '<a href="index.html">返回首页 ↗</a></div><div class="video-grid">' + (''.join(renderer(c) for c in cards) if cards else '<p>这里将陆续收录中文分享，先去首页看看其他内容。</p>') + '</div></section>')

def _write_versioned_collection(filename, title, description, body):
    page = _render_page(filename, title + ' · 归海录', description, body, compact=True)
    for asset in ("style.v5.css", "main.v5.js"):
        version = hashlib.sha256((HERE / asset).read_bytes()).hexdigest()[:12]
        page = page.replace('"' + asset + '"', '"' + asset + '?v=' + version + '"')
    (HERE / filename).write_text(page, encoding="utf-8", newline="\n")
    print(f"OK: {filename} {(HERE / filename).stat().st_size} B")

_write_versioned_collection("vibe.html", "换个角度看人生", "中文知识动画，按发布时间倒序。",
                           _collection_body("换个角度看人生", "精选专栏 · 人生观察", "共 " + str(len(_all_vibe_cards)) + " 条 · 按发布时间倒序", _all_vibe_cards, _vibe_card))
_write_versioned_collection("clips.html", "志远行空原声精选", "志远行空原声视频选段，按发布时间倒序。",
                           _collection_body("志远行空原声精选", "精选专栏 · 志远行空原声", "共 " + str(len(_all_video_cards)) + " 条 · 按发布时间倒序", _all_video_cards, _video_card))

(HERE / "all.html").write_text(
    _render_page("all.html", "📚 全部条目 · 归海录", f"归海录全部 {len(_entries)} 篇：按标题、系列、年份筛选，含阅读时长与复制链接。",
                 _catalog_body, compact=True, ld_items=_catalog_items),
    encoding="utf-8", newline="\n")
print(f"OK: all.html {(HERE/'all.html').stat().st_size} B ({len(_entries)} 条)")

# 新人前门：由构建生成新人入口页与 10 篇试点新人页（不手写生成页）。
(HERE / "newcomer.html").write_text(
    _render_page("newcomer.html", "新人入口 · 归海录", "看完志远行空视频后的下一站：10 篇试点新人页，每页约 3 分钟。",
                 _newcomer_index_body()),
    encoding="utf-8", newline="\n")
print(f"OK: newcomer.html {(HERE/'newcomer.html').stat().st_size} B")
for _i, _p in enumerate(_NEWCOMER_PAGES):
    _fn = f"newcomer-{_i + 1:02d}.html"
    (HERE / _fn).write_text(
        _render_page(_fn, f"{_p['title']} · 新人页 · 归海录", f"新人页：{_p['title']}（{_p['date']}），约 3 分钟。",
                     _newcomer_page_body(_p)),
        encoding="utf-8", newline="\n")
    print(f"OK: {_fn} {(HERE/_fn).stat().st_size} B")

for _y, _items in _pages.items():
    _label = _YEAR_LABEL.get(_y, _y)
    _fn = _page_for_year(_y)
    _title = f"📿 归海录 · {_label} · 志远行空"
    _desc = f"归海录 · {_label}：志远行空的日常分享与 YouTube 视频讲法合集，共 {len(_items)} 篇。"
    (HERE / _fn).write_text(
        _render_page(_fn, _title, _desc, _year_bodies[_y], compact=True, ld_items=_items),
        encoding="utf-8", newline="\n")
    print(f"OK: {_fn} {(HERE/_fn).stat().st_size} B ({len(_items)} 条)")

# 离线单文件版：全集单页 + 内联 CSS/JS/索引（file:// 可搜索）
try:
    _off = _render_page("归海录_离线版.html", _HOME_TITLE, _HOME_DESC, _offline_body, inline=True, noindex=True)
    # 离线版图片走在线链接：feishu 原链 → 站点已镜像的公开图（未命中则保留原链回落）
    _resolved = 0
    for _tok in dict.fromkeys(re.findall(r'https://feishu\.cn/file/([A-Za-z0-9]+)', _off)):
        _stem = hashlib.sha256(_tok.encode('ascii')).hexdigest()[:20]
        _cand = [p for p in (HERE / "media").glob(_stem + '.*')
                 if p.suffix.lower() in {'.png', '.jpg', '.jpeg', '.webp', '.gif'}]
        if len(_cand) == 1:
            _off = _off.replace('https://feishu.cn/file/' + _tok,
                                'https://oceanwards.com/media/' + _cand[0].name)
            _resolved += 1
    (HERE / "归海录_离线版.html").write_text(_off, encoding="utf-8", newline="\n")
    print(f"OK: 归海录_离线版.html {(HERE/'归海录_离线版.html').stat().st_size} B | 在线图 {_resolved} 张")
except Exception as e:
    _note("WARN 离线版生成失败: %r" % (e,))
    print("WARN: 归海录_离线版.html 生成失败:", e)
print(f"OK: style.v5.css {(HERE/'style.v5.css').stat().st_size} B | main.v5.js {(HERE/'main.v5.js').stat().st_size} B")

# 7) SEO / 分享辅助文件（10-22 P0）：favicon / manifest / robots / sitemap / 404 / Atom feed
_FAVICON_SVG = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<rect width="64" height="64" rx="12" fill="#8c1f28"/>
<text x="32" y="44" text-anchor="middle" font-family="serif" font-size="36" fill="#fff6e9">归</text>
</svg>
'''
(HERE / "favicon.svg").write_text(_FAVICON_SVG, encoding="utf-8", newline="\n")
_MANIFEST = {
    "name": "归海录 · 志远行空",
    "short_name": "归海录",
    "description": _HOME_DESC,
    "start_url": "./",
    "display": "standalone",
    "background_color": "#0f1a2b",
    "theme_color": "#0f1a2b",
    "lang": "zh-CN",
    "icons": [{"src": "favicon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any"}],
}
(HERE / "manifest.json").write_text(
    json.dumps(_MANIFEST, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
(HERE / "robots.txt").write_text(
    "User-agent: *\nAllow: /\n\nSitemap: https://oceanwards.com/sitemap.xml\n",
    encoding="utf-8", newline="\n")

def _page_lastmod(items):
    ds = [e["date"] for e in items if re.fullmatch(r"20\d{2}-\d{2}-\d{2}", e.get("date") or "")]
    return max(ds) if ds else _latest_date

_sitemap_urls = [("https://oceanwards.com/", _latest_date, "weekly", "1.0"),
                 ("https://oceanwards.com/all.html", _latest_date, "weekly", "0.9")]
for _y in sorted(_pages, key=lambda y: (y == "NODATE", -int(y) if re.fullmatch(r"20\d{2}", str(y)) else 0)):
    _fn = _page_for_year(_y)
    _sitemap_urls.append((("https://oceanwards.com/" + _fn), _page_lastmod(_pages[_y]), "monthly", "0.8"))
# p83: 板块/主题/新人/切片页一并入 sitemap（此前只有首页+全部+年份页，搜索引擎找不到板块入口）
for _fn, _cf, _pr in [("board1.html", "weekly", "0.8"), ("board2.html", "weekly", "0.8"),
                      ("board3.html", "weekly", "0.8"), ("board4.html", "weekly", "0.8"),
                      ("topics.html", "weekly", "0.8"), ("newcomer.html", "monthly", "0.7"),
                      # p109: 新人路线 10 个子页一并入 sitemap
                      ("newcomer-01.html", "monthly", "0.6"), ("newcomer-02.html", "monthly", "0.6"), ("newcomer-03.html", "monthly", "0.6"), ("newcomer-04.html", "monthly", "0.6"), ("newcomer-05.html", "monthly", "0.6"), ("newcomer-06.html", "monthly", "0.6"), ("newcomer-07.html", "monthly", "0.6"), ("newcomer-08.html", "monthly", "0.6"), ("newcomer-09.html", "monthly", "0.6"), ("newcomer-10.html", "monthly", "0.6"),
                      ("clips.html", "weekly", "0.7"), ("vibe.html", "monthly", "0.6")]:
    _sitemap_urls.append((("https://oceanwards.com/" + _fn), _latest_date, _cf, _pr))
_sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for _loc, _lm, _cf, _pr in _sitemap_urls:
    _lm_tag = f"<lastmod>{_html.escape(_lm)}</lastmod>" if _lm else ""
    _sitemap.append(f"<url><loc>{_html.escape(_loc)}</loc>{_lm_tag}<changefreq>{_cf}</changefreq><priority>{_pr}</priority></url>")
_sitemap.append("</urlset>")
(HERE / "sitemap.xml").write_text("\n".join(_sitemap) + "\n", encoding="utf-8", newline="\n")

_404_body = ('<div class="yearhead"><a class="back" href="index.html">← 返回首页</a>'
             '<h1>404</h1><p>这个页面不存在，或链接已失效。</p></div>'
             '<div class="intro"><p class="intro-copy">可以试试：<a href="index.html">首页</a>'
             ' · <a href="index.html#firsttime">从问题入口出发</a> · 用上方搜索找一篇。</p></div>')
# A custom 404 may be served on any nested path. Keep in-page fragments local.
_404_html = _render_page("404.html", "页面不存在 · 归海录", "这个页面不存在，或链接已失效。",
                         _404_body, compact=True, noindex=True)
_404_html = re.sub('(\\b(?:href|src)=")(?=[^/#][^":]*")', r'\g<1>/', _404_html)
(HERE / "404.html").write_text(_404_html, encoding="utf-8", newline="\n")

# 反馈页（A 方案：无后端、无第三方；复制模板后发微信/Lark）
_FEEDBACK_BODY = '''<div class="yearhead"><a class="back" href="index.html">← 返回首页</a>
<h1>反馈 / 报错</h1><p>错字、链接失效、搜索找不到，或对站点有建议 · 复制后发微信/Lark 即可</p></div>
<div class="feedback-wrap"><div class="feedback-card">
<div class="fld"><label for="fb-type">类型</label><select id="fb-type">
<option>内容纠错</option><option>搜索无结果</option><option>功能建议</option><option>其他</option>
</select></div>
<div class="fld"><label for="fb-title">文章标题 / 搜索词</label><input id="fb-title" type="text" placeholder="例：脑海像滴了清凉油 / 搜索：怎么改命"></div>
<div class="fld"><label for="fb-page">页面链接（可选）</label><input id="fb-page" type="text" placeholder="从浏览器地址栏复制"></div>
<div class="fld"><label for="fb-detail">详情</label><textarea id="fb-detail" placeholder="错字请写原文和正确写法；搜索问题请写你想找的内容。"></textarea>
<p class="hint">不会自动提交；点“复制反馈内容”后，粘贴到微信/Lark 发给志远行空或归海群。</p></div>
<div class="fld"><label for="fb-contact">联系方式（可选）</label><input id="fb-contact" type="text" placeholder="Lark / 微信，方便回复"></div>
<div class="feedback-actions"><button type="button" id="fb-copy">复制反馈内容</button><button type="button" id="fb-clear" class="secondary">清空</button></div>
<p class="feedback-status" id="fb-status"></p>
</div></div>
<script>
(function(){
 var p=new URLSearchParams(location.search);
 var type=p.get('type')||'', q=p.get('q')||'', t=p.get('title')||'';
 if(type==='search'||q){document.getElementById('fb-type').value='搜索无结果';}
 if(q){document.getElementById('fb-title').value='搜索：'+q;}
 else if(t){document.getElementById('fb-title').value=t;}
 var page=p.get('page')||'';if(page){document.getElementById('fb-page').value=page;}
 var st=document.getElementById('fb-status');
 function v(id){return (document.getElementById(id).value||'').trim();}
 function text(){
  var lines=['【归海录反馈】','类型：'+v('fb-type'),'标题/搜索词：'+v('fb-title')];
  if(v('fb-page'))lines.push('页面：'+v('fb-page'));
  lines.push('详情：'+v('fb-detail'));
  if(v('fb-contact'))lines.push('联系方式：'+v('fb-contact'));
  return lines.join('\\n');
 }
 function ok(){st.textContent='已复制。请粘贴到微信/Lark 发给志远行空或归海群。';window.ghlTrack('feedback_copy',{type:v('fb-type')});}
 function fail(){
  var ta=document.createElement('textarea');ta.value=text();document.body.appendChild(ta);ta.select();
  try{document.execCommand('copy');ok();}catch(e){st.textContent='复制失败，请手动选择文本复制。';}
  ta.remove();
 }
 document.getElementById('fb-copy').addEventListener('click',function(){
  var tx=text();
  if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(tx).then(ok,fail);}else{fail();}
 });
 document.getElementById('fb-clear').addEventListener('click',function(){
  ['fb-title','fb-page','fb-detail','fb-contact'].forEach(function(id){document.getElementById(id).value='';});
  st.textContent='';
 });
})();
</script>'''
(HERE / "feedback.html").write_text(
    _render_page("feedback.html", "反馈 / 报错 · 归海录", "发现错字、链接失效或搜索找不到，复制反馈内容发给志远行空。",
                 _FEEDBACK_BODY, compact=True, noindex=True),
    encoding="utf-8", newline="\n")

def _atom_dt(d):
    return (d or _latest_date or "2026-10-22") + "T00:00:00+08:00"
_feed_items = _entries[:20]
_feed_entries = []
for _e in _feed_items:
    _url = f"https://oceanwards.com/{_e['page']}#{_e['id']}"
    _bm = re.search(r'<div class="entry-body">(.*)$', _e['block'], re.S)
    _sum = _plain(_bm.group(1))[:180] if _bm else ""
    _feed_entries.append(
        "<entry><title>" + _html.escape(_plain(_e["title"])) + "</title>"
        + '<link href="' + _html.escape(_url, quote=True) + '"/>'
        + "<id>" + _html.escape(_url) + "</id>"
        + "<updated>" + _atom_dt(_e.get("date")) + "</updated>"
        + "<summary>" + _html.escape(_sum) + "</summary></entry>")
_feed = ('<?xml version="1.0" encoding="utf-8"?>\n'
         '<feed xmlns="http://www.w3.org/2005/Atom">\n'
         '<title>归海录 · 志远行空</title>\n'
         '<subtitle>' + _html.escape(_HOME_DESC) + '</subtitle>\n'
         '<link href="https://oceanwards.com/"/>\n'
         '<link rel="self" href="https://oceanwards.com/feed.xml"/>\n'
         '<id>https://oceanwards.com/</id>\n'
         '<updated>' + _atom_dt(_latest_date) + '</updated>\n'
         '<author><name>志远行空</name></author>\n'
         + "\n".join(_feed_entries) + '\n</feed>\n')
(HERE / "feed.xml").write_text(_feed, encoding="utf-8", newline="\n")
print(f"OK: SEO 辅助文件 favicon/manifest/robots/sitemap/404/feed 已生成（{len(_sitemap_urls)} URL）")

# Build the reading front after the original library.
import runpy
runpy.run_path(str(HERE / "build_reading_front.py"), run_name="__main__")
