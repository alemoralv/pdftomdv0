from enum import Enum
from typing import Optional, Any
from pydantic import BaseModel
try:
    from ..config1 import config1
except ImportError:
    # Fallback for when running via main.py where sys.path has 1_pdf_to_md
    import sys
    from config1 import config1

class BlockType(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    TABLE = "table"
    DIAGRAM = "diagram"

class BoundingBox(BaseModel):
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def height(self) -> float:
        return self.y1 - self.y0

    @property
    def width(self) -> float:
        return self.x1 - self.x0
    
    def intersects(self, other: 'BoundingBox') -> bool:
        return not (self.x1 < other.x0 or self.x0 > other.x1 or self.y1 < other.y0 or self.y0 > other.y1)

class ContentBlock(BaseModel):
    page_num: int
    block_type: BlockType
    bbox: BoundingBox
    content: Any  # String for text, or description string after processing
    original_image_bytes: Optional[bytes] = None # Store raw bytes for images
    
    class Config:
        arbitrary_types_allowed = True

class ProcessingConfig(BaseModel):
    pdf_path: str
    output_path: str
    openai_api_key: str
    header_footer_tolerance: float = config1.HEADER_FOOTER_TOLERANCE
    min_image_width: int = config1.MIN_IMAGE_WIDTH
    min_image_height: int = config1.MIN_IMAGE_HEIGHT
