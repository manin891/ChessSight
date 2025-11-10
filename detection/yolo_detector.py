# custom_fen_system/yolo_detector.py - FIXED COLUMN LOGIC
from ultralytics import YOLO
import cv2
import numpy as np
from pathlib import Path

try:
    from models.logger_config import logger
except ImportError as e:
    # Create a dummy logger if import fails
    class DummyLogger:
        def debug(self, msg): pass
        def info(self, msg): pass
        def warning(self, msg): print(f"[WARNING] {msg}")
        def error(self, msg): print(f"[ERROR] {msg}")
    logger = DummyLogger()

class YOLOChessDetector:
    
    # Constants for mapping from YOLO classes to FEN notation
    CLASS_MAPPING = {
        0: 'p', 1: 'n', 2: 'b', 3: 'r', 4: 'q', 5: 'k', 
        6: 'P', 7: 'N', 8: 'B', 9: 'R', 10: 'Q', 11: 'K' 
    }

    def __init__(self, model_path, orientation="white_bottom"):
        self.model_path = model_path
        self.model = None  # 🚀 Lazy loading
        self.is_loaded = False
        self.orientation = orientation
        
    def ensure_model_loaded(self):
        """Načíta model len keď je potrebný - LAZY LOADING"""
        if not self.is_loaded:
            try:
                logger.debug(f"Lazy loading model from: {self.model_path}")
                self.model = YOLO(self.model_path)
                self.is_loaded = True
                logger.debug("Model successfully loaded")
            except Exception as e:
                logger.error(f"Error loading model: {e}")

    def is_available(self):
        return self.is_loaded

    def detect_pieces(self, board_image):
        # 🚀 Načíta model až teraz
        self.ensure_model_loaded()
        if not self.is_loaded:
            return {}
        
        results = self.model(board_image, conf=0.7, verbose=False, imgsz=640)  # 🚀 imgsz=640 pre rýchlosť

        pieces = {}
        h, w, _ = board_image.shape
        cell_size_x = w // 8
        cell_size_y = h // 8

        for result in results:
            if result.boxes is None:
                continue
                
            for box in result.boxes:
                
                class_id = int(box.cls[0].item())
                piece_fen = self.CLASS_MAPPING.get(class_id)
                
                if not piece_fen:
                    continue
                
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
                
                center_x = (x1 + x2) // 2
                center_y = (y1 + y2) // 2

                # Conversion to Row (r) and Column (c) - r=0 is top row
                r = center_y // cell_size_y
                c = center_x // cell_size_x

                # !!! CRITICAL FIX: NO COLUMN FLIPPING for black_bottom !!!
                # Column flipping is now handled in FEN converter if needed
                # For both orientations, keep columns as detected
                
                # Verify coordinates are valid
                if 0 <= r < 8 and 0 <= c < 8:
                    pieces[(r, c)] = piece_fen
                    
        logger.debug(f"Total detected pieces: {len(pieces)}")
        return pieces