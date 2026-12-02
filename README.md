# envpulse

A zero-runtime-dependency Python CLI tool that inspects a local project directory for `.env` configuration hygiene, Git repository status, workspace disk/cache footprint, and safe cache cleanup.

## Features

- **`.env` checks:** Detects `.env` and `.env.example` presence, keys listed in `.env.example` but missing from `.env`, empty values, and secret-like key names.
- **Git status:** Reports the active branch along with modified/staged and untracked file counts.
- **Disk & cache overview:** Calculates total directory size and flags heavy or cache/build directories (such as `.venv`, `venv`, `node_modules`, `__pycache__`, `.pytest_cache`, `.ruff_cache`, `dist`, `build`, and `target`).
- **Cache cleanup (`clean`):** Lists removable cache and build directories in safe dry-run mode by default, and deletes them only when `--yes` (or `-y`) is passed.
- **Strict mode:** Exits with status `1` when `.env` issues or uncommitted Git changes are found.

## Installation

From the project root with your virtual environment active:

```bash
pip install -e ".[dev]"
```

## Usage

Inspect the current directory:

```bash
envpulse
```

Inspect a specific project path and fail on `.env` or Git issues:

```bash
envpulse /path/to/project --strict
```

Preview removable cache/build folders safely (dry-run default):

```bash
envpulse clean
envpulse clean /path/to/project
```

Delete removable cache/build folders after reviewing the dry-run output:

```bash
envpulse clean --yes
envpulse clean /path/to/project -y
```

## Development

Run linting and unit tests:

```bash
ruff check . && pytest -v
```

## License

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.

## Support

If you find this tool useful, you can support future development on [Ko-fi](https://ko-fi.com/andrewhall99564).
