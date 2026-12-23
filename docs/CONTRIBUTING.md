# Contributing to AI IQ 300

**English** · [Türkçe](CONTRIBUTING.tr.md) · [README](../README.md)

Thank you for helping. Bug reports, fixes, translations, skills, agents and new providers are all welcome. Please read
the [Code of Conduct](CODE_OF_CONDUCT.md) first; security problems go through the [security policy](SECURITY.md), not
a public issue.

## Ways to help

- **Report a bug:** open an issue with the *Bug report* form. Add the version (About page or `VERSION`), the model and
  provider, what you did, what you expected and what happened. Logs from `data/logs/` help a lot; remove API keys and
  personal data first.
- **Suggest a feature:** use the *Feature request* form and describe the problem before the solution.
- **Translate:** every interface text lives in `languages/en.json` and `languages/tr.json`. A new language is a new
  `languages/<code>.json` with the same keys.
- **Add a skill or an agent:** skills are Markdown files in `skills/`, agents in `agents/`. Copy an existing one; the
  front matter (`name`, `description`, `triggers`) decides when it loads.
- **Fix code:** pick an open issue or say in a new one what you want to change, so work is not done twice.

## Development setup

Requirements: Python 3.12, Node.js 20+ and Git. Windows, Linux and macOS are supported.

```bash
git clone https://github.com/AppsTRDesign/AI-IQ-300.git
cd AI-IQ-300
install.bat        # Windows  (Linux / macOS: ./install.sh)
run.bat            # Windows  (Linux / macOS: ./run.sh)  → http://localhost:8300
```

Frontend with hot reload while the backend runs:

```bash
cd frontend
npm install
npm run dev
```

## Before you open a pull request

1. **Tests pass:** `python -m pytest tests -q -p no:cacheprovider`. Tests use a temporary data folder
   (`tests/conftest.py`) and never touch your real `data/` or real models; keep it that way in new tests.
2. **The frontend builds:** `cd frontend && npm run build`.
3. **The version is consistent:** `python set_version.py --check`. Do not change `VERSION` in a pull request; the
   maintainers set it at release time.
4. **Both languages:** every new interface text, guide page and README change exists in English and Turkish. Use
   `t("key")` in the frontend and add the key to both language files; never hardcode a text. Every `X.md` has a
   Turkish twin `X.tr.md` with the same headings, version sections, tables, code blocks, images and links:
   `python check_docs.py` (CI runs it too).
5. **Release notes:** add a line under the newest section of `CHANGELOG.md` and `CHANGELOG.tr.md`, and the technical
   detail to `PROJECT_STATE.md` / `PROJECT_STATE.tr.md`.
6. **No secrets:** never commit `data/`, `chat/`, `workspace/`, `.env` files, API keys or tokens.

CI runs the same checks on Windows for every push and pull request ([`ci.yml`](../.github/workflows/ci.yml)).

## Code style

- Python: type hints where they help, short functions, comments that say *why*. Keep tool results plain English so
  every model understands them; user-facing text goes through the language files.
- React: function components, Tailwind classes and the theme variables (`bg-elev`, `text-muted`, ...), the app's own
  `Select`, `Modal` and `Button` components. Every screen must work on a phone and in light and dark themes.
- Keep a change focused: one fix or feature per pull request, with a test that fails without it.

## Commit messages

A short summary line in the imperative ("Fix the MCP tool picker"), an empty line, then what changed and why.

## Licence

By contributing you agree that your contribution is released under the project's [MIT licence](../LICENSE).
