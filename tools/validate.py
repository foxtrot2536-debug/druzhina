#!/usr/bin/env python3
# validate.py — vérifie la cohérence du prototype (JSON, meta atlas, références fichiers).
import os, sys, json

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
ok = True

def check(cond, msg):
    global ok
    print(('PASS' if cond else 'FAIL'), msg)
    if not cond:
        ok = False

def load(p):
    with open(os.path.join(ROOT, p)) as f:
        return json.load(f)

# --- data ---
heroes = load('data/heroes.json')['heroes']
enemies = load('data/enemies.json')['enemies']
items = load('data/equipment.json')['items']
check(len(heroes) == 4, '4 héros définis')
check(len(enemies) >= 3, 'ennemis définis')
check(len(items) >= 20, 'équipement défini (%d objets)' % len(items))
item_ids = {i['id'] for i in items}
for h in heroes:
    check(h['weapon_id'] in item_ids, 'arme du héros %s existe: %s' % (h['id'], h['weapon_id']))
for e in enemies:
    check(e['weapon_id'] in item_ids, 'arme ennemi %s existe' % e['id'])

# --- atlas héros ---
ameta = load('assets/sprites/atlas_chr_heroes.json')
check(ameta['cell_w'] == 24 and ameta['cell_h'] == 32, 'cellules sprites 24x32')
check(len(ameta['dirs']) == 8, '8 directions')
check(len(ameta['frames']) == 11, '11 frames (idle2+walk4+atk3+death2)')
for h in heroes:
    check(h['atlas_row'] in ameta['rows'].values(), 'atlas_row %s dans meta' % h['id'])
check(os.path.exists(os.path.join(ROOT, 'assets/sprites/atlas_chr_heroes.png')), 'atlas héros PNG existe')
nmeta = load('assets/sprites/atlas_npc.json')
for e in enemies:
    check(e['atlas_row'] in nmeta['rows'].values(), 'atlas_row ennemi %s dans meta' % e['id'])

# --- tuiles / bâtiments / props / fx ---
tmeta = load('assets/tiles/atlas_tiles.json')
check(len(tmeta['tiles']) == 16, '16 types de tuiles')
bmeta = load('assets/buildings/buildings_meta.json')
for name, m in bmeta.items():
    check(os.path.exists(os.path.join(ROOT, m['file'])), 'bâtiment %s -> fichier existe' % name)
pmeta = load('assets/props/props_meta.json')
for name, m in pmeta.items():
    check(os.path.exists(os.path.join(ROOT, m['file'])), 'prop %s -> fichier existe' % name)
load('assets/fx/fx_meta.json')
for h in heroes:
    check(os.path.exists(os.path.join(ROOT, 'assets/ui/portrait_%s.png' % h['id'])), 'portrait %s' % h['id'])

# --- carte ---
mp = load('maps/map01.json')
check(mp['w'] * mp['h'] == len(mp['tiles']), 'carte %dx%d cohérente' % (mp['w'], mp['h']))
sizes = {'palisade': (1, 1), 'izba': (2, 2), 'khorom': (3, 3), 'church': (3, 3),
         'tower': (2, 2), 'gate': (3, 1), 'cathedral': (5, 5), 'taverne': (3, 2)}
for b in mp['buildings']:
    check(b['type'] in bmeta, 'bâtiment carte %s connu' % b['type'])
    check(b['type'] in sizes, 'taille empreinte connue pour %s' % b['type'])
for p in mp['props']:
    check(p['type'] in pmeta, 'prop carte %s connu' % p['type'])
for e in mp['enemies']:
    check(e['type'] in {x['id'] for x in enemies}, 'ennemi carte %s connu' % e['type'])
check(len(mp['spawns']['squad']) == 4, '4 spawns de squad')

# --- code ---
for f in ['project.godot', 'src/main.tscn', 'src/main.gd', 'src/world.gd', 'src/unit.gd',
          'src/squad.gd', 'src/cam.gd', 'src/hud.gd', 'src/entity.gd', 'src/data.gd']:
    check(os.path.exists(os.path.join(ROOT, f)), 'fichier existe: ' + f)

print()
print('VALIDATION', 'OK' if ok else 'EN ÉCHEC')
sys.exit(0 if ok else 1)
