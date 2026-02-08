import logging
from typing import Callable, Union, Dict
from state.state import AgentState

logger = logging.getLogger(__name__)

def create_node_wrapper(func: Callable) -> Callable:
    """
    Create a wrapper for workflow nodes that handles:
    - State conversion between dict and AgentState
    - Logging of node execution
    - Error handling
    Args:
        func: The agent function to wrap
    Returns:
        Wrapped function that handles state management
    """
    def wrapper(state: Union[Dict, AgentState]) -> Union[Dict, AgentState]:
        try:
            # Convert dict to AgentState if needed
            if isinstance(state, dict):
                state = AgentState(**state)
            logger.info(f"Running {func.__name__}")
            result = func(state)
            logger.info(f"Completed {func.__name__}")
            # Convert back to dict if result is AgentState
            return result.model_dump() if isinstance(result, AgentState) else result            
        except Exception as e:
            logger.error(f"Error in {func.__name__}: {e}", exc_info=True)
            raise
    return wrapper