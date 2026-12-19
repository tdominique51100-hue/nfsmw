#!/bin/bash
# Installe le profil "NFS MW HD" sur Batocera. À lancer SUR la machine Batocera
# (SSH, ou terminal F1 > Applications > xterm).
#
#   ./install_batocera.sh profile  "<nom du fichier ISO>" [preset]
#   ./install_batocera.sh dump     on|off
#   ./install_batocera.sh textures <SERIAL> <dossier replacements>
#   ./install_batocera.sh cheats   <fichier.pnach> <SERIAL> <CRC>
#   ./install_batocera.sh status   <SERIAL>
#
# preset : ultra (6x, ~4K, défaut) | high (4x, ~1440p) | safe (3x, ~1080p)
# Sauvegarde automatique de chaque fichier modifié en *.bak-AAAAMMJJ-HHMMSS.
set -euo pipefail

CONF="${BATOCERA_CONF:-/userdata/system/batocera.conf}"
PCSX2_DIR="${PCSX2_DIR:-/userdata/system/configs/PCSX2}"
PCSX2_INI="$PCSX2_DIR/inis/PCSX2.ini"
HERE="$(cd "$(dirname "$0")" && pwd)"
BEGIN="# >>> nfsmw-hd"
END="# <<< nfsmw-hd"

die()    { echo "Erreur : $*" >&2; exit 1; }
backup() { [ -f "$1" ] && cp -p "$1" "$1.bak-$(date +%Y%m%d-%H%M%S)" || true; }

textures_root() {
    # Le dossier "dumps" créé par PCSX2 indique où il cherche les textures.
    local serial="${1:-}" d
    for d in "$PCSX2_DIR/textures" /userdata/bios/ps2/textures /userdata/saves/ps2/pcsx2/textures; do
        if [ -n "$serial" ] && [ -d "$d/$serial/dumps" ]; then echo "$d"; return; fi
    done
    echo "$PCSX2_DIR/textures"
}

# Écrit/remplace une clé dans une section du PCSX2.ini (format "Cle = valeur").
ini_set() {
    local section="$1" key="$2" value="$3"
    [ -f "$PCSX2_INI" ] || die "$PCSX2_INI introuvable : lance le jeu une fois avant."
    python3 - "$PCSX2_INI" "$section" "$key" "$value" <<'PY'
import sys, re
path, section, key, value = sys.argv[1:]
lines = open(path, encoding="utf-8").read().splitlines()
out, in_sec, done, seen = [], False, False, False
for line in lines:
    m = re.match(r"^\s*\[(.+)\]\s*$", line)
    if m:
        if in_sec and not done:
            out.append(f"{key} = {value}"); done = True
        in_sec = m.group(1) == section; seen = seen or in_sec
    elif in_sec and re.match(rf"^\s*{re.escape(key)}\s*=", line):
        line = f"{key} = {value}"; done = True
    out.append(line)
if not done:
    if not seen:
        out += ["", f"[{section}]"]
    out.append(f"{key} = {value}")
open(path, "w", encoding="utf-8").write("\n".join(out) + "\n")
PY
}

cmd_profile() {
    local rom="${1:-}" preset="${2:-ultra}" res blend
    [ -n "$rom" ] || die "donne le nom exact du fichier ISO (ex. \"Need for Speed - Most Wanted (Europe).iso\")"
    case "$preset" in
        ultra) res=6; blend=3 ;;
        high)  res=4; blend=2 ;;
        safe)  res=3; blend=1 ;;
        *) die "preset inconnu : $preset" ;;
    esac
    [ -f "$CONF" ] || die "$CONF introuvable"
    backup "$CONF"
    # Retire un ancien bloc puis ajoute le nouveau (idempotent).
    sed -i "/^$BEGIN/,/^$END/d" "$CONF"
    local rom_esc; rom_esc="$(printf '%s' "$rom" | sed 's/[&|\\]/\\&/g')"
    sed -e "s|@ROM@|$rom_esc|g" -e "s|@RES@|$res|g" -e "s|@BLEND@|$blend|g" \
        "$HERE/nfsmw-hd.conf.template" | sed "1i $BEGIN" >> "$CONF"
    echo "$END" >> "$CONF"
    echo "Profil '$preset' écrit dans $CONF pour : $rom"

    # Réglages que Batocera n'expose pas dans ses menus.
    if [ -f "$PCSX2_INI" ]; then
        backup "$PCSX2_INI"
        ini_set "EmuCore/GS" PrecacheTextureReplacements true
        ini_set "EmuCore/GS" LoadTextureReplacementsAsync true
        echo "PCSX2.ini : préchargement complet des textures HD activé."
    else
        echo "PCSX2.ini absent : lance le jeu une fois, puis relance cette commande."
    fi
}

cmd_dump() {
    local state
    case "${1:-}" in on) state=true ;; off) state=false ;; *) die "dump on|off" ;; esac
    backup "$PCSX2_INI"
    ini_set "EmuCore/GS" DumpReplaceableTextures "$state"
    ini_set "EmuCore/GS" DumpReplaceableMipmaps "$state"
    ini_set "EmuCore/GS" DumpTexturesWithFMVActive false
    echo "Dump des textures : $1"
    if [ "$state" = true ]; then echo "Joue en visitant un maximum de zones, menus et voitures, puis : $0 dump off"; fi
}

cmd_textures() {
    local serial="${1:-}" src="${2:-}" root dst
    [ -n "$serial" ] && [ -d "$src" ] || die "textures <SERIAL> <dossier replacements>"
    root="$(textures_root "$serial")"
    dst="$root/$serial/replacements"
    mkdir -p "$dst"
    if [ -n "$(ls -A "$dst" 2>/dev/null)" ]; then
        mv "$dst" "$dst.bak-$(date +%Y%m%d-%H%M%S)"; mkdir -p "$dst"
    fi
    cp -r "$src"/. "$dst"/
    echo "$(find "$dst" -type f | wc -l) textures installées dans $dst"
}

cmd_cheats() {
    local file="${1:-}" serial="${2:-}" crc="${3:-}" dir
    [ -f "$file" ] && [ -n "$serial" ] && [ -n "$crc" ] || die "cheats <fichier.pnach> <SERIAL> <CRC>"
    dir="$PCSX2_DIR/cheats"; mkdir -p "$dir"
    cp "$file" "$dir/${serial}_${crc^^}.pnach"
    echo "Patch installé : $dir/${serial}_${crc^^}.pnach (active CHEATS = Enabled dans le profil)"
}

cmd_status() {
    local serial="${1:-}" root
    echo "--- batocera.conf ---"; sed -n "/^$BEGIN/,/^$END/p" "$CONF" || true
    echo "--- PCSX2.ini (textures) ---"
    grep -E "^(LoadTextureReplacements|PrecacheTextureReplacements|DumpReplaceableTextures)" "$PCSX2_INI" 2>/dev/null || echo "(absent)"
    if [ -n "$serial" ]; then
        root="$(textures_root "$serial")"
        echo "--- textures ($root/$serial) ---"
        for s in dumps replacements; do
            printf "%-13s %s fichiers\n" "$s" "$(find "$root/$serial/$s" -type f 2>/dev/null | wc -l)"
        done
    fi
}

case "${1:-}" in
    profile)  shift; cmd_profile "$@" ;;
    dump)     shift; cmd_dump "$@" ;;
    textures) shift; cmd_textures "$@" ;;
    cheats)   shift; cmd_cheats "$@" ;;
    status)   shift; cmd_status "$@" ;;
    *) sed -n '2,13p' "$0"; exit 1 ;;
esac
