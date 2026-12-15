#!/usr/bin/env python3
"""Собирает каталог с asiaverten.com в public/catalog.json и сжимает фото в WebP.

Запуск:  python3 -I scripts/sync.py [--refresh]
  --refresh  скачать страницы заново (иначе берутся из кэша scripts/.cache)

Нужен cwebp (brew install webp). Без внешних Python-зависимостей.
"""
import html
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, 'scripts', '.cache')
PAGES = os.path.join(CACHE, 'pages')
ORIG = os.path.join(CACHE, 'img')
OUT_IMG = os.path.join(ROOT, 'public', 'img')
OUT_JSON = os.path.join(ROOT, 'public', 'catalog.json')
BASE = 'https://asiaverten.com'
UA = {'User-Agent': 'Mozilla/5.0 (catalog-sync)'}
REFRESH = '--refresh' in sys.argv

THUMB_W = 520      # ширина превью в карточке (2x для ~260px)
LARGE_W = 1200     # ширина фото в галерее
MAX_GALLERY = 12

SECTIONS = [
    ('products', 'Модели', 'product'),
    ('lessons', 'Мастер-классы', 'lesson'),
    ('books', 'Книги', 'book'),
    ('ebooks', 'Электронные книги', 'ebook'),
    ('online-lessons', 'Курсы авторского кружева', 'onlinelesson'),
]
TYPE_TO_SECTION = {t: s for s, _, t in SECTIONS}
ITEM_RE = re.compile(r'https://asiaverten\.com/(product|book|ebook|lesson|onlinelesson)/([^"#?]+)')


def fetch(url, binary=False):
    req = urllib.request.Request(urllib.parse.quote(url, safe=':/?=&%'), headers=UA)
    err = None
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read()
            return data if binary else data.decode('utf-8', 'replace')
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(2)
    raise RuntimeError(f'{url}: {err}')


def page(path):
    fn = os.path.join(PAGES, re.sub(r'[^a-zA-Z0-9]+', '_', path) + '.html')
    if os.path.exists(fn) and not REFRESH:
        return open(fn, encoding='utf-8').read()
    h = fetch(BASE + path)
    open(fn, 'w', encoding='utf-8').write(h)
    return h


def main_part(h):
    a, b = h.find('<main'), h.find('</main>')
    return h[a:b] if a >= 0 else ''


def to_text(s):
    s = re.sub(r'<(script|style|iframe)[^>]*>.*?</\1>', '', s, flags=re.S)
    s = re.sub(r'<br\s*/?>', '\n', s)
    s = re.sub(r'</(p|h\d|li|div|tr)>', '\n', s)
    s = re.sub(r'<li[^>]*>', '• ', s)
    s = re.sub(r'<[^>]+>', '', s)
    s = html.unescape(s).replace('\r', '')
    s = re.sub(r'[ \t\xa0]+', ' ', s)
    lines = [ln.strip() for ln in s.split('\n')]
    s = '\n'.join(lines)
    return re.sub(r'\n{3,}', '\n\n', s).strip()


def clean_title(t):
    t = re.sub(r'\s+', ' ', t).strip()
    # «Книга «Книга "Искушение"»» -> «Книга "Искушение"»
    m = re.match(r'^(Книга|Электронная книга) «(.*)»$', t)
    if m and re.match(r'(?i)(книга|журнал)\b', m.group(2)):
        return m.group(2)
    return t


