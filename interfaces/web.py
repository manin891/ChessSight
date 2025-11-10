# interfaces/web.py - VERZIA S STREAMING SCREENSHOTS
import subprocess
import sys
import re
from typing import Dict, Any, Optional, List
import concurrent.futures
import time

try:
    from core.logger_config import logger
except ImportError as e:
    class DummyLogger:
        def debug(self, msg): 
            print(f"[DEBUG] {msg}")
        def info(self, msg): print(f"[INFO] {msg}")
        def warning(self, msg): print(f"[WARNING] {msg}")
        def error(self, msg): print(f"[ERROR] {msg}")
    logger = DummyLogger()

# 🚀 GLOBAL STREAMING CONTROLLER
_streaming_detector = None

def init_streaming():
    """Inicializuje globálny streaming detector"""
    global _streaming_detector
    if _streaming_detector is None:
        from detection.board_detector import BoardDetector
        from core.config import BOARD_MODEL_PATH
        _streaming_detector = BoardDetector(model_path=BOARD_MODEL_PATH)
        _streaming_detector.start_screenshot_stream()
        logger.debug("🚀 Global screenshot stream initialized")

def stop_streaming():
    """Zastaví globálny streaming"""
    global _streaming_detector
    if _streaming_detector:
        _streaming_detector.stop_screenshot_stream()
        _streaming_detector = None
        logger.debug("🛑 Global screenshot stream stopped")

def run_single_analysis(orientation="white_bottom", stockfish_time_ms=3000, side_to_move="w", 
                       castles="KQkq", en_passant="-", fen_mode="automatic"):
    """
    Zjednodušená funkcia pre jednu analýzu pozície pre WEB UI
    S STREAMING SCREENSHOTS
    """
    try:
        logger.info(f"Starting single analysis: orientation={orientation}, time={stockfish_time_ms}ms, side={side_to_move}")
        
        # 🚀 INICIALIZUJ STREAMING
        init_streaming()
        
        # Inicializácia detektorov
        from core.config import PIECE_MODEL_PATH, ENGINE_AUTO_SCRIPT
        from core.engine import run_stockfish_analysis
        
        from detection.yolo_detector import YOLOChessDetector
        piece_detector = YOLOChessDetector(
            model_path=PIECE_MODEL_PATH,
            orientation=orientation
        )
        
        from detection.fen_converter import FENConverter
        fen_converter = FENConverter(orientation=orientation)
        
        # 1. 🚀 ZÍSKAJ SCREENSHOT Z STREAMU (OKAMŽITE)
        print("📸 Getting screenshot from stream...")
        raw_image = _streaming_detector.get_latest_screenshot()
        if raw_image is None:
            # Fallback - počkaj na screenshot
            print("🕒 Waiting for screenshot from stream...")
            raw_image = _streaming_detector.wait_for_screenshot(timeout=1.0)
        
        if raw_image is None:
            # Ultimate fallback - klasický screenshot
            print("⚠️ Using fallback screenshot capture...")
            raw_image = _streaming_detector.capture_screenshot()
            
        if raw_image is None:
            logger.error("Failed to capture screenshot")
            return None
            
        # 2. Detekuj šachovnicu
        print("🎯 Detecting chessboard...")
        image = _streaming_detector.detect_and_crop_board(raw_image)
        if image is None or image.size == 0:
            logger.error("Chessboard detection failed")
            return None
        
        # 3. 🚀 PARALELNE: Piece detection + FEN príprava
        print("♟️ PARALELNE: Detekcia figúrok + FEN príprava...")
        
        def detect_pieces():
            return piece_detector.detect_pieces(image)
        
        def prepare_fen():
            return fen_converter
        
        with concurrent.futures.ThreadPoolExecutor() as executor:
            pieces_future = executor.submit(detect_pieces)
            fen_future = executor.submit(prepare_fen)
            
            pieces_data = pieces_future.result()
            fen_converter_ready = fen_future.result()
        
        logger.info(f"Detected {len(pieces_data)} pieces")
        
        # 4. Konvertuj na FEN
        print("📝 Converting to FEN...")
        safe_fen = fen_converter_ready.pieces_to_fen(pieces_data)
        if safe_fen is None:
            logger.error("FEN conversion failed")
            return None
        
        # 5. Spusti Stockfish analýzu
        print("🤖 Running Stockfish analysis...")
        best_move, score = run_stockfish_analysis(
            fen_layout=safe_fen,
            side_to_move=side_to_move,
            castles=castles,
            en_passant=en_passant,
            orientation=orientation,
            time_limit_ms=stockfish_time_ms
        )
        
        # Varianty
        variants = []
        cmd = [
            sys.executable,
            str(ENGINE_AUTO_SCRIPT),
            safe_fen,
            side_to_move,
            castles,
            en_passant,
            orientation,
            str(stockfish_time_ms)
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='ignore'
        )
        
        for line in result.stdout.split('\n'):
            line = line.strip()
            if re.match(r'^\d+\.\s+[+\-M]', line):
                try:
                    match = re.match(r'(\d+)\.\s+([+\-M][^\s]+)\s+(.+)', line)
                    if match:
                        variants.append({
                            'depth': int(match.group(1)),
                            'score': match.group(2),
                            'moves': match.group(3)
                        })
                except:
                    pass
        
        print("✅ Analysis completed successfully")
        
        return {
            'fen': safe_fen,
            'best_move': best_move,
            'score': score,
            'pieces_detected': len(pieces_data),
            'orientation': orientation,
            'side_to_move': side_to_move,
            'variants': variants
        }
        
    except Exception as e:
        logger.error(f"Error in single analysis: {e}")
        print(f"❌ Analysis failed: {e}")
        return None

def run_quick_analysis(orientation="white_bottom"):
    """
    Rýchla analýza s prednastavenými parametrami pre UI
    """
    return run_single_analysis(
        orientation=orientation,
        stockfish_time_ms=3000,
        side_to_move='w',
        castles='KQkq',
        en_passant='-'
    )

def run_web_mode():
    """Run Flask web UI mode."""
    print(f"♟️ CHESS ANALYZER (WEB UI MODE)")
    print("="*50)
    print("Starting Flask web server...")
    
    try:
        # 🚀 INICIALIZUJ STREAMING PRI ŠTARTE
        init_streaming()
        
        from app import app, socketio
        print("✅ Flask app imported successfully")
        print("🌐 Starting web server at http://localhost:5000")
        
        socketio.run(app, 
                    debug=True, 
                    host='0.0.0.0', 
                    port=5000,
                    use_reloader=False)
    except ImportError as e:
        print(f"❌ Failed to import Flask app: {e}")
        print("Please make sure Flask is installed and app.py exists")
        return 1
    except Exception as e:
        print(f"❌ Error starting web server: {e}")
        return 1
    finally:
        # 🚀 ZASTAV STREAMING PRI UKONČENÍ
        stop_streaming()
    
    return 0