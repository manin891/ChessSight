# engine_auto.py - FINALNA VERZIA S TOP 3 VARIANMI A RÝCHLEJŠÍM DEFAULT ČASOM

import chess
import chess.engine
import sys
import os
from pathlib import Path
import yaml
from typing import Optional, Tuple

# ====================================================================
# === NAČÍTANIE KONFIGURÁCIE ===
# ====================================================================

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
        return None

# Načítanie konfigurácie
CONFIG = load_config()

# ====================================================================
# === KONFIGURÁCIA Z APP_CONFIG.YAML ===
# ====================================================================

# Základné cesty
BASE_DIR = Path(CONFIG['General']['BASE_DIR'])
OUTPUT_DIR_NAME = CONFIG['General']['OUTPUT_DIR_NAME']

# Engine nastavenia
STOCKFISH_PATH = Path(CONFIG['Engine']['STOCKFISH_PATH'])
ENGINE_TIME_LIMIT_MS = CONFIG['Engine']['TIME_LIMIT_MS']
ENGINE_ANALYSIS_DEPTH = CONFIG['Engine']['ANALYSIS_DEPTH']

# Utility nastavenia
PYTHON_PATH = CONFIG['Utils']['PYTHON_PATH']
ENGINE_AUTO_SCRIPT = CONFIG['Utils']['ENGINE_AUTO_SCRIPT']

# Engine auto nastavenia
NUM_VARIANTS = 3  # Počet variantov na analýzu
ENGINE_TIMEOUT = 30.0  # Timeout pre engine

# Nastav kódovanie pre Windows
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

# Pridanie BASE_DIR do PATH
sys.path.insert(0, str(BASE_DIR))

# =================================================================
# POMOCNÉ FUNKCIE
# =================================================================

def analyze_position(fen_layout, side_to_move, castles, en_passant, orientation, time_limit_ms) -> Tuple[Optional[str], Optional[str]]:
    """Analyzuj pozíciu so Stockfishom a vráti Top N variantov."""
    
    complete_fen = f"{fen_layout} {side_to_move} {castles} {en_passant} 0 1"
    time_limit_s = int(time_limit_ms) / 1000.0
    
    print("[AUTO ENGINE] Spúšťam analýzu...")
    print(f"[AUTO ENGINE] Kompletný FEN: {complete_fen}")
    
    engine = None
    try:
        # Skontroluj či je FEN platný
        board = chess.Board(complete_fen)
        print("[AUTO ENGINE] FEN je platný")
    except ValueError as e:
        print(f"[AUTO ENGINE] FEN nie je platný: {e}")
        # 🛑 Ak je FEN neplatný, stále musíme vrátiť niečo, čo sa bude dať spracovať
        return None, None 
    
    # Cesta k Stockfish z konfigurácie
    stockfish_path = STOCKFISH_PATH
    
    if not stockfish_path.exists():
        print(f"[ENGINE ERROR] Stockfish neexistuje na ceste: {stockfish_path}")
        return None, None
    
    try:
        # Spusti Stockfish
        engine = chess.engine.SimpleEngine.popen_uci(str(stockfish_path), timeout=ENGINE_TIMEOUT) 
        
        # ------------------------------------------------------------
        # KRITICKÁ ZMENA: Analýza Top N variantov (multipv)
        # ------------------------------------------------------------
        
        print(f"[ENGINE] Nastavujem časový limit pre analýzu {NUM_VARIANTS} variantov na {time_limit_s:.2f} sekúnd...")
        
        # Používame engine.analyse s multipv
        result_list = engine.analyse(
            board, 
            chess.engine.Limit(time=time_limit_s), 
            multipv=NUM_VARIANTS,
            info=chess.engine.INFO_ALL
        )
        
        # 1. TLAČ VÝSLEDKOV PRE UŽÍVATEĽA
        best_move_san = None
        score_value = None
        
        print("\n=============================================================")
        # Získanie najvyššej hĺbky pre info výpis
        depth_info = result_list[0].get('depth', '?') if result_list and isinstance(result_list, list) else '?'
        print(f" STOCKFISH TOP {NUM_VARIANTS} VARIANTOV (Hĺbka/Čas: {depth_info}/{time_limit_s:.2f}s)")
        print("=============================================================")

        for i, info in enumerate(result_list):
            score = info.get("score")
            pv = info.get("pv", [])
            
            # Formátovanie skóre (cp alebo mat)
            score_cp = score.white().score(mate_score=100000) 
            
            if score_cp > 99999: # Mat pre bieleho
                score_formatted = f"M+{100001 - score_cp}"
            elif score_cp < -99999: # Mat pre čierneho
                score_formatted = f"M-{-100001 - score_cp}"
            elif score_cp is not None:
                score_formatted = f"{'+' if score_cp >= 0 else ''}{score_cp / 100.0:.2f}"
            else:
                score_formatted = "???"

            # Konverzia hlavnej línie (PV) na SAN
            pv_string = ""
            temp_board = board.copy()
            try:
                moves = []
                for move in pv:
                    moves.append(temp_board.san(move))
                    temp_board.push(move)
                pv_string = " ".join(moves)
            except Exception:
                pv_string = "Error in SAN conversion" 

            print(f"[{i + 1}] Score: {score_formatted} | PV: {pv_string}")

            # 2. Uloženie najlepšieho ťahu a skóre z 1. variantu (pre parsovanie v chess_utils)
            if i == 0 and len(pv) > 0:
                # Použijeme dlhú notáciu pre robustnosť parsovania v chess_utils, ale Stockfish dáva iba UCI
                # SAN je pre čitateľnosť, ale pre parsovanie v chess_utils je najlepšie použiť UCI alebo SAN, záleží ako je nastavené regex
                # Použijeme SAN (napr. Nf3), ktoré je čitateľnejšie
                best_move_san = board.san(pv[0])
                score_value = score_formatted
                
        print("=============================================================\n")
        
        # 3. 🛑 KRITICKÁ ZMENA: TLAČ TAGOV PRE chess_utils.py (MUSÍ BYŤ NA KONCI)
        # Tieto tagy sú kľúčové pre regex parsovanie v chess_utils.py
        if best_move_san:
            print(f"BEST_MOVE: {best_move_san}")
        if score_value:
            print(f"SCORE: {score_value}")
            
        engine.quit()
        return best_move_san, score_value

    except chess.engine.EngineError as e:
        if engine:
            engine.quit()
        print(f"[ENGINE ERROR] Chyba Stockfishu (uci): {e}")
        return None, None
    except Exception as e:
        if engine:
            engine.quit()
        print(f"[ENGINE ERROR] Neznáma chyba: {e}")
        return None, None


if __name__ == "__main__":
    # Očakáva 6 argumentov
    if len(sys.argv) != 7:
        print("[ERROR] Nesprávny počet argumentov pre engine_auto.py. Používam default.")
        fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR"
        stm = "w"
        cast = "KQkq"
        ep = "-"
        orientation = "white_bottom"
        time_limit_ms = ENGINE_TIME_LIMIT_MS
    else:
        fen = sys.argv[1]
        stm = sys.argv[2]
        cast = sys.argv[3]
        ep = sys.argv[4]
        orientation = sys.argv[5]
        try:
            time_limit_ms = int(sys.argv[6])
        except ValueError:
            print(f"[ERROR] time_limit_ms nie je platné číslo. Používam default {ENGINE_TIME_LIMIT_MS} ms.")
            time_limit_ms = ENGINE_TIME_LIMIT_MS

    analyze_position(fen, stm, cast, ep, orientation, time_limit_ms)