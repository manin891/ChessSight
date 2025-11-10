### ChessSight Configuration Summary (from app_config.yaml)

---

# 1. General Settings

| Parameter            | Example / Current Value                          | Description                                     |
| -------------------- | ------------------------------------------------ | ----------------------------------------------- |
| `BASE_DIR`           | C:\Users\marti\OneDrive\Desktop\repos\ChessSight | Base project directory                          |
| `OUTPUT_DIR_NAME`    | output                                           | Folder for screenshots, cropped boards, results |
| `TEMPLATES_DIR_NAME` | templates                                        | Folder for board templates, optional            |
| `VERSION`            | 1.0.0                                            | Current version of the app                      |

---

# 2. Detection Settings (YOLO Models)

## Board Detector

| Parameter                        | Value                                   | Description                                 |
| -------------------------------- | --------------------------------------- | ------------------------------------------- |
| `MODE`                           | ML_MODE                                 | Detection mode, currently ML-based          |
| `MODEL_PATH`                     | models\board_detector\board_detector.pt | Path to YOLOv8 board model                  |
| `CONF_THRESHOLD`                 | 0.30                                    | Confidence threshold for board detection    |
| `IOU_THRESHOLD`                  | 0.7                                     | Intersection-over-Union for NMS             |
| `TARGET_SIZE`                    | 640                                     | Image resize target for model input         |
| `PADDING_PIXELS`                 | 1                                       | Extra pixels around board for detection     |
| `ASPECT_RATIO_MIN/MAX`           | 0.7 / 1.4                               | Valid board aspect ratio range              |
| `FALLBACK_MARGIN_RATIO`          | 0.10                                    | Margin ratio for fallback detection         |
| `PATTERN_VERIFICATION_THRESHOLD` | 0.6                                     | Threshold for pattern validation            |
| `CANNY_THRESHOLD1/2`             | 50 / 150                                | Edge detection thresholds (OpenCV fallback) |
| `GAUSSIAN_BLUR`                  | 5                                       | Blur radius for preprocessing               |
| `MIN/MAX_AREA_RATIO`             | 0.05 / 0.95                             | Board area fraction of image                |
| `DEDUP_TOLERANCE`                | 15                                      | Pixel tolerance for deduplication           |

## Piece Detector

| Parameter        | Value                                        | Description                              |
| ---------------- | -------------------------------------------- | ---------------------------------------- |
| `MODEL_PATH`     | models\pieces_detector\pieces_detector_V6.pt | Path to YOLOv8 piece model               |
| `CONF_THRESHOLD` | 0.1                                          | Confidence threshold for piece detection |

---

# 2.1 Streaming Settings

| Parameter                 | Value      | Description                           |
| ------------------------- | ---------- | ------------------------------------- |
| `ENABLED`                 | true       | Enable live screen capture streaming  |
| `FPS`                     | 10         | Frames per second for capture         |
| `QUEUE_SIZE`              | 2          | Max screenshots queued for processing |
| `RESOLUTION_WIDTH/HEIGHT` | 1280 / 720 | Stream capture resolution             |
| `STARTUP_DELAY`           | 0.2        | Delay before starting stream          |

---

# 3. FEN Converter

| Parameter     | Value                           | Description                               |
| ------------- | ------------------------------- | ----------------------------------------- |
| `class`       | core.fen_converter.FENConverter | Class handling FEN conversion             |
| `orientation` | white_bottom                    | Board orientation for correct FEN mapping |

---

# 4. Chess Engine Settings (Stockfish)

| Parameter        | Value                               | Description                                        |
| ---------------- | ----------------------------------- | -------------------------------------------------- |
| `STOCKFISH_PATH` | engine\stockfish-windows-x86-64.exe | Path to Stockfish executable                       |
| `TIME_LIMIT_MS`  | 5000                                | Max time per move in ms                            |
| `ANALYSIS_DEPTH` | null                                | Depth of search; null means default engine setting |
| `NUM_VARIANTS`   | 3                                   | Number of move variants to calculate               |
| `ENGINE_TIMEOUT` | 30.0                                | Timeout in seconds for engine batch processing     |

**Note:** The application is **tested only with Stockfish**. Behavior with other chess engines is currently unknown and may not work correctly.

---

# 5. Utility Settings

| Parameter            | Value          | Description                         |
| -------------------- | -------------- | ----------------------------------- |
| `PYTHON_PATH`        | python         | Python interpreter for subprocesses |
| `ENGINE_AUTO_SCRIPT` | engine_auto.py | Script automating engine analysis   |

---

# 6. Logging Settings

| Parameter     | Value                                                | Description                              |
| ------------- | ---------------------------------------------------- | ---------------------------------------- |
| `LEVEL`       | INFO                                                 | Logging level (DEBUG/INFO/WARNING/ERROR) |
| `FORMAT`      | %(asctime)s - %(name)s - %(levelname)s - %(message)s | Log line format                          |
| `DATE_FORMAT` | %Y-%m-%d %H:%M:%S                                    | Date-time format in logs                 |

---

# Notes / Highlights

* Absolute paths are recommended to prevent Windows/Linux path conflicts.
* Streaming is enabled for live analysis; FPS and resolution can be tuned.
* Detection thresholds (`CONF_THRESHOLD`, `IOU_THRESHOLD`) can be adjusted based on screen and lighting.
* FEN orientation critical for correct engine evaluation.
* Engine parameters allow tuning for performance vs depth of analysis.
* Logging settings help debug both detection and engine evaluation.
* **Stockfish is currently the only tested engine**; other engines may not work correctly.
