import sys
from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest

from core import platform
from core.shortcuts import ESCAPE, GRAVE, HoldShortcut


def key(code, action="down"):
    return SimpleNamespace(scan_code=code, event_type=action)


@pytest.fixture
def shortcuts(mocker):
    game = mocker.patch("core.shortcuts.foreground_game", return_value=4321)
    ui = Mock()
    binding = HoldShortcut((GRAVE,), "Game.exe", ui.show, ui.select, ui.hide)
    return binding, ui, game


def test_hold_select_many_then_release(shortcuts):
    hook, ui, game = shortcuts
    assert hook(key(GRAVE)) is False
    assert hook(key(GRAVE)) is False
    for code in (2, 3, 4, 5, 2):
        assert hook(key(code)) is False
        assert hook(key(code)) is False  # OS auto-repeat
        assert hook(key(code, "up")) is False
    ui.hide.assert_not_called()
    assert hook(key(GRAVE, "up")) is False
    assert ui.mock_calls == [
        call.show(4321), call.select(0), call.select(1), call.select(2),
        call.select(3), call.select(0), call.hide(),
    ]
    game.assert_called_once_with("Game.exe")
    assert hook(key(2)) is True
    assert hook(key(2, "up")) is True
    assert hook(key(0x11)) is True  # W
    assert ui.select.call_count == 5


def test_numeric_key_held_before_or_after_trigger(shortcuts):
    hook, ui, _ = shortcuts
    assert hook(key(2))
    hook(key(GRAVE))
    assert hook(key(2))
    assert hook(key(2, "up"))
    assert not hook(key(3))
    hook(key(GRAVE, "up"))
    assert not hook(key(3, "up"))
    assert hook(key(3))
    ui.select.assert_called_once_with(1)


def test_escape_cancels_until_next_hold(shortcuts):
    hook, ui, _ = shortcuts
    hook(key(GRAVE))
    assert not hook(key(ESCAPE))
    hook(key(GRAVE))
    assert hook(key(3))
    hook(key(GRAVE, "up"))
    assert ui.mock_calls == [call.show(4321), call.hide()]
    hook(key(GRAVE))
    assert ui.show.call_count == 2


def test_preview_does_not_swallow_keys_or_send(shortcuts):
    hook, ui, game = shortcuts
    game.return_value = None
    assert hook(key(GRAVE))
    assert hook(key(2))
    assert hook(key(2, "up"))
    assert hook(key(GRAVE, "up"))
    assert ui.mock_calls == [call.show(None), call.hide()]


def test_unicode_send_does_not_release_trigger(mocker):
    keys = Mock()
    mocker.patch.dict(sys.modules, keyboard=SimpleNamespace(_winkeyboard=keys))
    mocker.patch("core.platform.foreground_window", return_value=4321)
    mocker.patch("core.platform.time.sleep")
    platform.send_text("中1~", 4321)
    assert keys.mock_calls == [
        call.press(28), call.release(28), call.type_unicode("中"), call.type_unicode("1"),
        call.type_unicode("~"), call.press(28), call.release(28),
    ]


def test_stop_typing_if_focus_changes(mocker):
    keys = Mock()
    mocker.patch.dict(sys.modules, keyboard=SimpleNamespace(_winkeyboard=keys))
    mocker.patch("core.platform.foreground_window", side_effect=[4321, 999])
    mocker.patch("core.platform.time.sleep")
    platform.send_text("hello", 4321)
    assert keys.mock_calls == [call.press(28), call.release(28)]
