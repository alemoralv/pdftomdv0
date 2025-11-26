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
        # Footnote line: Start of line, digit, space, text
        self.footnote_line_pattern = re.compile(r'^(\d+)\s+(.+)$') 

    def process_text(self, text: str) -> str:
        # 1. Split by Pages
        parts = self.page_split_pattern.split(text)
        
        processed_parts = []
        # Handle preamble
        if parts and not parts[0].startswith('## Page'):
             processed_parts.append(parts[0])
             parts = parts[1:]
        
        for i in range(0, len(parts), 2):
            if i+1 >= len(parts): 
                processed_parts.append(parts[i])
                break
                
            header = parts[i]     # ## Page X
            content = parts[i+1]  # Body
            
            # Process content for footnotes
            content = self.process_page_footnotes(content)
            
            processed_parts.append(header)
            processed_parts.append(content)
            
        full_text = "".join(processed_parts)
        
        # 2. Apply Hierarchy Fix (Roman Numerals)
        # We use LegalStructureFixer's break_inline and promotion logic, 
        # BUT we skip DOF pass (which LegalStructureFixer does).
        # So we call specific methods manually.
        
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
        non_footnote_lines = []
        
        # 1. Identify and Extract Footnotes
        for line in lines:
            m = self.footnote_line_pattern.match(line.strip())
            # Heuristic: Index < 100, and line doesn't end with dot immediately (list item 1. )
            # Actually, user example "1 Publicado..." has no dot after 1.
            # List items "1. Item" have dot.
            if m:
                idx = m.group(1)
                note = m.group(2)
                if int(idx) < 100 and not line.strip().startswith(f"{idx}."):
                    footnotes[idx] = note
                    continue # Remove line
            non_footnote_lines.append(line)
            
        # 2. Replace References in Text
        new_lines = []
        for line in non_footnote_lines:
             temp_line = line
             for idx, note in footnotes.items():
                 # Regex to match the number in text
                 # Case 1: Attached (word.1) -> (?<=[^\d\s]){idx}(?=[.,:;\s]|$)
                 # Case 2: Spaced (WORD 1) -> (?<=[^\d\s])\s+{idx}(?=[.,:;\s]|$)
                 
                 # We combine or try both.
                 # Pattern for Attached
                 p1 = re.compile(rf'(?<=[^\d\s]){idx}(?=[.,:;\s]|$)')
                 if p1.search(temp_line):
                     temp_line = p1.sub(f' ({note})', temp_line)
                 
                 # Pattern for Spaced (Riskier, but user mentioned it)
                 p2 = re.compile(rf'(?<=[^\d\s])\s+{idx}(?=[.,:;\s]|$)')
                 if p2.search(temp_line):
                     temp_line = p2.sub(f' ({note})', temp_line)
             
             new_lines.append(temp_line)
             
        return "\n".join(new_lines)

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
