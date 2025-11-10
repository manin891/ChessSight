# core/__init__.py
from .piece_detector import ImprovedChessDetector
from .fen_convorter import FENConverter

class CustomFENSystem:
    def __init__(self, orientation="white_bottom"):
        self.detector = ImprovedChessDetector()
        self.converter = FENConverter(orientation=orientation)
        print(f"[INFO] IMPROVED FEN system initialized")
        
    def board_to_fen(self, board_image):
        """Main function - converts chessboard image to FEN"""
        print("[INFO] Starting PIECE RECOGNITION...")
        
        # 1. Recognize pieces
        pieces = self.detector.detect_pieces(board_image)
        
        # 2. Convert to FEN
        fen = self.converter.pieces_to_fen(pieces)
        
        return fen

# Export classes
__all__ = ['CustomFENSystem', 'ImprovedChessDetector', 'FENConverter']