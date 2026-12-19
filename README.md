# NFS Most Wanted (PS2) en HD sur Batocera

Boîte à outils pour faire tourner **ta propre copie** de *Need for Speed: Most Wanted* (PS2)
sur Batocera avec :

- un rendu jusqu'en 4K (rendu interne 6x), en 16:9, sans entrelacement ;
- des textures retravaillées par IA (Real-ESRGAN), chargées par PCSX2 à la place des textures d'origine ;
- un profil par jeu qui ne touche à aucun de tes autres jeux PS2 ;
- un modèle de patches gameplay (`.pnach`).

Ce dépôt ne contient **ni le jeu, ni ses textures**. Tout se fabrique sur ta machine, à partir
de ton ISO que PCSX2 lit tel quel. L'ISO n'est jamais modifié.

```
batocera/install_batocera.sh      installateur à lancer sur Batocera
batocera/nfsmw-hd.conf.template   réglages PCSX2 du profil (clés Batocera vérifiées)
tools/nfsmw_hd.py                 dumps -> textures HD (Real-ESRGAN ou repli Lanczos)
cheats/nfsmw-gameplay.pnach.template  modèle de patches gameplay
docs/GAMEPLAY.md                  jouabilité : manette, volant, fluidité, cheats
docs/tuto-installation.pdf        tutoriel d'installation pas à pas (PDF)
tests/                            tests du script de textures (pytest)
```

---

## 0. Prérequis

| Élément | Détail |
|---|---|
| Batocera | Version récente avec PCSX2 2.x (testé sur les clés de PCSX2 v2.9) |
| ISO | Dans `/userdata/roms/ps2/`, copié depuis ton disque. Le format `.chd` marche aussi |
| BIOS PS2 | Dans `/userdata/bios/`, extrait de ta console |
| GPU | Vulkan obligatoire. Le profil `ultra` (6x) vise une carte de gamme RTX 3070 / RX 6800 ou mieux |
| Serial | Version européenne (PAL) : en général `SLES-53857`, mais il existe plusieurs éditions PAL. **Lis le tien** dans la fiche du jeu et remplace-le partout dans les commandes |

Accès au terminal de Batocera : en SSH (`ssh root@batocera.local`), ou en copiant ce dossier
dans le partage réseau `\\BATOCERA\share`, qui correspond à `/userdata` sur la machine.

```bash
cd /userdata/nfsmw   # là où tu as copié ce dépôt
chmod +x batocera/install_batocera.sh
```

## 1. Profil graphique (5 minutes, gain immédiat)

Lance le jeu **une fois** pour que PCSX2 crée sa configuration, quitte, puis :

```bash
batocera/install_batocera.sh profile "Need for Speed - Most Wanted (Europe).iso" ultra
```

Mets le **nom exact** de ton fichier, tel qu'il apparaît dans `/userdata/roms/ps2/`.

| Preset | Rendu interne | Précision du blending | Pour |
|---|---|---|---|
| `ultra` | 6x (~4K) | Élevée | PC puissant, écran 4K |
| `high`  | 4x (~1440p) | Moyenne | Écran 1440p, ou si `ultra` saccade |
| `safe`  | 3x (~1080p) | Basique | Dépannage |

Ce que le profil active :

- **Rendu** : Vulkan, filtrage anisotrope 16x, trilinéaire et filtrage bilinéaire « PS2 »
  (le filtrage forcé crée des artefacts sur les routes et les décors), mipmapping, dithering non agrandi.
- **Image** : format 16:9 avec les patches widescreen intégrés à PCSX2, patches anti-entrelacement,
  désentrelacement adaptatif pour les vidéos, anti-flou, synchronisation verticale, pas de bordure (bezel).
- **Textures** : préchargement complet (indispensable aux textures HD), chargement des remplacements,
  et, dans `PCSX2.ini`, préchargement de tout le pack au démarrage pour éviter les saccades en pleine course.
- **Cheats** activés, pour l'étape 4.

Chaque fichier modifié est sauvegardé en `*.bak-<date>`. Relancer la commande remplace le bloc,
elle ne crée pas de doublon.
Vérifier : `batocera/install_batocera.sh status SLES-53857`.

### Version européenne (PAL, en français) : à savoir

- **50 / 60 Hz** : si le jeu te propose de choisir l'affichage au démarrage, prends **60 Hz**.
  Le jeu est plus fluide et réagit mieux. En 50 Hz, il tourne plus lentement et saccade sur un écran 60 Hz.
- **Patches widescreen et anti-entrelacement** : PCSX2 les choisit selon le CRC de **ta** version.
  Si l'image reste étirée en 16:9 au lieu d'être vraiment élargie, c'est qu'il n'y a pas de patch
  pour ton édition PAL. Mets alors le format d'image sur 4:3 (`pcsx2_ratio=4:3`) : l'image sera exacte, avec des bandes noires.
