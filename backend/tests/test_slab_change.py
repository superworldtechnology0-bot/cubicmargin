import json
from decimal import Decimal
from pathlib import Path

import pytest

from apps.engine.slab_change import Change, compare

DOCK = {"area": "7,840.80", "before": "6", "after": "8", "waste": "0"}


def test_public_revision_matches_landing_fixture(client):
    client.post("/logout")
    response = client.post("/tools/slab-change", json=DOCK)
    assert response.status_code == 200
    data = response.json()
    assert data["original"] == "145.20"
    assert data["revised"] == "193.60"
    assert data["delta"] == data["gross"] == "+48.40"
    assert data == json.loads(Path("apps/web/lib/dock.json").read_text())["result"]


@pytest.mark.parametrize(
    "key,value",
    [
        ("area", "-1"),
        ("area", "0"),
        ("area", "1,2"),
        ("area", "60 m2"),
        ("before", "0"),
        ("after", "18cm"),
        ("before", "25 mm"),
        ("before", "3/0"),
        ("after", "4.5 1/2"),
        ("waste", "101"),
        ("waste", "-1"),
        ("area", 123),
        ("project", "bad"),
    ],
)
def test_invalid_slab(client, key, value):
    assert (
        client.post("/tools/slab-change", json=DOCK | {key: value}).status_code == 422
    )


def test_fractional_slab_and_reduction():
    data = compare(Change(area="324", before="8 1/2", after="6", waste="5"))
    assert data["delta"] == "-2.50" and data["gross"] == "-2.63"
    assert data["revised_gross"] == "6.30"
    assert Decimal(data["before_inches"]) == Decimal("8.5")


def test_unrounded_difference_and_warning():
    data = compare(Change(area="324", before="3", after="3"))
    assert data["warning"] and data["delta"] == "0.00"
    data = compare(Change(area="10", before="6", after="8"))
    assert data["delta"] == "+0.06"
