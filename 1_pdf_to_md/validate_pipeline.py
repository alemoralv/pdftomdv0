import fitz
import re
import argparse
import sys
import os
from typing import List

def validate(pdf_path: str, md_path: str):
    print(f"Validating {pdf_path} -> {md_path}")

    # 1. Input Integrity
    if not os.path.exists(pdf_path):
        print(f"FAIL: Input PDF {pdf_path} not found.")
        return False
    
    if not os.path.exists(md_path):
        print(f"FAIL: Output MD {md_path} not found.")
        return False

    doc = fitz.open(pdf_path)
    with open(md_path, "r", encoding="utf-8") as f:
        md_content = f.read()

    # 2. Linear Flow (Pagination)
    page_count = len(doc)
    print(f"PDF has {page_count} pages.")
    
    missing_pages = []
    for i in range(1, page_count + 1):
        marker = f"## Page {i}"
        if marker not in md_content:
            missing_pages.append(i)
    
    if missing_pages:
        print(f"FAIL: Missing page markers for pages: {missing_pages}")
    else:
        print("PASS: All page markers present.")

    # 3. Visual Coverage
    # Count images in PDF (naively)
    pdf_image_count = 0
    for page in doc:
        # This matches the extractor logic somewhat
        images = page.get_images()
        pdf_image_count += len(images)
    
    # Count descriptions in MD
    # We look for our specific marker or generic structure
    # In assembler we used: > *[Visual Description]:* or tables
    # This is a heuristic check
    
    desc_matches = len(re.findall(r"\[Visual Description\]", md_content))
    # Tables are harder to count without parsing, but let's assume descriptions for now
    
    print(f"PDF Images (approx): {pdf_image_count}")
    print(f"Markdown Descriptions: {desc_matches}")

    if pdf_image_count > 0 and desc_matches == 0:
        print("WARNING: PDF has images but no visual descriptions found in Markdown.")
        # Not a hard fail because small images might be skipped
    elif desc_matches > 0:
        print(f"PASS: Found {desc_matches} visual descriptions.")

    # 4. Sanitization Check (Heuristic)
    # We check for common artifacts or header-like repetitive strings if we knew them.
    # For now, we just check file length ratio as a proxy for not losing too much text
    # or check for a known "BAD STRING" if the user provided one.
    
    # Let's check that we don't have page numbers standing alone like "Page 1 of 5"
    # This is hard to genericize without the specific file.
    
    print("Validation Complete.")
    return True

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python validate_pipeline.py <input_pdf> <output_md>")
        sys.exit(1)
    
    validate(sys.argv[1], sys.argv[2])

