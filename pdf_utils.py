import io
from typing import Tuple, Dict, Any, Optional
import pypdf

def extract_pdf_data(pdf_bytes: bytes) -> Dict[str, Any]:
    """
    Extracts text, metadata, page count, detects scanned PDFs,
    and extracts page preview images where available.
    """
    try:
        reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
        page_count = len(reader.pages)
        text_content = []
        preview_image_bytes = None
        
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text() or ""
            if page_text.strip():
                text_content.append(f"--- Page {i + 1} ---\n{page_text.strip()}")
            
            # Attempt to extract first image for UI preview if present
            if preview_image_bytes is None:
                try:
                    if hasattr(page, "images") and len(page.images) > 0:
                        first_img = page.images[0]
                        preview_image_bytes = first_img.data
                except Exception:
                    pass

        full_text = "\n\n".join(text_content).strip()
        total_chars = len(full_text)
        
        # Scanned PDF detection heuristic:
        # If there are pages but less than 35 characters average per page, it's a scanned/photocopied PDF
        is_scanned = (page_count > 0 and (total_chars < (page_count * 35)))
        
        return {
            "text": full_text,
            "page_count": page_count,
            "is_scanned": is_scanned,
            "preview_image_bytes": preview_image_bytes,
            "char_count": total_chars
        }
    except Exception as e:
        return {
            "text": f"Error reading PDF content: {str(e)}",
            "page_count": 0,
            "is_scanned": True,
            "preview_image_bytes": None,
            "char_count": 0
        }

def extract_text_from_pdf(pdf_bytes: bytes) -> Tuple[str, int]:
    """
    Backwards-compatible helper: extracts text content and page count from a PDF byte stream.
    Returns (extracted_text, page_count).
    """
    data = extract_pdf_data(pdf_bytes)
    return data["text"], data["page_count"]
