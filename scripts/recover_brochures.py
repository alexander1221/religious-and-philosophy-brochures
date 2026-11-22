"""Recover editable, flowing LaTeX from the two PDFs with missing main sources.

The XML is an evidence copy produced by pdftohtml -xml -hidden -i -zoom 1.
Original page/line coordinates remain in recovery/layout.xml and document.json.
This is a reconstruction, not the lost author's source.
"""
from pathlib import Path
from collections import Counter
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from fontTools.ttLib import TTFont
import argparse

ROOT = Path(__file__).resolve().parents[1]
ESCAPE = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}",
          "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
          "_": r"\_", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}


def cmap(filename):
    p = subprocess.run(["kpsewhich", filename], capture_output=True, check=True)
    return set(TTFont(p.stdout.decode().strip()).getBestCmap())


MAIN_CHARS = cmap("EBGaramond-Regular.otf")
FALLBACK_CHARS = cmap("FreeSerif.otf")
KNOWN_COMPOUNDS = set()
for candidate in (ROOT / "brochures").glob("*/original/*.tex"):
    KNOWN_COMPOUNDS.update(re.findall(r"[^\W\d_]+(?:-[^\W\d_]+)+", candidate.read_text(encoding="utf-8").lower()))
for candidate in (ROOT / "brochures").glob("*/recovery/layout.xml"):
    tree = ET.parse(candidate)
    for node in tree.iter("text"):
        KNOWN_COMPOUNDS.update(re.findall(r"[^\W\d_]+(?:-[^\W\d_]+)+", "".join(node.itertext()).lower()))
COMPOUND_PREFIXES = {"содержательно", "системо", "социально", "культурно", "религиозно", "научно"}
HYPHEN_DECISIONS = []


def escape(text):
    out = []
    for c in text:
        if c in ESCAPE:
            out.append(ESCAPE[c])
        elif c in "\u200b\ufeff\u00ad":
            continue
        elif ord(c) not in MAIN_CHARS and not c.isspace() and ord(c) in FALLBACK_CHARS:
            out.append(r"{\recoveryfallback " + c + "}")
        else:
            out.append(c)
    return "".join(out)


def roman(s):
    values = dict(I=1, V=5, X=10, L=50, C=100, D=500, M=1000)
    result = previous = 0
    for c in reversed(s):
        v = values[c]
        result += -v if v < previous else v
        previous = max(previous, v)
    return result


def chunks(element, font, inherited=()):
    style = inherited + ((element.tag,) if element.tag in ("i", "b") else ())
    out = []
    if element.text:
        out.append({"text": element.text, "style": style, "font": font})
    for child in element:
        out.extend(chunks(child, font, style))
        if child.tail:
            out.append({"text": child.tail, "style": style, "font": font})
    return out


def render(items):
    out = []
    for item in items:
        t = escape(item["text"])
        if "drop" in item.get("style", []):
            out.append(r"\lettrine[lines=3]{" + t + "}{}")
            continue
        family = item.get("font", {}).get("family", "")
        if "GFSArtemisia" in family:
            t = r"\textgreek{" + t + "}"
        elif "LinLibertine" in family:
            t = r"{\headingfont " + t + "}"
        elif "PTSerif" in family:
            t = r"{\smallcapsfont " + t + "}"
        if "i" in item.get("style", []):
            t = r"\textit{" + t + "}"
        if "b" in item.get("style", []):
            t = r"\textbf{" + t + "}"
        out.append(t)
    return "".join(out)


def separator(items, following):
    """Join physical lines, retaining common grammatical hyphens."""
    if not items:
        return ""
    last = next((c for c in reversed(items) if c["text"].strip()), items[-1])
    first = "".join(c["text"] for c in following).lstrip()
    if last["text"].endswith("-"):
        tail = re.search(r"([\w]+)-$", last["text"])
        head = re.match(r"([\w]+)", first)
        retain = head and (head[1].lower() in {"то", "либо", "нибудь", "таки", "ка"}
                           or tail and (tail[1].lower() in COMPOUND_PREFIXES
                           or (tail[1] + "-" + head[1]).lower() in KNOWN_COMPOUNDS))
        if not retain:
            last["text"] = last["text"][:-1]
        HYPHEN_DECISIONS.append(dict(left=tail[1] if tail else last["text"],
                                     right=head[1] if head else first[:40],
                                     hyphen_retained=bool(retain)))
        return ""
    return " "


