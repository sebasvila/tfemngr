"""Computed display names for compact table views."""

from __future__ import annotations

# Lowercase connectors do not contribute an initial. The list covers the
# Catalan, Spanish, and common Western European particles used in the school's
# names. Matching is case-sensitive: a capitalized word is treated as a name.
_CONNECTORS = frozenset(
    {
        "da",
        "das",
        "de",
        "del",
        "dels",
        "den",
        "der",
        "di",
        "dos",
        "du",
        "el",
        "els",
        "i",
        "la",
        "las",
        "los",
        "van",
        "von",
        "y",
    }
)


def short_person_name(
    first_name: str | None,
    last_name: str | None,
    display_name: str | None = None,
) -> str:
    """Return ``P. Surname`` or ``JM. Surname`` for a person.

    The surname is always preserved in full, so compound surnames remain
    unambiguous. Given names split on whitespace; lowercase connector words are
    skipped. If the structured fields cannot produce a usable short name, the
    full display name is returned.
    """

    first = " ".join((first_name or "").split())
    last = " ".join((last_name or "").split())
    fallback = " ".join((display_name or "").split()) or last or first or "—"

    initials: list[str] = []
    for token in first.split():
        if token.islower() and token.casefold() in _CONNECTORS:
            continue
        for character in token:
            if character.isalpha():
                initials.append(character.upper())
                break

    if not initials or not last:
        return fallback
    return f"{''.join(initials)}. {last}"
