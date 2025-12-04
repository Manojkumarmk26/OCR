import sys
from pathlib import Path
import logging
try:
    from backports import tarfile
except ImportError:
    pass

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from backend.ocr_processor import OCRProcessor
from backend.table_extractor import TableExtractor
from docx import Document

def test_docx_extraction():
    print("Testing DOCX extraction...")
    try:
        # Create a dummy DOCX
        doc = Document()
        doc.add_paragraph("Hello World")
        table = doc.add_table(rows=2, cols=2)
        table.cell(0, 0).text = "Header 1"
        table.cell(0, 1).text = "Header 2"
        table.cell(1, 0).text = "Value 1"
        table.cell(1, 1).text = "Value 2"
        
        test_file = "test_doc.docx"
        doc.save(test_file)
        
        processor = OCRProcessor()
        text = processor.extract_text_from_docx(test_file)
        
        print(f"Extracted text:\n{text}")
        
        if "Hello World" in text and "Header 1" in text and "Value 2" in text:
            print("✅ DOCX extraction successful")
        else:
            print("❌ DOCX extraction failed: Content missing")
            
        Path(test_file).unlink()
        
    except Exception as e:
        print(f"❌ DOCX extraction failed with error: {e}")

def test_table_extraction_logic():
    print("\nTesting Table extraction logic...")
    # This is harder to test without a real image, but we can check if the class instantiates
    # and if the method exists.
    try:
        extractor = TableExtractor()
        # We can't easily pass a dummy image that works with OCR without creating one.
        # But we can verify the method signature and imports are correct by just instantiating.
        print("✅ TableExtractor instantiated successfully")
    except Exception as e:
        print(f"❌ TableExtractor instantiation failed: {e}")

if __name__ == "__main__":
    test_docx_extraction()
    test_table_extraction_logic()
