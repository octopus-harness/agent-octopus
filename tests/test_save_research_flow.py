import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from rich.console import Console

from agent_octopus.cli import handle_save_research
from agent_octopus.config import Settings
from agent_octopus.models import HandoffResult, SessionContext
from agent_octopus.specialists import SPECIALISTS


@pytest.mark.asyncio
async def test_handle_save_research_empty_history_warns():
    session = SessionContext(settings=Settings(), console=Console(quiet=True))
    spec = SPECIALISTS["mythologist"]

    with patch("agent_octopus.cli.execute_specialist_handoff", new_callable=AsyncMock) as mock_handoff:
        await handle_save_research(session, spec, session.console)

    mock_handoff.assert_not_called()


@pytest.mark.asyncio
async def test_handle_save_research_two_step_handoff():
    session = SessionContext(
        settings=Settings(),
        console=Console(quiet=True),
        specialist_histories={"mythologist": ["msg1"]},
    )
    spec = SPECIALISTS["mythologist"]

    summary_res = HandoffResult(
        specialist="mythologist",
        summary="Summary",
        output="Zeus is the king of the Olympian gods.",
    )
    save_res = HandoffResult(
        specialist="save_research_specialist",
        command_name="god_save_research",
        summary="Saved",
        output="Saved note #42: God Research — Zeus",
    )

    with (
        patch("agent_octopus.cli.run_com_get", return_value="1. Derive entity...\n4. noteking_create_note...") as mock_com_get,
        patch(
            "agent_octopus.cli.execute_specialist_handoff",
            new_callable=AsyncMock,
            side_effect=[summary_res, save_res],
        ) as mock_handoff,
    ):
        await handle_save_research(session, spec, session.console)

    mock_com_get.assert_called_once_with("god_save_research", com_bin=session.settings.com_bin)
    assert mock_handoff.call_count == 2

    first_req = mock_handoff.call_args_list[0].args[1]
    assert first_req.specialist == "mythologist"
    assert first_req.skip_readability is True

    second_req = mock_handoff.call_args_list[1].args[1]
    assert second_req.specialist == "save_research_specialist"
    assert second_req.command_name == "god_save_research"
    assert second_req.context_summary == "Zeus is the king of the Olympian gods."
    assert "noteking_create_note" in second_req.task
