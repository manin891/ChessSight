# board_detector.py - VERZIA PRE 1-TRIEDNY YOLO MODEL (CORNER) S PADDINGOM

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

# Import pre manuálny screenshot Fallback
try:
    import pyautogui
except ImportError:
    print("[PYAUTOGUI WARNING] Modul 'pyautogui' nie je nainštalovaný.")
    pyautogui = None

# ====================================================================
# === NAČÍTANIE KONFIGURÁCIE ===
# ====================================================================

def load_config():
    """Načíta konfiguráciu z app_config.yaml"""
    config_path = Path(__file__).parent / "app_config.yaml"
    try:
        with open(config_path, 'r', encoding='utf-8') as file:
            config = yaml.safe_load(file)
        print(f"[CONFIG] ✓ Konfigurácia načítaná z: {config_path}")
        return config
    except Exception as e:
        print(f"[CONFIG ERROR] Chyba pri načítaní konfigurácie: {e}")
        return None

# Načítanie konfigurácie
CONFIG = load_config()

# ====================================================================
# === KONFIGURÁCIA Z APP_CONFIG.YAML ===
# ====================================================================

# Základné cesty
BASE_DIR = Path(CONFIG['General']['BASE_DIR'])
OUTPUT_DIR_NAME = CONFIG['General']['OUTPUT_DIR_NAME']
TEMPLATES_DIR_NAME = CONFIG['General']['TEMPLATES_DIR_NAME']

# Board detection nastavenia
BOARD_MODE = CONFIG['Detection']['Board']['MODE']
BOARD_MODEL_PATH = Path(CONFIG['Detection']['Board']['MODEL_PATH'])
BOARD_CONF_THRESHOLD = CONFIG['Detection']['Board']['CONF_THRESHOLD']
BOARD_IOU_THRESHOLD = CONFIG['Detection']['Board']['IOU_THRESHOLD']
BOARD_TARGET_SIZE = CONFIG['Detection']['Board']['TARGET_SIZE']
BOARD_PADDING_PIXELS = CONFIG['Detection']['Board']['PADDING_PIXELS']
BOARD_DEDUP_TOLERANCE = CONFIG['Detection']['Board']['DEDUP_TOLERANCE']

# NOVÝ IMPORT PRE YOLOv8 (S MOCK triedami pre robustnosť)
class MockResult:
    """Mock trieda pre YOLO result, ak nie je k dispozícii ultralytics."""
    boxes = None
    
class MockYOLO:
    """Mock trieda pre YOLO, ak nie je k dispozícii ultralytics."""
    def __init__(self, model_path):
        print("[YOLO WARNING] Modul 'ultralytics' nie je nainštalovaný. Model sa nepoužije.")
        self.model_path = model_path
    def predict(self, image, conf=0.30, iou=0.7, verbose=False, device='cpu'): 
        # Vracia prázdny/mock výsledok
        return [MockResult()] 

YOLO_IMPL = MockYOLO
    
try:
    from ultralytics import YOLO
    YOLO_IMPL = YOLO
except ImportError:
    pass 
    
# ====================================================================
# === HLAVNÁ TRIEDA DETEKTORA ŠACHOVNICE ===
# ====================================================================

