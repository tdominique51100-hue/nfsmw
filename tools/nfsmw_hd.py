#!/usr/bin/env python3
"""Pipeline de textures HD pour PCSX2 (Batocera).

Prend les textures *dumpées par PCSX2 depuis ton propre disque* et produit
un dossier `replacements/` que PCSX2 charge à la place des textures d'origine.
Rien ici ne contient ni ne modifie l'ISO du jeu.

Sous-commandes :
  upscale   dumps/ -> replacements/ (Real-ESRGAN si disponible, sinon Lanczos)
  validate  vérifie un dossier replacements/ (noms, tailles, VRAM estimée)

Exemple :
  python3 tools/nfsmw_hd.py upscale \
      --dumps   /userdata/system/configs/PCSX2/textures/SLUS-21267/dumps \
      --out     ./pack/SLUS-21267/replacements \
      --scale 4 --max-size 2048
"""
from __future__ import annotations

import argparse
import fnmatch
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

try:
    from PIL import Image, ImageFilter, ImageStat
except ImportError:  # pragma: no cover
    sys.exit("Pillow est requis : pip install pillow")

IMAGE_EXT = {".png", ".bmp", ".tga", ".jpg", ".jpeg", ".webp"}
ESRGAN_BIN = "realesrgan-ncnn-vulkan"
MODEL_3D = "realesrgan-x4plus"          # routes, voitures, bâtiments
MODEL_UI = "realesrgan-x4plus-anime"    # HUD, menus, texte : bords nets


@dataclass
class Plan:
    upscale_3d: list[Path] = field(default_factory=list)
    upscale_ui: list[Path] = field(default_factory=list)
    copy_only: list[Path] = field(default_factory=list)   # trop petites / unies
    skipped: list[Path] = field(default_factory=list)     # illisibles


# --------------------------------------------------------------------------
# Classification
# --------------------------------------------------------------------------
def is_flat(img: Image.Image, tolerance: float = 2.0) -> bool:
    """Texture unie (ou presque) : l'agrandir ne gagne rien et coûte de la VRAM."""
    rgb = img.convert("RGB")
    stddev = ImageStat.Stat(rgb).stddev
    return max(stddev) <= tolerance


def classify(files: list[Path], ui_globs: list[str], min_size: int) -> Plan:
    plan = Plan()
    for f in files:
        try:
            with Image.open(f) as img:
                img.load()
                w, h = img.size
                flat = is_flat(img)
        except Exception:
            plan.skipped.append(f)
            continue
        if min(w, h) < min_size or flat:
            plan.copy_only.append(f)
        elif any(fnmatch.fnmatch(f.name, g) for g in ui_globs):
            plan.upscale_ui.append(f)
        else:
            plan.upscale_3d.append(f)
    return plan


# --------------------------------------------------------------------------
# Agrandissement
# --------------------------------------------------------------------------
def fit_max(size: tuple[int, int], scale: int, max_size: int) -> tuple[int, int]:
    """Taille cible = taille*scale, plafonnée à max_size sur le plus grand côté."""
    w, h = size[0] * scale, size[1] * scale
    biggest = max(w, h)
    if max_size and biggest > max_size:
        ratio = max_size / biggest
        w, h = max(1, round(w * ratio)), max(1, round(h * ratio))
    return w, h


def lanczos_upscale(img: Image.Image, target: tuple[int, int]) -> Image.Image:
    up = img.resize(target, Image.LANCZOS)
    # Léger renforcement pour compenser le flou du redimensionnement.
    if up.mode == "RGBA":
        rgb = up.convert("RGB").filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))
        rgb.putalpha(up.getchannel("A"))
        return rgb
    return up.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))


def esrgan_available() -> str | None:
    return shutil.which(ESRGAN_BIN)


def run_esrgan(binary: str, src_dir: Path, dst_dir: Path, model: str, gpu: str | None) -> None:
    cmd = [binary, "-i", str(src_dir), "-o", str(dst_dir), "-n", model, "-s", "4", "-f", "png"]
    if gpu is not None:
        cmd += ["-g", gpu]
    subprocess.run(cmd, check=True)


def upscale_group(files: list[Path], dumps: Path, out: Path, model: str, scale: int,
                  max_size: int, binary: str | None, gpu: str | None) -> None:
    """Agrandit un groupe. La couche alpha est traitée à part (Lanczos) pour éviter
    les halos que les modèles IA produisent sur les bords transparents."""
    if not files:
        return
    with tempfile.TemporaryDirectory(prefix="nfsmw_hd_") as tmp:
        tmp = Path(tmp)
        rgb_in, rgb_out = tmp / "in", tmp / "out"
        rgb_in.mkdir()
        rgb_out.mkdir()
        alphas: dict[str, Image.Image] = {}
        sizes: dict[str, tuple[int, int]] = {}
        dests: dict[str, Path] = {}

        for i, f in enumerate(files):
            key = f"{i:06d}.png"   # nom plat et unique pour le lot Real-ESRGAN
            dests[key] = (out / f.relative_to(dumps)).with_suffix(".png")
            with Image.open(f) as img:
                img = img.convert("RGBA")
                sizes[key] = img.size
                alpha = img.getchannel("A")
                if alpha.getextrema() != (255, 255):
                    alphas[key] = alpha
                img.convert("RGB").save(rgb_in / key)

        if binary:
            run_esrgan(binary, rgb_in, rgb_out, model, gpu)

        for key, src_size in sizes.items():
            target = fit_max(src_size, scale, max_size)
            produced = rgb_out / key
            if binary and produced.exists():
                with Image.open(produced) as up:
                    rgb = up.convert("RGB").resize(target, Image.LANCZOS)
            else:
                with Image.open(rgb_in / key) as src:
                    rgb = lanczos_upscale(src.convert("RGB"), target)
            if key in alphas:
                rgb.putalpha(alphas[key].resize(target, Image.LANCZOS))
            dest = dests[key]
            dest.parent.mkdir(parents=True, exist_ok=True)
            rgb.save(dest, optimize=True)


