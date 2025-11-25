import os
import argparse
import logging
import sys
from dotenv import load_dotenv
from openai import OpenAI
from tqdm import tqdm
import re

# Add current dir to path to find config3
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from config3 import config3

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("restructure.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def split_markdown_by_headers(text: str) -> List[str]:
    """
    Splits markdown into manageable chunks based on headers.
    Using Level 1 or 2 headers as split points.
    """
    # Split before # or ##
    parts = re.split(r'(?=^#{1,2} )', text, flags=re.MULTILINE)
    return [p for p in parts if p.strip()]

def restructure_chunk(client: OpenAI, chunk: str, hierarchy_rules: str) -> str:
    """
    Sends a chunk to LLM to re-level headers based on rules.
    """
    user_message = (
        f"HIERARCHY RULES:\n{hierarchy_rules}\n\n"
        f"INPUT TEXT:\n{chunk}"
    )

    try:
        response = client.chat.completions.create(
            model=config3.MODEL_NAME,
            messages=[
                {"role": "system", "content": config3.SYSTEM_PROMPT},
                {"role": "user", "content": user_message}
            ],
            temperature=0.0
        )
        return response.choices[0].message.content or ""
    except Exception as e:
        logger.error(f"LLM Restructure Error: {e}")
        return chunk 

def main():
    load_dotenv()
    
    parser = argparse.ArgumentParser(description="Markdown Structure Normalizer")
    parser.add_argument("input_md", help="Path to the Cleaned Markdown file")
    parser.add_argument("--output", help="Path for the Restructured Markdown file", default="structured_output.md")
    parser.add_argument("--hierarchy", help="Custom hierarchy definition string (optional)")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input_md):
        logger.error(f"Input file not found: {args.input_md}")
        return

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        logger.error("OPENAI_API_KEY not set.")
        return

    client = OpenAI(api_key=api_key)
    
    hierarchy_def = args.hierarchy if args.hierarchy else config3.DEFAULT_HIERARCHY
    logger.info(f"Using Hierarchy Rules:\n{hierarchy_def}")

    logger.info(f"Reading {args.input_md}...")
    with open(args.input_md, "r", encoding="utf-8") as f:
        content = f.read()

    # Chunking strategy:
    # Since structure spans the whole doc, ideally we pass larger contexts.
    # But splitting by top-level headers is usually safe for hierarchy normalization.
    chunks = split_markdown_by_headers(content)
    logger.info(f"Processing {len(chunks)} chunks...")

    restructured_chunks = []
    for chunk in tqdm(chunks, desc="Restructuring"):
        processed = restructure_chunk(client, chunk, hierarchy_def)
        restructured_chunks.append(processed)

    final_content = "\n\n".join(restructured_chunks)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(final_content)
    
    logger.info(f"Restructuring complete. Saved to {args.output}")

if __name__ == "__main__":
    main()
