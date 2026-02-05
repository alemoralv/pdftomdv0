import os
import argparse
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def rename_splits(root_dir: str, chunk_size: int = 10):
    """
    Renames files in 5_final_splits subdirectories to the format DOCNAME_start-end.md.
    Assumes chunks are strictly ordered and sized by 'chunk_size'.
    """
    root_path = Path(root_dir)
    
    if not root_path.exists():
        logger.error(f"Directory not found: {root_dir}")
        return

    # Iterate over document folders (LSAR, RI, CUF)
    for doc_folder in root_path.iterdir():
        if not doc_folder.is_dir():
            continue
            
        logger.info(f"Processing {doc_folder.name}...")
        
        # Get all markdown files, sorted by name (01_... ensures correct order)
        md_files = sorted([f for f in doc_folder.iterdir() if f.suffix.lower() == '.md'])
        
        doc_name = doc_folder.name # e.g., "CUF"
        
        for i, file_path in enumerate(md_files):
            # Calculate page range
            # Chunk 1: 1-10
            # Chunk 2: 11-20
            start_page = (i * chunk_size) + 1
            end_page = (i + 1) * chunk_size
            
            # New name format: DOCNAME_01-10.md
            # Zero padding for sorting? User example "CUF_01-10" implies 2 digits.
            # But pages can go > 100. "CUF_101-110".
            # I will use zero padding to 2 digits minimum, but allow more.
            
            new_name = f"{doc_name}_{start_page:02d}-{end_page:02d}.md"
            new_path = doc_folder / new_name
            
            try:
                file_path.rename(new_path)
                logger.info(f"Renamed {file_path.name} -> {new_name}")
            except Exception as e:
                logger.error(f"Failed to rename {file_path.name}: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Rename split files to Page Range format.")
    parser.add_argument("--root_dir", help="Path to 5_final_splits directory", default="5_final_splits")
    parser.add_argument("--chunk_size", type=int, default=10, help="Pages per chunk")
    
    args = parser.parse_args()
    rename_splits(args.root_dir, args.chunk_size)

