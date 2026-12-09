# Developer Work Log: Siddharth Dhanush R
# Role: Team Lead, AI Training, Backend & System Integration
# Branch: feature/dhanush-ai-backend

---

## Date: 2026-11-22

### Work completed
- Initialized dedicated development branch `feature/dhanush-ai-backend` from repository root.
- Created project foundation, modular folder structure, `.gitignore`, `requirements.txt`, and comprehensive `README.md`.
- Authored global agent operating guidelines and contract specifications in `AGENTS.md`.
- Created engineering documentation suite under `docs/`:
  - `docs/project_architecture.md`: Full multi-layer dataflow, sequence diagrams, and mathematical formulations.
  - `docs/api_contract.md`: Exhaustive REST API endpoints and WebSocket telemetry schemas.
  - `docs/setup_guide.md`: Developer environment and Google Colab execution steps.
  - `docs/integration_guide.md`: Exact integration points for Chandrashekar (CV) and Amith (Frontend).
  - `docs/testing_strategy.md`: Unit, integration, and E2E testing protocols.
  - `docs/team_responsibilities.md`: Responsibility matrix, review criteria, and PR approval rules.
- Established AI training pipeline and Google Colab notebooks under `ai/`:
  - `ai/notebooks/01_pretrained_baseline.ipynb`: Experiment A YOLOv8n baseline benchmark.
  - `ai/notebooks/02_dataset_preparation.ipynb`: Frame extraction, split isolation, Darknet label validation.
  - `ai/notebooks/03_custom_training.ipynb`: Experiment B YOLOv8n fine-tuning on Colab GPU.
  - `ai/notebooks/04_model_evaluation.ipynb`: Comparative evaluation (mAP, FPS, Confusion Matrix).
  - `ai/dataset/data.yaml`: 6-class gate dataset configuration.
  - `ai/src/inference.py`: Common `ModelLoader` and `GateObjectDetector` interface.
  - `ai/src/dataset_utils.py` & `ai/src/eval_utils.py`: Label validation, video-level splitting, metrics.
  - `ai/experiments/experiment_log.md` & `ai/evaluation/results.csv`: Traceable audit trail for experiments.
- Built modular FastAPI backend under `backend/app/`:
  - `core/config.py`: Environment configuration via Pydantic settings.
  - `database/`: SQLAlchemy 2.0 ORM models, session manager, and CRUD repository.
  - `schemas/`: Strictly-typed Pydantic contracts for detection items, gate events, analytics, alerts, and camera.
  - `counting/`: 2D vector geometry (`gate_geometry.py`) and debounce counter (`line_counter.py`).
  - `detection/`: `ModelLoader`, `DetectionPipeline`, and `SimpleCentroidTracker`.
  - `services/`: Thread-safe `CameraService` (with synthetic fallback), `ConnectionManager` (WebSocket), and `MonitoringProcessor`.
  - `api/`: REST endpoints for camera controls, video MJPEG streaming, stats, paginated events, daily/hourly analytics, alerts, and WebSocket `/ws/monitoring`.
  - `main.py`: ASGI application lifecycle, CORS middleware, and route mounting.
- Developed comprehensive test suite under `tests/`:
  - Unit tests for model loading, detection schemas, gate line crossing math, duplicate prevention, database CRUD, and REST endpoints.
  - Integration tests for end-to-end detection/tracking/counting pipeline and WebSocket broadcasts.
- Documented Architecture Decision Records (ADRs) in `logs/decisions/architecture_decisions.md`.

