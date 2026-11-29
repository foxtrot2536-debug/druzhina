#!/usr/bin/env python3
# gen_assets.py — génère tous les assets pixel art du prototype P0 de DRUZHINA.
# Pure stdlib. Sorties dans assets/ + meta JSON pour le moteur (Godot).
import os, json, math, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import Img, write_png, tile_diamond, iso_footprint, iso_box, gable_roof, tent_roof, dome

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
A = os.path.join(ROOT, 'assets')
random.seed(1169)

DIRS = ['s', 'sw', 'w', 'nw', 'n', 'ne', 'e', 'se']          # 0..7
FRAMES = ['idle0', 'idle1', 'walk0', 'walk1', 'walk2', 'walk3',
          'atk0', 'atk1', 'atk2', 'death0', 'death1']         # 0..10
NFRAMES = len(FRAMES)
STRIDE_X, STRIDE_Y = 25, 33   # cellule 24x32 + 1 px de marge (pas de fusion de contours)
CW, CH = 24, 32

STEEL = (198, 204, 214, 255)
STEEL_D = (120, 126, 136, 255)
WOOD = (110, 78, 46, 255)
WOOD_D = (80, 56, 32, 255)
SKIN = (226, 190, 150, 255)
DARK = (24, 18, 14, 255)
RED = (190, 40, 36, 255)

TYPES = {
    'volodymyr':  dict(kaftan=(150, 42, 38, 255),  trim=(222, 192, 120, 255), mail=(148, 154, 164, 255), helm=(122, 128, 138, 255), legs=(70, 52, 40, 255),  boots=(48, 34, 24, 255), hair=(178, 88, 40, 255), weapon='sword',    shield=True,  hat=False, mailshirt=True,  beard=True),
    'rostislav':  dict(kaftan=(52, 128, 62, 255),  trim=(230, 210, 140, 255), mail=(140, 146, 156, 255), helm=(112, 118, 128, 255), legs=(62, 46, 36, 255),  boots=(46, 33, 23, 255), hair=(58, 40, 26, 255), weapon='poleaxe',  shield=False, hat=False, mailshirt=False, beard=False),
    'sviatoslav': dict(kaftan=(142, 96, 56, 255),  trim=(210, 180, 110, 255), mail=(0, 0, 0, 0),           helm=(0, 0, 0, 0),          legs=(92, 72, 52, 255),  boots=(60, 46, 30, 255), hair=(42, 30, 20, 255), weapon='bow',      shield=False, hat=True,  mailshirt=False, beard=False),
    'dobrogost':  dict(kaftan=(52, 82, 172, 255),  trim=(222, 200, 130, 255), mail=(150, 156, 166, 255), helm=(116, 122, 132, 255), legs=(56, 46, 62, 255),  boots=(40, 33, 42, 255), hair=(32, 26, 22, 255), weapon='crossbow', shield=False, hat=False, mailshirt=True,  beard=False),
    # --- PNJ ---
    'garde_souzdal': dict(kaftan=(96, 106, 138, 255), trim=(200, 190, 150, 255), mail=(148, 154, 164, 255), helm=(118, 124, 134, 255), legs=(60, 52, 66, 255), boots=(40, 34, 40, 255), hair=(30, 26, 22, 255), weapon='axe', shield=True, hat=False, mailshirt=True, beard=False),
    'druzhinnik':    dict(kaftan=(70, 92, 146, 255),  trim=(210, 190, 130, 255), mail=(150, 156, 166, 255), helm=(120, 126, 136, 255), legs=(56, 46, 60, 255), boots=(40, 33, 40, 255), hair=(40, 30, 22, 255), weapon='sword', shield=True, hat=False, mailshirt=True, beard=True),
    'polovets_arc':  dict(kaftan=(164, 132, 62, 255), trim=(220, 200, 140, 255), mail=(0, 0, 0, 0), helm=(0, 0, 0, 0), legs=(96, 76, 54, 255), boots=(62, 48, 32, 255), hair=(30, 22, 16, 255), weapon='bow', shield=False, hat=True, mailshirt=False, beard=False),
}

