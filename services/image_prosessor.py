"""
Image processing service for PMK symptom detection
"""

import cv2
import numpy as np
from PIL import Image
import io
import base64
import time
from typing import Tuple, List, Dict, Optional
import logging

logger = logging.getLogger(__name__)

class PMKImageProcessor:
    """Image processor for detecting PMK symptoms in cattle images"""
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.image_size = self.config.get('image_size', (800, 800))
        self.detection_threshold = self.config.get('detection_threshold', 0.6)
        
        # Color ranges for symptom detection
        self.red_ranges = [
            (np.array([0, 70, 50]), np.array([10, 255, 255])),    # Lower red
            (np.array([170, 70, 50]), np.array([180, 255, 255]))  # Upper red
        ]
        
        self.white_range = (np.array([0, 0, 200]), np.array([180, 30, 255]))  # Saliva/foam
    
    def process_image(self, image_bytes: bytes) -> Tuple[Optional[bytes], List[str], str]:
        """
        Process image and detect PMK symptoms
        
        Args:
            image_bytes: Raw image bytes
            
        Returns:
            Tuple of (processed_image_bytes, detected_symptom_ids, analysis_result)
        """
        start_time = time.time()
        
        try:
            # Convert bytes to numpy array
            nparr = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if img is None:
                return None, [], "Gagal membaca gambar"
            
            # Store original for processing
            original_img = img.copy()
            
            # Resize for consistency
            height, width = img.shape[:2]
            if height > self.image_size[0] or width > self.image_size[1]:
                img = cv2.resize(img, self.image_size)
            
            # Perform symptom detection
            detected_symptoms, analysis_messages = self._detect_symptoms(img)
            
            # Create visualization
            processed_img = self._create_visualization(original_img, detected_symptoms)
            
            # Convert to bytes
            _, buffer = cv2.imencode('.jpg', processed_img)
            processed_bytes = buffer.tobytes()
            
            # Create analysis summary
            processing_time = time.time() - start_time
            analysis_summary = self._generate_summary(analysis_messages, detected_symptoms, processing_time)
            
            return processed_bytes, detected_symptoms, analysis_summary
            
        except Exception as e:
            logger.error(f"Error processing image: {str(e)}", exc_info=True)
            return None, [], f"Error: {str(e)}"
    
    def _detect_symptoms(self, img: np.ndarray) -> Tuple[List[str], List[str]]:
        """Detect PMK symptoms from image"""
        detected_symptoms = []
        analysis_messages = []
        
        # Convert to HSV for color detection
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        
        # 1. Detect red areas (inflammation/lesions)
        red_masks = []
        for lower, upper in self.red_ranges:
            mask = cv2.inRange(hsv, lower, upper)
            red_masks.append(mask)
        
        red_mask = cv2.bitwise_or(red_masks[0], red_masks[1]) if red_masks else np.zeros_like(red_masks[0])
        
        # Calculate red area percentage
        red_area = np.sum(red_mask > 0)
        total_area = img.shape[0] * img.shape[1]
        red_percentage = (red_area / total_area) * 100
        
        if red_percentage > 1.0:  # More than 1% red area
            detected_symptoms.append("G02")  # Mouth lesions
            detected_symptoms.append("G03")  # Gum lesions
            analysis_messages.append(f"Area inflamasi terdeteksi: {red_percentage:.2f}%")
        
        # 2. Edge detection for lesion contours
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (7, 7), 0)
        edges = cv2.Canny(blurred, 30, 100)
        
        # Find contours
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        large_contours = [c for c in contours if cv2.contourArea(c) > 100]
        
        if len(large_contours) > 5:
            detected_symptoms.append("G05")  # Hoof lesions
            analysis_messages.append(f"{len(large_contours)} lesi terdeteksi")
        
        # 3. Detect excessive salivation (mouth area analysis)
        height, width = img.shape[:2]
        mouth_region = img[int(height*0.6):height, int(width*0.3):int(width*0.7)]
        
        if mouth_region.size > 0:
            mouth_hsv = cv2.cvtColor(mouth_region, cv2.COLOR_BGR2HSV)
            saliva_mask = cv2.inRange(mouth_hsv, *self.white_range)
            
            if np.sum(saliva_mask) > 500:
                detected_symptoms.append("G06")  # Excessive salivation
                analysis_messages.append("Deteksi air liur berlebihan")
        
        # Remove duplicates
        detected_symptoms = list(set(detected_symptoms))
        
        return detected_symptoms, analysis_messages
    
    def _create_visualization(self, img: np.ndarray, symptoms: List[str]) -> np.ndarray:
        """Create visualization of detected symptoms"""
        processed_img = img.copy()
        height, width = img.shape[:2]
        
        # Only process if we have symptoms
        if not symptoms:
            # Add "No symptoms detected" text
            cv2.putText(processed_img, "Tidak ada gejala terdeteksi", 
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            return processed_img
        
        # Convert to HSV for symptom highlighting
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        
        # Highlight different symptoms
        if "G02" in symptoms or "G03" in symptoms or "G04" in symptoms:
            # Highlight mouth area inflammation
            for lower, upper in self.red_ranges:
                mask = cv2.inRange(hsv, lower, upper)
                # Create red overlay for inflammation
                overlay = np.zeros_like(processed_img)
                overlay[mask > 0] = [0, 0, 255]  # Red color
                cv2.addWeighted(processed_img, 0.7, overlay, 0.3, 0, processed_img)
        
        if "G05" in symptoms:
            # Add hoof lesion markers
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            blurred = cv2.GaussianBlur(gray, (7, 7), 0)
            edges = cv2.Canny(blurred, 30, 100)
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            cv2.drawContours(processed_img, contours, -1, (0, 255, 0), 2)  # Green contours
        
        # Add grid for analysis reference
        grid_color = (100, 100, 100)
        for i in range(1, 3):
            cv2.line(processed_img, (0, i*height//3), (width, i*height//3), grid_color, 1)
            cv2.line(processed_img, (i*width//3, 0), (i*width//3, height), grid_color, 1)
        
        # Add analysis information text
        y_offset = 30
        cv2.putText(processed_img, f"Gejala Terdeteksi: {len(symptoms)}", 
                   (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
        
        # Add symptom indicators
        symptom_texts = []
        if "G02" in symptoms or "G03" in symptoms:
            symptom_texts.append("Mulut")
        if "G05" in symptoms:
            symptom_texts.append("Kuku")
        if "G06" in symptoms:
            symptom_texts.append("Air Liur")
        
        if symptom_texts:
            y_offset += 30
            cv2.putText(processed_img, f"Lokasi: {', '.join(symptom_texts)}", 
                       (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
        
        # Add timestamp
        y_offset += 30
        cv2.putText(processed_img, f"Waktu: {time.strftime('%H:%M:%S')}", 
                   (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 100, 100), 1)
        
        return processed_img
    
    def _generate_summary(self, messages: List[str], symptoms: List[str], processing_time: float) -> str:
        """Generate analysis summary"""
        if not messages and not symptoms:
            return "Tidak ditemukan gejala visual yang signifikan"
        
        summary_parts = []
        
        if messages:
            summary_parts.append(" | ".join(messages))
        
        if symptoms:
            symptom_names = self._map_symptom_names(symptoms)
            if symptom_names:
                summary_parts.append(f"Gejala: {', '.join(symptom_names)}")
        
        summary_parts.append(f"Waktu pemrosesan: {processing_time:.2f} detik")
        
        return " | ".join(summary_parts)
    
    def _map_symptom_names(self, symptom_ids: List[str]) -> List[str]:
        """Map symptom IDs to names"""
        symptom_map = {
            "G01": "Demam",
            "G02": "Lepuh Mulut",
            "G03": "Lepuh Gusi",
            "G04": "Lepuh Moncong",
            "G05": "Luka Kuku",
            "G06": "Air Liur",
            "G07": "Nafsu Makan Turun",
            "G08": "Produksi Susu Turun",
            "G09": "Kepincangan",
            "G10": "Gemetar",
            "G11": "Luka Puting",
            "G12": "Berat Badan Turun"
        }
        
        return [symptom_map.get(sid, sid) for sid in symptom_ids]
    
    def bytes_to_base64(self, image_bytes: bytes) -> str:
        """Convert image bytes to base64 string"""
        return base64.b64encode(image_bytes).decode('utf-8')
    
    def base64_to_bytes(self, base64_string: str) -> bytes:
        """Convert base64 string to image bytes"""
        return base64.b64decode(base64_string)
    
    def validate_image(self, image_bytes: bytes, max_size: int = 5 * 1024 * 1024) -> Tuple[bool, str]:
        """Validate image before processing"""
        if len(image_bytes) > max_size:
            return False, f"Ukuran gambar melebihi {max_size // 1024 // 1024}MB"
        
        try:
            # Try to decode as image
            nparr = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if img is None:
                return False, "Format gambar tidak valid"
            
            # Check dimensions
            height, width = img.shape[:2]
            if height < 100 or width < 100:
                return False, "Gambar terlalu kecil (minimum 100x100 piksel)"
            
            return True, "Gambar valid"
            
        except Exception as e:
            return False, f"Error validasi: {str(e)}"