# C:\Users\marti\ChessProject\start_training.py

import os
from ultralytics import YOLO 
from pathlib import Path 

def start_yolo_training():
    print("--- SPÚŠŤAM TRÉNOVANIE YOLOv8 ---")
    
    # Dynamické vytvorenie absolútnej cesty k YAML súboru
    BASE_DIR = Path(__file__).resolve().parent
    YAML_PATH = BASE_DIR / 'custom_fen_system' / 'yolo_dataset' / 'chess_pieces.yaml'
    
    if not YAML_PATH.exists():
        print(f"[ERROR] Konfiguračný súbor YAML nebol nájdený na očakávanej ceste: {YAML_PATH}")
        return

    # Načítanie základného modelu (yolov8n.pt sa automaticky stiahne)
    model = YOLO('yolov8n.pt') 
    
    # TRÉNOVANIE
    # KĽÚČOVÉ ARGUMENTY: val=False (kvôli chybe s 2 obrázkami) a workers=0 (pre stabilitu na CPU)
    results = model.train(
        data=str(YAML_PATH), 
        epochs=200,                                               
        imgsz=416,                                                
        project='runs/detect',                                    
        name='yolo_chess_pieces_FINAL_V3',                       
        device='cpu',
        val=False,         # Preskočí kontrolu validačného setu
        workers=0          # Stabilita na CPU
    )
    
    print("--- TRÉNOVANIE DOKONČENÉ ---")

if __name__ == '__main__':
    start_yolo_training()