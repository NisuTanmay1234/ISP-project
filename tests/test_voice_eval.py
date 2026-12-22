"""Issue #90: the real-voice sentences are readable when heard perfectly, and the scorer counts misses."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import voice_eval  # noqa: E402


@pytest.mark.parametrize("s", voice_eval.sentences().values(), ids=lambda s: s["id"])
def test_every_sentence_is_understood_when_heard_perfectly(s):
    assert all(voice_eval.read(s, s["read_aloud"]).values()), voice_eval.read(s, s["read_aloud"])


def test_misses_are_counted():
    row = {"speaker": "a", "device": "Redmi", "place": "street", "engine": "Chrome"}
    got = voice_eval.score([{**row, "id": "v10", "heard": "twenty five thousand"}, {**row, "id": "v12", "heard": "one bag fifteen"}])
    assert got[("All", "all details")] == [1, 2] and got[("Device", "Redmi")] == [1, 2]
    assert "| All | all details | 1 of 2 | 50% |" in voice_eval.report([{**row, "id": "v10", "heard": "twenty five thousand"}, {**row, "id": "v12", "heard": ""}], "x")


def test_the_set_is_large_and_varied_enough():
    s = voice_eval.sentences().values()
    assert len(s) >= 30 and {x["lang"] for x in s} == {"en", "hi", "mixed"}
