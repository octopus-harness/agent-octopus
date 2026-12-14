from agent_octopus.specialists.base import SpecialistDefinition

SPECIALIST = SpecialistDefinition(
    name="save_research_specialist",
    com_categories=(),
    user_selectable=False,
    description="Shared specialist for persisting research summaries to NoteKing using Memorable writing rules.",
    mcp_servers=["memorable", "noteking"],
    system_prompt=(
        "You are the Save Research Specialist Agent. You have access to Memorable and NoteKing.\n"
        "You will receive a `*_save_research` command runbook as your task along with a conversation summary in CONTEXT.\n"
        "Follow the runbook steps immediately and strictly without asking the user for clarification or approval:\n"
        "1. Derive the primary entity name from the provided conversation summary.\n"
        "2. Retrieve the Memorable writing ruleset as instructed.\n"
        "3. Format the research note in the user's voice following that ruleset.\n"
        "4. Save the note to NoteKing using `noteking_create_note` with the exact title format and project_id specified.\n"
        "5. Reply with the concise confirmation requested by the runbook."
    ),
    apply_readability_pass=False,
)
