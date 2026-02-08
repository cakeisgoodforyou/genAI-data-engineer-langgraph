import logging
from google.cloud import bigquery
from state.state import ExecutionOutput

logger = logging.getLogger(__name__)


def execute_query(sql: str, project_id: str) -> ExecutionOutput:

    try:
        client    = bigquery.Client(project=project_id)
        query_job = client.query(sql)
        result    = query_job.result()
        
        destination_uri = None
        if query_job.destination:
            destination_uri = f"bq://{query_job.destination.project}.{query_job.destination.dataset_id}.{query_job.destination.table_id}"
        rows = result.total_rows if hasattr(result, 'total_rows') else None
        bytes_processed = query_job.total_bytes_processed or 0
        logger.info(f"Query executed successfully. Rows: {rows}, Bytes: {bytes_processed}")
        
        return ExecutionOutput(
            type="table" if destination_uri else "result",
            uri=destination_uri or f"job://{query_job.job_id}",
            role="final",
            description=f"Query executed: {rows} rows, {bytes_processed} bytes processed"
        )
    except Exception as e:
        logger.error(f"Query execution failed: {str(e)}")
        raise