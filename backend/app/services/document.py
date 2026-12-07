from pathlib import Path
from io import BytesIO
import fitz
from PIL import Image

class DocumentError(ValueError):
    pass

ALLOWED = {"application/pdf", "image/jpeg", "image/png"}

def inspect_document(data: bytes, filename: str, content_type: str, max_pages: int):
    if not data:
        raise DocumentError("The uploaded file is empty.")
    suffix = Path(filename).suffix.lower()
    if suffix not in {".pdf", ".jpg", ".jpeg", ".png"}:
        raise DocumentError("Unsupported file type. Upload PDF, JPG or PNG.")
    if suffix == ".pdf":
        if not data.startswith(b"%PDF-"):
            raise DocumentError("The file extension says PDF, but its signature is invalid.")
        try:
            doc = fitz.open(stream=data, filetype="pdf")
            if doc.is_encrypted:
                raise DocumentError("Password-protected PDFs are not supported in this prototype.")
            if len(doc) > max_pages:
                raise DocumentError(f"This PDF has {len(doc)} pages; the current limit is {max_pages}.")
            pages = []
            text_parts = []
            for index, page in enumerate(doc):
                text = page.get_text("text").strip()
                text_parts.append(f"--- PAGE {index + 1} ---\n{text}")
                # A smaller 120 DPI render keeps vision requests within sensible limits.
                pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
                pages.append({"page": index + 1, "text": text, "image": pix.tobytes("png")})
            return "application/pdf", "\n\n".join(text_parts), pages
        except DocumentError:
            raise
        except Exception as exc:
            raise DocumentError(f"Could not read PDF: {exc}") from exc
    try:
        image = Image.open(BytesIO(data)).convert("RGB")
        if image.width < 40 or image.height < 40:
            raise DocumentError("Image dimensions are too small to read.")
        buf = BytesIO()
        image.save(buf, format="PNG")
        return "image/png", "", [{"page": 1, "text": "", "image": buf.getvalue()}]
    except DocumentError:
        raise
    except Exception as exc:
        raise DocumentError("The uploaded image could not be decoded.") from exc

def maybe_ocr(pages: list[dict]) -> tuple[str, bool]:
    """Optional local OCR. Returns (text, used_ocr); missing dependency is non-fatal."""
    if not any(len(p.get("text", "").strip()) < 40 for p in pages):
        return "", False
    try:
        from rapidocr_onnxruntime import RapidOCR
        import numpy as np
        engine = RapidOCR()
        output = []
        for page in pages:
            if len(page.get("text", "").strip()) >= 40:
                continue
            image = Image.open(BytesIO(page["image"])).convert("RGB")
            result, _ = engine(np.array(image))
            lines = [row[1] for row in (result or []) if len(row) > 1]
            if lines:
                output.append(f"--- OCR PAGE {page['page']} ---\n" + "\n".join(lines))
        return "\n\n".join(output), True
    except ImportError:
        return "", False
    except Exception:
        return "", False
