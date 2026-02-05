import re
import argparse
import logging
from typing import List

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class LegalStructureFixer:
    """
    Fixer for LSAR (Hierarchy + DOF Metadata).
    """
    def __init__(self):
        self.inline_roman_pattern = re.compile(
            r'(?<=[\s:;])\s+((?:L?X{0,3}|X[LC])(?:I[XV]|V?I{0,3})(?:\s+bis)?[\.\-])\s+'
        )
        self.roman_pattern = re.compile(
            r'^\s*((?=[MDCLXVI])M*(?:C[MD]|D?C{0,3})(?:X[CL]|L?X{0,3})(?:I[XV]|V?I{0,3})(?:\s+bis)?[\.\-])\s+'
        )
        self.dof_pattern = re.compile(
            r'^\s*((?:Fracción|Párrafo|Inciso|Artículo|Reformada|Reformado|Adicionada|Adicionado|Derogada|Derogado).*?DOF\s+\d{2}-\d{2}-\d{4}.*)$',
            re.IGNORECASE | re.DOTALL
        )

    def break_inline_headers(self, text: str) -> str:
        return self.inline_roman_pattern.sub(r'\n\1 ', text)

    def process_text(self, text: str) -> str:
        text = self.break_inline_headers(text)
        lines = text.split('\n')
        
        # Pass 1: Hierarchy
        promoted_lines = []
        for line in lines:
            match = self.roman_pattern.match(line)
            if match and not line.strip().startswith('#'):
                promoted_lines.append(self.roman_pattern.sub(r'#### \1 ', line, count=1))
            else:
                promoted_lines.append(line)

        # Pass 2: DOF Metadata
        final_lines = []
        for line in promoted_lines:
            stripped = line.strip()
            if self.dof_pattern.match(stripped):
                found_target = False
                for j in range(len(final_lines) - 1, -1, -1):
                    target_line = final_lines[j].rstrip()
                    if target_line:
                        final_lines[j] = f"{target_line} ({stripped})"
                        found_target = True
                        break
                if not found_target:
                    final_lines.append(line)
            else:
                final_lines.append(line)

        return '\n'.join(final_lines)

