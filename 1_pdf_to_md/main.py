import sys
import os

# Add the current directory to sys.path to allow relative imports when running as a script
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import argparse
import logging
import time
import hashlib
import concurrent.futures
from typing import List, Dict
from tqdm import tqdm
from dotenv import load_dotenv

from src.types import ProcessingConfig, BlockType, ContentBlock
from src.extractor import PDFExtractor
from src.vision import VisionAnalyst
from src.assembler import MarkdownAssembler
from config1 import config1

# Configure Logging
logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("pipeline.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def analyze_block_wrapper(args):
    """
    Wrapper for parallel execution.
    args: (analyst_instance, block, retry_count)
    """
    analyst, block, retries = args
    
    if not block.original_image_bytes:
        return block

    for attempt in range(retries):
        description = analyst.describe_visual(block.original_image_bytes)
        
        if "Analysis Failed" not in description:
            block.content = description
            block.original_image_bytes = None # Clear memory
            return block
        
        time.sleep(1 * (attempt + 1)) # Exponential-ish backoff
    
    # If all retries fail
    block.content = f"> [Visual Description Failed after {retries} attempts]"
    block.original_image_bytes = None
    return block

def get_image_hash(image_bytes: bytes) -> str:
    """Returns SHA256 hash of image bytes."""
    return hashlib.sha256(image_bytes).hexdigest()

def process_document(pdf_path: str, output_path: str, api_key: str, workers: int):
    """
    Runs the full pipeline on a single PDF document.
    """
    try:
        config = ProcessingConfig(
            pdf_path=pdf_path,
            output_path=output_path,
            openai_api_key=api_key
        )
    except Exception as e:
        logger.error(f"Configuration Error for {pdf_path}: {e}")
        return

    start_time = time.time()

    # --- Step 1: Extraction & Cleaning ---
    logger.info(f"Processing {pdf_path}...")
    try:
        extractor = PDFExtractor(config)
        blocks = extractor.process()
        logger.info(f"Extracted {len(blocks)} content blocks from {os.path.basename(pdf_path)}.")
    except Exception as e:
        logger.error(f"Extraction Failed for {pdf_path}: {e}")
        return

    # --- Step 2: Visual Analysis (Deduplicated & Parallel) ---
    try:
        # Initialize analyst only if needed (optimization)
        all_image_blocks = [b for b in blocks if b.block_type == BlockType.IMAGE and b.original_image_bytes]
        
        if all_image_blocks:
            logger.info(f"Initializing OpenAI Vision Analyst for {len(all_image_blocks)} candidates...")
            analyst = VisionAnalyst(config.openai_api_key)
            
            # Deduplication Logic
            unique_image_blocks = []
            seen_hashes: Dict[str, int] = {} # hash -> page_num of first occurrence
            
            for block in all_image_blocks:
                img_hash = get_image_hash(block.original_image_bytes)
                
                if img_hash in seen_hashes:
                    # Duplicate found
                    first_page = seen_hashes[img_hash]
                    block.content = f"*(Visual Reference: Same as image on Page {first_page + 1})*"
                    block.original_image_bytes = None 
                else:
                    # New visual
                    seen_hashes[img_hash] = block.page_num
                    unique_image_blocks.append(block)

            logger.info(f"Unique visual elements to analyze: {len(unique_image_blocks)} (Deduplicated from {len(all_image_blocks)})")

            if unique_image_blocks:
                with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
                    future_to_block = {
                        executor.submit(analyze_block_wrapper, (analyst, b, 3)): b 
                        for b in unique_image_blocks
                    }
                    
                    # Use a position for tqdm to play nice with potential outer loops
                    for future in tqdm(concurrent.futures.as_completed(future_to_block), total=len(unique_image_blocks), desc=f"Analyzing {os.path.basename(pdf_path)}", leave=False):
                        try:
                            future.result() 
                        except Exception as exc:
                            logger.error(f"Worker generated an exception: {exc}")
    except Exception as e:
        logger.error(f"Visual Analysis Failed for {pdf_path}: {e}")

    # --- Step 3: Assembly ---
    logger.info(f"Assembling Markdown for {pdf_path}...")
    try:
        assembler = MarkdownAssembler()
        markdown_content = assembler.assemble(blocks)

        # --- Step 4: Output ---
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(markdown_content)
        
        elapsed = time.time() - start_time
        logger.info(f"Completed {os.path.basename(pdf_path)} in {elapsed:.2f}s. Saved to {output_path}")
    except Exception as e:
        logger.error(f"Assembly/Output Failed for {pdf_path}: {e}")

def main():
    load_dotenv()
    
    parser = argparse.ArgumentParser(description="Smart PDF-to-Markdown Pipeline (OpenAI Edition)")
    parser.add_argument("input_path", help="Path to input PDF file or directory of PDFs")
    parser.add_argument("--output", help="Path to output Markdown file (if input is file) or directory (if input is dir)", default="output.md")
    parser.add_argument("--api_key", help="OpenAI API Key", default=os.getenv("OPENAI_API_KEY"))
    parser.add_argument("--workers", help="Number of parallel vision workers", type=int, default=config1.MAX_VISION_WORKERS)
    
    args = parser.parse_args()
    
    if not args.api_key:
        logger.error("API Key not found. Set OPENAI_API_KEY env var or pass --api_key")
        return

    if not os.path.exists(args.input_path):
        logger.error(f"Input path not found: {args.input_path}")
        return

    # Check if input is directory or file
    if os.path.isdir(args.input_path):
        # Batch Mode
        input_dir = args.input_path
        output_dir = args.output
        
        # If user didn't specify an output dir but used default "output.md", likely meant current dir or a new folder
        if output_dir == "output.md":
            output_dir = "LSAR_mds" 
            
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            logger.info(f"Created output directory: {output_dir}")

        pdf_files = [f for f in os.listdir(input_dir) if f.lower().endswith('.pdf')]
        logger.info(f"Found {len(pdf_files)} PDF files in {input_dir}")

        for pdf_file in pdf_files:
            pdf_path = os.path.join(input_dir, pdf_file)
            md_filename = os.path.splitext(pdf_file)[0] + ".md"
            output_path = os.path.join(output_dir, md_filename)
            
            process_document(pdf_path, output_path, args.api_key, args.workers)
            
    else:
        # Single File Mode
        process_document(args.input_path, args.output, args.api_key, args.workers)

if __name__ == "__main__":
    main()
