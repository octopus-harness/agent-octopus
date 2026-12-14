from agent_octopus.models import SpecialistName
from .base import (
    SpecialistDefinition,
    apply_readability_pass,
    clean_readability_output,
    execute_specialist_handoff,
    render_specialist_system_prompt,
    load_mcp_config,
)
from .astronomer import SPECIALIST as astronomer_specialist
from .biologist import SPECIALIST as biologist_specialist
from .chemist import SPECIALIST as chemist_specialist
from .mythologist import SPECIALIST as mythologist_specialist
from .physicist import SPECIALIST as physicist_specialist
from .readability import SPECIALIST as readability_specialist
from .save_research import SPECIALIST as save_research_specialist
from .statesman import SPECIALIST as statesman_specialist

SPECIALISTS: dict[SpecialistName, SpecialistDefinition] = {
    "readability": readability_specialist,
    "save_research_specialist": save_research_specialist,
    "mythologist": mythologist_specialist,
    "astronomer": astronomer_specialist,
    "biologist": biologist_specialist,
    "chemist": chemist_specialist,
    "physicist": physicist_specialist,
    "statesman": statesman_specialist,
}

READABILITY_ENHANCED_SPECIALISTS: set[SpecialistName] = {
    name for name, spec in SPECIALISTS.items() if spec.apply_readability_pass
}

__all__ = [
    "SpecialistDefinition",
    "SPECIALISTS",
    "READABILITY_ENHANCED_SPECIALISTS",
    "apply_readability_pass",
    "clean_readability_output",
    "execute_specialist_handoff",
    "render_specialist_system_prompt",
    "load_mcp_config",
]
