# ord-packer

Small Python script that packs separate PBR grayscale maps (like the ones from ambientCG or Poly Haven) into a single RGB PNG for Unreal Engine (Megascans / Lyra `AO/R/D` or standard `ORM` slots).

## Channel layout

- `ord` (default): `R = Ambient Occlusion`, `G = Roughness`, `B = Displacement / Height`
- `orm`: `R = Ambient Occlusion`, `G = Roughness`, `B = Metallic`

Missing maps fall back to `AO = 255`, `Roughness = 128`, `Displacement / Metallic = 0`.

## Setup

```bash
pip install -r requirements.txt
```

## Usage

Pack a single texture folder:

```bash
python pack_ord.py "C:\path\to\Asphalt029A_1K-PNG"
```

Pack all material subfolders at once:

```bash
python pack_ord.py "C:\path\to\textures" -r
```

Use ORM layout instead of ORD:

```bash
python pack_ord.py "C:\path\to\material" --mode orm
```

Output is saved as `<MaterialName>_ORD.png` (or `_ORM.png`) in the same folder unless `-o <dir>` is passed. Remember to disable **sRGB** after importing the packed texture into Unreal Engine.
