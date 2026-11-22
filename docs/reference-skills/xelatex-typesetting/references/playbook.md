# XeLaTeX в этом контейнере — рабочая конфигурация

**Версия 2.0** (сентябрь 2026; в 1.x было неверно сказано, что apt не работает).

Это памятка, проверенная боем. Читая её, начинай генерацию сразу, не пытайся
ставить TeX-пакеты через `tlmgr` — зеркала TeX Live недоступны. Но apt из
репозиториев Ubuntu работает: шрифты и языковые пакеты доустанавливаются.

## Окружение

- `xelatex` стоит: `/usr/bin/xelatex`, TeX Live 2023/Debian. Двух проходов хватает
  для оглавления, ссылок и навигации Beamer.
- Преобразование PDF в PNG для самопроверки: `pdftoppm -png -r 200 file.pdf prefix`
  (для слайдов 4:3 хватает `-r 130`).
- Установка Python-пакетов идёт через `pip install ... --break-system-packages`.
- Доступная сеть для bash сильно ограничена (см. `network_configuration`);
  TeX-зеркала недоступны.

## Шрифты (проверены, кириллицу содержат)

**Есть из коробки:**
`Liberation Serif`, `Liberation Sans`, `Liberation Mono`,
`DejaVu Serif`, `DejaVu Sans`, `DejaVu Sans Mono`,
`Lora`, `Carlito`, `FreeSerif`, `FreeSans`, `FreeMono`.

**Доустанавливаются через apt** (проверено 2026-09-17, см. раздел про сеть):
`PT Serif` / `PT Sans` (`fonts-paratype`), `EB Garamond` (`fonts-ebgaramond`),
`Linux Libertine O` (`fonts-linuxlibertine`), `GFS Artemisia` — греческий,
включая политонику (`fonts-gfs-artemisia`).

```bash
apt-get install -y fonts-paratype fonts-ebgaramond fonts-linuxlibertine \
                   fonts-gfs-artemisia texlive-lang-cyrillic && fc-cache -f
```

Перед использованием любого шрифта проверяй `fc-list "FontName"`, а перед
указанием начертания — `fc-list : family style | grep -i "FontName"`.
Имена начертаний не угадываются: «EB Garamond Italic» не существует,
есть «EB Garamond 12 Italic».

**Ловушка оптических размеров.** У EB Garamond два оптических варианта, «08»
и «12». Вариант «08» кириллицы НЕ содержит, и на мелком кегле
(`\footnotesize` в таблицах, подписях) он молча подменяет основной: буквы
превращаются в квадратики при нуле ошибок компиляции. Лечится подключением
конкретных файлов вместо имени семейства:

```latex
\setmainfont{EBGaramond12-Regular.otf}[
  Path           = /usr/share/fonts/opentype/ebgaramond/ ,
  ItalicFont     = EBGaramond12-Italic.otf ,
  BoldFont       = EBGaramond12-Regular.otf ,  BoldFeatures       = {FakeBold=2.2},
  BoldItalicFont = EBGaramond12-Italic.otf ,   BoldItalicFeatures = {FakeBold=2.2}]
```

Здесь же второе: в `EBGaramond12-Bold` кириллицы тоже нет, поэтому жирность
имитируется `FakeBold`. Не «чинить» это подключением настоящего Bold.

## Критическая ловушка polyglossia + русский

`\setdefaultlanguage{russian}` требует, чтобы у **всех трёх** семейств шрифтов
(`main`, `sans`, `mono`) была кириллица. Если задать только `\setmainfont`,
компилятор пройдёт, но выдаст десятки ошибок «current latin sans serif font does
not contain Cyrillic». Лечится тем, что все три сетятся явно.

## Стандартный преамбул для русского документа

