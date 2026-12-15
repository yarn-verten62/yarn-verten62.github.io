#!/usr/bin/env python3
"""Пряжа: фото с filatimafil.it и копия таблицы остатков.

Запуск:  python3 -I scripts/yarn.py [--refresh]
  --refresh  скачать страницы Mafil заново (иначе берутся из кэша)

Пишет public/yarn.json (пряжа, фото и образцы цветов) и public/stock.csv
(копия Google-таблицы: её сайт покажет, если Google не ответит).
Остатки сайт читает прямо из таблицы при каждом открытии.
"""
import html
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sync import CACHE, ROOT, fetch, webp  # noqa: E402

# Google-таблица остатков (доступ по ссылке «Читатель»)
SHEET_ID = '1BJLeFiIR3UnKTxudMe5wMRLbJUR46K_HADouYq8xwKE'

# Название в таблице → страница пряжи на filatimafil.it → серия.
# Номера цветов у Mafil общие: если у пряжи нет образца цвета, сайт берёт его
# у пряжи той же серии, а если и там нет — у другой серии.
YARNS = [
    ('Egypto 16 Oro', 'egypto-16-oro', 'egypto'),
    ('Egypto 25 Oro', 'egypto-25-oro', 'egypto'),
    ('Cable 8', 'cablerino-8', 'cablerino'),
    ('Cable 5', 'cablerino-5', 'cablerino'),
    ('Cable 3', 'cable-3', 'cablerino'),
]

SITE = 'https://www.filatimafil.it/prodotto/'
PAGES = os.path.join(CACHE, 'mafil')
ORIG = os.path.join(CACHE, 'mafil-img')
OUT_IMG = os.path.join(ROOT, 'public', 'yarn')
# Свои фото цветов: <страница пряжи>-<номер цвета>.jpg, например egypto-16-oro-190.jpg.
# Заменяют образец с сайта Mafil или добавляют цвет, которого там нет.
OWN = os.path.join(ROOT, 'scripts', 'yarn-photos')
OUT_JSON = os.path.join(ROOT, 'public', 'yarn.json')
OUT_CSV = os.path.join(ROOT, 'public', 'stock.csv')
REFRESH = '--refresh' in sys.argv

PHOTO_W, PHOTO_THUMB_W = 1200, 520
SWATCH_W, SWATCH_THUMB_W = 800, 240

FIG_RE = re.compile(r"<figure class='gallery-item'>(.*?)</figure>", re.S)
CODE_RE = re.compile(r'(?<!\d)(\d{2,3})(?!\d)')


def page(slug):
    fn = os.path.join(PAGES, slug + '.html')
    if os.path.exists(fn) and not REFRESH:
        return open(fn, encoding='utf-8').read()
    h = fetch(SITE + slug + '/')
    open(fn, 'w', encoding='utf-8').write(h)
    return h


def color_name(caption, code):
    name = re.sub(r'\s+', ' ', caption.replace(code, ' ')).strip(" -–’'")
    return name[:1].upper() + name[1:].lower() if name else ''


def parse(slug):
    h = page(slug)
    main = re.search(r'<img[^>]*src="([^"]+)"[^>]*class="attachment-large', h)
    photos = [re.sub(r'-\d+x\d+(\.\w+)$', r'\1', main.group(1))] if main else []
    colors = {}
    for fig in FIG_RE.findall(h):
        a = re.search(r"href='([^']+)'", fig)
        cap = re.search(r'<figcaption[^>]*>(.*?)</figcaption>', fig, re.S)
        if not a:
            continue
        text = html.unescape(re.sub(r'<[^>]+>', '', cap.group(1))) if cap else ''
        # Подпись с названием пряжи («EGYPTO 25») — это фото мотка, а не цвет
        code = None if re.search(r'egypt|cabl', text, re.I) else CODE_RE.search(text)
        if code and code.group(1) not in colors:
            colors[code.group(1)] = {'name': color_name(text, code.group(1)), 'url': a.group(1)}
        elif not code and a.group(1) not in photos:
            photos.append(a.group(1))
    return photos, colors


def download(url):
    if os.path.isfile(url):  # своё фото из scripts/yarn-photos
        return url
    fn = os.path.join(ORIG, os.path.basename(url))
    if not os.path.exists(fn) or os.path.getsize(fn) == 0:
        data = fetch(url, binary=True)
        with open(fn, 'wb') as f:
            f.write(data)
    return fn


