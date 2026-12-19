import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import nfsmw_hd  # noqa: E402


def make(path: Path, size, color=None, alpha=None, noise=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", size, color or (10, 20, 30, 255))
    if noise:
        px = img.load()
        for x in range(size[0]):
            for y in range(size[1]):
                px[x, y] = ((x * 37) % 256, (y * 53) % 256, (x * y) % 256, alpha if alpha is not None else 255)
    img.save(path)


def test_fit_max_caps_largest_side():
    assert nfsmw_hd.fit_max((256, 128), 4, 2048) == (1024, 512)
    assert nfsmw_hd.fit_max((1024, 512), 4, 2048) == (2048, 1024)
    assert nfsmw_hd.fit_max((64, 64), 4, 0) == (256, 256)


def test_classify_splits_flat_small_ui_and_3d(tmp_path):
    make(tmp_path / "flat.png", (64, 64))
    make(tmp_path / "tiny.png", (8, 8), noise=True)
    make(tmp_path / "hud_speed.png", (64, 64), noise=True)
    make(tmp_path / "road.png", (64, 64), noise=True)
    (tmp_path / "broken.png").write_bytes(b"not an image")
    files = nfsmw_hd.collect(tmp_path)
    plan = nfsmw_hd.classify(files, ["hud_*"], min_size=16)
    names = lambda lst: sorted(p.name for p in lst)
    assert names(plan.copy_only) == ["flat.png", "tiny.png"]
    assert names(plan.upscale_ui) == ["hud_speed.png"]
    assert names(plan.upscale_3d) == ["road.png"]
    assert names(plan.skipped) == ["broken.png"]


def test_upscale_end_to_end_keeps_names_and_alpha(tmp_path):
    dumps, out = tmp_path / "dumps", tmp_path / "replacements"
    make(dumps / "a1b2c3d4-00000001.png", (32, 16), noise=True, alpha=128)
    make(dumps / "sub" / "e5f6-00000002.png", (64, 64), noise=True)
    make(dumps / "flat-00000003.png", (32, 32))
    rc = nfsmw_hd.main(["upscale", "--dumps", str(dumps), "--out", str(out),
                        "--scale", "4", "--no-ai"])
    assert rc == 0
    with Image.open(out / "a1b2c3d4-00000001.png") as img:
        assert img.size == (128, 64)
        assert img.mode == "RGBA"
        assert img.getchannel("A").getextrema()[1] <= 130
    with Image.open(out / "sub" / "e5f6-00000002.png") as img:
        assert img.size == (256, 256)
    with Image.open(out / "flat-00000003.png") as img:
        assert img.size == (32, 32)   # unie : copiée sans agrandir


def test_validate_flags_orphans(tmp_path):
    dumps, rep = tmp_path / "dumps", tmp_path / "rep"
    make(dumps / "known.png", (16, 16), noise=True)
    make(rep / "known.png", (64, 64), noise=True)
    make(rep / "orphan.png", (64, 64), noise=True)
    assert nfsmw_hd.main(["validate", "--replacements", str(rep), "--dumps", str(dumps)]) == 1
    (rep / "orphan.png").unlink()
    assert nfsmw_hd.main(["validate", "--replacements", str(rep), "--dumps", str(dumps)]) == 0
