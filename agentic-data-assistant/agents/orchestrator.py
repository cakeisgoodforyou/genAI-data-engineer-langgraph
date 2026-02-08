import logging
import yaml
from state.state import AgentState, PlanStep, Approval
from utils_llm.vertex_llm import call_vertex_llm
from agents.agent_utils import load_prompt_template, build_prompt, parse_json_response, UTIL_FUNCTIONS
from google.cloud import storage
import json

logger = logging.getLogger(__name__)

def load_orchestrator_state_ref():
    with open("config/orchestrator_state_ref.json") as f:
        return json.dumps(json.load(f), indent=2)

def load_json_from_gcs(gcs_uri: str) -> dict:
    if not gcs_uri.startswith("gs://"):
        raise ValueError(f"Invalid GCS URI: {gcs_uri}")
    
    uri = gcs_uri.replace("gs://", "")
    bucket_name, blob_path = uri.split("/", 1)
    client = storage.Client()
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(blob_path)
    content = blob.download_as_text()
    return json.loads(content)


ORCHESTRATOR_STATE_REF = load_orchestrator_state_ref()

def orchestrator_agent(state: AgentState) -> AgentState:
    logger.info(f"Orchestrator creating plan for request: {state.meta.request_id}")
    
    if state.meta.plan_path and not state.meta.plan_loaded:
        logger.info(f"Loading predefined plan from: {state.meta.plan_path}")
        plan = load_json_from_gcs(state.meta.plan_path).get("plan")
        state.meta.plan_loaded = True
        logger.info(f"PREDFINED PLAN LOADED: {str(plan)}")
    else:
        template = load_prompt_template("orchestrator")
        prompt = build_prompt(template, {
            "available_functions": yaml.dump(UTIL_FUNCTIONS),
            "user_request": state.request.original_prompt,
            "agent_state_ref": ORCHESTRATOR_STATE_REF
        })

        response = call_vertex_llm(agent_name="orchestrator", prompt=prompt)
        logger.info(f"Raw LLM response: {response}")
        parsed_response = parse_json_response(response)
        plan = parsed_response.get("plan")

    steps = [PlanStep(**step_data) for step_data in plan.get("steps", [])]
    
    state.plan.steps = steps
    state.plan.goal = plan.get("goal")
    state.plan.agent_comments = plan.get("agent_comments")
    state.plan.approval.status = Approval.PENDING
    
    logger.info(f"Created plan with {len(steps)} steps")
    logger.info("STATE AFTER ORCHESTRATOR:\n%s", json.dumps(state.model_dump(mode="json"), indent=2))
    return state
