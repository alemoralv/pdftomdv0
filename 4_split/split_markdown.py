import os
import re
import argparse
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class MarkdownSplitter:
    def __init__(self, chunk_size: int = 10):
        """
        Initialize the splitter.
        
        Args:
            chunk_size (int): N pages per chunk. 
        """
        self.chunk_size = chunk_size
        self.page_pattern = re.compile(r'(^## Page \d+.*$)', re.MULTILINE)

    def split_file(self, input_path: str, output_dir: str = None):
        """
        Splits the input markdown file into chunks of `chunk_size` pages.
        """
        input_file = Path(input_path)
        
        if not input_file.exists():
            logger.error(f"Input file not found: {input_path}")
            return

        # Determine output directory if not provided
        if not output_dir:
            # Input format: DOCNAME_final.md -> DOCNAME
            # Heuristic: Split by '_' and take first part if it ends with _final?
            # Or just use the stem and rely on user's naming convention.
            # User requested: 5_DOCNAME_splits
            
            stem = input_file.stem
            # Example: LSAR_final -> LSAR
            if "_final" in stem:
                doc_name = stem.split("_final")[0]
            else:
                doc_name = stem # Fallback
            
            output_dir = f"5_{doc_name}_splits"

        # Ensure output directory exists
        out_dir_path = Path(output_dir)
        out_dir_path.mkdir(parents=True, exist_ok=True)
        logger.info(f"Output directory: {out_dir_path}")

        try:
            with open(input_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            parts = self.page_pattern.split(content)
            preamble = parts[0] if parts[0].strip() else ""
            remaining_parts = parts[1:]
            pages = []
            
            for i in range(0, len(remaining_parts), 2):
                delimiter = remaining_parts[i]
                page_body = remaining_parts[i+1] if i+1 < len(remaining_parts) else ""
                pages.append(delimiter + page_body)

            total_pages = len(pages)
            logger.info(f"Found {total_pages} pages in document.")

            if total_pages == 0:
                logger.warning("No '## Page X' headers found. Copying entire file as one chunk.")
                pages = [content]

            if preamble and pages:
                pages[0] = preamble + pages[0]
            elif preamble and not pages:
                pages = [preamble]

            chunk_index = 1
            base_name = input_file.stem 

            for i in range(0, len(pages), self.chunk_size):
                chunk_pages = pages[i : i + self.chunk_size]
                chunk_content = "".join(chunk_pages)
                
                output_filename = f"{chunk_index:02d}_{base_name}_output5.md"
                output_path = out_dir_path / output_filename
                
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(chunk_content)
                
                logger.info(f"Wrote {output_filename}")
                chunk_index += 1

            logger.info("Splitting complete.")

        except Exception as e:
            logger.error(f"Error splitting file: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Split Markdown for Copilot Studio.")
    parser.add_argument("input_path", help="Path to input Markdown file")
    parser.add_argument("--output_dir", help="Directory to save split files (Optional)")
    parser.add_argument("--chunk_size", type=int, default=10, help="Number of pages per chunk (Default: 10)")
    
    args = parser.parse_args()
    
    splitter = MarkdownSplitter(chunk_size=args.chunk_size)
    splitter.split_file(args.input_path, args.output_dir)
