# ChessSight Changelog - Release 1.0.0

---

## Release Date: 2025-11-10

## ✅ New Features / Additions

* **Full ML pipeline for chessboard and piece detection**

  * YOLOv8 Board Detector
  * YOLOv8 Piece Detector
  * OpenCV fallback for board detection

* **FEN Converter Integration**

  * Automatic conversion of detected positions to valid FEN notation
  * Support for board orientation (`white_bottom` or `black_bottom`)

* **Stockfish Chess Engine Integration**

  * Local engine evaluation
  * Configurable `TIME_LIMIT_MS`, `NUM_VARIANTS`, `ENGINE_TIMEOUT`

* **Dual Interface**

  * Web dashboard via Flask (primary)
  * CLI terminal interface (secondary)

* **Streaming / Live Capture Mode**

  * Automatic screenshot capture from screen
  * Configurable FPS, resolution, queue size

* **Dynamic Configuration**

  * All important parameters centralized in `app_config.yaml`
  * Board/piece detection, FEN conversion, engine analysis, and logging tunable without modifying core code

* **Logging**

  * Configurable logging levels (`DEBUG`, `INFO`, `WARNING`, `ERROR`)
  * Custom log format and timestamp

---

## ⚠️ Known Limitations / Caveats

* **Platform Support**: Currently **Windows, Linux, MacOS**.
* **Chess Engine**: Tested only with **Stockfish**. Behavior with other engines may vary.
* **Visual Environment**: Accuracy depends on fully visible chessboard, resolution, lighting, and standard piece sets.
* **Board Themes / Platforms**: Tested on classic themes of Chess.com, Lichess.org, and standard FIDE online boards.

---

## 🛠️ Technical Notes

* Absolute paths recommended for all models, outputs, and scripts to avoid Windows/Linux conflicts.
* Streaming parameters can be tuned via `app_config.yaml` for performance vs accuracy trade-off.
* Engine parameters allow for control over analysis depth, move variants, and time limits.
* Continuous mode supports automated, real-time analysis from screen captures.

---

## 🔮 Future Enhancements (Planned)

* Support for multiple chess engines
* Expanded piece sets and board themes
* Batch dataset generation and export
* Web UI improvements and analytics dashboards
* Next-generation ML trained models for improved board and piece detection accuracy
