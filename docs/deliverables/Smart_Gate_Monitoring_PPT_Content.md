# AI-Based Smart Gate Monitoring System — PPT Copy-Paste Content
*(Structured strictly to match `SignBridge_Presentation.pptx` — 19 core slides + 3 optional deep-dive training insight slides for technical depth & viva defense)*

> **Tip:** Every bullet, table, equation, and metric below is **100% grounded** in your IEEE paper (`Smart_Gate_Monitoring_IEEE (1).docx`), actual `gate_yolov8n.pt` checkpoint logs (23 epochs, 3,139,218 params), and the latest December 2026 repo updates. Copy each slide block straight into PowerPoint.

---

## SLIDE 1 — Title Slide
**Header / Footer:** `January 2027` | `Go, change the world` | `Slide 1`

**Title:**
AI-Based Smart Gate Monitoring System Using Real-Time Object Detection and Tracking

**Subtitle:**
A Fine-Tuned YOLOv8n, 8-D Kalman–IoU Tracking, and Orientation-Independent Virtual Gate-Line Pipeline

**Team & Guide Line:**
Siddharth Dhanush R (`1RV24CI123`) · Siddharth C (`1RV24CI122`) · Amith Gowda R N (`1RV25CI401`) | Guide: Ms. Suchi Laad, Assistant Professor

**Department:**
Dept. of CSE (Artificial Intelligence and Machine Learning), RV College of Engineering®, Bengaluru

---

## SLIDE 2 — Presentation Outline
**Slide Title:** Presentation Outline

- Introduction
- Literature Review & Existing vs. Proposed System
- Problem Definition & Objectives
- Methodology, Dataset & Deep Training Pipeline
- System Architecture, DFDs & Mathematical Formulation
- Training Diagnostics, Results & Error Analysis
- Web Application & Post-Paper Engineering Upgrades
- Conclusion & Future Work

---

## SLIDE 3 — Introduction
**Slide Title:** Introduction

- Institutional gates (universities, hospitals, industrial campuses) handle dense, mixed pedestrian and multi-class vehicle traffic through a few bottleneck entry points.
- Conventional sensors (inductive loops, IR beams) register *presence only* — no object class, no trajectory identity, and no directional (`ENTRY` / `EXIT`) semantics.
- Manual security registers are error-prone, non-searchable, and cannot support real-time occupancy, peak-hour analytics, or anomaly review.
- **Our Solution:** A reproducible, camera-only **detection → tracking → vector-geometry counting** system fine-tuned on **VisDrone2019-MOT**, with a **FastAPI + SQLite + WebSocket + React 19** live control dashboard running on commodity CPU or GPU.

---

## SLIDE 4 — Literature Review
**Slide Title:** Literature Review

*(Paste as Table — 4 columns matching SignBridge Slide 4)*

| Ref | Source | Method | Relevance to Smart Gate System |
| :--- | :--- | :--- | :--- |
| [1]–[3] | Redmon et al. (2016); Jocher et al. (2023) | YOLOv1 → Anchor-Free YOLOv8 (CSP + PAN + DFL) | High-throughput single-stage detector backbone (`3.14M` params, `3.4 ms` T4 inference) |
| [4]–[5] | Bewley et al. (2016); Wojke et al. (2017) | SORT & DeepSORT (8-D Kalman Filter + Hungarian) | Motivated constant-velocity state estimation & ID persistence without heavy Re-ID cost |
| [6] | Zhang et al., 2022 (ByteTrack) | Low-score detection association across occlusions | Guided future-work roadmap & class-threshold trade-off analysis |
| [7] | Zhu et al., 2022 (VisDrone, IEEE TPAMI) | Elevated urban MOT benchmark (14 cities, small objects) | Primary fine-tuning & sequence-isolated `test-dev` evaluation dataset |
| [9] | Fernández-Sanjurjo et al., 2019 | Deep detector + DCF/Kalman + Hungarian traffic flow | Established detect → associate → geometric trajectory reasoning paradigm |
| [15]–[17] | Liu et al. (PAN); Li et al. (DFL); Loshchilov & Hutter (AdamW) | Multi-scale aggregation, distributional box regression, decoupled decay | Core architectural, loss (`7.5·CIoU + 0.5·BCE + 1.5·DFL`), and optimization pillars |

