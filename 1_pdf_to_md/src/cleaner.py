import fitz
from collections import defaultdict
from typing import List, Dict, Any
from .types import BoundingBox
import difflib

class LayoutCleaner:
    def __init__(self, tolerance: float = 0.10):
        self.tolerance = tolerance # Top/Bottom 10% to scan
        self.exclusion_zones: List[BoundingBox] = []

    def _is_similar(self, a: str, b: str, threshold: float = 0.85) -> bool:
        """
        Checks if two strings are similar using SequenceMatcher (Levenshtein-like).
        Increased threshold to 0.85 to avoid false positives.
        """
        # Quick length check optimization
        if abs(len(a) - len(b)) / max(len(a), len(b) or 1) > (1 - threshold):
            return False
        return difflib.SequenceMatcher(None, a, b).ratio() >= threshold

    def analyze_structure(self, doc: fitz.Document, sample_size: int = 5):
        """
        Analyzes the first `sample_size` pages to find repeating headers/footers.
        Populates self.exclusion_zones.
        """
        pages_to_scan = min(len(doc), sample_size)
        if pages_to_scan < 2:
            return # Not enough pages to establish a pattern

        # Store potential header/footer candidates per page: {page_num: [(text, bbox)]}
        page_candidates = defaultdict(list)

        for page_num in range(pages_to_scan):
            page = doc[page_num]
            height = page.rect.height
            
            try:
                blocks = page.get_text("dict")["blocks"]
            except Exception:
                continue # Skip problematic pages
            
            for block in blocks:
                if "lines" not in block: continue 
                
                # Flatten text
                text = " ".join([span["text"] for line in block["lines"] for span in line["spans"]]).strip()
                
                # REMOVED: if len(text) < 4: continue
                # Reason: Superscript numbers are small (len < 4) but are crucial content,
                # not necessarily noise. We should rely on position and repetition, not length.

                bbox = block["bbox"] # [x0, y0, x1, y1]
                y0, y1 = bbox[1], bbox[3]

                # Check if in danger zone (top X% or bottom X%)
                is_header = y0 < (height * self.tolerance)
                is_footer = y1 > (height * (1 - self.tolerance))

                if is_header or is_footer:
                    page_candidates[page_num].append((text, bbox))

        # Compare candidates across pages
        # Strategy: Accumulate all patterns and count occurrences
        
        patterns: List[Dict[str, Any]] = [] # [{"text": "foo", "rects": [...], "count": 1}]

        for p_num in range(pages_to_scan):
            for text, bbox in page_candidates[p_num]:
                found_match = False
                for pattern in patterns:
                    if self._is_similar(text, pattern["text"]):
                        pattern["rects"].append(bbox)
                        pattern["count"] += 1
                        found_match = True
                        break
                
                if not found_match:
                    patterns.append({
                        "text": text,
                        "rects": [bbox],
                        "count": 1
                    })

        # Filter for repeating patterns
        # Must appear in significant portion of scanned pages
        threshold_count = max(2, int(pages_to_scan * 0.6))
        
        for pattern in patterns:
            if pattern["count"] >= threshold_count:
                rects = pattern["rects"]
                # Create a union rect for safety
                x0 = min(r[0] for r in rects)
                y0 = min(r[1] for r in rects)
                x1 = max(r[2] for r in rects)
                y1 = max(r[3] for r in rects)
                
                self.exclusion_zones.append(BoundingBox(x0=x0, y0=y0, x1=x1, y1=y1))

    def is_excluded(self, bbox: BoundingBox) -> bool:
        """
        Checks if a block falls effectively inside a known header/footer zone.
        """
        center_x = (bbox.x0 + bbox.x1) / 2
        center_y = (bbox.y0 + bbox.y1) / 2

        for zone in self.exclusion_zones:
            # Check if center is in zone
            if (zone.x0 <= center_x <= zone.x1) and (zone.y0 <= center_y <= zone.y1):
                return True
        return False
