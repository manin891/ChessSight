# board_detector.py - VERZIA S CONFIG STREAMING
import cv2
import numpy as np
import os
from pathlib import Path
import time
import subprocess
import math
import sys 
import yaml
from typing import List, Tuple, Optional, Dict
import concurrent.futures
import threading
import queue

# Import for manual screenshot Fallback - MSS INSTEAD OF PYAUTOGUI
try:
    import mss
    import mss.tools
except ImportError:
    mss = None

# ====================================================================
# === LOGGING IMPORT ===
# ====================================================================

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

# ====================================================================
# === CONFIGURATION LOADING ===
# ====================================================================

def load_config():
    """Loads configuration from app_config.yaml one level below current directory"""
    config_path = Path(__file__).parent.parent / "app_config.yaml"
    try:
        with open(config_path, 'r', encoding='utf-8') as file:
            config = yaml.safe_load(file)
        logger.debug(f"Configuration loaded from: {config_path}")
        return config
    except Exception as e:
        logger.error(f"Error loading configuration: {e}")
        return None

# Load configuration
CONFIG = load_config()

# ====================================================================
# === CONFIGURATION FROM APP_CONFIG.YAML ===
# ====================================================================

# Basic paths
BASE_DIR = Path(CONFIG['General']['BASE_DIR'])
OUTPUT_DIR_NAME = CONFIG['General']['OUTPUT_DIR_NAME']
TEMPLATES_DIR_NAME = CONFIG['General']['TEMPLATES_DIR_NAME']

# Board detection settings
BOARD_MODE = CONFIG['Detection']['Board']['MODE']
BOARD_MODEL_PATH = Path(CONFIG['Detection']['Board']['MODEL_PATH'])
BOARD_CONF_THRESHOLD = CONFIG['Detection']['Board']['CONF_THRESHOLD']
BOARD_IOU_THRESHOLD = CONFIG['Detection']['Board']['IOU_THRESHOLD']
BOARD_TARGET_SIZE = int(CONFIG['Detection']['Board']['TARGET_SIZE'])
BOARD_PADDING_PIXELS = int(CONFIG['Detection']['Board']['PADDING_PIXELS'])
BOARD_DEDUP_TOLERANCE = CONFIG['Detection']['Board']['DEDUP_TOLERANCE']

# 🚀 STREAMING SETTINGS FROM CONFIG
STREAMING_ENABLED = CONFIG['Streaming']['ENABLED']
STREAMING_FPS = CONFIG['Streaming']['FPS']
STREAMING_QUEUE_SIZE = CONFIG['Streaming']['QUEUE_SIZE']
STREAMING_RESOLUTION = (CONFIG['Streaming']['RESOLUTION_WIDTH'], CONFIG['Streaming']['RESOLUTION_HEIGHT'])
STREAMING_STARTUP_DELAY = CONFIG['Streaming']['STARTUP_DELAY']

# NEW IMPORT FOR YOLOv8 (WITH MOCK classes for robustness)
class MockResult:
    """Mock class for YOLO result if ultralytics is not available."""
    boxes = None
    
class MockYOLO:
    """Mock class for YOLO if ultralytics is not available."""
    def __init__(self, model_path):
        logger.warning("Module 'ultralytics' is not installed. Model will not be used.")
        self.model_path = model_path
    def predict(self, image, conf=0.30, iou=0.7, verbose=False, device='cpu'): 
        # Returns empty/mock result
        return [MockResult()] 

YOLO_IMPL = MockYOLO
    
try:
    from ultralytics import YOLO
    YOLO_IMPL = YOLO
except ImportError:
    pass 
    
# ====================================================================
# === MAIN CHESSBOARD DETECTOR CLASS ===
# ====================================================================

