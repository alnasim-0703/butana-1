#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Static site generator for the Al-Butana University rebuild.
Reads data/pages.json + data/posts.json (fetched from the site's public REST proxy),
writes a fast, light, RTL Arabic static site to dist/.
"""
import json, re, os, shutil, html, datetime
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, 'data')
DIST = os.path.join(ROOT, 'dist')
ASSETS = os.path.join(ROOT, 'assets_src')

MONTHS = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']

pages = {p['id']: p for p in json.load(open(os.path.join(DATA, 'pages.json')))}
posts = json.load(open(os.path.join(DATA, 'posts.json')))
posts.sort(key=lambda p: p['date'], reverse=True)

# ---------------------------------------------------------------- page map
# id -> (path, arabic title, menu section)
PAGES = {
    103:  ('about/', 'عن الجامعة', 'main'),
    39:   ('president/', 'مدير الجامعة', 'top'),
    43:   ('vice-president/', 'وكيل الجامعة', 'top'),
    45:   ('legal-advisor/', 'المستشار القانوني', 'top'),
    47:   ('former-presidents/', 'مدراء الجامعة السابقين', 'top'),
    51:   ('former-vice-presidents/', 'الوكلاء السابقون', 'top'),
    53:   ('admin/environment/', 'إدارة البيئة', 'special'),
    55:   ('admin/health-services/', 'إدارة الخدمات الصحية', 'special'),
    61:   ('admin/guards/', 'إدارة الحرس الجامعي', 'special'),
    65:   ('admin/media/', 'إدارة الإعلام والعلاقات العامة', 'special'),
    67:   ('admin/hr/', 'إدارة الموارد البشرية', 'central'),
    69:   ('admin/engineering/', 'الإدارة الهندسية', 'central'),
    73:   ('admin/services/', 'إدارة الخدمات', 'central'),
    75:   ('admin/finance/', 'الإدارة المالية', 'central'),
    646:  ('admin/it-center/', 'مركز تقنية المعلومات', 'central'),
    83:   ('deanships/students-affairs/', 'عمادة شؤون الطلاب', 'deanships'),
    765:  ('deanships/scientific-research/', 'عمادة البحث العلمي والنشر والترجمة', 'deanships'),
    1088: ('deanships/quality/', 'عمادة الجودة والتطوير', 'deanships'),
    87:   ('secretariat/scientific-affairs/', 'أمانة الشؤون العلمية', 'secretariat'),
    762:  ('secretariat/libraries/', 'أمانة المكتبات', 'secretariat'),
    617:  ('colleges/graduate-studies/', 'كلية الدراسات العليا', 'colleges'),
    615:  ('colleges/sharia-law/', 'كلية الشريعة والقانون', 'colleges'),
    613:  ('colleges/computer-science/', 'كلية علوم الحاسوب', 'colleges'),
    611:  ('colleges/management-economics/', 'كلية علوم الإدارة والاقتصاد', 'colleges'),
    609:  ('colleges/education/', 'كلية التربية', 'colleges'),
    607:  ('colleges/veterinary/', 'كلية الطب البيطري', 'colleges'),
    605:  ('colleges/nursing/', 'كلية علوم التمريض', 'colleges'),
    603:  ('colleges/medical-lab/', 'كلية علوم المختبرات الطبية', 'colleges'),
    601:  ('colleges/medicine/', 'كلية الطب', 'colleges'),
    847:  ('training-schools/', 'مدارس التدريب', 'main'),
    1377: ('jobs/', 'التوظيف', 'main'),
    1649: ('journals/', 'المجلات العلمية', 'services'),
    1636: ('elearning/', 'التعليم الإلكتروني', 'services'),
    2201: ('registration/', 'التسجيل الإلكتروني', 'services'),
    1450: ('student-services/', 'الخدمات الإلكترونية للطلاب', 'services'),
}
# url prefix -> new path, for rewriting internal links
LINK_MAP = {}
for pid, (path, title, sec) in PAGES.items():
    link = pages[pid]['link'].rstrip('/')
    LINK_MAP[link] = '/' + path
    LINK_MAP[link + '/'] = '/' + path
LINK_MAP['https://albutana.edu.sd/news'] = '/news/'
LINK_MAP['https://albutana.edu.sd/news/'] = '/news/'
LINK_MAP['https://albutana.edu.sd'] = '/'
LINK_MAP['https://albutana.edu.sd/'] = '/'
for p in posts:
    LINK_MAP[p['link'].rstrip('/')] = f"/news/{p['id']}/"
    LINK_MAP[p['link']] = f"/news/{p['id']}/"

# ---------------------------------------------------------------- cleaner
DROP_CLASSES = ('et_pb_divider', 'et_pb_post', 'et-pb-icon', 'et_pb_top_inside_divider',
                'et_pb_bottom_inside_divider', 'et_pb_social_media_follow')
ALLOW = {'p','h1','h2','h3','h4','h5','h6','ul','ol','li','table','thead','tbody','tr','td','th',
         'a','img','blockquote','pre','strong','b','em','i','u','br','hr','figure','figcaption','iframe'}

def best_src(tag_attrs):
    attrs = dict(tag_attrs)
    srcset = attrs.get('srcset', '')
    cand = []
    for part in srcset.split(','):
        bits = part.strip().split()
        if len(bits) == 2 and bits[1].endswith('w'):
            try:
                cand.append((int(bits[1][:-1]), bits[0]))
            except ValueError:
                pass
    if cand:
        cand.sort()
        under = [c for c in cand if c[0] <= 1200]
        return under[-1][1] if under else cand[0][1]
    return attrs.get('src', '')

class Cleaner(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
        self.skip = 0          # inside dropped element
        self.stack = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get('class', '')
        if self.skip:
            self.skip += 1
            return
        if tag in ('script','style','noscript','span','div','section','article','header','footer','aside'):
            if any(c in cls for c in DROP_CLASSES):
                self.skip = 1
            return  # unwrap containers
        if tag not in ALLOW:
            return
        if tag == 'img':
            src = best_src(attrs)
            if not src or src.startswith('data:'):
                return
            alt = html.escape(a.get('alt',''), quote=True)
            self.out.append(f'<img src="{src}" alt="{alt}" loading="lazy" decoding="async">')
            return
        if tag == 'br':
            self.out.append('<br>')
            return
        if tag == 'hr':
            self.out.append('<hr>')
            return
        if tag == 'a':
            href = a.get('href','').strip()
            if not href or href.startswith('javascript'):
                self.stack.append(None); return
            href = LINK_MAP.get(href.rstrip('/') if href != '/' else href, LINK_MAP.get(href, href))
            if href.startswith('http') and 'albutana.edu.sd' not in href:
                self.out.append(f'<a href="{html.escape(href, quote=True)}" target="_blank" rel="noopener">')
            elif href.startswith('http'):
                self.out.append(f'<a href="{html.escape(href, quote=True)}" target="_blank" rel="noopener">')
            else:
                self.out.append(f'<a href="{html.escape(href, quote=True)}">')
            self.stack.append('a')
            return
        if tag == 'iframe':
            src = a.get('src','')
            if 'youtube' in src or 'youtu.be' in src or 'vimeo' in src:
                self.out.append(f'<iframe src="{html.escape(src, quote=True)}" loading="lazy" allowfullscreen title="video"></iframe>')
                self.stack.append('iframe')
            else:
                self.stack.append(None)
            return
        self.out.append(f'<{tag}>')
        self.stack.append(tag)
    def handle_endtag(self, tag):
        if self.skip:
            self.skip -= 1
            return
        if tag in ('script','style','noscript','span','div','section','article','header','footer','aside'):
            return
        if tag in ('img','br','hr'):
            return
        if self.stack:
            top = self.stack.pop()
            if top is None:
                return
            self.out.append(f'</{top}>')
    def handle_data(self, data):
        if not self.skip:
            self.out.append(html.escape(data, quote=False))

def clean(raw):
    raw = raw.replace('\u00a0', ' ')
    c = Cleaner()
    c.feed(raw)
    out = ''.join(c.out)
    out = re.sub(r'<p>\s*(?:<br>\s*)*</p>', '', out)
    out = re.sub(r'(\s*<br>\s*){3,}', '<br><br>', out)
    return out.strip()

def text_of(raw):
    t = re.sub(r'<[^>]+>', ' ', raw)
    return re.sub(r'\s+', ' ', html.unescape(t)).strip()

def ardate(iso):
    d = datetime.date.fromisoformat(iso[:10])
    return f'{d.day} {MONTHS[d.month-1]} {d.year}'

def esc(s):
    return html.escape(s, quote=False)

# ---------------------------------------------------------------- shell
CSS = open(os.path.join(ROOT, 'style.css')).read() if os.path.exists(os.path.join(ROOT, 'style.css')) else ''

def head(title, desc='', depth=''):
    return f'''<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} | جامعة البطانة</title>
<meta name="description" content="{esc(desc[:160])}">
<link rel="icon" href="/assets/img/cropped-fav.webp">
<script>try{{var p=JSON.parse(localStorage.getItem('ub-ui')||'{{}}');var h=document.documentElement;if(p.theme)h.dataset.theme=p.theme;else if(matchMedia('(prefers-color-scheme:dark)').matches)h.dataset.theme='dark';if(p.font)h.dataset.font=p.font;if(p.motion)h.dataset.motion=p.motion;}}catch(e){{}}</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/style.css">
</head>
<body>
'''

TOPBAR = '''
<div class="tricolor"></div>
<div class="topbar">
  <div class="container topbar-in">
    <div class="tb-item"><svg viewBox="0 0 24 24"><path d="M12 2a7 7 0 0 0-7 7c0 5.2 7 13 7 13s7-7.8 7-13a7 7 0 0 0-7-7zm0 9.5A2.5 2.5 0 1 1 12 6.5a2.5 2.5 0 0 1 0 5z"/></svg> رفاعة، السودان</div>
    <div class="tb-item" dir="ltr"><svg viewBox="0 0 24 24"><path d="M6.6 10.8a15.6 15.6 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.57 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1 11.4 11.4 0 0 0 .57 3.6 1 1 0 0 1-.25 1z"/></svg> +249 91 178 5551</div>
    <div class="tb-item"><svg viewBox="0 0 24 24"><path d="M4 4h16a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zm8 7L4 6v12h16V6z"/></svg> info@albutana.edu.sd</div>
  </div>
</div>
'''

def menu_group(label, items):
    lis = ''.join(f'<li><a href="{h}">{esc(t)}</a></li>' for t, h in items)
    return f'<li class="has-sub"><button class="sub-toggle" aria-expanded="false">{esc(label)}<svg viewBox="0 0 24 24"><path d="M6 9l6 6 6-6"/></svg></button><ul class="sub">{lis}</ul></li>'

NAV = f'''
<header class="site-header" id="siteHeader">
  <div class="container header-in">
    <a class="brand" href="/"><img src="/assets/img/logo2.webp" alt="جامعة البطانة" width="240" height="100"></a>
    <button class="menu-btn" id="menuBtn" aria-label="القائمة"><span></span><span></span><span></span></button>
    <nav class="main-nav" id="mainNav">
      <ul class="nav-list">
        <li><a href="/">الرئيسية</a></li>
        <li><a href="/about/">عن الجامعة</a></li>
        {menu_group('الإدارات والعمادات والأمانات', [
            ('مدير الجامعة','/president/'),('وكيل الجامعة','/vice-president/'),('المستشار القانوني','/legal-advisor/'),
            ('مدراء الجامعة السابقين','/former-presidents/'),('الوكلاء السابقون','/former-vice-presidents/'),
            ('إدارة البيئة','/admin/environment/'),('إدارة الخدمات الصحية','/admin/health-services/'),
            ('إدارة الحرس الجامعي','/admin/guards/'),('إدارة الإعلام والعلاقات العامة','/admin/media/'),
            ('إدارة الموارد البشرية','/admin/hr/'),('الإدارة الهندسية','/admin/engineering/'),
            ('إدارة الخدمات','/admin/services/'),('الإدارة المالية','/admin/finance/'),
            ('مركز تقنية المعلومات','/admin/it-center/'),
            ('عمادة شؤون الطلاب','/deanships/students-affairs/'),
            ('عمادة البحث العلمي والنشر والترجمة','/deanships/scientific-research/'),
            ('عمادة الجودة والتطوير','/deanships/quality/'),
            ('أمانة الشؤون العلمية','/secretariat/scientific-affairs/'),('أمانة المكتبات','/secretariat/libraries/'),
        ])}
        {menu_group('الكليات', [
            ('كلية الطب','/colleges/medicine/'),('كلية الطب البيطري','/colleges/veterinary/'),
            ('كلية علوم التمريض','/colleges/nursing/'),('كلية علوم المختبرات الطبية','/colleges/medical-lab/'),
            ('كلية علوم الحاسوب','/colleges/computer-science/'),
            ('كلية علوم الإدارة والاقتصاد','/colleges/management-economics/'),
            ('كلية التربية','/colleges/education/'),('كلية الشريعة والقانون','/colleges/sharia-law/'),
            ('كلية الدراسات العليا','/colleges/graduate-studies/'),
        ])}
        <li><a href="https://staff.albutana.edu.sd/" target="_blank" rel="noopener">أعضاء هيئة التدريس</a></li>
        {menu_group('الخدمات الإلكترونية', [
            ('التسجيل الإلكتروني','https://students.albutana.edu.sd/'),
            ('البريد الإلكتروني الجامعي','https://login.microsoftonline.com'),
            ('التعليم الإلكتروني','https://elearning.albutana.edu.sd'),
            ('المجلات العلمية','/journals/'),
            ('الخدمات الإلكترونية للطلاب','/student-services/'),
        ])}
        <li><a href="/news/">الأخبار والأنشطة</a></li>
        <li><a href="/jobs/">التوظيف</a></li>
        <li><a class="nav-search" href="/search/" aria-label="بحث"><svg viewBox="0 0 24 24"><path d="M10 2a8 8 0 1 0 4.9 14.3l5 5 1.4-1.4-5-5A8 8 0 0 0 10 2zm0 2a6 6 0 1 1 0 12 6 6 0 0 1 0-12z"/></svg></a></li>
      </ul>
    </nav>
  </div>
</header>
'''

CONTROLS = '''
<button class="ui-fab" id="uiFab" aria-label="خيارات العرض"><svg viewBox="0 0 24 24"><path d="M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zm9 4a7.6 7.6 0 0 0-.1-1.2l2-1.6-2-3.4-2.4 1a8 8 0 0 0-2-1.2L16 3h-4l-.4 2.6a8 8 0 0 0-2.1 1.2l-2.4-1-2 3.4 2 1.6a7.7 7.7 0 0 0 0 2.4l-2 1.6 2 3.4 2.4-1a8 8 0 0 0 2 1.2L12 21h4l.4-2.6a8 8 0 0 0 2.1-1.2l2.4 1 2-3.4-2-1.6c.06-.4.1-.8.1-1.2z"/></svg></button>
<div class="ui-panel" id="uiPanel" hidden>
  <b>خيارات العرض</b>
  <button id="uiTheme"><span>الوضع الليلي</span><i class="sw"></i></button>
  <button id="uiFont"><span>خط أكبر</span><i class="sw"></i></button>
  <button id="uiMotion"><span>تقليل الحركة</span><i class="sw"></i></button>
</div>
'''

FOOTER = '''
<footer class="site-footer">
  <div class="container footer-grid">
    <div class="f-col">
      <img class="f-logo" src="/assets/img/cropped-fav.webp" alt="شعار جامعة البطانة">
      <p class="f-about">جامعة البطانة — الغد الواعد والمستقبل المشرق</p>
      <ul class="f-contact">
        <li>مقر الجامعة: مدينة رفاعة، السودان — ص.ب 200</li>
        <li dir="ltr">+249 91 178 5551</li>
        <li>info@albutana.edu.sd</li>
      </ul>
    </div>
    <div class="f-col">
      <h3>عن الجامعة</h3>
      <ul>
        <li><a href="/about/">عن الجامعة</a></li>
        <li><a href="/president/">كلمة مدير الجامعة</a></li>
        <li><a href="https://staff.albutana.edu.sd/" target="_blank" rel="noopener">أعضاء هيئة التدريس</a></li>
        <li><a href="/jobs/">التوظيف</a></li>
      </ul>
    </div>
    <div class="f-col">
      <h3>مواقع ذات صلة</h3>
      <ul>
        <li><a href="https://mohe.gov.sd" target="_blank" rel="noopener">وزارة التعليم العالي والبحث العلمي</a></li>
        <li><a href="https://students.albutana.edu.sd/" target="_blank" rel="noopener">التسجيل الإلكتروني</a></li>
        <li><a href="https://elearning.albutana.edu.sd" target="_blank" rel="noopener">التعليم الإلكتروني</a></li>
        <li><a href="/journals/">المجلات العلمية</a></li>
      </ul>
    </div>
    <div class="f-col">
      <h3>روابط سريعة</h3>
      <ul>
        <li><a href="/colleges/medicine/">كلية الطب</a></li>
        <li><a href="/colleges/computer-science/">كلية علوم الحاسوب</a></li>
        <li><a href="/colleges/graduate-studies/">كلية الدراسات العليا</a></li>
        <li><a href="/news/">الأخبار والأنشطة</a></li>
      </ul>
    </div>
  </div>
  <div class="f-bottom">
    <div class="container">جامعة البطانة — جميع الحقوق محفوظة © <span id="year">2026</span> · تصميم وتطوير مركز تقنية المعلومات</div>
  </div>
</footer>
''' + CONTROLS + '''
<script src="/assets/app.js" defer></script>
</body>
</html>
'''

# ---------------------------------------------------------------- helpers
def feat(p, size='medium'):
    emb = p.get('_embedded', {})
    fm = emb.get('wp:featuredmedia')
    if not fm:
        return None
    m = fm[0]
    sizes = m.get('media_details', {}).get('sizes', {})
    if size in sizes:
        return sizes[size]['source_url']
    return m.get('source_url')

def excerpt(p, n=140):
    t = text_of(p.get('excerpt', {}).get('rendered', '')) or text_of(p['content']['rendered'])
    return t[:n] + ('…' if len(t) > n else '')

def write(path, content):
    fp = os.path.join(DIST, path)
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    open(fp, 'w').write(content)

def page_hero(title, crumb):
    return f'''<section class="page-hero">
  <div class="container">
    <h1>{esc(title)}</h1>
    <nav class="crumbs"><a href="/">الرئيسية</a> <span>/</span> {esc(crumb)}</nav>
  </div>
</section>
'''

def news_card(p, cls='news-card'):
    img = feat(p)
    im = f'<div class="nc-img"><img src="{img}" alt="" loading="lazy" decoding="async" onerror="this.onerror=null;this.src=\'/assets/img/cropped-fav.webp\';this.parentNode.classList.add(\'nc-noimg\')"></div>' if img else '<div class="nc-img nc-noimg"><img src="/assets/img/cropped-fav.webp" alt="" loading="lazy"></div>'
    return f'''<article class="{cls}">
  <a href="/news/{p['id']}/" class="nc-link">
    {im}
    <div class="nc-body">
      <time>{ardate(p['date'])}</time>
      <h3>{esc(text_of(p['title']['rendered']))}</h3>
      <p>{esc(excerpt(p))}</p>
      <span class="nc-more">قراءة المزيد</span>
    </div>
  </a>
</article>'''

# ---------------------------------------------------------------- build
if os.path.exists(DIST):
    shutil.rmtree(DIST)
os.makedirs(DIST)
os.makedirs(os.path.join(DIST, 'assets', 'img'), exist_ok=True)
for f in os.listdir(ASSETS):
    shutil.copy(os.path.join(ASSETS, f), os.path.join(DIST, 'assets', 'img', f))

# ---- home
home_raw = pages[7]['content']['rendered']
home_html = clean(home_raw)
# keep only the dean-word block: cut before the services blurbs (they are rebuilt below)
_idx = home_html.find('البريد الإلكتروني')
if _idx > 0:
    _cut = home_html.rfind('<h2', 0, _idx)
    if _cut < 0:
        _cut = home_html.rfind('<h3', 0, _idx)
    if _cut > 0:
        home_html = home_html[:_cut]
# split dean photo out for a two-column layout
_m = re.search(r'<img src="([^"]*den-3[^"]*)"[^>]*>', home_html)
if _m:
    dean_photo = '<img src="/assets/img/den-3.webp" alt="مدير الجامعة" loading="lazy" decoding="async">'
    dean_text = home_html.replace(_m.group(0), '')
    dean_text = re.sub(r'<h[1-6][^>]*>[^<]*كلمة السيد مدير الجامعة[^<]*</h[1-6]>', '', dean_text, count=1)
    home_html = ('<div class="dean-grid"><div class="dean-text">' + dean_text +
                 '</div><div class="dean-photo">' + dean_photo + '</div></div>')
latest = posts[:6]
hero_news = posts[:3]

colleges = [(pid, PAGES[pid]) for pid in (601,607,605,603,613,611,609,615,617)]
college_cards = ''
for pid, (path, title, sec) in colleges:
    imgs = re.findall(r'<img src="([^"]+)"', clean(pages[pid]['content']['rendered']))
    cover = imgs[0] if imgs else None
    im = f'<img src="{cover}" alt="" loading="lazy" decoding="async" onerror="this.onerror=null;this.src=\'/assets/img/cropped-fav.webp\'">' if cover else '<img src="/assets/img/cropped-fav.webp" alt="" loading="lazy" class="crest">'
    college_cards += f'''<a class="col-card" href="/{path}">
  <div class="cc-img">{im}</div>
  <h3>{esc(title)}</h3>
</a>'''

services = [
    ('البريد الإلكتروني', 'https://outlook.cloud.microsoft/', 'e-mail-3.png'),
    ('أعضاء هيئة التدريس', 'https://staff.albutana.edu.sd/', 'e-learnning-2.png'),
    ('المجلات العلمية', 'https://ojs.albutana.edu.sd/', 'e-magazine-2.png'),
    ('منصة الطلاب', 'https://students.albutana.edu.sd/', 'e-learnning-2.png'),
    ('المؤتمر العلمي', 'https://conference.albutana.edu.sd/', 'repository.png'),
    ('التعليم الإلكتروني', 'https://elearning.albutana.edu.sd', 'e-learnning-2.png'),
]
svc_cards = ''.join(f'''<a class="svc-card" href="{h}"{' target="_blank" rel="noopener"' if h.startswith('http') else ''}>
  <img src="/assets/img/{ic}" alt="" loading="lazy"><span>{esc(t)}</span></a>''' for t, h, ic in services)

hero_cards = ''.join(news_card(p, 'news-card hero-nc') for p in hero_news)
latest_cards = ''.join(news_card(p) for p in latest)

home = head('جامعة البطانة | الغد الواعد والمستقبل المشرق', 'الموقع الرسمي لجامعة البطانة — رفاعة، السودان') + TOPBAR + NAV + f'''
<section class="hero">
  <div class="hero-bg-word">البطانة</div>
  <div class="container hero-grid">
    <div class="hero-text">
      <span class="hero-kicker">جامعة سودانية — رفاعة</span>
      <h1>جامعة البطانة</h1>
      <p class="tagline">الغد الواعد والمستقبل المشرق</p>
      <p class="hero-sub">جامعة تعنى بالتميز العلمي والبحثي وتطبق قواعد الجودة، وتؤكد الهوية السودانية وموروثاتها العقائدية والثقافية.</p>
      <div class="hero-cta">
        <a class="btn btn-solid" href="/news/">الأخبار والأنشطة</a>
        <a class="btn btn-ghost" href="/about/">تعرف على الجامعة</a>
      </div>
      <div class="hero-mini">
        <div><b>9</b><span>كليات</span></div>
        <div><b>{len(posts)}+</b><span>خبر ونشاط</span></div>
        <div><b>19</b><span>إدارة وعمادة وأمانة</span></div>
      </div>
    </div>
    <div class="hero-badge">
      <span class="badge-ring"></span>
      <img class="hero-crest" src="/assets/img/cropped-fav.webp" alt="شعار جامعة البطانة">
    </div>
  </div>
</section>
<section class="container hero-news">{hero_cards}</section>
<section class="stats">
  <div class="container stats-in">
    <div class="stat"><b data-count="9">0</b><span>كليات</span></div>
    <div class="stat"><b data-count="{len(posts)}">0</b><span>خبر ونشاط</span></div>
    <div class="stat"><b data-count="19">0</b><span>إدارة وعمادة وأمانة</span></div>
    <div class="stat"><b data-count="6">0</b><span>خدمات إلكترونية</span></div>
  </div>
</section>
<section class="section container">
<section class="section container">
  <div class="sec-head"><div><span class="kicker">خدماتنا</span><h2>الخدمات الإلكترونية</h2></div></div>
  <div class="svc-grid rev">{svc_cards}</div>
</section>
<section class="section dean-section">
  <div class="container">
    <div class="sec-head"><div><span class="kicker">رسالة</span><h2>كلمة مدير الجامعة</h2></div></div>
    <div class="home-content rev">{home_html}</div>
  </div>
</section>
<section class="section container">
  <div class="sec-head"><div><span class="kicker">كلياتنا</span><h2>الكليات</h2></div><a class="sec-more" href="/colleges/medicine/">جميع الكليات</a></div>
  <div class="col-grid rev">{college_cards}</div>
</section>
<section class="section container">
  <div class="sec-head"><div><span class="kicker">تابعنا</span><h2>آخر الأخبار والأنشطة</h2></div><a class="sec-more" href="/news/">أرشيف الأخبار</a></div>
  <div class="news-grid rev">{latest_cards}</div>
</section>
''' + FOOTER
write('index.html', home)

# ---- standard pages
for pid, (path, title, sec) in PAGES.items():
    p = pages[pid]
    body = clean(p['content']['rendered'])
    if not body:
        body = '<p class="empty-note">صفحة ' + esc(title) + ' — المحتوى التفصيلي يُحدَّث قريباً.</p>'
    crumbs = {'colleges': 'الكليات', 'admin': 'الإدارات', 'deanships': 'العمادات',
              'secretariat': 'الأمانات', 'top': 'الإدارة العليا'}
    crumb = crumbs.get(sec, title)
    doc = head(title, excerpt(p)) + TOPBAR + NAV + page_hero(title, crumb) + \
          f'<main class="container page-body">{body}</main>' + FOOTER
    write(path + 'index.html', doc)

# ---- news archive
PER = 12
total_pages = (len(posts) + PER - 1) // PER
for i in range(total_pages):
    chunk = posts[i*PER:(i+1)*PER]
    cards = ''.join(news_card(p) for p in chunk)
    pag = ''
    if total_pages > 1:
        links = []
        for n in range(1, total_pages+1):
            href = '/news/' if n == 1 else f'/news/page/{n}/'
            cur = ' class="cur"' if n == i+1 else ''
            links.append(f'<a{cur} href="{href}">{n}</a>')
        pag = '<nav class="pagination">' + ''.join(links) + '</nav>'
    doc = head('الأخبار والأنشطة' + (f' — صفحة {i+1}' if i else ''), 'أخبار وأنشطة جامعة البطانة') + TOPBAR + NAV + \
          page_hero('الأخبار والأنشطة', 'الأخبار والأنشطة') + \
          f'<main class="container"><div class="news-grid archive">{cards}</div>{pag}</main>' + FOOTER
    write(('news/index.html' if i == 0 else f'news/page/{i+1}/index.html'), doc)

# ---- posts
for idx, p in enumerate(posts):
    title = text_of(p['title']['rendered'])
    img = feat(p, 'medium_large') or feat(p)
    hero_img = f'<figure class="post-hero"><img src="{img}" alt=""></figure>' if img else ''
    body = clean(p['content']['rendered'])
    prev_p = posts[idx-1] if idx > 0 else None
    next_p = posts[idx+1] if idx < len(posts)-1 else None
    pn = '<nav class="post-nav">'
    if next_p:
        pn += f'<a class="pn-prev" href="/news/{next_p["id"]}/">← الأقدم: {esc(text_of(next_p["title"]["rendered"])[:60])}</a>'
    if prev_p:
        pn += f'<a class="pn-next" href="/news/{prev_p["id"]}/">الأحدث: {esc(text_of(prev_p["title"]["rendered"])[:60])} →</a>'
    pn += '</nav>'
    related = ''.join(news_card(r) for r in posts[max(0,idx-3):idx+4] if r['id'] != p['id'])[:0]  # skip related for size
    doc = head(title, excerpt(p)) + TOPBAR + NAV + page_hero('الأخبار والأنشطة', title) + f'''
<main class="container post-body">
  <article>
    <h1 class="post-title">{esc(title)}</h1>
    <div class="post-meta"><time>{ardate(p['date'])}</time> · الأخبار والأنشطة</div>
    {hero_img}
    <div class="post-content">{body}</div>
    {pn}
  </article>
</main>
''' + FOOTER
    write(f'news/{p["id"]}/index.html', doc)

# ---- search
index = []
for p in posts:
    index.append({'t': text_of(p['title']['rendered']), 'u': f'/news/{p["id"]}/',
                  'd': ardate(p['date']), 'x': excerpt(p, 110)})
for pid, (path, title, sec) in PAGES.items():
    index.append({'t': title, 'u': '/' + path, 'd': '', 'x': excerpt(pages[pid], 110)})
write('assets/search-index.json', json.dumps(index, ensure_ascii=False))
search_doc = head('بحث', 'البحث في موقع جامعة البطانة') + TOPBAR + NAV + page_hero('بحث في الموقع', 'بحث') + '''
<main class="container">
  <div class="search-box"><input id="q" type="search" placeholder="اكتب كلمة البحث…" autofocus></div>
  <div id="results" class="search-results"></div>
</main>
''' + FOOTER
write('search/index.html', search_doc)

# ---- 404, robots, sitemap
write('404.html', head('الصفحة غير موجودة') + TOPBAR + NAV + page_hero('الصفحة غير موجودة', '404') +
      '<main class="container page-body"><p>عذراً، الصفحة التي تبحث عنها غير موجودة. <a href="/">العودة للرئيسية</a></p></main>' + FOOTER)
write('robots.txt', 'User-agent: *\nAllow: /\nSitemap: /sitemap.xml\n')
sm = ['<url><loc>/</loc></url>'] + [f'<url><loc>/{PAGES[pid][0]}</loc></url>' for pid in PAGES] + \
     [f'<url><loc>/news/{p["id"]}/</loc></url>' for p in posts]
write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(sm) + '</urlset>')

n_files = sum(len(fs) for _, _, fs in os.walk(DIST))
size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(DIST) for f in fs)
print(f'Built {n_files} files, {size/1024/1024:.1f} MB total')