```latex
\documentclass[11pt]{article}

\usepackage{fontspec}
\usepackage{polyglossia}
\setdefaultlanguage{russian}
\setotherlanguage{english}
\setmainfont{Liberation Serif}
\setsansfont{Liberation Sans}
\setmonofont{DejaVu Sans Mono}

\usepackage{geometry}
\geometry{a4paper, margin=2.5cm}
\usepackage{parskip}

% Снижает overfull \hbox на узких русских строках в разы:
\usepackage{microtype}
\emergencystretch=2.8em
\hyphenpenalty=1200
\tolerance=1200

\usepackage{xcolor}
\usepackage{titlesec}
\usepackage[most]{tcolorbox}   % цветные врезки/блоки
\usepackage{enumitem}
\usepackage{graphicx}
\usepackage[hidelinks]{hyperref}
```

## TikZ — что есть и где грабли

```latex
\usepackage{tikz}
\usetikzlibrary{arrows.meta, positioning, calc, shapes.geometric,
  backgrounds, fit, decorations.pathreplacing, decorations.pathmorphing}
```

**Имена пользовательских стилей не должны совпадать с ключами TikZ.** Конкретно
`cap` — это ключ `line cap`, его нельзя использовать как имя стиля
(`\tikzset{cap/.style={...}}` сработает, но в любом узле `\node[cap]` TikZ будет
ругаться «The key '/tikz/cap' requires a value»). Используй `cptn`, `caption`,
свой префикс — что угодно, только не зарезервированное слово.
Аналогично избегай `pos`, `to`, `at`, `node`, `path` как имён стилей.

**Семейства имён, безопасные для своих стилей:** двух-/трёхбуквенные с заглавной
(`Acc`, `Box`, `Cap`), либо с префиксом проекта (`my-box`, `my-arrow`).

## Многокадровые TikZ-схемы (для вставки в другие документы)

Класс `standalone` с режимом `multi=tikzpicture` даёт многостраничный PDF, где
каждая `tikzpicture` — отдельная обрезанная страница. Эти страницы потом
вставляются куда угодно через `\includegraphics[page=N]{file.pdf}`.

```latex
\documentclass[multi=tikzpicture, crop, border=8pt]{standalone}
\usepackage{fontspec}
\usepackage{polyglossia}
\setdefaultlanguage{russian}
\setotherlanguage{english}
\setmainfont{Liberation Sans}
\setsansfont{Liberation Sans}
\setmonofont{DejaVu Sans Mono}
\usepackage{tikz}
\usetikzlibrary{...}
\begin{document}
\begin{tikzpicture} ... \end{tikzpicture}  % страница 1
\begin{tikzpicture} ... \end{tikzpicture}  % страница 2
\end{document}
```

## Beamer — стандартный шаблон в духе miniframes

Та самая верхняя навигационная панель с секциями и точками — это `miniframes`.
Бордово-бирюзовая палитра — узнаваемый «академический математический» вид.

