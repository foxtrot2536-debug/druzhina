# DRUZHINA — prototype P0

Jeu tactique temps réel en fausse 3D isométrique (façon **Syndicate 1993 / Satellite Reign**),
univers **Kyivska Rus', XIIe siècle**. Équipe de 4 guerriers de Kiev.

## Lancer

1. Installer **Godot 4.2+** (https://godotengine.org).
2. Ouvrir le dossier `druzhina/` comme projet (`project.godot`), ou glisser `project.godot` dans Godot.
3. F5 pour lancer. La carte `maps/map01.json` se charge : kremlin de Kiev miniature.

## Contrôles (P0)

| Entrée | Action |
|---|---|
| Clic gauche | sélectionner une unité |
| Clic gauche + glisser | sélection au rectangle (tout le squad) |
| Clic droit | ordonner : déplacer (formation) / attaquer l'ennemi cliqué |
| Clic milieu + glisser | panoramique caméra |
| Bords d'écran | panoramique |
| Molette / Z / X | zoom Z1 (éloigné, défaut) / Z2 / Z3 (proche) |
| 1–4 | sélectionne le héros n°1–4 (boutons Select aussi) |
| Tab | cycle entre les unités |
| Espace | pause |
| Boutons 1x/2x/4x | vitesse de jeu |
| Boutons capacité | Cri de guerre / Œil de faucon / … |

Objectif P0 : amener un héros à la case dorée de la minimap (la Porte Dorée, au sud).

## Ce qui est implémenté (P0)

- Rendu isométrique custom : tuiles 64×32, **caméra éloignée Z1 par défaut** (persos ~12–16 px).
- 4 héros avec **8 orientations distinctes** et **cycle de marche 4 frames distinct**, démarche propre à chacun, contour 1 px baké, sprites 24×32 dans un atlas.
- Sélection clic/rectangle, ordres de déplacement avec **pathfinding A\*** et formation, attaque au clic.
- Ennemis avec IA patrouille → alerte → poursuite/attaque, **brouillard de guerre 3 états**, cônes de vision + LOS.
- HUD : barre basse (portraits, PV, arme, sélection), capacités, vitesses, **minimap 200 px**, panneau de sélection avec stats.
- Carte générée procéduralement (kremlin, Porte Dorée, cathédrale à dômes dorés, marché, taverne, rivière + pont, champs, forêt).
- Assets 100 % générés par `tools/gen_assets.py` / `tools/gen_map.py` (pure Python stdlib, PNG maison).

## Arborescence

```
druzhina/
  project.godot  src/main.tscn
  src/    main.gd world.gd unit.gd squad.gd cam.gd hud.gd entity.gd data.gd
  data/   heroes.json enemies.json equipment.json
  maps/   map01.json (+ previews PNG de QA)
  assets/ sprites/ tiles/ buildings/ props/ fx/ ui/  (+ meta JSON)
  tools/  pixlib.py gen_assets.py gen_map.py validate.py
```

## Régénérer les assets / la carte

```bash
python3 tools/gen_assets.py   # atlas persos 8 dirs x 11 frames, tuiles, bâtiments, props, fx
python3 tools/gen_map.py      # maps/map01.json + previews
python3 tools/validate.py     # vérifie JSON, meta, références de fichiers
```

## Prochaines étapes (P1)

- Écran d'armurerie + inventaire/charge (CHG), équipement échangeable entre les 4 héros
- Toutes les armes à distance avec projectiles (flèches/carreaux) et munitions
- Animaux (loup, ours, sanglier, aurochs), cavaliers polovtses, arbalétriers sur remparts
- Portes ouvrantes, coffres, torches, jour/nuit
- 10 missions complètes, XP/niveaux, sauvegarde
- Audio (musique slave, SFX), localisation FR/EN/UK/RU

Voir le document de production complet : bibliothèque `druzhina-game` → `DRUZHINA_document_de_production_v1.0.md`.
