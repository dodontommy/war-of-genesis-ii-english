import numpy as np
import pytest

from tests.conftest import BASE
from tests.support import make_patched_build, play_to_dialogue
from wogctl import boot

pytestmark = pytest.mark.game

TEXT = (slice(125, 150), slice(20, 300))  # first text line of the battle dialogue box


def test_state_from_base_shows_patched_text_in_patched_build(core, profile, tmp_path):
    patched = tmp_path / "patched.zip"
    assert make_patched_build(BASE, patched) > 4000

    boot.boot(core, BASE, profile)
    title = core.serialize()
    base_text = play_to_dialogue(core)[TEXT].copy()

    boot.boot(core, BASE, profile)  # states load only once the program runs, as in Rig.load_build
    core.unserialize(title)
    assert np.array_equal(play_to_dialogue(core)[TEXT], base_text), "the flow itself is not deterministic"

    boot.boot(core, patched, profile)
    core.unserialize(title)
    patched_text = play_to_dialogue(core)[TEXT]
    assert not np.array_equal(patched_text, base_text), "patched build still shows the base build's text"
