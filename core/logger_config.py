# models/logger_config.py
import logging
import sys
import yaml
from pathlib import Path

class ChessLogger:
    """Simple logger that respects config levels without changing functionality"""
    
    def __init__(self):
        self.logger = None
        self.setup_logging()
    
    def setup_logging(self):
        """Setup logging based on app_config.yaml"""
        try:
            config_path = Path(__file__).parent.parent / "app_config.yaml"
            with open(config_path, 'r', encoding='utf-8') as file:
                config = yaml.safe_load(file)
            
            log_level_str = config.get('Logging', {}).get('LEVEL', 'INFO').upper()
            log_format = config.get('Logging', {}).get('FORMAT', '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            date_format = config.get('Logging', {}).get('DATE_FORMAT', '%Y-%m-%d %H:%M:%S')
            
            level_map = {
                'DEBUG': logging.DEBUG,
                'INFO': logging.INFO,
                'WARNING': logging.WARNING,
                'ERROR': logging.ERROR
            }
            
            logging_level = level_map.get(log_level_str, logging.INFO)

            # Robustné nastavenie
            root_logger = logging.getLogger()
            root_logger.setLevel(logging_level)
            
            if root_logger.hasHandlers():
                root_logger.handlers.clear()
            
            handler = logging.StreamHandler(sys.stdout)
            handler.setLevel(logging_level)
            formatter = logging.Formatter(log_format, datefmt=date_format)
            handler.setFormatter(formatter)
            root_logger.addHandler(handler)
            
            self.logger = logging.getLogger("ChessSight")
            self.logger.setLevel(logging_level)
            
            logging.getLogger('ultralytics').setLevel(logging.WARNING)
            
        except FileNotFoundError:
            # Specifická chyba, keď sa nenájde konfiguračný súbor
            print(f"[LOGGER FATAL ERROR] Config file not found at: {config_path}")
            self.logger = None
        except Exception as e:
            # Akákoľvek iná chyba
            print(f"[LOGGER FATAL ERROR] Failed to setup logging: {e}")
            self.logger = None
    
    def debug(self, message):
        if self.logger:
            self.logger.debug(message)
    
    def info(self, message):
        if self.logger:
            self.logger.info(message)
    
    def warning(self, message):
        if self.logger:
            self.logger.warning(message)
    
    def error(self, message):
        if self.logger:
            self.logger.error(message)

# Create global logger instance
logger = ChessLogger()