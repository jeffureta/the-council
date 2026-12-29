"""Group-call mention expansion for The Council."""

from __future__ import annotations

import re


def expand_group_mentions(
    text: str,
    groups: dict[str, list[str]],
) -> tuple[str, bool]:
    """Expand collective group triggers (e.g. 'Council' or '@Council') into @member mentions.

    Triggers:
    - `@<alias>` anywhere in the text (not preceded by a word character, so emails are ignored).
    - Bare `<alias>` at the start of the text, followed by whitespace, end-of-string, or punctuation.

    Returns `(expanded_text, was_expanded)`.
    """
    if not text or not groups:
        return text, False

    expanded = False
    result = text

    for alias, members in groups.items():
        clean_alias = alias.strip()
        if not clean_alias or not members:
            continue

        replacement = " ".join(f"@{m.strip()}" for m in members if m.strip())
        if not replacement:
            continue

        escaped = re.escape(clean_alias)

        # Trigger 1: @<alias> anywhere (not preceded by a word char or dot, not followed by a word char or dot).
        at_pattern = re.compile(rf"(?<![\w.])@{escaped}(?![\w.])", re.IGNORECASE)
        new_result, count_at = at_pattern.subn(replacement, result)
        if count_at:
            result = new_result
            expanded = True

        # Trigger 2: bare <alias> at start of message followed by whitespace, punctuation, or end.
        leading_pattern = re.compile(
            rf"^(\s*){escaped}(?=$|[\s,:;\-—!?])",
            re.IGNORECASE,
        )
        new_result, count_lead = leading_pattern.subn(rf"\1{replacement}", result)
        if count_lead:
            result = new_result
            expanded = True

    return result, expanded
