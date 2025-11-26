import os
import argparse
import logging
import shutil
import fitz  # pymupdf
import subprocess
import sys
import os

# Add the current directory to sys.path to allow importing config1 when running as a script
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from config1 import config1
except ImportError:
    # Fallback if running from root
    from .config1 import config1

# Configure Logging
logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("orchestrator.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def split_pdf(input_pdf: str, output_dir: str, split_step: int = config1.SPLIT_PAGE_STEP):
    """
    Splits a PDF into chunks of `split_step` pages.
    Saves them as '1_input.pdf', '11_input.pdf', etc. based on start page.
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        logger.info(f"Created split directory: {output_dir}")
    else:
        # Clean directory to avoid mixing old splits
        for f in os.listdir(output_dir):
            os.remove(os.path.join(output_dir, f))
        logger.info(f"Cleaned split directory: {output_dir}")

    try:
        doc = fitz.open(input_pdf)
        total_pages = len(doc)
        base_name = os.path.splitext(os.path.basename(input_pdf))[0]

        logger.info(f"Splitting {input_pdf} ({total_pages} pages) into chunks of {split_step}...")

        for start_page in range(0, total_pages, split_step):
            end_page = min(start_page + split_step, total_pages)
            
            # Create new PDF for the chunk
            new_doc = fitz.open()
            new_doc.insert_pdf(doc, from_page=start_page, to_page=end_page - 1)
            
            # Naming convention: '1_filename.pdf', '11_filename.pdf' (1-based indexing for filenames)
            file_start_idx = start_page + 1 
            output_filename = f"{file_start_idx:02d}_{base_name}.pdf"
            output_path = os.path.join(output_dir, output_filename)
            
            new_doc.save(output_path)
            new_doc.close()
        
        doc.close()
        logger.info("PDF Splitting Complete.")
        
    except Exception as e:
        logger.error(f"Failed to split PDF: {e}")
        raise

def run_pipeline(input_dir: str, output_dir: str):
    """
    Runs the main.py pipeline in batch mode.
    """
    logger.info("Starting Batch Processing...")
    cmd = [
        sys.executable, os.path.join(os.path.dirname(__file__), "main.py"),
        input_dir,
        "--output", output_dir
    ]
    
    try:
        subprocess.run(cmd, check=True)
        logger.info("Batch Processing Complete.")
    except subprocess.CalledProcessError as e:
        logger.error(f"Pipeline execution failed: {e}")
        raise

def merge_results(md_dir: str, final_output: str):
    """
    Runs the merge_mds.py script.
    """
    logger.info(f"Merging MD files into {final_output}...")
    
    cmd = [
        sys.executable, os.path.join(os.path.dirname(__file__), "merge_mds.py"),
        md_dir,
        "--output", final_output
    ]
    
    try:
        subprocess.run(cmd, check=True)
        logger.info("Merge Complete.")
    except subprocess.CalledProcessError as e:
        logger.error(f"Merge failed: {e}")
        raise

def main():
    parser = argparse.ArgumentParser(description="End-to-End PDF-to-Markdown Orchestrator")
    parser.add_argument("input_pdf", help="Path to single input PDF file")
    parser.add_argument("--output", help="Path to final output Markdown file. Defaults to {input_filename}_output1.md")
    parser.add_argument("--keep_temps", action="store_true", help="Do not delete temporary split folders")
    
    args = parser.parse_args()

    if not os.path.exists(args.input_pdf):
        logger.error(f"Input file not found: {args.input_pdf}")
        return

    base_name = os.path.splitext(os.path.basename(args.input_pdf))[0]
    
    # Determine output path
    final_output = args.output
    if not final_output:
        final_output = f"{base_name}_output1.md"
    
    # temporary directories
    split_dir = f"{base_name}_split"
    md_dir = f"{base_name}_mds"

    try:
        # 1. Split PDF
        split_pdf(args.input_pdf, split_dir)

        # 2. Process Splits (Batch Mode)
        run_pipeline(split_dir, md_dir)

        # 3. Merge Results
        merge_results(md_dir, final_output)

        logger.info(f"SUCCESS: Final markdown saved to {final_output}")

        # 4. Cleanup
        if not args.keep_temps:
            logger.info("Cleaning up temporary directories...")
            shutil.rmtree(split_dir)
            shutil.rmtree(md_dir)
            logger.info("Cleanup Complete.")

    except Exception as e:
        logger.error(f"Orchestration Failed: {e}")

if __name__ == "__main__":
    main()