class BoardDetector:
    """
    Class for chessboard detection on images (using YOLO) and performing 
    Perspective Transform.
    """
    
    # 🛑 MAIN MODE CONFIGURATION 🛑
    MODE = BOARD_MODE
    
    # 🚀 OPTIMALIZÁCIA: Vypnutie debug vizualizácií
    DEBUG_MODE = False
    
    # --- Constants ---
    TARGET_SIZE = BOARD_TARGET_SIZE
    PADDING_PIXELS = BOARD_PADDING_PIXELS
    CORNER_NAMES = ['TL', 'TR', 'BR', 'BL']
    
    VISUAL_COLOR_MAP = {
        'TL': (0, 0, 255),  # Red
        'TR': (0, 255, 255), # Yellow
        'BR': (255, 0, 0),  # Blue
        'BL': (255, 0, 255) # Magenta
    }
    
    def __init__(self, model_path: str | Path = None, base_dir=None):
        if base_dir is None:
            self.base_dir = BASE_DIR
        else:
            self.base_dir = Path(base_dir)
        
        self.output_dir = self.base_dir / OUTPUT_DIR_NAME
        self.output_dir.mkdir(exist_ok=True)
        
        if model_path is None:
            self.model_path = BOARD_MODEL_PATH
        else:
            self.model_path = Path(model_path)
        
        # 🚀 STREAMING CONFIG
        self.streaming_enabled = STREAMING_ENABLED
        self.streaming_fps = STREAMING_FPS
        self.streaming_queue_size = STREAMING_QUEUE_SIZE
        self.streaming_resolution = STREAMING_RESOLUTION
        self.streaming_startup_delay = STREAMING_STARTUP_DELAY
        
        logger.debug(f"Initialized Board Detector (MODE: {self.MODE.upper()}, STREAMING: {self.streaming_enabled})")
        
        # 🚀 STREAMING INFRASTRUCTURE
        self.screenshot_queue = queue.Queue(maxsize=self.streaming_queue_size)
        self.stream_active = False
        self.stream_thread = None
        
        self.model = None
        if self.MODE == 'ML_MODE' and YOLO_IMPL != MockYOLO:
             if self.model_path.exists():
                 try:
                     logger.debug(f"Loading chessboard model from: {self.model_path}")
                     self.model = YOLO_IMPL(self.model_path) 
                     logger.debug("Model successfully loaded")
                 except Exception as e:
                     logger.error(f"Error loading model: {e}")
             else:
                 logger.error(f"Model not found at path: {self.model_path}")
                 self.MODE = 'FALLBACK_MODE'
                 logger.debug("Switched to FALLBACK_MODE due to missing model")

    # 🚀 STREAMING METHODS
    def start_screenshot_stream(self):
        """Spustí nepretržitý stream screenshotov v pozadí"""
        if not self.streaming_enabled:
            logger.debug("Streaming is disabled in config")
            return
            
        if self.stream_active:
            return
            
        self.stream_active = True
        self.stream_thread = threading.Thread(target=self._screenshot_stream_worker, daemon=True)
        self.stream_thread.start()
        logger.debug(f"🚀 Screenshot stream started ({self.streaming_fps} FPS, {self.streaming_queue_size} buffer)")
        
        # Počkaj na inicializáciu streamu
        if self.streaming_startup_delay > 0:
            time.sleep(self.streaming_startup_delay)
    
    def stop_screenshot_stream(self):
        """Zastaví screenshot stream"""
        self.stream_active = False
        if self.stream_thread:
            self.stream_thread.join(timeout=2.0)
        logger.debug("🛑 Screenshot stream stopped")
    
    def _screenshot_stream_worker(self):
        """Worker pre nepretržité screenshoty s config FPS"""
        while self.stream_active:
            try:
                screenshot = self.capture_screenshot()
                if screenshot is not None:
                    # Pridaj do fronty, prepíš starý ak treba
                    if self.screenshot_queue.full():
                        try:
                            self.screenshot_queue.get_nowait()  # Vyhoď najstarší
                        except queue.Empty:
                            pass
                    self.screenshot_queue.put(screenshot)
                
                # 🚀 POUŽI CONFIG FPS
                time.sleep(1.0 / self.streaming_fps)
            except Exception as e:
                logger.error(f"Screenshot stream error: {e}")
                time.sleep(1.0)
    
    def get_latest_screenshot(self):
        """Získa najnovší screenshot z fronty (okamžite vráti)"""
        if not self.streaming_enabled:
            return self.capture_screenshot()  # Fallback
            
        try:
            return self.screenshot_queue.get_nowait()
        except queue.Empty:
            return None
    
    def wait_for_screenshot(self, timeout=1.0):
        """Počká na screenshot s timeoutom"""
        if not self.streaming_enabled:
            return self.capture_screenshot()  # Fallback
            
        try:
            return self.screenshot_queue.get(timeout=timeout)
        except queue.Empty:
            return None

    # EXISTING METHODS (zostávajú rovnaké)
    def _sort_corners_geometrically(self, points_list: List[Tuple[float, int, int]]) -> Dict[str, Tuple[float, int, int]]:
        if len(points_list) != 4:
            return {}
            
        points_np = np.array([p[1:] for p in points_list], dtype="float32")
        point_map = {tuple(p[1:]): p[0] for p in points_list}

        s = points_np.sum(axis=1)
        diff = np.diff(points_np, axis=1).flatten()
        
        tl_point = tuple(points_np[np.argmin(s)].astype(int))
        br_point = tuple(points_np[np.argmax(s)].astype(int))
        tr_point = tuple(points_np[np.argmin(diff)].astype(int))
        bl_point = tuple(points_np[np.argmax(diff)].astype(int))

        sorted_corners = {
            'TL': (point_map[tl_point], tl_point[0], tl_point[1]),
            'TR': (point_map[tr_point], tr_point[0], tr_point[1]),
            'BR': (point_map[br_point], br_point[0], br_point[1]),
            'BL': (point_map[bl_point], bl_point[0], bl_point[1]),
        }
        
        return sorted_corners

    def _calculate_missing_corner(self, corners: Dict[str, Tuple[float, int, int]]) -> Optional[Tuple[str, int, int]]:
        known_names = set(corners.keys())
        all_names = set(self.CORNER_NAMES)
        
        if len(known_names) != 3:
            return None
            
        missing_name = (all_names - known_names).pop()
        points = {name: np.array([c[1], c[2]]) for name, c in corners.items()}
        
        try:
            if missing_name == 'TL':
                calc_point = points['TR'] + points['BL'] - points['BR']
            elif missing_name == 'TR':
                calc_point = points['TL'] + points['BR'] - points['BL']
            elif missing_name == 'BR':
                calc_point = points['TR'] + points['BL'] - points['TL']
            elif missing_name == 'BL':
                calc_point = points['TL'] + points['BR'] - points['TR']
            else:
                return None
            
            logger.debug(f"Successfully calculated corner {missing_name}")
            return (missing_name, int(calc_point[0]), int(calc_point[1]))

        except KeyError:
            logger.debug(f"Error in mathematical calculation of corner {missing_name}")
            return None
            
    def _perform_perspective_transform(self, image: np.ndarray, corners: np.ndarray, target_size: int) -> Optional[np.ndarray]:
        try:
            PADDING = int(self.PADDING_PIXELS)
            target_size = int(target_size)
            FULL_OUTPUT_SIZE = target_size + (2 * PADDING) 
            
            sorted_corners = corners 
            dst = np.array([
                [PADDING, PADDING],
                [target_size + PADDING, PADDING],
                [target_size + PADDING, target_size + PADDING],
                [PADDING, target_size + PADDING]
            ], dtype="float32")
            
            M = cv2.getPerspectiveTransform(sorted_corners, dst)
            warped = cv2.warpPerspective(image, M, (FULL_OUTPUT_SIZE, FULL_OUTPUT_SIZE))
            
            logger.debug(f"Perspective transformation successfully applied. Chessboard is {target_size}x{target_size}px, output is {FULL_OUTPUT_SIZE}x{FULL_OUTPUT_SIZE}px ({PADDING}px padding)")
            
            return warped
            
        except Exception as e:
            logger.error(f"Error in perspective transformation: {e}")
            return None

    def _visualize_yolo_detection(self, image: np.ndarray, results, best_corners) -> np.ndarray:
        viz_image = image.copy()
        boxes_list = []
        
        for result in results:
            if result.boxes is not None and result.boxes.data.numel() > 0:
                boxes_list.extend(result.boxes.data.cpu().numpy())
            
        if len(boxes_list) > 0:
            for box in boxes_list:
                x1, y1, x2, y2, conf, cls = box
                x1, y1, x2, y2 = map(int, [x1, y1, x2, y2])
                color = (0, 255, 0) 
                class_name = f'CORNER ({int(cls)})' 
                center_x = (x1 + x2) // 2
                center_y = (y1 + y2) // 2
                cv2.circle(viz_image, (center_x, center_y), 5, (0, 255, 0), -1) 
                label = f"{class_name} C:{conf:.2f}"
                cv2.putText(viz_image, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        
        for name, data in best_corners.items():
            conf, x, y = data
            color = self.VISUAL_COLOR_MAP.get(name, (255, 255, 0))
            thickness = 3 if 'FALLBACK' not in str(conf) else 5
            cv2.circle(viz_image, (x, y), 12, color, -1) 
            label = f"{name} ({'FALLBACK' if 'FALLBACK' in str(conf) else conf:.2f})"
            cv2.putText(viz_image, label, (x - 20, y + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, thickness)

        if not boxes_list and not best_corners:
            h, w, _ = image.shape
            cv2.putText(viz_image, "YOLO DETECTION FAILED/EMPTY", (w//10, h//20), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 3)
             
        return viz_image

    def detect_and_crop_board(self, raw_image: np.ndarray) -> Optional[np.ndarray]:
        if raw_image is None or raw_image.size == 0:
            logger.error("Input image is empty")
            return None
            
        final_board_image = None
        img_copy = raw_image.copy()
        strong_detections_list = [] 

        # === ML MODE: ALWAYS ATTEMPTS DETECTION ===
        if self.MODE == 'ML_MODE' and self.model:
            logger.debug("Using ML (YOLO) corner detection (only class 0)")
            try:
                # 🚀 PARALELNÁ YOLO INFERENCE
                CRITICAL_CONFIDENCE = BOARD_CONF_THRESHOLD
                
                def run_yolo_inference():
                    return self.model.predict(img_copy, conf=CRITICAL_CONFIDENCE, verbose=False, device='cpu', imgsz=640)
                
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    yolo_future = executor.submit(run_yolo_inference)
                    results = yolo_future.result()

                # Zpracujeme YOLO výsledky
                for result in results:
                    if result.boxes is None: continue
                    for box in result.boxes.data.cpu().numpy():
                        *_, conf, cls = box 
                        if int(cls) == 0 and conf >= CRITICAL_CONFIDENCE: 
                            center_x = int((box[0] + box[2]) / 2)
                            center_y = int((box[1] + box[3]) / 2)
                            strong_detections_list.append((conf, center_x, center_y))

                # Zvyšok logiky ostáva rovnaký
                unique_detections = []
                positions = set()
                strong_detections_list.sort(key=lambda d: d[0], reverse=True) 
                
                DEDUP_TOLERANCE = BOARD_DEDUP_TOLERANCE
                
                for conf, x, y in strong_detections_list:
                    is_unique = True
                    for ux, uy in positions:
                        dist = math.sqrt((x - ux)**2 + (y - uy)**2)
                        if dist < DEDUP_TOLERANCE:
                            is_unique = False
                            break
                    if is_unique:
                        unique_detections.append((conf, x, y))
                        positions.add((x, y))

                best_corners = {}
                
                if len(unique_detections) == 4:
                    logger.debug("Found exactly 4 unique points. Proceeding to geometric sorting")
                    best_corners = self._sort_corners_geometrically(unique_detections)

                elif len(unique_detections) == 3:
                    logger.debug("Found 3 points. Starting FALLBACK calculation")
                    temp_sorted = self._sort_corners_geometrically(unique_detections + [(0.0, 0, 0)]) 
                    temp_sorted = {k:v for k, v in temp_sorted.items() if v[0] != 0.0} 
                    calculated_corner_data = self._calculate_missing_corner(temp_sorted)
                    
                    if calculated_corner_data:
                        name, x, y = calculated_corner_data
                        best_corners = temp_sorted.copy()
                        best_corners[name] = ('FALLBACK_MATH', x, y)
                        logger.debug("Successfully calculated 4th corner. Proceeding to transformation")
                    else:
                         logger.debug("4th corner calculation failed. Switching to FALLBACK_MODE")

                # Transformácia
                if len(best_corners) == 4:
                    logger.debug("Finalized 4 corners (Detected/Calculated)")
                    corners_list = []
                    for name in self.CORNER_NAMES: 
                         corners_list.append([best_corners[name][1], best_corners[name][2]])
                    corners = np.array(corners_list, dtype="float32")
                    
                    if len(corners) == 4:
                        final_board_image = self._perform_perspective_transform(img_copy, corners, self.TARGET_SIZE)
                        
                        if self.DEBUG_MODE:
                            viz_image_raw = self._visualize_yolo_detection(img_copy.copy(), results, best_corners)
                            viz_raw_path = self.output_dir / "board_yolo_detection_aim.png" 
                            cv2.imwrite(str(viz_raw_path), viz_image_raw)
                            logger.debug(f"Saved YOLO TARGETING VISUALIZATION (Points/Geometry): {viz_raw_path}")
                    
                    else:
                         logger.debug("Error assembling 4 corners after filtering/calculation. Switching to FALLBACK_MODE")
                         self.MODE = 'FALLBACK_MODE'
                    
                else:
                    logger.debug(f"Detected corners: {len(best_corners)}. Switching to FALLBACK_MODE")
                    self.MODE = 'FALLBACK_MODE'
                    
            except Exception as e:
                logger.error(f"YOLO detection error: {e}. Switching to FALLBACK_MODE")
                self.MODE = 'FALLBACK_MODE'

        # === FALLBACK MODE: CENTRAL CROP ===
        if self.MODE == 'FALLBACK_MODE' or (self.MODE == 'ML_MODE' and final_board_image is None):
             logger.debug("Using strict FALLBACK detector with CENTRAL CROP")
             h, w, _ = raw_image.shape
             target_s = min(h, w, self.TARGET_SIZE)
             center_x, center_y = w // 2, h // 2
             half_s = target_s // 2
             x1 = max(0, center_x - half_s)
             y1 = max(0, center_y - half_s)
             x2 = min(w, center_x + half_s)
             y2 = min(h, center_y + half_s) 
             
             if x2 > x1 and y2 > y1:
                 if self.DEBUG_MODE:
                     fallback_img_visual = raw_image.copy()
                     cv2.rectangle(fallback_img_visual, (x1, y1), (x2, y2), (0, 0, 255), 5) 
                     cv2.putText(fallback_img_visual, "FALLBACK CROP (RED BOX)", (w//4, h-50), 
                                 cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 3)
                     fallback_path = self.output_dir / "board_fallback_crop_visual.png"
                     cv2.imwrite(str(fallback_path), fallback_img_visual)
                     logger.debug(f"Saved FALLBACK visualization: {fallback_path}")
                 
                 final_board_image = raw_image[y1:y2, x1:x2] 
                 
                 if final_board_image.size > 0:
                    final_board_image = cv2.resize(final_board_image, (self.TARGET_SIZE, self.TARGET_SIZE))
                 else:
                    logger.error("Central crop returned empty image")
                    return None
             else:
                 logger.error("Central crop failed")
                 return None
              
        # FINALIZATION
        if final_board_image is not None and final_board_image.size > 0:
            output_path = self.output_dir / "board_cropped.png"
            os.makedirs(self.output_dir, exist_ok=True) 
            cv2.imwrite(str(output_path), final_board_image)
            logger.debug(f"Saved FINAL CROP: {output_path} ({final_board_image.shape[1]}x{final_board_image.shape[0]}px)")
        else:
            logger.error("Detection and cropping failed")
            
        return final_board_image

    def capture_screenshot(self) -> Optional[np.ndarray]:
        """Captures screen using MSS with configurable resolution."""
        raw_path = self.output_dir / "board_raw_screenshot.png"
        if mss is None: 
            logger.error("MSS not available for screenshot capture")
            return None
            
        try:
            with mss.mss() as sct:
                monitor = sct.monitors[1]
                screenshot = sct.grab(monitor)
                img_array = np.array(screenshot)
                img_bgr = cv2.cvtColor(img_array, cv2.COLOR_BGRA2BGR)
                
                # 🚀 POUŽI CONFIG RESOLUTION
                h, w = img_bgr.shape[:2]
                target_w, target_h = self.streaming_resolution
                
                if w > target_w or h > target_h:
                    scale = min(target_w/w, target_h/h)
                    new_w = int(w * scale)
                    new_h = int(h * scale)
                    optimized_img = cv2.resize(img_bgr, (new_w, new_h))
                    logger.debug(f"Screenshot optimized: {w}x{h} -> {new_w}x{new_h}")
                else:
                    optimized_img = img_bgr
                    logger.debug(f"Screenshot used as-is: {w}x{h}")
                
                cv2.imwrite(str(raw_path), optimized_img)
                return optimized_img
                
        except Exception as e:
            logger.error(f"Error capturing screen with MSS: {e}")
            return None