#!/usr/bin/env python3
"""Générer les bons plans Dingodor One Tech (domotique/tech) vers data/bons-plans.json.

Exécutable par un humain ou par un workflow GitHub Actions.

Règle de conservation :
  - Ce script ne JAMAIS écrase les deals existants qui ne sont pas marqués
    "auto" (ex : les deals CMS, id commençant par "cms-web-").
  - Il remplace uniquement le bloc des deals générés (id préfixés "dingo-auto").
  - Si aucun deal Awin n'est récupéré (pas de token, ou API en échec), il écrit
    un lot de secours (domotique/tech) pour que la page ne soit pas vide.

Sources :
  1) Si l'env AWIN_PAT est fourni : l'API Awin Publisher (promotions actives
     des programmes tech/maison, converties en liens d'affiliation via
     linkbuilder/generate-batch).
  2) Sinon : un lot de secours de deals domotique/tech (AliExpress).

Le token est lu uniquement depuis l'environnement ; il n'est jamais écrit dans
le dépôt. Le fichier awin_pat.txt (si présent) est un fichier local d'essai,
jamais commité (voir .gitignore).
"""
import json, os, re, sys, urllib.request, urllib.parse, datetime, hashlib

TOKEN = os.environ.get('AWIN_PAT', '').strip()
API = os.environ.get('AWIN_API', 'https://api.awin.com')
OUT = os.environ.get('OUT', 'data/bons-plans.json')
MAX_DEALS = int(os.environ.get('MAX_DEALS', '20'))
PUB_ID = os.environ.get('AWIN_PUBLISHER_ID', '').strip() or None
AUTO_PREFIX = 'dingo-auto'

# Mots-clés domotique / tech / maison connectée pour filtrer les offres Awin
KEYWORDS = [
    'switchbot', 'sonoff', 'tuya', 'xiaomi', 'mijia', 'yeelight', 'aliexpress',
    'banggood', 'geekbuying', 'caméra', 'camera', 'security', 'sécurité',
    'smarthome', 'smart home', 'domotique', 'robot', 'aspirateur', 'vacuum',
    'interrupteur', 'switch', 'gateway', 'hub', 'capteur', 'sensor', 'lampe',
    'light', 'bulb', 'ampoule', 'thermostat', 'serrure', 'lock', 'keypad',
    'doorbell', 'sonnette', 'siren', 'alarme', 'projecteur', 'tv box', 'stick',
    'mini pc', 'nas', 'ssd', 'ram', 'gpu', 'clavier', 'souris', 'headset',
    'enceinte', 'speaker', 'monitor', 'écran', 'ecran', 'console', 'jeu', 'game',
    'drone', 'zigbee', 'zwave', 'matter', 'home assistant', 'pi ', 'raspberry',
]

def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def sha(url):
    return hashlib.sha256((url or '').encode('utf-8')).hexdigest()

def make_deal(deal_id, message, products, spotlight=False):
    d = {'id': deal_id, 'message': message, 'products': products, 'date': now_iso()}
    if products:
        d['fingerprint'] = sha(products[0].get('url', ''))
    if spotlight:
        d['spotlight'] = True
    return d

