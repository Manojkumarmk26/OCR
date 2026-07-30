# 🔍 Production OCR & Document Text Extraction Pipeline

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-Computer--Vision-green.svg)](https://opencv.org/)
[![PaddleOCR](https://img.shields.io/badge/PaddleOCR-Text--Extraction-red.svg)](https://github.com/PaddlePaddle/PaddleOCR)

An advanced Optical Character Recognition (OCR) pipeline designed to extract structured text from noisy scans, receipts, invoices, and complex document layouts using **OpenCV preprocessing**, **PaddleOCR**, and **EasyOCR**.

---

## 🌟 Key Capabilities

- 🖼️ **Image Preprocessing**: Adaptive thresholding, deskewing, noise reduction, and contrast enhancement.
- 📝 **Multilingual Text Detection**: Detects and extracts text across multi-lingual documents.
- 📐 **Bounding Box & Layout Analysis**: Preserves structural layout, line breaks, and spatial positioning.
- ⚡ **Batch Processing**: Process hundreds of images/PDFs concurrently.

---

## 🚀 Usage

```bash
python ocr_pipeline.py --input ./sample_documents --output ./extracted_results --viz
```
