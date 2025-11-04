# custom_fen_system/yolo_detector.py - UPRAVENÁ LOGIKA PRE STĹPCE A __init__
from ultralytics import YOLO
import cv2
import numpy as np
from pathlib import Path

class YOLOChessDetector:
    
    # Konštanty pre mapping z YOLO tried na FEN notáciu
    CLASS_MAPPING = {
        0: 'p', 1: 'n', 2: 'b', 3: 'r', 4: 'q', 5: 'k', 
        6: 'P', 7: 'N', 8: 'B', 9: 'R', 10: 'Q', 11: 'K' 
    }

    def __init__(self, model_path, orientation="white_bottom"): # KRITICKÉ: Pridanie orientation
        self.model_path = model_path
        self.model = None
        self.is_loaded = False
        self.orientation = orientation # Ukladáme orientáciu
        
        try:
            print(f"[YOLO] Načítavam model z: {model_path}")
            self.model = YOLO(self.model_path)
            self.is_loaded = True
            print("[YOLO] ✓ Model úspešne načítaný.")
        except Exception as e:
            print(f"[YOLO ERROR] Chyba pri načítaní modelu: {e}")

    def is_available(self):
        return self.is_loaded

    def detect_pieces(self, board_image):
        if not self.is_loaded:
            return {}
        
        results = self.model(board_image, conf=0.7, verbose=False) 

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

                # Konverzia na Riadok (r) a Stĺpec (c) - r=0 je Rank 8 (horných riadkov)
                r = center_y // cell_size_y
                c = center_x // cell_size_x

                # !!! KRITICKÁ KOREKCIA STĹPCOV (Flip stĺpcov len, ak je ČIERNY dole) !!!
                # Táto logika sa osvedčila ako funkčná pri predchádzajúcich testoch
                if self.orientation == "black_bottom":
                   c = 7 - c 
                
                # Overenie, že súradnice sú platné
                if 0 <= r < 8 and 0 <= c < 8:
                    pieces[(r, c)] = piece_fen
                    
        print(f"📈 CELKOVO DETEGOVANÝCH FIGÚROK (YOLO): {len(pieces)}")
        return pieces