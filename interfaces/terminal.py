# interfaces/terminal.py
import sys
import re
import chess
from typing import Tuple, Optional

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

def display_board_state(fen_layout, orientation="white_bottom"):
    """Visually displays chessboard from FEN layout using ASCII symbols."""
    piece_map = {
        'r': 'r', 'n': 'n', 'b': 'b', 'q': 'q', 'k': 'k', 'p': 'p',
        'R': 'R', 'N': 'N', 'B': 'B', 'Q': 'Q', 'K': 'K', 'P': 'P', 
        ' ': '·'
    }
    
    rows = []
    for row_str in fen_layout.split('/'):
        new_row = ""
        for char in row_str:
            if char.isdigit():
                new_row += piece_map.get(' ', '·') * int(char)
            else:
                new_row += piece_map.get(char, '?')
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
    """Simple position evaluation based on material."""
    material_values = {
        chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, 
        chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0
    }
    score = 0
    
    for piece_type, value in material_values.items():
        score += len(board.pieces(piece_type, chess.WHITE)) * value
        score -= len(board.pieces(piece_type, chess.BLACK)) * value
        
    return score

def ask_for_stockfish_time():
    """Asks user for Stockfish analysis time."""
    from core.config import ENGINE_TIME_LIMIT_MS
    default_time = ENGINE_TIME_LIMIT_MS
    
    print("\n" + "="*50)
    print("STOCKFISH ANALYSIS TIME SETUP")
    print("==================================================")
    print(f"1. Quick analysis (1 second)")
    print(f"2. Medium analysis (3 seconds)")
    print(f"3. Thorough analysis (5 seconds) [default from config: {default_time/1000}s]")
    print("4. Very thorough analysis (10 seconds)")
    print("5. Custom time")
    print("="*50)
    
    while True:
        try:
            choice = input("Enter number (1-5) or Enter for default: ").strip()
            
            if choice == '' or choice == '1':
                print("[SETUP] Stockfish time: 1 second")
                logger.debug("Stockfish time set to: 1 second")
                return 1000
            elif choice == '2':
                print("[SETUP] Stockfish time: 3 seconds")
                logger.debug("Stockfish time set to: 3 seconds")
                return 3000
            elif choice == '3' or not choice:
                print(f"[SETUP] Stockfish time: {default_time/1000} seconds (from config)")
                logger.debug(f"Stockfish time set to: {default_time/1000} seconds (from config)")
                return default_time
            elif choice == '4':
                print("[SETUP] Stockfish time: 10 seconds")
                logger.debug("Stockfish time set to: 10 seconds")
                return 10000
            elif choice == '5':
                try:
                    custom_time = float(input("Enter time in seconds: "))
                    if custom_time <= 0:
                        print(f"Time must be positive number. Using default {default_time/1000}s.")
                        logger.warning(f"Invalid time entered, using default: {default_time/1000}s")
                        return default_time
                    print(f"[SETUP] Stockfish time: {custom_time} seconds")
                    logger.debug(f"Stockfish time set to: {custom_time} seconds")
                    return int(custom_time * 1000)
                except ValueError:
                    print(f"Invalid time. Using default {default_time/1000}s.")
                    logger.warning(f"Invalid time format, using default: {default_time/1000}s")
                    return default_time
            else:
                print("Invalid choice! Enter number 1-5 or Enter.")
        except KeyboardInterrupt:
            return default_time
        except Exception:
            return default_time

def ask_for_orientation():
    """Asks for chessboard orientation."""
    from core.config import FEN_ORIENTATION
    default_orientation = FEN_ORIENTATION
    default_side = 'w' if default_orientation == 'white_bottom' else 'b'
    
    print("\n" + "="*50)
    print("WHAT IS THE CHESSBOARD ORIENTATION?")
    print("==================================================")
    print(f"1. WHITE bottom (white_bottom) [default from config]")
    print("2. BLACK bottom (black_bottom)")
    while True:
        try:
            choice = input("Enter number (1 for WHITE bottom, 2 for BLACK bottom): ")
            if choice == '1' or not choice:
                logger.debug("Orientation set: WHITE bottom")
                return 'white_bottom', 'w'
            elif choice == '2':
                logger.debug("Orientation set: BLACK bottom")
                return 'black_bottom', 'b'
            else:
                print("Invalid choice! Please enter 1 or 2.")
        except KeyboardInterrupt:
            sys.exit(0)

