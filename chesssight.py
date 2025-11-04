# chess_utils.py - FINÁLNA VERZIA BEZ PREPROCESSINGU PRE JEMNÉ ZVÝRAZNENIA

import subprocess
from pathlib import Path
import cv2
import numpy as np
import sys
import os
import chess
import shutil
import re 
import yaml
from modules.piece_detector import VisualChessDetector 
from typing import Optional, Tuple, List 

# ====================================================================
# === NAČÍTANIE KONFIGURÁCIE ===
# ====================================================================

print(r"""
   ____ _                          ____  _       _     _   
  / ___| |__   ___  ___ ___  ___  / ___|(_) __ _| |__ | |_ 
 | |   | '_ \ / _ \/ __/ __|/ _ \ \___ \| |/ _` | '_ \| __|
 | |___| | | |  __/\__ \__ \  __/  ___) | | (_| | | | | |_ 
  \____|_| |_|\___||___/___/\___| |____/|_|\__, |_| |_|\__|
                                           |___/           
""")

def load_config():
    """Načíta konfiguráciu z app_config.yaml"""
    config_path = Path(__file__).parent / "app_config.yaml"
    try:
        with open(config_path, 'r', encoding='utf-8') as file:
            config = yaml.safe_load(file)
        print(f"[CONFIG] ✓ Konfigurácia načítaná z: {config_path}")
        return config
    except Exception as e:
        print(f"[CONFIG ERROR] Chyba pri načítaní konfigurácie: {e}")
        sys.exit(1)

# Načítanie konfigurácie
CONFIG = load_config()

# ====================================================================
# === KONFIGURÁCIA Z APP_CONFIG.YAML ===
# ====================================================================

# Základné cesty
BASE_DIR = Path(CONFIG['General']['BASE_DIR'])
OUTPUT_DIR = BASE_DIR / CONFIG['General']['OUTPUT_DIR_NAME']
TEMPLATES_DIR = BASE_DIR / CONFIG['General']['TEMPLATES_DIR_NAME']

# Cesty k modelom
BOARD_MODEL_PATH = Path(CONFIG['Detection']['Board']['MODEL_PATH'])
PIECE_MODEL_PATH = Path(CONFIG['Detection']['Piece']['MODEL_PATH'])

# Thresholdy
BOARD_CONF_THRESHOLD = CONFIG['Detection']['Board']['CONF_THRESHOLD']
BOARD_IOU_THRESHOLD = CONFIG['Detection']['Board']['IOU_THRESHOLD']
PIECE_CONF_THRESHOLD = CONFIG['Detection']['Piece']['CONF_THRESHOLD']

# FEN nastavenia
FEN_ORIENTATION = "white_bottom"

# Chess Engine nastavenia
STOCKFISH_PATH = Path(CONFIG['Engine']['STOCKFISH_PATH'])
ENGINE_TIME_LIMIT_MS = CONFIG['Engine']['TIME_LIMIT_MS']
ENGINE_ANALYSIS_DEPTH = CONFIG['Engine']['ANALYSIS_DEPTH']

# Ostatné konštanty
BOARD_DETECTOR_MODULE = "board_detector"
ENGINE_AUTO_SCRIPT = BASE_DIR / "engine_auto.py"

# ====================================================================
# === YOLO DETEKTOR FIGÚROK ===
# ====================================================================

YOLO_FEN_MAP = {
    'White_Pawn': 'P', 'White_Knight': 'N', 'White_Bishop': 'B', 'White_Rook': 'R', 
    'White_Queen': 'Q', 'White_King': 'K',
    'Black_Pawn': 'p', 'Black_Knight': 'n', 'Black_Bishop': 'b', 'Black_Rook': 'r', 
    'Black_Queen': 'q', 'Black_King': 'k',
}

