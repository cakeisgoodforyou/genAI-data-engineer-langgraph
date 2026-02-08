import json
import logging
from datetime import datetime
from state.state import AgentState, ExecutionRecord, CallFunction
from utils.execute_sql_bigquery import execute_query
from utils.get_schema_bigquery import get_table_schema, get_dataset_schema
from utils.read_from_gcs import read_file
from utils.write_to_gcs import write_file
from state.state import FileLoadParameters, FileWriteParameters

logger = logging.getLogger(__name__)


def executor_agent(state: AgentState) -> AgentState:
    
    step = next(s for s in state.plan.steps if not s.completed and not s.failed)
    logger.info(f"Executing step {step.step_id}: {step.call_function}")
    
    try:
        started = datetime.utcnow()
        
        if step.call_function == CallFunction.BIGQUERYSQL:
            result = execute_query(
                sql=step.code.content,
                project_id=state.meta.project_id
            )
            output_content = result
            
        elif step.call_function == CallFunction.BIGQUERYSCHEMA:
            args = step.call_function_args
            project_id = args.get("project_id", state.meta.project_id)
            if "table_fqn" in args:
                result = get_table_schema(args["table_fqn"], project_id)
            else:
                result = get_dataset_schema(args["dataset_fqn"], project_id)
            output_content = result
            
        elif step.call_function == CallFunction.LOADGCS:
            params = FileLoadParameters(**step.call_function_args)
            result = read_file(params)
            output_content = result
        elif step.call_function == CallFunction.WRITEGCS:
            params = FileWriteParameters(**step.call_function_args)
            result = write_file(params)
            output_content = result 
        else:
            raise ValueError(f"Unsupported function: {step.call_function}")
        
        
        record = ExecutionRecord(
            step_id=step.step_id,
            action_ref=step.code.content[:100] if step.code else step.call_function,
            started_at=started,
            finished_at=datetime.utcnow(),
            success=True,
            output_content=output_content,
            output_refs=[]
        )
        state.execution.executions.append(record)
        step.completed = True
        #logger.info("STATE AFTER EXEUCTION:\n%s", json.dumps(state.model_dump(mode="json"), indent=2))
        logger.info(f"Step {step.step_id} executed successfully")
        
    except Exception as e:
        logger.error(f"Step {step.step_id} failed: {e}")
        step.failed = True
        step.error = str(e)
        
        record = ExecutionRecord(
            step_id=step.step_id,
            action_ref=step.code.content[:100] if step.code else step.call_function,
            started_at=started,
            finished_at=datetime.utcnow(),
            success=False,
            error=str(e)
        )
        state.execution.executions.append(record)
        logger.info("STATE AFTER EXEUCTION:\n%s", json.dumps(state.model_dump(mode="json"), indent=2))
    return state