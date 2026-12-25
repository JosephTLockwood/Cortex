"""A game's size limits come from its own pack, never from another game's."""
import pytest
from cortex.concept import pack

IN = 0.0254


def test_charged_ups_size_limits_are_read_from_its_pack():
    found = {e.where: e for e in pack.entries("chargedup_2023")[0]}
    want = {"starting_height_max": 54, "extension_max": 48, "height_max": 78}
    for key, inches in want.items():
        assert found[f"rules.yaml:rules.{key}"].si / IN == pytest.approx(inches)