try:
    from ultralytics import YOLO 
    
    class YOLOChessDetector:
        def __init__(self, model_path=None, orientation=FEN_ORIENTATION):
            self.model_path = PIECE_MODEL_PATH
            print(f"[YOLO PIECE] Načítavam model figúrok z: {self.model_path}")
            
            if not self.model_path.exists():
                 raise FileNotFoundError(f"Model figúrok nebol nájdený na ceste: {self.model_path}")

            self.model = YOLO(self.model_path)
            self.orientation = orientation
            self.conf_threshold = PIECE_CONF_THRESHOLD
                
            print(f"[YOLO PIECE] ✓ Model úspešne načítaný (Confidence threshold: {self.conf_threshold}).")
            
        def is_available(self):
            return True

        def detect_pieces(self, board_image):
            CRITICAL_CONFIDENCE = 0.35
            POST_PROCESSING_CONF = self.conf_threshold
            
            # RADIKÁLNE NIŽŠIE THRESHOLDS PRE PEŠIAKOV
            WHITE_PAWN_CONFIDENCE = 0.10
            BLACK_PAWN_CONFIDENCE = 0.08
            
            results = self.model.predict(board_image, conf=CRITICAL_CONFIDENCE, iou=0.5, verbose=False) 
            
            total_boxes_detected = sum(len(r.boxes) for r in results if r.boxes is not None)
            print(f"[AGGRO-DEBUG] YOLO DETEGOVAL CELKOVO {total_boxes_detected} BOXOV (s conf >= {CRITICAL_CONFIDENCE:.2f} pre raw výstup)")
            
            fen_pieces_data = {} 
            
            h, w, _ = board_image.shape
            cell_size_x = w // 8
            cell_size_y = h // 8

            print(f"[DEBUG] Spúšťam post-processing YOLO detekcie. Finálny očakávaný conf: {POST_PROCESSING_CONF:.2f} (pre pešiakov: W{WHITE_PAWN_CONFIDENCE:.2f}/B{BLACK_PAWN_CONFIDENCE:.2f})")

            for result in results:
                for box in result.boxes.data.cpu().numpy():
                    
                    if len(box) < 6: continue
                        
                    x1, y1, x2, y2, conf, cls = box
                    
                    class_id = int(cls)
                    class_name = None
                    
                    if result.names and 0 <= class_id < len(result.names):
                         class_name = result.names.get(class_id)
                    
                    if class_name is None: continue
                         
                    fen_symbol = YOLO_FEN_MAP.get(class_name, None)
                    
                    if fen_symbol is None: continue
                    
                    center_x = int((x1 + x2) / 2)
                    center_y = int((y1 + y2) / 2)

                    r = center_y // cell_size_y 
                    c = center_x // cell_size_x 
                    
                    if 0 <= r < 8 and 0 <= c < 8:
                        
                        # RADIKÁLNE NIŽŠIE THRESHOLDS PRE PEŠIAKOV
                        required_conf = POST_PROCESSING_CONF
                        if fen_symbol == 'P': 
                            required_conf = WHITE_PAWN_CONFIDENCE
                        elif fen_symbol == 'p':
                            required_conf = BLACK_PAWN_CONFIDENCE
                        
                        if conf < required_conf:
                            print(f"  [DEBUG-SLABÁ] ❌ Detegovaný {fen_symbol} na R{r}C{c} (Konfidencia: {conf:.2f}, Trieda: {class_name}) - SLABÁ DETEKCIA (IGNOROVANÁ PRE FEN)")
                            continue
                        
                        # DODATOČNÁ KONTROLA PRE PODOZRIVÉ PRÍPADY
                        if fen_symbol == 'P' and r <= 3 and conf > 0.95:
                            print(f"  [SUSPICIOUS] ⚠️ Biely pešiak na R{r}C{c} s vysokou konfidenciou {conf:.2f} v čiernom území")
                            continue
                        
                        existing_data = fen_pieces_data.get((r, c)) 
                        should_overwrite = True
                        
                        if existing_data:
                            _, existing_conf = existing_data
                            
                            if conf <= existing_conf:
                                should_overwrite = False
                                
                        if should_overwrite:
                            fen_pieces_data[(r, c)] = (fen_symbol, conf)
                            print(f"  [DEBUG-DETEKCIA] ✓ Detegovaný {fen_symbol} na R{r}C{c} (Konfidencia: {conf:.2f}, Trieda: {class_name}) - VYBRANÝ PRE FEN")

                    else:
                        print(f"  [DEBUG-COORD] ❌ Figúrka '{fen_symbol}' má neplatné súradnice R{r}C{c}. Ignorujem.")

            final_fen_symbols = {pos: data[0] for pos, data in fen_pieces_data.items()}

            print(f"📈 CELKOVO DETEGOVANÝCH FIGÚROK (YOLO): {len(final_fen_symbols)}")
            return final_fen_symbols

