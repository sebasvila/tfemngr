"""Unit tests for computed compact person names."""

from __future__ import annotations

import pytest

from backend.modules.people.names import short_person_name


@pytest.mark.parametrize(
    ("first_name", "last_name", "display_name", "expected"),
    [
        ("Pere", "Garriga", "Pere Garriga", "P. Garriga"),
        ("José Miguel", "Giménez", "José Miguel Giménez", "JM. Giménez"),
        ("Marta", "Puig Soler", "Marta Puig Soler", "M. Puig Soler"),
        ("María del Carmen", "Ruiz", "María del Carmen Ruiz", "MC. Ruiz"),
        ("Jean-Pierre", "Dupont", "Jean-Pierre Dupont", "J. Dupont"),
        ("J. R. R.", "Tolkien", "J. R. R. Tolkien", "JRR. Tolkien"),
        ("Ángela", "Núñez", "Ángela Núñez", "Á. Núñez"),
        ("Cher", "", "Cher", "Cher"),
        ("", "", "", "—"),
    ],
)
def test_short_person_name(
    first_name: str,
    last_name: str,
    display_name: str,
    expected: str,
) -> None:
    assert short_person_name(first_name, last_name, display_name) == expected


def test_short_person_name_keeps_capitalized_connector_as_name() -> None:
    assert short_person_name("José De Miguel", "García", "José De Miguel García") == ("JDM. García")
