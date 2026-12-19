#!/usr/bin/env python3
"""Régénérer data/bons-plans.json avec LE bon plan du jour.

But de la page Bons plans : partager CHAQUE JOUR un vrai bon plan
(un produit précis avec une réduction chiffrable), pas des liens génériques
vers une boutique.

Source : les deals réels tirés de data/geekbuying-deals.json et
data/banggood-deals.json (produit + prix + code + fin de promo), régénérés
par les scripts geekbuying_refresh.py / banggood_refresh.py.

Le script :
  1. lit les deux sources de deals réels,
  2. filtre les deals domotique/tech (catégories + mots-clés),
  3. retient celui avec la plus forte réduction (ou le meilleur combo),
  4. l'affiche comme "Le bon plan du jour" avec le lien affilié.

Exécutable par un humain ou par un workflow GitHub Actions.
"""
import json, os, re, sys, urllib.parse, datetime, hashlib

OUT = os.environ.get('OUT', 'data/bons-plans.json')
GKB = os.environ.get('GKB_DEALS', 'data/geekbuying-deals.json')
BGD = os.environ.get('BGD_DEALS', 'data/banggood-deals.json')
MAX_DEALS = int(os.environ.get('MAX_DEALS', '3'))  # nombre de deals du jour

# Catégories/mots-clés domotique / tech / maison connectée
KEYWORDS = [
    'domotique', 'smart home', 'maison connectée', 'tuya', 'xiaomi', 'mijia',
    'yeelight', 'aqara', 'sonoff', 'shelly', 'switchbot', 'caméra', 'camera',
    'security', 'sécurité', 'alarm', 'alarme', 'sensor', 'capteur', 'hub',
    'gateway', 'zigbee', 'zwave', 'matter', 'interrupteur', 'switch', 'prise',
    'plug', 'robot', 'vacuum', 'aspirateur', 'projecteur', 'tv box', 'mini pc',
    'nas', 'ssd', 'ram', 'gpu', 'clavier', 'souris', 'headset', 'enceinte',
    'speaker', 'monitor', 'écran', 'ecran', 'console', 'jeu', 'game', 'drone',
    'imprimante', '3d', 'graver', 'laser', 'enceinte', 'sonos', 'philips', 'hue',
    'anker', 'asus', 'tp link', 'tp-link', 'netgear', 'router', 'routeur',
]

def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def sha(url):
    return hashlib.sha256((url or '').encode('utf-8')).hexdigest()

def is_relevant(text):
    t = (text or '').lower()
    return any(k.lower() in t for k in KEYWORDS)

def cleanprice(v):
    try:
        return float(str(v).replace('€','').replace(',','.')) if v else 0.0
    except (ValueError, TypeError):
        return 0.0

def pick_best_deals(sources):
    """Retourne les deals du jour (un par source, le + fort en réduction)."""
    all_deals = []
    for src, deals, label in [
        ('GKB', sources.get('gkb', []), 'GeekBuying'),
        ('BGD', sources.get('bgd', []), 'Banggood'),
    ]:
        # Ne garder que les deals domotique/tech
        relevant = [d for d in deals if is_relevant(json.dumps(d, ensure_ascii=False))]
        if not relevant:
            continue
        # Trier par réduction (prix avant - prix coupon)
        scored = []
        for d in relevant:
            p = cleanprice(d.get('p', ''))
            cp = cleanprice(d.get('cp', '') or d.get('p', ''))
            saving = p - cp if p >= cp else 0.0
            scored.append((saving, d))
        scored.sort(key=lambda x: -x[0])
        best = scored[0][1] if scored else None
        if best:
            all_deals.append((label, best))
    return all_deals

def download_image(img_url, out_dir):
    """Télécharge une image et renvoie le chemin /bon-plan-media/<hash>.
    Retourne '' si l'image est absente ou si l'URL n'est pas valide."""
    if not img_url or not img_url.startswith('http'):
        return ''
    import urllib.request
    # Hash du chemin (pas du contenu) pour rester léger
    h = hashlib.sha256(img_url.encode('utf-8')).hexdigest()
    # Déterminer l'extension depuis l'URL (fallback .jpg)
    ext = '.jpg'
    for e in ('.webp', '.png', '.jpeg', '.gif'):
        if e in img_url.lower().split('?')[0].lower():
            ext = e
            break
    local = os.path.join(out_dir, h + ext)
    if os.path.exists(local):
        return '/bon-plan-media/' + h + ext
    try:
        req = urllib.request.Request(img_url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = resp.read()
        if not data:
            return ''
        with open(local, 'wb') as f:
            f.write(data)
        return '/bon-plan-media/' + h + ext
    except Exception as e:
        sys.stderr.write('Image %s -> %s\n' % (img_url[:50], e))
        return ''

def render_deal(label, d, out_dir):
    """Convertit un deal source en entrée du format data/bons-plans.json,
    en téléchargeant l'image produit dans bon-plan-media/."""
    pid = d.get('k', d.get('sku', sha(d.get('a', ''))))
    title = d.get('n', '').strip()[:120]
    if not title:
        return None
    p = cleanprice(d.get('p', ''))
    cp = cleanprice(d.get('cp', '') or d.get('p', ''))
    saving = p - cp if p > cp else 0.0
    code = d.get('d', '').strip()
    fin = d.get('e', '').strip()
    cat = d.get('c', '').strip()
    aff_url = d.get('a', '').strip()
    if not aff_url:
        return None
    img_local = download_image(d.get('i', ''), out_dir)
    # Message du bon plan
    msg = '🔥 **{}**\n\n{}'.format(label, title)
    if code:
        msg += '\n\n💥 Code : **{}**'.format(code)
    if p > 0 and cp > 0 and saving > 0:
        msg += '\n\n📉 {:.2f} € au lieu de {:.2f} € (soit {:.0f} € d\'économie)'.format(cp, p, saving)
    elif p > 0:
        msg += '\n\n📉 {:.2f} €'.format(p)
    if fin:
        msg += '\n\n⏰ Valable jusqu\'au {}'.format(fin)
    if cat:
        msg += '\n\n📦 Catégorie : {}'.format(cat)
    msg += '\n\n[Voir l\'offre {}]({})'.format(label, aff_url)
    return {
        'id': 'bon-plan-' + str(pid),
        'message': msg,
        'products': [{'url': aff_url, 'title': title, 'image': img_local}],
        'date': now_iso(),
        'fingerprint': sha(aff_url),
    }

def main():
    out_dir = os.path.join(os.path.dirname(OUT), '..', 'bon-plan-media')
    out_dir = os.path.normpath(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    sources = {}
    for key, path in [('gkb', GKB), ('bgd', BGD)]:
        if os.path.exists(path):
            with open(path, encoding='utf-8') as f:
                data = json.load(f)
            sources[key] = data.get('deals', [])
            print('Lecture {} : {} offres'.format(path, len(sources[key])))
        else:
            print('Fichier {} introuvable, aucune offre'.format(path))
    best = pick_best_deals(sources)
    deals = [render_deal(label, d, out_dir) for label, d in best[:MAX_DEALS]]
    deals = [d for d in deals if d]
    os.makedirs(os.path.dirname(OUT) or '.', exist_ok=True)
    out = {'updated': datetime.date.today().isoformat(), 'deals': deals}
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(json.dumps(out, ensure_ascii=False, separators=(',', ':')))
    with_img = sum(1 for d in deals if d['products'][0]['image'])
    print('Régénéré {} : {} bon plan du jour ({} avec photo)'.format(OUT, len(deals), with_img))

if __name__ == '__main__':
    main()
