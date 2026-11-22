"""Build the four local XeLaTeX projects without changing original inputs."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess
import sys
import shutil

ROOT = Path(__file__).resolve().parents[1]
PROJECTS = ("orthodoxy", "islamic-quotes", "symbol", "smd-methodology")


def build(name):
    project = ROOT / "brochures" / name
    output = project / "build"
    output.mkdir(exist_ok=True)
    (output / "build-report.json").write_text(
        json.dumps({"project": name, "success": False, "status": "build_started"}), encoding="utf-8")
    previous = None
    for iteration in range(1, 7):
        result = subprocess.run(
            ["xelatex", "-interaction=nonstopmode", "-halt-on-error",
             "-file-line-error", "-no-shell-escape", "-recorder",
             "-output-directory=build", "main.tex"],
            cwd=project, capture_output=True,
        )
        (output / f"pass-{iteration}.txt").write_bytes(result.stdout + result.stderr)
        if result.returncode:
            print(f"{name}: failed on pass {iteration}", flush=True)
            print(result.stdout.decode("utf-8", errors="replace")[-2400:])
            return False
        state = {
            ext: hashlib.sha256((output / f"main.{ext}").read_bytes()).hexdigest()
            for ext in ("aux", "toc", "out") if (output / f"main.{ext}").exists()
        }
        log = (output / "main.log").read_text(encoding="utf-8", errors="replace")
        rerun = bool(re.search(r"Rerun to|Rerun LaTeX|Label\(s\) may have changed", log))
        if iteration >= 2 and state == previous and not rerun:
            break
        previous = state
    else:
        raise RuntimeError(f"{name}: auxiliary files did not stabilize")
    pdf = output / "main.pdf"
    info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, check=True)
    info_text = info.stdout.decode("utf-8", errors="replace")
    subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(pdf),
                    str(output / "extracted.txt")], check=True, capture_output=True)
    report = {
        "project": name, "success": True, "passes": iteration,
        "pages": int(re.search(r"^Pages:\s+(\d+)", info_text, re.M)[1]),
        "pdf_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(),
        "missing_characters": re.findall(r"Missing character:.*", log),
        "overfull": re.findall(r"Overfull.*", log),
        "font_warnings": re.findall(r".*Font Warning.*", log),
        "other_warnings": re.findall(r".*Warning:.*", log),
        "auxiliary_files_stable": True,
    }
    (output / "build-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    published = ROOT / "brochures" / "output"
    published.mkdir(exist_ok=True)
    shutil.copy2(pdf, published / f"{name}.pdf")
    print(f"{name}: {report['pages']} pages, {iteration} passes, "
          f"{len(report['missing_characters'])} missing characters, "
          f"{len(report['overfull'])} overfull boxes", flush=True)
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("projects", nargs="*", metavar="PROJECT")
    args = parser.parse_args()
    if any(name not in PROJECTS for name in args.projects):
        parser.error("projects must be one of: " + ", ".join(PROJECTS))
    statuses = [build(name) for name in (args.projects or PROJECTS)]
    sys.exit(0 if all(statuses) else 1)
