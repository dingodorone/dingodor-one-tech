#!/usr/bin/env python3
"""Nettoie data/bons-plans.json : conserve uniquement les deals auto affiliés (dingo-auto-*),
supprime les anciens deals (CMS, expirés) et retire tout badge "À la une".
"""
import json, sys

with open('data/bons-plans.json', encoding='utf-8') as f:
    data = json.load(f)

auto = [d for d in data.get('deals', []) if str(d.get('id', '')).startswith('dingo-auto')]
for d in auto:
    d.pop('spotlight', None)  # retire tout badge "À la une"

out = {'updated': data.get('updated', ''), 'deals': auto}
with open('data/bons-plans.json', 'w', encoding='utf-8') as f:
    f.write(json.dumps(out, ensure_ascii=False, separators=(',', ':')))
print('Nettoyé : %d deals auto conservés (anciens supprimés, badge à la une retiré)' % len(auto))
for d in auto:
    print(' -', d['id'])
