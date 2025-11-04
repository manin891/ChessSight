# custom_fen_system/__init__.py
from .piece_detector import ImprovedChessDetector
from .fen_converter import FENConverter

class CustomFENSystem:
    def __init__(self, orientation="white_bottom"):
        self.detector = ImprovedChessDetector()
        self.converter = FENConverter(orientation=orientation)
        print(f"[INFO] VYLEPŠENÝ FEN systém inicializovaný")
        
    def board_to_fen(self, board_image):
        """Hlavná funkcia - konvertuje obrázok šachovnice na FEN"""
        print("[INFO] Spúšťam ROZPOZNÁVANIE FIGÚROK...")
        
        # 1. Rozpoznaj figúrky
        pieces = self.detector.detect_pieces(board_image)
        
        # 2. Konvertuj na FEN
        fen = self.converter.pieces_to_fen(pieces)
        
        return fen

# Export tried
__all__ = ['CustomFENSystem', 'ImprovedChessDetector', 'FENConverter']