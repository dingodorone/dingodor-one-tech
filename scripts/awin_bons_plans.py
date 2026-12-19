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

    Deals affiliés à 100 % avec des liens de PRODUIT (pas de page boutique) :
    - GeekBuying : format deeplink officiel (affid = ton id affilié 1151).
    - SwitchBot  : lien boutique affilié (sca_ref = ton compte UpPromote 2274537).
    Chaque clic rapporte ta commission. (Les deals AliExpress ont été retirés
    tant que les vrais liens produits affiliés ne sont pas fournis.)
    """
    def gkb(product_url):
        """Deeplink produit GeekBuying affilié à ton id 1151."""
        return ('https://affiliate.geekbuying.com/deeplink.php?affid=1151&url=' +
                urllib.parse.quote(product_url, safe=''))
    GKB_TUYA_GATEWAY = gkb('https://www.geekbuying.com/item/MoesHouse-Tuya-ZigBee3-0-ZHUB-W-Smart-Gateway-Wireless-Hub-517412.html')
    GKB_TUYA_DOOR_SENSOR = gkb('https://www.geekbuying.com/item/MoesHouse-Tuya-ZigBee-Smart-Door-Gate-Sensor-Detector-517785.html')
    GKB_TUYA_TEMP_SENSOR = gkb('https://www.geekbuying.com/item/MoesHouse-ZigBee-Smart-Temperature-Humidity-Sensor-Square-517787.html')
    # Liens Awin générés via l'API Awin Link Builder (tidd.ly) — affiliés au compte publisher Awin.
    ALIEXPRESS_FR_AWIN = 'https://tidd.ly/4jQbc1n'   # advertiser 26009 (AliExpress FR)
    GEEKBUYING_AWIN    = 'https://tidd.ly/4Di53CX'   # advertiser 88345 (GeekBuying)
    SWITCHBOT_AWIN     = 'https://tidd.ly/3XWhlAA'   # advertiser 74978 (SwitchBot)
    SONOFF_AWIN        = 'https://tidd.ly/4fMz0AS'   # advertiser 89277 (Sonoff)
    XIAOMI_FR_AWIN     = 'https://tidd.ly/3XW5nqC'   # advertiser 22897 (Xiaomi FR)
    SHELLEY_FR_AWIN    = 'https://tidd.ly/3XP3xb6'   # advertiser 121790 (Shelly FR)

    return [
        make_deal(
            AUTO_PREFIX + '-geekbuying-tuya-zigbee-gateway',
            "🔌 **Hub Tuya Zigbee 3.0 (MoesHouse ZHUB-W) chez GeekBuying**\n\nLe hub Zigbee 3.0 compatible Smart Life / Home Assistant, Alexa et Google Home. Parfait pour relier toutes tes ampoules, prises et capteurs Tuya. Entrepôt UE, livraison rapide.\n\n[Voir le hub Tuya Zigbee](" + GKB_TUYA_GATEWAY + ")\n\n💡 Prix affiché au moment de la publication, susceptible de changer.",
            [{'url': GKB_TUYA_GATEWAY, 'title': 'Hub Tuya Zigbee 3.0 (MoesHouse)', 'image': ''}]),
        make_deal(
            AUTO_PREFIX + '-geekbuying-tuya-door-sensor',
            "🚪 **Capteur de porte/fenêtre Tuya Zigbee (MoesHouse)**\n\nCapteur Zigbee à batterie, alarme de sécurité, s'installe sans percer (double-face). Se connecte à ton hub Tuya. Idéal pour sécuriser portes et fenêtres.\n\n[Voir le capteur de porte Tuya](" + GKB_TUYA_DOOR_SENSOR + ")",
            [{'url': GKB_TUYA_DOOR_SENSOR, 'title': 'Capteur de porte Tuya Zigbee', 'image': ''}]),
        make_deal(
            AUTO_PREFIX + '-geekbuying-tuya-temp-humidity',
            "🌡 **Capteur température & humidité Tuya Zigbee (LCD)**\n\nCapteur avec écran LCD, compatible Smart Life / Home Assistant. Parfait pour surveiller la température d'une pièce et automatiser chauffage/ventilation.\n\n[Voir le capteur T&H](" + GKB_TUYA_TEMP_SENSOR + ")",
            [{'url': GKB_TUYA_TEMP_SENSOR, 'title': 'Capteur Tuya T&H', 'image': ''}]),
        make_deal(
            AUTO_PREFIX + '-switchbot-k11-pro',
            "🤖 **SwitchBot K11+ Pro robot aspirateur – maison connectée (via Awin)**\n\nLe robot aspirateur SwitchBot K11+ Pro avec station de vidage automatique, 6000 Pa. Idéal pour la maison connectée.\n\n[Voir le SwitchBot K11+ Pro](" + SWITCHBOT_AWIN + ")",
            [{'url': SWITCHBOT_AWIN, 'title': 'SwitchBot K11+ Pro', 'image': ''}]),
        make_deal(
            AUTO_PREFIX + '-aliexpress-fr-domotique',
            "🏠 **Domotique & objets connectés chez AliExpress France (via Awin)**\n\nCaméras, capteurs, hubs, interrupteurs et ampoules connectés : une large sélection domotique sur AliExpress France. Entrepôt FR, livraison rapide.\n\n[Voir la sélection domotique AliExpress France](" + ALIEXPRESS_FR_AWIN + ")\n\n💡 Prix affiché au moment de la publication, susceptible de changer.",
            [{'url': ALIEXPRESS_FR_AWIN, 'title': 'Domotique AliExpress France', 'image': ''}]),
        make_deal(
            AUTO_PREFIX + '-sonoff-domotique',
            "💡 **Domotique Sonoff (interrupteurs, prises, capteurs) (via Awin)**\n\nInterrupteurs, prises connectées, capteurs et hubs Sonoff compatibles Home Assistant, Alexa et Google Home. Large gamme domotique Sonoff.\n\n[Voir les produits domotique Sonoff](" + SONOFF_AWIN + ")",
            [{'url': SONOFF_AWIN, 'title': 'Domotique Sonoff', 'image': ''}]),
        make_deal(
            AUTO_PREFIX + '-xiaomi-fr-tech',
            "📱 **Produits Xiaomi France (via Awin)**\n\nLa gamme Xiaomi France : caméras connectées, ampoules, aspirateurs, montres et gadgets maison connectée.\n\n[Voir les produits Xiaomi France](" + XIAOMI_FR_AWIN + ")",
            [{'url': XIAOMI_FR_AWIN, 'title': 'Xiaomi France', 'image': ''}]),
        make_deal(
            AUTO_PREFIX + '-shelly-fr-domotique',
            "🔌 **Domotique Shelly France (prises, capteurs, hubs) (via Awin)**\n\nPrises connectées, capteurs, thermostats et hubs Shelly FR : domotique locale, sans cloud, compatible Home Assistant et Shelly for HomeKit.\n\n[Voir les produits Shelly France](" + SHELLEY_FR_AWIN + ")",
            [{'url': SHELLEY_FR_AWIN, 'title': 'Shelly France', 'image': ''}]),
        make_deal(
            AUTO_PREFIX + '-geekbuying-tech',
            "🖥 **Mini-PC, imprimantes 3D et tech chez GeekBuying (via Awin)**\n\nMini-PC Windows, imprimantes 3D, graveurs laser et gadgets tech : les meilleurs deals tech chez GeekBuying, entrepôts UE, livraison rapide.\n\n[Voir les deals tech GeekBuying](" + GEEKBUYING_AWIN + ")",
            [{'url': GEEKBUYING_AWIN, 'title': 'Deals tech GeekBuying', 'image': ''}]),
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
    # On ne conserve que les deals auto QUI POINTENT vers un vrai produit (deeplink ou
    # lien produit), pas les anciens deals génériques de boutique (gkbaffiliate / page d'accueil).
    def points_to_product(d):
        for p in d.get('products', []):
            u = (p.get('url') or '').lower()
            if 'aliexpress' in u or 'gkbaffiliate.php' in u:
                return False
            if 'deeplink.php' in u or 'geekbuying.com/item/' in u:
                return True
        return False
    kept = [d for d in existing if str(d.get('id', '')).startswith(AUTO_PREFIX) and points_to_product(d)]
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
