# engine_auto.py - FINAL VERSION WITH TOP 3 VARIANTS AND FASTER DEFAULT TIME

import chess
import chess.engine
import sys
import os
from pathlib import Path
import yaml
from typing import Optional, Tuple

# ====================================================================
# === LOGGING IMPORT ===
# ====================================================================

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

# ====================================================================
# === CONFIGURATION LOADING ===
# ====================================================================

def load_config():
    """Loads configuration from app_config.yaml"""
    config_path = Path(__file__).parent.parent / "app_config.yaml"
    try:
        with open(config_path, 'r', encoding='utf-8') as file:
            config = yaml.safe_load(file)
        logger.debug(f"Configuration loaded from: {config_path}")
        return config
    except Exception as e:
        logger.error(f"Error loading configuration: {e}")
        return None

# Load configuration
CONFIG = load_config()

# ====================================================================
# === CONFIGURATION FROM APP_CONFIG.YAML ===
# ====================================================================

# Basic paths
# CONFIG can be None if loading failed. We handle this on the spot.
BASE_DIR = Path(CONFIG['General']['BASE_DIR']) if CONFIG and 'General' in CONFIG and 'BASE_DIR' in CONFIG['General'] else Path(os.getcwd())
OUTPUT_DIR_NAME = CONFIG['General']['OUTPUT_DIR_NAME'] if CONFIG and 'General' in CONFIG else 'output'

# Engine settings
STOCKFISH_PATH = Path(CONFIG['Engine']['STOCKFISH_PATH']) if CONFIG and 'Engine' in CONFIG else Path("stockfish/stockfish-windows-x86-64-avx2.exe")
ENGINE_TIME_LIMIT_MS = CONFIG['Engine']['TIME_LIMIT_MS'] if CONFIG and 'Engine' in CONFIG else 3000
ENGINE_ANALYSIS_DEPTH = CONFIG['Engine']['ANALYSIS_DEPTH'] if CONFIG and 'Engine' in CONFIG else 20

# Utility settings
PYTHON_PATH = CONFIG['Utils']['PYTHON_PATH'] if CONFIG and 'Utils' in CONFIG else 'python'
ENGINE_AUTO_SCRIPT = CONFIG['Utils']['ENGINE_AUTO_SCRIPT'] if CONFIG and 'Utils' in CONFIG else 'engine_auto.py'

# Engine auto settings
NUM_VARIANTS = 3  # Number of variants to analyze
ENGINE_TIMEOUT = 30.0  # Engine timeout

# Set encoding for Windows (Remains, but crash won't happen before it)
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

# Add BASE_DIR to PATH
sys.path.insert(0, str(BASE_DIR))

# =================================================================
# HELPER FUNCTIONS
# =================================================================

def analyze_position(fen_layout, side_to_move, castles, en_passant, orientation, time_limit_ms) -> Tuple[Optional[str], Optional[str]]:
    """Analyze position with Stockfish and return Top N variants."""
    
    complete_fen = f"{fen_layout} {side_to_move} {castles} {en_passant} 0 1"
    time_limit_s = int(time_limit_ms) / 1000.0
    
    logger.debug("Starting analysis...")
    logger.debug(f"Complete FEN: {complete_fen}")
    
    engine = None
    try:
        # Check if FEN is valid
        board = chess.Board(complete_fen)
        logger.debug("FEN is valid")
    except ValueError as e:
        logger.error(f"FEN is not valid: {e}")
        return None, None 
    
    # Stockfish path from configuration
    stockfish_path = STOCKFISH_PATH
    
    if not stockfish_path.exists():
        logger.error(f"Stockfish does not exist at path: {stockfish_path}")
        return None, None
    
    try:
        # Start Stockfish
        engine = chess.engine.SimpleEngine.popen_uci(str(stockfish_path), timeout=ENGINE_TIMEOUT) 
        
        # ------------------------------------------------------------
        # CRITICAL CHANGE: Analysis of Top N variants (multipv)
        # ------------------------------------------------------------
        
        logger.debug(f"Setting time limit for analysis of {NUM_VARIANTS} variants to {time_limit_s:.2f} seconds...")
        
        # Use engine.analyse with multipv
        result_list = engine.analyse(
            board, 
            chess.engine.Limit(time=time_limit_s), 
            multipv=NUM_VARIANTS,
            info=chess.engine.INFO_ALL
        )
        
        # 1. PRINT RESULTS FOR USER
        best_move_san = None
        score_value = None
        
        print("\n=============================================================")
        # Get highest depth for info display
        depth_info = result_list[0].get('depth', '?') if result_list and isinstance(result_list, list) else '?'
        print(f" STOCKFISH TOP {NUM_VARIANTS} VARIANTS (Depth/Time: {depth_info}/{time_limit_s:.2f}s)")
        print("=============================================================")

        for i, info in enumerate(result_list):
            score = info.get("score")
            pv = info.get("pv", [])
            
            # Score formatting (cp or mate)
            score_cp = score.white().score(mate_score=100000) 
            
            if score_cp > 99999: # Mate for white
                score_formatted = f"M+{100001 - score_cp}"
            elif score_cp < -99999: # Mate for black
                score_formatted = f"M-{-100001 - score_cp}"
            elif score_cp is not None:
                score_formatted = f"{'+' if score_cp >= 0 else ''}{score_cp / 100.0:.2f}"
            else:
                score_formatted = "???"

            # Convert principal variation (PV) to SAN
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

            # 2. Save best move and score from 1st variant (for parsing in chess_utils)
            if i == 0 and len(pv) > 0:
                best_move_san = board.san(pv[0])
                score_value = score_formatted
                
        print("=============================================================\n")
        
        # 3. 🛑 CRITICAL CHANGE: PRINT TAGS FOR chess_utils.py (MUST BE AT END)
        # These tags are crucial for regex parsing in chess_utils.py
        if best_move_san:
            print(f"BEST_MOVE: {best_move_san}")
        if score_value:
            print(f"SCORE: {score_value}")
            
        engine.quit()
        return best_move_san, score_value

    except chess.engine.EngineError as e:
        if engine:
            engine.quit()
        logger.error(f"Stockfish error (uci): {e}")
        return None, None
    except Exception as e:
        if engine:
            engine.quit()
        logger.error(f"Unknown error: {e}")
        return None, None


if __name__ == "__main__":
    # Expects 6 arguments
    if len(sys.argv) != 7:
        logger.error("Wrong number of arguments for engine_auto.py. Using default.")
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
            logger.error(f"time_limit_ms is not valid number. Using default {ENGINE_TIME_LIMIT_MS} ms.")
            time_limit_ms = ENGINE_TIME_LIMIT_MS

    analyze_position(fen, stm, cast, ep, orientation, time_limit_ms)