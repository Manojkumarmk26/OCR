from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class ExtractionResult(BaseModel):
    filename: str
    text_content: str
    tables: List[Dict[str, Any]]
    summary: Optional[str] = None
    processing_time: float
