from functools import lru_cache
from io import BytesIO
from threading import Lock
from PIL import Image, ImageOps
import numpy as np

lock = Lock()  # PDFium and the shared OCR engine require serialized access.

@lru_cache(maxsize=1)
def reader():
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR()

def recognize(image):
    image.thumbnail((2200, 2200))
    rows, _ = reader()(np.asarray(image.convert("RGB"))[:, :, ::-1].copy())
    return "\n".join(row[1] for row in rows or [])

def extract(data, filename):
    if len(data) > 10 * 1024**2:
        raise ValueError("Choose a file under 10 MB.")
    with lock:
        if not filename.lower().endswith(".pdf"):
            with Image.open(BytesIO(data), formats=["PNG", "JPEG"]) as image:
                if image.width * image.height > 20000000:
                    raise ValueError("Resize the image to under 20 megapixels.")
                return recognize(ImageOps.exif_transpose(image)), []
        import pypdfium2 as pdf
        pages, missing = [], []
        with pdf.PdfDocument(data) as doc:
            if len(doc) > 10:
                raise ValueError("Split the PDF into files of up to 10 pages.")
            for i in range(len(doc)):
                page = doc[i]
                try:
                    content = page.get_textpage().get_text_bounded().strip()
                    if len(content) < 30:
                        scale = min(3, 2200 / max(page.get_size()))
                        content = recognize(page.render(scale=scale).to_pil()) or content
                    if not content:
                        missing.append(i + 1)
                    pages.append(content)
                finally:
                    page.close()
        return "\n\n".join(pages), missing
