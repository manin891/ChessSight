# Chess Detection System ♟️

AI-powered chess position detection using YOLOv8 and computer vision.

## Features
- **YOLOv8 Board Detection** - Automatic chessboard localization
- **Piece Recognition** - ML-based piece classification 
- **FEN Generation** - Convert visual position to standard notation
- **Stockfish Integration** - Engine analysis and move suggestions
- **Dual Detection Modes** - YOLO + fallback visual heuristics

## Project Structure
ChessProject/
├── custom_fen_system/
│ ├── board_detector.py # Chessboard detection
│ ├── piece_detector.py # Visual fallback detection
│ ├── yolo_detector.py # YOLO piece detection
│ ├── fen_converter.py # FEN notation generator
│ └── fen_validator.py # Position validation
├── output/ # Screenshots & processed images
├── templates/ # Reference images
├── runs/detect/ # YOLO model weights
│ ├── board_yolo_model/
│ └── piece_yolo_model/
├── stockfish/ # Chess engine
└── app_config.yaml # Configuration


## Installation

1. **Clone & Setup**
```bash
git clone <your-repo>
cd ChessProject
python -m venv venv
venv\Scripts\activate  # Windows
```

## Install Dependencies
```bash
pip install -r requirements.txt
```

## Configure Paths
Edit app_config.yaml with your paths:

```bash
BASE_DIR: "C:\\Your\\Project\\Path"
STOCKFISH_PATH: "C:\\Your\\Project\\Path\\stockfish\\stockfish.exe"
```

## Models Required
- Board Detection Model: runs/detect/board_yolo_model/weights/best.pt
- Piece Detection Model: runs/detect/piece_yolo_model/weights/best.pt
- Stockfish Engine: Download and place in stockfish/ folder

## Requirements
- Python 3.10.10
- OpenCV, YOLOv8, Stockfish
- See requirements.txt for full list