PREAMBLE = r"""% RECONSTRUCTION FROM PDF: the original main .tex has not been found.
\documentclass[11pt,oneside,openany]{book}
\usepackage{fontspec}
\usepackage{polyglossia}
\setdefaultlanguage{russian}
\setotherlanguage{english}
\setotherlanguage{greek}
\setmainfont{EBGaramond-Regular.otf}[ItalicFont=EBGaramond-Italic.otf,
 BoldFont=EBGaramond-Bold.otf,BoldItalicFont=EBGaramond-BoldItalic.otf]
\newfontfamily\cyrillicfont{EBGaramond-Regular.otf}[Script=Cyrillic,
 ItalicFont=EBGaramond-Italic.otf,BoldFont=EBGaramond-Bold.otf,
 BoldItalicFont=EBGaramond-BoldItalic.otf]
\setsansfont{FreeSans}\setmonofont{FreeMono}
\newfontfamily\greekfont{GFS Artemisia}
\newfontfamily\recoveryfallback{FreeSerif}
\newfontfamily\headingfont{Linux Libertine O}
\newfontfamily\smallcapsfont{PT Serif}
\usepackage[paperwidth=WIDTHmm,paperheight=HEIGHTmm,
 inner=INNERmm,outer=OUTERmm,top=22mm,bottom=24mm,
 headheight=13pt,headsep=7mm,footskip=11mm]{geometry}
\usepackage{xcolor}
\definecolor{churchred}{HTML}{80151A}
\definecolor{softgray}{HTML}{5C5753}
\usepackage{microtype,lettrine,titlesec,fancyhdr,needspace,pgfornament}
\usepackage{enumitem,tocloft}
\usepackage{tabularx,booktabs,array,ragged2e}
\setlength{\cftchapnumwidth}{3.2em}
\setlength{\cftsecindent}{3.2em}
\setlength{\cftsecnumwidth}{4.7em}
\cftsetpnumwidth{2.5em}
\usepackage[hidelinks,bookmarksnumbered=true]{hyperref}
\hypersetup{pdftitle={TITLE}}
\setlength{\parindent}{1.2em}\setlength{\parskip}{0.25\baselineskip}
\frenchspacing\raggedbottom
\tolerance=1800\emergencystretch=1.8em
\widowpenalty=10000\clubpenalty=10000
\renewcommand{\thechapter}{\Roman{chapter}}
\renewcommand{\thesection}{\ifnum\value{chapter}>0\thechapter\fi.\arabic{section}}
\titleformat{\chapter}[display]{\centering\itshape}{\color{churchred}\Large\thechapter}
 {0.7em}{\color{black}\LARGE}[\vspace{0.4em}{\color{churchred}\pgfornament[width=4.8cm]{88}}]
\titlespacing*{\chapter}{0pt}{12pt}{26pt}
\titleformat{\section}{\large\bfseries\color{churchred}}{\thesection}{0.6em}{}
\titleformat{\subsection}{\normalsize\itshape\color{churchred}}{}{0pt}{}
\titleformat{\paragraph}[runin]{\normalsize\bfseries\color{churchred}}{}{0pt}{}[.\ ]
\setcounter{tocdepth}{1}
\renewcommand{\LettrineFontHook}{\itshape\color{churchred}}
\pagestyle{fancy}\fancyhf{}
\fancyhead[C]{\small\color{softgray}\nouppercase{\leftmark}}
\fancyfoot[C]{\small\color{churchred}\textperiodcentered\ \thepage\ \textperiodcentered}
\renewcommand{\headrulewidth}{0pt}
\renewcommand{\chaptermark}[1]{\markboth{#1}{}}
\fancypagestyle{plain}{\fancyhf{}\renewcommand{\headrulewidth}{0pt}
 \fancyfoot[C]{\small\color{churchred}\textperiodcentered\ \thepage\ \textperiodcentered}}
\newenvironment{quotebox}{\par\addvspace{0.7\baselineskip}\needspace{3\baselineskip}
 \begin{list}{}{\setlength{\leftmargin}{0.08\linewidth}\setlength{\rightmargin}{0.08\linewidth}}
 \item\relax\centering\itshape}{\end{list}\addvspace{0.5\baselineskip}}
\newcommand{\fleuron}{\par\medskip\centerline{\color{churchred}\pgfornament[width=22mm]{72}}\medskip}
"""


