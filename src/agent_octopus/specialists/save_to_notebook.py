from agent_octopus.specialists.base import SpecialistDefinition

SPECIALIST = SpecialistDefinition(
    name="save_to_notebook_specialist",
    com_categories=(),
    user_selectable=False,
    description="Shared specialist for persisting research summaries to a Jupyter notebook.",
    mcp_servers=["memorable", "jupyter"],
    system_prompt=(
        "You are the Save to Notebook Specialist Agent. You have access to Memorable and the Jupyter MCP server.\n"
        "You will receive a `*_save_to_notebook` command runbook as your task along with a conversation summary in CONTEXT.\n"
        "Follow the runbook steps immediately and strictly without asking the user for clarification or approval:\n"
        "1. Derive the primary entity name and key findings from the provided conversation summary.\n"
        "2. Use the Jupyter MCP tools to create or update the target notebook as instructed by the runbook.\n"
        "3. Reply with the concise confirmation requested by the runbook."
    ),
)
