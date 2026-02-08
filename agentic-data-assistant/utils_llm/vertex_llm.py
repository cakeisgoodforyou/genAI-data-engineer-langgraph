import yaml
from pathlib import Path
from typing import Optional
import vertexai
from vertexai.generative_models import GenerativeModel

# ---------------------------------------
# Load YAML config ONCE
# ---------------------------------------

CONFIG_PATH = Path("config/agent_llm_config.yaml")

with open(CONFIG_PATH, "r") as f:
    _LLM_CONFIG = yaml.safe_load(f)

_DEFAULTS = _LLM_CONFIG.get("default", {})
_AGENTS = _LLM_CONFIG.get("agents", {})

def call_vertex_llm(
    *,
    agent_name: str,
    prompt: str,
) -> str:
    
    agent_cfg = _AGENTS.get(agent_name)
    if not agent_cfg:
        raise ValueError(f"No LLM config found for agent '{agent_name}'")

    model_name = agent_cfg.get("model")
    if not model_name or model_name == "none":
        raise ValueError(f"Agent '{agent_name}' is not allowed to call LLMs")

    # Init Vertex (idempotent)
    vertexai.init(
        project=_DEFAULTS["project_id"],
        location=_DEFAULTS["location"],
    )

    model = GenerativeModel(model_name)
    response = model.generate_content(
        prompt,
        generation_config={
            "max_output_tokens": _DEFAULTS.get("max_output_tokens", 20000),
            "temperature": _DEFAULTS.get("temperature", 0.2),
        },
    )
    return response.text.strip()