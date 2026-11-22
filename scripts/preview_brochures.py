"""Render all pages and build numbered contact sheets for visual review."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("orthodoxy", "islamic-quotes", "symbol", "smd-methodology")


def preview(name):
    build = ROOT / "brochures" / name / "build"
    folder = build / "preview"
    folder.mkdir(exist_ok=True)
    subprocess.run(["pdftoppm", "-png", "-scale-to", "350", str(build / "main.pdf"),
                    str(folder / "page")], check=True, capture_output=True)
    pages = sorted(folder.glob("page-*.png"), key=lambda p: int(p.stem.split("-")[-1]))
    for start in range(0, len(pages), 40):
        batch = pages[start:start+40]
        sheet = Image.new("RGB", (8 * 250, 5 * 380), "#ececec")
        draw = ImageDraw.Draw(sheet)
        for index, path in enumerate(batch):
            with Image.open(path) as page:
                page.thumbnail((238, 350))
                x = (index % 8) * 250 + (250-page.width)//2
                y = (index // 8) * 380 + 20
                sheet.paste(page, (x, y))
                draw.text(((index % 8)*250+8, y-16), f"{name} / {start+index+1}", fill="black")
        sheet.save(build / f"contact-{start//40+1:02d}.png")
    print(f"{name}: rendered {len(pages)} pages", flush=True)


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(preview, NAMES))