---

## SLIDE 5 — Existing vs. Proposed System
**Slide Title:** Existing vs. Proposed System

*(Paste as Table — 3 columns matching SignBridge Slide 5)*

| Feature | Existing / Legacy Approach | Proposed Smart Gate System |
| :--- | :--- | :--- |
| Detection Classes | 80 generic MS COCO classes (indoor false positives) | Domain-mapped 6 gate classes (`person`, `bicycle`, `car`, `motorcycle`, `bus`, `truck`) |
| Training & Negatives | Off-the-shelf weights, no background calibration | VisDrone2019-MOT fine-tuning (`2,446` frames + `15` synthetic negatives/split) |
| Data Leakage Control | Random frame splits across same video | Strict **sequence-level** `train` / `val` / `test-dev` isolation (stride 10) |
| Counting Logic | Fixed horizontal pixel row, double-counts jitter | Orientation-independent 2-D cross product + segment intersection + `3.0 s` / `15 px` guard |
| Fast Motion / CPU Handling | Dropped frames skip gate line; ID swaps on zero IoU | Consumer-paced capture + fast-motion centroid fallback (`max_step = max(140, 2×dim)`) |
| Deployment & Config | Offline script, hardcoded coordinates | FastAPI + SQLite + WS + React 19 UI with live horizontal/vertical/flip gate-line API |
| Verification | Manual visual spot-checks | **50/50** backend `pytest` + **9/9** frontend `node --test` (**59/59 passed**) |

---

## SLIDE 6 — Problem Definition
**Slide Title:** Problem Definition

**Problem Statement:**
Existing gate monitoring setups either rely on manual logs and presence-only sensors or deploy uncalibrated generic object detectors with brittle pixel-line counters that suffer from false positives, identity fragmentation, double-counting under jitter, and lack of real-time directional analytics.

**Three Core Challenges (3 Card Layout):**
1. **Domain & Scale Gap**
   - Elevated gate cameras view small, occluded pedestrians & two-wheelers across severe long-tail class imbalance (`car`/`person` = 81.6%, `bus` = 0.5%).
2. **Identity & Motion Fragility**
   - Per-frame detectors cannot distinguish one crossing from thirty frames; fast vehicles on CPU yield zero inter-frame IoU overlap.
3. **Counting & Deployment Rigidity**
   - Fixed horizontal lines fail on angled gates, jitter triggers duplicate events, and static scripts lack real-time persistence, alerts, and admin reconfiguration.

---

## SLIDE 7 — Objectives
**Slide Title:** Objectives

1. **Leak-Free Dataset Engineering:** Convert VisDrone2019-MOT (10 categories) into a strict 6-class gate schema with sequence-level splits, stride-10 temporal decorrelation, ignored-region filtering, and empty-label background negatives.
2. **Controlled Deep Learning & Optimization:** Fine-tune anchor-free **YOLOv8n** (`3.14M` parameters) under composite multi-task loss (`CIoU + BCE + DFL`), **AdamW** with linear warmup, **AMP (FP16)**, and **EMA**, applying fitness-based early stopping and checkpoint recovery.
3. **Kinematic Tracking & Geometric Counting:** Engineer an **8-D constant-velocity Kalman Filter** with **Hungarian IoU assignment**, class-mismatch penalty (`+0.5`), fast-motion centroid fallback, and orientation-independent vector cross-product crossing rules with dual debounce guards.
4. **Full-Stack Deployment & Rigorous Verification:** Deliver a decoupled **FastAPI + SQLAlchemy/SQLite + WebSocket + MJPEG + React 19** system featuring live dynamic gate-line controls, Phone Link camera support, calibrated thresholds, and automated full-stack tests (`59/59` passing).

---

## SLIDE 8 — Methodology: Tools Used
**Slide Title:** Methodology: Tools Used

*(5 vertical cards matching SignBridge Slide 8)*