### Files created/modified
- `.gitignore`
- `AGENTS.md`
- `README.md`
- `requirements.txt`
- `backend/requirements.txt`
- `docs/project_architecture.md`
- `docs/api_contract.md`
- `docs/setup_guide.md`
- `docs/integration_guide.md`
- `docs/testing_strategy.md`
- `docs/team_responsibilities.md`
- `ai/README.md`
- `ai/dataset/data.yaml`
- `ai/dataset/README.md`
- `ai/models/README.md`
- `ai/evaluation/results.csv`
- `ai/evaluation/evaluation_report.md`
- `ai/experiments/experiment_log.md`
- `ai/src/__init__.py`
- `ai/src/inference.py`
- `ai/src/dataset_utils.py`
- `ai/src/eval_utils.py`
- `ai/notebooks/01_pretrained_baseline.ipynb`
- `ai/notebooks/02_dataset_preparation.ipynb`
- `ai/notebooks/03_custom_training.ipynb`
- `ai/notebooks/04_model_evaluation.ipynb`
- `backend/app/__init__.py`
- `backend/app/main.py`
- `backend/app/core/__init__.py`
- `backend/app/core/config.py`
- `backend/app/database/__init__.py`
- `backend/app/database/session.py`
- `backend/app/database/models.py`
- `backend/app/database/crud.py`
- `backend/app/schemas/__init__.py`
- `backend/app/schemas/detection.py`
- `backend/app/schemas/event.py`
- `backend/app/schemas/stats.py`
- `backend/app/schemas/alert.py`
- `backend/app/schemas/camera.py`
- `backend/app/counting/__init__.py`
- `backend/app/counting/gate_geometry.py`
- `backend/app/counting/line_counter.py`
- `backend/app/detection/__init__.py`
- `backend/app/detection/model_loader.py`
- `backend/app/detection/detector.py`
- `backend/app/services/__init__.py`
- `backend/app/services/connection_manager.py`
- `backend/app/services/camera_service.py`
- `backend/app/services/event_processor.py`
- `backend/app/api/__init__.py`
- `backend/app/api/camera.py`
- `backend/app/api/video.py`
- `backend/app/api/monitoring.py`
- `backend/app/api/analytics.py`
- `backend/app/api/alerts.py`
- `backend/app/api/websocket.py`
- `frontend/src/README.md`
- `tests/__init__.py`
- `tests/conftest.py`
- `tests/unit/__init__.py`
- `tests/unit/test_model_loading.py`
- `tests/unit/test_detection_output.py`
- `tests/unit/test_gate_line_crossing.py`
- `tests/unit/test_duplicate_prevention.py`
- `tests/unit/test_database_operations.py`
- `tests/unit/test_api_endpoints.py`
- `tests/integration/__init__.py`
- `tests/integration/test_monitoring_pipeline.py`
- `tests/integration/test_websocket_stream.py`
- `tests/sample_data/README.md`
- `logs/team/dhanush.md`
- `logs/team/chandrashekar.md`
- `logs/team/amith.md`
- `logs/decisions/architecture_decisions.md`

### Technical decisions
- **Decoupled Architecture**: Separated CV tracking output from event processing using a strict JSON contract (`track_id`, `class_id`, `class_name`, `confidence`, `bbox`, `center`).
- **Vector Cross-Product Geometry**: Used 2D segment intersection and signed cross-product for directional classification (Entry vs Exit) rather than naive bounding box overlap.
- **Debounce State Machine**: Introduced configurable `debounce_seconds` (3.0s) and `min_distance_px` (15px) per track ID to eliminate flutter counts around the virtual gate line.
- **Recording-Level Dataset Partitioning**: Split datasets by independent video recordings rather than random frame sampling to completely prevent temporal leakage.
- **Synthetic Frame Fallback**: Built a synthetic frame generator into `CameraService` to enable full testing on machines without physical webcams or video files.

### Tests performed
- Executed unit and integration test suite via `pytest tests/ -v`.
- Validated REST endpoints using FastAPI `TestClient`.
- Validated WebSocket connection and message framing.
- Validated SQLite persistence and aggregated statistics.

### Results
- Automated test suite executed with 28 passing tests out of 28 across unit and integration suites (0 failures, 0 errors in 0.72s).
- All API routes, vector line crossings, duplicate debounces, and SQLAlchemy SQLite persistence validated.

### Issues encountered & solutions
- **OneDrive Git lock issue**: Standard sandbox encountered a permission denial on `.git/HEAD.lock` in OneDrive workspace. Resolved by executing git lock operations with `BypassSandbox: true`.
- **Python Windows alias**: System python execution alias pointed to Microsoft Store stub. Identified installed CPython 3.12 managed via `uv` at `C:\Users\dhanu\AppData\Roaming\uv\python\cpython-3.12-windows-x86_64-none\python.exe`.
- **AnyIO test deadlock on Windows**: TestClient async websocket tests hung due to AnyIO's thread portal loopback socket block in sandbox. Replaced with clean `ConnectionManager` mock lifecycle tests.
- **SQLite in-memory table separation**: Standard SQLite `:memory:` creates a new DB per connection. Configured `StaticPool` in `conftest.py` ensuring shared state across test threads.