except ImportError:
    try:
        from modules.yolo_detector import YOLOChessDetector
    except ImportError:
        class YOLOChessDetector:
            def __init__(self, model_path=None, orientation=FEN_ORIENTATION): pass
            def is_available(self): return False
            def detect_pieces(self, board_image): return {}

# Nastav kódovanie pre Windows
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

# Pridanie BASE_DIR do PATH pre lokálne importy
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(BASE_DIR / "modules"))

# --- POMOCNÉ FUNKCIE ---

def display_board_state(fen_layout, orientation=FEN_ORIENTATION):
    """Vizuálne zobrazí šachovnicu zo FEN layoutu pomocou ASCII symbolov."""
    fen_map = {
        'r': 'r', 'n': 'n', 'b': 'b', 'q': 'q', 'k': 'k', 'p': 'p', 
        'R': 'R', 'N': 'N', 'B': 'B', 'Q': 'Q', 'K': 'K', 'P': 'P', 
        ' ': '.' 
    }
    
    rows = []
    for row_str in fen_layout.split('/'):
        new_row = ""
        for char in row_str:
            if char.isdigit():
                new_row += fen_map.get(' ', '.') * int(char)
            else:
                new_row += fen_map.get(char, '?')
        rows.append(list(new_row))
    
    if orientation == 'white_bottom':
        display_ranks = list("87654321")
        display_rows = rows
        files = list("abcdefgh")
    else: 
        display_ranks = list("12345678")
        display_rows = rows[::-1] 
        files = list("hgfedcba") 

    files_str = " ".join(files)
    board_str = ""

    board_str += "    " + files_str + "\n"
    board_str += "  " + "—" * (len(files_str) * 2 + 1) + "\n"

    for i, (rank, row) in enumerate(zip(display_ranks, display_rows)):
        row_str = " ".join(row)
        board_str += f"{rank} | {row_str} | {rank}\n"

    board_str += "  " + "—" * (len(files_str) * 2 + 1) + "\n"
    board_str += "    " + files_str + "\n"
    
    print(board_str)
    
def evaluate_position(board):
    """Jednoduché ohodnotenie pozície na základe materiálu."""
    material_values = {
        chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, 
        chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0
    }
    score = 0
    
    for piece_type, value in material_values.items():
        score += len(board.pieces(piece_type, chess.WHITE)) * value
        score -= len(board.pieces(piece_type, chess.BLACK)) * value
        
    return score

def transform_move_for_orientation(move, orientation):
    """
    Transformuje ťah od Stockfisha pre správnu orientáciu.
    FINÁLNA OPRAVA: Pre white_bottom ŽIADNA transformácia, pre black_bottom tiež ŽIADNA.
    """
    print(f"[DEBUG-TRANSFORM] Žiadna transformácia pre {orientation}: {move}")
    return move