def copy_as_png(files: list[Path], dumps: Path, out: Path) -> None:
    for f in files:
        dest = (out / f.relative_to(dumps)).with_suffix(".png")
        dest.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(f) as img:
            img.save(dest)


def collect(dumps: Path) -> list[Path]:
    return sorted(p for p in dumps.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXT)


def cmd_upscale(args: argparse.Namespace) -> int:
    dumps, out = Path(args.dumps), Path(args.out)
    if not dumps.is_dir():
        print(f"Dossier de dumps introuvable : {dumps}", file=sys.stderr)
        return 2
    files = collect(dumps)
    if not files:
        print("Aucune texture trouvée. As-tu activé le dump dans PCSX2 et joué un moment ?",
              file=sys.stderr)
        return 2
    if not args.overwrite:
        files = [f for f in files if not (out / f.relative_to(dumps)).with_suffix(".png").exists()]

    plan = classify(files, args.ui_glob, args.min_size)
    binary = None if args.no_ai else esrgan_available()
    print(f"{len(files)} textures : {len(plan.upscale_3d)} 3D, {len(plan.upscale_ui)} UI, "
          f"{len(plan.copy_only)} copiées telles quelles, {len(plan.skipped)} illisibles")
    print("Moteur :", f"Real-ESRGAN ({binary})" if binary else "Lanczos + netteté (repli)")
    if args.dry_run:
        return 0

    out.mkdir(parents=True, exist_ok=True)
    upscale_group(plan.upscale_3d, dumps, out, MODEL_3D, args.scale, args.max_size, binary, args.gpu)
    upscale_group(plan.upscale_ui, dumps, out, MODEL_UI, args.scale, args.max_size, binary, args.gpu)
    if not args.skip_flat:
        copy_as_png(plan.copy_only, dumps, out)
    for f in plan.skipped:
        print(f"  ignorée (illisible) : {f}", file=sys.stderr)
    print(f"Terminé -> {out}")
    return cmd_validate(argparse.Namespace(replacements=str(out), dumps=str(dumps), vram_budget=args.vram_budget))


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------
def estimate_vram_mb(files: list[Path]) -> float:
    total = 0
    for f in files:
        with Image.open(f) as img:
            w, h = img.size
        total += w * h * 4 * 4 / 3   # RGBA8 + chaîne de mipmaps
    return total / (1024 * 1024)


def cmd_validate(args: argparse.Namespace) -> int:
    rep = Path(args.replacements)
    files = [p for p in rep.rglob("*.png") if p.is_file()]
    problems = 0
    if args.dumps:
        dumps = Path(args.dumps)
        dumped = {p.relative_to(dumps).with_suffix(".png").as_posix() for p in collect(dumps)}
        orphans = [p for p in files if p.relative_to(rep).as_posix() not in dumped]
        for p in orphans[:20]:
            print(f"  orpheline (aucun dump correspondant, jamais chargée) : {p.name}")
        problems += len(orphans)
    vram = estimate_vram_mb(files)
    print(f"{len(files)} textures de remplacement, VRAM estimée ≈ {vram:,.0f} Mo")
    if args.vram_budget and vram > args.vram_budget:
        print(f"  ATTENTION : dépasse le budget de {args.vram_budget} Mo. "
              f"Baisse --max-size ou active le préchargement asynchrone.")
        problems += 1
    print("OK" if problems == 0 else f"{problems} problème(s) détecté(s)")
    return 0 if problems == 0 else 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    u = sub.add_parser("upscale", help="dumps -> replacements")
    u.add_argument("--dumps", required=True, help="dossier textures/<SERIAL>/dumps de PCSX2")
    u.add_argument("--out", required=True, help="dossier replacements de sortie")
    u.add_argument("--scale", type=int, default=4, choices=[2, 3, 4])
    u.add_argument("--max-size", type=int, default=2048, help="plafond du plus grand côté (0 = aucun)")
    u.add_argument("--min-size", type=int, default=16, help="sous ce côté, la texture est copiée sans agrandir")
    u.add_argument("--ui-glob", action="append", default=[],
                   help="motif de nom de fichier traité comme interface (répétable)")
    u.add_argument("--gpu", default=None, help="index GPU pour Real-ESRGAN")
    u.add_argument("--no-ai", action="store_true", help="forcer le repli Lanczos")
    u.add_argument("--skip-flat", action="store_true", help="ne pas copier les textures unies/minuscules")
    u.add_argument("--overwrite", action="store_true", help="retraiter les textures déjà produites")
    u.add_argument("--dry-run", action="store_true")
    u.add_argument("--vram-budget", type=int, default=6000, help="Mo, alerte si dépassé")
    u.set_defaults(func=cmd_upscale)

    v = sub.add_parser("validate", help="vérifier un dossier replacements")
    v.add_argument("--replacements", required=True)
    v.add_argument("--dumps", default=None, help="pour détecter les fichiers orphelins")
    v.add_argument("--vram-budget", type=int, default=6000)
    v.set_defaults(func=cmd_validate)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