def recover_table(items, centered_labels=False):
    """Recover three-column comparisons from aligned PDF text cells."""
    anchors = sorted(x for x, count in Counter(i["x"] for i in items).most_common(3))
    assert len(anchors) == 3
    body_items = [i for i in items if i["font"]["id"] == "19"] if centered_labels else [i for i in items if i["font"]["color"] == "#000000"]
    first_data = min(i["y"] for i in body_items)
    starts = sorted(set(i["y"] for i in items if i["x"] == anchors[0] and i["y"] >= first_data))
    rows = [[[] for _ in anchors] for _ in range(len(starts)+1)]
    for item in sorted(items, key=lambda i: (i["y"], i["x"])):
        if centered_labels:
            r = 0 if item["font"]["id"] == "17" else min(range(len(starts)), key=lambda k: abs(starts[k]-item["y"])) + 1
        else:
            r = sum(start <= item["y"] for start in starts)
        c = max(j for j, anchor in enumerate(anchors) if anchor <= item["x"]+2)
        cell = rows[r][c]
        if cell:
            space = separator(cell, item["chunks"])
            if space:
                cell.append(dict(text=space, style=(), font={}))
        cell.extend(dict(chunk) for chunk in item["chunks"])
    output = [r"\par\medskip\needspace{9\baselineskip}",
              r"{\small\renewcommand{\arraystretch}{1.15}\setlength{\tabcolsep}{4pt}",
              r"\noindent\begin{tabularx}{\linewidth}{@{}>{\RaggedRight\arraybackslash}p{0.24\linewidth}>{\RaggedRight\arraybackslash}X>{\RaggedRight\arraybackslash}X@{}}",
              r"\toprule"]
    raw_rows = []
    for r, row in enumerate(rows):
        cells = []
        for c, cell in enumerate(row):
            text = render(cell)
            if r == 0 or c == 0:
                text = r"\textcolor{churchred}{" + text + "}"
            cells.append(text)
        output.append(" & ".join(cells) + r" \\")
        output.append(r"\midrule" if r == 0 else r"\addlinespace[3pt]")
        raw_rows.append(["".join(item["text"] for item in cell) for cell in row])
    output.extend([r"\bottomrule\end{tabularx}\par}\medskip"])
    return "\n".join(output), raw_rows