def crawl():
    os.makedirs(PAGES, exist_ok=True)
    home = page('/')
    cats = []
    for slug, name in re.findall(r'<a href="https://asiaverten\.com/cat/([^"]+)">([^<]+)</a>', home):
        if slug not in [c['slug'] for c in cats]:
            cats.append({'slug': slug, 'name': html.unescape(name).strip(), 'section': None})

    order = {}      # key -> позиция в выдаче сайта
    cat_of = {}     # key -> slug категории по листингу
    listings = [('/section/' + s, None) for s, _, _ in SECTIONS] + [('/cat/' + c['slug'], c) for c in cats]
    for path, cat in listings:
        n = 1
        while True:
            m = main_part(page(path + (f'?page={n}' if n > 1 else '')))
            for typ, slug in ITEM_RE.findall(m):
                key = (typ, slug)
                order.setdefault(key, len(order))
                if cat:
                    cat_of.setdefault(key, cat['slug'])
                    cat['section'] = cat['section'] or TYPE_TO_SECTION[typ]
            pages = [int(x) for x in re.findall(r'[?&]page=(\d+)', m)]
            if pages and n < max(pages):
                n += 1
            else:
                break

    def parse(key):
        typ, slug = key
        m = main_part(page(f'/{typ}/{slug}'))
        if not m:
            return None
        g = lambda p: (re.search(p, m, re.S) or [None, None])[1]  # noqa: E731
        title = clean_title(html.unescape(re.sub(r'<[^>]+>', '', g(r'<h1 class="content-title">(.*?)</h1>') or '')))
        price_raw = to_text(g(r'<div class="item-price"[^>]*>(.*?)</div>') or '')
        pm = re.search(r'([\d\s]+[.,]\d{2}|\d+)\s*(euro|евро|руб|₽|rub)', price_raw, re.I)
        price = None
        if pm:
            price = {'amount': float(pm.group(1).replace(' ', '').replace(',', '.')),
                     'currency': 'EUR' if pm.group(2).lower() in ('euro', 'евро') else 'RUB'}
        status = 'example' if 'Пример' in price_raw else ('free' if price and price['amount'] == 0 else 'sale')
        sold = re.search(r'\s*\(?\s*(товар\s+)?распродан[^)]*\)?', title, re.I)
        if sold:
            title = (title[:sold.start()] + title[sold.end():]).strip()
            status = 'soldout'
        cat = g(r'Категория: <a href="https://asiaverten\.com/cat/([^"]+)"') or cat_of.get(key)
        main_img = g(r'<img src="([^"]+)" alt="" class="img-fluid page-image-(?:base|bordered)"')
        large = list(dict.fromkeys(re.findall(r'(?:href|src)="(?:https://asiaverten\.com)?(/images/images/large/[^"]+)"', m)))
        if main_img:
            main_large = re.sub(r'/images/images/thumbs(-square)?/', '/images/images/large/', main_img)
            large = [main_large] + [x for x in large if x != main_large]
        content = (g(r'<div class="col-xs-12 content-text[^"]*">(.*?)<p>Читайте <a')
                   or g(r'<div class="col-xs-12 content-text[^"]*">(.*?)</div>\s*<div class="col-xs-12">') or '')
        content = re.sub(r'<p class="author-warning">.*?</p>', '', content, flags=re.S)
        return {
            'id': f'{typ}/{slug}',
            'type': typ,
            'section': TYPE_TO_SECTION[typ],
            'category': cat,
            'title': title,
            'price': price,
            'status': status,
            'date': g(r'Дата создания: ([\d/]+)'),
            'url': f'{BASE}/{typ}/{slug}',
            'description': to_text(content),
            'videos': list(dict.fromkeys(re.findall(r'youtube\.com/embed/([\w-]+)', m))),
            '_large': large[:MAX_GALLERY],
            '_order': order[key],
        }

    with ThreadPoolExecutor(4) as ex:
        items = [x for x in ex.map(parse, order) if x]
    items.sort(key=lambda x: x['_order'])
    return cats, items


def img_name(src):
    return re.sub(r'[^a-zA-Z0-9.-]+', '_', os.path.basename(src)).rsplit('.', 1)[0]


def image_size(path):
    out = subprocess.run(['sips', '-g', 'pixelWidth', '-g', 'pixelHeight', path],
                         capture_output=True, text=True).stdout
    w = re.search(r'pixelWidth: (\d+)', out)
    h = re.search(r'pixelHeight: (\d+)', out)
    return (int(w.group(1)), int(h.group(1))) if w and h else (0, 0)


def webp(src_file, dst, width, quality):
    w, h = image_size(src_file)
    if not os.path.exists(dst):
        args = ['cwebp', '-quiet', '-mt', '-q', str(quality), '-metadata', 'none']
        if w > width:
            args += ['-resize', str(width), '0']
        subprocess.run(args + [src_file, '-o', dst], check=True)
    if w > width:
        h, w = round(h * width / w), width
    return w, h


MINI_W = 160      # миниатюра в ленте под фото (2x для ~72px)


def add_mini(entry):
    """Миниатюра для ленты под фото: делается из готовой большой WebP."""
    src = os.path.join(ROOT, 'public', entry['src'])
    mini = entry['src'][:-len('.webp')] + '.s.webp'
    dst = os.path.join(ROOT, 'public', mini)
    if not os.path.exists(dst):
        subprocess.run(['cwebp', '-quiet', '-q', '68', '-metadata', 'none', '-resize', str(MINI_W), '0', src, '-o', dst],
                       check=True)
    entry['s'] = mini
    return entry


