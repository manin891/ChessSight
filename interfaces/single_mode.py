# interfaces/single_mode.py
import json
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

# interfaces/single_mode.py
import json

def run_single_mode(args):
    """Run single analysis mode with command line arguments."""
    from core.config import VERSION
    from interfaces.web import run_single_analysis
    from interfaces.terminal import display_board_state
    
    print(f"♟️ CHESS ANALYZER {VERSION} (SINGLE ANALYSIS MODE)")
    print("="*50)
    
    result = run_single_analysis(
        orientation=args.orientation,
        stockfish_time_ms=args.time,
        side_to_move=args.side,
        castles=args.castles,
        en_passant=args.en_passant
    )
    
    if result:
        # DÔLEŽITÉ: Vypíš výstup v STAROM FORMÁTE pre app.py
        print(f"FEN: {result['fen']}")
        print(f"BEST_MOVE: {result['best_move']}") 
        print(f"SCORE: {result['score']}")
        print(f"Detected {result['pieces_detected']} pieces")
        print(f"Orientation: {result['orientation']}")
        
        # Display board
        display_board_state(result['fen'], result['orientation'])
        
        # Show variants if available
        if result.get('variants'):
            print("\n--- TOP VARIANTS ---")
            for variant in result['variants']:
                print(f"{variant['depth']}. {variant['score']} {variant['moves']}")
        
        # Save to file if requested
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(result, f, indent=2)
            print(f"Results saved to: {args.output}")
        
        return 0  # úspech
    else:
        print("❌ Analysis failed")
        return 1  # chyba