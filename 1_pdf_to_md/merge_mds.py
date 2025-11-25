import os
import re
import argparse
from typing import List, Tuple

def parse_filename_start_page(filename: str) -> int:
    """
    Extracts the starting page number from the filename.
    Expected format: '01_PDFsam_LSAR.md', '11_PDFsam_LSAR.md', etc.
    """
    # Match the leading number at the start of the string
    match = re.match(r'^(\d+)_', filename)
    if match:
        return int(match.group(1))
    return 0

def adjust_page_headers(content: str, start_page: int) -> str:
    """
    Adjusts ## Page X headers in the content by adding the start_page offset.
    Note: The local files start at Page 1, so we need to shift them.
    New Page N = (Local Page N - 1) + Start Page
    """
    
    def replacement(match):
        local_page_num = int(match.group(1))
        # If file starts at 11, and local page is 1: (1-1) + 11 = 11.
        # If file starts at 11, and local page is 2: (2-1) + 11 = 12.
        new_page_num = (local_page_num - 1) + start_page
        return f"## Page {new_page_num}"

    # Regex to find "## Page X"
    # We assume standard formatting from our pipeline
    new_content = re.sub(r'^## Page (\d+)', replacement, content, flags=re.MULTILINE)
    return new_content

def merge_markdowns(input_dir: str, output_file: str):
    if not os.path.exists(input_dir):
        print(f"Error: Input directory '{input_dir}' does not exist.")
        return

    # Gather all .md files
    files = [f for f in os.listdir(input_dir) if f.endswith('.md')]
    
    if not files:
        print(f"No markdown files found in {input_dir}")
        return

    # Sort files based on the numeric prefix
    # We use the extracted number for sorting to ensure '11' comes after '01' and before '101' properly
    # logic: (start_page_number, filename)
    sorted_files: List[Tuple[int, str]] = []
    for f in files:
        start_num = parse_filename_start_page(f)
        sorted_files.append((start_num, f))
    
    # Sort by the number
    sorted_files.sort(key=lambda x: x[0])

    print(f"Found {len(sorted_files)} files to merge.")
    
    merged_content = []

    for start_page, filename in sorted_files:
        print(f"Processing {filename} (Starts at Page {start_page})...")
        file_path = os.path.join(input_dir, filename)
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Adjust page numbers
            adjusted_content = adjust_page_headers(content, start_page)
            merged_content.append(adjusted_content)
            
            # Add a newline separator between files if needed (though usually MD files end with newline)
            merged_content.append("\n\n")
            
        except Exception as e:
            print(f"Error reading {filename}: {e}")

    # Write output
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("".join(merged_content))
        print(f"Successfully merged content into {output_file}")
    except Exception as e:
        print(f"Error writing output file: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Merge numbered Markdown files with page re-indexing.")
    parser.add_argument("input_dir", help="Directory containing the split MD files")
    parser.add_argument("--output", help="Output filename", default="LSAR.md")
    
    args = parser.parse_args()
    
    merge_markdowns(args.input_dir, args.output)

