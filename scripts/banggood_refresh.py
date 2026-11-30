#!/usr/bin/env python3
"""Régénérer data/banggood-deals.json depuis le tableur public des affiliés Banggood.
Exécutable par un humain ou par un workflow GitHub Actions (GITHUB_TOKEN auto pour le push).
Aucune clé d'API requise : le tableur est public.
"""
import csv, io, re, json, urllib.request, datetime, sys

SHEET = ('https://docs.google.com/spreadsheets/d/'
         '1h3a8-ThxKbO5MNv2EqDbmVLaNGXpNil9iJ1pZiI1pfg/gviz/tq?tqx=out:csv&gid=825289016')
# Token de compte affiliate stable (le "p" est identique sur tous les liens de l'utilisateur ;
# le "custlinkid" varie par lien promo, il n'est donc PAS généralisé).
AFF = 'p=7L20141522745201504G'
OUT = 'data/banggood-deals.json'

today = datetime.date.today()
t = (today.month + 1) * 31 + today.day

def expkey(v):
    m = re.match(r'^(\d{1,2})-(\d{1,2})$', str(v).strip())
    return int(m.group(1)) * 31 + int(m.group(2)) if m else None

def isActive(v):
    e = expkey(v)
    if e is None:
        return False
    return (e - t) % 373 <= 45          # expire aujourd'hui ou dans < 45 j

def cleanprice(v):
    m = re.match(r'^\s*([\d.,]+)', str(v or ''))
    s = (m.group(1) if m else '').replace(',', '.')
    try:
        f = float(s)
        return ('%.2f' % f) if f else ''
    except ValueError:
        return ''

def normalize(u):
    u = re.sub(r'\s', '', u.strip())
    return u.replace('https://www.banggood.com/fr/', 'https://www.banggood.com/')

def afflink(u):
    base = re.sub(r'[?&](sca_ref|p|last_spm)=[^&]*', '', u)
    base = re.sub(r'[?&]$', '', base)
    return base + ('&' if '?' in base else '?') + AFF

def main():
    req = urllib.request.Request(SHEET, headers={'User-Agent': 'Mozilla/5.0'})
    txt = urllib.request.urlopen(req, timeout=60).read().decode('utf-8', 'replace')
    rdr = list(csv.reader(io.StringIO(txt)))
    head = [re.sub(r'\s+', ' ', h.strip()) for h in rdr[0]]
    ix = {}
    for i, h in enumerate(head):
        key = re.sub(r'[^A-Za-z€]', '', h)
        if key == 'ExpiryDate': ix['exp'] = i
        elif key == 'Category': ix['cat'] = i
        elif key == 'Brand': ix['brand'] = i
        elif key == 'Warehouse': ix['wh'] = i
        elif key == 'ProductID': ix['pid'] = i
        elif key.startswith('ProductName'): ix['name'] = i
        elif key == 'Link': ix['link'] = i
        elif key.startswith('CouponCode'): ix['code'] = i
        elif key == 'CouponPrice€': ix['pe'] = i
        elif key.lower() == 'imagelink': ix['img'] = i
    for need in ('name', 'link', 'pe'):
        if need not in ix:
            sys.exit('Colonne requise introuvable : ' + need)

    deals, seen = [], set()
    for r in rdr[1:]:
        if len(r) <= max(ix.values()) or not (r[ix['link']] or '').strip():
            continue
        link = normalize(r[ix['link']])
        if not re.match(r'^https://(www\.)?banggood\.com/', link):
            continue
        if not isActive(r[ix['exp']]):
            continue
        code = (r[ix['code']].strip() if ix.get('code') is not None else '')
        price = cleanprice(r[ix['pe']])
        pid = (r[ix['pid']].strip() if ix.get('pid') is not None else '')
        wh = (r[ix['wh']].strip() if ix.get('wh') is not None else '')
        k = '|'.join([pid, price, wh])
        if k in seen:
            continue
        seen.add(k)
        deals.append({
            'k': k,
            'n': r[ix['name']].strip()[:180],
            'b': (r[ix['brand']].strip() if ix.get('brand') is not None else ''),
            'c': (r[ix['cat']].strip() if ix.get('cat') is not None else ''),
            'w': wh,
            'd': '' if code in ('', '/') else code,
            'p': price,
            'i': (r[ix['img']].strip() if ix.get('img') is not None else ''),
            'e': (r[ix['exp']].strip() if ix.get('exp') is not None else ''),
            'a': afflink(link),
        })
    deals.sort(key=lambda d: (d['c'], float(d['p'] or 0)))
    out = {'updated': today.isoformat(), 'aff': AFF, 'deals': deals}
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(json.dumps(out, ensure_ascii=False, separators=(',', ':')))
    print('Régénéré %s : %d offres actives' % (OUT, len(deals)))

if __name__ == '__main__':
    main()
