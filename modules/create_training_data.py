# C:\Users\marti\ChessProject\custom_fen_system\create_training_data.py

import chess
import chess.svg
import os
from pathlib import Path
# (Predpokladáme, že 'yolo_tools.py' obsahuje funkcie 'convert_to_yolo' a 'create_dataset_structure')
from custom_fen_system.yolo_tools import convert_to_yolo, create_dataset_structure 


# --- NASTAVENIA CESTY ---
BASE_DIR = Path(__file__).resolve().parent.parent # C:\Users\marti\OneDrive\Desktop\ChessProject
FEN_LIST_PATH = BASE_DIR / 'fen_list.txt'
INPUT_IMAGE_DIR = BASE_DIR / 'data' / 'input_images'

def load_fen_map_from_files():
    """
    Načíta FEN pozície z fen_list.txt a priradí ich k .png súborom
    vygenerovaným skriptom image_generator.py.
    """
    print(f"[INFO] Načítavam FEN pozície zo súboru {FEN_LIST_PATH.name} pre anotácie...")
    
    # Načítanie FEN reťazcov
    fen_strings = []
    try:
        with open(FEN_LIST_PATH, 'r') as f:
            for line in f:
                fen = line.strip()
                if fen and not fen.startswith('#'):
                    fen_strings.append(fen)
    except FileNotFoundError:
        print(f"[ERROR] Súbor '{FEN_LIST_PATH.name}' nebol nájdený. Generovanie anotácií zlyhalo.")
        return {}

    # Automatické priradenie FEN k očakávanému názvu súboru
    image_fen_map = {}
    for i, fen_string in enumerate(fen_strings, start=1):
        # Použijeme rovnaký formát názvu, aký je v image_generator.py
        filename = f'pozicia_{i:04}.png' 
        image_fen_map[filename] = fen_string

    return image_fen_map


def main():
    print("--- SPÚŠŤAM GENERÁTOR TRÉNOVACÍCH DÁT ---")
    
    # Krok 1: Automatické načítanie FEN pozícií a priradenie k názvom súborov
    IMAGE_FEN_MAP = load_fen_map_from_files()
    if not IMAGE_FEN_MAP:
        return

    # Krok 2: Vytvorenie základnej štruktúry datasetu
    create_dataset_structure()

    # Krok 3: Konverzia každej FEN pozície na YOLO anotácie
    processed_count = 0
    
    # Prejdeme všetky súbory v priečinku a porovnáme ich s mapou FEN
    for filename, fen_string in IMAGE_FEN_MAP.items():
        if filename.endswith('.png'):
            image_path = INPUT_IMAGE_DIR / filename
            
            # Kontrola, či obrázok skutočne existuje (bol vygenerovaný v kroku 1)
            if image_path.exists():
                convert_to_yolo(fen_string, str(image_path))
                processed_count += 1
            else:
                 print(f"[UPOZORNENIE] PNG súbor pre FEN '{fen_string}' nebol nájdený: {filename}. Preskočené.")

    print(f"--- DÁTA VYGENEROVANÉ ---")
    print(f"Celkovo spracovaných obrázkov: {processed_count}")

if __name__ == '__main__':
    main()