def ask_for_fen_mode():
    print("\n" + "="*60)
    print("FEN CONTEXT SETUP FOR CASTLING AND EN PASSANT")
    print("="*60)
    print("Select mode:")
    print("1. INTERACTIVE mode (Manual Castling/EP setup) [default]")
    print("2. AUTOMATIC mode (DEFAULT Castling/EP based on FEN)")
    print("="*60)
    while True:
        try:
            choice = input("Enter number (1 or 2): ")
            if choice == '1' or not choice:
                logger.debug("FEN mode set: INTERACTIVE")
                return 'interactive'
            elif choice == '2':
                logger.debug("FEN mode set: AUTOMATIC")
                return 'automatic'
            else:
                print("Invalid choice! Please enter 1 or 2.")
        except KeyboardInterrupt:
            sys.exit(0)
        except Exception as e:
            print(f"[ERROR] Error setting up context: {e}. Using INTERACTIVE mode.")
            logger.error(f"Error setting up context: {e}. Using INTERACTIVE mode.")
            return 'interactive'

def get_interactive_context(default_castles='KQkq', default_ep='-'):
    """Interactive configuration of castling and en passant."""
    print("\n" + "="*60)
    print("CONFIGURE CASTLING & EN PASSANT")
    print("="*60)
    
    castles = input(f"Enter Castling rights (e.g. KQkq, Qk, or '-' for none) [default: {default_castles}]: ").strip()
    castles = castles if castles else default_castles
    
    ep = input(f"Enter En Passant target square (e.g. e3, a6, or '-' for none) [default: {default_ep}]: ").strip()
    ep = ep if ep else default_ep

    if ep != '-' and not re.match(r"^[a-h][1-8]$", ep):
        print(f"[WARNING] Invalid En Passant format: {ep}. Using default '-'.")
        logger.warning(f"Invalid En Passant format: {ep}. Using default '-'.")
        ep = '-'
    
    logger.debug(f"Castling rights: {castles}, En Passant: {ep}")
    return castles, ep

def get_automatic_context(fen_layout, last_side_to_move):
    """Automatic configuration based on FEN layout - NO USER INPUT."""
    try:
        board_mock = chess.Board(f"{fen_layout} {last_side_to_move} - - 0 1")
        default_castles = board_mock.epd(usage=True).split(' ')[2]
        if default_castles == '-':
            default_castles = 'KQkq' 
    except Exception:
         default_castles = 'KQkq'
    
    default_ep = '-'
    
    logger.debug(f"Automatic context - Castling: {default_castles}, En Passant: {default_ep}")
    return default_castles, default_ep