| Perception & Data | Deep Learning & Training | Tracking & Math | Backend & Storage | Frontend & QA |
| :--- | :--- | :--- | :--- | :--- |
| VisDrone2019-MOT | Ultralytics YOLOv8n (`8.4.226`) | 8-D Kalman Filter (`NumPy`) | FastAPI + Uvicorn | React 19 + Vite 8 |
| Stride-10 sampling | PyTorch + AMP (FP16) | Hungarian (`linear_sum_assignment`) | WebSocket (RFC 6455) | Recharts 3 + Lucide |
| Synthetic negatives | AdamW + EMA + Mosaic | 2-D cross-product geometry | SQLAlchemy + SQLite | `pytest` (50 tests) |
| OpenCV + Phone Link (MSMF) | Google Colab Tesla T4 (14.9 GB) | Orientation predicates | MJPEG stream (`Q=75`) | `node --test` (9 tests) |

---

## SLIDE 9 — Dataset: VisDrone2019-MOT
**Slide Title:** Dataset: VisDrone2019-MOT (Six-Class Gate Schema)

**Visual to Embed:** `report_and_ppt_figures/fig_class_imbalance.png` *(Severe long-tail distribution vs. per-class AP@50)*

**Key Summary Line:**
Sequence-level splits (zero frame leakage) · Stride-10 sampling · Score-0 ignored regions & `others` removed · **+15 synthetic negative frames** per train/val split

| Split | Images | Instances | Purpose | Key Detail |
| :--- | :---: | :---: | :--- | :--- |
| **Train** | 2,446 (+15 neg) | — | Fine-tuning YOLOv8n | `pedestrian+people→person`, `car+van→car`, `tricycle+awning-tricycle+motor→motorcycle` |
| **Validation (`val`)** | 298 (+15 neg) | 11,570 | Checkpoint selection | Selected best fitness epoch (`mAP@50–95 = 0.1635 @ Ep 13`) |
| **Held-Out Test (`test-dev`)** | 668 | 31,151 | Unbiased final evaluation | **45.75% person**, **35.88% car**, **12.23% motorcycle**, **4.44% truck**, **1.20% bicycle**, **0.50% bus** |

*(Speaker note: `test-challenge` has no public labels and was intentionally excluded. Notice the 91:1 imbalance between `person` (14,251) and `bus` (157), and 38:1 against `bicycle` (373)!)*

---

## SLIDE 10 — Methodology: Flowchart (End-to-End Pipeline)
**Slide Title:** Methodology: Flowchart

*(Flow diagram text — recreate horizontally with arrows + decision diamond matching SignBridge Slide 10)*

`Video Frame (Webcam / Phone Link / Upload)`
→ `YOLOv8n Inference (gate_yolov8n.pt, 6 classes, conf 0.35/0.45, NMS 0.50)`
→ `Bottom-Centre Ground Anchor c = (⌊(x₁+x₂)/2⌋, y₂)`
→ `8-D Kalman Predict + Hungarian IoU / Centroid Fallback`
→ `Segment AB Intersects Gate Line P₁P₂?`
  - **No →** `Update Track Trajectory (History ≤ 30 pts)`
  - **Yes →** `Cooldown ≥ 3.0 s & Disp. ≥ 15 px?`
    - **No →** `Suppress Duplicate (Jitter Guard)`
    - **Yes →** `Cross-Product Sign d(A), d(B) → ENTRY / EXIT → Persist SQLite & WS Push`

---

## SLIDE 11 — System Architecture
**Slide Title:** System Architecture

**Visual to Embed:** `report_and_ppt_figures/ieee_system_architecture.png` *(Figure 1 from IEEE Paper — Offline Colab Training + Online FastAPI Pipeline)*

**Caption / Side Notes:**
- **Offline Pipeline (Tesla T4):** VisDrone2019-MOT → 6-Class Conversion → 15 Negative Frames/Split → YOLOv8n Fine-Tuning → `best.pt` (`gate_yolov8n.pt`, 6.49 MB)
- **Online Pipeline (Decoupled JSON Contract):** Capture Thread → `ModelLoader` (CUDA→CPU fallback) → Detector → Kalman–IoU Tracker → Counter → SQLAlchemy ORM + REST/WS + MJPEG → React 19 Dashboard
- **Decoupling Win:** Detector weights can be swapped via env var or path with zero changes to tracking or counting code.

---

## SLIDE 12 — Deep Learning Architecture, Multi-Task Loss & Optimization
**Slide Title:** Model Architecture & Training Protocol

**Visual to Embed:** `report_and_ppt_figures/fig_yolov8n_arch.png` *(YOLOv8n CSPDarknet + SPPF + PAN–FPN + Anchor-Free Decoupled Head + Composite Loss)*

