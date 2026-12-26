# Методички

Редактируемые проекты четырёх брошюр на XeLaTeX. Рабочие исходники,
исходные материалы и сведения о реконструкции хранятся вместе.

| Проект | Рабочая папка | Текущая сборка |
|---|---|---|
| Православие как учение о полноте реальности | [orthodoxy](brochures/orthodoxy/) | 103 страницы |
| Исламские цитаты | [islamic-quotes](brochures/islamic-quotes/) | 90 страниц |
| Символ веры | [symbol](brochures/symbol/) | 132 страницы |
| Мыслит мышление | [smd-methodology](brochures/smd-methodology/) | 78 страниц |

## Начало работы

Проверенная среда: Windows, Python 3.14.3, TeX Live 2025 с XeLaTeX,
утилиты Poppler в PATH. Шрифты и пакеты перечислены в [BUILD.txt](brochures/BUILD.txt).
На другой машине наличие шрифтов нужно проверить перед сборкой.
Python-зависимости закреплены по проверенной среде и требуют Python 3.11+.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -X utf8 scripts/build_brochures.py
.venv\Scripts\python.exe -X utf8 scripts/verify_brochures.py
```

Для одной брошюры: `python -X utf8 scripts/build_brochures.py symbol`.
Готовые PDF появляются в `brochures/output/`; они и временные файлы
`build/` не включаются в Git. Найденные оригинальные PDF в `original/`
сохраняются как источники для сверки.

## Где что лежит

- `brochures/<project>/main.tex` — точка входа в сборку.
- `chapters/` и `preamble.tex` — текст и оформление реконструированных книг.
- `original/`, `recovery/`, `editorial/` — оригиналы, происхождение текста и история правок.
- `materials/` и `assets/` внутри каждой брошюры — новые материалы и изображения.
- `brochures/symbol/transcripts/` — 23 транскрибации с индексом и контрольными суммами.
- `scripts/` — сборка, проверки и просмотр вёрстки.
- `docs/` — порядок работы, текущее состояние и справочные навыки.

Ранняя папка `symbol/` и архивы выдачи остаются локально; рабочая версия
«Символа веры» находится в `brochures/symbol/`.

## Дальнейшая работа

Читайте [порядок редактирования](docs/workflow.md) и [состояние проектов](docs/project-status.md).
Проверки текста не заменяют просмотра PDF. Не запускайте повторную
реконструкцию поверх отредактированных глав: она заменит ручные исправления.
Существующий `AGENTS.md` сохранён; фактическая структура и команды описаны здесь.

Лицензия на тексты и материалы пока не выбрана; файл LICENSE не добавлен.