def ask_for_next_action(current_side, current_castles, current_ep, current_stockfish_time, orientation, piece_detector, fen_converter):
    """Asks user for next action with comprehensive menu."""
    current_player = 'WHITE' if current_side == 'w' else 'BLACK'
    
    print("\n" + "="*60)
    print("MAIN MENU - Choose option:")
    print("="*60)
    print(f"1. Continue with {current_player} to move [Enter]")
    print("2. Change player to move")
    print("3. Configure Castling & En Passant")
    print("4. Change Stockfish analysis time")
    print("5. Change board orientation")
    print("6. End analysis")
    print("="*60)
    
    while True:
        try:
            choice = input("Enter number (1-6) or Enter for default: ").strip()
            
            if choice == '' or choice == '1':
                print(f"[ACTION] Continuing with {current_player} to move.")
                logger.debug(f"Continuing with {current_player} to move.")
                return 'continue', current_side, current_castles, current_ep, current_stockfish_time, orientation, piece_detector, fen_converter
            elif choice == '2':
                new_side = 'b' if current_side == 'w' else 'w'
                new_player = 'WHITE' if new_side == 'w' else 'BLACK'
                print(f"[ACTION] Changed to {new_player} to move.")
                logger.debug(f"Changed to {new_player} to move.")
                return 'continue', new_side, current_castles, current_ep, current_stockfish_time, orientation, piece_detector, fen_converter
            elif choice == '3':
                print("[ACTION] Opening configuration menu...")
                new_castles, new_ep = get_interactive_context(current_castles, current_ep)
                print(f"[CONFIG] Updated settings:")
                print(f"  • Castling: {new_castles}")
                print(f"  • En Passant: {new_ep}")
                return 'config', current_side, new_castles, new_ep, current_stockfish_time, orientation, piece_detector, fen_converter
            elif choice == '4':
                print("[ACTION] Changing Stockfish analysis time...")
                new_stockfish_time = ask_for_stockfish_time()
                print(f"[CONFIG] Stockfish time updated: {new_stockfish_time/1000:.1f}s")
                return 'config', current_side, current_castles, current_ep, new_stockfish_time, orientation, piece_detector, fen_converter
            elif choice == '5':
                print("\n" + "!"*60)
                print("⚠️  IMPORTANT: Change physical board orientation FIRST!")
                print("!"*60)
                print("Before changing orientation in the app:")
                print("  1. Physically rotate your chessboard")
                print("  2. Make sure white/black pieces are on correct sides") 
                print("  3. The app will automatically capture new screenshots")
                print("  4. Analysis will use the new orientation")
                print("!"*60)
                input("Press Enter to continue with orientation change...")
                
                print("[ACTION] Changing board orientation...")
                new_orientation, new_side = ask_for_orientation()
                print(f"[CONFIG] Orientation updated: {new_orientation.upper()}")
                
                # RE-INICIALIZÁCIA DETECTOROV PODĽA NOVEJ ORIENTÁCIE
                print("[CONFIG] Reinitializing detectors for new orientation...")
                
                # Re-inicializácia piece detectora
                try:
                    from core.config import PIECE_MODEL_PATH
                    from detection.yolo_detector import YOLOChessDetector
                    new_piece_detector = YOLOChessDetector(
                        model_path=PIECE_MODEL_PATH,
                        orientation=new_orientation
                    )
                    print("[CONFIG] Piece detector reinitialized")
                except Exception as e:
                    print(f"[ERROR] Failed to reinitialize piece detector: {e}")
                    # Fallback na pôvodný detector
                    new_piece_detector = piece_detector
                
                # Re-inicializácia FEN convertera
                try:
                    from detection.fen_converter import FENConverter
                    new_fen_converter = FENConverter(orientation=new_orientation)
                    print("[CONFIG] FEN converter reinitialized")
                except Exception as e:
                    print(f"[ERROR] Failed to reinitialize FEN converter: {e}")
                    # Fallback na pôvodný converter
                    new_fen_converter = fen_converter
                
                return 'reinit', new_side, current_castles, current_ep, current_stockfish_time, new_orientation, new_piece_detector, new_fen_converter
            elif choice == '6':
                print("[ACTION] Ending analysis.")
                logger.debug("Ending analysis.")
                return 'quit', current_side, current_castles, current_ep, current_stockfish_time, orientation, piece_detector, fen_converter
            else:
                print("Invalid choice! Enter 1, 2, 3, 4, 5, 6 or Enter.")
        except KeyboardInterrupt:
            return 'quit', current_side, current_castles, current_ep, current_stockfish_time, orientation, piece_detector, fen_converter
        except Exception:
            return 'continue', current_side, current_castles, current_ep, current_stockfish_time, orientation, piece_detector, fen_converter