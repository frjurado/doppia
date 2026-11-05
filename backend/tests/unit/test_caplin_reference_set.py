"""Unit tests: the Caplin reference annotation set stays valid against the graph.

The set (``backend/tests/fixtures/caplin-reference/``) names concept and property
ids. They are checked here against the seed YAML, so renaming or retiring one
fails a test instead of quietly emptying E2's comparison.
"""

from __future__ import annotations

import pathlib
import re
from typing import Any

import pytest
import yaml

_ROOT = pathlib.Path(__file__).resolve().parents[3]
_SET = _ROOT / "backend/tests/fixtures/caplin-reference/mozart-piano-sonatas.yaml"
_DOMAIN = _ROOT / "backend/seed/domains/cadences.yaml"

_ALLOWED_KEYS = {
    "movement",
    "bars",
    "concept",
    "alternatives",
    "properties",
    "open",
    "pages",
}


def _load(path: pathlib.Path) -> dict[str, Any]:
    """Parse a YAML file.

    Args:
        path: The file to read.

    Returns:
        The parsed document.
    """
    return yaml.safe_load(path.read_text(encoding="utf-8"))


_PASSAGES: list[dict[str, Any]] = _load(_SET)["passages"]
_DOMAIN_DOC = _load(_DOMAIN)
_CONCEPTS = {c["id"] for c in _DOMAIN_DOC["concepts"]}
_PROPERTIES = {s["id"] for s in _DOMAIN_DOC["property_schemas"]} | {
    v["id"] for s in _DOMAIN_DOC["property_schemas"] for v in s.get("values", [])
}


def _label(passage: dict[str, Any]) -> str:
    """Return a readable test id for a passage.

    Args:
        passage: One entry of the set.

    Returns:
        The movement and bars.
    """
    return f"{passage['movement']}:{passage['bars']}"


@pytest.mark.parametrize("passage", _PASSAGES, ids=_label)
def test_passage_is_well_formed(passage: dict[str, Any]) -> None:
    """Every entry has the documented shape, and only labels and references."""
    assert set(passage) <= _ALLOWED_KEYS
    assert re.fullmatch(r"k\d+/movement-\d+", passage["movement"])
    assert re.fullmatch(r"\d+(-\d+)?", passage["bars"])
    assert passage["pages"]


@pytest.mark.parametrize("passage", _PASSAGES, ids=_label)
def test_passage_ids_exist_in_the_graph(passage: dict[str, Any]) -> None:
    """Concept and property ids resolve; ``null`` means "no cadence"."""
    for concept in [passage["concept"], *passage.get("alternatives", [])]:
        assert concept is None or concept in _CONCEPTS
    for prop in passage.get("properties", []):
        assert prop in _PROPERTIES
