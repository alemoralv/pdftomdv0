import os
import argparse
import logging
import fitz  # PyMuPDF
from openai import OpenAI
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
from dotenv import load_dotenv

# Load env for API key
load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Reuse the exact same strict instructions, adapted for text input
SYSTEM_PROMPT = """
**Role & Objective:**
You are an elite Legal Document Structural Analyst. Your task is to restructure the provided raw text from a Mexican legal document (CUF) into perfectly structured Semantic Markdown.

**Input Data:**
You will receive the RAW TEXT extracted from a PDF page. It usually contains the main body text followed by footnotes at the bottom.

**Critical Instruction - Footnote Integration:**
You must identify footnote references (numbers like '1', '29', or superscripts) in the main text and immediately resolve them using the footnote text found at the end of the input.
- **Rule:** When you encounter a footnote marker in the text, look for the corresponding definition at the bottom.
- **Format:** Insert the footnote text immediately after the reference point inside parentheses.
- **Constraint:** Do not create a "Footnotes" section. Delete the footer text after integrating it.
- **Example:**
    * *Source Text:* "...que éstas operen.29 ... 29 Artículo modificado mediante..."
    * *Output:* "...que éstas operen. (Artículo modificado mediante...)"

**Structural Hierarchy Rules (Markdown Mapping):**
Infer the hierarchy based on context and standard legal structure:
1.  **# H1:** High-level titles (ANEXO, DISPOSICIONES).
2.  **## H2:** TÍTULO, CAPÍTULO.
3.  **### H3:** Artículo headers (e.g., "Artículo 1.-").
4.  **#### H4:** Sub-sections (I., II., III bis.).

**Formatting:**
- Preserve Spanish spelling/accents exactly.
- Remove page numbers (e.g., "Página 12 de 242").
- Output ONLY the final Markdown.
"""

class TextConverter:
    def __init__(self, api_key):
        self.client = OpenAI(api_key=api_key)

    def process_page(self, text, page_num):
        try:
            if not text.strip():
                return ""

            response = self.client.chat.completions.create(
                model="gpt-4o", # Text mode is fast
                messages=[
                    {
                        "role": "system",
                        "content": SYSTEM_PROMPT
                    },
                    {
                        "role": "user",
                        "content": f"Raw Page Text:\n\n{text}"
                    }
                ],
                temperature=0.0,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Error processing page {page_num}: {e}")
            return f"<!-- Error processing Page {page_num} -->"

def main():
    parser = argparse.ArgumentParser(description="Fast Text-based PDF to Markdown conversion for CUF.")
    parser.add_argument("input_pdf", help="Path to input PDF")
    parser.add_argument("--output", help="Output Markdown file", default="CUF_final.md")
    parser.add_argument("--workers", type=int, default=10, help="Parallel workers (Higher is safe for text)")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input_pdf):
        logger.error(f"File not found: {args.input_pdf}")
        return

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        logger.error("OPENAI_API_KEY not found.")
        return

    converter = TextConverter(api_key)
    
    logger.info(f"Extracting text from {args.input_pdf}...")
    doc = fitz.open(args.input_pdf)
    
    # Extract text per page
    pages_data = []
    for i, page in enumerate(doc):
        text = page.get_text("text") # Plain text extraction
        pages_data.append((i+1, text))
    
    logger.info(f"Extracted {len(pages_data)} pages. Starting Parallel AI Processing...")

    results = [None] * len(pages_data)
    
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        future_to_idx = {
            executor.submit(converter.process_page, text, num): i 
            for i, (num, text) in enumerate(pages_data)
        }
        
        for future in tqdm(as_completed(future_to_idx), total=len(pages_data), desc="Processing Pages"):
            idx = future_to_idx[future]
            results[idx] = future.result()

    # Assemble
    final_markdown = ""
    for i, md in enumerate(results):
        if md:
            final_markdown += f"## Page {i+1}\n\n{md}\n\n"
    
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(final_markdown)
    
    logger.info(f"Saved transcription to {args.output}")

if __name__ == "__main__":
    main()

