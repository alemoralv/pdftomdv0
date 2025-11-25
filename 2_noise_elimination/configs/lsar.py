from pydantic import BaseModel
from typing import List

class CleaningConfig(BaseModel):
    """
    Base configuration model for Cleaning Profiles.
    """
    NAME: str
    CLEANING_MODEL_NAME: str = "gpt-4o"
    KEYWORDS_TO_REMOVE: List[str] = []
    REGEX_PATTERNS_TO_REMOVE: List[str] = []
    CLEANING_SYSTEM_PROMPT: str = "You are an expert document editor."
    DEFAULT_USER_PROMPT: str = ""

# --- LSAR Specific Configuration ---
lsar_config = CleaningConfig(
    NAME="LSAR",
    KEYWORDS_TO_REMOVE=[
        "CONFIDENTIAL",
        "Internal Use Only",
        "Draft Version",
        "> *[Visual Description]:* The image features the national emblem of Mexico. It depicts an eagle perched on a prickly pear cactus, holding a serpent in its beak and talon. The eagle is situated above an oak and laurel wreath. The words \"ESTADOS UNIDOS MEXICANOS\" encircle the emblem. The emblem symbolizes Mexican heritage and history.",
        "> *[Visual Description]:* *(Visual Reference: Same as image on Page 1)*",
    ],
    REGEX_PATTERNS_TO_REMOVE=[
        r"^\s*(Fracción|Párrafo|Artículo|Inciso)(\s+con\s+fracciones)?\s+(adicionada|adicionado|reformado|reformada|derogada|derogado)(\s+DOF\s+\d{2}-\d{2}-\d{4})+\.?\s*$",
        r"^\s*(Reformada|Reformado|Adicionada|Adicionado)\s+DOF\s+\d{2}-\d{2}-\d{4}\.?\s*$",
        r"^\s*(Inciso|Fracción|Párrafo|Artículo)(\s+con\s+fracciones)?\s+(adicionada|adicionado|reformado|reformada|derogada|derogado)\s+DOF\s+\d{2}-\d{2}-\d{4}\.?\s*(Inciso|Fracción|Párrafo|Artículo|Adicionada|Adicionado|Reformada|Reformado)?\s*(adicionada|adicionado|reformado|reformada|derogada|derogado)?\s*DOF\s+\d{2}-\d{2}-\d{4}\.?\s*$",
        r"(?i)(###\s*)?Artículo\s+adicionado\s+DOF\s+\d{2}-\d{2}-\d{4}\s*",
        r"(?i)(Inciso|Fracción|Párrafo|Artículo)(\s+con\s+fracciones)?\s+(adicionada|adicionado|reformado|reformada|derogada|derogado)\s+DOF\s+\d{2}-\d{2}-\d{4}\.?",
        r"(?i)(Reformada|Reformado|Adicionada|Adicionado)\s+DOF\s+\d{2}-\d{2}-\d{4}\.?",
        r"(?i)Última\s+Reforma\s+DOF\s+\d{2}-\d{2}-\d{4}",
    ],
    CLEANING_SYSTEM_PROMPT=(
        "You are an expert document editor. Your task is to clean or transform the provided Markdown text "
        "based strictly on the user's requirements. "
        "Maintain the original Markdown structure (headers, tables, formatting) unless asked to change it. "
        "Do NOT summarize. Do NOT explain. Output ONLY the processed text."
    ),
    DEFAULT_USER_PROMPT="Remove headers, footers, and page numbers that might have slipped through."
)

# --- Default / Generic Configuration ---
default_config = CleaningConfig(
    NAME="DEFAULT",
    KEYWORDS_TO_REMOVE=[],
    REGEX_PATTERNS_TO_REMOVE=[],
    CLEANING_SYSTEM_PROMPT="Clean the document text.",
    DEFAULT_USER_PROMPT="Remove noise."
)

# Registry of available configs
AVAILABLE_CONFIGS = {
    "lsar": lsar_config,
    "default": default_config
}

