# Smart PDF-to-Markdown Pipeline

This project implements a high-fidelity, four-stage pipeline to convert complex PDF documents into structured, clean, and semantically rich Markdown files.

## 🏗️ System Architecture & Data Flow

### **Step 1: Extraction**
*   **Folder:** `1_pdf_to_md/`
*   **Goal:** Convert PDF pages into raw text and analyze visuals.
*   **Libraries:** 
    *   `PyMuPDF` (fitz) - Text/Image extraction, Rendering.
    *   `OpenAI SDK` (GPT-4o) - Visual analysis (Charts/Tables).
    *   `Pydantic` - Data validation.
    *   `Pillow` - Image processing.
*   **Input:** `Original.pdf`
*   **Process:**
    1.  **Split:** PDF is split into 10-page chunks.
    2.  **Extract:** Text blocks are extracted deterministically.
    3.  **Render:** Tables/Figures are rendered as high-DPI images.
    4.  **Analyze:** Images are sent to GPT-4o for description.
    5.  **Merge:** All chunks are reassembled into one Markdown file.
*   **Output:** `DOCNAME_output1.md` (Raw Markdown + Visual Descriptions)

---

### **Alternative Step 1: OCR Vision (for CUF/Complex Layouts)**
*   **Script:** `1_pdf_to_md/ocr_cuf.py`
*   **Goal:** Pure Vision-based extraction for documents with complex footnotes/layouts (e.g., CUF).
*   **Input:** `CUF.pdf`
*   **Process:** Converts pages to images and sends full page to GPT-4o with specific structural instructions.
*   **Output:** `CUF_output.md` (Fully structured, skipping Stages 2 & 3).

---

### **Step 2: Denoise**
*   **Folder:** `2_denoise/`
*   **Goal:** Remove document-specific noise (headers, footers, repetitive artifacts).
*   **Libraries:** 
    *   `re` (Regex) - Pattern matching.
    *   `logging` - Error tracking.
*   **Input:** `DOCNAME_output1.md`
*   **Process:**
    1.  **Load:** Reads the raw Markdown.
    2.  **Clean (LSAR):** Removes specific visual description placeholders (e.g., Aztec Eagle).
    3.  **Clean (RI):** Removes specific footer patterns (e.g., "Página X de Y").
*   **Output:** `DOCNAME_output2.md` (Cleaned Markdown)

---

### **Step 3: Restructure**
*   **Folder:** `3_restructure/`
*   **Goal:** Normalize hierarchy and integrate floating metadata.
*   **Libraries:** 
    *   `re` (Regex) - Advanced substitution.
*   **Input:** `DOCNAME_output2.md`
*   **Process:**
    1.  **Hierarchy Promotion:** Converts Roman Numeral lines (`I.`, `II.`) into Markdown headers (`#### I.`).
    2.  **Logic (LSAR Mode):** Finds floating "DOF" amendment notes and appends them to the preceding paragraph.
    3.  **Logic (RI Mode):** Finds footnote lines at page bottoms and integrates them into the text body where referenced (`word.1` -> `word. (Note content)`).
*   **Output:** `DOCNAME_final.md` (Structured Markdown)

---

### **Step 4: Split & Organize**
*   **Folder:** `4_split/`
*   **Goal:** Prepare files for RAG ingestion (Copilot Studio).
*   **Libraries:** 
    *   `re` (Regex) - Page delimiter detection.
    *   `pathlib` - File system management.
*   **Input:** `DOCNAME_final.md`
*   **Process:**
    1.  **Detect:** Finds `## Page X` headers.
    2.  **Chunk:** Groups pages into sets of 10 (configurable).
    3.  **Save:** Creates output folder `5_DOCNAME_splits/`.
*   **Output:** `5_DOCNAME_splits/01_DOCNAME...md`, `02_DOCNAME...md` (Sequential chunks)

---

## 📋 Prerequisites & Setup

1.  **Python 3.10+**
2.  **OpenAI API Key** (Required for Step 1)
3.  **Installation:**
    ```bash
    pip install -r 1_pdf_to_md/requirements.txt
    # Create .env file with OPENAI_API_KEY=...
    ```

## 💻 Usage Examples

### Processing 'LSAR.pdf'
```bash
# 1. Extract
python 1_pdf_to_md/pdf_to_md.py LSAR.pdf

# 2. Denoise
python 2_denoise/LSAR/denoise_lsar.py LSAR_output1.md --output LSAR_output2.md

# 3. Restructure
python 3_restructure/restructure.py LSAR_output2.md --output LSAR_final.md --mode lsar

# 4. Split
python 4_split/split_markdown.py LSAR_final.md
```

### Processing 'RI.pdf'
```bash
# 1. Extract
python 1_pdf_to_md/pdf_to_md.py RI.pdf

# 2. Denoise
python 2_denoise/RI/denoise_ri.py RI_output1.md --output RI_output2.md

# 3. Restructure
python 3_restructure/restructure.py RI_output2.md --output RI_final.md --mode ri

# 4. Split
python 4_split/split_markdown.py RI_final.md
```

### Processing 'CUF.pdf' (Vision/OCR Method)
```bash
# 1. OCR & Transcribe (Skips Denoise/Restructure as prompt handles it)
python 1_pdf_to_md/ocr_cuf.py CUF.pdf --output CUF_final.md

# 2. Split
python 4_split/split_markdown.py CUF_final.md
```
