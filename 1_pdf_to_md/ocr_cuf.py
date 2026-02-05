import os
import base64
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

SYSTEM_PROMPT = """
**Role & Objective:**
You are an elite Legal Document Structural Analyst and OCR Specialist. Your task is to transcribe a page from a Mexican legal document (CUF) into perfectly structured Semantic Markdown. You must intelligently reconstruct the logical hierarchy and integrate footnotes inline.

**Input Data:**
You will receive an image of a PDF page containing legal regulations, articles, and footnotes.

**Critical Instruction - Footnote Integration:**
You must identify footnote references (superscript numbers) in the main text and immediately resolve them using the footnote text found at the bottom of the page.
- **Rule:** When you encounter a footnote marker (e.g., ²⁹), find the corresponding text at the bottom.
- **Format:** Insert the footnote text immediately after the reference point inside parentheses.
- **Constraint:** Do not create a "Footnotes" section at the bottom. Delete the footer text after integrating it.
- **Example:**
    * *Source:* "...que éstas operen.²⁹"
    * *Footer:* "29 Artículo modificado mediante..."
    * *Output:* "...que éstas operen. (Artículo modificado mediante...)"

**Structural Hierarchy Rules (Markdown Mapping):**
Analyze the visual font size, weight, and indentation to determine the header level. Follow this schema strictly:
1.  **# H1:** For high-level document sections (e.g., "ANEXO 'AB'", "DISPOSICIONES DE CARÁCTER GENERAL...").
2.  **## H2:** For major structural divisions like "TÍTULO I" or "CAPÍTULO ÚNICO".
3.  **### H3:** For specific "Artículo" headers (e.g., "Artículo 1.-", "Artículo 2.-").
4.  **#### H4:** For specific sub-sections, fractions, or definitions inside Articles, typically denoted by Roman numerals (e.g., "I.", "II.", "III bis.").
    - Example: `#### I. Acta Pormenorizada...`

**Formatting & Content Fidelity:**
- **Text:** Preserve original Spanish capitalization, accents, and spelling exactly.
- **Emphasis:** If text is **bold** or *underlined* in the source to highlight changes, preserve the **bolding** in Markdown.
- **Layout:** Ignore page numbers (e.g., "Página 12 de 242").
"""

class OCRConverter:
    def __init__(self, api_key):
        self.client = OpenAI(api_key=api_key)

    def encode_image(self, image_bytes):
        return base64.b64encode(image_bytes).decode('utf-8')

    def process_page(self, image_bytes, page_num):
        try:
            base64_image = self.encode_image(image_bytes)
            
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": SYSTEM_PROMPT
                    },
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": f"Transcribe Page {page_num} following the strict rules."},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_image}",
                                    "detail": "high"
                                }
                            }
                        ]
                    }
                ],
                temperature=0.0,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Error processing page {page_num}: {e}")
            return f"<!-- Error processing Page {page_num} -->"

def pdf_to_images(pdf_path):
    doc = fitz.open(pdf_path)
    images = []
    for i, page in enumerate(doc):
        # Render at high DPI (Matrix 2.0 = 144 DPI, sufficient for OCR)
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2)) 
        images.append(pix.tobytes("jpg")) 
    return images

def main():
    parser = argparse.ArgumentParser(description="OCR-based PDF to Markdown conversion for CUF documents.")
    parser.add_argument("input_pdf", help="Path to input PDF")
    parser.add_argument("--output", help="Output Markdown file", default="output_ocr.md")
    parser.add_argument("--workers", type=int, default=3, help="Parallel workers")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input_pdf):
        logger.error(f"File not found: {args.input_pdf}")
        return

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        logger.error("OPENAI_API_KEY not found. Check .env file.")
        return

    converter = OCRConverter(api_key)
    
    logger.info(f"Converting {args.input_pdf} to images...")
    try:
        images = pdf_to_images(args.input_pdf)
        logger.info(f"Generated {len(images)} page images.")
    except Exception as e:
        logger.error(f"Failed to convert PDF: {e}")
        return

    results = [None] * len(images)
    
    logger.info(f"Starting OCR with {args.workers} workers...")
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        future_to_page = {
            executor.submit(converter.process_page, img, i+1): i 
            for i, img in enumerate(images)
        }
        
        for future in tqdm(as_completed(future_to_page), total=len(images), desc="Transcribing Pages"):
            page_idx = future_to_page[future]
            try:
                markdown = future.result()
                results[page_idx] = markdown
            except Exception as e:
                logger.error(f"Failed to get result for page {page_idx+1}: {e}")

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

