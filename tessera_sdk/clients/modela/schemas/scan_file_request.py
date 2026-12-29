from typing import Optional

from pydantic import BaseModel

from .document_type_catalog import DocumentTypeCatalog


class ScanFileRequest(BaseModel):
    file_url: str
    mime_type: Optional[str] = None
    model: Optional[str] = None
    catalog: Optional[DocumentTypeCatalog] = None
