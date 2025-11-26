import re
import argparse
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def clean_ri(input_path, output_path):
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        # Remove "Página X de Y" or just "Página X"
        # Regex: Matches "Página", whitespace, digits, optionally "de digits", surrounding whitespace/newlines
        # We use multiline mode to catch start of lines
        pattern = re.compile(r'^\s*Página\s+\d+(\s+de\s+\d+)?\s*$', re.MULTILINE | re.IGNORECASE)
        
        new_text = pattern.sub('', text)
        
        # Clean up excessive newlines (3+ -> 2)
        new_text = re.sub(r'\n{3,}', '\n\n', new_text)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(new_text)
        logger.info(f"Cleaned RI document. Saved to {output_path}")
        
    except Exception as e:
        logger.error(f"Error cleaning RI: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input_path")
    parser.add_argument("--output", default="RI_output2.md")
    args = parser.parse_args()
    clean_ri(args.input_path, args.output)