**Compact Technical Callouts (3 blocks below diagram):**
- **Composite Loss Function:** $\mathcal{L}_{\text{total}} = 7.5\,\mathcal{L}_{\text{CIoU}} + 0.5\,\mathcal{L}_{\text{BCE}} + 1.5\,\mathcal{L}_{\text{DFL}}$ — CIoU aligns box aspect/center/overlap, BCE classifies 6 gate classes, DFL models box edges as 16-bin probability distributions with Task-Aligned Assigner (TAL).
- **Optimizer & Numerical Precision:** `AdamW` (`lr₀ = 0.001`, `lrf = 0.01`, `wd = 0.0005`, `β₁ = 0.937`), **3-epoch linear warmup** (`warmup_bias_lr = 0.0`, `warmup_momentum = 0.8`), **EMA weights**, **AMP (FP16)**, deterministic `seed = 0`, nominal batch gradient accumulation `nbs = 64`.
- **Augmentation & Regularisation:** `mosaic = 1.0` (`close_mosaic = 10`), `HSV jitter (0.015, 0.7, 0.4)`, `scale = 0.5`, `translate = 0.1`, `fliplr = 0.5`, `erasing = 0.4`, `randaugment`, **early-stopping patience = 10** on `mAP@50–95` fitness.

---

## SLIDE 13 — Data Flow Diagram: Level 1
**Slide Title:** Data Flow Diagram: Level 1

**Visual to Embed:** `report_and_ppt_figures/fig_dfd_level1.png` *(Shows sub-processes 1.0–7.0, D1/D2 stores, consumer-pacing feedback loop, and dynamic gate-line control path)*

**Quick Highlights:**
- **Process 1.0 (Consumer Pacing):** `mark_frame_consumed()` synchronizes video-file playback to CPU inference speed + resets track state via `source_epoch` on loop/switch.
- **Process 4.0 (Dynamic Gate Line):** `POST /api/camera/gate-line` live-updates orientation, offset %, span %, and `flip_direction`; auto-rescales across `1080p` and `4K`.
- **Process 6.0 (Resolution-Adaptive Overlay):** Box thickness, dot radius, and font scale dynamically with frame dimensions.

---

## SLIDE 14 — Results: Training Dynamics & Detection Accuracy
**Slide Title:** Results: Training Dynamics & Overall Accuracy

**Visual to Embed:** `report_and_ppt_figures/ieee_training_curves.png` *(Left: Train/Val Box, Cls, DFL Loss Curves | Right: Precision, Recall, mAP@50, mAP@50–95 per Epoch)*

**Key Training & Benchmark Numbers:**
- **Convergence:** Stopped early at **Epoch 23 / 50** (`1,492 s` ≈ `0.41 h` on Tesla T4, `~64.9 s/ep`); **best checkpoint at Epoch 13**.
- **Training Loss Reduction:** `box`: `1.9705 → 1.5820` (`−19.7%`) · `cls`: `1.6445 → 0.8416` (`−48.8%`) · `DFL`: `1.0599 → 0.9116` (`−14.0%`).
- **Held-Out Generalization (`test-dev`, 668 imgs, 31,151 objs):**
  - Precision: **0.4211** | Recall: **0.3499** | **mAP@50: 0.3270** *(vs. `0.325` val — only `0.002` drift!)*
  - **mAP@50–95: 0.1601** | T4 Model Inference: **3.4 ms / image** (`val`: `1.9 ms`)
  - **Per-Class Test AP@50:** `car` **0.742** · `truck` **0.356** · `person` **0.307** · `motorcycle` **0.304** · `bus` **0.238** · `bicycle` **0.014**

---

## SLIDE 15 — Results: Diagnostics, Error Analysis & Full-Stack Verification
**Slide Title:** Results: Error Analysis & System Verification

**Visual to Embed (side-by-side):** `report_and_ppt_figures/ieee_confusion_f1.png` *(Normalized Confusion Matrix + F1–Confidence Curve)*

