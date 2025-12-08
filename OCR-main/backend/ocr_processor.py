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
        """Extract text from image while preserving layout"""
        try:
            # Get detailed results with bounding boxes
            results = self.reader.readtext(str(image_path), detail=1)
            
            if not results:
                return ""
            
            # Sort results by vertical position (top to bottom)
            # Group text elements by approximate line (within 20 pixels vertically)
            lines = []
            current_line = []
            current_y = None
            
            # Sort by y-coordinate first
            sorted_results = sorted(results, key=lambda x: x[0][0][1])
            
            for bbox, text, conf in sorted_results:
                # Get y-coordinate of top-left corner
                y = bbox[0][1]
                
                # If this is a new line (y differs by more than 20 pixels)
                if current_y is None or abs(y - current_y) > 20:
                    if current_line:
                        # Sort current line by x-coordinate (left to right)
                        current_line.sort(key=lambda x: x[0][0][0])
                        lines.append(current_line)
                    current_line = [(bbox, text, conf)]
                    current_y = y
                else:
                    current_line.append((bbox, text, conf))
            
            # Add the last line
            if current_line:
                current_line.sort(key=lambda x: x[0][0][0])
                lines.append(current_line)
            
            # Build output text with proper spacing
            output_lines = []
            for line in lines:
                line_text = " ".join([text for _, text, _ in line])
                output_lines.append(line_text)
            
            return "\n".join(output_lines)
            
        except Exception as e:
            logger.error(f"OCR error: {e}")
            return ""

    def extract_text_from_pdf(self, pdf_path, save_page_images=False, output_dir=None):
        """
        Extract text from PDF using PyMuPDF + EasyOCR
        
        Args:
            pdf_path: Path to PDF file
            save_page_images: If True, save page images for visual element detection
            output_dir: Directory to save page images (required if save_page_images=True)
            
        Returns:
            If save_page_images=False: text content string
            If save_page_images=True: tuple of (text content, list of page image paths)
        """
        try:
            doc = fitz.open(pdf_path)
            output = ""
            page_images = []

            for page_num, page in enumerate(doc, 1):
                # Render at 1.5x scale for better balance between quality and detection
                pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5))
                
                if save_page_images and output_dir:
                    # Save page image for visual element detection
                    img_path = output_dir / f"pdf_page_{page_num}.png"
                    pix.save(str(img_path))
                    page_images.append(img_path)
                else:
                    # Temporary image for OCR only
                    img_path = f"page_{page_num}.png"
                    pix.save(img_path)

                text = self.extract_text_from_image(img_path)
                if text.strip():
                    output += f"{text}\n\n--- Page {page_num} ---\n\n"

                # Delete temporary file if not saving
                if not save_page_images:
                    Path(img_path).unlink(missing_ok=True)

            if save_page_images:
                return output.strip(), page_images
            return output.strip()

        except Exception as e:
            logger.error(f"PDF OCR error: {e}")
            if save_page_images:
                return "", []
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
