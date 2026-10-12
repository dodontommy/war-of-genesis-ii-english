import pytest

from wogctl import paths

BASE = paths.BUILDS / "base.zip"


def game_ready() -> bool:
    return BASE.exists() and paths.CORE_DLL.exists()


@pytest.fixture(scope="session")
def profile():
    from wogctl.profile import load_profile
    return load_profile(paths.PROFILE)


@pytest.fixture(scope="session")
def core(profile):
    """The one Core this test process may create (the DLL holds global state)."""
    if not game_ready():
        pytest.skip("game/ not set up: run wogctl setup")
    from wogctl.libretro import Core
    c = Core(paths.CORE_DLL, paths.SYSTEM, paths.SAVES / "test", profile.core_options,
             log_path=paths.GAME / "test-core.log")
    yield c
    c.unload()
