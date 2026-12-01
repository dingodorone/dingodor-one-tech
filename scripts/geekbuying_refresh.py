#!/usr/bin/env python3
"""Régénérer data/geekbuying-deals.json depuis le tableur public des promos GeekBuying.
Exécutable par un humain ou par un workflow GitHub Actions (GITHUB_TOKEN pour le push).
Aucune clé d'API requise : le tableur est public, les images viennent du og:image public.

Le tableur GKB est déjà la liste des promos actives (colonnes Start/End en ISO) ;
on garde les lignes dont Start <= aujourd'hui <= End, avec coupon, dédoublonnées par SKU.
Lien affilié : URL produit nettoyée + ?idev_id=1151 (même format que la redirection
officielle affiliate.geekbuying.com de l'utilisateur, id=1151).
"""
import csv, io, re, json, urllib.request, datetime, sys, concurrent.futures

SHEET = ('https://docs.google.com/spreadsheets/d/'
         '1z4Hnerq_YzUW-l7bpxXazfbtbx0jLCLgT92tECPeuDU/gviz/tq?tqx=out:csv')
IDEV = 'idev_id=1151'                      # compte affilié de l'utilisateur
OUT = 'data/geekbuying-deals.json'
IMG_WORKERS = 8                            # fetch parallèle des og:image

today = datetime.date.today()

def parse_iso(v):
    m = re.match(r'^\s*(\d{4})-(\d{1,2})-(\d{1,2})', str(v or ''))
    if not m:
        return None
    try:
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None

def cleanprice(v):
    s = str(v or '').replace('€', '').replace(' ', '').replace(',', '')
    try:
        f = float(s)
        return ('%.2f' % f) if f else ''
    except ValueError:
        return ''

def afflink(u):
    base = u.split('?')[0].strip()          # on retire les utm du tableur
    return base + '?' + IDEV

def og_image(url):
    """Récupère l'image produit (og:image) depuis la page publique. Retourne '' si absent."""
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        html = urllib.request.urlopen(req, timeout=20).read().decode('utf-8', 'replace')
        m = (re.search(r'property="og:image"\s+content="([^"]+)"', html)
             or re.search(r'content="([^"]+)"\s+property="og:image"', html))
        if m and m.group(1).startswith('http'):
            return m.group(1)
        return ''
    except Exception:
        return ''

def main():
    req = urllib.request.Request(SHEET, headers={'User-Agent': 'Mozilla/5.0'})
    txt = urllib.request.urlopen(req, timeout=90).read().decode('utf-8', 'replace')
    rows = list(csv.reader(io.StringIO(txt)))
    head = rows[0]
    ix = {}
    for i, h in enumerate(head):
        k = re.sub(r'[^A-Za-z]', '', h.lower())
        if 'productname' in k or (k.endswith('name') and 'product' in k.lower()):
            ix['name'] = i
        elif k.startswith('sku'):
            ix['sku'] = i
        elif 'searchurl' in k or k == 'url':
            ix['link'] = i
        elif k.startswith('pageprice'):
            ix['pe'] = i
        elif k.startswith('couponprice'):
            ix['cpe'] = i
        elif k == 'coupon' or k.startswith('coupon') and 'price' not in k:
            ix['code'] = i
        elif k.startswith('warehouse'):
            ix['wh'] = i
        elif k.startswith('categor'):
            ix['cat'] = i
        elif k.startswith('starttime'):
            ix['start'] = i
        elif k.startswith('endtime'):
            ix['end'] = i
    for need in ('name', 'sku', 'link', 'end'):
        if need not in ix:
            sys.exit('Colonne requise introuvable : ' + need + ' | en-têtes : ' + repr(head[:16]))

    # 1) lignes actives, avec coupon, dédoublonnées par SKU
    deals, seen = [], set()
    for r in rows[1:]:
        def col(k):
            return r[ix[k]].strip() if ix.get(k) is not None and len(r) > ix[k] else ''
        if len(r) <= max(ix.values()):
            continue
        url = col('link')
        if not re.match(r'^https?://(www\.)?(fr\.)?geekbuying\.com/', url):
            continue
        code = col('code')
        if not code or code == '/':
            continue
        s, e = parse_iso(col('start')), parse_iso(col('end'))
        if e is None or e < today:
            continue
        if s and s > today:
            continue
        sku = col('sku')
        if sku in seen:
            continue
        seen.add(sku)
        deals.append({
            'k': sku,
            'n': re.sub(r'\s+', ' ', col('name'))[:180],
            'c': col('cat')[:40],
            'w': col('wh'),
            'd': code,
            'p': cleanprice(col('pe')),
            'cp': cleanprice(col('cpe')),
            'i': '',
            's': col('start')[:10],
            'e': col('end')[:10],
            'a': afflink(url),
        })

    # 2) images produits (parallèle, og:image public)
    def fill(d):
        d['i'] = og_image(d['a'])
        return d
    with concurrent.futures.ThreadPoolExecutor(max_workers=IMG_WORKERS) as ex:
        list(ex.map(fill, deals))
    with_img = sum(1 for d in deals if d['i'])

    # 3) tri : fin de promo la plus proche d'abord, puis catégorie, puis prix coupon
    deals.sort(key=lambda d: (d['e'], d['c'] or 'zz', float(d['cp'] or d['p'] or 0)))

    out = {'updated': today.isoformat(), 'aff': IDEV, 'deals': deals}
    import os
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    print('Régénéré %s : %d offres actives (%d avec photo), triées par fin de promo' %
          (OUT, len(deals), with_img))

if __name__ == '__main__':
    main()
