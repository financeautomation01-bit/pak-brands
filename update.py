#!/usr/bin/env python3
"""Collects in-stock women's unstitched suits (photo, price, fabric) from brand websites.
Writes data.js (used by everyone) and details.js (fabric text, owner view only)."""
import concurrent.futures as cf, datetime, html, json, os, re, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CDN = 'https://cdn.shopify.com/s/files/'
# key: (name, website, collections). No collections = read the whole shop and filter.
SHOPS = {
 'ga': ('Gul Ahmed', 'www.gulahmedshop.com', ['unstitched-fabric']),
 'll': ('Limelight', 'www.limelight.pk', ['unstitched']),
 'ak': ('Alkaram Studio', 'www.alkaramstudio.com', ['women-unstitched-shop-by-category', 'unstitched']),
 'nl': ('Nishat Linen', 'nishatlinen.com', ['all-unstitched-winter-2026', 'all-unstitched-summer-2026']),
 'bs': ('Bonanza Satrangi', 'www.bonanzasatrangi.com', ['unstitched']),
 'mb': ('Maria B', 'www.mariab.pk', ['unstitched-fabrics', 'm-luxe-fabrics']),
 'jj': ('Junaid Jamshed (J.)', 'www.junaidjamshed.com', ['womens-un-stitched']),
 'aj': ('Asim Jofa', 'asimjofa.com', ['unstitched-luxury-essentials', 'unstitched-luxury-3-pcs', 'unstitched-2pcs']),
 'ss': ('Sana Safinaz', 'www.sanasafinaz.com', ['unstitched-fabric', 'unstitched-fabric-1', 'unstitched-fabric-2']),
 'zb': ('Zellbury', 'zellbury.com', ['women-unstitched']),
 'bt': ('Beechtree', 'beechtree.pk', []),
 'et': ('Ethnic', 'pk.ethnc.com', []),
 'sy': ('Saya', 'saya.pk', ['unstitched-collection', 'unstitched-all']),
 'cs': ('Cross Stitch', 'www.crossstitch.pk', ['unstitched']),
 'sk': ('So Kamal', 'www.sokamal.com', ['unstitched']),
 'er': ('Edenrobe', 'edenrobe.com', ['women-unstitched']),
}
SAPPHIRE = ('sp', 'Sapphire', 'https://pk.sapphireonline.pk')
SIZES = {'XS', 'S', 'M', 'L', 'XL', 'XXL'}

def fetch(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; family-suit-viewer)'})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception:
            if attempt == 2: raise
            time.sleep(3 * (attempt + 1))

def text(h):
    h = re.sub(r'(?is)<(style|script).*?</\1>', '', h or '')
    h = re.sub(r'(?i)<(br|/p|/li|/tr|/div|/h\d)[^>]*>', '\n', h)
    h = html.unescape(re.sub(r'<[^>]+>', ' ', h))
    lines = [re.sub(r'\s+', ' ', l).strip() for l in h.split('\n')]
    return '\n'.join(l for l in lines if l)[:700]

def is_suit(key, p):
    """True for a women's unstitched suit of two or more pieces."""
    t, typ = p['title'], p['product_type']
    tags = p['tags'] if isinstance(p['tags'], list) else p['tags'].split(',')
    names = [v['title'] for v in p['variants']]
    if any(SIZES & {x.strip().upper() for x in n.split('/')} for n in names): return False  # ready-made sizes
    if key == 'bt' and typ != 'BT-UNSTITCHED': return False
    if key == 'et' and not typ.lower().startswith('unstitched'): return False
    if key == 'mb' and typ == 'Loose Fabrics': return False
    if key == 'ak' and typ.upper() in ('SHIRT', 'TROUSER', 'DUPATTA', 'SHAWL'): return False
    if re.search(r'\b(men|mens|men\'s|boys|kids)\b|kameez & shalwar', typ + ' ' + t, re.I): return False
    if re.search(r'\bstitched\b', re.sub(r'(?i)un-?\s?stitched', '', t), re.I) and not re.search(r'un-?\s?stitched', t, re.I): return False
    if re.search(r'\b(1|one)[\s-]*(pc|pcs|piece)\b', t + ' ' + ' '.join(names), re.I): return False
    many = re.search(r'\b[2-5][\s-]*(pc|pcs|piece|p)\b|suit', t, re.I)
    parts = {w for w in ('shirt', 'shalwar', 'trouser', 'dupatta', 'shawl') if w in t.lower()}
    if not many and len(parts) == 1: return False                                         # single item
    if any(x.strip().lower() in ('1 piece', '1 pc', '1pc', '1-pc', '1-piece') for x in tags) and not many: return False
    return True

