# custom_fen_system/fen_converter.py - FIXED FOR BOTH ORIENTATIONS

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

class FENConverter:
    def __init__(self, orientation="white_bottom"):
        self.orientation = orientation
        logger.debug(f"FEN converter initialized with orientation: {orientation}")

    def pieces_to_fen(self, pieces):
        """
        Converts detected pieces to FEN notation.
        FIXED: For black_bottom - only flip rows, NOT columns.
        """
        logger.debug("Starting FEN conversion...")
        
        # Array 'board' is ALWAYS ordered according to FEN: board[0] = Rank 8, board[7] = Rank 1
        board = [['' for _ in range(8)] for _ in range(8)]
        
        for (r_visual, c_visual), piece in pieces.items():
            if 0 <= r_visual < 8 and 0 <= c_visual < 8:
                
                if self.orientation == "black_bottom":
                    # BLACK BOTTOM: Only flip rows, keep columns the same
                    # Visual R0C0 (top left) = Rank 1 File a  
                    # Visual R7C7 (bottom right) = Rank 8 File h
                    r_fen = 7 - r_visual   # R0 -> Rank 1 -> index 7, R7 -> Rank 8 -> index 0
                    c_fen = c_visual       # C0 -> File a -> index 0, C7 -> File h -> index 7
                else:
                    # WHITE BOTTOM: NO TRANSFORMATION!
                    # Visual R0C0 (top left) = Rank 8 File a (black pieces)
                    # Visual R7C7 (bottom right) = Rank 1 File h (white pieces)
                    r_fen = r_visual       # R0 -> Rank 8 -> index 0, R7 -> Rank 1 -> index 7
                    c_fen = c_visual       # C0 -> File a -> index 0, C7 -> File h -> index 7
                    
                board[r_fen][c_fen] = piece
                logger.debug(f"R{r_visual}C{c_visual} -> R{r_fen}C{c_fen} ({piece})")

        # Convert each row to FEN format
        fen_rows = []
        
        # Iterate from Rank 8 (index 0) to Rank 1 (index 7)
        for r_fen in range(8):
            row = board[r_fen]
            fen_row = ""
            empty_count = 0
            
            for cell in row:
                if cell == '':
                    empty_count += 1
                else:
                    if empty_count > 0:
                        fen_row += str(empty_count)
                        empty_count = 0
                    fen_row += cell
            
            if empty_count > 0:
                fen_row += str(empty_count)
            
            fen_rows.append(fen_row)
        
        fen = "/".join(fen_rows) 
        
        logger.debug(f"Final FEN: {fen}")
        return fen