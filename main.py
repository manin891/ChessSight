# main.py
import sys
import argparse
from pathlib import Path
import atexit

# Add BASE_DIR to PATH for local imports
BASE_DIR = Path(__file__).parent
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(BASE_DIR / "core"))
sys.path.insert(0, str(BASE_DIR / "interfaces"))
sys.path.insert(0, str(BASE_DIR / "detection"))

# ====================================================================
# === STREAMING CLEANUP REGISTRATION ===
# ====================================================================

def cleanup_streaming():
    """Vyčistenie streaming screenshotov pri ukončení aplikácie"""
    try:
        from interfaces.web import stop_streaming
        stop_streaming()
        print("🔴 Screenshot streaming stopped")
    except Exception as e:
        print(f"🔴 Cleanup error: {e}")

# 🚀 Registruj cleanup funkciu
atexit.register(cleanup_streaming)

# ====================================================================
# === YOLO INITIALIZATION ===
# ====================================================================

try:
    from ultralytics import YOLO
    from core.config import PIECE_MODEL_PATH
    print(f"🔍 [MAIN] Initializing YOLO from: {PIECE_MODEL_PATH}")
    # Len inicializácia - bez class definition
except ImportError as e:
    print(f"🔍 [MAIN] Ultralytics not available: {e}")

# ====================================================================
# === COMMAND LINE ARGUMENT PARSING ===
# ====================================================================

def parse_arguments():
    """Parse command line arguments for different modes."""
    from core.config import VERSION
    
    parser = argparse.ArgumentParser(description=f"ChessSight {VERSION} - Chess Analysis Tool")
    
    parser.add_argument(
        '--mode', 
        choices=['terminal', 'web', 'single'],
        default='terminal',
        help='Run mode: terminal (interactive), web (Flask UI), or single (one-time analysis)'
    )
    
    parser.add_argument(
        '--orientation',
        choices=['white_bottom', 'black_bottom'],
        default='white_bottom',
        help='Board orientation'
    )
    
    parser.add_argument(
        '--time',
        type=int,
        default=3000,
        help='Stockfish analysis time in milliseconds'
    )
    
    parser.add_argument(
        '--side',
        choices=['w', 'b'],
        default='w',
        help='Side to move'
    )
    
    parser.add_argument(
        '--castles',
        type=str,
        default='KQkq',
        help='Castling rights (e.g. KQkq, K, kq, -)'
    )
    
    parser.add_argument(
        '--en-passant',
        dest='en_passant',
        type=str,
        default='-',
        help='En passant target square (e.g. e3, a6, -)'
    )
    
    parser.add_argument(
        '--output',
        type=str,
        help='Output file for single analysis results (JSON)'
    )
    
    return parser.parse_args()

def main():
    """Main entry point with multiple run modes."""
    
    # Parse command line arguments
    args = parse_arguments()
    
    # Show banner only in terminal mode
    if args.mode == 'terminal':
        print(r"""
   ____ _                          ____  _       _     _   
  / ___| |__   ___  ___ ___  ___  / ___|(_) __ _| |__ | |_ 
 | |   | '_ \ / _ \/ __/ __|/ _ \ \___ \| |/ _` | '_ \| __|
 | |___| | | |  __/\__ \__ \  __/  ___) | | (_| | | | | |_ 
  \____|_| |_|\___||___/___/\___| |____/|_|\__, |_| |_|\__|
                                           |___/           
        """)
    
    # Setup output directories
    from core.utils import setup_output_dirs
    if not setup_output_dirs():
        return 1
    
    # Run appropriate mode
    try:
        if args.mode == 'terminal':
            from interfaces.terminal_mode import run_terminal_mode
            return run_terminal_mode()
        elif args.mode == 'web':
            from interfaces.web import run_web_mode
            return run_web_mode()
        elif args.mode == 'single':
            from interfaces.single_mode import run_single_mode
            return run_single_mode(args)
        else:
            print(f"Unknown mode: {args.mode}")
            return 1
    except KeyboardInterrupt:
        print("\n\n🔴 Application interrupted by user")
        return 0
    except Exception as e:
        print(f"\n\n🔴 Application error: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())