```latex
\documentclass[11pt, aspectratio=43]{beamer}   % 169 для широкоэкранного

\usepackage{fontspec}
\usepackage{polyglossia}
\setdefaultlanguage{russian}
\setotherlanguage{english}
\setmainfont{Liberation Sans}
\setsansfont{Liberation Sans}
\setmonofont{DejaVu Sans Mono}

\useoutertheme[subsection=false]{miniframes}
\useinnertheme{rounded}

\definecolor{cMaroon}{RGB}{124,18,58}
\definecolor{cTeal}{RGB}{23,165,180}
\definecolor{cTealDark}{RGB}{0,135,150}

\setbeamercolor{structure}{fg=cMaroon}
\setbeamercolor{title}{fg=cMaroon}
\setbeamercolor{frametitle}{fg=cMaroon, bg=white}
\setbeamercolor{author in head/foot}{bg=cMaroon, fg=white}
\setbeamercolor{title in head/foot}{bg=cTealDark, fg=white}
\setbeamercolor{date in head/foot}{bg=cMaroon, fg=white}
\setbeamercolor{block title}{bg=cMaroon, fg=white}
\setbeamercolor{block body}{bg=cMaroon!7, fg=black}
\setbeamercolor{block title example}{bg=cTealDark, fg=white}
\setbeamercolor{block body example}{bg=cTeal!13, fg=black}
\setbeamercolor{itemize item}{fg=cMaroon}

\setbeamertemplate{blocks}[rounded][shadow=false]
\setbeamertemplate{itemize items}[circle]
% НЕ ставь \setbeamertemplate{navigation symbols}{} — символы внизу справа
% обычно нужны и пользователи их ждут.

% Бирюзовая линейка под заголовком кадра:
\setbeamertemplate{frametitle}{%
  \nointerlineskip\vspace{2.2mm}%
  {\usebeamerfont{frametitle}\usebeamercolor[fg]{frametitle}\insertframetitle\par}%
  \vspace{1mm}{\color{cTeal}\rule{\linewidth}{1pt}}}

% Трёхчастный нижний колонтитул в стиле Madrid:
\setbeamertemplate{footline}{\leavevmode%
  \hbox{%
  \begin{beamercolorbox}[wd=.34\paperwidth,ht=2.5ex,dp=1.15ex,center]{author in head/foot}\insertshortauthor\end{beamercolorbox}%
  \begin{beamercolorbox}[wd=.44\paperwidth,ht=2.5ex,dp=1.15ex,center]{title in head/foot}\insertshorttitle\end{beamercolorbox}%
  \begin{beamercolorbox}[wd=.22\paperwidth,ht=2.5ex,dp=1.15ex,right]{date in head/foot}\insertshortdate\hspace*{1.4em}\insertframenumber\,/\,\inserttotalframenumber\hspace*{1.2ex}\end{beamercolorbox}}}
```

## Книжная вёрстка (брошюры, тома)

Для книжного макета с антиквой (блок 135×200, буквицы, орнаменты) есть
отдельный промпт `брошюры.md` — там канон структуры, правила изложения и
проверенная преамбула целиком. Здесь только технические частности, которые
всплывают и вне книг:

- **Буквица:** пакет `lettrine`, крючок для шрифта называется
  `\LettrineFontHook`, а не `\lettrinefont`:
  `\renewcommand{\LettrineFontHook}{\headingfont\color{accentred}}`.
- **Орнаменты и флероны:** `pgfornament` (есть в контейнере,
  `kpsewhich pgfornament.sty`). Проверенные номера: 72 (флерон), 84, 85, 88
  (линейки-виньетки). Декоративные символы ☦ ❦ ☩ берутся не из антиквы —
  подключай отдельное семейство (`DejaVu Sans`) командой-обёрткой.
- **Греческий, включая политонику:** `\setotherlanguage{greek}` +
  `\newfontfamily\greekfont{GFS Artemisia}`; текст — в `\textgreek{…}`.
- **Разрывы:** `needspace` не даёт врезке оторваться от абзаца
  (`\needspace{4\baselineskip}`), `\widowpenalty=10000 \clubpenalty=10000`
  убирают висячие строки.

## Сборка

```bash
xelatex -interaction=nonstopmode file.tex   # первый проход
xelatex -interaction=nonstopmode file.tex   # второй: оглавление, ссылки, навигация Beamer
```

Третий проход нужен только если используется `biber`/`makeindex` — в типичных
случаях двух хватает. Логи: `grep -E "^! " file.log | head` ловит ошибки,
`grep "Overfull" file.log | wc -l` показывает плотность мелких косяков.

## Файловая система

- `/home/claude` — рабочая папка, сюда пиши промежуточные файлы.
- `/mnt/user-data/uploads/` — read-only, загруженные пользователем файлы.
- `/mnt/user-data/outputs/` — финальные файлы класть сюда и шарить через
  `present_files`. Без копирования туда пользователь файл не увидит.
- `/mnt/skills/public/` — навыки (docx, pptx, xlsx, pdf, frontend-design и т.д.).
  Если задача попадает под их зону ответственности (генерация Word-документов
  и т.п.) — сначала прочитай соответствующий `SKILL.md`. Для чисто LaTeX-задач
  скиллов не нужно, всё в этой памятке.

## Что работает и что нет с сетью

Сеть из bash ограничена списком разрешённых доменов (см.
`network_configuration` в системном промпте). Существенно:

