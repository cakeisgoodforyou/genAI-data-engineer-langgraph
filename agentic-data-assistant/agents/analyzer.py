import logging
import json
from state.state import AgentState, AnalysisSummary
from utils_llm.vertex_llm import call_vertex_llm
from agents.agent_utils import (
    load_prompt_template,
    build_prompt,
    parse_json_response
)
import json

logger = logging.getLogger(__name__)

def load_analyzer_state_ref():
    with open("config/analyzer_state_ref.json") as f:
        return json.dumps(json.load(f), indent=2)

ANALYZER_STATE_REF = load_analyzer_state_ref()


def analyzer_agent(state: AgentState) -> AgentState:
    logger.info(f"Analyzer analyzing results for current step")
    step = next(s for s in state.plan.steps if not s.completed and not s.failed)
    logger.info(f"STEP_ID = {step.step_id}")
    execution = next((e for e in state.execution.executions if e.step_id == step.execution_outputs_step_id), None)
    if execution:
        outputs = execution.output_content
        logger.info(f"EXECUTION OUTPUTS = {outputs}")
    else:
        outputs = []
        logger.info(f"No execution found for step {step.step_id}")
    template = load_prompt_template("analyzer")
    prompt = build_prompt(template, {
        "step_description": step.description,
        "outputs": outputs,
        "context": state.request.original_prompt,
        "agent_state_ref": ANALYZER_STATE_REF
    })
    
    response = call_vertex_llm(agent_name="analyzer", prompt=prompt)
    logger.info(f"Raw LLM response: {response}")
    analysis_data = parse_json_response(response)
    state.results.analysis = AnalysisSummary(**analysis_data)
    step.completed = True
    logger.info(f"Analysis complete for step {step.step_id}")
    return state