class BoardDetector:
    """
    Trieda pre detekciu šachovnice na obrázku (pomocou YOLO) a vykonanie 
    Perspective Transform.
    """
    
    # 🛑 HLAVNÁ KONFIGURÁCIA REŽIMU 🛑
    MODE = BOARD_MODE
    
    # --- Konštanty ---
    # Predpokladaná veľkosť šachovnice po orezaní
    TARGET_SIZE = BOARD_TARGET_SIZE
    
    # 🛑 KRITICKÁ ZMENA 1: Veľkosť paddingu v pixeloch
    PADDING_PIXELS = BOARD_PADDING_PIXELS
    
    # NOVÁ KONVENCIA: Používame len jednu triedu 0 ('CORNER')
    # Typy rohov určujeme GEOMETRICKY, nie pomocou ID triedy
    CORNER_NAMES = ['TL', 'TR', 'BR', 'BL']
    
    # Mapovanie pre vizualizáciu: Len trieda 0
    VISUAL_COLOR_MAP = {
        'TL': (0, 0, 255),  # Červená
        'TR': (0, 255, 255), # Žltá
        'BR': (255, 0, 0),  # Modrá
        'BL': (255, 0, 255) # Purpurová
    }
    
    def __init__(self, model_path: str | Path = None, base_dir=None):
        """
        Inicializácia detektora šachovnice.
        """
        if base_dir is None:
            self.base_dir = BASE_DIR
        else:
            self.base_dir = Path(base_dir)
        
        self.output_dir = self.base_dir / OUTPUT_DIR_NAME
        self.output_dir.mkdir(exist_ok=True)
        
        # Použitie cesty z konfigurácie alebo parametra
        if model_path is None:
            self.model_path = BOARD_MODEL_PATH
        else:
            self.model_path = Path(model_path)
        
        print(f"[DETECTOR] Inicializovaný Board Detector (MODE: {self.MODE.upper()})")
        
        self.model = None
        if self.MODE == 'ML_MODE' and YOLO_IMPL != MockYOLO:
             if self.model_path.exists():
                 try:
                     print(f"[YOLO BOARD] Načítavam model šachovnice z: {self.model_path}")
                     self.model = YOLO_IMPL(self.model_path) 
                     print("[YOLO BOARD] ✓ Model úspešne načítaný.")
                 except Exception as e:
                     print(f"[YOLO BOARD ERROR] Chyba pri načítaní modelu: {e}")
             else:
                 print(f"[YOLO BOARD ERROR] Model nebol nájdený na ceste: {self.model_path}")
                 self.MODE = 'FALLBACK_MODE'
                 print("[DETECTOR] Prepnuto na FALLBACK_MODE kvôli chýbajúcemu modelu.")

    def _sort_corners_geometrically(self, points_list: List[Tuple[float, int, int]]) -> Dict[str, Tuple[float, int, int]]:
        """
        Geometricky roztriedi nájdené body (conf, x, y) na TL, TR, BR, BL
        podľa súradníc (X+Y a X-Y).
        """
        if len(points_list) != 4:
            return {}
            
        # Premeníme na NumPy pole len pre X, Y pre jednoduchšie operácie
        points_np = np.array([p[1:] for p in points_list], dtype="float32")
        
        # Vytvoríme mapu bodov, aby sme si zachovali aj Confidence
        # Key je (x, y)
        point_map = {tuple(p[1:]): p[0] for p in points_list}

        # 1. Suma X + Y (pre TL a BR)
        s = points_np.sum(axis=1)
        # 2. Rozdiel X - Y (pre TR a BL)
        diff = np.diff(points_np, axis=1).flatten()
        
        # Zoradenie a priradenie názvov:
        # TL (Top-Left): Min. súčet X+Y
        tl_point = tuple(points_np[np.argmin(s)].astype(int))
        # BR (Bottom-Right): Max. súčet X+Y
        br_point = tuple(points_np[np.argmax(s)].astype(int))
        # TR (Top-Right): Min. rozdiel X-Y
        tr_point = tuple(points_np[np.argmin(diff)].astype(int))
        # BL (Bottom-Left): Max. rozdiel X-Y
        bl_point = tuple(points_np[np.argmax(diff)].astype(int))

        # Finálny roztriedený slovník:
        sorted_corners = {
            'TL': (point_map[tl_point], tl_point[0], tl_point[1]),
            'TR': (point_map[tr_point], tr_point[0], tr_point[1]),
            'BR': (point_map[br_point], br_point[0], br_point[1]),
            'BL': (point_map[bl_point], bl_point[0], bl_point[1]),
        }
        
        return sorted_corners

    def _calculate_missing_corner(self, corners: Dict[str, Tuple[float, int, int]]) -> Optional[Tuple[str, int, int]]:
        """
        Matematicky dopočíta chýbajúci štvrtý roh na základe predpokladu 
        paralelogramu, ak sú známe 3 rohy.
        """
        known_names = set(corners.keys())
        all_names = set(self.CORNER_NAMES)
        
        # Ak je počet rohov iný ako 3, vrátime None
        if len(known_names) != 3:
            return None
            
        missing_name = (all_names - known_names).pop()
        
        # Extrahujeme známe body (len súradnice x, y - indexy 1 a 2 v Tuple)
        points = {name: np.array([c[1], c[2]]) for name, c in corners.items()}
        
        # Vzťah pre Parallelogram: Chýbajúci roh P4 = P_sused1 + P_sused2 - P_opačný
        # Prechádzame poradie TL, TR, BR, BL (susedia sú vždy susedia v cykle)
        
        try:
            if missing_name == 'TL':
                # Susedia: TR, BL; Opačný: BR
                calc_point = points['TR'] + points['BL'] - points['BR']
            elif missing_name == 'TR':
                # Susedia: TL, BR; Opačný: BL
                calc_point = points['TL'] + points['BR'] - points['BL']
            elif missing_name == 'BR':
                # Susedia: TR, BL; Opačný: TL
                calc_point = points['TR'] + points['BL'] - points['TL']
            elif missing_name == 'BL':
                # Susedia: TL, BR; Opačný: TR
                calc_point = points['TL'] + points['BR'] - points['TR']
            else:
                return None
            
            # Konverzia na int súradnice [x, y]
            print(f"[FALLBACK MATH] ✓ Úspešne dopočítaný roh {missing_name}.")
            # Návrat [Názov rohu, x, y]
            return (missing_name, int(calc_point[0]), int(calc_point[1]))

        except KeyError:
            # Ak sa nepodarilo nájsť potrebné body
            print(f"[FALLBACK MATH] ❌ Chyba pri matematickom dopočítavaní rohu {missing_name}.")
            return None
            
    def _perform_perspective_transform(self, image: np.ndarray, corners: np.ndarray, target_size: int) -> Optional[np.ndarray]:
        """
        Aplikuje perspektívnu transformáciu na šachovnicu na základe rohov.
        
        🛑 KRITICKÁ ÚPRAVA: Aplikuje PADDING (rezervný okraj) na výsledný obrázok.
        """
        try:
            # 1. DEFINOVANIE CIEĽOVEJ VEĽKOSTI S PADDINGOM
            PADDING = self.PADDING_PIXELS
            
            # 🛑 KRITICKÁ ZMENA 2: Celková veľkosť výstupného obrázku 
            FULL_OUTPUT_SIZE = target_size + (2 * PADDING) 
            
            # corners sú už v správnom poradí [TL, TR, BR, BL]
            sorted_corners = corners 
            
            # Definovanie cieľových bodov (dst) pre perspektívnu transformáciu. 
            # Body šachovnice sú posunuté o PADDING.
            dst = np.array([
                [PADDING, PADDING], # Top-Left
                [target_size + PADDING, PADDING], # Top-Right
                [target_size + PADDING, target_size + PADDING], # Bottom-Right
                [PADDING, target_size + PADDING] # Bottom-Left
            ], dtype="float32")
            
            M = cv2.getPerspectiveTransform(sorted_corners, dst)
            
            # --- TRANSFORMÁCIA ---
            # Použijeme FULL_OUTPUT_SIZE ako konečnú veľkosť
            warped = cv2.warpPerspective(image, M, (FULL_OUTPUT_SIZE, FULL_OUTPUT_SIZE))
            
            print(f"[TRANSFORM] ✓ Pers. transformácia úspešne aplikovaná. "
                  f"Šachovnica je {target_size}x{target_size}px, výstup je "
                  f"{FULL_OUTPUT_SIZE}x{FULL_OUTPUT_SIZE}px ({PADDING}px padding).")
            
            return warped
            
        except Exception as e:
            print(f"[TRANSFORM ERROR] Chyba pri perspektívnej transformácii: {e}")
            return None

    def _visualize_yolo_detection(self, image: np.ndarray, results, best_corners) -> np.ndarray:
        """Nakreslí detekované bounding boxy, rohy a SÚRADNICE CENTROIDU na obrázok."""
        
        # POUŽÍVAME NOVÚ VIZUALIZÁCIU PRE GEOMETRICKÉ MENÁ
        viz_image = image.copy()
        
        # Kreslenie všetkých YOLO detekcií (trieda 0)
        boxes_list = []
        for result in results:
            if result.boxes is not None and result.boxes.data.numel() > 0:
                boxes_list.extend(result.boxes.data.cpu().numpy())
            
        if len(boxes_list) > 0:
            for box in boxes_list:
                # box: [x1, y1, x2, y2, conf, cls]
                x1, y1, x2, y2, conf, cls = box
                x1, y1, x2, y2 = map(int, [x1, y1, x2, y2])
                
                # V 1-triednom režime je VŽDY cls=0
                color = (0, 255, 0) 
                class_name = f'CORNER ({int(cls)})' 
                
                center_x = (x1 + x2) // 2
                center_y = (y1 + y2) // 2
                
                # Zobrazenie centrá a Confidence (pre zistenie, prečo TL chýbal)
                cv2.circle(viz_image, (center_x, center_y), 5, (0, 255, 0), -1) 
                label = f"{class_name} C:{conf:.2f}"
                cv2.putText(viz_image, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        
        # Kreslenie finálnych (detegovaných alebo dopočítaných) rohov
        for name, data in best_corners.items():
            # data: (conf, x, y)
            conf, x, y = data
            
            # Zisti farbu na základe geometrického mena
            color = self.VISUAL_COLOR_MAP.get(name, (255, 255, 0)) # Default žltá
            thickness = 3 if 'FALLBACK' not in str(conf) else 5 # Tučnejšia čiara pre dopočítaný roh
            
            # Veľký krúžok na označenie finálneho bodu
            cv2.circle(viz_image, (x, y), 12, color, -1) 
            
            # Popis pre finálny bod
            label = f"{name} ({'FALLBACK' if 'FALLBACK' in str(conf) else conf:.2f})"
            cv2.putText(viz_image, label, (x - 20, y + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, thickness)

        if not boxes_list and not best_corners:
            h, w, _ = image.shape
            cv2.putText(viz_image, "YOLO DETECTION FAILED/EMPTY", (w//10, h//20), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 3)
             
        return viz_image

    def detect_and_crop_board(self, raw_image: np.ndarray) -> Optional[np.ndarray]:
        
        if raw_image is None or raw_image.size == 0:
            print("[DETECTOR] Vstupný obrázok je prázdny.")
            return None
            
        final_board_image = None
        img_copy = raw_image.copy()
        
        # Bude obsahovať [(conf, x, y), ...] pre všetky silné detekcie triedy 0
        strong_detections_list = [] 

        # === REŽIM ML: VŽDY SA POKÚSI O DETEKCIU ===
        if self.MODE == 'ML_MODE' and self.model:
            print("[DETECTOR] Používam ML (YOLO) detekciu rohov (iba trieda 0)...")
            try:
                # Krok 1: Primárne hľadanie (menej agresívne, robustné)
                CRITICAL_CONFIDENCE = BOARD_CONF_THRESHOLD
                results = self.model.predict(img_copy, conf=CRITICAL_CONFIDENCE, verbose=False, device='cpu') 
                
                all_detections_raw = []
                for result in results:
                    if result.boxes is None: continue
                    for box in result.boxes.data.cpu().numpy():
                        # box: [x1, y1, x2, y2, conf, cls]
                        *_, conf, cls = box 
                        
                        # POZOR: Hľadáme VŽDY iba triedu 0, ak nebola iná trénovaná
                        if int(cls) == 0 and conf >= CRITICAL_CONFIDENCE: 
                            center_x = int((box[0] + box[2]) / 2)
                            center_y = int((box[1] + box[3]) / 2)
                            # Ukladáme: (conf, x, y)
                            strong_detections_list.append((conf, center_x, center_y))

                # Krok 2: Odstránenie duplicitných detekcií (ak NMS zlyhalo alebo prekrýva)
                # Použijeme jednoduchú deduplikáciu na základe polohy (pri malom BB)
                unique_detections = []
                positions = set()
                # Zabezpečí, aby bol pre rovnakú pozíciu vybraný ten s najvyššou Conf
                strong_detections_list.sort(key=lambda d: d[0], reverse=True) 
                
                # Zjednodušená deduplikácia (súradnice sú už centroidy Bounding Boxov)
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

                # Krok 3: GEOMETRICKÉ ZORADENIE A KONTROLA POČTU
                best_corners = {}
                
                if len(unique_detections) == 4:
                    print("[DETECTOR] ✓ Nájdené presne 4 unikátne body. Prechádzam na geometrické triedenie.")
                    best_corners = self._sort_corners_geometrically(unique_detections)

                elif len(unique_detections) == 3:
                    print("[DETECTOR] ⚠️ Nájdené 3 body. Spúšťam FALLBACK dopočítania.")
                    
                    # 3a. Geometricky roztriedime 3 body
                    temp_sorted = self._sort_corners_geometrically(unique_detections + [(0.0, 0, 0)]) 
                    temp_sorted = {k:v for k, v in temp_sorted.items() if v[0] != 0.0} 
                    
                    # 3b. Dopočítanie 4. rohu (Parallelogram Fallback)
                    calculated_corner_data = self._calculate_missing_corner(temp_sorted)
                    
                    if calculated_corner_data:
                        name, x, y = calculated_corner_data
                        best_corners = temp_sorted.copy()
                        # Pridanie dopočítaného rohu, conf je 'FALLBACK_MATH'
                        best_corners[name] = ('FALLBACK_MATH', x, y)
                        print("[DETECTOR] ✓ Úspešne dopočítaný 4. roh. Prechádzam na transformáciu.")
                    else:
                         print("[DETECTOR] ⚠️ Dopočítanie 4. rohu zlyhalo. Prechádzam na FALLBACK_MODE.")

                # Krok 4: Transformácia (ak sú 4 rohy)
                if len(best_corners) == 4:
                    print(f"[DETECTOR] ✓ Finalizované 4 rohy (Detegované/Dopočítané).")
                    
                    # Konverzia na numpy array v správnom poradí [TL, TR, BR, BL]
                    corners_list = []
                    # Iterujeme VŽDY v pevnom poradí TL, TR, BR, BL (ako vyžaduje transformácia)
                    for name in self.CORNER_NAMES: 
                         # Ukladáme súradnice [x, y]
                         # Indexy 1 a 2 v tuple: (conf, x, y)
                         corners_list.append([best_corners[name][1], best_corners[name][2]])
                             
                    corners = np.array(corners_list, dtype="float32")
                    
                    if len(corners) == 4:
                        # Aplikujeme Transformáciu (tu je implementovaný padding)
                        final_board_image = self._perform_perspective_transform(img_copy, corners, self.TARGET_SIZE)
                        
                        # Krok 4.5: VIZUALIZÁCIA s finálnymi bodmi (aj dopočítaným)
                        viz_image_raw = self._visualize_yolo_detection(img_copy.copy(), results, best_corners)
                        viz_raw_path = self.output_dir / "board_yolo_detection_aim.png" 
                        cv2.imwrite(str(viz_raw_path), viz_image_raw)
                        print(f"[VISUAL] Uložená VIZUALIZÁCIA YOLO zamerania (Body/Geometria): {viz_raw_path}")
                        
                        if final_board_image is not None and final_board_image.size > 0:
                            transform_path = self.output_dir / "board_ml_transform_result.png"
                            cv2.imwrite(str(transform_path), final_board_image)
                            print(f"[VISUAL] Uložená vizualizácia GEOMETRICKEJ TRANSFORMÁCIE: {transform_path}")
                    
                    else:
                         print("[DETECTOR] ⚠️ Chyba pri zostavení 4 rohov po filtrovaní/dopočítaní. Prechádzam na FALLBACK_MODE.")
                         self.MODE = 'FALLBACK_MODE'
                    
                else:
                    # Chýba viac ako jeden roh aj po zúfalom režime
                    print(f"[DETECTOR] ⚠️ Detegovaných rohov: {len(best_corners)}. Prechádzam na FALLBACK_MODE.")
                    self.MODE = 'FALLBACK_MODE'
                    
            except Exception as e:
                print(f"[DETECTOR ERROR] Chyba YOLO detekcie: {e}. Prechádzam na FALLBACK_MODE.")
                self.MODE = 'FALLBACK_MODE'

        # === REŽIM FALLBACK: CENTRÁLNY OREZ ===
        if self.MODE == 'FALLBACK_MODE' or (self.MODE == 'ML_MODE' and final_board_image is None):
             print("[DETECTOR] Používam striktný FALLBACK detektor s CENTRÁLNYM OREZOM.")
             # Centrálny orez
             h, w, _ = raw_image.shape
             target_s = min(h, w, self.TARGET_SIZE)
             center_x, center_y = w // 2, h // 2
             half_s = target_s // 2
             x1 = max(0, center_x - half_s)
             y1 = max(0, center_y - half_s)
             x2 = min(w, center_x + half_s)
             y2 = min(h, center_y + half_s) 
             
             if x2 > x1 and y2 > y1:
                 fallback_img_visual = raw_image.copy()
                 cv2.rectangle(fallback_img_visual, (x1, y1), (x2, y2), (0, 0, 255), 5) 
                 cv2.putText(fallback_img_visual, "FALLBACK CROP (RED BOX)", (w//4, h-50), 
                             cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 3)
                             
                 fallback_path = self.output_dir / "board_fallback_crop_visual.png"
                 cv2.imwrite(str(fallback_path), fallback_img_visual)
                 print(f"[VISUAL] Uložená VIZUALIZÁCIA FALLBACKU: {fallback_path}")
                 
                 final_board_image = raw_image[y1:y2, x1:x2] 
                 
                 if final_board_image.size > 0:
                    final_board_image = cv2.resize(final_board_image, (self.TARGET_SIZE, self.TARGET_SIZE))
                 else:
                    print("[FALLBACK ERROR] Centrálny orez vrátil prázdny obrázok.")
                    return None
             else:
                 print("[FALLBACK ERROR] Centrálny orez zlyhal.")
                 return None
              
        # KROK 5: FINALIZÁCIA
        if final_board_image is not None and final_board_image.size > 0:
            output_path = self.output_dir / "board_cropped.png"
            os.makedirs(self.output_dir, exist_ok=True) 
            # Poznámka: final_board_image už obsahuje padding/rezervu, ak prebehla transformácia
            cv2.imwrite(str(output_path), final_board_image)
            print(f"[DETECTOR] Uložený VÝSLEDNÝ OREZ: {output_path} ({final_board_image.shape[1]}x{final_board_image.shape[0]}px)")
        else:
            print("[DETECTOR] ❌ Detekcia a orezanie zlyhali.")
            
        return final_board_image

    def capture_screenshot(self) -> Optional[np.ndarray]:
        """Sníma celú obrazovku a ukladá raw obrázok do outputu."""
        raw_path = self.output_dir / "board_raw_screenshot.png"
        if pyautogui is None: return None
        try:
            print(f"[CAPTURE] Snímam celú obrazovku a ukladám do: {raw_path}")
            screenshot = pyautogui.screenshot()
            raw_image = np.array(screenshot)
            raw_image = cv2.cvtColor(raw_image, cv2.COLOR_RGB2BGR)
            cv2.imwrite(str(raw_path), raw_image)
            print(f"[CAPTURE] ✓ Raw screenshot uložený.")
            return raw_image
        except Exception as e:
            print(f"[CAPTURE ERROR] Chyba pri snímaní obrazovky (pyautogui): {e}")
            return None