"""Phase 4b part 3: what a concept's Part Studio draws around the robot (cortex.concept.drawn)."""
import re
from pathlib import Path

import numpy as np
from cortex.concept import drawn

FS = Path(__file__).parents[2] / "featurescript" / "concepts"


def _vectors(text: str) -> list[list[float]]:
    return [[float(v) for v in m.split(",")] for m in re.findall(r"vector\(([^)]*)\) \* inch", text)]


def test_a_peg_is_drawn_in_the_frame_of_the_robot_standing_for_it():
    # a robot 1 m in front of a peg (field +x), facing it (heading 0): the peg is 39.37 in ahead, entry downward
    peg = {"kind": "peg", "position": np.array([1.0, 0.0, 1.0]), "entry": np.array([0.0, 0.0, -1.0]),
           "length": 0.2, "radius": 0.02}
    a, b = _vectors(drawn.shape(peg, (0.0, 0.0, 0.0), 0.05))
    assert np.allclose(a, [39.37, 0, 39.37], atol=0.01)
    assert np.allclose(b, [39.37, 0, 31.496], atol=0.01)
    # turned to face -x (heading 180) from the other side, the same peg is still ahead
    a, _ = _vectors(drawn.shape(peg, (2.0, 0.0, 180.0), 0.05))
    assert np.allclose(a, [39.37, 0, 39.37], atol=0.01)


def test_a_point_is_a_ball_of_the_piece_seated_on_it():
    point = {"kind": "point", "position": np.array([1.0, 0.0, 0.0]), "entry": np.array([0.0, 0.0, -1.0])}
    text = drawn.shape(point, (0.0, 0.0, 0.0), 0.0572)
    (p,) = _vectors(text)
    assert np.allclose(p, [39.37, 0, 2.252], atol=0.01)
    assert '"r" : 2.252' in text


def test_the_block_is_replaced_in_place_and_put_before_the_feature_once():
    src = "FeatureScript 1;\nconst X = 1;\n\nannotation { \"Feature Type Name\" : \"x\" }\nexport const f = 1;\n"
    row = {"columns": [], "cells": {}, "main_piece": "coral"}
    block = drawn.table(row, {}, {"coral": 0.05715}, {"coral": (1.0, 1.0, 1.0)}, {"coral": 0.3016})
    once = drawn.splice(src, block)
    assert once.index(drawn.BEGIN) < once.index("annotation")
    assert drawn.splice(once, block) == once
    assert '"coral" : { "r" : 2.250 * inch, "len" : 11.874 * inch, "rgb" : [1, 1, 1] }' in once


def test_every_reef_concept_draws_its_targets_and_passes_them_in():
    for name in REEF:
        text = (FS / f"{name}.fs").read_text(encoding="utf-8")
        assert text.count(drawn.BEGIN) == 1 and text.count(drawn.END) == 1, name
        assert '"drawn" : DRAWN' in text, name
        assert '"l4" : [' in text and '"kind" : "peg"' in text, name
        assert re.search(r'ALL : "all"', text), name
        # the library's Archetypes studio, imported at a library version (C0.5 or later), not the phase 4 copies
        assert 'export import(path : "8fa6f01de0a747cbdbdb4ad9/' in text and '/2e201f2b15e0fabe47e264e4"' in text, name


def test_the_pieces_colours_come_from_the_pack():
    assert drawn.colours("reefscape_2025")["coral"] == (0.95, 0.95, 0.92)
