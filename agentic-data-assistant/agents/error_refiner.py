import logging
import json
from state.state import AgentState, ErrorRefinement
from utils_llm.vertex_llm import call_vertex_llm
from agents.agent_utils import (
    load_prompt_template,
    build_prompt,
    parse_json_response
)

logger = logging.getLogger(__name__)

def load_error_refiner_state_ref():
    with open("config/error_refiner_state_ref.json") as f:
        return json.dumps(json.load(f), indent=2)

ERROR_REFINER_STATE_REF = load_error_refiner_state_ref()

def error_refiner_agent(state: AgentState) -> AgentState:
    
    logger.info(f"Error refiner analyzing failed step")
    step = next(s for s in state.plan.steps if s.failed)
    template = load_prompt_template("error_refiner")
    prompt = build_prompt(template, {
        "step_description": step.description,
        "error_message": step.error,
        "code": step.code.content if step.code else "N/A",
        "agent_state_ref": ERROR_REFINER_STATE_REF
    })
    
    response = call_vertex_llm(agent_name="error_refiner", prompt=prompt)
    logger.info(f"Raw LLM response: {response}")
    refinements = parse_json_response(response)
    state.plan.error_refinement = ErrorRefinement(
        description = refinements.get("description", None),
        evidence = refinements.get("evidence", None),
        resolutions = refinements.get("resolutions", None)
    )
    step.completed = True
    logger.info(f"Error analysis complete for step {step.step_id}")
    return state