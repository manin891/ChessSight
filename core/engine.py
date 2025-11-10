# core/engine.py
import subprocess
import sys
import re
from pathlib import Path
from typing import Optional, Tuple

try:
    from core.logger_config import logger
except ImportError as e:
    # Create a dummy logger if import fails
    class DummyLogger:
        def debug(self, msg): 
            print(f"[DEBUG] {msg}")
        def info(self, msg): print(f"[INFO] {msg}")
        def warning(self, msg): print(f"[WARNING] {msg}")
        def error(self, msg): print(f"[ERROR] {msg}")
    logger = DummyLogger()

def transform_fen_for_stockfish(fen, orientation):
    """
    Transforms ANY FEN for Stockfish analysis when black_bottom is selected.
    SIMPLE: Reverse each rank string
    """
    if orientation != "black_bottom" or not fen:
        return fen
        
    logger.debug(f"Original FEN: {fen}")
    
    # Split FEN into parts
    parts = fen.split(' ')
    board_part = parts[0]
    
    # Split board into ranks and reverse each rank string
    ranks = board_part.split('/')
    transformed_ranks = [rank[::-1] for rank in ranks]  # Reverse each rank string
    
    # Join back together
    transformed_board = '/'.join(transformed_ranks)
    
    # Reconstruct FEN with other parts
    if len(parts) > 1:
        transformed_fen = transformed_board + ' ' + ' '.join(parts[1:])
    else:
        transformed_fen = transformed_board
    
    logger.debug(f"Transformed FEN for Stockfish: {transformed_fen}")
    return transformed_fen

def run_stockfish_analysis(fen_layout, side_to_move, castles, en_passant, orientation, time_limit_ms=3000):
    """Runs Stockfish in separate process and gets best move and score."""
    try:
        from core.config import ENGINE_AUTO_SCRIPT
        
        # TRANSFORM FEN for Stockfish when black_bottom
        stockfish_fen = transform_fen_for_stockfish(fen_layout, orientation)
            
        if not ENGINE_AUTO_SCRIPT.exists():
             print(f"[ENGINE ERROR] File {ENGINE_AUTO_SCRIPT.name} not found. Skipping Stockfish.")
             logger.error(f"File {ENGINE_AUTO_SCRIPT.name} not found. Skipping Stockfish.")
             return None, None
             
        cmd = [
            sys.executable, 
            str(ENGINE_AUTO_SCRIPT), 
            stockfish_fen,  # Use transformed FEN for Stockfish
            side_to_move, 
            castles, 
            en_passant, 
            orientation,
            str(time_limit_ms)
        ]
        
        # 🛑 CRITICAL FIX: Added errors='ignore' for UnicodeDecodeError
        result = subprocess.run(
            cmd, 
            capture_output=True, 
            text=True, 
            check=True,
            encoding='utf-8', 
            errors='ignore'
        )
        
        output = result.stdout
        
        # This ensures variants printed by engine_auto.py are also displayed
        print("\n--- STOCKFISH RAW OUTPUT (engine_auto.py) ---")
        print(output)
        print("---------------------------------------------")
        
        best_move = None
        score = None
        
        # Regex for BEST_MOVE extraction
        match_move = re.search(r"BEST_MOVE:\s*(\w+)", output)
        if match_move:
            best_move = match_move.group(1).strip()
            
        # Regex for SCORE extraction
        match_score = re.search(r"SCORE:\s*(.*)", output)
        if match_score:
            score = match_score.group(1).strip()
        
        logger.debug(f"Extracted move: {best_move}, score: {score}")

        return best_move, score

    except subprocess.CalledProcessError as e:
        print(f"[ENGINE ERROR] Stockfish process failed (Return Code {e.returncode}).")
        # STDERR output is now less prone to crash thanks to errors='ignore'
        print(f"[ENGINE ERROR] STDOUT:\n{e.stdout}")
        print(f"[ENGINE ERROR] STDERR:\n{e.stderr}")
        logger.error(f"Stockfish process failed (Return Code {e.returncode})")
        return None, None
    except FileNotFoundError:
        print(f"[ENGINE ERROR] File '{sys.executable}' or '{ENGINE_AUTO_SCRIPT.name}' not found. Check PATH.")
        logger.error(f"File '{sys.executable}' or '{ENGINE_AUTO_SCRIPT.name}' not found.")
        return None, None
    except Exception as e:
        print(f"[ENGINE ERROR] Unknown error running Stockfish: {e}")
        logger.error(f"Unknown error running Stockfish: {e}")
        return None, None