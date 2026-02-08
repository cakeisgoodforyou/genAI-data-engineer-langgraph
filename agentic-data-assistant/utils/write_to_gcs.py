import logging
import pandas as pd
import json
import yaml
from google.cloud import storage
from state.state import FileWriteParameters, ExecutionOutput

logger = logging.getLogger(__name__)


def write_file(params: FileWriteParameters) -> ExecutionOutput:

    try:
        # Parse GCS path (gs://bucket/path/file.ext)
        if not params.path.startswith('gs://'):
            raise ValueError(f"Path must start with gs://: {params.path}")
        
        path_parts = params.path[5:].split('/', 1)
        bucket_name = path_parts[0]
        blob_name = path_parts[1] if len(path_parts) > 1 else ""
        
        client = storage.Client()
        bucket = client.bucket(bucket_name)
        blob   = bucket.blob(blob_name)
        
        if params.format == "csv":
            # Assume content is DataFrame or string
            if isinstance(params.content, pd.DataFrame):
                csv_string = params.content.to_csv(index=False)
            else:
                csv_string = params.content
            blob.upload_from_string(csv_string, content_type='text/csv')
            logger.info(f"Wrote CSV to {params.path}")
            
        elif params.format == "parquet":
            # Assume content is DataFrame
            if isinstance(params.content, pd.DataFrame):
                from io import BytesIO
                buffer = BytesIO()
                params.content.to_parquet(buffer)
                blob.upload_from_string(buffer.getvalue(), content_type='application/octet-stream')
                logger.info(f"Wrote Parquet to {params.path}")
            else:
                raise ValueError("Parquet format requires DataFrame content")
            
        elif params.format == "json":
            # Assume content is dict or string
            if isinstance(params.content, (dict, list)):
                json_string = json.dumps(params.content, indent=2)
            else:
                json_string = params.content
            blob.upload_from_string(json_string, content_type='application/json')
            logger.info(f"Wrote JSON to {params.path}")
            
        elif params.format == "yaml":
            # Assume content is dict or string
            if isinstance(params.content, dict):
                yaml_string = yaml.dump(params.content)
            else:
                yaml_string = params.content
            blob.upload_from_string(yaml_string, content_type='text/yaml')
            logger.info(f"Wrote YAML to {params.path}")
            
        else:
            # Default: write as string or bytes
            blob.upload_from_string(params.content)
            logger.info(f"Wrote file to {params.path}")
        
        return ExecutionOutput(
            type="file",
            uri=params.path,
            role="final",
            description=f"File written: {params.format} format"
        )
    except Exception as e:
        logger.error(f"Failed to write to {params.path}: {str(e)}")
        raise