from __future__ import annotations

from gpuforge.memory.meminfo import recommendations


def test_recommendations_healthy():
    notes = recommendations(
        {
            "ram_used_percent": 40,
            "swap_used_percent": 1,
            "zram": [{"name": "zram0"}],
            "pressure": {"some": {"avg10": 0.5}},
        }
    )
    assert any("healthy" in note for note in notes)


def test_recommendations_high_pressure():
    notes = recommendations(
        {
            "ram_used_percent": 95,
            "swap_used_percent": 10,
            "zram": [{"name": "zram0"}],
            "pressure": {"some": {"avg10": 25.0}},
        }
    )
    assert any("90%" in note for note in notes)
    assert any("pressure" in note.lower() for note in notes)


def test_recommendations_missing_zram():
    notes = recommendations(
        {"ram_used_percent": 50, "swap_used_percent": 0, "zram": [], "pressure": {}}
    )
    assert any("zram" in note.lower() for note in notes)
