"""A minimized desktop window must not poison the next startup's saved position."""
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from accountbook.config import ConfigStore, WindowState
from accountbook.shell.window import WebViewShell


@pytest.mark.parametrize("x,y", [(-32000, -32000), (-32000, 100), (100, -32000)])
def test_legacy_minimized_position_is_centered_without_resetting_preferences(tmp_path, x, y):
    path = tmp_path / "config.json"
    raw = {"theme": "dark", "backup_enabled": False, "custom": {"keep": True},
        "window": {"width": 1100, "height": 700, "x": x, "y": y}}
    path.write_text(json.dumps(raw), encoding="utf-8")
    store = ConfigStore(path)
    prefs = store.snapshot()
    assert prefs.window == WindowState(width=1100, height=700)
    assert prefs.theme == "dark" and prefs.backup_enabled is False
    assert prefs.model_extra["custom"] == {"keep": True}
    assert json.loads(path.read_text(encoding="utf-8")) == raw  # Loading does not rewrite the file.


def test_minimized_save_retains_last_usable_geometry(tmp_path):
    store = ConfigStore(tmp_path / "config.json")
    store.set_window_state(width=1100, height=700, x=120, y=80)
    before = store.snapshot().window
    store.set_window_state(width=160, height=28, x=-32000, y=-32000, maximized=False)
    assert store.snapshot().window == before
    assert ConfigStore(tmp_path / "config.json").snapshot().window == before


def test_left_hand_monitor_coordinates_remain_valid(tmp_path):
    store = ConfigStore(tmp_path / "config.json")
    store.set_window_state(width=1100, height=700, x=-1800, y=-100)
    assert ConfigStore(tmp_path / "config.json").snapshot().window.x == -1800
    assert store.snapshot().window.y == -100


def test_close_while_minimized_does_not_save_even_scaled_placeholder():
    shell = WebViewShell(SimpleNamespace(config=Mock()), SimpleNamespace(), "http://localhost")
    shell._window = SimpleNamespace(width=160, height=28, x=-21333, y=-21333)
    shell._on_minimized()
    shell._on_closing()
    shell.ctx.config.set_window_state.assert_not_called()
    shell._on_restored()
    shell._window = SimpleNamespace(width=1100, height=700, x=100, y=80, maximized=False)
    shell._on_closing()
    shell.ctx.config.set_window_state.assert_called_once_with(width=1100, height=700, x=100, y=80, maximized=False)
