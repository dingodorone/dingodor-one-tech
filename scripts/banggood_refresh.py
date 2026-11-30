#!/usr/bin/env python3
"""Régénérer data/banggood-deals.json depuis le tableur public des affiliés Banggood.
Exécutable par un humain ou par un workflow GitHub Actions (GITHUB_TOKEN auto pour le push).
Aucune clé d'API requise : le tableur est public.

Règle : le tableur est organisé en VAGUES de promos (colonne "Update" = debut,
"Expiry Date" = fin). Une offre est publiée seulement si sa vague couvre aujourd'hui
(Update <= aujourd'hui <= Expiry Date), ce qui fait tourner le système tout seul.
"""
import csv, io, re, json, urllib.request, datetime, sys

SHEET = ('https://docs.google.com/spreadsheets/d/'
         '1h3a8-ThxKbO5MNv2EqDbmVLaNGXpNil9iJ1pZiI1pfg/gviz/tq?tqx=out:csv&gid=825289016')
# Token de compte affiliate de l'utilisateur : le paramètre "p" est stable sur tous
# ses liens ; le "custlinkid" varie par promo, il n'est donc pas généralisé.
AFF = 'p=7L20141522745201504G'
OUT = 'data/banggood-deals.json'

today = datetime.date.today()
T = today.month * 31 + today.day    # base 1-based, identique au JS (getMonth()+1)*31+getDate

def mod373(x):
    return x % 373 if x >= 0 else ((x % 373) + 373)

def dkey(v):
    m = re.match(r'^\s*(\d{1,2})[-/.](\d{1,2})\s*$', str(v or ''))
    return int(m.group(1)) * 31 + int(m.group(2)) if m else None

def active_deal(upd, exp):
    """Une offre est active si sa vague (Update -> Expiry Date) couvre aujourd'hui."""
    E, U = dkey(exp), dkey(upd)
    if E is None:
        return False
    if U is None:
        return mod373(E - T) <= 186          # pas de debut connu : fin sous 6 mois
    D = mod373(E - U)
    if D == 0:
        return mod373(E - T) == 0            # vague d'un seul jour
    return D <= 300 and mod373(T - U) <= D   # duree plausible + aujourd'hui dans la vague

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
        if key == 'Update': ix['upd'] = i
        elif key == 'ExpiryDate': ix['exp'] = i
        elif key == 'Category': ix['cat'] = i
        elif key == 'Brand': ix['brand'] = i
        elif key == 'Warehouse': ix['wh'] = i
        elif key == 'ProductID': ix['pid'] = i
        elif key.startswith('ProductName'): ix['name'] = i
        elif key == 'Link': ix['link'] = i
        elif key.startswith('CouponCode'): ix['code'] = i
        elif key == 'CouponPrice€': ix['pe'] = i
        elif key.lower() == 'imagelink': ix['img'] = i
    for need in ('exp', 'name', 'link', 'pe'):
        if need not in ix:
            sys.exit('Colonne requise introuvable : ' + need)

    deals, seen = [], set()
    for r in rdr[1:]:
        if len(r) <= max(ix.values()) or not (r[ix['link']] or '').strip():
            continue
        link = normalize(r[ix['link']])
        if not re.match(r'^https://(www\.)?banggood\.com/', link):
            continue
        exp = (r[ix['exp']].strip() if ix.get('exp') is not None else '')
        upd = (r[ix['upd']].strip() if ix.get('upd') is not None else '')
        if not active_deal(upd, exp):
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
            'e': exp,
            'u': upd,
            'a': afflink(link),
        })

    # tri : par date de fin de promo (les vagues qui expirent d'abord), puis categorie, prix
    def sortkey(x):
        E = dkey(x['e'])
        delta = mod373((E or 0) - T) if E else 999
        return (delta, x['c'] or 'zz', float(x['p'] or 0))
    deals.sort(key=sortkey)

    out = {'updated': today.isoformat(), 'aff': AFF, 'deals': deals}
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(json.dumps(out, ensure_ascii=False, separators=(',', ':')))
    print('Régénéré %s : %d offres actives' % (OUT, len(deals)))

if __name__ == '__main__':
    main()
