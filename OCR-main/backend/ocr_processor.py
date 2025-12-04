import easyocr
from pathlib import Path
from PIL import Image
import numpy as np
import fitz  # PyMuPDF
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OCRProcessor:
    def __init__(self):
        self.reader = easyocr.Reader(['en'])

    def extract_text_from_image(self, image_path):
        try:
            result = self.reader.readtext(str(image_path), detail=0)
            return "\n".join(result)
        except Exception as e:
            logger.error(f"OCR error: {e}")
            return ""

    def extract_text_from_pdf(self, pdf_path):
        """Extract text from PDF using PyMuPDF + EasyOCR"""
        try:
            doc = fitz.open(pdf_path)
            output = ""

            for page_num, page in enumerate(doc, 1):
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
                img_path = f"page_{page_num}.png"
                pix.save(img_path)

                text = self.extract_text_from_image(img_path)
                if text.strip():
                    output += f"{text}\n\n--- Page {page_num} ---\n\n"

                Path(img_path).unlink(missing_ok=True)

            return output.strip()

        except Exception as e:
            logger.error(f"PDF OCR error: {e}")
            return ""

    def extract_text_from_docx(self, docx_path):
        try:
            from docx import Document
            doc = Document(docx_path)
            text = []
            for para in doc.paragraphs:
                if para.text.strip():
                    text.append(para.text.strip())
            return "\n".join(text)
        except Exception as e:
            logger.error(f"DOCX error: {e}")
            return ""
