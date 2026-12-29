"""Document source configuration."""
from pydantic import BaseModel, SecretStr

from .types import DocumentSource


class SourceConfig(BaseModel):
    default_source: DocumentSource = DocumentSource.LOCAL_FS

    # S3
    s3_bucket: str = "aegis-documents"
    aws_region: str = "us-east-1"
    aws_access_key_id: SecretStr = SecretStr("")
    aws_secret_access_key: SecretStr = SecretStr("")

    # Google Drive
    gdrive_service_account_file: str | None = None
    gdrive_folder_id: str | None = None

    # Sharepoint
    sharepoint_site_url: str | None = None
    sharepoint_client_id: str | None = None
    sharepoint_client_secret: SecretStr = SecretStr("")

    # Local filesystem
    local_fs_path: str = "./documents"

    # Web crawl
    web_crawl_max_depth: int = 2
    web_crawl_user_agent: str = "AegisRAG/1.0"   