import argparse
import os
import re
import sys
from pathlib import Path
from PIL import Image

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tga", ".tif", ".tiff", ".bmp", ".webp"}

AO_PATTERNS = ("ambientocclusion", "ambient_occlusion", "ambient-occlusion", "occlusion", "ao")
ROUGH_PATTERNS = ("roughness", "rough")
DISP_PATTERNS = ("displacement", "disp", "height")
METAL_PATTERNS = ("metalness", "metallic", "metal")


def match_channel(stem_lower: str, patterns: tuple[str, ...]) -> bool:
    tokens = [t for t in re.split(r"[^a-z0-9]+", stem_lower) if t]
    for pat in patterns:
        if "_" in pat or "-" in pat:
            if pat in stem_lower:
                return True
        elif pat in tokens:
            return True
    return False


def find_maps(folder: Path) -> dict[str, Path]:
    found: dict[str, Path] = {}
    for entry in sorted(folder.iterdir()):
        if not entry.is_file() or entry.suffix.lower() not in IMAGE_EXTS:
            continue
        stem = entry.stem.lower()
        if stem.endswith(("_ord", "_orm", "-ord", "-orm")):
            continue
        if "ao" not in found and match_channel(stem, AO_PATTERNS):
            found["ao"] = entry
        elif "roughness" not in found and match_channel(stem, ROUGH_PATTERNS):
            found["roughness"] = entry
        elif "displacement" not in found and match_channel(stem, DISP_PATTERNS):
            found["displacement"] = entry
        elif "metallic" not in found and match_channel(stem, METAL_PATTERNS):
            found["metallic"] = entry
    return found


def infer_base_name(folder: Path, sample_file: Path) -> str:
    stem = sample_file.stem
    cleaned = re.sub(
        r"[_\-\s]*(ambient[_\-\s]?occlusion|occlusion|ao|roughness|rough|displacement|disp|height|metalness|metallic|metal)$",
        "",
        stem,
        flags=re.IGNORECASE,
    )
    return cleaned or folder.name


def load_gray(path: Path | None, size: tuple[int, int], default_value: int) -> Image.Image:
    if path is None:
        return Image.new("L", size, default_value)
    img = Image.open(path).convert("L")
    if img.size != size:
        img = img.resize(size, Image.Resampling.LANCZOS)
    return img


def pack_folder(folder: Path, mode: str = "ord", output_dir: Path | None = None) -> Path | None:
    maps = find_maps(folder)
    third_key = "displacement" if mode == "ord" else "metallic"
    used = [maps.get("ao"), maps.get("roughness"), maps.get(third_key)]
    existing = [p for p in used if p is not None]

    if not existing:
        return None

    # Use the largest resolution among the detected maps
    sizes = [Image.open(p).size for p in existing]
    target_size = max(sizes, key=lambda s: s[0] * s[1])

    r_ch = load_gray(maps.get("ao"), target_size, 255)
    g_ch = load_gray(maps.get("roughness"), target_size, 128)
    b_ch = load_gray(maps.get(third_key), target_size, 0)

    packed = Image.merge("RGB", (r_ch, g_ch, b_ch))

    base_name = infer_base_name(folder, existing[0])
    suffix = "ORD" if mode == "ord" else "ORM"
    out_parent = output_dir if output_dir else folder
    out_parent.mkdir(parents=True, exist_ok=True)
    out_path = out_parent / f"{base_name}_{suffix}.png"
    packed.save(out_path)

    print(f"[OK] {out_path}")
    print(f"     R (AO)          : {maps['ao'].name if 'ao' in maps else 'default (255)'}")
    print(f"     G (Roughness)   : {maps['roughness'].name if 'roughness' in maps else 'default (128)'}")
    print(f"     B ({third_key.title():12s}): {maps[third_key].name if third_key in maps else 'default (0)'}")
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Pack separate PBR grayscale maps into a single ORD (AO/Roughness/Displacement) or ORM (AO/Roughness/Metallic) PNG."
    )
    parser.add_argument("paths", nargs="+", help="One or more texture folders to pack.")
    parser.add_argument("--mode", choices=("ord", "orm"), default="ord", help="Channel layout: ord (default) or orm.")
    parser.add_argument("-r", "--recursive", action="store_true", help="Also scan subfolders.")
    parser.add_argument("-o", "--output", type=Path, default=None, help="Optional output folder.")
    args = parser.parse_args()

    folders: list[Path] = []
    for raw in args.paths:
        p = Path(raw).resolve()
        if not p.is_dir():
            print(f"[SKIP] Not a directory: {p}", file=sys.stderr)
            continue
        if args.recursive:
            for root, _, _ in os.walk(p):
                folders.append(Path(root))
        else:
            folders.append(p)

    packed_count = 0
    for f in folders:
        if pack_folder(f, mode=args.mode, output_dir=args.output):
            packed_count += 1

    if packed_count == 0:
        print("No matching PBR maps found.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
