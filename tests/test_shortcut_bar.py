from types import SimpleNamespace
from unittest.mock import MagicMock

from prompt_toolkit.formatted_text import HTML
from prompt_toolkit.keys import Keys

from agent_octopus.plan_parser import PlanOption
from agent_octopus.tools import (
    ExitAppSignal,
    RestartSessionSignal,
    SaveResearchSignal,
    make_exit_bottom_toolbar,
    make_global_key_bindings,
    make_options_bottom_toolbar,
    make_options_key_bindings,
    make_plan_bottom_toolbar,
    make_plan_key_bindings,
    make_repl_bottom_toolbar,
    make_repl_key_bindings,
)


def test_repl_bottom_toolbar_contains_ctrl_u():
    toolbar = make_repl_bottom_toolbar()
    result = toolbar()
    assert isinstance(result, HTML)
    assert "Ctrl+S" in result.value
    assert "Save" in result.value
    assert "Ctrl+U" in result.value
    assert "Switch specialist" in result.value


def test_plan_bottom_toolbar_contains_ctrl_u_when_active():
    options = [PlanOption(1, "Option 1", "tool1", "Do 1", "1. Option 1")]
    state = {"selected_index": 0, "dismissed": False}
    toolbar = make_plan_bottom_toolbar(options, state)
    result = toolbar()
    assert isinstance(result, HTML)
    assert "Recommended Plan" in result.value
    assert "Ctrl+S" in result.value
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


def test_ctrl_s_key_binding_exits_with_save_research_signal():
    for kb in [
        make_repl_key_bindings(),
        make_plan_key_bindings(
            [PlanOption(1, "Option 1", "tool1", "Do 1", "1. Option 1")],
            {"selected_index": 0, "dismissed": False},
        ),
    ]:
        bindings = kb.get_bindings_for_keys((Keys.ControlS,))
        assert len(bindings) == 1
        mock_app = MagicMock()
        bindings[0].handler(SimpleNamespace(app=mock_app))
        mock_app.exit.assert_called_once()
        assert isinstance(mock_app.exit.call_args.kwargs["exception"], SaveResearchSignal)


def test_global_ctrl_q_key_binding_exits_with_exit_signal():
    for kb in [
        make_global_key_bindings(),
        make_repl_key_bindings(),
        make_plan_key_bindings(
            [PlanOption(1, "Option 1", "tool1", "Do 1", "1. Option 1")],
            {"selected_index": 0, "dismissed": False},
        ),
        make_options_key_bindings(["Choice A"], {"selected_index": 0, "dismissed": False}),
    ]:
        bindings = kb.get_bindings_for_keys((Keys.ControlQ,))
        assert len(bindings) == 1
        mock_app = MagicMock()
        bindings[0].handler(SimpleNamespace(app=mock_app))
        mock_app.exit.assert_called_once()
        assert isinstance(mock_app.exit.call_args.kwargs["exception"], ExitAppSignal)


def test_all_toolbars_contain_ctrl_q():
    assert "Ctrl+Q" in make_exit_bottom_toolbar()().value
    assert "Ctrl+Q" in make_repl_bottom_toolbar()().value
    assert "Ctrl+Q" in make_options_bottom_toolbar(["Choice A"], {"selected_index": 0, "dismissed": False})().value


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


def test_ctrl_s_key_binding_exits_with_save_research_signal():
    for kb in [
        make_repl_key_bindings(),
        make_plan_key_bindings(
            [PlanOption(1, "Option 1", "tool1", "Do 1", "1. Option 1")],
            {"selected_index": 0, "dismissed": False},
        ),
    ]:
        bindings = kb.get_bindings_for_keys((Keys.ControlS,))
        assert len(bindings) == 1
        mock_app = MagicMock()
        bindings[0].handler(SimpleNamespace(app=mock_app))
        mock_app.exit.assert_called_once()
        assert isinstance(mock_app.exit.call_args.kwargs["exception"], SaveResearchSignal)


def test_global_ctrl_q_key_binding_exits_with_exit_signal():
    for kb in [
        make_global_key_bindings(),
        make_repl_key_bindings(),
        make_plan_key_bindings(
            [PlanOption(1, "Option 1", "tool1", "Do 1", "1. Option 1")],
            {"selected_index": 0, "dismissed": False},
        ),
        make_options_key_bindings(["Choice A"], {"selected_index": 0, "dismissed": False}),
    ]:
        bindings = kb.get_bindings_for_keys((Keys.ControlQ,))
        assert len(bindings) == 1
        mock_app = MagicMock()
        bindings[0].handler(SimpleNamespace(app=mock_app))
        mock_app.exit.assert_called_once()
        assert isinstance(mock_app.exit.call_args.kwargs["exception"], ExitAppSignal)


def test_all_toolbars_contain_ctrl_q():
    assert "Ctrl+Q" in make_exit_bottom_toolbar()().value
    assert "Ctrl+Q" in make_repl_bottom_toolbar()().value
    assert "Ctrl+Q" in make_options_bottom_toolbar(["Choice A"], {"selected_index": 0, "dismissed": False})().value