def draw_unit_cell(pal, d, f):
    """Dessine un personnage dans une cellule 24x32. d: index direction, f: index frame."""
    img = Img(CW, CH)
    name = DIRS[d]
    back = name in ('n', 'nw', 'ne')
    profile = name in ('e', 'w')
    face_dx = {'s': 0, 'se': 1, 'sw': -1, 'e': 2, 'w': -2, 'n': 0, 'ne': 1, 'nw': -1}[name]
    # --- animation ---
    bob = -1 if f in (1, 3, 5) else 0            # passing / respiration
    if f == 9:   # death0 : chute
        img.rect(2, 24, 12, 27, pal['legs']); img.rect(12, 25, 20, 28, pal['legs'])
        img.rect(6, 21, 18, 26, pal['kaftan']); img.rect(7, 20, 17, 21, pal['trim'])
        img.disc(20, 23, 3, SKIN); img.tri((17, 22), (23, 22), (20, 18), pal['helm'] if pal['helm'][3] else pal['hair'])
        return img
    if f == 10:  # death1 : allongé
        img.rect(2, 27, 20, 30, pal['kaftan']); img.rect(2, 28, 20, 29, pal['trim'])
        img.rect(4, 26, 10, 28, pal['legs'])
        img.disc(21, 28, 3, SKIN); img.disc(21, 27, 2, pal['helm'] if pal['helm'][3] else pal['hair'])
        return img
    # --- jambes (frames walk distinctes) ---
    if f == 2:      # walk0 : jambe gauche en avant
        img.rect(7, 22, 10, 31, pal['legs']); img.rect(13, 22, 15, 30, pal['legs'])
    elif f == 4:    # walk2 : jambe droite en avant
        img.rect(8, 22, 10, 30, pal['legs']); img.rect(13, 22, 16, 31, pal['legs'])
    elif f in (6, 7, 8):  # attaque : jambes écartées ( garde)
        img.rect(7, 22, 10, 30, pal['legs']); img.rect(14, 22, 16, 30, pal['legs'])
    else:
        img.rect(8, 22, 10, 30, pal['legs']); img.rect(13, 22, 15, 30, pal['legs'])
    img.rect(7, 29, 11, 31, pal['boots']); img.rect(13, 29, 16, 31, pal['boots'])
    # --- torse ---
    img.rect(9, 11 + bob, 14, 12 + bob, pal['kaftan'])
    img.rect(7, 12 + bob, 16, 21 + bob, pal['mail'] if pal['mailshirt'] else pal['kaftan'])
    if not pal['mailshirt']:
        img.rect(7, 12 + bob, 16, 21 + bob, pal['kaftan'])
        img.rect(9, 13 + bob, 14, 20 + bob, pal['mail'] if pal['mail'][3] else pal['kaftan'])
    img.rect(7, 19 + bob, 16, 20 + bob, pal['trim'])  # ceinture
    # --- bras ---
    img.rect(5, 13 + bob, 6, 18 + bob, pal['kaftan']); img.rect(17, 13 + bob, 18, 18 + bob, pal['kaftan'])
    img.rect(5, 18 + bob, 6, 19 + bob, SKIN); img.rect(17, 18 + bob, 18, 19 + bob, SKIN)
    # --- tête ---
    if back:
        img.rect(9, 5 + bob, 14, 11 + bob, pal['hair'])
        if pal['mailshirt'] or True:
            img.rect(8, 10 + bob, 15, 16 + bob, pal['mail'] if pal['mail'][3] else pal['kaftan'])  # aventail
        if pal['hat']:
            img.tri((8, 6 + bob), (15, 6 + bob), (12, 0 + bob), (96, 64, 32, 255))
        else:
            img.tri((8, 6 + bob), (15, 6 + bob), (12, 0 + bob), pal['helm'])
            img.rect(8, 6 + bob, 15, 7 + bob, STEEL_D)
    elif profile:
        img.rect(10, 5 + bob, 15, 11 + bob, SKIN)
        img.set(15, 8 + bob, SKIN)                 # nez
        img.set(13, 7 + bob, DARK)                 # œil
        if pal['hat']:
            img.tri((9, 6 + bob), (16, 6 + bob), (14, 0 + bob), (96, 64, 32, 255))
        else:
            img.tri((9, 6 + bob), (16, 6 + bob), (13, 0 + bob), pal['helm'])
            img.rect(14, 7 + bob, 15, 9 + bob, pal['helm'])  # nasal de profil
    else:
        img.rect(9, 5 + bob, 14, 11 + bob, SKIN)
        img.set(10 + face_dx, 8 + bob, DARK); img.set(13 + face_dx, 8 + bob, DARK)  # yeux
        if pal['hat']:
            img.tri((8, 6 + bob), (15, 6 + bob), (12, 0 + bob), (96, 64, 32, 255))
            img.rect(7, 6 + bob, 16, 7 + bob, (70, 46, 24, 255))
        else:
            img.tri((8, 6 + bob), (15, 6 + bob), (12, 0 + bob), pal['helm'])           # casque conique
            img.rect(8, 6 + bob, 15, 7 + bob, STEEL_D)
            img.rect(11 + face_dx, 7 + bob, 12 + face_dx, 10 + bob, pal['helm'])       # nasal
        if pal['beard']:
            img.rect(9 + face_dx, 10 + bob, 14, 12 + bob, pal['hair'])
    # --- armes (main droite) ---
    hx, hy = (18, 17 + bob) if profile else (17, 18 + bob)
    w = pal['weapon']
    if f in (6, 7, 8):
        ang = (-2.2, 0.0, 0.9)[f - 6]   # atk0 : en arrière, atk1 : devant, atk2 : retombée
    else:
        ang = 1.25 if not profile else 0.15  # tenue basse
    if w == 'sword':
        tip = (hx + 9 * math.cos(ang), hy + 9 * math.sin(ang))
        img.line(hx, hy, tip[0], tip[1], STEEL, 2)
        img.disc(hx, hy, 1.6, WOOD_D)
    elif w == 'axe':
        tip = (hx + 8 * math.cos(ang), hy + 8 * math.sin(ang))
        img.line(hx, hy, tip[0], tip[1], WOOD, 2)
        img.line(tip[0], tip[1], tip[0] + 4 * math.cos(ang + 1.2), tip[1] + 4 * math.sin(ang + 1.2), STEEL, 2)
    elif w == 'poleaxe':
        tip = (hx + 13 * math.cos(ang), hy + 13 * math.sin(ang))
        img.line(hx, hy, tip[0], tip[1], WOOD, 2)
        img.line(tip[0], tip[1], tip[0] + 5 * math.cos(ang + math.pi / 2), tip[1] + 5 * math.sin(ang + math.pi / 2), STEEL, 2)
        img.line(tip[0], tip[1], tip[0] + 5 * math.cos(ang - math.pi / 2), tip[1] + 5 * math.sin(ang - math.pi / 2), STEEL, 2)
    elif w == 'bow':
        if profile:
            for a in range(100, 261, 8):
                rad = math.radians(a)
                img.set(hx + 8 * math.cos(rad), hy + 9 * math.sin(rad), WOOD)
            img.line(hx + 8 * math.cos(math.radians(100)), hy + 9 * math.sin(math.radians(100)),
                     hx + 8 * math.cos(math.radians(260)), hy + 9 * math.sin(math.radians(260)), (230, 225, 210, 255), 1)
        else:
            img.line(4, 8 + bob, 4, 26 + bob, WOOD, 2)   # arc vertical tenu à gauche
            img.line(6, 8 + bob, 6, 26 + bob, (230, 225, 210, 255), 1)
            if not back:
                for i in range(3):  # flèches du carquois visibles de face
                    img.line(10 + i * 2, 7 + bob, 10 + i * 2, 1 + bob, WOOD, 1)
                    img.set(10 + i * 2, 0 + bob, RED)
            else:
                img.rect(9, 8 + bob, 15, 15 + bob, WOOD_D)  # carquois de dos
    elif w == 'crossbow':
        y = 16 + bob
        img.line(8, y, 22, y, WOOD, 3)          # fût
        img.line(22, y - 5, 22, y + 5, STEEL_D, 2)  # étrier (prod)
        img.line(20, y - 4, 20, y + 4, (230, 225, 210, 255), 1)  # corde
        img.line(12, y, 19, y, DARK, 1)         # carreau
    # --- bouclier (bras gauche) ---
    if pal['shield']:
        if back:
            img.rect(19, 12 + bob, 20, 20 + bob, WOOD)   # tranche
        elif profile:
            img.rect(3, 13 + bob, 4, 19 + bob, WOOD)     # côté éloigné
        else:
            img.disc(5, 15 + bob, 5, (126, 84, 46, 255))
            img.disc(5, 15 + bob, 2, STEEL_D)
            img.line(5, 11 + bob, 5, 19 + bob, RED, 1)
            img.line(1, 15 + bob, 9, 15 + bob, RED, 1)
    return img

