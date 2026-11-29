#!/usr/bin/env python3
# gen_map.py — génère maps/map01.json (carte test du kremlin de Kiev, 64x48) + preview PNG.
import os, sys, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import Img, read_png, tile_diamond, tile_to_world, EX, EY

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
A = os.path.join(ROOT, 'assets')
random.seed(1169)

W, H = 64, 48
# ids de tuiles (voir gen_assets.TILE_DEFS)
GRASS, GRASS_DRY, DIRT, COBBLE, WATER0, WATER1, BANK, WHEAT, PATH, MARKET, BRIDGE = 0, 1, 2, 3, 5, 6, 7, 8, 14, 15, 13

tiles = [[GRASS] * W for _ in range(H)]
for y in range(H):
    for x in range(W):
        if random.random() < 0.08:
            tiles[y][x] = GRASS_DRY

# rivière à l'est + berges + pont
for y in range(H):
    tiles[y][57] = BANK
    for x in range(58, W):
        tiles[y][x] = WATER0 if (x + y) % 2 == 0 else WATER1
for y in (23, 24):
    for x in range(56, 62):
        tiles[y][x] = BRIDGE

# kremlin : rectangle (6,6)-(26,26), sol pavé à l'intérieur
for y in range(7, 26):
    for x in range(7, 26):
        tiles[y][x] = COBBLE

# allée vers la porte (sud)
for y in range(27, 35):
    tiles[y][16] = PATH
    tiles[y][17] = PATH
for y in range(32, 34):
    tiles[y][18] = PATH

# marché au sud de la porte
for y in range(28, 32):
    for x in range(19, 25):
        tiles[y][x] = MARKET

# champs au sud
for y in range(38, H):
    for x in range(W):
        if tiles[y][x] in (GRASS, GRASS_DRY):
            tiles[y][x] = WHEAT if y % 4 != 0 else DIRT

buildings = []   # {type,x,y}
props = []       # {type,x,y}
blocked = set()

def add_building(btype, x, y, w, d):
    buildings.append({"type": btype, "x": x, "y": y})
    for yy in range(y, y + d):
        for xx in range(x, x + w):
            blocked.add((xx, yy))

def add_prop(ptype, x, y):
    props.append({"type": ptype, "x": x, "y": y})
    blocked.add((x, y))

# remparts du kremlin (palisade 1x1 sur le périmètre, tours aux coins, porte au sud)
for x in range(6, 27):
    for y in (6, 26):
        if not (y == 26 and 15 <= x <= 17):  # ouverture de la Porte Dorée
            add_building('palisade', x, y, 1, 1)
for y in range(7, 26):
    for x in (6, 26):
        add_building('palisade', x, y, 1, 1)
add_building('tower', 6, 6, 2, 2)
add_building('tower', 25, 6, 2, 2)
add_building('tower', 6, 24, 2, 2)
add_building('tower', 25, 24, 2, 2)
add_building('gate', 15, 26, 3, 1)
# bâtiments intérieurs
add_building('cathedral', 12, 9, 5, 5)
add_building('church', 7, 17, 3, 3)
add_building('izba', 20, 8, 2, 2)
add_building('izba', 21, 18, 2, 2)
add_building('khorom', 18, 13, 3, 3)
# taverne + marché à l'extérieur
add_building('taverne', 25, 29, 3, 2)
for i, (sx, sy) in enumerate([(20, 29), (22, 30), (19, 31), (23, 28)]):
    add_prop('stall', sx, sy)
add_prop('cart', 17, 33)
add_prop('barrel', 26, 31); add_prop('barrel', 27, 31)
add_prop('hay', 30, 40); add_prop('hay', 33, 41)

# forêt / rochers hors du kremlin
free = [(x, y) for y in range(H) for x in range(W)
        if tiles[y][x] in (GRASS, GRASS_DRY) and (x, y) not in blocked
        and not (6 <= x <= 26 and 6 <= y <= 26)]
random.shuffle(free)
for x, y in free[:26]:
    add_prop('tree_birch' if random.random() < 0.6 else 'tree_pine', x, y)
for x, y in free[26:32]:
    add_prop('rock', x, y)