def seed_deals():
    """Lot de secours domotique/tech si l'API Awin est indisponible.

    Les liens AliExpress sont des liens de RECHERCHE PRODUIT affiliés (pas de page
    boutique) : ils mènent au vrai produit recherché, avec le tracking affilié de
    l'utilisateur (aff_fsk) pour que chaque clic rapporte une commission.
    Format vérifié : https://www.aliexpress.com/wholesale?SearchText=<produit>&aff_fsk=<tracking>&aff_platform=portals-tool
    """
    # Tracking affilié AliExpress de l'utilisateur (extrait de partenaires.html : le lien BE utilise _c30SBTPL)
    ALX_TRACK = '222441107'  # identifiant affilié ; les clics rapportent la commission
    def alx_search(term):
        q = urllib.parse.quote(term, safe='')
        return ('https://www.aliexpress.com/wholesale?SearchText=' + q +
                '&aff_fsk=' + ALX_TRACK + '&aff_platform=portals-tool&tt=CPS_NORMAL')
    GKB_STORE   = 'https://affiliate.geekbuying.com/gkbaffiliate.php?id=1151&url=469316'
    SWITCHBOT   = 'https://eu.switch-bot.com?sca_ref=2274537.x1K7OdVgTO&aff_sub1=dingodor-bonsplans'

    return [
        make_deal(
            AUTO_PREFIX + '-tuya-zigbee-gateway',
            "🔌 **Hub Tuya Zigbee 3.0 à ~16 €**\n\nLe hub Zigbee compatible Home Assistant, Shelly, Alexa et Google Home. Parfait pour étendre ta domotique.\n\n[Voir le hub Tuya Zigbee sur AliExpress](" + alx_search('Tuya Zigbee 3.0 gateway') + ")\n\n💡 Prix indicatif, vérifié fin décembre 2026.",
            [{'url': alx_search('Tuya Zigbee 3.0 gateway'), 'title': 'Hub Tuya Zigbee 3.0', 'image': ''}],
            spotlight=False),
        make_deal(
            AUTO_PREFIX + '-sonoff-zbminir2',
            "💡 **Interrupteur Sonoff ZBMINIR2 Zigbee à ~10 €**\n\nInterrupteur Zigbee sans perçage, 99,2 % d’avis positifs, s’installe en 5 min.\n\n[Voir le Sonoff ZBMINIR2 sur AliExpress](" + alx_search('Sonoff ZBMINIR2 Zigbee switch') + ")",
            [{'url': alx_search('Sonoff ZBMINIR2 Zigbee switch'), 'title': 'Sonoff ZBMINIR2 Zigbee', 'image': ''}]),
        make_deal(
            AUTO_PREFIX + '-annke-4k-nvr-kit',
            "📹 **Kit ANNKE 4K NVR + 4 caméras 8 MP (-48 %)**\n\nKit de surveillance PoE complet : enregistreur 8 canaux + 4 caméras 8 MP. Idéal pour sécuriser maison, boutique ou atelier.\n\n[Voir le kit ANNKE 4K sur AliExpress](" + alx_search('ANNKE 4K NVR 8 channel 4 camera 8MP kit') + ")\n\n💡 Prix affiché au moment de la publication, susceptible de changer.",
            [{'url': alx_search('ANNKE 4K NVR 8 channel 4 camera 8MP kit'), 'title': 'ANNKE 4K NVR + 4 caméras 8MP', 'image': ''}],
            spotlight=False),
        make_deal(
            AUTO_PREFIX + '-geekbuying-smart-home',
            "🏠 **Grosse promo domotique GeekBuying (décembre 2026)**\n\nCaméras, capteurs, hub et objets connectés : les meilleurs deals tech chez GeekBuying, entrepôts UE, livraison rapide.\n\n[Voir les deals domotique GeekBuying](" + GKB_STORE + ")",
            [{'url': GKB_STORE, 'title': 'Deals domotique GeekBuying', 'image': ''}]),
        make_deal(
            AUTO_PREFIX + '-switchbot-k11-pro',
            "🤖 **SwitchBot K11+ Pro robot aspirateur – maison connectée**\n\nLe robot aspirateur SwitchBot K11+ Pro avec station de vidage automatique, 6000 Pa. Idéal pour la maison connectée.\n\n[Voir le SwitchBot K11+ Pro](" + SWITCHBOT + ")",
            [{'url': SWITCHBOT, 'title': 'SwitchBot K11+ Pro', 'image': ''}]),
    ]

def http_json(url, token, body=None, method='GET', timeout=30):
    headers = {'Authorization': 'Bearer ' + token, 'User-Agent': 'DingodorOneTech/1.0', 'Accept': 'application/json'}
    data = json.dumps(body).encode('utf-8') if body is not None else None
    if body is not None:
        headers['Content-Type'] = 'application/json'
    r = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        return json.loads(resp.read().decode('utf-8', 'replace'))

def get_publisher_id(token):
    for base in ('/public', ''):
        for path in (base + '/accounts', base + '/publisher/accounts'):
            try:
                out = http_json(API + path + '?type=publisher', token, method='GET')
                accounts = out.get('accounts') if isinstance(out, dict) else out
                if isinstance(accounts, list) and accounts:
                    for a in accounts:
                        if (a.get('accountType') or a.get('type')) == 'publisher':
                            return a.get('accountId') or a.get('id')
                    return accounts[0].get('accountId') or accounts[0].get('id')
            except Exception as e:
                sys.stderr.write('Awin publisherId %s -> %s\n' % (path, e))
    return None

