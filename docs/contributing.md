# Contributing

The full policy is in [CONTRIBUTING.md](https://github.com/AtaCanYmc/forex-pytory/blob/main/CONTRIBUTING.md). This page covers the day-to-day commands.

## Set up

```bash
uv sync --all-extras
```

Or with `venv`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,mcp,docs]"
```

## Check your change

`make check` runs everything CI runs:

| Command | Runs |
| :--- | :--- |
| `make lint` | Flake8 |
| `make format-check` | Black, without changing files |
| `make typecheck` | Mypy |
| `make test` | Pytest with coverage |
| `make security` | Bandit and pip-audit |

`make format` applies Black.

## Edit the documentation

Pages live in `docs/` as Markdown. `scripts/build_docs.py` turns them into the HTML published on the website.

```bash
make docs-build
make docs-serve
```

The build fails on a broken link, a missing heading anchor, or a page that is not in the navigation. To add a page, create the file and list it in `NAV` in `scripts/build_docs.py`.

## Commit messages

Use [Conventional Commits](https://www.conventionalcommits.org/): `feat`, `fix`, `docs`, `refactor`, `test` or `chore`. Release Please builds the changelog and version number from them.
