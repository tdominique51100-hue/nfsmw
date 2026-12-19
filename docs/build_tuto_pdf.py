#!/usr/bin/env python3
"""Génère docs/tuto-installation.pdf (tutoriel d'installation du pack HD).

    python3 docs/build_tuto_pdf.py
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (CondPageBreak, KeepTogether, PageBreak, Paragraph, Preformatted,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

OUT = Path(__file__).with_name("tuto-installation.pdf")
SERIAL = "SLES-53857"
ISO = "Need for Speed - Most Wanted (Europe).iso"

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
pdfmetrics.registerFont(TTFont("Sans", FONT_DIR / "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("Sans-Bold", FONT_DIR / "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("Sans-It", FONT_DIR / "DejaVuSans.ttf"))  # pas d italique utilisé
pdfmetrics.registerFont(TTFont("Mono", FONT_DIR / "DejaVuSansMono.ttf"))
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold", italic="Sans-It")

NAVY = colors.HexColor("#0f1b2d")
ACCENT = colors.HexColor("#e8771e")
INK = colors.HexColor("#1f2933")
MUTED = colors.HexColor("#5b6b7c")
CODE_BG = colors.HexColor("#eef2f6")
INFO = colors.HexColor("#2b6cb0")
WARN = colors.HexColor("#c0392b")
OK = colors.HexColor("#2f855a")
RULE = colors.HexColor("#d5dde5")

W, H = A4
MARGIN = 18 * mm
CONTENT_W = W - 2 * MARGIN

base = dict(fontName="Sans", textColor=INK, fontSize=10, leading=14.5)
S = {
    "body": ParagraphStyle("body", **base, spaceAfter=5),
    "small": ParagraphStyle("small", **{**base, "fontSize": 8.5, "leading": 12, "textColor": MUTED}),
    "h1": ParagraphStyle("h1", **{**base, "fontName": "Sans-Bold", "fontSize": 17, "leading": 22,
                                  "textColor": NAVY, "spaceBefore": 4, "spaceAfter": 8}),
    "h2": ParagraphStyle("h2", **{**base, "fontName": "Sans-Bold", "fontSize": 11.5, "leading": 16,
                                  "textColor": NAVY, "spaceBefore": 8, "spaceAfter": 4}),
    "bullet": ParagraphStyle("bullet", **base, leftIndent=12, bulletIndent=2, spaceAfter=2),
    "cell": ParagraphStyle("cell", **{**base, "fontSize": 9, "leading": 12.5}),
    "cellb": ParagraphStyle("cellb", **{**base, "fontName": "Sans-Bold", "fontSize": 9,
                                        "leading": 12.5, "textColor": colors.white}),
    "code": ParagraphStyle("code", fontName="Mono", fontSize=8.6, leading=12, textColor=NAVY),
    "step_num": ParagraphStyle("step_num", fontName="Sans-Bold", fontSize=15, leading=18,
                               textColor=colors.white, alignment=TA_CENTER),
    "step_title": ParagraphStyle("step_title", fontName="Sans-Bold", fontSize=14, leading=18,
                                 textColor=NAVY),
    "step_meta": ParagraphStyle("step_meta", fontName="Sans", fontSize=8.5, leading=11,
                                textColor=MUTED),
}


def p(text, style="body"):
    return Paragraph(text, S[style])


def bullets(items):
    return [Paragraph(t, S["bullet"], bulletText="•") for t in items]


def code(text, label=None):
    """Bloc de commande sur fond gris, avec une étiquette facultative (où le taper)."""
    rows = []
    if label:
        rows.append([Paragraph(label, ParagraphStyle("lbl", fontName="Sans-Bold", fontSize=7.5,
                                                     leading=10, textColor=MUTED))])
    rows.append([Preformatted(text.strip("\n"), S["code"])])
    t = Table(rows, colWidths=[CONTENT_W])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CODE_BG),
        ("LINEBEFORE", (0, 0), (0, -1), 2.5, NAVY),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 7),
    ]))
    return KeepTogether([t, Spacer(1, 6)])


def callout(kind, title, body):
    color = {"info": INFO, "warn": WARN, "ok": OK, "tip": ACCENT}[kind]
    bg = {"info": "#ebf3fb", "warn": "#fbecea", "ok": "#e9f5ee", "tip": "#fdf1e6"}[kind]
    content = [Paragraph(f"<b>{title}</b>", ParagraphStyle("ct", **{**base, "textColor": color}))]
    content += [Paragraph(b, S["body"]) if isinstance(b, str) else b for b in
                (body if isinstance(body, list) else [body])]
    t = Table([[content]], colWidths=[CONTENT_W])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(bg)),
        ("LINEBEFORE", (0, 0), (0, -1), 3, color),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return KeepTogether([t, Spacer(1, 8)])


def table(header, rows, widths):
    data = [[Paragraph(h, S["cellb"]) for h in header]]
    data += [[Paragraph(c, S["cell"]) for c in r] for r in rows]
    t = Table(data, colWidths=[w * CONTENT_W for w in widths], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f7fa")]),
        ("GRID", (0, 0), (-1, -1), 0.4, RULE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return KeepTogether([t, Spacer(1, 8)])


def step(num, title, where, duration):
    badge = Table([[Paragraph(str(num), S["step_num"])]], colWidths=[12 * mm], rowHeights=[12 * mm])
    badge.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), ACCENT),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROUNDEDCORNERS", [3, 3, 3, 3]),
    ]))
    head = Table([[badge, [Paragraph(title, S["step_title"]),
                           Paragraph(f"Où : {where}   ·   Durée : {duration}", S["step_meta"])]]],
                 colWidths=[16 * mm, CONTENT_W - 16 * mm])
    head.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("LINEBELOW", (0, 0), (-1, -1), 0.8, RULE),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    # Ne jamais laisser un titre d'étape seul en bas de page.
    return [CondPageBreak(70 * mm), Spacer(1, 6), head, Spacer(1, 8)]


def checklist(items):
    rows = [[Paragraph("☐", ParagraphStyle("box", fontName="Sans", fontSize=11, leading=13,
                                           textColor=ACCENT)), Paragraph(i, S["cell"])] for i in items]
    t = Table(rows, colWidths=[7 * mm, CONTENT_W - 7 * mm])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 1.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
    ]))
    return KeepTogether([t, Spacer(1, 8)])


# --------------------------------------------------------------------------
# Mise en page
# --------------------------------------------------------------------------
def on_cover(c, doc):
    c.saveState()
    c.setFillColor(NAVY)
    c.rect(0, H - 118 * mm, W, 118 * mm, stroke=0, fill=1)
    c.setFillColor(ACCENT)
    c.rect(0, H - 121 * mm, W, 3 * mm, stroke=0, fill=1)
    # Bandes de vitesse décoratives
    c.setFillColor(colors.HexColor("#1b2c45"))
    for i, (y, length) in enumerate([(52, 120), (44, 90), (36, 150), (28, 70)]):
        c.rect(W - length * mm, H - y * mm, length * mm, 3.2 * mm, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("Sans", 11)
    c.drawString(MARGIN, H - 30 * mm, "TUTORIEL D'INSTALLATION")
    c.setFont("Sans-Bold", 30)
    c.drawString(MARGIN, H - 48 * mm, "Pack HD")
    c.drawString(MARGIN, H - 61 * mm, "NFS Most Wanted")
    c.setFillColor(ACCENT)
    c.setFont("Sans-Bold", 15)
    c.drawString(MARGIN, H - 74 * mm, "PS2  ·  Batocera  ·  version européenne")
    c.setFillColor(colors.HexColor("#c9d3df"))
    c.setFont("Sans", 10)
    c.drawString(MARGIN, H - 92 * mm, "Profil 4K 16:9  ·  textures retravaillées par IA  ·  patches gameplay")
    c.drawString(MARGIN, H - 98 * mm, "Pour ta propre copie du jeu : l'ISO n'est jamais modifié.")
    footer(c, cover=True)
    c.restoreState()


def footer(c, cover=False):
    c.setFont("Sans", 7.5)
    c.setFillColor(MUTED)
    c.drawString(MARGIN, 10 * mm, "Pack HD NFS Most Wanted (PS2) pour Batocera · tutoriel d'installation")
    if not cover:
        c.drawRightString(W - MARGIN, 10 * mm, f"Page {c.getPageNumber()}")
    c.setStrokeColor(RULE)
    c.setLineWidth(0.5)
    c.line(MARGIN, 13.5 * mm, W - MARGIN, 13.5 * mm)


def on_page(c, doc):
    c.saveState()
    c.setFillColor(ACCENT)
    c.rect(0, H - 4 * mm, W, 4 * mm, stroke=0, fill=1)
    footer(c)
    c.restoreState()


# --------------------------------------------------------------------------
# Contenu
# --------------------------------------------------------------------------
def build():
    st = []
    st.append(Spacer(1, 112 * mm))
    st.append(p("Ce que tu vas obtenir", "h2"))
    st += bullets([
        "Rendu interne jusqu'à 6x (environ 4K), en vrai 16:9, sans entrelacement.",
        "Les textures du jeu agrandies par 4 avec l'IA Real-ESRGAN, transparences comprises.",
        "Un réglage <b>propre à ce jeu</b> : tes autres jeux PS2 ne changent pas.",
        "En option, des patches gameplay (argent, avis de recherche, nitro, ralenti).",
    ])
    st.append(Spacer(1, 6))
    st.append(table(
        ["Il te faut", "Détail"],
        [["Batocera", "Une version récente (PCSX2 2.x), sur un PC avec une carte graphique Vulkan"],
         ["Ton jeu", "Une copie de ton disque PAL, au format .iso ou .chd, dans <font name='Mono'>/userdata/roms/ps2/</font>"],
         ["BIOS PS2", "Extrait de ta console, dans <font name='Mono'>/userdata/bios/</font>"],
         ["Un PC Windows", "Sur le même réseau, pour copier les fichiers et fabriquer les textures HD"],
         ["Du temps", "Environ 15 min pour le profil, plus 1 à 3 h pour les textures (surtout du jeu et du calcul)"]],
        [0.22, 0.78]))
    st.append(PageBreak())

    # ---------------- Vue d'ensemble
    st.append(p("Vue d'ensemble", "h1"))
    st.append(p("Les étapes 1 à 5 suffisent déjà pour un jeu nettement plus beau. Les étapes 6 à 8 ajoutent "
                "les textures HD. L'étape 9 est optionnelle."))
    st.append(table(
        ["#", "Étape", "Où", "Durée"],
        [["1", "Télécharger le pack", "PC", "2 min"],
         ["2", "Le copier sur Batocera", "PC", "2 min"],
         ["3", "Ouvrir un terminal sur Batocera", "PC (SSH)", "2 min"],
         ["4", "Repérer le nom de l'ISO et le serial", "Batocera", "3 min"],
         ["5", "Installer le profil graphique", "Batocera", "2 min"],
         ["6", "Récupérer les textures du jeu", "En jouant", "30 min à 2 h"],
         ["7", "Fabriquer les textures HD", "PC", "10 à 60 min"],
         ["8", "Installer le pack de textures", "Batocera", "2 min"],
         ["9", "Patches gameplay (optionnel)", "Batocera", "variable"],
         ["10", "Vérifier en jeu", "Batocera", "5 min"]],
        [0.07, 0.53, 0.2, 0.2]))
    st.append(callout("info", "Comment lire ce tuto", [
        "Les blocs gris sont des commandes à recopier telles quelles. L'étiquette au-dessus "
        "indique où les taper : <b>terminal Batocera</b> (session SSH) ou <b>PC Windows</b> (PowerShell).",
        f"Les exemples utilisent le serial <font name='Mono'>{SERIAL}</font> et le fichier "
        f"<font name='Mono'>{ISO}</font>. <b>Remplace-les par les tiens</b> (étape 4).",
    ]))

    # ---------------- Étape 1
    st += step(1, "Télécharger le pack", "PC Windows", "2 min")
    st += bullets([
        "Ouvre le dépôt <b>nfsmw</b> sur GitHub.",
        "Choisis la branche <font name='Mono'>claude/eloquent-galileo-hgsn2d</font> dans le sélecteur de branche.",
        "Clique sur <b>Code</b>, puis <b>Download ZIP</b>.",
        "Dézippe l'archive et renomme le dossier obtenu en <font name='Mono'>nfsmw</font>.",
    ])
    st.append(Spacer(1, 4))
    st.append(p("Contenu du dossier :", "body"))
    st.append(code("""
