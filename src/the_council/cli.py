"""Command-line interface (councilctl) for The Council."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from the_council.client import OpenMausBotClient, OpenMausBotError
from the_council.config import ConfigError, load_config, validate_config
from the_council.report import render_research_markdown, save_report
from the_council.sync import compute_channel_diff, sync_channel


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="councilctl",
        description="Manage and query The Council multi-LLM group chat in OpenMausBot.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="Validate council.yaml")
    p_val.add_argument("--config", default="council.yaml", help="Path to council.yaml")

    p_diff = sub.add_parser("diff", help="Show diff between council.yaml and live channel")
    p_diff.add_argument("--config", default="council.yaml", help="Path to council.yaml")

    p_sync = sub.add_parser("sync", help="Sync council.yaml to live OpenMausBot channel")
    p_sync.add_argument("--config", default="council.yaml", help="Path to council.yaml")
    p_sync.add_argument("--dry-run", action="store_true", help="Preview changes without applying")

    p_ask = sub.add_parser("ask", help="Post a research question to The Council")
    p_ask.add_argument("question", help="Research question to post")
    p_ask.add_argument("--config", default="council.yaml", help="Path to council.yaml")

    p_arch = sub.add_parser("archive", help="Archive latest messages from The Council to research/")
    p_arch.add_argument("--config", default="council.yaml", help="Path to council.yaml")
    p_arch.add_argument("--output-dir", default="research", help="Output directory for Markdown")
    p_arch.add_argument("--question", default="Latest Council Session", help="Report title")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        cfg = load_config(args.config)
        validate_config(cfg)
    except ConfigError as exc:
        print(f"Config error: {exc}", file=sys.stderr)
        return 1

    if args.command == "validate":
        print(f"Config '{args.config}' is valid ({len(cfg.members)} members).")
        return 0

    client = OpenMausBotClient()

    try:
        if args.command == "diff":
            actual = client.get_channel(cfg.channel_id)
            diff = compute_channel_diff(cfg, actual)
            print(f"added_members: {diff.added_members}")
            print(f"removed_members: {diff.removed_members}")
            print(f"default_responder_changed: {diff.default_responder_changed}")
            print(f"bulletin_changed: {diff.bulletin_changed}")
            return 0

        if args.command == "sync":
            diff = sync_channel(client, cfg, dry_run=args.dry_run)
            if not diff.has_changes:
                print("The Council is already in sync.")
            elif args.dry_run:
                print(f"[dry-run] Would sync changes: {diff}")
            else:
                print("Synced The Council channel successfully.")
            return 0

        if args.command == "ask":
            client.send_channel_message(cfg.channel_id, args.question)
            print(f"Posted question to The Council ({cfg.channel_id}).")
            return 0

        if args.command == "archive":
            messages = client.get_channel_messages(cfg.channel_id)
            responses: dict[str, str] = {m.name: "" for m in cfg.members}
            for msg in messages:
                sender = msg.get("senderName") or msg.get("botName") or ""
                if sender in responses:
                    responses[sender] = str(msg.get("text", ""))
            md = render_research_markdown(args.question, responses, cfg.channel_id)
            out = save_report(Path(args.output_dir), args.question, md)
            print(f"Saved report to {out}")
            return 0
    except OpenMausBotError as exc:
        print(f"OpenMausBot error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
