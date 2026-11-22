"""Check build status, immutable manuscripts and reconstructed text retention."""
from pathlib import Path
import json
import re
import subprocess
import unicodedata
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def audit():
    summaries = []
    for name in ("orthodoxy", "islamic-quotes", "symbol", "smd-methodology"):
        base = ROOT / "brochures" / name
        report = json.loads((base / "build/build-report.json").read_text(encoding="utf-8"))
        assert report.get("success") and not report["missing_characters"] and not report["overfull"], name
        result = dict(project=name, pages=report["pages"], build_success=True,
                      missing_characters=0, overfull_boxes=0)
        if name in ("orthodoxy", "islamic-quotes"):
            original_name = "main.tex" if name == "orthodoxy" else "islamic_quotes_verified.tex"
            old = (base / "original" / original_name).read_text(encoding="utf-8").split(r"\begin{document}", 1)[1]
            new = (base / "main.tex").read_text(encoding="utf-8").split(r"\begin{document}", 1)[1]
            assert old == new
            result["manuscript_body_identical_to_found_tex"] = True
        else:
            doc = json.loads((base / "recovery/document.json").read_text(encoding="utf-8"))
            tree = ET.parse(base / "recovery/layout.xml").getroot()
            excluded = {item["id"] for item in doc["excluded"]}
            expected = set()
            for page in tree.findall("page"):
                for i, node in enumerate(page.findall("text")):
                    if f"{page.get('number')}:{i}" not in excluded:
                        expected.update(w.lower() for w in re.findall(
                            r"[^\W\d_]{8,}", unicodedata.normalize("NFC", "".join(node.itertext()))))
            # Remove generated headers and folios before joining page boundaries.
            subprocess.run(["pdftohtml", "-xml", "-hidden", "-i", "-zoom", "1",
                            "build/main.pdf", "build/layout.xml"],
                           cwd=base, check=True, capture_output=True)
            output = ET.parse(base / "build/layout.xml").getroot()
            text = []
            for page in output.findall("page"):
                height = int(page.get("height"))
                for node in page.findall("text"):
                    raw = "".join(node.itertext())
                    top = int(node.get("top"))
                    if top < 45 or top > height * 0.85 and re.fullmatch(r"[\s·–—-]*[ivxlcdm\d]+[\s·–—-]*", raw, re.I):
                        continue
                    text.append(raw)
            letters = "".join(c.lower() for c in unicodedata.normalize("NFC", "".join(text)) if c.isalpha())
            missing = sorted(word for word in expected if word not in letters)
            result.update(original_text_nodes_accounted_for=doc["all_nodes_accounted_for"],
                          reconstructed_tables=len(doc["tables"]),
                          long_words_checked=len(expected), long_words_not_found=missing,
                          audit_limit="Word presence and node accounting do not verify all punctuation, order, hyphens or editorial meaning.")
            assert not missing, (name, missing)
        (base / "build/text-audit.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        summaries.append(result)
        print(name, "verified", result["pages"], "pages", flush=True)
    (ROOT / "brochures/verification.json").write_text(
        json.dumps(summaries, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    audit()