def ask_for_stockfish_time():
    """Opýta sa užívateľa na čas pre Stockfish analýzu."""
    default_time = ENGINE_TIME_LIMIT_MS
    
    print("\n" + "="*50)
    print("NASTAVENIE ČASU PRE STOCKFISH ANALÝZU")
    print("==================================================")
    print(f"1. Rýchla analýza (1 sekunda)")
    print(f"2. Stredná analýza (3 sekundy)")
    print(f"3. Dôkladná analýza (5 sekúnd) [default z konfigurácie: {default_time/1000}s]")
    print("4. Veľmi dôkladná analýza (10 sekúnd)")
    print("5. Vlastný čas")
    print("="*50)
    
    while True:
        try:
            choice = input("Zadajte číslo (1-5) alebo Enter pre default: ").strip()
            
            if choice == '' or choice == '1':
                print("[SETUP] Čas pre Stockfish: 1 sekunda")
                return 1000
            elif choice == '2':
                print("[SETUP] Čas pre Stockfish: 3 sekundy")
                return 3000
            elif choice == '3' or not choice:
                print(f"[SETUP] Čas pre Stockfish: {default_time/1000} sekúnd (z konfigurácie)")
                return default_time
            elif choice == '4':
                print("[SETUP] Čas pre Stockfish: 10 sekúnd")
                return 10000
            elif choice == '5':
                try:
                    custom_time = float(input("Zadajte čas v sekundách: "))
                    if custom_time <= 0:
                        print(f"Čas musí byť kladné číslo. Používam default {default_time/1000}s.")
                        return default_time
                    print(f"[SETUP] Čas pre Stockfish: {custom_time} sekúnd")
                    return int(custom_time * 1000)
                except ValueError:
                    print(f"Neplatný čas. Používam default {default_time/1000}s.")
                    return default_time
            else:
                print("Neplatná voľba! Zadajte číslo 1-5 alebo Enter.")
        except KeyboardInterrupt:
            return default_time
        except Exception:
            return default_time
    
def run_stockfish_analysis(fen_layout, side_to_move, castles, en_passant, orientation, time_limit_ms=ENGINE_TIME_LIMIT_MS):
    """Spustí Stockfish v samostatnom procese a získa najlepší ťah."""
    try:
        if not ENGINE_AUTO_SCRIPT.exists():
             print(f"[ENGINE ERROR] Súbor {ENGINE_AUTO_SCRIPT.name} nebol nájdený. Preskakujem Stockfish.")
             return None, None
             
        cmd = [
            sys.executable, 
            str(ENGINE_AUTO_SCRIPT), 
            fen_layout, 
            side_to_move, 
            castles, 
            en_passant, 
            orientation,
            str(time_limit_ms)
        ]
        
        result = subprocess.run(
            cmd, 
            capture_output=True, 
            text=True, 
            check=True,
            encoding='utf-8' 
        )
        
        output = result.stdout
        
        print("\n--- STOCKFISH RAW VÝSTUP (engine_auto.py) ---")
        print(output)
        print("---------------------------------------------")
        
        best_move = None
        score = None
        
        # Regex pre extrakciu BEST_MOVE
        match_move = re.search(r"BEST_MOVE:\s*(\w+)", output)
        if match_move:
            best_move = match_move.group(1).strip()
            
        # Regex pre extrakciu SCORE
        match_score = re.search(r"SCORE:\s*(.*)", output)
        if match_score:
            score = match_score.group(1).strip()
        
        print(f"[DEBUG-PARSE] Extrahovaný ťah: {best_move}")
        print(f"[DEBUG-PARSE] Extrahované skóre: {score}")

        return best_move, score

    except subprocess.CalledProcessError as e:
        print(f"[ENGINE ERROR] Stockfish proces zlyhal (Return Code {e.returncode}).")
        print(f"[ENGINE ERROR] STDOUT:\n{e.stdout}")
        print(f"[ENGINE ERROR] STDERR:\n{e.stderr}")
        return None, None
    except FileNotFoundError:
        print(f"[ENGINE ERROR] Súbor '{sys.executable}' alebo '{ENGINE_AUTO_SCRIPT.name}' nebol nájdený. Skontrolujte PATH.")
        return None, None
    except Exception as e:
        print(f"[ENGINE ERROR] Neznáma chyba pri spúšťaní Stockfish: {e}")
        return None, None

