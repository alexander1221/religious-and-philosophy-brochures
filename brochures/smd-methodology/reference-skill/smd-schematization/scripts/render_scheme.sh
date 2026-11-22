#!/usr/bin/env bash
# Собирает одну схему (тело tikzpicture) в отдельные PDF и PNG.
#   render_scheme.sh path/to/body.tex [outdir] [dpi]
# body.tex содержит только \begin{tikzpicture}...\end{tikzpicture}.
# Требуется: xelatex, шрифт PT Mono (fonts-paratype) или Liberation Mono,
# pdftoppm (poppler-utils).
set -euo pipefail
BODY="$(readlink -f "$1")"
OUT="${2:-$(dirname "$BODY")}"
DPI="${3:-160}"
HERE="$(cd "$(dirname "$0")" && pwd)"
LIB="$(readlink -f "$HERE/../assets/mmk-tikz.tex")"
NAME="$(basename "${BODY%.tex}")"
mkdir -p "$OUT"
TMP="$(mktemp -d)"
FONT="PT Mono"
fc-list | grep -q "PT Mono" || FONT="Liberation Mono"
cat > "$TMP/$NAME.tex" <<EOF
\documentclass[border=6pt]{standalone}
\usepackage{fontspec}
\usepackage{polyglossia}\setdefaultlanguage{russian}
\setmainfont{Liberation Serif}\setsansfont{Liberation Sans}
\setmonofont{$FONT}
\usepackage{tikz}
\input{$LIB}
\begin{document}
\input{$BODY}
\end{document}
EOF
( cd "$TMP" && xelatex -interaction=nonstopmode -halt-on-error "$NAME.tex" > /dev/null ) || {
  echo "Ошибка сборки, лог: $TMP/$NAME.log" >&2; grep -E "^!" -A4 "$TMP/$NAME.log" >&2 || true; exit 1; }
cp "$TMP/$NAME.pdf" "$OUT/$NAME.pdf"
pdftoppm -png -r "$DPI" -singlefile "$OUT/$NAME.pdf" "$OUT/$NAME"
echo "пропавших глифов: $(grep -c "Missing character" "$TMP/$NAME.log" || true)"
echo "$OUT/$NAME.pdf"
echo "$OUT/$NAME.png"
