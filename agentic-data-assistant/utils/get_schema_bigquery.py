import logging
from typing import Dict, Any
from google.cloud import bigquery
from utils.write_to_gcs import write_file

logger = logging.getLogger(__name__)


def get_table_schema(table_fqn: str, project_id: str) -> Dict[str, Any]:

    try:
        client = bigquery.Client(project=project_id)
        parts  = table_fqn.split('.')
        if len(parts) == 2:
            dataset_id, table_id = parts
            table_ref = f"{project_id}.{dataset_id}.{table_id}"
        else:
            table_ref = table_fqn
        table = client.get_table(table_ref)        
        schema = {
            "name": table.table_id,
            "type": table.table_type,  # TABLE, VIEW, EXTERNAL, etc
            "columns": [
                {
                    "name": field.name,
                    "type": field.field_type,
                    "mode": field.mode,
                    "description": field.description or ""
                }
                for field in table.schema
            ],
            "row_count": table.num_rows if table.table_type == "TABLE" else None
        }
        if table.table_type == "VIEW":
            schema["view_definition"] = table.view_query
        logger.info(f"Retrieved schema for {table_fqn}: {len(schema['columns'])} columns")
        return schema
        
    except Exception as e:
        logger.error(f"Failed to get schema for {table_fqn}: {str(e)}")
        raise


def get_dataset_schema(dataset_fqn: str, project_id: str) -> Dict[str, Dict[str, Any]]:

    try:
        client = bigquery.Client(project=project_id)
        parts  = dataset_fqn.split('.')
        if len(parts) == 1:
            dataset_ref = f"{project_id}.{dataset_fqn}"
        else:
            dataset_ref = dataset_fqn
        tables = client.list_tables(dataset_ref)
        schemas = {}
        for table_item in tables:
            table_fqn = f"{table_item.dataset_id}.{table_item.table_id}"
            schemas[table_item.table_id] = get_table_schema(table_fqn, project_id)
        logger.info(f"Retrieved schemas for {len(schemas)} tables in {dataset_fqn}")
        return schemas
    except Exception as e:
        logger.error(f"Failed to get dataset schema for {dataset_fqn}: {str(e)}")
        raise