- **`apt-get install` РАБОТАЕТ**, если пакет лежит на `archive.ubuntu.com` /
  `security.ubuntu.com` — они в списке разрешённых. Проверено 2026-09-17:
  установлены `fonts-ebgaramond`, `fonts-linuxlibertine`, `fonts-gfs-artemisia`,
  `fonts-paratype`, `texlive-lang-cyrillic`. То есть шрифты и языковые пакеты
  TeX Live доустанавливаются; после установки — `fc-cache -f`.
  (Прежняя редакция памятки это отрицала — утверждение было неверным.)
- `pip install ... --break-system-packages` работает (PyPI разрешён).
- **`tlmgr install` по-прежнему нет**: зеркала TeX Live не в списке. Нужный
  стиль ищи в `texlive-*` пакетах apt (`kpsewhich style.sty` покажет, есть ли
  он уже) — так ставились `pgfornament`, `lettrine`, `needspace`.
- Шрифты не из apt и не из `fc-list` — поставить неоткуда.
- Прежде чем что-то ставить, проверь, что этого нет: `kpsewhich pkg.sty`,
  `fc-list "Font"`. Обычно уже есть.

## Контроль качества

После сборки всегда:
1. Проверь `grep -E "^! " file.log` — реальные ошибки.
2. Отрендери ключевые страницы в PNG через `pdftoppm` и просмотри через `view`.
   В русской вёрстке наложения и обрезанные подписи легко проскакивают мимо
   компилятора, но мгновенно видны глазами.
3. **Собери контактный лист и посмотри весь документ разом.** Поштучный
   просмотр не ловит то, что видно только в сравнении: сбитый ритм
   колонтитулов, пустые хвосты глав, страницы-сироты, съехавшие таблицы,
   разнобой в отступах. Каждая такая страница по отдельности выглядит
   нормально. ImageMagick 6 в контейнере есть (`montage`, `convert`).

   ```bash
   mkdir -p sheet && pdftoppm -png -r 45 file.pdf sheet/pg     # 45 dpi хватает
   cd sheet && montage -label '%f' -pointsize 26 $(ls pg-*.png | sort -V) \
       -tile 6x -geometry +6+6 -background '#f5f5f5' \
       -bordercolor '#bbbbbb' -border 1 ../contact.png
   ```

   Затем `view ../contact.png` — и только подозрительные страницы рендерь
   отдельно на 110–150 dpi.

   Тонкости, проверенные на практике:
   - **`-label` ставится ДО списка файлов.** После — молча игнорируется,
     лист соберётся без подписей (грабли ImageMagick 6).
   - `sort -V`, иначе `pg-10` встанет раньше `pg-2`.
   - `-tile 6x` — шесть колонок, число строк автоматически. Для книжных
     страниц: до 30 страниц — `6x`, до 60 — два листа по 30, дальше — по
     40–50 на лист, иначе миниатюры нечитаемы. Для слайдов 16:9 — `4x`
     при `-r 60`.
   - Подписи именами файлов (`%f`) достаточно; если нужны чистые номера —
     скопируй страницы в `001.png`, `002.png`… и используй `-label 'с. %t'`.
   - Текст на 45 dpi не читается — это нормально: лист нужен для структуры
     и ритма, а не для вычитки.
4. **Проверь пропавшие глифы.** Отсутствие символа в шрифте — НЕ ошибка
   компиляции: лог чист, а в PDF квадратики. Два дешёвых способа:
   `pdftotext file.pdf - | head -40` (пропавшее вылезет мусором или пустотой)
   и просмотр страницы с самым мелким кеглем — таблиц, подписей, колонтитулов.
   Именно там срабатывают подмены оптическими вариантами шрифта.
5. Только потом копируй в `/mnt/user-data/outputs/` и зови `present_files`.
   **Имя отдаваемого файла — только ASCII**: кириллическое имя PDF или ZIP
   ломает скачивание и открытие у части пользователей Windows. Русское
   название живёт внутри документа и в метаданных PDF (`\hypersetup{pdftitle=…}`).
