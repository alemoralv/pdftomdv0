from pydantic import BaseModel

class Config1(BaseModel):
    """
    Configuration for PDF to Markdown extraction (pdf_to_md folder).
    """
    # Extractor Settings
    HEADER_FOOTER_TOLERANCE: float = 0.10  # Top/Bottom 10%
    MIN_IMAGE_WIDTH: int = 50
    MIN_IMAGE_HEIGHT: int = 50
    
    # Vision Settings
    VISION_MODEL_NAME: str = "gpt-4o"
    MAX_VISION_WORKERS: int = 3
    
    # Splitting
    SPLIT_PAGE_STEP: int = 10
    
    # System Prompts
    VISION_SYSTEM_PROMPT: str = (
        "You are a technical data analyst. Analyze this image. "
        "If it is a table, output a Markdown table. "
        "If it is a chart, describe the trends, axes, and key values. "
        "If it is a diagram, describe spatial relationships. "
        "Be literal. Do not hallucinate data not present in the pixels."
    )

config1 = Config1()