def recover(name, overwrite=False):
    base = ROOT / "brochures" / name
    if (base / "main.tex").exists() and not overwrite:
        raise RuntimeError(f"{name}: existing editable project; use --overwrite to regenerate it deliberately")
    HYPHEN_DECISIONS.clear()
    root = ET.parse(base / "recovery/layout.xml").getroot()
    fonts = {f.get("id"): f.attrib for f in root.iter("fontspec")}
    symbol = name == "symbol"
    toc_pages = set(range(2, 7)) if symbol else {3}
    width, height, inner, outer = (156, 234, 23, 19) if symbol else (135, 200, 18, 14)
    title = "Символ веры" if symbol else "Мыслит мышление. Методология Г. П. Щедровицкого и её пределы"
    excluded, used, blocks, heading_records, tables = [], [], [], [], []
    paragraph = []
    para_kind = "body"
    para_pages = []
    previous_line = None
    drop_remaining = 0
    mainmatter = False

    def emit(kind, content, page, **extra):
        blocks.append(dict(kind=kind, tex=content, page=page, **extra))

    def flush():
        nonlocal paragraph, para_pages
        if paragraph:
            tex = render(paragraph)
            if para_kind == "quote":
                tex = "\\begin{quotebox}\n" + tex + "\n\\end{quotebox}"
            emit(para_kind, tex, para_pages[0], source_pages=sorted(set(para_pages)))
        paragraph, para_pages = [], []

    for page in root.findall("page"):
        pno = int(page.get("number"))
        pheight = int(page.get("height"))
        items = []
        for idx, node in enumerate(page.findall("text")):
            item = dict(id=f"{pno}:{idx}", page=pno,
                        x=int(node.get("left")), y=int(node.get("top")),
                        w=int(node.get("width")), h=int(node.get("height")),
                        font=fonts[node.get("font")], text="".join(node.itertext()),
                        chunks=chunks(node, fonts[node.get("font")]))
            reason = None
            if pno in toc_pages:
                reason = "original contents replaced by generated table of contents"
            elif pno > 1 and item["y"] < 45:
                reason = "running header"
            elif item["y"] > pheight * 0.85 and re.fullmatch(r"[\s·–—-]*[ivxlcdm\d]+[\s·–—-]*", item["text"], re.I):
                reason = "folio"
            if reason:
                excluded.append(dict(item, reason=reason))
            else:
                items.append(item)
        if pno in toc_pages:
            if pno == min(toc_pages):
                flush()
                emit("toc", r"\tableofcontents\clearpage", pno)
            continue
        if pno == 1:
            flush()
            title_lines = []
            for item in items:
                size = int(item["font"]["size"])
                title_lines.append("{\\fontsize{" + str(size) + "}{" + str(size+4)
                                   + "}\\selectfont " + render(item["chunks"]) + "\\par}\\medskip")
                used.append(item)
            emit("title", "\\begin{titlepage}\n\\centering\\vspace*{25mm}\n"
                 + "\n".join(title_lines) + "\n\\end{titlepage}", pno)
            continue

        chapter_number = None
        part_label = None
        for item in items:
            if symbol and int(item["font"]["size"]) == 14 and re.fullmatch("[IVXLCDM]+", item["text"]):
                chapter_number = roman(item["text"])
                item["structural_label"] = True
            elif not symbol and re.fullmatch(r"Глава\s+([IVXLCDM]+)", item["text"]):
                chapter_number = roman(item["text"].split()[-1])
                item["structural_label"] = True
            elif not symbol and item["text"].startswith("Часть ") and int(item["font"]["size"]) == 11:
                part_label = item["text"]
                item["structural_label"] = True
        # Rows are joined by their vertical position. Drop caps belong to the
        # first adjacent baseline, not to a separate paragraph.
        table_fonts = ("12", "13", "14") if symbol else ("17", "18", "19")
        table_items = [i for i in items if i["font"]["id"] in table_fonts]
        large = [i for i in items if int(i["font"]["size"]) > 40]
        regular = [i for i in items if i not in large and i not in table_items and not i.get("structural_label")]
        rows = []
        for item in sorted(regular, key=lambda i: (i["y"], i["x"])):
            if rows and abs(rows[-1]["y"] - item["y"]) <= 3:
                rows[-1]["items"].append(item)
            else:
                rows.append(dict(y=item["y"], items=[item]))
        for item in large:
            target = min(rows, key=lambda row: abs(row["y"] - item["y"]))
            target["drop"] = item
            used.append(item)
        used.extend(i for i in items if i.get("structural_label"))
        for row in rows:
            row["items"].sort(key=lambda i: i["x"])
            row["x"] = row["items"][0]["x"]
            row["chunks"] = []
            previous = None
            for item in row["items"]:
                if previous and item["x"] - (previous["x"] + previous["w"]) > 1:
                    row["chunks"].append(dict(text=" ", style=(), font={}))
                row["chunks"].extend(item["chunks"])
                used.append(item)
                previous = item
            row["text"] = "".join(c["text"] for c in row["chunks"])
            if len(row["items"]) > 1 and re.fullmatch(r"\d+\.", row["items"][0]["text"]):
                row["x"] = row["items"][1]["x"]
            f = max(row["items"], key=lambda i: len(i["text"]))["font"]
            size, color = int(f["size"]), f["color"].lower()
            if symbol and size == 21 or not symbol and size == 14:
                kind = "chapter"
            elif not symbol and size == 17:
                kind = "part"
            elif color in ("#80151a", "#8a1a1a") and all(i["font"]["color"].lower() in ("#80151a", "#8a1a1a") for i in row["items"]):
                kind = "section" if re.match(r"^(?:[IVXLCDM]+)?\.\d+(?:\.)?\s+", row["text"]) else "subheading"
            elif color in ("#1e1c1a", "#1a1a1a") and all("i" in c.get("style", ()) for c in row["chunks"] if c["text"].strip()):
                kind = "subheading" if row["x"] <= (65 if symbol else 51) + 1 else "quote"
            else:
                kind = "body"
            row["kind"] = kind

        if table_items:
            table_tex, raw_rows = recover_table(table_items, centered_labels=not symbol)
            used.extend(table_items)
            tables.append(dict(source_page=pno, rows=raw_rows))
            rows.append(dict(y=min(i["y"] for i in table_items), kind="table", tex=table_tex))
            rows.sort(key=lambda row: row["y"])

        j = 0
        while j < len(rows):
            row = rows[j]
            kind = row["kind"]
            if kind == "table":
                flush()
                emit("table", row["tex"], pno)
                previous_line = None
                j += 1
                continue
            if kind in ("chapter", "part", "section", "subheading"):
                flush()
                heading_chunks = row["chunks"][:]
                raw = row["text"]
                # Wrapped headings are one semantic block.
                while j+1 < len(rows) and rows[j+1]["kind"] == kind and rows[j+1]["y"]-rows[j]["y"] < 30:
                    j += 1
                    heading_chunks.append(dict(text=" ", style=(), font={}))
                    heading_chunks.extend(rows[j]["chunks"])
                    raw += " " + rows[j]["text"]
                raw = re.sub(r"\s+", " ", raw).strip()
                clean = raw
                if kind == "section":
                    clean = re.sub(r"^(?:[IVXLCDM]+)?\.\d+(?:\.)?\s+", "", raw)
                    tex = r"\section{" + escape(clean) + "}"
                elif kind == "subheading":
                    tex = r"\subsection*{" + render(heading_chunks) + "}"
                elif kind == "part":
                    clean = (part_label + ". " if part_label else "") + raw
                    tex = r"\part*{" + escape(clean) + "}\n\\addcontentsline{toc}{part}{" + escape(clean) + "}"
                elif chapter_number is not None:
                    tex = ""
                    if not mainmatter:
                        tex = "\\mainmatter\n"
                        mainmatter = True
                    tex += r"\setcounter{chapter}{" + str(chapter_number-1) + "}\n\\chapter{" + escape(clean) + "}"
                else:
                    tex = r"\chapter*{" + escape(clean) + "}\n\\addcontentsline{toc}{chapter}{" + escape(clean) + "}\n\\markboth{" + escape(clean) + "}{}"
                heading_records.append(dict(kind=kind, text=raw, source_page=pno, number=chapter_number if kind=="chapter" else None))
                emit(kind, tex, pno, original_text=raw)
                previous_line = None
                drop_remaining = 0
                j += 1
                continue

            # Paragraph indentation, vertical gaps and distinct quote ink are
            # stronger signals than sentence punctuation in a printed PDF.
            leftmargin = 65 if symbol else 51
            indent = row["x"] > leftmargin + 7
            numbered = bool(re.match(r"^\d+\.\s", row["text"]))
            boundary = kind != para_kind or row.get("drop") or numbered
            if previous_line and previous_line["page"] == pno:
                boundary |= row["y"] - previous_line["y"] > 19
                boundary |= bool(indent and row["x"] > previous_line["x"] + 4
                                 and drop_remaining <= 0 and kind == "body")
            elif previous_line:
                boundary |= bool(indent and kind == "body")
            if boundary:
                flush()
            para_kind = kind
            current = [dict(c) for c in row["chunks"]]
            if paragraph:
                space = separator(paragraph, current)
                if space:
                    paragraph.append(dict(text=space, style=(), font={}))
            if row.get("drop"):
                drop = row["drop"]["text"]
                # Keep the drop cap as genuine editable text, with a marker
                # interpreted below only when serializing this paragraph.
                current.insert(0, dict(text=drop, style=("drop",), font={}))
                drop_remaining = 3
            paragraph.extend(current)
            para_pages.append(pno)
            drop_remaining -= 1
            previous_line = dict(page=pno, y=row["y"], x=row["x"])
            j += 1
        if not symbol and pno == 2:
            flush()
            emit("verso-end", r"\clearpage", pno)
    flush()

    preamble = PREAMBLE
    for key, value in dict(WIDTH=width, HEIGHT=height, INNER=inner, OUTER=outer, TITLE=title).items():
        preamble = preamble.replace(key, str(value))
    if not symbol:
        preamble += r"""
% The methodology edition uses Libertine headings and drop capitals.
\renewcommand{\LettrineFontHook}{\headingfont\color{churchred}}
\titleformat{\chapter}[display]{\centering\headingfont\color{churchred}}
 {\normalsize\thechapter}{0.6em}{\Large}
 [\vspace{0.4em}{\color{churchred}\pgfornament[width=22mm]{72}}]
\titleformat{\section}{\headingfont\color{churchred}}{\thesection.}{0.5em}{}
\titleformat{\subsection}{\headingfont\color{churchred}}{}{0pt}{}
"""
    (base / "preamble.tex").write_text(preamble, encoding="utf-8")
    chapters = base / "chapters"
    chapters.mkdir(exist_ok=True)
    files, content = [], []

    def save():
        if content:
            filename = f"{len(files):03d}.tex"
            (chapters / filename).write_text("\n\n".join(content) + "\n", encoding="utf-8")
            files.append(filename)
            content.clear()

    for block in blocks:
        if block["kind"] in ("chapter", "part"):
            save()
        content.append(f"% Original PDF page {block['page']}\n" + block["tex"])
    save()
    main = "% Reconstructed from the PDF; see recovery/document.json and README.txt.\n"
    main += "\\input{preamble.tex}\n\\begin{document}\n\\frontmatter\n"
    main += "\n".join(r"\input{chapters/" + f + "}" for f in files)
    main += "\n\\end{document}\n"
    (base / "main.tex").write_text(main, encoding="utf-8")
    total = sum(1 for _ in root.iter("text"))
    assigned = [i["id"] for i in used] + [i["id"] for i in excluded]
    assert len(assigned) == total and len(set(assigned)) == total, "Text node loss or duplication"
    report = dict(project=name, status="editable_reconstruction_from_pdf", original_main_tex_found=False,
                  original_pages=len(root.findall("page")), total_text_nodes=total,
                  retained_text_nodes=len(used), excluded_text_nodes=len(excluded),
                  all_nodes_accounted_for=True, unassigned_nodes=0, headings=heading_records, tables=tables,
                  excluded=excluded, blocks=blocks,
                  limitations=["Original bookmarks, hyperlink destinations and automatic references are not recovered.",
                               "Line-end hyphens and paragraph boundaries were inferred and need editorial review.",
                               "Original table geometry and typographic spacing are not recovered exactly."])
    (base / "recovery/document.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (base / "recovery/hyphen-review.json").write_text(
        json.dumps(HYPHEN_DECISIONS, ensure_ascii=False, indent=2), encoding="utf-8")
    print(name, "retained", len(used), "nodes;", len(files), "chapter files; unassigned: 0")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--overwrite", action="store_true", help="replace previously generated editable source files")
    args = parser.parse_args()
    for project in ("symbol", "smd-methodology"):
        recover(project, overwrite=args.overwrite)