- **Textures** : le pack HD est lié au serial. Il se range dans `textures/SLES-…/replacements`, et un pack
  fait pour la version US ne se chargerait pas. Les menus et le HUD en français font partie des dumps :
  pense à `--ui-glob` (étape 3) pour que le texte reste net.

> Si un réglage pose problème, l'option correspondante est aussi accessible depuis l'interface de
> Batocera : options avancées du jeu (appui long sur le jeu), rubrique PCSX2.
> Le réglage d'interface et la ligne du fichier `batocera.conf` sont la même chose.

## 2. Récupérer les textures du jeu (dump)

PCSX2 enregistre chaque texture affichée à l'écran. Ces fichiers servent de base à la version HD.

```bash
batocera/install_batocera.sh dump on
```

Joue ensuite **longtemps et partout**, car seules les textures affichées sont enregistrées :

- les menus, le garage, la boutique de pièces, la carte et la liste noire ;
- les trois quartiers de Rockport, de jour, avec et sans pluie ;
- les poursuites de police (barrages, hélicoptère, herses) ;
- les voitures de la liste noire et les pièces de tuning visuel.

Puis :

```bash
batocera/install_batocera.sh dump off
batocera/install_batocera.sh status SLES-53857   # nombre de textures enregistrées
```

Le dossier des dumps est affiché par `status`, en général `/userdata/system/configs/PCSX2/textures/<SERIAL>/dumps`.
Pense à désactiver le dump à la fin : il ralentit le jeu.

## 3. Fabriquer les textures HD

À lancer sur Batocera ou sur un autre PC, où Python 3 et Pillow sont installés.

**Pour la vraie qualité « IA »**, installe `realesrgan-ncnn-vulkan`
(versions publiées sur le GitHub du projet *Real-ESRGAN* de xinntao). Place le binaire et son dossier `models/`
dans ton `PATH`. Sans lui, le script passe sur un agrandissement Lanczos avec renforcement de la netteté : c'est propre, mais nettement moins détaillé.

```bash
pip install pillow
python3 tools/nfsmw_hd.py upscale \
    --dumps /userdata/system/configs/PCSX2/textures/SLES-53857/dumps \
    --out   ./pack/SLES-53857/replacements \
    --scale 4 --max-size 2048
```

Ce que fait le script :

- Les textures 3D (routes, façades, voitures) passent par le modèle `realesrgan-x4plus`.
- Les éléments d'interface que tu désignes avec `--ui-glob "motif*"` passent par le modèle `x4plus-anime`,
  qui garde les bords nets (texte, compteur de vitesse).
- La **couche de transparence** est agrandie à part. Sans ça, l'IA crée des halos autour des grillages,
  des arbres et des vitres.
- Les textures unies ou minuscules sont copiées sans être agrandies : aucun gain visuel, seulement de la VRAM en plus.
- Un **contrôle** final signale les fichiers orphelins et estime la VRAM utilisée (alerte au-delà de `--vram-budget`, 6000 Mo par défaut).

Options utiles : `--dry-run` (voir le tri sans rien produire), `--gpu 0`, `--overwrite`, `--no-ai`.
Le script est relançable : il ne retraite pas ce qui est déjà fait.

Conseil qualité : après un premier passage, ouvre les textures du dossier `replacements`.
Si une texture est ratée (texte baveux, motif répétitif cassé), **supprime-la** :
PCSX2 reviendra à l'original pour celle-là seulement. Tu peux aussi la retoucher à la main
dans GIMP ou Photoshop, en gardant **exactement le même nom de fichier**.

Installation du pack :

```bash
batocera/install_batocera.sh textures SLES-53857 ./pack/SLES-53857/replacements
```

## 4. Gameplay

Voir [`docs/GAMEPLAY.md`](docs/GAMEPLAY.md) : réglage manette et gâchettes analogiques, volant,
fluidité, et méthode pour remplir le modèle `.pnach` (argent, niveau de recherche, nitro, speedbreaker).

## Dépannage

| Symptôme | Piste |
|---|---|
| Textures HD non chargées | Vérifie avec `status` le serial et le dossier, et que le préchargement des textures est sur « Full ». Les noms de fichiers ne doivent pas être modifiés |
| Saccades à l'arrivée dans une zone | Lance `profile` pour activer le préchargement complet. Si ça persiste, baisse `--max-size` à 1024 |
| Lignes ou contours sur les routes | Preset `high`, ou réglage du filtrage de texture sur « Bilinear (PS2) » |
| Image coupée ou étirée | Désactive le bezel ; le 16:9 et les patches widescreen doivent être activés ensemble |
| Ralentissements en 6x | Preset `high`. Le blending « Élevé » coûte cher au GPU |
| Revenir en arrière | Restaure `batocera.conf.bak-*` et `PCSX2.ini.bak-*`, ou supprime le bloc `# >>> nfsmw-hd` |

## Tests

```bash
python3 -m pytest -q tests
```
