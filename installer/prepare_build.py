"""
Generate build assets for PyInstaller and Inno Setup:
  - build_assets/app_icon.ico           (multi-size 256..16px app icon)
  - build_assets/version.txt            (normalized semantic version, e.g. 13.0.0)
  - build_assets/version_portable.txt   (PyInstaller Windows VSVersionInfo for Portable EXE)
  - build_assets/version_installed.txt  (PyInstaller Windows VSVersionInfo for Installed EXE)
"""

import argparse
import os
import re
from PIL import Image, ImageDraw

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAIN_SCRIPT = os.path.join(ROOT_DIR, "DriveIconSetter-V2.py")
OUT_DIR = os.path.join(ROOT_DIR, "build_assets")
SIZES = [256, 128, 64, 48, 32, 16]


def detect_version(raw_version: str | None) -> tuple[str, tuple[int, int, int, int]]:
    """Extract clean X.Y.Z version string and 4-part Windows tuple."""
    candidate = (raw_version or "").strip()
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?(?:\.(\d+))?", candidate)
    if not m and os.path.isfile(MAIN_SCRIPT):
        with open(MAIN_SCRIPT, "r", encoding="utf-8", errors="ignore") as f:
            head = f.read(2048)
        m = re.search(r"\bv(\d+)\.(\d+)(?:\.(\d+))?(?:\.(\d+))?", head, re.IGNORECASE)

    if m:
        groups = m.groups()
        major = int(groups[0])
        minor = int(groups[1])
        patch = int(groups[2]) if len(groups) >= 3 and groups[2] else 0
        build = int(groups[3]) if len(groups) >= 4 and groups[3] else 0
    else:
        major, minor, patch, build = 13, 0, 0, 0

    semver = f"{major}.{minor}.{patch}"
    return semver, (major, minor, patch, build)


def generate_app_icon(out_ico_path: str) -> None:
    """Render a crisp anti-aliased Catppuccin-themed drive & folder icon."""
    canvas_sz = 1024  # 2x supersampled -> 512 -> multi-size ICO
    img = Image.new("RGBA", (canvas_sz, canvas_sz), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Outer rounded badge (Catppuccin Mocha base + accent border)
    d.rounded_rectangle(
        [48, 48, 976, 976],
        radius=210,
        fill=(30, 30, 46, 255),
        outline=(137, 180, 250, 255),
        width=28,
    )

    # Folder back tab & body (Catppuccin Mauve / Purple)
    d.rounded_rectangle(
        [190, 220, 470, 340],
        radius=44,
        fill=(203, 166, 247, 255),
    )
    d.rounded_rectangle(
        [190, 275, 834, 660],
        radius=64,
        fill=(180, 190, 254, 255),
    )

    # Drive enclosure in foreground (Catppuccin Surface + Teal/Blue face)
    d.rounded_rectangle(
        [160, 470, 864, 810],
        radius=76,
        fill=(49, 50, 68, 255),
        outline=(148, 226, 213, 255),
        width=22,
    )

    # Drive front slot / platter bar
    d.rounded_rectangle(
        [230, 610, 650, 674],
        radius=32,
        fill=(69, 71, 90, 255),
    )

    # Glowing green activity LED
    d.ellipse([716, 606, 788, 678], fill=(166, 227, 161, 255))

    base_512 = img.resize((512, 512), Image.Resampling.LANCZOS)
    frames = [base_512.resize((s, s), Image.Resampling.LANCZOS) for s in SIZES]
    frames[0].save(
        out_ico_path,
        format="ICO",
        sizes=[(s, s) for s in SIZES],
        append_images=frames[1:],
    )


def write_version_resource(
    out_path: str,
    semver: str,
    ver_tuple: tuple[int, int, int, int],
    original_filename: str,
    file_description: str,
) -> None:
    content = f"""# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={ver_tuple},
    prodvers={ver_tuple},
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo(
      [
      StringTable(
        '040904B0',
        [StringStruct('CompanyName', 'Minta1234'),
        StringStruct('FileDescription', '{file_description}'),
        StringStruct('FileVersion', '{semver}'),
        StringStruct('InternalName', 'DriveIconSetter'),
        StringStruct('LegalCopyright', 'Copyright (c) Minta1234'),
        StringStruct('OriginalFilename', '{original_filename}'),
        StringStruct('ProductName', 'Drive & Folder Icon Setter'),
        StringStruct('ProductVersion', '{semver}')])
      ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare build assets")
    parser.add_argument("--version", default="", help="Release version or tag name")
    args = parser.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    semver, ver_tuple = detect_version(args.version)

    with open(os.path.join(OUT_DIR, "version.txt"), "w", encoding="utf-8") as f:
        f.write(semver)

    ico_path = os.path.join(OUT_DIR, "app_icon.ico")
    generate_app_icon(ico_path)

    write_version_resource(
        os.path.join(OUT_DIR, "version_portable.txt"),
        semver,
        ver_tuple,
        f"DriveIconSetter-v{semver}-Portable.exe",
        "Drive & Folder Icon Setter (Portable Edition)",
    )
    write_version_resource(
        os.path.join(OUT_DIR, "version_installed.txt"),
        semver,
        ver_tuple,
        "DriveIconSetter.exe",
        "Drive & Folder Icon Setter",
    )

    print(f"Prepared build assets for version {semver} in {OUT_DIR}")


if __name__ == "__main__":
    main()
