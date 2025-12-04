from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
import shutil
import time
import json
from datetime import datetime
import re  # NEW: for safe result_id generation

from backend.config import UPLOAD_DIR, RESULTS_DIR, ALLOWED_EXTENSIONS
from backend.models import ExtractionResult
from backend.ocr_processor import OCRProcessor
from backend.table_extractor import TableExtractor
from backend.text_processor import TextProcessor

app = FastAPI(title="DocVision API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ocr_processor = OCRProcessor()
table_extractor = TableExtractor()
text_processor = TextProcessor()


@app.post("/api/upload")
async def upload_document(file: UploadFile = File(...)):
    """Upload and process document"""
    try:
        start_time = time.time()
        file_ext = Path(file.filename).suffix.lower()

        # Validate file type
        if file_ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail="File type not supported")

        # Save uploaded file
        file_path = UPLOAD_DIR / file.filename
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # -----------------------------
        # SAFE RESULT ID (FIX EXPORT 404)
        # -----------------------------
        original_stem = Path(file.filename).stem
        safe_id = re.sub(r'[^a-zA-Z0-9_]+', '_', original_stem)
        result_id = safe_id

        # OCR extraction
        if file_ext == ".pdf":
            text_content = ocr_processor.extract_text_from_pdf(file_path)
        elif file_ext == ".docx":
            text_content = ocr_processor.extract_text_from_docx(file_path)
        else:
            text_content = ocr_processor.extract_text_from_image(file_path)

        text_content = text_processor.clean_text(text_content)

        # Extract tables
        tables = table_extractor.extract_tables_from_image(file_path)

        # Summary
        summary = text_processor.generate_summary(text_content)

        processing_time = time.time() - start_time

        result = ExtractionResult(
            filename=file.filename,
            text_content=text_content,
            tables=tables,
            summary=summary,
            processing_time=processing_time
        )

        # Save result JSON (uses safe result_id)
        result_file = RESULTS_DIR / f"{result_id}_result.json"
        with open(result_file, "w", encoding="utf-8") as f:
            json.dump(result.dict(), f, indent=2, ensure_ascii=False)

        return {
            "status": "success",
            "data": result.dict(),
            "result_id": result_id
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/export/{result_id}/{format}")
async def export_result(result_id: str, format: str):
    """Export extracted data in TXT, CSV, JSON, PDF, DOCX formats"""
    try:
        result_file = RESULTS_DIR / f"{result_id}_result.json"

        if not result_file.exists():
            raise HTTPException(status_code=404, detail="Result not found")

        with open(result_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        text = data["text_content"]
        summary = data.get("summary", "")

        # ---------- TXT ----------
        if format == "txt":
            txt_content = (
                f"{'='*60}\n"
                f"DOCUMENT REPORT\n"
                f"{'='*60}\n"
                f"Filename: {data['filename']}\n"
                f"Processing Time: {data['processing_time']:.2f} sec\n"
                f"Exported: {datetime.now()}\n"
                f"{'-'*60}\n\n"
                f"TEXT:\n{text}\n\n"
                f"{'-'*60}\nSUMMARY:\n{summary}\n"
            )
            export_path = RESULTS_DIR / f"{result_id}.txt"
            with open(export_path, "w", encoding="utf-8") as f:
                f.write(txt_content)

            return FileResponse(export_path, media_type="text/plain")

        # ---------- CSV ----------
        elif format == "csv":
            import csv

            export_path = RESULTS_DIR / f"{result_id}.csv"
            with open(export_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Field", "Value"])
                writer.writerow(["Filename", data["filename"]])
                writer.writerow(["Processing Time (s)", data["processing_time"]])
                writer.writerow([])
                writer.writerow(["Full Text"])
                for line in text.split("\n"):
                    writer.writerow([line])

            return FileResponse(export_path, media_type="text/csv")

        # ---------- JSON ----------
        elif format == "json":
            export_path = RESULTS_DIR / f"{result_id}.json"
            with open(export_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

            return FileResponse(export_path, media_type="application/json")

        # ---------- PDF ----------
        elif format == "pdf":
            from reportlab.pdfgen import canvas
            from reportlab.lib.pagesizes import letter
            from reportlab.lib.utils import simpleSplit

            export_path = RESULTS_DIR / f"{result_id}.pdf"
            c = canvas.Canvas(str(export_path), pagesize=letter)
            width, height = letter

            y_position = height - 50
            c.setFont("Helvetica-Bold", 14)
            c.drawString(40, y_position, "DOCUMENT EXTRACTION REPORT")
            y_position -= 30

            c.setFont("Helvetica", 10)
            c.drawString(40, y_position, f"Filename: {data['filename']}")
            y_position -= 20
            c.drawString(40, y_position, f"Processing Time: {data['processing_time']:.2f} sec")
            y_position -= 40

            c.setFont("Helvetica-Bold", 12)
            c.drawString(40, y_position, "EXTRACTED TEXT:")
            y_position -= 20

            c.setFont("Helvetica", 9)
            for line in text.split("\n"):
                if y_position < 50:
                    c.showPage()
                    y_position = height - 50
                    c.setFont("Helvetica", 9)
                
                # Handle long lines
                wrapped_lines = simpleSplit(line if line else " ", "Helvetica", 9, width - 80)
                for wrapped_line in wrapped_lines:
                    if y_position < 50:
                        c.showPage()
                        y_position = height - 50
                        c.setFont("Helvetica", 9)
                    c.drawString(40, y_position, wrapped_line)
                    y_position -= 12

            if y_position < 100:
                c.showPage()
                y_position = height - 50

            y_position -= 20
            c.setFont("Helvetica-Bold", 12)
            c.drawString(40, y_position, "SUMMARY:")
            y_position -= 20

            c.setFont("Helvetica", 9)
            for line in summary.split("\n"):
                if y_position < 50:
                    c.showPage()
                    y_position = height - 50
                    c.setFont("Helvetica", 9)
                
                wrapped_lines = simpleSplit(line if line else " ", "Helvetica", 9, width - 80)
                for wrapped_line in wrapped_lines:
                    if y_position < 50:
                        c.showPage()
                        y_position = height - 50
                        c.setFont("Helvetica", 9)
                    c.drawString(40, y_position, wrapped_line)
                    y_position -= 12

            c.save()
            return FileResponse(export_path, media_type="application/pdf")

        # ---------- DOCX ----------
        elif format == "docx":
            from docx import Document

            export_path = RESULTS_DIR / f"{result_id}.docx"
            doc = Document()
            
            doc.add_heading("Document Extraction Report", 0)
            doc.add_paragraph(f"Filename: {data['filename']}")
            doc.add_paragraph(f"Processing Time: {data['processing_time']:.2f} seconds")
            doc.add_paragraph("")

            doc.add_heading("Extracted Text", level=1)
            for line in text.split("\n"):
                doc.add_paragraph(line if line else "")

            doc.add_heading("Summary", level=1)
            doc.add_paragraph(summary)

            doc.save(export_path)
            return FileResponse(
                export_path,
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            )

        else:
            raise HTTPException(status_code=400, detail="Invalid export format")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/results/{result_id}")
async def get_result(result_id: str):
    """Fetch processed result"""
    try:
        result_file = RESULTS_DIR / f"{result_id}_result.json"
        if not result_file.exists():
            raise HTTPException(status_code=404, detail="Result not found")

        with open(result_file, "r", encoding="utf-8") as f:
            return {"status": "success", "data": json.load(f)}

    except:
        raise HTTPException(status_code=404, detail="Result not found")


@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
