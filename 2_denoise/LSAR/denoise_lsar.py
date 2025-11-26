import re
import argparse
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def remove_specific_descriptions(input_path: str, output_path: str):
    """
    Removes specific visual description blocks from the Markdown file using exact string matching.
    """
    try:
        with open(input_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        logger.info(f"Read {len(content)} characters from {input_path}.")

        # The specific blocks to remove.
        # We strip whitespace from the ends of the target strings to be safe,
        # and we will look for them in the content.
        
        target_strings = [
            # Target 1: The Aztec Eagle description (checking for variations in the user's prompt vs actual file)
            # Based on user prompt:
            '> *[Visual Description]:* The image is an emblem featuring the coat of arms of Mexico. It includes an eagle perched on a cactus with a snake in its beak. This symbol is surrounded by the words "ESTADOS UNIDOS MEXICANOS," which translates to "United Mexican States." The imagery is traditional and symbolic, representing national identity and heritage.',
             
             # Based on previous config (just in case there's a slight variation, we can check for partials or just strict exact match)
            '> *[Visual Description]:* The image depicts the national emblem of Mexico. It shows an eagle perched on a cactus, holding a snake in its beak and talons. This is a symbol from Aztec mythology. Surrounding the emblem are the words "ESTADOS UNIDOS MEXICANOS," which translates to "United Mexican States." The emblem is circular and typically represents themes of national identity and heritage in Mexico.',
             
             # Target 2: The repetitive reference
            '> *[Visual Description]:* *(Visual Reference: Same as image on Page 1)*'
        ]

        initial_len = len(content)
        
        for target in target_strings:
            # We use replace for exact string matching which is extremely fast.
            # We also handle potential surrounding newlines to avoid leaving empty gaps.
            
            # 1. Try replacing with surrounding newlines first to clean up cleanly
            content = content.replace(f"\n\n{target}\n\n", "\n")
            content = content.replace(f"\n{target}\n", "\n")
            
            # 2. Fallback to raw replacement
            content = content.replace(target, "")

        final_len = len(content)
        diff = initial_len - final_len
        
        logger.info(f"Removed {diff} characters of noise.")

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)
        
        logger.info(f"Success! Cleaned file saved to {output_path}")

    except FileNotFoundError:
        logger.error(f"File not found: {input_path}")
    except Exception as e:
        logger.error(f"An error occurred: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fast specific noise removal for LSAR.")
    parser.add_argument("input_path", help="Path to input Markdown file")
    parser.add_argument("--output", help="Path to output Markdown file", default="LSAR_output2.md")
    
    args = parser.parse_args()
    
    remove_specific_descriptions(args.input_path, args.output)

