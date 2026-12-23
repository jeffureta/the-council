# The Council

The Council is an OpenMausBot group chat built for free, multi-model research. It brings together three LLMs—**Gemini** (**G**), **OpenRouter** (**O**), and **Claude** (**Claude**)—using their free APIs so you can compare independent answers side by side at **$0**.

This repository holds the declarative configuration (`council.yaml`) and the Python CLI (`councilctl`) that manage the group chat.

## Members

| Bot | LLM / Provider | Cost | CLI |
| :--- | :--- | :--- | :--- |
| **G** | Google Gemini (via OpenRouter Free) | $0 (free API) | [`gctl`](https://github.com/jeffureta/g-info-bot) |
| **O** | OpenRouter free models | $0 (free API) | [`octl`](https://github.com/jeffureta/o-openrouter-bot) |
| **Claude** | Claude (Antigravity) | $0 (free tier) | [`claudectl`](https://github.com/jeffureta/claude-research-bot) |

## Installation

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest -q --tb=short
```

## Usage

### Validate & Sync

Check your configuration, preview changes, and sync them with OpenMausBot:

```bash
councilctl validate
councilctl diff
councilctl sync
```

> **Note:** Updating channel `memberIds` requires an OpenMausBot token with `admin` scope. You can also add members directly in the OpenMausBot Desktop App UI.

### Research & Archive

Send a question to all three models and save their answers as a side-by-side Markdown report:

```bash
councilctl ask "What is the best local SQLite backup strategy?"
councilctl archive --question "SQLite backup strategy"
```

Saved reports are written to `research/` (gitignored by default so private notes stay local).

## License

MIT — see [LICENSE](LICENSE).

## Contributing & Security

- Contributions are welcome—see [CONTRIBUTING.md](CONTRIBUTING.md).
- To report a security issue privately, see [SECURITY.md](SECURITY.md).

<!-- kat:coffee:start -->
### ☕ Buy Me a Coffee

- [Stripe](https://buy.stripe.com/fZu5kD4IrgmI6ss2Jt0Ba00)
- [PayPal](https://paypal.me/jeffureta)
<!-- kat:coffee:end -->
