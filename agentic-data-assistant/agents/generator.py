import logging
import yaml
import json
from state.state import AgentState, CodeProposal, StepType, CallFunction
from utils_llm.vertex_llm import call_vertex_llm
from agents.agent_utils import load_prompt_template, build_prompt, parse_json_response, UTIL_FUNCTIONS

logger = logging.getLogger(__name__)

def load_generator_state_ref():
    with open("config/generator_state_ref.json") as f:
        return json.dumps(json.load(f), indent=2)

GENERATOR_STATE_REF = load_generator_state_ref()

def generator_agent(state: AgentState) -> AgentState:
    logger.info(f"Generator filling code for all EXECUTE steps")
    
    template = load_prompt_template("generator")
    
    prompt = build_prompt(template, {
        "available_functions": yaml.dump(UTIL_FUNCTIONS),
        "plan": state.plan.model_dump_json(),
        "user_request": state.request.original_prompt,
        "agent_state_ref": GENERATOR_STATE_REF
    })
    
    response = call_vertex_llm(agent_name="generator", prompt=prompt)
    logger.info(f"Raw LLM response: {response}")
    
    parsed_response = parse_json_response(response)
    plan = parsed_response.get("plan")

    for step_data in plan.get("steps", []):
        step_id = step_data.get("step_id")
        step = next((s for s in state.plan.steps if s.step_id == step_id), None)
        
        if step and step.step_type == StepType.EXECUTE and step_data.get("call_function"):
            step.call_function = CallFunction(step_data["call_function"])
        if step and step.step_type == StepType.EXECUTE and step_data.get("call_function_args"):
            step.call_function_args = step_data["call_function_args"]   
        if step and step.step_type == StepType.EXECUTE and step_data.get("code"):
            step.code = CodeProposal(**step_data["code"])
    
    logger.info(f"updated plan including generated code: {str(plan)}")
    logger.info(f"Generator completed code generation")
    return state
