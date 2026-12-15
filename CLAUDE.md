# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`vast-inspector` follows a VAST or VMAP tag hop by hop, validates it against the IAB VAST 2.0–4.4 spec, and explains why a video ad will not play, with CTV and SSAI checks. Python package, CLI and MCP server.

## Commands

```bash
uv sync                                              # Python 3.11+, everything pinned in uv.lock
uv run ruff check . && uv run ruff format --check .
uv run mypy src                                      # strict
uv run pytest                                        # live tests are skipped by default (addopts)
uv run pytest tests/test_cli.py::test_name -q        # one test
uv run pytest --cov --cov-fail-under=80              # what CI runs
uv run pytest -m live                                # opt-in: real network or APIs
uv run vast-inspector --help
```

Try it with no network: `uv run vast-inspector demo` lists the demo scenarios, then `uv run vast-inspector inspect demo:ctv-chain --device roku`.

CI (`.github/workflows/ci.yml`) runs ruff, mypy and pytest with coverage on Python 3.11 to 3.13, plus a `secrets` job that runs the gitleaks CLI over the full history.

## How the package is laid out

Every OpenAds single-purpose tool has the same shape, and the same module names mean the same thing:

- `models.py`: pydantic models for the input and for the report (findings, severity, verdict).
- The engine modules build a report from parsed input; `render.py` / `text.py` turn it into terminal text, verdict first.
- `cli.py` (typer) and `server.py` (MCP, `mcp==2.3.0`) are thin layers over the same functions, so the CLI, the MCP tools and the Python API always agree. MCP tools carry `readOnlyHint` annotations; `tests/test_server.py` checks them with an in-process `mcp.Client`.
- `demo.py` holds a synthetic world with planted problems. Any target written `demo:<name>` resolves there instead of the network, which is how the quick start and most tests run with no network. When you add a check, add a demo case that triggers it.
- `netguard.py` / `fetch.py` (where present) keep every fetch on the public internet (an SSRF guard, re-checked on each redirect) with size caps and timeouts. Route new fetches through them.
- `localfiles.py` limits which local files an MCP tool called by a model may read. Tools that take a path go through it.

## Pipeline

`inspector.py` drives one inspection: `chain.py` follows wrappers (or a VMAP's breaks) through `fetch.py`; `parse.py` turns each document into the model; `rules.py` applies version-aware rules; then `ctv.py`, `trackers.py` and `macros.py` check the final ads. `devices.py` emulates Roku, Fire TV and Android TV requests, and `errors.py` explains VAST error codes 100–902. `springserve.py` turns a `springserve:<id>` demand tag into its VAST URL and only works with credentials in `.env`.

## Rules that shape the code

- All data in code, tests, fixtures and docs is synthetic, with fictional names on `*.example` hosts. Never add a real tag, file, capture, domain or company name.
- Tests that touch the network are marked `@pytest.mark.live`; CI never touches the network.
- The tool is read-only: it fetches public files and reads local ones, and never changes anything remotely.
- Output leads with a verdict, then the evidence. Rates are fractions.

## Releasing

The version lives in `pyproject.toml`, `src/vast_inspector/__init__.py` (`__version__`) and `uv.lock`; bump all of them together. Releases are tagged `vX.Y.Z` with a GitHub release, then published to PyPI as `vast-inspector`. Publishing needs the owner's approval.