def ask_for_next_action(current_side):
    """Opýta sa užívateľa na ďalšiu akciu."""
    current_player = 'BIELY' if current_side == 'w' else 'ČIERNY'
    print("\n" + "="*60)
    print("ĎALŠIA AKCIA - Vyberte možnosť:")
    print("="*60)
    print(f"1. Pokračovať s {current_player} na ťahu [Enter]")
    print("2. Zmeniť hráča na ťahu")
    print("3. Ukončiť analýzu")
    print("="*60)
    
    while True:
        try:
            choice = input("Zadajte číslo (1-3) alebo Enter pre default: ").strip()
            
            if choice == '' or choice == '1':
                print(f"[ACTION] Pokračujem s {current_player} na ťahu.")
                return 'continue', current_side
            elif choice == '2':
                new_side = 'b' if current_side == 'w' else 'w'
                new_player = 'BIELY' if new_side == 'w' else 'ČIERNY'
                print(f"[ACTION] Zmenené na {new_player} na ťahu.")
                return 'continue', new_side
            elif choice == '3':
                print("[ACTION] Ukončujem analýzu.")
                return 'quit', current_side
            else:
                print("Neplatná voľba! Zadajte 1, 2, 3 alebo Enter.")
        except KeyboardInterrupt:
            return 'quit', current_side
        except Exception:
            return 'continue', current_side

# === FEN KONTEXT FUNKCIE ===

def ask_for_orientation():
    """Opýta sa na orientáciu šachovnice."""
    default_orientation = FEN_ORIENTATION
    default_side = 'w' if default_orientation == 'white_bottom' else 'b'
    
    print("\n" + "="*50)
    print("AKÁ JE ORIENTÁCIA ŠACHOVNICE?")
    print("==================================================")
    print(f"1. BIELY dole (white_bottom) [default z konfigurácie]")
    print("2. ČIERNY dole (black_bottom)")
    while True:
        try:
            choice = input("Zadajte číslo (1 pre BIELY dole, 2 pre ČIERNY dole): ")
            if choice == '1' or not choice:
                print(f"[SETUP] Nastavená orientácia: BIELY dole (z konfigurácie).")
                return 'white_bottom', 'w'
            elif choice == '2':
                print("[SETUP] Nastavená orientácia: ČIERNY dole.")
                return 'black_bottom', 'b'
            else:
                print("Neplatná voľba! Prosím, zadajte 1 alebo 2.")
        except KeyboardInterrupt:
            sys.exit(0)

def ask_for_fen_mode():
    print("\n" + "="*60)
    print("NASTAVENIE FEN KONTEXTU PRE ROŠÁDY a EN PASSANT")
    print("="*60)
    print("Vyberte režim:")
    print("1. INTERAKTÍVNY režim (Manuálne nastavenie Rošády/EP) [default]")
    print("2. AUTOMATICKÝ režim (DEFAULT Rošády/EP na základe FEN)")
    print("="*60)
    while True:
        try:
            choice = input("Zadajte číslo (1 alebo 2): ")
            if choice == '1' or not choice:
                return 'interactive'
            elif choice == '2':
                return 'automatic'
            else:
                print("Neplatná voľba! Prosím, zadajte 1 alebo 2.")
        except KeyboardInterrupt:
            sys.exit(0)
        except Exception as e:
            print(f"[ERROR] Chyba pri nastavení kontextu: {e}. Používam INTERAKTÍVNY režim.")
            return 'interactive'

def get_interactive_context(fen_layout):
    try:
        board_mock = chess.Board(f"{fen_layout} w - - 0 1")
        default_castles = board_mock.epd(usage=True).split(' ')[2]
        if default_castles == '-':
            default_castles = 'KQkq' 
        default_ep = '-'
    except Exception:
         default_castles = 'KQkq'
         default_ep = '-'
    
    print("\n" + "="*60)
    print("INTERAKTÍVNE NASTAVENIE FEN PARAMETROV")
    print("="*60)
    
    castles = input(f"Zadajte Rošády (napr. KQkq, Qk, alebo '-' pre žiadne) [default: {default_castles}]: ").strip()
    castles = castles if castles else default_castles
    
    ep = input(f"Zadajte En Passant cieľové pole (napr. e3, a6, alebo '-' pre žiadne) [default: {default_ep}]: ").strip()
    ep = ep if ep else default_ep

    if ep != '-' and not re.match(r"^[a-h][1-8]$", ep):
        print(f"[WARNING] Neplatný formát En Passant: {ep}. Používam default '-'.")
        ep = '-'
    
    return castles, ep