enemies = [
    {"type": "garde_souzdal", "x": 10, "y": 8, "patrol": [[8, 8], [22, 8]]},
    {"type": "druzhinnik", "x": 14, "y": 20, "patrol": [[14, 20], [18, 22]]},
    {"type": "polovets_arc", "x": 40, "y": 20, "patrol": [[36, 20], [44, 26]]},
]

mp = {
    "name": "map01_kremlin_nuit",
    "w": W, "h": H,
    "tiles": [t for row in tiles for t in row],
    "buildings": buildings,
    "props": props,
    "spawns": {"squad": [[17, 32], [18, 32], [17, 33], [18, 33]]},
    "enemies": enemies,
    "objective": {"type": "reach", "x": 16, "y": 27, "label": "Atteindre la Porte Dorée"},
    "blocked_extra": [list(b) for b in blocked],
}
with open(os.path.join(ROOT, 'maps', 'map01.json'), 'w') as fh:
    json.dump(mp, fh)
print('map01.json:', len(buildings), 'bâtiments,', len(props), 'props,', len(enemies), 'ennemis,', len(blocked), 'cases bloquées')

# ---------- preview ----------
def preview():
    tw, th = 64, 32
    # monde : coin haut de la carte (0,0) -> (0,0) ; largeur monde = (W+H)*32
    mw = (W + H) * 32 + 64
    mh = (W + H) * 16 + 480
    OX, OY = W * 32 + 32, 40   # offset pour éviter les coordonnées négatives
    img = Img(mw, mh)
    tmeta = json.load(open(os.path.join(A, 'tiles', 'atlas_tiles.json')))
    tatlas = read_png(os.path.join(A, 'tiles', 'atlas_tiles.png'))
    for y in range(H):
        for x in range(W):
            tid = tiles[y][x]
            cx, cy = (tid % 8) * 64, (tid // 8) * 32
            cell = tatlas.crop(cx, cy, 64, 32)
            wx, wy = tile_to_world(x, y)
            img.paste(cell, int(wx) + OX, int(wy) + OY)
    bmeta = json.load(open(os.path.join(A, 'buildings', 'buildings_meta.json')))
    items = []
    for b in buildings:
        m = bmeta[b['type']]
        # taille empreinte depuis le nom
        size = {'palisade': (1, 1), 'izba': (2, 2), 'khorom': (3, 3), 'church': (3, 3),
                'tower': (2, 2), 'gate': (3, 1), 'cathedral': (5, 5), 'taverne': (3, 2)}[b['type']]
        wx, wy = tile_to_world(b['x'], b['y'])
        base_y = wy + (size[0] + size[1]) * 16  # coin sud
        items.append((base_y, 'b', b['type'], wx + OX, wy + OY, m))
    pmeta = json.load(open(os.path.join(A, 'props', 'props_meta.json')))
    for p in props:
        m = pmeta[p['type']]
        wx, wy = tile_to_world(p['x'], p['y'])
        items.append((wy + 16, 'p', p['type'], wx + OX, wy + OY, m))
    # unités (héros) aux spawns
    hmeta = json.load(open(os.path.join(A, 'sprites', 'atlas_chr_heroes.json')))
    hatlas = read_png(os.path.join(A, 'sprites', 'atlas_chr_heroes.png'))
    for i, (sx, sy) in enumerate(mp['spawns']['squad']):
        wx, wy = tile_to_world(sx, sy)
        items.append((wy + 24, 'u', i, wx + OX, wy + OY, None))
    items.sort(key=lambda it: it[0])
    for base_y, kind, typ, wx, wy, m in items:
        if kind == 'b':
            tex = read_png(os.path.join(ROOT, m['file']))
            img.paste(tex, int(wx - m['anchor_x']), int(base_y - m['anchor_y']))
        elif kind == 'p':
            tex = read_png(os.path.join(ROOT, m['file']))
            img.paste(tex, int(wx - m['anchor_x'] + 32), int(wy + 16 - m['anchor_y']))
        else:
            row = hmeta['rows'][['volodymyr', 'rostislav', 'sviatoslav', 'dobrogost'][typ]]
            cell = hatlas.crop(2 * hmeta['stride_x'], (row + 0) * hmeta['stride_y'], 24, 32)  # walk0, face
            img.paste(cell, int(wx + 32 - 12), int(wy + 16 - 32))
    out = os.path.join(ROOT, 'maps', 'map01_preview.png')
    img.save(out)
    print('preview:', out, img.w, 'x', img.h)

preview()
