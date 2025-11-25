from typing import List
import re
from .types import ContentBlock, BlockType

class MarkdownAssembler:
    def __init__(self):
        # Regex to catch citation artifacts like [cite: 23] or [cite_start]
        self.cite_pattern = re.compile(r'\[cite[^\]]*\]')

    def clean_text(self, text: str) -> str:
        """
        Removes citation artifacts and performs basic cleanup.
        """
        # Remove [cite: ...] tags
        cleaned = self.cite_pattern.sub('', text)
        
        # Optional: Enhance formatting for headers if detected
        # e.g. "ARTICULO 1.-" -> "### ARTICULO 1.-"
        # This is heuristic and depends on the PDF text layer quality
        
        return cleaned.strip()

    def assemble(self, blocks: List[ContentBlock]) -> str:
        """
        Sorts blocks by page and Y-coordinate, then merges them into a single Markdown string.
        """
        # Sort key safety
        sorted_blocks = sorted(
            blocks, 
            key=lambda b: (b.page_num or 0, getattr(b.bbox, 'y0', 0.0) or 0.0)
        )

        markdown_output = []
        
        for block in sorted_blocks:
            content_str = str(block.content).strip()
            if not content_str:
                continue

            # Apply cleaning to all content
            content_str = self.clean_text(content_str)
            if not content_str:
                continue

            if block.block_type == BlockType.TEXT:
                # Heuristic: Detect Header patterns in plain text blocks
                # If line starts with "ARTICULO" or "CAPITULO", make it a header if not already
                lines = content_str.split('\n')
                formatted_lines = []
                for line in lines:
                    l = line.strip()
                    if (l.upper().startswith("ARTICULO") or l.upper().startswith("ARTÍCULO") or 
                        l.upper().startswith("CAPITULO") or l.upper().startswith("CAPÍTULO")):
                        if not l.startswith("#"):
                            formatted_lines.append(f"### {l}")
                        else:
                            formatted_lines.append(l)
                    elif l.upper().startswith("LEY") or l.upper().startswith("TITULO"):
                         if not l.startswith("#"):
                            formatted_lines.append(f"# {l}")
                         else:
                            formatted_lines.append(l)
                    else:
                        formatted_lines.append(l)
                
                markdown_output.append("\n".join(formatted_lines))
            
            elif block.block_type == BlockType.IMAGE:
                # Heuristic for Markdown Tables
                if "|" in content_str and "-|-" in content_str:
                     markdown_output.append(f"\n\n{content_str}\n\n")
                else:
                     # Cleaning up potential extra newlines within the description
                     cleaned_desc = content_str.replace('\n', ' ')
                     markdown_output.append(f"\n> *[Visual Description]:* {cleaned_desc}\n")
            
            markdown_output.append("\n") 

        # Collapse multiple newlines
        final_text = "\n".join(markdown_output)
        while "\n\n\n" in final_text:
            final_text = final_text.replace("\n\n\n", "\n\n")
            
        return final_text
