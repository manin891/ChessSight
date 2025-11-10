# app.py - FINÁLNA VERZIA IBA S RÝCHLOU ANALÝZOU
from flask import Flask, render_template, request, jsonify
import subprocess
import sys
from pathlib import Path
import json
import logging
import re
import threading

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# CORS
@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

@app.route('/')
def index():
    return render_template('index.html', version="1.0.0", chesssight_available=True)

@app.route('/stop-analysis', methods=['POST'])
def stop_analysis():
    """Zastavenie analýzy - zachovaná pre kompatibilitu"""
    logger.info("🛑 Stop analysis requested")
    return jsonify({'success': True, 'message': 'Analysis stopped'})

def uci_to_san_move(uci_move):
    """Convert UCI move to SAN with debug"""
    if not uci_move or uci_move == '0':
        return uci_move
    
    castling_moves = {
        'e1g1': 'O-O', 'e1c1': 'O-O-O',  
        'e8g8': 'O-O', 'e8c8': 'O-O-O',
        'O-O': 'O-O', 'O-O-O': 'O-O-O',
    }
    
    if uci_move in castling_moves:
        return castling_moves[uci_move]
    
    return uci_move

def transform_fen_for_stockfish(fen, orientation):
    """
    Transforms FEN for Stockfish analysis when black_bottom is selected.
    ROVNAKÁ FUNKCIA AKO V core/engine.py - LEN PRE ENGINE!
    """
    if orientation != "black_bottom" or not fen:
        return fen
    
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

@app.route('/analyze-fast', methods=['POST'])
def analyze_fast():
    """🚀 RÝCHLA ANALÝZA S PRIAMYM VOLANÍM A VARIANTAMI"""
    try:
        # 🚀 PRIAMY IMPORT VŠETKÉHO ČO POTREBUJEME
        from detection.board_detector import BoardDetector
        from detection.yolo_detector import YOLOChessDetector
        from detection.fen_converter import FENConverter
        from core.engine import run_stockfish_analysis
        from core.config import BOARD_MODEL_PATH, PIECE_MODEL_PATH
        
        data = request.get_json()
        orientation = data.get('orientation', 'white_bottom')
        stockfish_time_ms = int(data.get('stockfish_time_ms', 3000))
        side_to_move = data.get('side_to_move', 'w')
        castling = data.get('castling', 'KQkq')
        en_passant = data.get('en_passant', '-')
        
        logger.info(f"🚀 RÝCHLA ANALÝZA: {orientation}, {stockfish_time_ms}ms")
        
        # 🚀 INICIALIZÁCIA DETEKTOROV
        board_detector = BoardDetector(model_path=BOARD_MODEL_PATH)
        piece_detector = YOLOChessDetector(
            model_path=PIECE_MODEL_PATH,
            orientation=orientation
        )
        fen_converter = FENConverter(orientation=orientation)
        
        # 🚀 ANALÝZA - ROVNAKO AKO V TERMINAL MODE
        print("📸 Capturing screenshot...")
        raw_image = board_detector.capture_screenshot()
        if raw_image is None:
            return jsonify({'success': False, 'error': 'Screenshot failed'})
            
        print("🎯 Detecting chessboard...")
        image = board_detector.detect_and_crop_board(raw_image)
        if image is None:
            return jsonify({'success': False, 'error': 'Board detection failed'})
        
        print("♟️ Detecting pieces...")
        pieces_data = piece_detector.detect_pieces(image)
        
        print("📝 Converting to FEN...")
        safe_fen = fen_converter.pieces_to_fen(pieces_data)
        if safe_fen is None:
            return jsonify({'success': False, 'error': 'FEN conversion failed'})
        
        print("🤖 Running Stockfish analysis...")
        
        # 🚀 KRITICKÁ ZMENA: Použijeme engine_auto.py priamo pre varianty
        from core.engine_auto import analyze_position
        
        # ⚡ DÔLEŽITÉ: Transformuj FEN LEN PRE ENGINE - rovnako ako v terminali
        engine_fen = transform_fen_for_stockfish(safe_fen, orientation)
        
        # Dočasné presmerovanie stdout na zachytenie variant
        import sys
        from io import StringIO
        old_stdout = sys.stdout
        sys.stdout = captured_output = StringIO()
        
        try:
            # Spustíme analýzu a zachytíme výstup
            best_move, score = analyze_position(
                fen_layout=engine_fen,  # ⚡ POUŽITÉ TRANSFORMOVANÉ FEN PRE ENGINE
                side_to_move=side_to_move,
                castles=castling,
                en_passant=en_passant,
                orientation=orientation,
                time_limit_ms=stockfish_time_ms
            )
        finally:
            sys.stdout = old_stdout
        
        # Spracovanie zachyteného výstupu pre varianty
        variants = []
        output_lines = captured_output.getvalue().split('\n')
        for line in output_lines:
            if line.startswith('[') and 'Score:' in line and 'PV:' in line:
                try:
                    match = re.match(r'\[(\d+)\]\s+Score:\s+([+\-M][^\s|]+).*PV:\s+(.+)', line)
                    if match:
                        variants.append({
                            'depth': int(match.group(1)),
                            'score': match.group(2),
                            'moves': match.group(3)
                        })
                except:
                    pass
        
        # 🚀 VÝSLEDOK S VARIANTAMI
        return jsonify({
            'success': True,
            'fen': safe_fen,  # ⚡ PÔVODNÉ FEN pre zobrazenie
            'best_move': best_move,
            'score': score,
            'pieces_detected': len(pieces_data),
            'orientation': orientation,
            'side_to_move': side_to_move,
            'castling': castling,
            'en_passant': en_passant,
            'variants': variants  # 🎯 TERAZ S VARIANTAMI!
        })
        
    except Exception as e:
        logger.error(f"❌ Rýchla analýza zlyhala: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Fast analysis failed: {str(e)}'
        })

if __name__ == '__main__':
    logger.info("🚀 ChessSight - RÝCHLA ANALÝZA S VARIANTAMI")
    app.run(debug=False, host='0.0.0.0', port=5000)