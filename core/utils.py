# core/utils.py
import re
from typing import Optional

def show_chess_progress(step, message, total_steps=5):
    """Simple progress indicator with universal symbols"""
    icons = ["○", "◐", "◓", "◑", "◒", "◎", "◍", "●"]
    current_icon = icons[(step - 1) % len(icons)]
    print(f"  {current_icon} Step {step}/{total_steps}: {message}")

def show_completion(message):
    """Show completion with checkmark"""
    print(f"  ✓ {message}")

def show_error(message):
    """Show error with cross mark"""
    print(f"  ✗ {message}")

def format_stockfish_score(score: Optional[str]) -> Optional[str]:
    """
    Converts Stockfish score from 'M' (mate) or '+X.XX' (pawns) format
    to '+X.XX' (in case raw 'cp85' or similar comes in).
    """
    if score is None:
        return None
        
    # 1. Mate (M)
    if score.startswith(('M', 'm')):
        return score 
    
    # 2. Centipawns/Pawns (X.XX) - If already in correct format, just return it
    if re.match(r"^[+\-]?\d+\.\d{2}$", score):
        return score
    
    # 3. Fallback for Centipawns if raw 'cp85' comes
    if score.startswith('cp'):
        try:
            cp_match = re.search(r"cp([\-\d]+)", score)
            if cp_match:
                cp_value = int(cp_match.group(1))
                pawn_value = cp_value / 100.0
                return f"{'+' if pawn_value >= 0 else ''}{pawn_value:.2f}"
            return score
            
        except ValueError:
            return score
            
    return score

def setup_output_dirs():
    """Creates output directory if it doesn't exist."""
    from core.config import OUTPUT_DIR
    import os
    
    try:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        return True
    except OSError as e:
        return False