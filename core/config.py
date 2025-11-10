# core/config.py
import yaml
from pathlib import Path
import sys

def load_config():
    """Loads configuration from app_config.yaml"""
    config_path = Path(__file__).parent.parent / "app_config.yaml"
    try:
        with open(config_path, 'r', encoding='utf-8') as file:
            config = yaml.safe_load(file)
        return config
    except Exception as e:
        print(f"[CONFIG ERROR] Error loading configuration: {e}")
        sys.exit(1)

# Load configuration
CONFIG = load_config()

# Basic paths
BASE_DIR = Path(CONFIG['General']['BASE_DIR'])
OUTPUT_DIR = BASE_DIR / CONFIG['General']['OUTPUT_DIR_NAME']
TEMPLATES_DIR = BASE_DIR / CONFIG['General']['TEMPLATES_DIR_NAME']
VERSION = CONFIG['General']['VERSION']

# Model paths
BOARD_MODEL_PATH = Path(CONFIG['Detection']['Board']['MODEL_PATH'])
PIECE_MODEL_PATH = Path(CONFIG['Detection']['Piece']['MODEL_PATH'])

# Thresholds - OPRAVA: Konvertujeme na float
BOARD_CONF_THRESHOLD = float(CONFIG['Detection']['Board']['CONF_THRESHOLD'])
BOARD_IOU_THRESHOLD = float(CONFIG['Detection']['Board']['IOU_THRESHOLD'])
PIECE_CONF_THRESHOLD = float(CONFIG['Detection']['Piece']['CONF_THRESHOLD'])

# FEN settings
FEN_ORIENTATION = "white_bottom"

# Chess Engine settings
STOCKFISH_PATH = Path(CONFIG['Engine']['STOCKFISH_PATH'])
ENGINE_TIME_LIMIT_MS = CONFIG['Engine']['TIME_LIMIT_MS']
ENGINE_ANALYSIS_DEPTH = CONFIG['Engine']['ANALYSIS_DEPTH']

# Other constants
BOARD_DETECTOR_MODULE = "board_detector"
ENGINE_AUTO_SCRIPT = BASE_DIR / "core" / "engine_auto.py"