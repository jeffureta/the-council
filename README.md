# The Council

The Council is an OpenMausBot group chat built for free, multi-model research and note-taking. It works as a five-bot team split into two halves:

1. **Research team (`G`, `O`, `Claude`):** Uses three LLMs—**Gemini** (Free API), **OpenRouter** (free models), and **Claude** (included with Google AI Pro)—so you can compare independent research answers side by side with **no extra cost**.
2. **Note-taking & Obsidian team (**`Yama`**, **`Obi`**):** Turns those research answers into clean, structured notes and saves them straight into your **Obsidian** vault so nothing gets lost.

This repository holds the declarative configuration (`council.yaml`) and the Python CLI (`councilctl`) that manage the group chat.

## Members

### Research Team ($0 Free APIs)

| Bot | LLM / Provider | Cost | CLI / Repo |
| :--- | :--- | :--- | :--- |
| **G** | Google Gemini (Free API) | $0 (free API) | [`gctl`](https://github.com/jeffureta/g-info-bot) |
| **O** | OpenRouter free models | $0 (free API) | [`octl`](https://github.com/jeffureta/o-openrouter-bot) |
| **Claude** | Claude (Antigravity) | Included with Google AI Pro (no extra cost) | [`claudectl`](https://github.com/jeffureta/claude-research-bot) |

> **Privacy note (Gemini Free API):** **G** runs on Google's free Gemini API tier. Because free-tier prompts may be reviewed or used by Google to improve its products and models, **do not send sensitive, private, or confidential information** to **G** (or to the Council when **G** is included).

### Note-Taking & Obsidian Team

| Bot | Role | CLI / Repo |
| :--- | :--- | :--- |
| **Yama** | Note-taking Bot — organizes research answers into clear, readable notes | [`yama`](https://github.com/jeffureta/yama) |
| **Obi** | Obsidian Bot — saves and manages those notes inside your Obsidian vault | [`obictl`](https://github.com/jeffureta/obi) |

## How It Works

1. **Ask a question:** Send a prompt to the Council (or run `councilctl ask "..."`).
2. **Parallel research:** **G**, **O**, and **Claude** each answer independently using free APIs.
3. **Archive locally:** `councilctl archive` saves the side-by-side comparison as a Markdown file in `research/` (gitignored by default so private notes stay local).
4. **Take notes:** **Yama** distills the findings into structured, easy-to-scan notes.
5. **Save to Obsidian:** **Obi** files those notes directly into your Obsidian vault via iCloud Drive so they are searchable across devices.

## Installation

### Option 1: Let an AI Agent Do It (Easiest)

Copy and paste this prompt into your AI coding agent (Claude, Gemini, Codex, etc.):

```text
Please install and verify The Council (https://github.com/jeffureta/the-council) on my machine:

1. Clone https://github.com/jeffureta/the-council.git (if not already cloned) and cd into it.
2. Create a Python virtual environment at `.venv` and install the package with dev extras:
   python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
3. Run the test suite:
   .venv/bin/pytest -q --tb=short
4. Validate the declarative config:
   .venv/bin/councilctl validate
5. Report any errors, test results, and remind me which optional keys/tokens I still need to configure locally (do not ask me to paste API keys into chat, and never commit secrets).
6. Remind me that G uses the free Gemini API tier, so I should not send sensitive or confidential information through it.
```

### Option 2: Manual Setup

```bash
git clone https://github.com/jeffureta/the-council.git
cd the-council
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest -q --tb=short
.venv/bin/councilctl validate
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

Send a question to the research models and save their answers as a side-by-side Markdown report:

```bash
councilctl ask "Council, what is the best local SQLite backup strategy?"
councilctl ask "@Council compare Redis vs SQLite"
councilctl ask "Critique this expert's claims" --youtube "https://youtu.be/<video_id>"
councilctl youtube "https://youtu.be/<video_id>" --max-tokens 3000
councilctl watch --interval 2.0
councilctl archive --question "SQLite backup strategy"
```

Collective group calls are defined declaratively in `council.yaml` under `groups:` (default: `council: [G, O, Claude]`). Typing `Council` at the start of a message or `@Council` anywhere expands to `@G @O @Claude` both in `councilctl ask` and when `councilctl watch` is running as a lightweight UI relay.

YouTube research uses `$0` pure-Python caption extraction (`youtube-transcript-api`) with noise stripping, sparse `[MM:SS]` anchors, deterministic `--max-tokens` compression (default `3000`), and local disk caching in `.cache/youtube/` (gitignored).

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
