# interfaces/terminal_mode.py
import sys
import chess
from typing import Optional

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

def run_terminal_mode():
    """Run the original terminal interactive mode."""
    from core.config import VERSION, BOARD_MODEL_PATH, PIECE_MODEL_PATH, BOARD_DETECTOR_MODULE
    from core.utils import show_chess_progress, show_completion, show_error
    from core.engine import run_stockfish_analysis
    from core.utils import format_stockfish_score
    from interfaces.terminal import (
        ask_for_orientation, ask_for_stockfish_time, ask_for_fen_mode,
        get_interactive_context, get_automatic_context, display_board_state,
        evaluate_position, ask_for_next_action
    )
    
    print(f"♟️ CHESS ANALYZER {VERSION} (TERMINAL MODE)")
    print("="*50 + "\n")

    # 1. SETUP ORIENTATION - DETERMINES WHO MOVES FIRST
    orientation, current_side = ask_for_orientation()
    logger.debug(f"First move: {'WHITE' if current_side == 'w' else 'BLACK'}")
    
    # 2. STOCKFISH TIME SETUP
    stockfish_time_ms = ask_for_stockfish_time()
    
    # 3. Piece detector initialization
    try:
        from detection.yolo_detector import YOLOChessDetector
        piece_detector = YOLOChessDetector(
            model_path=PIECE_MODEL_PATH,
            orientation=orientation
        )
        print("✅ YOLO piece detector initialized successfully")
    except FileNotFoundError as e:
        print(f"[ERROR] YOLO piece model not found: {e}")
        logger.error(f"YOLO piece model not found: {e}")
        try:
             from detection.piece_detector import VisualChessDetector
             piece_detector = VisualChessDetector()
             print("🔄 Using fallback VisualChessDetector")
             logger.debug("Using fallback VisualChessDetector")
        except ImportError:
             print("[FATAL ERROR] Neither YOLO nor FALLBACK detector available.")
             logger.error("Neither YOLO nor FALLBACK detector available.")
             return 1
    except Exception as e:
         print(f"[ERROR] Error initializing YOLO pieces: {e}")
         logger.error(f"Error initializing YOLO pieces: {e}")
         try:
             from detection.piece_detector import VisualChessDetector
             piece_detector = VisualChessDetector()
             print("🔄 Using fallback VisualChessDetector due to YOLO error")
             logger.debug("Using fallback VisualChessDetector due to YOLO error")
         except ImportError:
             print("[FATAL ERROR] Neither YOLO nor FALLBACK detector available.")
             logger.error("Neither YOLO nor FALLBACK detector available.")
             return 1
    
    # 4. FEN converter initialization
    try:
        from detection.fen_converter import FENConverter
        fen_converter = FENConverter(orientation=orientation)
        logger.debug("FEN converter initialized")
    except ImportError:
        print("[ERROR] Module 'fen_converter' could not be loaded.")
        logger.error("Module 'fen_converter' could not be loaded.")
        return 1
    
    # 5. Chessboard detector (BoardDetector) initialization
    board_detector = None
    if BOARD_DETECTOR_MODULE:
        try:
            from board_detector import BoardDetector
            board_detector = BoardDetector(model_path=BOARD_MODEL_PATH) 
            logger.debug(f"Initialized Board Detector (MODE: {board_detector.MODE})")
        except ImportError:
            print("[ERROR] Module 'board_detector' could not be loaded.")
            logger.error("Module 'board_detector' could not be loaded.")
            return 1

    # 6. FEN CONTEXT SETUP
    FEN_MODE = ask_for_fen_mode()

    print("\n" + "#"*60)
    print(f"♟️ CHESSSIGHT {VERSION} - CONTINUOUS ANALYSIS MODE")
    print("#"*60)
    print(f"♟️ Version: {VERSION}")
    print(f"📊 MODE: {FEN_MODE.upper()}")
    print(f"⏱️  Stockfish time: {stockfish_time_ms/1000:.1f}s")
    print(f"🎯 Orientation: {orientation.upper()}")
    print(f"👤 First to move: {'WHITE' if current_side == 'w' else 'BLACK'}")
    print(f"🔄 Board detection: {board_detector.MODE if board_detector else 'N/A'}")
    print(f"🎯 Piece detection: {'YOLO' if hasattr(piece_detector, 'model') else 'VISUAL'}")
    print("#"*60 + "\n")
    
    current_castles = 'KQkq'
    current_ep = '-'

    # PRVÁ INICIALIZÁCIA PODĽA MÓDU - IBA RAZ NA ZAČIATKU
    if FEN_MODE == 'automatic':
        print("[INIT] Automatic mode - using default castling and en passant")
        current_castles, current_ep = 'KQkq', '-'
    else:
        print("[INIT] Interactive mode - initial configuration")
        current_castles, current_ep = get_interactive_context(current_castles, current_ep)

    try:
        while True:
            print("\n" + "═"*80)
            print(f"🔄 ANALYSIS CYCLE STARTED")
            print("═"*80)
            
            # 1. GET NEW IMAGE
            show_chess_progress(1, "Capturing screenshot...")
            if board_detector:
                 raw_image = board_detector.capture_screenshot()
                 if raw_image is None:
                     show_error("Failed to capture screenshot")
                     break
                 show_completion("Screenshot captured")
                 
                 # Detekcia šachovnice
                 show_chess_progress(2, "Detecting chessboard...")
                 logger.debug("Detecting and transforming chessboard...")
                 
                 try:
                     image = board_detector.detect_and_crop_board(raw_image)
                 except AttributeError:
                     show_error("Method 'detect_and_crop_board' not found in BoardDetector")
                     break

                 if image is None or image.size == 0:
                     show_error("Chessboard detection failed")
                     break
                 show_completion("Chessboard detected and cropped")
                 
            else:
                 show_error("BoardDetector not initialized")
                 break
            
            # 2. PIECE DETECTION AND FEN CONVERSION
            show_chess_progress(3, "Detecting chess pieces...")
            logger.debug("Starting piece detection...")
            
            # USE ORIGINAL IMAGE WITHOUT PREPROCESSING
            pieces_data = piece_detector.detect_pieces(image)
            show_completion(f"Detected {len(pieces_data)} pieces")
            
            show_chess_progress(4, "Converting to FEN notation...")
            safe_fen = fen_converter.pieces_to_fen(pieces_data)
            
            if safe_fen is None:
                 show_error("FEN conversion failed")
                 break
            show_completion("FEN conversion completed")

            # 3. DISPLAY DETECTED POSITION
            print("\n" + "="*60)
            print("🎯 DETECTED CHESSBOARD POSITION")
            print("="*60)
            display_board_state(safe_fen, orientation)
            
            print(f"\n📊 POSITION ANALYSIS:")
            print(f"   • Player to move: {'WHITE ⚪' if current_side == 'w' else 'BLACK ⚫'}")
            print(f"   • Board orientation: {orientation.upper()}")
            print(f"   • Detected pieces: {len(pieces_data)}")
            print(f"   • FEN mode: {FEN_MODE.upper()}")
            print(f"   • Castling rights: {current_castles}")
            print(f"   • En Passant: {current_ep}")

            # 6. COMPLETE FEN AND VALIDATION
            complete_fen = f"{safe_fen} {current_side} {current_castles} {current_ep} 0 1"
            try:
                board = chess.Board(complete_fen) 
                logger.debug("Complete FEN is valid")
            except ValueError as e:
                print(f"[ERROR] FEN is not valid: {e}. Skipping analysis.")
                logger.error(f"FEN is not valid: {e}")
                break
                
            # 7. POSITION ANALYSIS WITH STOCKFISH
            show_chess_progress(5, "Analyzing position with Stockfish...")
            print(f"\n🚀 ANALYZING POSITION WITH STOCKFISH (Move: {'WHITE' if current_side == 'w' else 'BLACK'}, Time: {stockfish_time_ms/1000:.1f}s)...")
            logger.debug(f"Analyzing position with Stockfish (Move: {'WHITE' if current_side == 'w' else 'BLACK'})")
            best_move_stockfish, stockfish_score = run_stockfish_analysis(
                fen_layout=safe_fen,
                side_to_move=current_side,
                castles=current_castles,
                en_passant=current_ep,
                orientation=orientation,
                time_limit_ms=stockfish_time_ms
            )
            show_completion("Stockfish analysis completed")

            # 8. FINAL SUMMARY
            try:
                
                print("\n" + "="*60)
                print("CHESS ANALYSIS - FINAL SUMMARY")
                print("=============================================================")
                print(f"POSITION: {safe_fen}")
                print(f"PLAYER TO MOVE: {'WHITE' if current_side == 'w' else 'BLACK'}")
                
                # Score formatting for final summary
                formatted_score = format_stockfish_score(stockfish_score)
                
                if formatted_score:
                    print(f"POSITION EVALUATION: {formatted_score}")
                else:
                    position_score = evaluate_position(board)
                    print(f"POSITION EVALUATION (Material): {'+' if position_score > 0 else ''}{position_score:.2f}")

                print("="*60)
                
                if best_move_stockfish:
                    print(f"\n💡 BEST MOVE (STOCKFISH): {best_move_stockfish}")
                    logger.debug(f"Best move: {best_move_stockfish}, Score: {formatted_score}")
                else:
                    print("\n⚠️ BEST MOVE: Not detected (Stockfish/Parsing Error)")
                    logger.warning("Best move not detected")
                
            except Exception as e:
                 print(f"[ERROR] Error in final summary: {e}")
                 logger.error(f"Error in final summary: {e}")

            # MAIN MENU FOR NEXT ACTION
            while True:
                action, current_side, current_castles, current_ep, stockfish_time_ms, orientation, piece_detector, fen_converter = ask_for_next_action(
                    current_side, current_castles, current_ep, stockfish_time_ms, orientation, piece_detector, fen_converter
                )
                
                if action == 'continue':
                    break  # Exit the menu loop and continue to next analysis
                elif action == 'config':
                    # Stay in menu to show updated configuration
                    continue
                elif action == 'reinit':
                    # Re-inicializácia pre novú orientáciu - ukáž malú šachovnicu
                    print(f"\n🔄 NEW ORIENTATION: {orientation.upper()}")
                    print(f"👤 Player to move: {'WHITE' if current_side == 'w' else 'BLACK'}")
                    
                    # Ukáž pomocnú šachovnicu s novou orientáciou
                    print("\n🧭 BOARD ORIENTATION GUIDE:")
                    display_board_state("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR", orientation)
                    
                    break  # Pokračuj s novými nastaveniami
                elif action == 'quit':
                    print("\n" + "="*50)
                    print("ANALYSIS ENDED")
                    print("="*50)
                    logger.debug("Analysis ended")
                    return 0

    except KeyboardInterrupt:
        print("\nAnalysis terminated by user (Ctrl+C).")
        logger.debug("Analysis terminated by user")
        return 0
    except Exception as e:
        print(f"\n[ERROR] Unexpected error in main loop: {e}")
        logger.error(f"Unexpected error in main loop: {e}")
        return 1

    print("\n" + "="*50)
    print("ANALYSIS ENDED")
    print("="*50)
    logger.debug("Analysis ended")
    return 0