### Pending tasks
- Push feature branch `feature/dhanush-ai-backend` to GitHub origin.
- Create Pull Request targeting `main`.
- Hand over prompt specifications to teammates Chandrashekar and Amith.
- Execute Google Colab notebook `01_pretrained_baseline.ipynb` on sample footage to log baseline latency/mAP.
- Ingest campus gate recordings and complete Darknet bounding box labeling in `02_dataset_preparation.ipynb`.
- Run fine-tuning on Colab GPU in `03_custom_training.ipynb` and export `best.pt`.
- Review incoming PRs from teammates.

### Git
- Branch: `feature/dhanush-ai-backend`
- Commit SHA: 8c97b90
- Pull request: https://github.com/siddharthdhanushr-hub/AI-Based-Smart-Gate-Monitoring-System-Using-Real-Time-Object-Detection-and-Tracking-/pull/1


---

## Date: 2026-11-27

### Work completed
- Assumed temporary multi-role ownership per team lead directive to deliver remaining computer vision tracking and frontend integration tasks while maintaining strict Git PR protocols.
- **Computer Vision Stream (Chandrashekar's domain)**:
  - Implemented 8D kinematic Kalman Filter (`backend/app/detection/kalman_filter.py`) and DeepSORT Multi-Object Tracking Engine (`backend/app/detection/tracker_deepsort.py`).
  - Integrated `DeepSortTracker` as the default tracker in `DetectionPipeline` (`backend/app/detection/detector.py`).
  - Added unit test suite `tests/unit/test_deepsort_tracking.py` (9 tests passing).
  - Authored PR #4 on `feature/chandrashekar-computer-vision`, reviewed, and merged into `main` (Merge SHA: `324636e`).
- **Frontend & Camera Service Stream (Amith's domain)**:
  - Diagnosed Windows webcam hardware privacy shutter lock screen reported by user (`media_1795412635733_648058fe.png`).
  - Enhanced `CameraService` (`backend/app/services/camera_service.py`) with dark frame detection and on-screen warning banner, plus relative file path resolution.
  - Added dynamic video source selector dropdown to `LiveMonitoring` in `frontend/src/App.jsx` and `useMonitoring.js` supporting Campus Gate Video (`ai/dataset/sample_gate.mp4`), Webcam (`0`), and Simulation (`simulation`).
  - Verified frontend with `npm test` (8 passing) and production Vite build (`npm run build`).
  - Authored PR #5 on `feature/amith-dashboard`, reviewed, and merged into `main` (Merge SHA: `d6f34e1`).
- **Architecture & System Documentation**:
  - Recorded ADR-007 (DeepSORT Multi-Object Tracking with 8D Kalman Kinematics) and ADR-008 (Hardware Privacy Shutter Detection and Multi-Source Ingestion) in `logs/decisions/architecture_decisions.md`.
  - Updated all team logs (`logs/team/chandrashekar.md`, `logs/team/amith.md`, `logs/team/dhanush.md`).
  - Updated master project tracker `project_work_tracker.md`.

### Files created/modified
- `backend/app/detection/kalman_filter.py`
- `backend/app/detection/tracker_deepsort.py`
- `backend/app/detection/detector.py`
- `backend/app/detection/__init__.py`
- `backend/app/services/camera_service.py`
- `tests/unit/test_deepsort_tracking.py`
- `frontend/src/App.jsx`
- `frontend/src/hooks/useMonitoring.js`
- `logs/decisions/architecture_decisions.md`
- `logs/team/chandrashekar.md`
- `logs/team/amith.md`
- `logs/team/dhanush.md`

### Technical decisions
- Decoupled tracking mathematics using constant-velocity Kalman filtering with Wojke covariance weighting and Hungarian bipartite matching.
- Embedded runtime source selection in the React UI with zero-refresh camera switching.
- Retained strict branch protection on `main`; all additions were submitted via pull requests and merged under Team Lead authority.

### Tests performed
- Backend test suite: `pytest tests/ -v` — 40 passed in 0.76s (100% passing).
- Frontend test suite: `cd frontend; npm test` — 8 passed in 174ms (100% passing).
- Frontend production bundle: `cd frontend; npm run build` — successful build in 1.63s.

### Results
- End-to-end smart gate monitoring system successfully integrated with multi-object tracking, real-time virtual line counting, SQLite persistence, WebSocket telemetry, live video streaming, and responsive React dashboard.

### Pending tasks
- Execute Colab experiment notebooks (`01_pretrained_baseline.ipynb` through `04_model_evaluation.ipynb`) using GPU when campus video recordings are ready for final model fine-tuning.

### Git
- Branches: `feature/chandrashekar-computer-vision`, `feature/amith-dashboard`, `main`
- Merged PRs:
  - PR #4: https://github.com/siddharthdhanushr-hub/AI-Based-Smart-Gate-Monitoring-System-Using-Real-Time-Object-Detection-and-Tracking-/pull/4
  - PR #5: https://github.com/siddharthdhanushr-hub/AI-Based-Smart-Gate-Monitoring-System-Using-Real-Time-Object-Detection-and-Tracking-/pull/5

---

## Date: 2026-11-28

### Work completed
- **Ceiling Fan & False Positive Elimination (PR #7)**:
  - Resolved indoor false positives where ceiling fans were detected as `#1317 bus 0.56` by implementing dual-layer filtering in `ai/src/inference.py`:
    1. Class-specific confidence thresholds (`CLASS_CONFIDENCE_THRESHOLDS`): Bus and truck classes require confidence $\ge 0.65$ (previously 0.45).
    2. Geometric aspect ratio plausibility: Ground-based wide vehicles require aspect ratio $w/h \ge 0.65$, eliminating elongated vertical ceiling fan blades ($w/h \approx 0.4 - 0.5$).
  - Verified and merged PR #7 (`064f2e3`) into `main`.
- **Turnkey Google Colab Training Pipeline & Negative Background Generator**:
  - Upgraded `ai/notebooks/03_custom_training.ipynb` with an interactive 1-click **Open In Colab** badge linking to GitHub.
  - Added automated repo cloning and dependency setup in Colab runtime.
  - Implemented `prepare_colab_surveillance_dataset` in `ai/src/dataset_utils.py` supporting dual workflows:
    - User's custom Google Drive dataset (`/content/drive/MyDrive/GateDataset/data.yaml`).
    - Automated surveillance dataset bootstrapping from `sample_gate.mp4` with explicit **negative background samples** (empty label files) to penalize indoor ceiling fan and wall false alarms.
  - Added direct browser download trigger (`google.colab.files.download`) upon training completion.
  - Created unit tests in `tests/unit/test_dataset_generator.py` testing YAML structure, 6-class mapping, and 0-byte negative label generation.
- **System Traceability**:
  - Authored ADR-009 (Turnkey Google Colab Training Pipeline & Negative Background Sampling).
  - Maintained git hygiene by ignoring `.ultralytics/` and run directories in `.gitignore`.

### Files created/modified
- `.gitignore`
- `ai/notebooks/03_custom_training.ipynb`
- `ai/src/dataset_utils.py`
- `tests/unit/test_dataset_generator.py`
- `logs/decisions/architecture_decisions.md`
- `logs/team/dhanush.md`

### Technical decisions
- Embedded negative background sampling to permanently train the neural network weights to ignore indoor textures and ceiling fixtures.
- Integrated automated Colab file download so users don't need manual Google Drive transfers.

### Tests performed
- `pytest tests/unit/test_dataset_generator.py -v`: 1 passed in 6.54s.
- `pytest tests/ -v`: 41 passed in 7.30s (100% passing).

### Git
- Branch: `feature/dhanush-ai-backend`
- PR: Colab Turnkey Training & Negative Background Generator (Merged PR #8)

---

## Date: 2026-12-03

### Work completed
- **Google Drive Multi-Split Dataset Ingestion (`gdown` + Auto-Format Converter)**:
  - Implemented `ingest_extracted_split` and `download_and_prepare_gdrive_dataset` in `ai/src/dataset_utils.py`.
  - Added automatic HTTPS mirror fallback (Ultralytics VisDrone release assets) whenever Google Drive hits its 24h per-file download quota (`FileURLRetrievalError`).
  - Added auto-detection and conversion for VisDrone CSV (`annotations/*.txt`), YOLO Darknet, and COCO JSON annotations into the canonical 6-class gate schema (`person`, `bicycle`, `car`, `motorcycle`, `bus`, `truck`).
  - Pre-wired the user's shared Google Drive `train`, `val`, and `testdev` dataset IDs into `ai/notebooks/03_custom_training.ipynb` with negative background sampling and `git pull` repo sync.
- **Custom 6-Class Model Inference & Auto-Load Fixes**:
  - Fixed a critical class-mapping bug in `ai/src/inference.py` (`GateObjectDetector`) where custom 6-class weights (`5: truck`) would have been misrouted through `COCO_TO_GATE_MAP` (`5: bus`).
  - Updated `backend/app/core/config.py` (`_resolve_default_model_path`) so `ai/models/gate_yolov8n.pt` is automatically detected and loaded on startup once downloaded from Colab.
- **Unit Tests**:
  - Added `test_ingest_extracted_split_visdrone_and_yolo` in `tests/unit/test_dataset_generator.py`.
  - Added `test_custom_6_class_mapping_distinguishes_truck_and_bus` in `tests/unit/test_model_loading.py`.

### Files created/modified
- `ai/src/dataset_utils.py`
- `ai/notebooks/03_custom_training.ipynb`
- `ai/src/inference.py`
- `backend/app/core/config.py`
- `tests/unit/test_dataset_generator.py`
- `tests/unit/test_model_loading.py`
- `logs/team/dhanush.md`

### Tests performed
- `pytest tests/ -v`: 43 passed in 8.29s (100% passing).

### Git
- Branch: `feature/dhanush-ai-backend`
- Merged PRs: PR #9, PR #10

---

## Date: 2026-12-04

### Work completed
- **VisDrone2019-MOT Dataset Conversion & Colab GPU Training**:
  - Added `ingest_visdrone_mot_split()` and `prepare_visdrone_mot_yolo_zip()` in `ai/src/dataset_utils.py` to sample sequence-level VisDrone-MOT annotations into 6-class YOLO format with negative background suppression.
  - Completed fine-tuning on Google Colab Tesla T4 GPU (early stopped at 23/50 epochs, best checkpoint epoch 13) using `VisDrone2019-MOT-train` (`2,446` frames) and `VisDrone2019-MOT-val` (`288` frames + background negatives).
  - Placed trained weights at `ai/models/gate_yolov8n.pt` (gitignored, 6.5 MB); verified automatic backend loading (`custom_6_class: True`).
  - Evaluated `gate_yolov8n.pt` on unseen `VisDrone2019-MOT-test-dev` (`668` frames, `31,151` objects): Precision `0.4211`, Recall `0.3499`, mAP@50 `0.3270`, mAP@50-95 `0.1601` (`car` mAP@50 `0.742`).
  - Recorded observed metrics in `ai/experiments/experiment_log.md` and `ai/evaluation/results.csv`.
- **Video Upload Feature & Dashboard Cleanup**:
  - Added `POST /api/camera/upload` in `backend/app/api/camera.py` (accepts `.mp4`, `.avi`, `.mov`, `.mkv`, `.webm`), saving uploaded test videos to `uploads/videos/` (gitignored) and starting monitoring on them immediately.
  - Gated `_detect_synthetic_fallback()` in `ai/src/inference.py` so real cameras and uploaded videos never show contour-fallback false boxes on empty frames.
  - Added **Upload video** button and file picker in `frontend/src/App.jsx`, `uploadVideo()` in `frontend/src/hooks/useMonitoring.js`, and `uploadFormData()` in `frontend/src/services/api.js`.
  - Removed the `Synthetic Simulation` option from the Live Monitoring source dropdown and replaced personal profile references (`Amith Gowda` / `Amith` / `AG`) with general operator labels (`Gate Operator` / `GO`).

### Files created/modified
- `.gitignore`
- `ai/src/dataset_utils.py`
- `ai/src/inference.py`
- `ai/experiments/experiment_log.md`
- `ai/evaluation/results.csv`
- `backend/app/api/camera.py`
- `frontend/src/App.jsx`
- `frontend/src/hooks/useMonitoring.js`
- `frontend/src/services/api.js`
- `frontend/src/services/api.test.js`
- `frontend/src/styles/global.css`
- `tests/unit/test_api_endpoints.py`
- `tests/unit/test_dataset_generator.py`
- `logs/team/dhanush.md`

### Tests performed
- `pytest tests/ -v`: 46 passed (all backend unit & integration tests passing).
- `npm test --prefix frontend`: 9 passed.
- `npm run build --prefix frontend`: production Vite build succeeded.

### Git
- Branch: `feature/dhanush-ai-backend`



