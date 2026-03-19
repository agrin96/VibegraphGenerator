'''Module is responsible for generating a comprehensive high level plan for a user 
request. The Project plan should encapsualte only the most important requirements. The
dos and donts.'''
from .models import ProjectPlan
from .project_planner import generate_project_plan

__all__ = [
    'ProjectPlan',
    'generate_project_plan',
]
