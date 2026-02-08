import logging
from google.cloud import storage
from state.state import FileLoadParameters, ExecutionOutput

logger = logging.getLogger(__name__)

def read_file(params: FileLoadParameters) -> ExecutionOutput:
    
    try:
        if not params.path.startswith("gs://"):
            raise ValueError(f"Path must start with gs://: {params.path}")

        path_parts = params.path[5:].split("/", 1)
        bucket_name = path_parts[0]
        blob_name = path_parts[1] if len(path_parts) > 1 else ""

        client  = storage.Client()
        bucket  = client.bucket(bucket_name)
        blob    = bucket.blob(blob_name)
        content = blob.download_as_bytes()
        logger.info(f"Read file from {params.path}: {len(content)} bytes")
        output = ExecutionOutput(
            type="file",
            uri=params.path,
            role="final",  # temp/staging/final depending on context
            description=f"Read file from GCS: {params.path}",
            content=content
        )
        return output
    except Exception as e:
        logger.error(f"Failed to read from {params.path}: {str(e)}")
        raise