def process_images(items):
    os.makedirs(ORIG, exist_ok=True)
    os.makedirs(OUT_IMG, exist_ok=True)

    def one(src):
        name = img_name(src)
        orig = os.path.join(ORIG, os.path.basename(src))
        try:
            if not os.path.exists(orig) or os.path.getsize(orig) == 0:
                data = fetch(BASE + src, binary=True)
                with open(orig, 'wb') as f:
                    f.write(data)
            return src, name, orig
        except Exception as e:  # noqa: BLE001
            print('  ! фото не скачалось', src, e)
            return src, name, None

    srcs = list(dict.fromkeys(s for it in items for s in it['_large']))
    print(f'Фото: {len(srcs)}')
    with ThreadPoolExecutor(6) as ex:
        got = {s: (n, o) for s, n, o in ex.map(one, srcs)}

    def conv(item):
        gallery = []
        for src in item['_large']:
            name, orig = got[src]
            if not orig:
                continue
            try:
                w, h = webp(orig, os.path.join(OUT_IMG, f'{name}.webp'), LARGE_W, 74)
                if 'thumb' not in item:
                    tw, th = webp(orig, os.path.join(OUT_IMG, f'{name}.t.webp'), THUMB_W, 70)
                    item['thumb'] = {'src': f'img/{name}.t.webp', 'w': tw, 'h': th}
            except subprocess.CalledProcessError:
                print('  ! фото не конвертировалось', src)
                continue
            entry = {'src': f'img/{name}.webp', 'w': w, 'h': h}
            gallery.append(add_mini(entry))
        item['gallery'] = gallery
        item.setdefault('thumb', None)

    with ThreadPoolExecutor(os.cpu_count() or 4) as ex:
        list(ex.map(conv, items))

    used = {os.path.basename(x['src']) for it in items for x in it['gallery'] + ([it['thumb']] if it['thumb'] else [])}
    used |= {os.path.basename(x['s']) for it in items for x in it['gallery'] if 's' in x}
    for f in os.listdir(OUT_IMG):
        if f not in used:
            os.remove(os.path.join(OUT_IMG, f))


PRICES_CSV = os.path.join(ROOT, 'public', 'prices.csv')
PRICE_COLS = ['id', 'Раздел', 'Название', 'Цена на сайте', 'Моя цена', 'Валюта']


def read_text_any(path):
    raw = open(path, 'rb').read()
    for enc in ('utf-8-sig', 'cp1251'):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode('utf-8', 'replace')


def update_prices_sheet(items):
    """Таблица цен для ручной правки. Колонки «Моя цена» и «Валюта» не перезаписываются."""
    import csv
    import io
    keep = {}
    if os.path.exists(PRICES_CSV):
        text = read_text_any(PRICES_CSV)
        first = text.split('\n', 1)[0]
        delim = ';' if first.count(';') >= first.count(',') else ','
        for row in csv.DictReader(io.StringIO(text), delimiter=delim):
            rid = (row.get('id') or '').strip()
            mine = (row.get('Моя цена') or '').strip()
            cur = (row.get('Валюта') or '').strip()
            if rid and (mine or cur):
                keep[rid] = (mine, cur)

    section_name = {s: n for s, n, _ in SECTIONS}
    section_pos = {s: i for i, (s, _, _) in enumerate(SECTIONS)}
    rows = []
    for it in sorted(items, key=lambda x: section_pos[x['section']]):
        if it['status'] == 'example' or not it['price']:
            site = 'Пример'
        else:
            a = it['price']['amount']
            site = f"{a:g} {it['price']['currency']}".replace('.', ',')
        mine, cur = keep.pop(it['id'], ('', ''))
        rows.append([it['id'], section_name[it['section']], it['title'], site, mine, cur])

    for rid, (mine, _) in keep.items():
        print(f'  ! товара {rid} больше нет на сайте, его цена «{mine}» убрана из таблицы')

    buf = io.StringIO()
    w = csv.writer(buf, delimiter=';', lineterminator='\r\n')
    w.writerow(PRICE_COLS)
    w.writerows(rows)
    # BOM — чтобы Excel сразу открыл кириллицу правильно
    with open(PRICES_CSV, 'w', encoding='utf-8-sig', newline='') as f:
        f.write(buf.getvalue())
    print(f'Таблица цен: {PRICES_CSV} (правок сохранено: {sum(1 for r in rows if r[4] or r[5])})')


def main():
    print('Обхожу сайт…')
    cats, items = crawl()
    print(f'Позиций: {len(items)}')
    process_images(items)
    for it in items:
        it.pop('_large')
        it.pop('_order')
    sections = []
    for slug, name, _ in SECTIONS:
        sections.append({
            'slug': slug,
            'name': name,
            'categories': [{'slug': c['slug'], 'name': c['name']} for c in cats if c['section'] == slug],
        })
    data = {
        'updatedAt': time.strftime('%Y-%m-%d'),
        'source': BASE,
        'sections': sections,
        'items': items,
    }
    with open(OUT_JSON, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
    print(f'Готово: {OUT_JSON} ({os.path.getsize(OUT_JSON) // 1024} КБ)')
    update_prices_sheet(items)


if __name__ == '__main__':
    main()
