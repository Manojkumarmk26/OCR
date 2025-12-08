from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class ImageElement(BaseModel):
    image_path: str
    image_filename: str
    image_type: str  # 'chart', 'diagram', 'flowchart', 'unknown'
    position: Dict[str, int]  # x, y, width, height
    confidence: float

class ExtractionResult(BaseModel):
    filename: str
    text_content: str
    tables: List[Dict[str, Any]]
    images: List[ImageElement] = []
    summary: Optional[str] = None
    processing_time: float

