# custom_fen_system/fen_converter.py - OPRAVENÉ PRE WHITE_BOTTOM

class FENConverter:
    def __init__(self, orientation="white_bottom"):
        self.orientation = orientation
        print(f"[INFO] FEN converter inicializovaný s orientáciou: {orientation}")

    def pieces_to_fen(self, pieces):
        """
        Konvertuje detegované figúrky na FEN notáciu.
        OPRAVA: Pre white_bottom - žiadna transformácia, pre black_bottom - flip riadkov aj stĺpcov.
        """
        print("[FEN CONVERTER] Začínam konverziu na FEN...")
        
        # Pole 'board' je VŽDY usporiadané podľa FEN: board[0] = Rank 8, board[7] = Rank 1
        board = [['' for _ in range(8)] for _ in range(8)]
        
        for (r_visual, c_visual), piece in pieces.items():
            if 0 <= r_visual < 8 and 0 <= c_visual < 8:
                
                if self.orientation == "black_bottom":
                    # BLACK BOTTOM: Kompletná transformácia - flip riadkov AJ stĺpcov
                    # Vizuálne R0C0 (ľavý horný) = Rank 1 File h
                    # Vizuálne R7C7 (pravý dolný) = Rank 8 File a
                    r_fen = 7 - r_visual   # R0 -> Rank 1 -> index 7, R7 -> Rank 8 -> index 0
                    c_fen = 7 - c_visual   # C0 -> File h -> index 7, C7 -> File a -> index 0
                else:
                    # WHITE BOTTOM: ŽIADNA TRANSFORMÁCIA!
                    # Vizuálne R0C0 (ľavý horný) = Rank 8 File a (čierne figúrky)
                    # Vizuálne R7C7 (pravý dolný) = Rank 1 File h (biele figúrky)
                    r_fen = r_visual       # R0 -> Rank 8 -> index 0, R7 -> Rank 1 -> index 7
                    c_fen = c_visual       # C0 -> File a -> index 0, C7 -> File h -> index 7
                    
                board[r_fen][c_fen] = piece
                print(f"  [FEN-DEBUG] R{r_visual}C{c_visual} -> R{r_fen}C{c_fen} ({piece})")

        # Konverzia každého riadku na FEN formát
        fen_rows = []
        
        # Iterujeme od Rank 8 (index 0) po Rank 1 (index 7)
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
        
        print(f"[FEN CONVERTER] Konečný FEN: {fen}")
        return fen