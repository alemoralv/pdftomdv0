import fitz
from typing import List
import logging
from .types import ContentBlock, BlockType, BoundingBox, ProcessingConfig
from .cleaner import LayoutCleaner

logger = logging.getLogger(__name__)

class PDFExtractor:
    def __init__(self, config: ProcessingConfig):
        self.config = config
        self.cleaner = LayoutCleaner(tolerance=config.header_footer_tolerance)

    def process(self) -> List[ContentBlock]:
        try:
            doc = fitz.open(self.config.pdf_path)
        except Exception as e:
            logger.error(f"Failed to open PDF {self.config.pdf_path}: {e}")
            raise

        self.cleaner.analyze_structure(doc)
        
        all_blocks = []

        for page_num, page in enumerate(doc):
            # 1. Page Marker
            page_marker = ContentBlock(
                page_num=page_num,
                block_type=BlockType.TEXT,
                bbox=BoundingBox(x0=0, y0=0, x1=0, y1=0), 
                content=f"## Page {page_num + 1}\n\n"
            )
            all_blocks.append(page_marker)

            # 2. Extract Layout Blocks (Text & Image Containers)
            try:
                page_dict = page.get_text("dict")
                blocks = page_dict.get("blocks", [])
            except Exception as e:
                logger.error(f"Error extracting text from page {page_num}: {e}")
                continue

            for b in blocks:
                try:
                    # Validate bbox existence and shape
                    if "bbox" not in b or len(b["bbox"]) != 4:
                        continue
                        
                    x0, y0, x1, y1 = b["bbox"]
                    bbox = BoundingBox(x0=x0, y0=y0, x1=x1, y1=y1)

                    # Header/Footer Check
                    if self.cleaner.is_excluded(bbox):
                        continue

                    # --- Type 0: TEXT ---
                    if b["type"] == 0:
                        text_content = []
                        for line in b.get("lines", []):
                            line_text = "".join([span["text"] for span in line.get("spans", [])])
                            text_content.append(line_text)
                        
                        full_text = " ".join(text_content).strip()
                        if not full_text:
                            continue

                        all_blocks.append(ContentBlock(
                            page_num=page_num,
                            block_type=BlockType.TEXT,
                            bbox=bbox,
                            content=full_text + "\n"
                        ))

                    # --- Type 1: IMAGE (Bitmap Container) ---
                    elif b["type"] == 1:
                        width = bbox.width
                        height = bbox.height
                        
                        # Size Filter
                        if width < self.config.min_image_width or height < self.config.min_image_height:
                            continue

                        # SNAPSHOT RENDERING
                        try:
                            clip_rect = fitz.Rect(bbox.x0, bbox.y0, bbox.x1, bbox.y1)
                            # Render at 3x zoom (~216 DPI) for clarity
                            pix = page.get_pixmap(clip=clip_rect, matrix=fitz.Matrix(3, 3))
                            png_bytes = pix.tobytes("png")
                            
                            if not png_bytes:
                                continue

                            all_blocks.append(ContentBlock(
                                page_num=page_num,
                                block_type=BlockType.IMAGE,
                                bbox=bbox,
                                content="[Pending Analysis]", 
                                original_image_bytes=png_bytes
                            ))
                        except Exception as e:
                            logger.error(f"Failed to render visual on Page {page_num + 1}: {e}")
                            continue
                except Exception as e:
                    logger.warning(f"Skipping malformed block on page {page_num}: {e}")
                    continue

        doc.close()
        return all_blocks
