import re
import argparse
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def clean_cuf(input_path, output_path):
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        # Remove markdown code block markers
        # Matches ```markdown or ``` at start/end of lines or file
        # We simply replace them with empty strings
        
        new_text = text.replace("```markdown", "")
        new_text = new_text.replace("```", "")
        
        # Optional: Clean up excessive newlines that might result from removal
        # (3+ newlines -> 2 newlines)
        new_text = re.sub(r'\n{3,}', '\n\n', new_text)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(new_text)
        logger.info(f"Cleaned CUF document (Removed markdown fences). Saved to {output_path}")
        
    except Exception as e:
        logger.error(f"Error cleaning CUF: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Remove Markdown fences from text.")
    parser.add_argument("input_path", help="Path to input Markdown file")
    parser.add_argument("--output", help="Path to output cleaned file", default="CUF_clean.md")
    
    args = parser.parse_args()
    
    clean_cuf(args.input_path, args.output)