def get_automatic_context(fen_layout, last_side_to_move):
    try:
        board_mock = chess.Board(f"{fen_layout} {last_side_to_move} - - 0 1")
        default_castles = board_mock.epd(usage=True).split(' ')[2]
        if default_castles == '-':
            default_castles = 'KQkq' 
    except Exception:
         default_castles = 'KQkq'
    
    default_ep = '-'
    
    return default_castles, default_ep

# --- HLAVNÁ FUNKCIA ---

def main():
    print("♟️ ŠACHOVÝ ANALYZÁTOR (KONTINUÁLNY REŽIM)")
    print("="*50 + "\n")

    # 1. SETUP ORIENTÁCIA - URČÍ KTO JE NA ŤAHU NA ZAČIATKU
    orientation, current_side = ask_for_orientation()
    print(f"[SETUP] Prvý ťah: {'BIELY' if current_side == 'w' else 'ČIERNY'}")
    
    # 2. NASTAVENIE ČASU PRE STOCKFISH
    stockfish_time_ms = ask_for_stockfish_time()
    
    # 3. Inicializácia detektora figúrok
    try:
        piece_detector = YOLOChessDetector(
            model_path=PIECE_MODEL_PATH,
            orientation=orientation
        )
    except FileNotFoundError as e:
        print(f"[ERROR] YOLO model figúrok nebol nájdený. Prechádzam na FALLBACK detektor: {e}")
        piece_detector = VisualChessDetector()
    except Exception as e:
         print(f"[ERROR] Chyba pri inicializácii YOLO figúrok: {e}. Prechádzam na FALLBACK.")
         piece_detector = VisualChessDetector()
    
    # 4. Inicializácia FEN converteru
    try:
        from modules.fen_converter import FENConverter
        fen_converter = FENConverter(orientation=orientation)
    except ImportError:
        print("[ERROR] Modul 'fen_converter' sa nepodarilo načítať.")
        return
    
    # 5. Inicializácia detektora šachovnice (BoardDetector)
    board_detector_module_name = BOARD_DETECTOR_MODULE
    board_detector = None
    if board_detector_module_name:
        try:
            from board_detector import BoardDetector
            board_detector = BoardDetector(model_path=BOARD_MODEL_PATH) 
            print(f"[DETECTOR] Inicializovaný Board Detector (MODE: {board_detector.MODE})")
        except ImportError:
            print("[ERROR] Modul 'board_detector' sa nepodarilo načítať.")
            return

    # 6. SETUP FEN KONTEXTU
    FEN_MODE = ask_for_fen_mode()

    print("\n" + "#"*60)
    print(f"VSTUPUJEM DO KONTINUÁLNEHO REŽIMU (MODE: {FEN_MODE.upper()})")
    print(f"Čas pre Stockfish: {stockfish_time_ms/1000:.1f} sekúnd")
    print("#"*60 + "\n")
    
    current_castles = 'KQkq'
    current_ep = '-'

    # PRVÁ ITERÁCIA BEZ PÝTANIA SA
    first_iteration = True

    while True:
        print("\n\n" + "-"*80)
        print(f"START ANALÝZY ŤAHU (Zvolený FEN kontext: {FEN_MODE.upper()})")
        print("-"*80)
        
        # 1. ZÍSKANIE NOVÉHO OBRÁZKU
        if board_detector:
             raw_image = board_detector.capture_screenshot()
             if raw_image is None:
                 print("[CAPTURE ERROR] Nepodarilo sa nasnímať obrazovku. Končím.")
                 break
             
             print("[DETECTOR] Detegujem a transformujem šachovnicu...")
             
             try:
                 image = board_detector.detect_and_crop_board(raw_image)
             except AttributeError:
                 print("[FATAL ERROR] Metóda 'detect_and_crop_board' nebola nájdená v BoardDetector.")
                 break

             if image is None or image.size == 0:
                 print("[DETECTOR] ❌ Detekcia šachovnice zlyhala alebo nebol vrátený žiadny obrázok.")
                 break
             
        else:
             print("[SETUP ERROR] BoardDetector nie je inicializovaný.")
             break
        
        # 2. DETEKCIA FIGÚROK A FEN KONVERZIA
        print("\n[YOLO PIECE] Spúšťam detekciu figúrok s citlivosťou (conf=0.30)...")
        
        # POUŽITIE PÔVODNÉHO OBRÁZKA BEZ PREPROCESSINGU
        pieces_data = piece_detector.detect_pieces(image)
        safe_fen = fen_converter.pieces_to_fen(pieces_data)
        
        if safe_fen is None:
             print("[FEN ERROR] Konverzia na FEN zlyhala. Preskakujem analýzu.")
             break

        # 3. ZOBRAZENIE ZISTENEJ POZÍCIE
        print("\n" + "="*60)
        print("ZISTENÁ ŠACHOVNICA (RAW FEN):")
        print("="*60)
        display_board_state(safe_fen, orientation)
        
        print(f"[INFO] Hráč na ŤAHU: {'BIELY' if current_side == 'w' else 'ČIERNY'}")

        # 5. NASTAVENIE FEN KONTEXTU
        if FEN_MODE == 'interactive':
            current_castles, current_ep = get_interactive_context(safe_fen)
        else:
            current_castles, current_ep = get_automatic_context(safe_fen, current_side)

        # 6. KOMPLETNÝ FEN A VALIDÁCIA
        complete_fen = f"{safe_fen} {current_side} {current_castles} {current_ep} 0 1"
        try:
            _ = chess.Board(complete_fen) 
            print(f"\n[INFO] Kompletný FEN je platný: {complete_fen}")
        except ValueError as e:
            print(f"[ERROR] FEN nie je platný: {e}. Preskakujem analýzu.")
            break
            
        # 7. ANALÝZA POZÍCIE SO STOCKFISHOM
        print(f"\n🚀 ANALYZUJEM POZÍCIU SO STOCKFISHOM (Ťah: {'BIELY' if current_side == 'w' else 'ČIERNY'}, Čas: {stockfish_time_ms/1000:.1f}s)...")
        best_move_stockfish, stockfish_score = run_stockfish_analysis(
            fen_layout=safe_fen,
            side_to_move=current_side,
            castles=current_castles,
            en_passant=current_ep,
            orientation=orientation,
            time_limit_ms=stockfish_time_ms
        )

        # TRANSFORMÁCIA ŤAHU PRE SPRÁVNU ORIENTÁCIU
        if best_move_stockfish:
            best_move_stockfish = transform_move_for_orientation(best_move_stockfish, orientation)

        # 8. FINÁLNY SUMÁR
        try:
            board = chess.Board(complete_fen)
            
            print("\n" + "="*60)
            print("ŠACHOVÁ ANALÝZA - FINÁLNY SUMÁR")
            print("=============================================================")
            print(f"POZÍCIA: {safe_fen}")
            print(f"HRÁČ NA ŤAHU: {'BIELY' if current_side == 'w' else 'ČIERNY'}")
            
            if stockfish_score:
                print(f"HODNOTENIE POZÍCIE: {stockfish_score}")
            else:
                position_score = evaluate_position(board)
                print(f"HODNOTENIE POZÍCIE (Materiál): {'+' if position_score > 0 else ''}{position_score:.2f}")

            print("="*60)
            
            if best_move_stockfish:
                print(f"\n💡 NAJLEPŠÍ ŤAH (STOCKFISH): {best_move_stockfish}")
            else:
                print("\n⚠️ NAJLEPŠÍ ŤAH: Nebol detegovaný (Chyba Stockfishu/Parsovania)")
            
        except Exception as e:
             print(f"[ERROR] Chyba pri finálnom sumári: {e}")

        # PO PRVEJ ITERÁCII SA PÝTA NA ĎALŠIU AKCIU
        if first_iteration:
            first_iteration = False
            # Po prvej iterácii defaultne pokračujeme s tým istým hráčom
            action, current_side = 'continue', current_side
        else:
            action, current_side = ask_for_next_action(current_side)
        
        if action == 'quit':
            break

    print("\n" + "="*50)
    print("ANALÝZA UKONČENÁ")
    print("="*50)

if __name__ == "__main__":
    main()