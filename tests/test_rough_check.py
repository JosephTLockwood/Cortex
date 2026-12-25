"""docs/rough_check.md says the sizes of real parts: the same ones the kit has."""

from pathlib import Path

from cortex.concept import kit
from cortex.concept import shaper_trial as stock

PAGE = (Path(__file__).resolve().parents[1] / "docs" / "rough_check.md").read_text(encoding="utf-8")


def test_the_page_has_the_kits_sizes():
    for name, m in (("Kraken X44", kit.X44), ("Kraken X60", stock.X60)):
        assert (
            f"| {name} | {m['d']:.2f} across, {m['over_bump']:.2f} over its bump, "
            f"{m['long']:.2f} long, shaft {m['shaft'][1]:.2f} more |"
        ) in PAGE
    px = stock.PX
    assert (
        f"{px['size'][0]} x {px['size'][1]}, {px['base']} long and "
        f"{px['stage']} more for each stage"
        in PAGE
    )
