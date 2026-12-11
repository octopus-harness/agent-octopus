from types import SimpleNamespace
from unittest.mock import MagicMock

from prompt_toolkit.formatted_text import HTML
from prompt_toolkit.keys import Keys

from agent_octopus.plan_parser import PlanOption
from agent_octopus.tools import (
    RestartSessionSignal,
    make_plan_bottom_toolbar,
    make_plan_key_bindings,
    make_repl_bottom_toolbar,
    make_repl_key_bindings,
)


def test_repl_bottom_toolbar_contains_ctrl_u():
    toolbar = make_repl_bottom_toolbar()
    result = toolbar()
    assert isinstance(result, HTML)
    assert "Ctrl+U" in result.value
    assert "Switch specialist" in result.value


def test_plan_bottom_toolbar_contains_ctrl_u_when_active():
    options = [PlanOption(1, "Option 1", "tool1", "Do 1", "1. Option 1")]
    state = {"selected_index": 0, "dismissed": False}
    toolbar = make_plan_bottom_toolbar(options, state)
    result = toolbar()
    assert isinstance(result, HTML)
    assert "Recommended Plan" in result.value
    assert "Ctrl+U" in result.value


def test_plan_bottom_toolbar_shows_ctrl_u_when_dismissed():
    options = [PlanOption(1, "Option 1", "tool1", "Do 1", "1. Option 1")]
    state = {"selected_index": 0, "dismissed": True}
    toolbar = make_plan_bottom_toolbar(options, state)
    result = toolbar()
    assert isinstance(result, HTML)
    assert "Ctrl+U" in result.value


def test_repl_ctrl_u_key_binding_exits_with_restart_signal():
    kb = make_repl_key_bindings()
    bindings = kb.get_bindings_for_keys((Keys.ControlU,))
    assert len(bindings) == 1

    mock_app = MagicMock()
    event = SimpleNamespace(app=mock_app)
    bindings[0].handler(event)

    mock_app.exit.assert_called_once()
    exc = mock_app.exit.call_args.kwargs["exception"]
    assert isinstance(exc, RestartSessionSignal)


def test_plan_ctrl_u_key_binding_exits_with_restart_signal():
    options = [PlanOption(1, "Option 1", "tool1", "Do 1", "1. Option 1")]
    state = {"selected_index": 0, "dismissed": False}
    kb = make_plan_key_bindings(options, state)
    bindings = kb.get_bindings_for_keys((Keys.ControlU,))
    assert len(bindings) == 1

    mock_app = MagicMock()
    event = SimpleNamespace(app=mock_app)
    bindings[0].handler(event)

    mock_app.exit.assert_called_once()
    exc = mock_app.exit.call_args.kwargs["exception"]
    assert isinstance(exc, RestartSessionSignal)
