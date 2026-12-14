from agent_octopus.com_cli import run_com_list, run_com_get


def test_run_com_list():
    raw, cmds = run_com_list()
    assert len(cmds) >= 10
    assert any(c.name == "$$add_research" for c in cmds)
    assert any(c.name == "$$content_prompt" for c in cmds)
    assert any(c.name == "$$god_find" for c in cmds)

    # Check 1-based indexing
    assert cmds[0].index == 1
    assert cmds[1].index == 2

    # Check category parsing
    research_cmd = next(c for c in cmds if c.name == "$$add_research")
    assert research_cmd.category == "research"
    assert research_cmd.args == "<text>"
    assert "Research Project" in research_cmd.description

    mythology_cmd = next(c for c in cmds if c.name == "$$god_find")
    assert mythology_cmd.category == "mythology"
    assert mythology_cmd.args == "<name>"

    crm_cmd = next(c for c in cmds if c.name == "$$leads_get")
    assert crm_cmd.category == "crm"
    assert crm_cmd.args == "-"

    # General must be first if present, Help must be last
    if any(c.category == "general" for c in cmds):
        assert cmds[0].category == "general"
    assert cmds[-1].category == "help"


def test_run_com_get():
    content = run_com_get("add_research", args=["sample note"])
    assert "Usage: $$add_research" not in content
    assert "sample note" in content
    assert "tools.noteking" in content

    # Test with $$ prefix (no-arg command)
    content_with_dollar = run_com_get("$$content_prompt")
    assert "Usage: $$content_prompt" not in content_with_dollar
    assert content_with_dollar.strip() != ""

    # Missing required arg fails fast
    err = run_com_get("god_find")
    assert err.startswith("Error:")
    assert "Missing required argument" in err

    # --raw preserves header and placeholders
    raw_content = run_com_get("god_find", raw=True)
    assert "Usage: $$god_find" in raw_content