def convert(url, prefix, width, thumb_w):
    """Скачивает фото и делает две WebP: большую и превью."""
    try:
        orig = download(url)
        name = prefix + '-' + re.sub(r'[^a-zA-Z0-9]+', '_', os.path.basename(url).rsplit('.', 1)[0]).lower()
        # Своё фото заменили новым — пересобираем WebP
        for out in (f'{name}.webp', f'{name}.t.webp'):
            out = os.path.join(OUT_IMG, out)
            if os.path.exists(out) and os.path.getmtime(orig) > os.path.getmtime(out):
                os.remove(out)
        w, h = webp(orig, os.path.join(OUT_IMG, f'{name}.webp'), width, 76)
        tw, th = webp(orig, os.path.join(OUT_IMG, f'{name}.t.webp'), thumb_w, 72)
    except (RuntimeError, subprocess.CalledProcessError) as e:
        print('  ! фото не получилось', url, e)
        return None
    return {'src': f'yarn/{name}.webp', 'w': w, 'h': h}, {'src': f'yarn/{name}.t.webp', 'w': tw, 'h': th}


def main():
    for d in (PAGES, ORIG, OUT_IMG):
        os.makedirs(d, exist_ok=True)

    csv_text = fetch(f'https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv')
    with open(OUT_CSV, 'w', encoding='utf-8', newline='') as f:
        f.write(csv_text)
    in_sheet = {}
    for line in csv_text.splitlines()[1:]:
        cells = line.split(',')
        if len(cells) > 1 and cells[1].strip():
            in_sheet.setdefault(cells[0].strip(), set()).add(cells[1].strip())

    yarns = []
    for title, slug, series in YARNS:
        photos, colors = parse(slug)
        for f in sorted(os.listdir(OWN)) if os.path.isdir(OWN) else []:
            m = re.fullmatch(re.escape(slug) + r'-(\d+)\.(?:jpe?g|png|webp)', f, re.I)
            if m:
                code = m.group(1)
                colors[code] = {'name': colors.get(code, {}).get('name', ''), 'url': os.path.join(OWN, f)}
                print(f'  {title}: своё фото цвета {code}')
        jobs = [(u, PHOTO_W, PHOTO_THUMB_W) for u in photos] + [(c['url'], SWATCH_W, SWATCH_THUMB_W) for c in colors.values()]
        with ThreadPoolExecutor(6) as ex:
            done = list(ex.map(lambda j: convert(j[0], slug, j[1], j[2]), jobs))
        pics, swatches = done[:len(photos)], done[len(photos):]
        gallery = [p[0] for p in pics if p]
        thumb = next((p[1] for p in pics if p), None)
        out_colors = []
        for (code, c), pic in zip(colors.items(), swatches):
            out_colors.append({'code': code, 'name': c['name'],
                               'img': pic[0] if pic else None, 'thumb': pic[1] if pic else None})
        print(f'{title}: фото {len(gallery)}, цветов на странице {len(out_colors)}')
        yarns.append({'id': f'yarn/{slug}', 'title': title, 'series': series, 'source': SITE + slug + '/',
                      'thumb': thumb, 'gallery': gallery, 'colors': out_colors})

    # Цвета из таблицы, которых нет ни на одной странице: у них останется «нет фото»
    everywhere = {c['code'] for y in yarns for c in y['colors'] if c['img']}
    for title, _, _ in YARNS:
        nowhere = sorted(in_sheet.get(title, set()) - everywhere, key=lambda x: int(x) if x.isdigit() else 0)
        if nowhere:
            print(f'  {title}: нет образца ни у одной пряжи: {", ".join(nowhere)}')

    # У части образцов в подписи только номер: название берём у того же номера другой пряжи
    names = {c['code']: c['name'] for y in yarns for c in y['colors'] if c['name']}
    for y in yarns:
        for c in y['colors']:
            c['name'] = c['name'] or names.get(c['code'], '')

    used = {os.path.basename(p['src']) for y in yarns for p in y['gallery'] + ([y['thumb']] if y['thumb'] else [])}
    used |= {os.path.basename(c[k]['src']) for y in yarns for c in y['colors'] for k in ('img', 'thumb') if c[k]}
    for f in os.listdir(OUT_IMG):
        if f not in used:
            os.remove(os.path.join(OUT_IMG, f))

    data = {'updatedAt': time.strftime('%Y-%m-%d'), 'sheetId': SHEET_ID, 'yarns': yarns}
    with open(OUT_JSON, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
    print(f'Готово: {OUT_JSON}, {OUT_CSV}')


if __name__ == '__main__':
    main()