def shopify(key):
    name, host, cols = SHOPS[key]
    seen, out = set(), []
    for c in cols or [None]:
        for page in range(1, 60):
            base = f'https://{host}/' + (f'collections/{c}/' if c else '')
            batch = json.loads(fetch(f'{base}products.json?limit=250&page={page}'))['products']
            for p in batch:
                if p['id'] in seen: continue
                seen.add(p['id'])
                price = [float(v['price']) for v in p['variants'] if v['available']]
                if not price or min(price) < 500 or not p['images'] or not is_suit(key, p): continue
                imgs = [i['src'].replace(CDN, '~') for i in p['images'][:4]]
                out.append(([f"{key}{p['id']}", key, round(min(price)), p['title'].strip(),
                             f"https://{host}/products/{p['handle']}", imgs], text(p['body_html'])))
            if len(batch) < 250: break
            time.sleep(.4)
    return out

def sapphire():
    key, _, site = SAPPHIRE
    out, last = [], -1
    for pages in (45, 90):   # this shop's page number is cumulative
        page = fetch(f'{site}/collections/unstitched?page={pages}')
        tiles = re.split(r'<div class="product" data-pid="', page)[1:]
        if len(tiles) < pages * 12: break
    for t in tiles:
        pid = t.split('"', 1)[0]
        img = re.search(r'data-src="([^"]+/dw/image/[^"?]+)', t)
        link = re.search(r'class="pdp-link">\s*<a class="link" href="([^"?]+)[^"]*">([^<]+)<', t)
        price = re.search(r'class="sales.*?content="([\d.]+)"', t, re.S)
        if not (img and link and price): continue
        title = html.unescape(link[2]).strip()
        if re.search(r'\b(1|one)[\s-]*(pc|piece)\b|\bmen\b', title, re.I): continue
        if not re.search(r'[2-5]\s*-?\s*(pc|piece)|suit', title, re.I): continue
        if any(o[0][0] == key + pid for o in out): continue
        out.append(([key + pid, key, round(float(price[1])), title, site + link[1] if link[1][0] == '/' else link[1], [img[1]]], ''))
    return out

def load(name):
    try:
        s = open(os.path.join(HERE, name), encoding='utf-8').read()
        return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))
    except (OSError, ValueError):
        return None

def main():
    old, old_d = load('data.js') or {'items': []}, load('details.js') or {}
    jobs = {k: (lambda k=k: shopify(k)) for k in SHOPS}
    jobs[SAPPHIRE[0]] = sapphire
    names = {k: v[0] for k, v in SHOPS.items()} | {SAPPHIRE[0]: SAPPHIRE[1]}
    items, details, fresh = [], {}, 0
    with cf.ThreadPoolExecutor(len(jobs)) as ex:
        futs = {k: ex.submit(f) for k, f in jobs.items()}
        for k, f in futs.items():
            before = [i for i in old['items'] if i[1] == k]
            try: got, why = f.result(), 'too few suits'
            except Exception as e: got, why = [], str(e)
            if not got or len(got) < len(before) * .2:   # shop problem: keep yesterday's suits
                print(f'!! {names[k]}: {why}; keeping {len(before)} old suits')
                rows = [(i, old_d.get(i[0], '')) for i in before]
            else:
                fresh += 1; rows = got
                print(f'{names[k]}: {len(got)}')
            for n, (i, d) in enumerate(rows):
                items.append(((n + .5) / len(rows), k, i))   # mixes the brands evenly
                if d: details[i[0]] = d
    if not fresh: sys.exit('No shop could be read; nothing changed.')
    items = [i for _, _, i in sorted(items, key=lambda x: x[:2])]
    data = {'updated': datetime.date.today().isoformat(), 'brands': names, 'items': items}
    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/').replace('\u2028', ' ').replace('\u2029', ' ')
    for name, var, obj in (('data.js', 'SUITS', data), ('details.js', 'DETAILS', details)):
        with open(os.path.join(HERE, name), 'w', encoding='utf-8') as f: f.write(f'window.{var}={dump(obj)};\n'.replace('],["', '],\n["') if var == 'SUITS' else f'window.{var}={dump(obj)};\n'.replace('","', '",\n"'))
    print('Total suits:', len(items))

if __name__ == '__main__': main()