**Diagnostic Insights:**
- **Confusion Matrix Diagonal:** `car` **0.86**, `bus` **0.54**, `person` **0.51**, `motorcycle` **0.47**, `truck` **0.38**, `bicycle` **0.07**.
- **Failure Modes:** Bicycles confused with `motorcycle` (`0.25`) / `person` (`0.21`) or missed (`0.46`); buses/trucks confused with `car` (`0.20` / `0.24`); small distant pedestrians → background (`0.43`).
- **Operating-Point Calibration:** All-class F1 peaks at **0.36 @ conf = 0.231**; deployed thresholds (`0.35`–`0.45` custom / `0.45`–`0.65` COCO) intentionally bias **precision > recall** so spurious boxes near the gate don't create false crossing tracks.
- **Automated Verification (Current Repo):** **50/50** backend `pytest` passed (`14.58 s`) + **9/9** frontend `node --test` passed (`383 ms`) = **59/59 PASSED**.

---

## SLIDE 16 — Results: Web Application & Interactive Controls
**Slide Title:** Results: Web Application & Latest Updates

*(Add 2–4 live screenshots from your running React 19 dashboard in these 4 slots — matching SignBridge Slide 16)*

- **Slot 1 — Live Monitoring:** MJPEG annotated stream (`Q=75`) with resolution-adaptive boxes, track IDs, bottom-centre anchors, and live `GATE LINE`.
- **Slot 2 — Dynamic Virtual Gate-Line Controls *(New)*:** Toggle Horizontal/Vertical, adjust offset & span sliders, **Flip Entry/Exit**, and Reset — synced across 1080p & 4K feeds.
- **Slot 3 — Camera & Phone Link Ingestion *(New)*:** Switch between Sample Gate Video, 1 MB chunked Video Upload, or Windows MSMF **Phone Link Virtual Camera** with dark-frame approval guard.
- **Slot 4 — Analytics, Activity History & Alerts:** Real-time WebSocket KPIs (`1 s` refresh, exponential backoff `1–30 s`), hourly/daily Recharts trends, paginated SQLite event log, and `AppErrorBoundary`.

---

## SLIDE 17 — Conclusion
**Slide Title:** Conclusion

- Engineered a **reproducible, end-to-end Smart Gate Monitoring pipeline** combining fine-tuned **YOLOv8n** (`3.14M` params), an **8-D Kalman–IoU tracker**, and **orientation-independent 2-D cross-product counting**.
- Deep training audit proved strong sequence-level generalization: **`mAP@50 = 0.3270`** on unseen `test-dev` (`31,151` objects) vs. **`0.325` val** (gap `0.002`), at **`3.4 ms`/image** on Tesla T4, with **car AP@50 = 0.742**.
- Post-paper engineering hardened real-world usability: **dynamic gate-line API/UI**, **custom 6-class thresholds**, **resolution-adaptive overlays**, **fast-motion centroid fallback**, **consumer-paced CPU capture**, and **Phone Link MSMF webcam support**.
- **Honest Limitation:** Small/rare elevated classes (`bicycle` AP@50 `0.014`, `person` miss rate `0.43`) remain challenging due to extreme scale and `91:1` class imbalance; end-to-end gate-line counting accuracy on local college CCTV is planned next.
- Full-stack quality verified: **59/59 automated tests passing** (`50` pytest + `9` frontend).

---

## SLIDE 18 — Future Work
**Slide Title:** Future Work

- **Campus-Domain Fine-Tuning:** Collect & annotate elevated RVCE gate footage (Indian two-wheelers, auto-rickshaws, glare/night scenes) and measure `ENTRY`/`EXIT` counting accuracy vs. manual ground truth.
- **Tracking & Small-Object Upgrades:** Quantify identity metrics (**MOTA / IDF1 / HOTA**), benchmark **ByteTrack** low-score association and **DeepSORT** appearance Re-ID embeddings, plus higher-res (`imgsz=960/1280`) or P2 small-object head for `bicycle`/`person`.
- **Edge & Security Intelligence:** Run controlled COCO-vs-fine-tuned ablation, add rule-based **counter-flow / loitering / congestion alerts** on the existing SQLite alert store, and export to **ONNX / TensorRT** for edge Jetson deployment.

---

## SLIDE 19 — Thank You / Q&A
**Slide Title:** Thank You

**Subtitle:** Questions & Discussion

