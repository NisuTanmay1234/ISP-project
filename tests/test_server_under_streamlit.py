"""Issue #61: Streamlit Cloud deployed with server.py as the main file crashed with OSError (port already in use)."""
from pathlib import Path

import pytest

pytest.importorskip("streamlit")  # server.py itself needs only pydantic; skip where Streamlit isn't installed
from streamlit.testing.v1 import AppTest  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def test_server_py_under_streamlit_shows_the_app_instead_of_binding_a_port():
    at = AppTest.from_file(str(ROOT / "server.py"), default_timeout=30).run()
    assert not at.exception, at.exception
    assert at.title, "expected the Streamlit app's first screen"


def test_server_py_is_not_treated_as_streamlit_from_the_command_line():
    import server
    assert server.running_in_streamlit() is False