nfsmw/
  batocera/install_batocera.sh      installateur (s'exécute sur Batocera)
  batocera/nfsmw-hd.conf.template   réglages graphiques du profil
  tools/nfsmw_hd.py                 fabrication des textures HD
  cheats/nfsmw-gameplay.pnach.template
  docs/GAMEPLAY.md
"""))

    # ---------------- Étape 2
    st += step(2, "Copier le pack sur Batocera", "PC Windows", "2 min")
    st += bullets([
        "Batocera allumée et branchée au réseau, ouvre l'<b>Explorateur de fichiers</b> sur le PC.",
        "Dans la barre d'adresse, tape <font name='Mono'>\\\\BATOCERA\\share</font> puis Entrée.",
        "Copie le dossier <font name='Mono'>nfsmw</font> à cet endroit.",
    ])
    st.append(callout("tip", "À savoir",
                      "Le partage <font name='Mono'>\\\\BATOCERA\\share</font> correspond au dossier "
                      "<font name='Mono'>/userdata</font> sur Batocera. Ton pack se trouve donc dans "
                      "<font name='Mono'>/userdata/nfsmw</font>. Si le nom BATOCERA ne répond pas, "
                      "utilise son adresse IP (<font name='Mono'>\\\\192.168.x.x\\share</font>), affichée "
                      "dans les paramètres réseau de Batocera."))

    # ---------------- Étape 3
    st += step(3, "Ouvrir un terminal sur Batocera (SSH)", "PC Windows", "2 min")
    st.append(p("Ouvre <b>PowerShell</b> (menu Démarrer, tape « PowerShell »), puis connecte-toi :"))
    st.append(code("ssh root@batocera.local", "PC WINDOWS · POWERSHELL"))
    st += bullets([
        "Au premier essai, réponds <font name='Mono'>yes</font> pour accepter la clé.",
        "Mot de passe par défaut de Batocera : <font name='Mono'>linux</font>. Rien ne s'affiche pendant la saisie, c'est normal.",
        "Si <font name='Mono'>batocera.local</font> ne répond pas, remplace-le par l'adresse IP.",
    ])
    st.append(p("Une fois connecté, place-toi dans le dossier du pack :"))
    st.append(code("cd /userdata/nfsmw", "TERMINAL BATOCERA"))
    st.append(callout("warn", "Sécurité",
                      "Si ta Batocera est accessible depuis d'autres réseaux que le tien, change le mot de "
                      "passe root dans les paramètres de sécurité de Batocera."))

    # ---------------- Étape 4
    st += step(4, "Repérer le nom de l'ISO et le serial", "Batocera", "3 min")
    st.append(p("<b>a. Le nom exact du fichier du jeu</b>, à recopier à l'identique, espaces, parenthèses et extension compris :"))
    st.append(code("ls /userdata/roms/ps2/", "TERMINAL BATOCERA"))
    st.append(p("<b>b. Le serial</b> de ta version : il figure dans la fiche du jeu sur Batocera. "
                f"Pour la version européenne, c'est en général <font name='Mono'>{SERIAL}</font>, "
                "mais il existe plusieurs éditions PAL : vérifie le tien."))
    st.append(p("<b>c. Lance le jeu une fois</b> depuis Batocera jusqu'au menu principal, puis quitte. "
                "PCSX2 crée alors ses fichiers de configuration, nécessaires à l'étape suivante."))
    st.append(callout("tip", "Version PAL : 50 ou 60 Hz",
                      "Si le jeu te propose de choisir l'affichage au démarrage, prends <b>60 Hz</b>. "
                      "C'est plus fluide et la manette réagit mieux qu'en 50 Hz."))

    # ---------------- Étape 5
    st += step(5, "Installer le profil graphique", "Batocera", "2 min")
    st.append(p("Choisis un preset et lance la commande avec <b>ton</b> nom de fichier entre guillemets :"))
    st.append(code(f'bash batocera/install_batocera.sh profile "{ISO}" ultra', "TERMINAL BATOCERA"))
    st.append(table(
        ["Preset", "Résolution de rendu", "Pour qui"],
        [["<b>ultra</b>", "6x, environ 4K", "PC puissant (RTX 3070 / RX 6800 ou mieux)"],
         ["<b>high</b>", "4x, environ 1440p", "Écran 1440p, ou si ultra saccade"],
         ["<b>safe</b>", "3x, environ 1080p", "Dépannage, carte graphique modeste"]],
        [0.18, 0.32, 0.5]))
    st.append(p("Vérifie que tout est en place :"))
    st.append(code(f"bash batocera/install_batocera.sh status {SERIAL}", "TERMINAL BATOCERA"))
    st.append(callout("ok", "Résultat attendu", [
        "Un bloc commençant par <font name='Mono'># &gt;&gt;&gt; nfsmw-hd</font> s'affiche, avec les réglages du jeu, "
        "ainsi que la ligne <font name='Mono'>PrecacheTextureReplacements = true</font>.",
        "Lance le jeu : l'image doit déjà être bien plus nette et en 16:9.",
    ]))
    st.append(callout("info", "Si l'image est étirée au lieu d'être élargie",
                      "Il n'existe pas de patch 16:9 pour ton édition PAL dans PCSX2. Repasse le format "
                      "d'image en 4:3 dans les options avancées du jeu sur Batocera. L'image sera alors exacte, "
                      "avec des bandes noires."))

    # ---------------- Étape 6
    st += step(6, "Récupérer les textures du jeu", "Batocera, en jouant", "30 min à 2 h")
    st.append(p("PCSX2 va enregistrer chaque texture qui s'affiche. Active l'enregistrement :"))
    st.append(code("bash batocera/install_batocera.sh dump on", "TERMINAL BATOCERA"))
    st.append(p("Lance le jeu et passe <b>partout</b> : seules les textures vues à l'écran sont enregistrées."))
    st.append(checklist([
        "Menus, garage, boutique de pièces, carte, liste noire",
        "Les trois quartiers de Rockport, par temps sec et sous la pluie",
        "Des poursuites de police : barrages, herses, hélicoptère",
        "Plusieurs voitures et les pièces de tuning visuel (jantes, vinyles, peintures)",
        "Les écrans de chargement et de fin de course",
    ]))
    st.append(p("Quand c'est fait, quitte le jeu et coupe l'enregistrement, qui ralentit le jeu :"))
    st.append(code(f"bash batocera/install_batocera.sh dump off\n"
                   f"bash batocera/install_batocera.sh status {SERIAL}", "TERMINAL BATOCERA"))
    st.append(p("La ligne <font name='Mono'>dumps</font> indique le nombre de textures récupérées, "
                "en général plusieurs milliers."))

    # ---------------- Étape 7
    st += step(7, "Fabriquer les textures HD", "PC Windows", "10 à 60 min")
    st.append(p("<b>a. Installer les outils</b> (une seule fois) :"))
    st += bullets([
        "Python 3, téléchargé sur python.org. Pendant l'installation, coche <b>Add python.exe to PATH</b>.",
        "Pillow, la bibliothèque d'images utilisée par le script : voir la commande ci-dessous.",
        "Real-ESRGAN, pour la qualité IA : télécharge <font name='Mono'>realesrgan-ncnn-vulkan</font> "
        "pour Windows depuis la page « Releases » du projet Real-ESRGAN (xinntao) sur GitHub. "
        "Dézippe-le, puis copie <font name='Mono'>realesrgan-ncnn-vulkan.exe</font> et son dossier "
        "<font name='Mono'>models</font> dans ton dossier <font name='Mono'>nfsmw</font> sur le PC.",
    ])
    st.append(code("pip install pillow", "PC WINDOWS · POWERSHELL"))
    st.append(p("<b>b. Copier les textures récupérées sur le PC</b> : c'est bien plus rapide que de travailler sur le réseau. "
                "Copie ce dossier dans <font name='Mono'>nfsmw\\dumps</font> :"))
    st.append(code(f"\\\\BATOCERA\\share\\system\\configs\\PCSX2\\textures\\{SERIAL}\\dumps", "DOSSIER À COPIER"))
    st.append(p("<b>c. Lancer la fabrication</b> depuis le dossier <font name='Mono'>nfsmw</font> du PC :"))
    st.append(code(f"cd $HOME\\Desktop\\nfsmw      # adapte au chemin de ton dossier\n"
                   f"python tools\\nfsmw_hd.py upscale `\n"
                   f"    --dumps dumps `\n"
                   f"    --out pack\\{SERIAL}\\replacements `\n"
                   f"    --scale 4 --max-size 2048",
                   "PC WINDOWS · POWERSHELL"))
    st += bullets([
        "La ligne <font name='Mono'>Moteur : Real-ESRGAN</font> confirme que l'IA est utilisée. "
        "Si elle indique <font name='Mono'>Lanczos</font>, l'exécutable n'est pas dans le dossier.",
        "Le script affiche à la fin la mémoire vidéo estimée. Pour un pack plus léger, mets <font name='Mono'>--max-size 1024</font>.",
        "Il peut être relancé : ce qui est déjà fait n'est pas refait.",
        "Les accents graves <font name='Mono'>`</font> en fin de ligne permettent d'écrire la commande "
        "sur plusieurs lignes dans PowerShell. Tu peux aussi tout taper sur une seule ligne, sans eux.",
    ])
    st.append(callout("tip", "Contrôle qualité (recommandé)",
                      f"Ouvre <font name='Mono'>pack\\{SERIAL}\\replacements</font> en affichage grandes icônes. "
                      "Supprime toute texture ratée (texte baveux, motif cassé) : le jeu reprendra l'originale "
                      "pour celle-là seulement. Ne renomme jamais un fichier : PCSX2 reconnaît chaque texture à son nom."))
    st.append(p("<b>d. Renvoyer le pack sur Batocera</b> : copie le dossier <font name='Mono'>pack</font> "
                "dans <font name='Mono'>\\\\BATOCERA\\share\\nfsmw\\</font>."))

    # ---------------- Étape 8
    st += step(8, "Installer le pack de textures", "Batocera", "2 min")
    st.append(code(f"cd /userdata/nfsmw\n"
                   f"bash batocera/install_batocera.sh textures {SERIAL} pack/{SERIAL}/replacements\n"
                   f"bash batocera/install_batocera.sh status {SERIAL}", "TERMINAL BATOCERA"))
    st.append(callout("ok", "Résultat attendu",
                      "La ligne <font name='Mono'>replacements</font> indique autant de fichiers que ton pack. "
                      "Un pack déjà présent est mis de côté automatiquement en <font name='Mono'>replacements.bak-&lt;date&gt;</font>."))

    # ---------------- Étape 9
    st += step(9, "Patches gameplay (optionnel)", "Batocera", "variable")
    st.append(p("Le fichier <font name='Mono'>cheats/nfsmw-gameplay.pnach.template</font> prévoit quatre patches : "
                "argent, avis de recherche, nitro illimitée et ralenti illimité. Il ne contient "
                "<b>aucune adresse mémoire</b> : elles dépendent de ta version du jeu, et une adresse fausse "
                "peut planter le jeu ou abîmer ta sauvegarde. La méthode pour les trouver est dans "
                "<font name='Mono'>docs/GAMEPLAY.md</font>."))
    st.append(p("Une fois le fichier rempli et renommé en <font name='Mono'>.pnach</font> :"))
    st.append(code(f"bash batocera/install_batocera.sh cheats cheats/nfsmw-gameplay.pnach {SERIAL} <CRC>",
                   "TERMINAL BATOCERA"))
    st.append(p("Le CRC du jeu apparaît dans le journal de PCSX2 au lancement, dans <font name='Mono'>/userdata/system/logs/</font>."))
    st.append(callout("warn", "Avant de tester un patch",
                      "Sauvegarde ta carte mémoire en copiant le dossier "
                      "<font name='Mono'>\\\\BATOCERA\\share\\saves\\ps2</font> sur le PC."))

    # ---------------- Étape 10
    st += step(10, "Vérifier en jeu", "Batocera", "5 min")
    st.append(checklist([
        "L'image remplit l'écran en 16:9, sans être étirée (sinon, voir l'encadré de l'étape 5)",
        "Les routes et les façades sont nettes, même au loin",
        "Le HUD et les menus en français sont nets",
        "Pas de saccade en entrant dans une nouvelle zone",
        "Une course poursuite longue reste fluide (sinon, passe en preset high)",
    ]))

    # ---------------- Dépannage
    st.append(CondPageBreak(110 * mm))
    st.append(Spacer(1, 10))
    st.append(p("Dépannage", "h1"))
    st.append(table(
        ["Problème", "Solution"],
        [["<font name='Mono'>$'\\r': command not found</font>",
          "Le fichier a été enregistré au format Windows. Corrige-le avec la commande ci-dessous, puis relance."],
         ["<font name='Mono'>PCSX2.ini introuvable</font>",
          "Lance le jeu une fois depuis Batocera (étape 4c), puis recommence."],
         ["Le profil n'a aucun effet",
          "Le nom de l'ISO ne correspond pas exactement. Recopie-le depuis <font name='Mono'>ls /userdata/roms/ps2/</font>."],
         ["Les textures HD ne s'affichent pas",
          "Vérifie avec <font name='Mono'>status</font> que le serial et le dossier sont bons, et que les fichiers n'ont pas été renommés."],
         ["Saccades à l'arrivée dans une zone",
          "Refais l'étape 5 pour activer le préchargement complet, ou refabrique le pack avec <font name='Mono'>--max-size 1024</font>."],
         ["Lignes ou contours sur les routes",
          "Passe en preset <b>high</b>."],
         ["Ralentissements en ultra",
          "Passe en preset <b>high</b> : en ultra, la précision du blending coûte cher à la carte graphique."],
         ["Image étirée",
          "Pas de patch 16:9 pour ton édition : passe le format d'image en 4:3."]],
        [0.34, 0.66]))
    st.append(code("sed -i 's/\\r$//' batocera/install_batocera.sh batocera/nfsmw-hd.conf.template",
                   "TERMINAL BATOCERA · CORRIGER LES FINS DE LIGNE WINDOWS"))

    st.append(p("Revenir en arrière", "h2"))
    st.append(p("Chaque fichier modifié a été sauvegardé avec la date. Pour tout annuler :"))
    st += bullets([
        "<b>Profil</b> : supprime dans <font name='Mono'>/userdata/system/batocera.conf</font> le bloc "
        "compris entre <font name='Mono'># &gt;&gt;&gt; nfsmw-hd</font> et <font name='Mono'># &lt;&lt;&lt; nfsmw-hd</font>, "
        "ou restaure le fichier <font name='Mono'>batocera.conf.bak-&lt;date&gt;</font>.",
        "<b>Textures</b> : supprime le dossier <font name='Mono'>replacements</font> du jeu. "
        "Le jeu reprend aussitôt ses textures d'origine.",
        "<b>Patches</b> : supprime le fichier <font name='Mono'>.pnach</font> dans "
        "<font name='Mono'>/userdata/system/configs/PCSX2/cheats/</font>.",
    ])
    st.append(Spacer(1, 10))
    st.append(callout("info", "Rappel", "Ce pack ne contient ni le jeu ni ses textures. Tout est fabriqué "
                      "à partir de ta propre copie, et l'ISO n'est jamais modifié. Ne partage pas le dossier "
                      "<font name='Mono'>pack</font> : il contient des images tirées du jeu."))

    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN,
                            topMargin=16 * mm, bottomMargin=20 * mm,
                            title="Pack HD NFS Most Wanted (PS2) pour Batocera : tutoriel d'installation",
                            author="nfsmw")
    doc.build(st, onFirstPage=on_cover, onLaterPages=on_page)
    print(OUT)


if __name__ == "__main__":
    build()
