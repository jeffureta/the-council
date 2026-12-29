from the_council.mentions import expand_group_mentions

GROUPS = {"council": ["G", "O", "Claude"]}


def test_bare_leading_council_expands() -> None:
    text, expanded = expand_group_mentions("Council, compare SQLite vs DuckDB", GROUPS)
    assert expanded is True
    assert text == "@G @O @Claude, compare SQLite vs DuckDB"


def test_bare_leading_council_case_insensitive_with_colon() -> None:
    text, expanded = expand_group_mentions("council: summarize this", GROUPS)
    assert expanded is True
    assert text == "@G @O @Claude: summarize this"


def test_at_council_anywhere_expands() -> None:
    text, expanded = expand_group_mentions("Hey @Council what do you think?", GROUPS)
    assert expanded is True
    assert text == "Hey @G @O @Claude what do you think?"


def test_bare_council_mid_sentence_does_not_expand() -> None:
    original = "What did The Council decide yesterday?"
    text, expanded = expand_group_mentions(original, GROUPS)
    assert expanded is False
    assert text == original


def test_email_like_at_council_does_not_expand() -> None:
    original = "Email user@council.com for details"
    text, expanded = expand_group_mentions(original, GROUPS)
    assert expanded is False
    assert text == original


def test_empty_groups_is_noop() -> None:
    text, expanded = expand_group_mentions("@Council hello", {})
    assert expanded is False
    assert text == "@Council hello"
