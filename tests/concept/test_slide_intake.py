"""The intake on sloped rails: its sums by hand, then the rough robot drawn and checked."""
import math

import pytest
from cortex.concept import launch, pack, side_view

IDEAS = sorted(pack.GAMES.glob("*/slide.yaml"))


@pytest.fixture(scope="module")
def idea():
    return side_view.load(IDEAS[0], IDEAS[0].parent.name)


def test_the_roller_clears_the_bumper_all_the_way(idea):
    v = side_view.sizes(idea)
    way = math.radians(v["slope"])
    nearest = min(math.dist((v["r1_x"] - t * math.cos(way), v["r1_z"] + t * math.sin(way)),
                            (v["bumper_out"], v["bumper_top"])) for t in (i / 100 for i in range(1400)))
    assert nearest - v["roller_od"] / 2 == pytest.approx(v["over"], abs=0.001) and v["over"] > 0.125


@pytest.mark.skipif(launch.solidcraft() is None, reason="SolidCraft is not installed")
def test_it_is_drawn_and_nothing_overlaps(idea, tmp_path):
    design = tmp_path / "slide.sc"
    assert max(spot.miss for spot in side_view.build(design, idea)) < 0.01
    assert not any(side_view.overlaps(design).values())