def build_character_atlas(types, out_png, out_meta):
    """Atlas : colonnes = frames (11), lignes = type*8 + dir. Cellules 24x32, stride 25x33."""
    n = len(types)
    atlas = Img(NFRAMES * STRIDE_X, n * 8 * STRIDE_Y)
    meta = {"cell_w": CW, "cell_h": CH, "stride_x": STRIDE_X, "stride_y": STRIDE_Y,
            "dirs": DIRS, "frames": FRAMES, "rows": {}}
    for ti, name in enumerate(types):
        meta["rows"][name] = ti * 8
        for d in range(8):
            for f in range(NFRAMES):
                cell = draw_unit_cell(TYPES[name], d, f)
                cell.bake_outline()
                atlas.paste(cell, f * STRIDE_X, (ti * 8 + d) * STRIDE_Y)
        # portrait 48x48 (face, idle0, x2)
        cell = draw_unit_cell(TYPES[name], 0, 0)
        port = cell.scale(2).crop(0, 0, 48, 48)
        port.save(os.path.join(A, 'ui', 'portrait_%s.png' % name))
    atlas.save(out_png)
    with open(out_meta, 'w') as fh:
        json.dump(meta, fh, indent=1)
    print('atlas', out_png, atlas.w, 'x', atlas.h)

