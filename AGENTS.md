# Repository Guidelines

## Project Structure & Module Organization

This workspace is currently empty apart from this guide. No source code, tests, assets, or dependency manifests exist yet. Keep new work organized by purpose and update this guide when a stable structure emerges.

For a documentation project, use `docs/` for written material and `assets/` for supporting images or examples. If executable code is introduced, place it in `src/` and its automated tests in `tests/`. Create these directories only when needed. Use relative links between repository files.

## Build, Test, and Development Commands

No build system, development server, package manager, or test commands are configured. Do not assume commands such as `npm test` or `make build` are available.

Useful PowerShell inspection commands:

- `Get-ChildItem -Force`: list files, including hidden configuration.
- `Get-Content -LiteralPath AGENTS.md`: read contributor instructions.

When adding tooling, document its prerequisites and exact setup, build, and verification commands here.

## Style & Naming Conventions

Use descriptive filenames with consistent casing; prefer lowercase hyphenated names such as `getting-started.md`. Write Markdown with a single top-level title, descriptive section headings, fenced code blocks with language labels, and relative asset paths. Use spaces rather than tabs and keep indentation consistent within each file.

No formatter or linter is configured. If introducing one, commit its configuration and document how to run it.

## Testing Guidelines

No testing framework or coverage target exists. Review documentation for accurate commands, working links, and correctly referenced assets. For new executable functionality, add focused tests and document the chosen framework, test naming convention, and invocation.

## Commit & Pull Request Guidelines

This directory is not currently a Git repository, so no commit history or established conventions can be inspected. Once version control is introduced, use concise, imperative commit subjects such as `Add installation guide`.

Pull requests should explain the purpose, summarize affected files, and describe verification performed. Link relevant issues when available and include screenshots for visual changes. Keep credentials, tokens, and machine-specific configuration out of committed files.
