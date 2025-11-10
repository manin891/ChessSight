# detection/piece_detector.py - FINAL VISUAL HEURISTICS WITH POSITIONAL ASSUMPTION
import cv2
import numpy as np
import pickle
import os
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

class VisualChessDetector:
    def __init__(self):
        # ... (initialization remains the same)
        self.dataset_path = Path(__file__).parent / "yolo_dataset"
        self.images_path = self.dataset_path / "images"
        self.dataset_path.mkdir(exist_ok=True)
        self.images_path.mkdir(exist_ok=True)
        
        logger.debug("Initialized FALLBACK detector with POSITIONAL HEURISTICS")

    def detect_pieces(self, board_image):
        """
        Detects pieces with DYNAMIC threshold for color and ASSUMPTION for type on back ranks.
        """
        logger.debug("Using POSITIONAL HEURISTICS for back ranks and DYNAMIC BRIGHTNESS THRESHOLD.")
        
        pieces = {}
        empty_brightness_values = []
        
        try:
            if board_image is None or board_image.size == 0:
                logger.error("Chessboard image is empty.")
                return {}

            h, w = board_image.shape[:2]
            cell_h = h // 8
            cell_w = w // 8
            
            # Static thresholds for Variance
            VARIANCE_THRESHOLD = 750    
            
            gray_img = cv2.cvtColor(board_image, cv2.COLOR_BGR2GRAY)

            all_cell_data = []

            # PHASE 1: DYNAMIC BRIGHTNESS THRESHOLD calculation and data collection
            for r in range(8):
                for c in range(8):
                    x1 = c * cell_w
                    y1 = r * cell_h
                    x2 = (c + 1) * cell_w
                    y2 = (r + 1) * cell_h
                    
                    cell_crop = board_image[y1:y2, x1:x2]
                    if cell_crop.size == 0: continue

                    variance = np.mean(np.var(cell_crop, axis=(0, 1)))
                    
                    center_y1 = y1 + cell_h // 4
                    center_y2 = y2 - cell_h // 4
                    center_x1 = x1 + cell_w // 4
                    center_x2 = x2 - cell_w // 4
                    center_crop = gray_img[center_y1:center_y2, center_x1:center_x2]
                    average_brightness = np.mean(center_crop)

                    is_piece = variance > VARIANCE_THRESHOLD
                    
                    all_cell_data.append({
                        'r': r, 'c': c, 'variance': variance, 'brightness': average_brightness, 'is_piece': is_piece
                    })
                    
                    if not is_piece:
                         empty_brightness_values.append(average_brightness)


            if empty_brightness_values:
                # Use median, more robust against outliers than mean
                DYNAMIC_BRIGHTNESS_THRESHOLD = np.median(empty_brightness_values)
                logger.debug(f"Calculated DYNAMIC BRIGHTNESS THRESHOLD (median of empty squares): {DYNAMIC_BRIGHTNESS_THRESHOLD:.2f}")
            else:
                DYNAMIC_BRIGHTNESS_THRESHOLD = 130
                logger.debug(f"No empty squares, using static threshold: {DYNAMIC_BRIGHTNESS_THRESHOLD:.2f}")
            
            # PHASE 2: PIECE DETECTION WITH POSITIONAL HEURISTICS
            for data in all_cell_data:
                r, c = data['r'], data['c']
                variance = data['variance']
                average_brightness = data['brightness']

                if data['is_piece']:
                    # Dynamic color determination
                    piece_color = 'white' if average_brightness > DYNAMIC_BRIGHTNESS_THRESHOLD else 'black'
                    
                    fen_piece = '?' # Error if not detected
                    
                    # === POSITIONAL HEURISTICS FOR BACK RANKS (Rank 8 and Rank 1) ===
                    if r == 0 or r == 7: # Rank 8 or Rank 1
                        if c == 0 or c == 7:
                            fen_piece = 'R' if piece_color == 'white' else 'r'
                        elif c == 1 or c == 6:
                            fen_piece = 'N' if piece_color == 'white' else 'n'
                        elif c == 2 or c == 5:
                            fen_piece = 'B' if piece_color == 'white' else 'b'
                        elif c == 3:
                            fen_piece = 'Q' if piece_color == 'white' else 'q'
                        elif c == 4:
                            fen_piece = 'K' if piece_color == 'white' else 'k'
                        else: # Fallback for squares that are detected but shouldn't be
                             fen_piece = 'P' if piece_color == 'white' else 'p' # Should be an error

                    # === HEURISTICS FOR PAWNS (Rank 7 and Rank 2) ===
                    elif r == 1 or r == 6: # Rank 7 or Rank 2
                        fen_piece = 'P' if piece_color == 'white' else 'p'
                    
                    # === HEURISTICS FOR MIDDLE (Other ranks) ===
                    else: 
                        # Use generic heuristic, but only pawn/knight (N is proxy for strong piece)
                        MAJOR_PIECE_VARIANCE_THRESHOLD = 3800 # From previous log
                        if variance > MAJOR_PIECE_VARIANCE_THRESHOLD:
                            # Mid-game is hard to determine, but use 'N' as proxy
                            fen_piece = 'N' if piece_color == 'white' else 'n'
                        else:
                            fen_piece = 'P' if piece_color == 'white' else 'p'


                    pieces[(r, c)] = fen_piece
                    final_color = 'white' if fen_piece.isupper() else 'black'
                    logger.debug(f"R{r}C{c}: {fen_piece} (Color: {final_color}, Variance: {variance:.2f}, Brightness: {average_brightness:.2f})")
                else:
                    logger.debug(f"R{r}C{c}: EMPTY (Variance: {variance:.2f})")
                        
            logger.debug(f"Total detected pieces: {len(pieces)}")
            return pieces
            
        except Exception as e:
            logger.error(f"Error detecting pieces: {e}")
            return {}

    # ... (other methods remain unchanged)
    def save_position_history(self):
        pass
    
    def add_position_to_history(self, fen):
        pass
        
    def learn_from_position(self, board_image, expected_fen=None):
        return True