**Team:** Siddharth Dhanush R (`1RV24CI123`) · Siddharth C (`1RV24CI122`) · Amith Gowda R N (`1RV25CI401`)
**Guide:** Ms. Suchi Laad (`suchilaad@rvce.edu.in`)
**Dept.:** CSE (Artificial Intelligence and Machine Learning), RV College of Engineering®, Bengaluru

---

# BONUS DEEP-DIVE SLIDES (Optional — Use if Examiners Ask About Training Rigor!)

## BONUS SLIDE A — Checkpoint Diagnostics: LR Schedule, Generalization Gap & F1 Proxy
**Visual to Embed:** `report_and_ppt_figures/fig_training_diagnostics.png` *(3-panel plot recovered directly from `gate_yolov8n.pt`)*

- **(a) AdamW Warmup & Linear Decay:** 3-epoch linear warmup (`lr: 0.00033 → 0.00096`, `bias_lr = 0.0`) stabilizes BatchNorm and decoupled head gradients before decaying linearly to `0.00056` at early stop (Ep 23).
- **(b) Generalization Gap (`val − train`):** DFL localization gap stays remarkably flat (`≈ −0.02`), proving geometric regression generalizes well; **classification gap (`Δcls`) spikes to `+0.44` at Epoch 10** and drifts to `+0.29` by Ep 23 — diagnosing slight overfitting in the class branch due to rare classes (`bus`, `bicycle`).
- **(c) Metric Oscillation & Fitness Selection:** Precision peaks at **`0.540` (Ep 11)** and Recall peaks at **`0.369` (Ep 3)**, while joint fitness (`mAP@50–95`) peaks at **`0.1635` (Ep 13)** — validating early stopping at Ep 23 rather than taking the last epoch.

## BONUS SLIDE B — Per-Class Precision–Recall & Qualitative Test-Dev Detections
**Visuals to Embed:** `report_and_ppt_figures/ieee_ap_pr_curves.png` *(AP@50 & PR curves)* + `report_and_ppt_figures/ieee_qualitative_detections.png` *(Ground truth vs. Predictions on `uav0000306_00230_v`)*

- Vehicles on the open carriageway are localized reliably with high confidence (`car` AP@50 `0.742`, PR AUC steep through Recall `0.70+`).
- Dense kerb-side clusters of pedestrians and parked two-wheelers trigger the remaining misses and `bicycle↔motorcycle` confusions — directly informing future P2-head and ByteTrack upgrades.

## BONUS SLIDE C — Mathematical Formulation Cheat-Sheet (For Viva Defense)
1. **Bottom-Centre Ground Anchor:**
   $$c = \left(\left\lfloor \frac{x_1 + x_2}{2} \right\rfloor,\; y_2\right)$$
2. **8-D Kalman Constant-Velocity Model:**
   $$\mathbf{x} = [u,\, v,\, a,\, h,\, \dot{u},\, \dot{v},\, \dot{a},\, \dot{h}]^{\top}, \quad \hat{\mathbf{x}}_{t|t-1} = F\mathbf{x}_{t-1}, \quad P_{t|t-1} = F P_{t-1} F^{\top} + Q(h)$$
   *(Noise std scales dynamically with object height: $\sigma_{\text{pos}} = h/20$, $\sigma_{\text{vel}} = h/160$.)*
3. **Hungarian Association + Fast-Motion Centroid Fallback:**
   $$C_{ij} = \big(1 - \text{IoU}(\hat{b}_i, d_j)\big) + 0.5\cdot \mathbb{1}[k_i \neq k_j], \quad \text{match if } C_{ij} \le 0.7$$
   *If $\text{IoU} = 0$ and same class within $r_{\max} = \max(140,\, 2\cdot\max(w_i,h_i,w_j,h_j))$:* $C_{ij} = \min\!\big(C_{ij},\, 0.40 + 0.28\cdot d/r_{\max}\big)$.
4. **Orientation-Independent Crossing Rule (2-D Cross Product):**
   $$d(p) = (x_2-x_1)(v-y_1) - (y_2-y_1)(u-x_1)$$
   `ENTRY` if $d(A) < 0 \le d(B)$ · `EXIT` if $d(A) > 0 \ge d(B)$ *(only when segment $\overline{AB}$ intersects $\overline{P_1P_2}$)* + cooldown `3.0 s` & displacement `≥ 15 px`.
