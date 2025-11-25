from pydantic import BaseModel

class RestructureConfig(BaseModel):
    """
    Configuration for Restructuring Stage.
    Defines the target hierarchy and rules.
    """
    MODEL_NAME: str = "gpt-4o"
    
    # System Prompt for the Restructurer
    SYSTEM_PROMPT: str = (
        "You are a document structure normalizer. "
        "Your task is to rewrite the Markdown headers (#, ##, ###) of the provided text "
        "to strictly follow the user-defined hierarchy. "
        "Do NOT change the body text. Do NOT summarize. "
        "Ensure the output strictly follows the requested nesting."
    )
    
    # Default Hierarchy Definition (Abstract Example)
    DEFAULT_HIERARCHY: str = (
        "1. Level 1 (#) -> TÍTULO (Roman Numerals, e.g., TÍTULO PRIMERO)\n"
        "2. Level 2 (##) -> CAPÍTULO (Roman Numerals, e.g., CAPÍTULO I)\n"
        "3. Level 3 (###) -> Artículo (Arabic Numerals, e.g., Artículo 1)\n"
        "4. Do not use Level 4 (####) for legal text unless it is a clearly defined subsection like 'Sección'."
    )

config3 = RestructureConfig()