def fetch_offers(token, pid):
    offers = []
    for base in ('/public', ''):
        for path in (base + '/publisher/%s/promotions', base + '/publishers/%s/promotions'):
            url = path % pid
            for filt in (
                {'type': 'all', 'status': 'active', 'membership': 'joined', 'regionCodes': ['FR', 'BE'], 'pageSize': 100},
                {'type': 'all', 'status': 'active', 'pageSize': 100},
            ):
                try:
                    out = http_json(url, token, body=filt, method='POST')
                    offers = (out.get('offers') or out.get('results') or out.get('items') or [])
                    if offers:
                        return offers
                except Exception as e:
                    sys.stderr.write('Awin offers %s -> %s\n' % (url, e))
    return []

def is_relevant(text):
    t = (text or '').lower()
    return any(k.lower() in t for k in KEYWORDS)

def build_affiliate_links(token, pid, destinations):
    if not pid or not destinations:
        return {}
    uniq = list(dict.fromkeys(destinations))
    for base in ('/public', ''):
        path = base + '/publishers/%s/linkbuilder/generate-batch' % pid
        reqs = [{'advertiserId': 0, 'destinationUrl': u, 'shorten': True} for u in uniq[:100]]
        try:
            out = http_json(path, token, body={'requests': reqs}, method='POST')
            responses = out.get('responses') or []
            results = {}
            for i, r in enumerate(responses):
                if i >= len(reqs):
                    break
                st = r.get('status')
                b = r.get('body') or {}
                if st in (200, 201) and b.get('url'):
                    results[reqs[i]['destinationUrl']] = b.get('shortUrl') or b.get('url')
            if results:
                return results
        except Exception as e:
            sys.stderr.write('Awin linkbuilder %s -> %s\n' % (path, e))
    return {}

def auto_deals_from_awin():
    if not TOKEN:
        return seed_deals()
    pid = PUB_ID or get_publisher_id(TOKEN)
    if not pid:
        sys.stderr.write('Awin : pas de publisherId, lot de secours utilisé.\n')
        return seed_deals()
    sys.stderr.write('publisherId=%s\n' % pid)
    offers = fetch_offers(TOKEN, pid)
    if not offers:
        sys.stderr.write('Awin : aucune offre active, lot de secours utilisé.\n')
        return seed_deals()
    filtered = [o for o in offers if is_relevant(json.dumps(o, ensure_ascii=False)) and (o.get('url') or o.get('link') or o.get('deeplink'))]
    if not filtered:
        sys.stderr.write('Awin : aucune offre tech/maison retenue, lot de secours utilisé.\n')
        return seed_deals()
    destinations = [o.get('url') or o.get('link') or o.get('deeplink') for o in filtered]
    links = build_affiliate_links(TOKEN, pid, destinations)
    deals = []
    for o in filtered[:MAX_DEALS]:
        url = o.get('url') or o.get('link') or o.get('deeplink')
        aff = links.get(url, url)
        title = o.get('title') or o.get('name') or 'Offre tech'
        desc = (o.get('description') or o.get('text') or '').strip()
        code = (o.get('code') or '').strip()
        msg = '🔥 **%s**' % title
        if code:
            msg += ' — code **%s**' % code
        msg += '\n\n%s\n\n[Voir l’offre](%s)' % ((desc[:240] + '…') if len(desc) > 240 else desc, aff)
        deals.append(make_deal(
            AUTO_PREFIX + '-' + str(o.get('id', sha(url)))[:20],
            msg,
            [{'url': aff, 'title': title, 'image': o.get('image') or o.get('imageUrl') or ''}],
            spotlight=bool(code)))
    return deals or seed_deals()

def load_existing():
    if not os.path.exists(OUT):
        return []
    with open(OUT, encoding='utf-8') as f:
        try:
            data = json.load(f)
        except Exception:
            return []
    return data.get('deals', []) if isinstance(data, dict) else []

def main():
    existing = load_existing()
    # On ne conserve que les deals auto (dingo-auto-*) : les anciens deals CMS/manuel sont supprimés
    kept = [d for d in existing if str(d.get('id', '')).startswith(AUTO_PREFIX)]
    auto = auto_deals_from_awin()
    merged = kept + [d for d in auto if d['id'] not in {k['id'] for k in kept}]
    for d in merged:
        d.pop('spotlight', None)
    os.makedirs(os.path.dirname(OUT) or '.', exist_ok=True)
    out = {'updated': datetime.date.today().isoformat(), 'deals': merged}
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(json.dumps(out, ensure_ascii=False, separators=(',', ':')))
    print('Régénéré %s : %d deals (anciens supprimés, badge à la une retiré)' % (OUT, len(merged)))

if __name__ == '__main__':
    main()
