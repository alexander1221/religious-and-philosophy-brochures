"""Render every Symbol drop cap at 216 dpi, with close-up contact sheets."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "brochures/symbol"


def review(label):
    folder = BASE / "build" / f"initials-{label}"
    folder.mkdir(exist_ok=True)
    subprocess.run(["pdftohtml", "-xml", "-hidden", "-i", "-zoom", "1",
                    "build/main.pdf", f"build/initials-{label}/layout.xml"],
                   cwd=BASE, check=True, capture_output=True)
    fonts, initials = {}, []
    for page in ET.parse(folder / "layout.xml").getroot().findall("page"):
        fonts.update({n.get("id"): n.attrib for n in page.findall("fontspec")})
        for node in page.findall("text"):
            font = fonts[node.get("font")]
            letter = "".join(node.itertext())
            if float(font["size"]) > 30 and len(letter) == 1:
                initials.append(dict(page=int(page.get("number")), letter=letter,
                                     x=int(node.get("left")), y=int(node.get("top")),
                                     height=int(node.get("height"))))
    sources = sorted((BASE / "chapters").glob("*.tex"))
    expected = [(p.name, m[1]) for p in sources for m in re.finditer(
        r"\\lettrine\[[^]]*\]\{([^}]*)\}", p.read_text(encoding="utf-8"))]
    assert len(initials) == len(expected), (len(initials), len(expected))
    assert [x["letter"] for x in initials] == [x[1] for x in expected]

    def render(pair):
        initial, (source, _) = pair
        number = initial["page"]
        prefix = folder / f"page-{number:03d}"
        subprocess.run(["pdftoppm", "-f", str(number), "-l", str(number),
                        "-r", "216", "-singlefile", "-png",
                        str(BASE / "build/main.pdf"), str(prefix)],
                       check=True, capture_output=True)
        with Image.open(prefix.with_suffix(".png")) as page:
            # XML coordinates are PDF points; raster has three pixels per point.
            x, y = (initial["x"] - 7) * 3, (initial["y"] + 8) * 3
            crop = page.crop((x, y, x + 1010, y + 310)).convert("RGB")
        crop.save(folder / f"initial-{source[:-4]}.png")
        # Conservative row-envelope check: black text must start to the right
        # of the red initial wherever their vertical extents coincide.
        gaps = []
        pixels = crop.load()
        for row in range(min(165, crop.height)):
            red, black = [], []
            for col in range(crop.width):
                r, g, b = pixels[col, row]
                if r > 50 and r > 1.8 * g and r > 1.6 * b:
                    red.append(col)
                elif max(r, g, b) < 120 and max(r, g, b) - min(r, g, b) < 15:
                    black.append(col)
            if red and black:
                gaps.append(min(black) - max(red) - 1)
        initial.update(source=source, minimum_row_gap_pixels=min(gaps) if gaps else None)
        return crop, initial

    with ThreadPoolExecutor(max_workers=4) as pool:
        rendered = list(pool.map(render, zip(initials, expected)))
    for start in range(0, len(rendered), 8):
        sheet = Image.new("RGB", (2040, 4 * 345), "#eeeeee")
        draw = ImageDraw.Draw(sheet)
        for index, (crop, initial) in enumerate(rendered[start:start + 8]):
            x, y = index % 2 * 1020, index // 2 * 345
            draw.text((x + 8, y + 5),
                      f"{initial['source']} / PDF {initial['page']} / {label}", fill="black")
            sheet.paste(crop, (x + 5, y + 25))
        sheet.save(folder / f"contact-{start // 8 + 1:02d}.png")
    (folder / "report.json").write_text(json.dumps(
        {"dpi": 216, "count": len(initials), "initials": initials,
         "metric": "Conservative horizontal ink gap on shared pixel rows; visual review also required."},
        ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{label}: {len(initials)} initials rendered; "
          f"minimum row gap {min(i['minimum_row_gap_pixels'] for i in initials)} pixels")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label", choices=["before", "after"])
    review(parser.parse_args().label)
