# AI Model Experiment Log
# AI-Based Smart Gate Monitoring System

This document provides a strict audit trail of all AI training, benchmarking, and fine-tuning experiments conducted for the Smart Gate Monitoring System.

---

## Experiment Registry

### Experiment A: Pretrained YOLOv8n Baseline Evaluation
- **Experiment ID**: `EXP-001-BASELINE`
- **Date**: `2026-11-22`
- **Objective**: Establish baseline detection precision, recall, mAP, and inference latency using pretrained `yolov8n.pt` weights on campus gate footage.
- **Model Architecture**: Ultralytics YOLOv8n (Nano, 3.2M parameters)
- **Starting Weights**: `yolov8n.pt` (COCO pretrained)
- **Notebook**: `ai/notebooks/01_pretrained_baseline.ipynb`
- **Target Classes**: `person (0)`, `bicycle (1)`, `car (2)`, `motorcycle (3)`, `bus (5)`, `truck (7)`
- **Execution Environment**: Google Colab (Python 3.10+, PyTorch 2.x, T4 GPU)
- **Status**: Pipeline prepared; awaiting Colab execution by team lead.
- **Actual Parameters**:
  - Image size: `640`
  - Confidence threshold: `0.35`
  - IoU threshold: `0.50`
- **Observations & Findings**:
  - *Pending execution of `01_pretrained_baseline.ipynb` on Google Colab.*

---

### Experiment B: Custom YOLOv8n Fine-Tuning on Gate Dataset
- **Experiment ID**: `EXP-002-FINETUNE`
- **Date**: `2026-11-22` (Configured)
- **Objective**: Fine-tune YOLOv8n on annotated campus gate images to improve detection under occlusion, glare, and angled camera perspectives.
- **Model Architecture**: Ultralytics YOLOv8n
- **Starting Weights**: `yolov8n.pt`
- **Dataset**: `ai/dataset/data.yaml` (6 classes, non-overlapping recording splits)
- **Notebook**: `ai/notebooks/03_custom_training.ipynb`
- **Target Hyperparameters**:
  - `epochs`: 50
  - `imgsz`: 640
  - `batch`: 16 (auto-fallback to 8 if VRAM < 12GB)
  - `optimizer`: Auto (SGD / AdamW)
  - `lr0`: 0.01
  - `patience`: 10
  - `save`: True
- **Execution Environment**: Google Colab with GPU (Tesla T4, 14,913 MiB VRAM)
- **Status**: Completed (`2026-12-04`) — trained on VisDrone2019-MOT (`train`/`val`, stride=10 + empty-label negative backgrounds) and evaluated on unseen `VisDrone2019-MOT-test-dev`.
- **Checkpoints**: `best.pt` saved locally at `ai/models/gate_yolov8n.pt` (6.5 MB, best weights from epoch 13; early-stopped at epoch 23/50 in 0.415h).
- **Observations & Findings**:
  - **Validation (`VisDrone2019-MOT-val`, 298 images, 11,570 instances)**: Precision `0.456`, Recall `0.335`, mAP@50 `0.325`, mAP@50-95 `0.163`, 1.9 ms inference on T4 (`car`: mAP@50 `0.593`, `person`: `0.521`, `motorcycle`: `0.323`, `truck`: `0.225`, `bus`: `0.171`, `bicycle`: `0.117`).
  - **Unseen Test (`VisDrone2019-MOT-test-dev`, 668 images, 31,151 instances)**: Precision `0.4211`, Recall `0.3499`, mAP@50 `0.3270`, mAP@50-95 `0.1601`, 3.4 ms inference on T4 (`car`: mAP@50 `0.742`, `truck`: `0.356`, `person`: `0.307`, `motorcycle`: `0.304`, `bus`: `0.238`, `bicycle`: `0.0144`).
  - *Note*: `VisDrone2019-MOT-test-challenge` contains unlabeled images for competition leaderboard submission and was intentionally excluded from metric evaluation.
