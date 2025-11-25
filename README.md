# Smart PDF-to-Markdown Pipeline

This project implements a high-fidelity, three-stage pipeline to convert complex PDF documents (specifically legal or technical texts like the *Ley de los Sistemas de Ahorro para el Retiro*) into structured, clean, and semantically rich Markdown files.

It leverages a **Hybrid Architecture**:
1.  **Deterministic Extraction (PyMuPDF):** For 100% text accuracy.
2.  **AI Visual Analysis (OpenAI GPT-4o):** To describe charts, diagrams, and tables that OCR misses.
3.  **Semantic Cleaning & Restructuring:** To normalize headers, remove legal noise, and enforce hierarchy.

---

## 📋 Prerequisites

1.  **Python 3.10+**
2.  **OpenAI API Key** (Required for visual analysis and semantic cleaning)

### Setup

1.  Clone the repository.
2.  Install dependencies:
    ```bash
    pip install -r 1_pdf_to_md/requirements.txt
    ```
3.  **Crucial:** Create a `.env` file in the root directory:
    ```env
    OPENAI_API_KEY=sk-your-key-here...
    ```

---

## 🚀 Pipeline Stages

The project is organized into three sequential folders, representing the processing flow.

### 📁 1_pdf_to_md (Extraction)
*Converts raw PDF pages into raw Markdown with visual descriptions.*

*   **Key Features:**
    *   Splits large PDFs into 10-page chunks for memory efficiency.
    *   Extracts text programmatically (no hallucinations).
    *   Detects images/tables, renders them to high-DPI PNGs, and sends them to **GPT-4o** for description.
    *   Deduplicates recurring visuals (e.g., logos/headers) to save API costs.
    *   Merges everything back into a single file with correct page re-indexing.

**Usage:**
```bash
# Process a single large PDF
python 1_pdf_to_md/pdf_to_md.py input.pdf --output output_raw.md
```

---

### 📁 2_noise_elimination (Cleaning)
*Removes headers, footers, legal amendment notes, and repetitive noise.*

*   **Key Features:**
    *   **Deterministic Cleaning:** Uses Regex and exact string matching to instantly strip known noise (e.g., "Reformada DOF 10-12-2002").
    *   **Config Profiles:** Loads document-specific rules (e.g., `configs/lsar.py`) for tailored cleaning.
    *   **LLM Cleaning:** (Optional) Uses GPT-4o to semantically clean text based on natural language prompts.

**Usage:**
```bash
# Clean using the LSAR profile
python 2_noise_elimination/clean_md.py output_raw.md --output output_clean.md --config lsar
```

---

### 📁 3_restructure (Structuring)
*Normalizes the Markdown hierarchy (Titles -> Chapters -> Articles).*

*   **Key Features:**
    *   Uses LLM to enforce a strict header hierarchy (e.g., `# TITLE`, `## CHAPTER`, `### ARTICLE`).
    *   Fixes broken headers or indentation issues.

**Usage:**
```bash
python 3_restructure/restructure_md.py output_clean.md --output final_document.md
```

---

## 🛠️ Configuration

*   **Extraction Settings:** `1_pdf_to_md/config1.py` (Image resolution, header tolerance).
*   **Cleaning Rules:** `2_noise_elimination/configs/` (Add new files here for different document types).
*   **Structure Rules:** `3_restructure/config3.py` (Define your target hierarchy).

