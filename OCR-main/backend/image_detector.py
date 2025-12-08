import cv2
import numpy as np
from pathlib import Path
from typing import List, Dict, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ImageDetector:
    """Detect and extract visual elements (charts, diagrams, flowcharts) from images"""
    
    def __init__(self, min_area=5000, max_area=500000):
        """
        Initialize image detector
        
        Args:
            min_area: Minimum contour area to consider (filters out small text)
            max_area: Maximum contour area to consider (filters out full image)
        """
        self.min_area = min_area
        self.max_area = max_area
    
    def detect_visual_elements(self, image_path: Path, output_dir: Path, result_id: str) -> List[Dict]:
        """
        Detect and extract visual elements from an image
        
        Args:
            image_path: Path to the input image
            output_dir: Directory to save cropped images
            result_id: Unique identifier for this result
            
        Returns:
            List of dictionaries containing image metadata
        """
        try:
            # Read image
            img = cv2.imread(str(image_path))
            if img is None:
                logger.error(f"Failed to read image: {image_path}")
                return []
            
            # Create output directory if it doesn't exist
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Convert to grayscale
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Apply Gaussian blur to reduce noise
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            
            # Apply adaptive thresholding to detect shapes
            thresh = cv2.adaptiveThreshold(
                blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                cv2.THRESH_BINARY_INV, 11, 2
            )
            
            # Apply morphological operations to connect nearby elements
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
            morph = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel, iterations=2)
            
            # Find contours
            contours, _ = cv2.findContours(
                morph, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            
            detected_elements = []
            element_count = 0
            
            # Process each contour
            for idx, contour in enumerate(contours):
                area = cv2.contourArea(contour)
                
                # Filter by area (ignore too small or too large)
                if area < self.min_area or area > self.max_area:
                    continue
                
                # Get bounding rectangle
                x, y, w, h = cv2.boundingRect(contour)
                
                # Filter by aspect ratio and size to avoid text blocks
                aspect_ratio = w / h if h > 0 else 0
                
                # Skip very thin rectangles (likely text lines)
                if aspect_ratio > 10 or aspect_ratio < 0.1:
                    continue
                
                # Skip very small elements (likely noise)
                if w < 30 or h < 30:
                    continue
                
                # Add padding around the element
                padding = 15
                x_start = max(0, x - padding)
                y_start = max(0, y - padding)
                x_end = min(img.shape[1], x + w + padding)
                y_end = min(img.shape[0], y + h + padding)
                
                # Crop the element
                cropped = img[y_start:y_end, x_start:x_end]
                
                # Determine element type based on shape characteristics
                element_type = self._classify_element(contour, aspect_ratio)
                
                # Calculate confidence based on contour properties
                confidence = self._calculate_confidence(contour, area, aspect_ratio)
                
                # Save cropped image
                element_count += 1
                image_filename = f"{result_id}_element_{element_count}.png"
                image_save_path = output_dir / image_filename
                cv2.imwrite(str(image_save_path), cropped)
                
                # Store metadata
                detected_elements.append({
                    "image_path": str(image_save_path),
                    "image_filename": image_filename,
                    "image_type": element_type,
                    "position": {
                        "x": int(x),
                        "y": int(y),
                        "width": int(w),
                        "height": int(h)
                    },
                    "confidence": float(confidence)
                })
                
                logger.info(f"Detected {element_type} at ({x}, {y}) with size {w}x{h}")
            
            logger.info(f"Detected {len(detected_elements)} visual elements")
            return detected_elements
            
        except Exception as e:
            logger.error(f"Error detecting visual elements: {e}")
            return []
    
    def _classify_element(self, contour, aspect_ratio: float) -> str:
        """
        Classify the type of visual element based on shape characteristics
        
        Args:
            contour: OpenCV contour
            aspect_ratio: Width/height ratio
            
        Returns:
            Element type as string
        """
        # Approximate the contour to a polygon
        peri = cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, 0.04 * peri, True)
        
        # Count vertices
        vertices = len(approx)
        
        # Classify based on shape
        if vertices > 8:
            # Many vertices - likely a circle or complex shape
            return "chart"  # Could be pie chart or circular diagram
        elif vertices >= 4 and vertices <= 8:
            if 0.8 <= aspect_ratio <= 1.2:
                return "diagram"  # Square-ish shapes
            else:
                return "flowchart"  # Rectangular shapes
        elif vertices == 3:
            return "diagram"  # Triangle
        else:
            return "unknown"
    
    def _calculate_confidence(self, contour, area: float, aspect_ratio: float) -> float:
        """
        Calculate confidence score for detected element
        
        Args:
            contour: OpenCV contour
            area: Contour area
            aspect_ratio: Width/height ratio
            
        Returns:
            Confidence score between 0 and 1
        """
        # Start with base confidence
        confidence = 0.5
        
        # Increase confidence for larger elements
        if area > 20000:
            confidence += 0.2
        elif area > 10000:
            confidence += 0.1
        
        # Increase confidence for reasonable aspect ratios
        if 0.3 <= aspect_ratio <= 3.0:
            confidence += 0.2
        
        # Check contour solidity (area / convex hull area)
        hull = cv2.convexHull(contour)
        hull_area = cv2.contourArea(hull)
        if hull_area > 0:
            solidity = area / hull_area
            if solidity > 0.7:  # More solid shapes are likely diagrams
                confidence += 0.1
        
        return min(confidence, 1.0)
    
    def extract_from_pdf_page(self, page_image_path: Path, output_dir: Path, 
                              result_id: str, page_num: int) -> List[Dict]:
        """
        Extract visual elements from a PDF page image
        
        Args:
            page_image_path: Path to the PDF page image
            output_dir: Directory to save cropped images
            result_id: Unique identifier for this result
            page_num: Page number
            
        Returns:
            List of dictionaries containing image metadata
        """
        elements = self.detect_visual_elements(page_image_path, output_dir, 
                                               f"{result_id}_page{page_num}")
        
        # Add page number to metadata
        for element in elements:
            element["page"] = page_num
        
        return elements
