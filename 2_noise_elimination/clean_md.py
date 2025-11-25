import os
import argparse
import logging
import re
import sys
from typing import List, Optional
from dotenv import load_dotenv
from openai import OpenAI
from tqdm import tqdm

# Add current dir to path for module resolution
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from configs.lsar import AVAILABLE_CONFIGS, CleaningConfig

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("cleaning.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def clean_deterministic(text: str, keywords: List[str], regex_patterns: List[str]) -> str:
    """
    Removes exact keyword matches and regex pattern matches from the text.
    """
    cleaned_text = text
    
    # 1. Remove exact keywords
    for kw in keywords:
        if not kw.strip():
            continue
        cleaned_text = cleaned_text.replace(kw, "")
        
    # 2. Remove regex patterns
    for pattern in regex_patterns:
        if not pattern.strip():
            continue
        try:
            cleaned_text = re.sub(pattern, "", cleaned_text, flags=re.IGNORECASE | re.MULTILINE)
        except re.error as e:
            logger.error(f"Invalid regex pattern '{pattern}': {e}")
            
    return cleaned_text

def split_markdown_by_headers(text: str) -> List[str]:
    """
    Splits markdown into chunks based on Level 2 headers (##).
    """
    parts = re.split(r'(?=^## )', text, flags=re.MULTILINE)
    return [p for p in parts if p.strip()]

def llm_clean_chunk(client: OpenAI, chunk: str, prompt: str, config: CleaningConfig) -> str:
    """
    Sends a chunk of text to LLM for processing based on the user prompt.
    """
    user_message = f"USER REQUIREMENT: {prompt}\n\nTEXT TO PROCESS:\n{chunk}"

    try:
        response = client.chat.completions.create(
            model=config.CLEANING_MODEL_NAME,
            messages=[
                {"role": "system", "content": config.CLEANING_SYSTEM_PROMPT},
                {"role": "user", "content": user_message}
            ],
            temperature=0.0
        )
        return response.choices[0].message.content or ""
    except Exception as e:
        logger.error(f"LLM Error: {e}")
        return chunk

def main():
    load_dotenv()
    
    parser = argparse.ArgumentParser(description="Markdown Noise Elimination Tool")
    parser.add_argument("input_md", help="Path to the Markdown file to clean")
    parser.add_argument("--output", help="Path for the cleaned Markdown file", default="cleaned_output.md")
    parser.add_argument("--config", default="lsar", help="Configuration profile to use (lsar, default)")
    parser.add_argument("--keywords", nargs="+", help="Additional keywords to delete")
    parser.add_argument("--prompt", help="Natural language prompt for LLM-based cleaning (overrides config default)")
    
    args = parser.parse_args()
    
    # Load Config
    config_name = args.config.lower()
    if config_name not in AVAILABLE_CONFIGS:
        logger.warning(f"Config '{config_name}' not found. Using 'default'.")
        config_profile = AVAILABLE_CONFIGS["default"]
    else:
        config_profile = AVAILABLE_CONFIGS[config_name]
    
    logger.info(f"Using Configuration Profile: {config_profile.NAME}")

    if not os.path.exists(args.input_md):
        logger.error(f"Input file not found: {args.input_md}")
        return

    logger.info(f"Reading {args.input_md}...")
    with open(args.input_md, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Deterministic Cleaning
    keywords_to_use = config_profile.KEYWORDS_TO_REMOVE.copy()
    if args.keywords:
        keywords_to_use.extend(args.keywords)
        
    regex_to_use = config_profile.REGEX_PATTERNS_TO_REMOVE.copy()
    
    if keywords_to_use or regex_to_use:
        logger.info(f"Applying deterministic cleaning: {len(keywords_to_use)} keywords, {len(regex_to_use)} regex patterns...")
        content = clean_deterministic(content, keywords_to_use, regex_to_use)

    # 2. Semantic Cleaning (LLM)
    prompt_to_use = args.prompt if args.prompt else config_profile.DEFAULT_USER_PROMPT
    
    # Only run LLM if we have a prompt (either from CLI or Config) AND an API key
    if prompt_to_use:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            logger.error("OPENAI_API_KEY not set. Skipping LLM cleaning.")
        else:
            logger.info(f"Initializing LLM cleaning with prompt: '{prompt_to_use[:50]}...'")
            client = OpenAI(api_key=api_key)
            
            chunks = split_markdown_by_headers(content)
            logger.info(f"Split document into {len(chunks)} logical chunks.")
            
            cleaned_chunks = []
            for chunk in tqdm(chunks, desc="LLM Processing"):
                processed_chunk = llm_clean_chunk(client, chunk, prompt_to_use, config_profile)
                cleaned_chunks.append(processed_chunk)
            
            content = "\n".join(cleaned_chunks)

    # Output
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(content)
    
    logger.info(f"Done. Cleaned file saved to {args.output}")

if __name__ == "__main__":
    main()