# ---------------- tuiles ----------------
TILE_DEFS = [
    # id, nom, base, speckles
    (0,  'grass',       (86, 116, 58, 255),  [(74, 100, 50, 255), (98, 128, 66, 255)]),
    (1,  'grass_dry',   (128, 118, 66, 255), [(112, 102, 56, 255), (142, 130, 76, 255)]),
    (2,  'dirt',        (122, 96, 66, 255),  [(108, 84, 56, 255), (136, 108, 76, 255)]),
    (3,  'cobble',      (118, 116, 110, 255),[(100, 98, 94, 255), (132, 130, 124, 255)]),
    (4,  'wood_floor',  (150, 110, 70, 255), [(128, 92, 56, 255), (168, 126, 84, 255)]),
    (5,  'water0',      (62, 108, 158, 255), [(84, 132, 182, 255)]),
    (6,  'water1',      (62, 108, 158, 255), [(84, 132, 182, 255)]),
    (7,  'bank',        (150, 132, 92, 255), [(132, 114, 78, 255)]),
    (8,  'wheat',       (188, 158, 74, 255), [(168, 138, 60, 255), (206, 176, 92, 255)]),
    (9,  'straw',       (176, 148, 88, 255), [(158, 130, 74, 255)]),
    (10, 'ash',         (70, 66, 62, 255),   [(58, 54, 50, 255), (84, 80, 74, 255)]),
    (11, 'snow',        (214, 222, 228, 255),[(198, 208, 216, 255)]),
    (12, 'church_floor',(150, 146, 138, 255),[(136, 132, 124, 255)]),
    (13, 'bridge',      (140, 102, 62, 255), [(120, 86, 50, 255)]),
    (14, 'path',        (134, 108, 74, 255), [(120, 94, 64, 255), (148, 120, 84, 255)]),
    (15, 'market',      (128, 112, 92, 255), [(114, 98, 80, 255), (142, 124, 104, 255)]),
]

