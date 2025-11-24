"""Content Repurposing Engine - Main Package"""

from .models import WorkflowState
from .workflow import create_workflow
from .config import PROMPT_TEMPLATES

__version__ = "1.0.0"

__all__ = [
    'WorkflowState',
    'create_workflow',
    'PROMPT_TEMPLATES',
]