class RIStructureFixer:
    """
    Fixer for RI (Hierarchy + Footnote Integration).
    """
    def __init__(self):
        self.roman_fixer = LegalStructureFixer() # Reuse hierarchy logic
        self.page_split_pattern = re.compile(r'(## Page \d+)')

    def normalize_superscripts(self, text: str) -> str:
        superscripts = "⁰¹²³⁴⁵⁶⁷⁸⁹"
        normal = "0123456789"
        trans_table = str.maketrans(superscripts, normal)
        return text.translate(trans_table)

    def process_text(self, text: str) -> str:
        text = self.normalize_superscripts(text)
        parts = self.page_split_pattern.split(text)
        
        processed_parts = []
        if parts and not parts[0].startswith('## Page'):
             processed_parts.append(parts[0])
             parts = parts[1:]
        
        for i in range(0, len(parts), 2):
            if i+1 >= len(parts): 
                processed_parts.append(parts[i])
                break
                
            header = parts[i].strip() # ## Page X
            content = parts[i+1]  # Body
            
            # Process content for footnotes
            content = self.process_page_footnotes(content)
            
            # Ensure spacing around header
            processed_parts.append(f"\n\n{header}\n\n")
            processed_parts.append(content)
            
        full_text = "".join(processed_parts)
        
        # Apply Hierarchy Fixes
        
        # 1. Top Level Headers (Level 1 #)
        # DISPOSICIONES, MODIFICACIONES, ACUERDO, CONSIDERANDO, Última modificación
        
        full_text = re.sub(r'^(?!#)\s*(DISPOSICIONES DE CAR[ÁA]CTER GENERAL.*)', r'# \1', full_text, flags=re.MULTILINE)
        full_text = re.sub(r'^(?!#)\s*(MODIFICACIONES Y ADICIONES.*)', r'# \1', full_text, flags=re.MULTILINE)
        full_text = re.sub(r'^(?!#)\s*(ACUERDO.*)', r'# \1', full_text, flags=re.MULTILINE)
        full_text = re.sub(r'^(?!#)\s*(CONSIDERANDO.*)', r'# \1', full_text, flags=re.MULTILINE)
        full_text = re.sub(r'^(?!#)\s*(Última modificación.*)', r'# \1', full_text, flags=re.MULTILINE | re.IGNORECASE)

        # 2. Structure Headers (Level 3 ###)
        # CAPITULO, SECCION, ARTICULO
        
        full_text = re.sub(r'^(?!#)\s*(CAP[ÍI]TULO\s+[IVXLCDM]+)', r'### \1', full_text, flags=re.MULTILINE | re.IGNORECASE)
        full_text = re.sub(r'^(?!#)\s*(SECCI[ÓO]N\s+[IVXLCDM]+)', r'### \1', full_text, flags=re.MULTILINE | re.IGNORECASE)
        # ARTICULO: match start of line + ARTICULO + identifier + rest of line (non-greedy until end or newline)
        full_text = re.sub(r'^(?!#)\s*(ART[ÍI]CULO\s+\w+.*?)(?=\n|$)', r'### \1', full_text, flags=re.MULTILINE | re.IGNORECASE)

        # 3. Roman Numerals (Level 4 ####)
        full_text = self.roman_fixer.break_inline_headers(full_text)
        lines = full_text.split('\n')
        final_lines = []
        
        for line in lines:
            match = self.roman_fixer.roman_pattern.match(line)
            if match and not line.strip().startswith('#'):
                final_lines.append(self.roman_fixer.roman_pattern.sub(r'#### \1 ', line, count=1))
            else:
                final_lines.append(line)
                
        return '\n'.join(final_lines)

    def process_page_footnotes(self, text: str) -> str:
        lines = text.split('\n')
        footnotes = {}
        cleaned_lines = []
        
        for line in lines:
            stripped = line.strip()
            footnote_text_chunk = ""
            cleaned_line = line
            
            # Case 1: Line starts with digit (Standard footnote line)
            if re.match(r'^\d{1,2}\s+', stripped):
                footnote_text_chunk = stripped
                cleaned_line = "" 
            
            # Case 2: Footnotes appended to text with wide gap (e.g. "text...   1 Note...")
            else:
                # Look for gap of 3+ spaces followed by digit at end of line
                m = re.search(r'(\s{3,})(\d{1,2}\s+.*)$', line)
                if m:
                    cleaned_line = line[:m.start(1)] # Keep text
                    footnote_text_chunk = m.group(2) # Keep footnotes
            
            if footnote_text_chunk:
                # Parse multiple footnotes in the chunk
                fp = re.compile(r'(?:^|\s+)(\d{1,2})\s+(.*?)(?=\s{1,}\d{1,2}\s+[A-Z]|\s*$)', re.DOTALL)
                for match in fp.finditer(footnote_text_chunk):
                    idx = match.group(1)
                    content = match.group(2).strip()
                    footnotes[idx] = content
            
            # Only keep line if it has content
            if cleaned_line.strip():
                cleaned_lines.append(cleaned_line)
            
        # Replace References
        final_lines = []
        for line in cleaned_lines:
             temp_line = line
             for idx, note in footnotes.items():
                 # Pattern 1: Attached (word.1)
                 p1 = re.compile(rf'(?<=[^\d\s]){idx}(?=[.,:;\s]|$)')
                 if p1.search(temp_line):
                     temp_line = p1.sub(f' ({note})', temp_line)
                 
                 # Pattern 2: Spaced (word 1)
                 p2 = re.compile(rf'(?<=[^\d\s])\s+{idx}(?=[.,:;\s]|$)')
                 if p2.search(temp_line):
                     temp_line = p2.sub(f' ({note})', temp_line)
             
             final_lines.append(temp_line)
             
        return "\n".join(final_lines)

def clean_legal_markdown(input_path: str, output_path: str, mode: str):
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            raw_text = f.read()

        if mode == 'ri':
            fixer = RIStructureFixer()
        else:
            fixer = LegalStructureFixer()
            
        cleaned_text = fixer.process_text(raw_text)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(cleaned_text)
        
        logger.info(f"Successfully restructured ({mode.upper()}). Saved to {output_path}")

    except Exception as e:
        logger.error(f"Restructuring failed: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Restructure Mexican Legal Markdown.")
    parser.add_argument("input_path", help="Path to input Markdown file")
    parser.add_argument("--output", help="Path to output Markdown file", default="final_structured.md")
    parser.add_argument("--mode", choices=['lsar', 'ri'], default='lsar', help="Processing mode")
    
    args = parser.parse_args()
    
    clean_legal_markdown(args.input_path, args.output, args.mode)