def build_tiles():
    cols, rows = 8, 2
    atlas = Img(cols * 64, rows * 32)
    meta = {"tile_w": 64, "tile_h": 32, "cols": cols, "tiles": {}}
    for tid, name, base, speck in TILE_DEFS:
        cx, cy = (tid % cols) * 64, (tid // cols) * 32
        tile_diamond(atlas, cx, cy, base, speck, seed=tid * 7 + 1)
        meta["tiles"][name] = tid
        if name.startswith('water'):
            # vagues décalées selon la frame
            off = 0 if name == 'water0' else 8
            for wy in (6, 14, 22, 30):
                for i in range(6):
                    atlas.set(cx + 8 + ((i * 9 + off + wy * 3) % 48), cy + wy, (120, 168, 208, 255))
        if name == 'cobble':
            for i in range(0, 64, 16):
                atlas.line(cx + i, cy + 4, cx + i - 8, cy + 28, (96, 94, 88, 255), 1)
        if name == 'wood_floor' or name == 'bridge':
            for wy in range(4, 32, 8):
                atlas.line(cx + 2, cy + wy, cx + 62, cy + wy, (120, 86, 50, 255), 1)
        if name == 'wheat':
            for i in range(4, 64, 5):
                atlas.line(cx + i, cy + 6, cx + i, cy + 26, (160, 130, 52, 255), 1)
    atlas.save(os.path.join(A, 'tiles', 'atlas_tiles.png'))
    with open(os.path.join(A, 'tiles', 'atlas_tiles.json'), 'w') as fh:
        json.dump(meta, fh, indent=1)
    print('tiles ok', len(TILE_DEFS))

# ---------------- bâtiments ----------------
LOG = (122, 88, 54, 255); LOG_D = (96, 68, 40, 255)
LOG_L = (146, 108, 66, 255)
STONE = (206, 200, 186, 255); STONE_D = (172, 166, 152, 255); STONE_L = (228, 224, 212, 255)
ROOF = (140, 62, 46, 255); ROOF_D = (110, 46, 34, 255)
GOLD = (212, 175, 55, 255)
DOOR = (52, 36, 22, 255)
WIN = (250, 230, 160, 255)

def _finish_building(img, name, anchor):
    """Recadre sur la bbox et écrit le PNG + meta (anchor = point d'ancrage au sol)."""
    bb = img.bbox()
    x0, y0, x1, y1 = bb
    out = img.crop(x0, y0, x1 - x0 + 1, y1 - y0 + 1)
    out.save(os.path.join(A, 'buildings', name + '.png'))
    return {"file": "assets/buildings/%s.png" % name, "w": out.w, "h": out.h,
            "anchor_x": anchor[0] - x0, "anchor_y": anchor[1] - y0}

def build_buildings():
    meta = {}
    # palissade 1x1 (h=44)
    img = Img(96, 92); p0, p1, p2, p3 = iso_footprint(48, 56, 1, 1)
    for i in range(5):
        x = p0[0] - 24 + i * 12
        img.rect(x, p0[1] - 40, x + 9, p0[1] + 12, LOG if i % 2 == 0 else LOG_L)
        img.tri((x, p0[1] - 40), (x + 9, p0[1] - 40), (x + 4, p0[1] - 48), LOG_D)
    meta['palisade'] = _finish_building(img, 'palisade', (p2[0], p2[1]))
    # izba 2x2
    img = Img(200, 142); p0, p1, p2, p3 = iso_box(img, 100, 70, 2, 2, 40, (150, 112, 70, 255), LOG, LOG_L)
    for yy in range(6):
        img.line(p3[0], p3[1] - 4 - yy * 6, p2[0], p2[1] - 4 - yy * 6, LOG_D, 1)
    gable_roof(img, p0, p1, p2, p3, 40, 22, ROOF, ROOF_D)
    img.rect(p2[0] - 8, p2[1] - 22, p2[0] - 1, p2[1] - 2, DOOR)
    img.rect(p3[0] + 6, p3[1] - 26, p3[0] + 13, p3[1] - 18, WIN)
    meta['izba'] = _finish_building(img, 'izba', (p2[0], p2[1]))
    # khorom 3x3 (étage)
    img = Img(260, 206); p0, p1, p2, p3 = iso_box(img, 130, 100, 3, 3, 64, (168, 130, 84, 255), LOG, LOG_L)
    gable_roof(img, p0, p1, p2, p3, 64, 26, ROOF, ROOF_D)
    img.rect(p2[0] - 10, p2[1] - 30, p2[0] - 1, p2[1] - 2, DOOR)
    for i in range(3):
        img.rect(p3[0] + 8 + i * 14, p3[1] - 50, p3[0] + 15 + i * 14, p3[1] - 40, WIN)
    meta['khorom'] = _finish_building(img, 'khorom', (p2[0], p2[1]))
    # église en bois 3x3 : nef + toit en tente + dôme
    img = Img(260, 208); p0, p1, p2, p3 = iso_box(img, 130, 100, 3, 3, 56, (222, 214, 196, 255), STONE, STONE_L)
    ax, ay = tent_roof(img, p0, p1, p2, p3, 56, 46, (150, 70, 50, 255), (120, 54, 38, 255))
    dome(img, ax, ay - 6, 9)
    img.rect(p2[0] - 7, p2[1] - 26, p2[0] - 1, p2[1] - 2, DOOR)
    meta['church'] = _finish_building(img, 'church', (p2[0], p2[1]))
    # tour de guet 2x2
    img = Img(180, 186); p0, p1, p2, p3 = iso_box(img, 90, 110, 2, 2, 84, (150, 112, 70, 255), LOG, LOG_L)
    ax, ay = tent_roof(img, p0, p1, p2, p3, 84, 30, ROOF, ROOF_D)
    dome(img, ax, ay - 4, 6)
    for i in range(4):  # crénaux
        img.rect(p3[0] + 4 + i * 14, p3[1] - 88, p3[0] + 10 + i * 14, p3[1] - 82, LOG_D)
    meta['tower'] = _finish_building(img, 'tower', (p2[0], p2[1]))
    # Porte Dorée 3x1
    img = Img(280, 166)
    p0, p1, p2, p3 = iso_footprint(140, 90, 3, 1)
    img.poly([p3, p2, (p2[0], p2[1] - 56), (p3[0], p3[1] - 56)], LOG)
    img.poly([p1, p2, (p2[0], p2[1] - 56), (p1[0], p1[1] - 56)], LOG_L)
    img.poly([(p0[0], p0[1] - 56), (p1[0], p1[1] - 56), (p2[0], p2[1] - 56), (p3[0], p3[1] - 56)], (160, 122, 76, 255))
    img.rect(p2[0] - 12, p2[1] - 34, p2[0] - 2, p2[1] - 2, DOOR)
    img.rect(p2[0] - 12, p2[1] - 34, p2[0] - 2, p2[1] - 30, GOLD)
    dome(img, p0[0] + 20, p0[1] - 62, 8); dome(img, p1[0] - 20, p1[1] - 62, 8)
    meta['gate'] = _finish_building(img, 'gate', (p2[0], p2[1]))
    # cathédrale 5x5 (Sainte-Sophie style)
    img = Img(420, 290); p0, p1, p2, p3 = iso_box(img, 210, 116, 5, 5, 80, STONE_L, STONE, STONE_D)
    tent_roof(img, p0, p1, p2, p3, 80, 30, (170, 172, 178, 255), (140, 142, 150, 255))
    cx = (p0[0] + p2[0]) / 2; cy = (p0[1] + p2[1]) / 2 - 80
    dome(img, cx, cy - 40, 16); dome(img, cx - 55, cy - 10, 10); dome(img, cx + 55, cy - 10, 10)
    dome(img, cx - 28, cy + 22, 8); dome(img, cx + 28, cy + 22, 8)
    img.rect(p2[0] - 12, p2[1] - 40, p2[0] - 2, p2[1] - 2, DOOR)
    for i in range(4):
        img.rect(p3[0] + 14 + i * 30, p3[1] - 60, p3[0] + 22 + i * 30, p3[1] - 46, WIN)
    meta['cathedral'] = _finish_building(img, 'cathedral', (p2[0], p2[1]))
    # taverne 3x2
    img = Img(240, 156); p0, p1, p2, p3 = iso_box(img, 120, 64, 3, 2, 48, (150, 112, 70, 255), LOG, LOG_L)
    gable_roof(img, p0, p1, p2, p3, 48, 24, ROOF, ROOF_D)
    img.rect(p2[0] - 9, p2[1] - 26, p2[0] - 1, p2[1] - 2, DOOR)
    img.rect(p3[0] + 8, p3[1] - 30, p3[0] + 15, p3[1] - 22, WIN)
    meta['taverne'] = _finish_building(img, 'taverne', (p2[0], p2[1]))
    with open(os.path.join(A, 'buildings', 'buildings_meta.json'), 'w') as fh:
        json.dump(meta, fh, indent=1)
    print('buildings ok', list(meta))

# ---------------- props ----------------
def build_props():
    meta = {}
    # bouleau
    img = Img(80, 110)
    img.rect(36, 60, 43, 104, (96, 74, 50, 255))
    for cx, cy, r in ((40, 34, 22), (24, 46, 14), (56, 46, 14), (40, 20, 14)):
        img.disc(cx, cy, r, (232, 238, 226, 255))
        for i in range(r):
            img.set(cx - r + i * 2, cy - r // 2 + (i % 3), (40, 44, 40, 255))
    meta['tree_birch'] = _finish_prop(img, 'tree_birch', (40, 104))
    # pin
    img = Img(80, 120)
    img.rect(37, 90, 43, 114, (90, 66, 42, 255))
    img.tri((40, 6), (14, 60), (66, 60), (46, 84, 40, 255))
    img.tri((40, 30), (18, 84), (62, 84), (36, 66, 32, 255))
    meta['tree_pine'] = _finish_prop(img, 'tree_pine', (40, 114))
    # tonneau
    img = Img(40, 44)
    img.rect(8, 8, 31, 38, (120, 86, 50, 255))
    img.ellipse(19, 9, 11, 4, (146, 108, 66, 255))
    img.line(8, 16, 31, 16, WOOD_D, 2); img.line(8, 30, 31, 30, WOOD_D, 2)
    meta['barrel'] = _finish_prop(img, 'barrel', (20, 38))
    # charrette
    img = Img(96, 70)
    img.rect(14, 22, 74, 44, (130, 96, 58, 255))
    img.rect(14, 22, 74, 26, (150, 114, 70, 255))
    img.disc(28, 52, 10, (80, 56, 32, 255)); img.disc(28, 52, 4, (60, 42, 26, 255))
    img.disc(64, 52, 10, (80, 56, 32, 255)); img.disc(64, 52, 4, (60, 42, 26, 255))
    img.line(74, 30, 92, 20, WOOD_D, 3)
    meta['cart'] = _finish_prop(img, 'cart', (46, 60))
    # tas de foin
    img = Img(70, 50)
    img.tri((35, 6), (6, 44), (64, 44), (196, 166, 88, 255))
    img.tri((35, 6), (20, 44), (50, 44), (176, 146, 70, 255))
    meta['hay'] = _finish_prop(img, 'hay', (35, 44))
    # rocher
    img = Img(50, 36)
    img.poly([(4, 32), (10, 12), (28, 4), (44, 14), (48, 32)], (128, 126, 120, 255))
    img.poly([(10, 12), (28, 4), (30, 32), (4, 32)], (110, 108, 102, 255))
    meta['rock'] = _finish_prop(img, 'rock', (26, 32))
    # étal de marché
    img = Img(80, 60)
    img.rect(6, 30, 74, 52, (110, 80, 48, 255))
    img.rect(10, 12, 14, 52, WOOD_D); img.rect(66, 12, 70, 52, WOOD_D)
    img.tri((4, 12), (76, 12), (66, 0), (160, 60, 50, 255))
    img.tri((4, 12), (76, 12), (40, 4), (200, 150, 70, 255))
    img.disc(24, 34, 4, (200, 60, 50, 255)); img.disc(38, 36, 4, (230, 200, 90, 255)); img.disc(52, 34, 4, (90, 140, 70, 255))
    meta['stall'] = _finish_prop(img, 'stall', (40, 52))
    with open(os.path.join(A, 'props', 'props_meta.json'), 'w') as fh:
        json.dump(meta, fh, indent=1)
    print('props ok', list(meta))

def _finish_prop(img, name, anchor):
    bb = img.bbox(); x0, y0, x1, y1 = bb
    out = img.crop(x0, y0, x1 - x0 + 1, y1 - y0 + 1)
    out.save(os.path.join(A, 'props', name + '.png'))
    return {"file": "assets/props/%s.png" % name, "w": out.w, "h": out.h,
            "anchor_x": anchor[0] - x0, "anchor_y": anchor[1] - y0}

# ---------------- fx ----------------
def build_fx():
    img = Img(160, 160)
    # flèche 8x8 en (0,0)
    img.line(0, 7, 6, 1, (220, 214, 200, 255), 1)
    img.set(7, 0, STEEL); img.set(6, 0, STEEL); img.set(7, 1, STEEL)
    # slash 32x32 en (16,0), arc semi-transparent
    for a in range(-60, 61, 6):
        rad = math.radians(a)
        for r in (12, 13, 14):
            img.set(32 + r * math.cos(rad), 16 + r * math.sin(rad), (210, 225, 255, 150))
    # feu 4 frames 32x32 à partir de (64,0)
    for i in range(4):
        ox = 64 + (i % 2) * 40; oy = (i // 2) * 40
        h = 20 + (i % 3) * 4
        img.tri((ox + 16, oy + 32 - h), (ox + 6, oy + 32), (ox + 26, oy + 32), (230, 120, 30, 255))
        img.tri((ox + 16, oy + 32 - h + 8), (ox + 10, oy + 32), (ox + 22, oy + 32), (250, 210, 90, 255))
    img.save(os.path.join(A, 'fx', 'fx.png'))
    meta = {"arrow": [0, 0, 8, 8], "slash": [16, 0, 32, 32], "fire": [[64, 0, 32, 32], [104, 0, 32, 32], [64, 40, 32, 32], [104, 40, 32, 32]]}
    with open(os.path.join(A, 'fx', 'fx_meta.json'), 'w') as fh:
        json.dump(meta, fh, indent=1)
    print('fx ok')

if __name__ == '__main__':
    build_character_atlas(['volodymyr', 'rostislav', 'sviatoslav', 'dobrogost'],
                          os.path.join(A, 'sprites', 'atlas_chr_heroes.png'),
                          os.path.join(A, 'sprites', 'atlas_chr_heroes.json'))
    build_character_atlas(['garde_souzdal', 'druzhinnik', 'polovets_arc'],
                          os.path.join(A, 'sprites', 'atlas_npc.png'),
                          os.path.join(A, 'sprites', 'atlas_npc.json'))
    build_tiles()
    build_buildings()
    build_props()
    build_fx()
    print('ALL ASSETS DONE')
