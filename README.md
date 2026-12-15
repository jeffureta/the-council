# The Council

Declarative configuration and Python CLI (`councilctl`) for **The Council** — an OpenMausBot multi-LLM research group chat uniting **Meta**, **G**, and **O** for independent, `$0` cost-free research answers.

## Members

| Bot | Provider | CLI |
| :--- | :--- | :--- |
| **Meta** | OpenRouter (Llama) | `metactl` |
| **G** | Google (OpenRouter Free) | `gctl` |
| **O** | OpenRouter Free | `octl` |

## Quickstart

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest -q --tb=short
```

### Validate & Sync

```bash
councilctl validate
councilctl diff
councilctl sync
```

> **Note:** Updating channel `memberIds` requires an OpenMausBot token with `admin` scope (or adding **O** directly in the OpenMausBot Desktop App UI).

### Research & Archive

```bash
councilctl ask "What is the best local SQLite backup strategy?"
councilctl archive --question "SQLite backup strategy"
```

Reports are saved as side-by-side Markdown files in `research/` (gitignored by default).
