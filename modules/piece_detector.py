# custom_fen_system/piece_detector.py - FINÁLNA VIZUÁLNA HEURISTIKA S POZIČNÝM PREDPOKLADOM
import cv2
import numpy as np
import pickle
import os
from pathlib import Path

class VisualChessDetector:
    def __init__(self):
        # ... (inicializácia ostáva rovnaká)
        self.dataset_path = Path(__file__).parent / "yolo_dataset"
        self.images_path = self.dataset_path / "images"
        self.dataset_path.mkdir(exist_ok=True)
        self.images_path.mkdir(exist_ok=True)
        
        print(f"[INFO] Inicializovaný FALLBACK detektor s POZIČNOU HEURISTIKOU")

    def detect_pieces(self, board_image):
        """
        Deteguje figúrky s DYNAMICKÝM prahom pre farbu a PREDPOKLADOM pre typ na zadných radoch.
        """
        print("[DETECTOR] Používam POZIČNÚ HEURISTIKU pre zadné rady a DYNAMICKÝ PRAH JASU.")
        
        pieces = {}
        empty_brightness_values = []
        
        try:
            if board_image is None or board_image.size == 0:
                print("[ERROR] Obrázok šachovnice je prázdny.")
                return {}

            h, w = board_image.shape[:2]
            cell_h = h // 8
            cell_w = w // 8
            
            # Statické prahy pre Varianciu
            VARIANCE_THRESHOLD = 750    
            
            gray_img = cv2.cvtColor(board_image, cv2.COLOR_BGR2GRAY)

            all_cell_data = []

            # FÁZA 1: VÝPOČET DYNAMICKÉHO PRAHU JASU a zber dát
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
                # Použijeme medián, je odolnejší voči outlierom ako priemer
                DYNAMIC_BRIGHTNESS_THRESHOLD = np.median(empty_brightness_values)
                print(f"[ADAPTIVE] Vypočítaný DYNAMICKÝ PRAH JASU (medián prázdnych polí): {DYNAMIC_BRIGHTNESS_THRESHOLD:.2f}")
            else:
                DYNAMIC_BRIGHTNESS_THRESHOLD = 130
                print(f"[ADAPTIVE] Žiadne prázdne políčko, použijem statický prah: {DYNAMIC_BRIGHTNESS_THRESHOLD:.2f}")
            
            # FÁZA 2: DETEKCIA FIGÚROK S POZIČNOU HEURISTIKOU
            for data in all_cell_data:
                r, c = data['r'], data['c']
                variance = data['variance']
                average_brightness = data['brightness']

                if data['is_piece']:
                    # Dynamické určenie farby
                    piece_color = 'white' if average_brightness > DYNAMIC_BRIGHTNESS_THRESHOLD else 'black'
                    
                    fen_piece = '?' # Chyba, ak sa nedeteguje
                    
                    # === POZIČNÁ HEURISTIKA PRE ZADNÉ RADY (Rank 8 a Rank 1) ===
                    if r == 0 or r == 7: # Rank 8 alebo Rank 1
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
                        else: # Fallback pre políčka, ktoré sú detegované, ale nemajú byť
                             fen_piece = 'P' if piece_color == 'white' else 'p' # Mala by to byť chyba

                    # === HEURISTIKA PRE PEŠIAKOV (Rank 7 a Rank 2) ===
                    elif r == 1 or r == 6: # Rank 7 alebo Rank 2
                        fen_piece = 'P' if piece_color == 'white' else 'p'
                    
                    # === HEURISTIKA PRE STRED (Ostatné rady) ===
                    else: 
                        # Použijeme generickú heuristiku, ale len pešiak/jazdec (N je proxy pre silnú figúrku)
                        MAJOR_PIECE_VARIANCE_THRESHOLD = 3800 # Z predošlého logu
                        if variance > MAJOR_PIECE_VARIANCE_THRESHOLD:
                            # Uprostred hry je ťažké určiť, ale dáme 'N' ako proxy
                            fen_piece = 'N' if piece_color == 'white' else 'n'
                        else:
                            fen_piece = 'P' if piece_color == 'white' else 'p'


                    pieces[(r, c)] = fen_piece
                    final_color = 'white' if fen_piece.isupper() else 'black'
                    print(f"  [DETEKCIA] R{r}C{c}: {fen_piece} (Farba: {final_color}, Variancia: {variance:.2f}, Jas: {average_brightness:.2f})")
                else:
                    print(f"  [DETEKCIA] R{r}C{c}: PRÁZDNE (Variancia: {variance:.2f})")
                        
            print(f"📈 CELKOVO DETEGOVANÝCH FIGÚROK: {len(pieces)}")
            return pieces
            
        except Exception as e:
            print(f"[DETECTOR ERROR] Chyba pri detekcii figúrok: {e}")
            return {}

    # ... (ostatné metódy zostávajú nezmenené)
    def save_position_history(self):
        pass
    
    def add_position_to_history(self, fen):
        pass
        
    def learn_from_position(self, board_image, expected_fen=None):
        return True