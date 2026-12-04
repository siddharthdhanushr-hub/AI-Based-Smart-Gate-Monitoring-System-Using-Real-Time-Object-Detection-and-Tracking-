"""
Dataset preparation, validation, and frame sampling utilities for YOLOv8.
Enforces non-overlapping recording splits and Darknet label format validation.
"""

from typing import Dict, List, Tuple, Any, Optional
import os
import glob
import shutil
import random
import yaml


def extract_frames_from_video(
    video_path: str,
    output_dir: str,
    stride: int = 30,
    prefix: Optional[str] = None
) -> List[str]:
    """
    Extracts frames from a video file at a fixed stride.
    Stride of 30 at 30fps corresponds to 1 frame per second.
    """
    import cv2

    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video file not found: {video_path}")

    os.makedirs(output_dir, exist_ok=True)
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise IOError(f"Could not open video: {video_path}")

    base_name = prefix or os.path.splitext(os.path.basename(video_path))[0]
    frame_idx = 0
    saved_frames: List[str] = []

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if frame_idx % stride == 0:
            filename = f"{base_name}_frame_{frame_idx:06d}.jpg"
            out_path = os.path.join(output_dir, filename)
            cv2.imwrite(out_path, frame)
            saved_frames.append(out_path)

        frame_idx += 1

    cap.release()
    return saved_frames


def validate_yolo_labels(
    images_dir: str,
    labels_dir: str,
    num_classes: int = 6
) -> Dict[str, Any]:
    """
    Validates YOLO Darknet annotations:
    1. Checks that corresponding .txt file exists for each .jpg image.
    2. Validates format: <class_id> <x_center> <y_center> <width> <height>.
    3. Asserts normalized values in [0.0, 1.0].
    4. Asserts 0 <= class_id < num_classes.
    """
    image_extensions = ("*.jpg", "*.jpeg", "*.png")
    image_paths: List[str] = []
    for ext in image_extensions:
        image_paths.extend(glob.glob(os.path.join(images_dir, ext)))

    stats = {
        "total_images": len(image_paths),
        "valid_images": 0,
        "missing_labels": 0,
        "corrupted_labels": 0,
        "total_boxes": 0,
        "boxes_per_class": {i: 0 for i in range(num_classes)},
        "issues": []
    }

    for img_path in image_paths:
        base = os.path.splitext(os.path.basename(img_path))[0]
        lbl_path = os.path.join(labels_dir, f"{base}.txt")

        if not os.path.exists(lbl_path):
            stats["missing_labels"] += 1
            stats["issues"].append(f"Missing label for image: {os.path.basename(img_path)}")
            continue

        valid_file = True
        try:
            with open(lbl_path, "r", encoding="utf-8") as f:
                lines = [line.strip() for line in f if line.strip()]

            for line_no, line in enumerate(lines, 1):
                parts = line.split()
                if len(parts) != 5:
                    valid_file = False
                    stats["issues"].append(
                        f"{base}.txt L{line_no}: Expected 5 fields, got {len(parts)}"
                    )
                    break

                cls_id = int(parts[0])
                xc, yc, w, h = map(float, parts[1:])

                if cls_id < 0 or cls_id >= num_classes:
                    valid_file = False
                    stats["issues"].append(
                        f"{base}.txt L{line_no}: Invalid class {cls_id} (allowed 0-{num_classes-1})"
                    )
                    break

                for val, name in [(xc, "xc"), (yc, "yc"), (w, "w"), (h, "h")]:
                    if not (0.0 <= val <= 1.0):
                        valid_file = False
                        stats["issues"].append(
                            f"{base}.txt L{line_no}: {name}={val} out of bounds [0, 1]"
                        )
                        break

                if not valid_file:
                    break

                stats["total_boxes"] += 1
                stats["boxes_per_class"][cls_id] = stats["boxes_per_class"].get(cls_id, 0) + 1

        except Exception as e:
            valid_file = False
            stats["corrupted_labels"] += 1
            stats["issues"].append(f"Error reading {base}.txt: {str(e)}")

        if valid_file:
            stats["valid_images"] += 1

    return stats


def split_dataset_by_recording(
    recording_to_frames: Dict[str, List[str]],
    train_ratio: float = 0.70,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
    seed: int = 42
) -> Dict[str, List[str]]:
    """
    Partitions whole video recordings into train, val, and test splits.
    Guarantees zero frame overlap from the same recording across splits!
    """
    assert abs((train_ratio + val_ratio + test_ratio) - 1.0) < 1e-5, "Ratios must sum to 1.0"

    recordings = list(recording_to_frames.keys())
    random.seed(seed)
    random.shuffle(recordings)

    n_total = len(recordings)
    n_train = max(1, int(round(n_total * train_ratio)))
    n_val = max(1, int(round(n_total * val_ratio))) if n_total >= 3 else 1

    train_recs = recordings[:n_train]
    val_recs = recordings[n_train:n_train + n_val]
    test_recs = recordings[n_train + n_val:]

    # Fallback if too few recordings
    if not test_recs and len(val_recs) > 1:
        test_recs = [val_recs.pop()]

    splits = {"train": [], "val": [], "test": []}
    for rec in train_recs:
        splits["train"].extend(recording_to_frames[rec])
    for rec in val_recs:
        splits["val"].extend(recording_to_frames[rec])
    for rec in test_recs:
        splits["test"].extend(recording_to_frames[rec])

    return splits


def create_data_yaml(
    output_path: str,
    dataset_root: str,
    train_rel: str = "images/train",
    val_rel: str = "images/val",
    test_rel: str = "images/test",
    class_names: Optional[Dict[int, str]] = None
) -> None:
    """Creates a YOLOv8 data.yaml file."""
    if class_names is None:
        class_names = {
            0: "person",
            1: "bicycle",
            2: "car",
            3: "motorcycle",
            4: "bus",
            5: "truck"
        }

    config = {
        "path": dataset_root,
        "train": train_rel,
        "val": val_rel,
        "test": test_rel,
        "nc": len(class_names),
        "names": class_names
    }

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        yaml.dump(config, f, default_flow_style=False, sort_keys=False)


def prepare_colab_surveillance_dataset(
    video_path: str,
    output_root: str,
    stride: int = 15,
    max_frames: int = 100,
    include_background_negatives: bool = True
) -> str:
    """
    Prepares a ready-to-train YOLOv8 gate dataset from surveillance video
    and includes explicit background negative samples (0 labels) to suppress
    false positives on indoor fixtures like ceiling fans and lights.

    Returns the path to the generated data.yaml.
    """
    import cv2
    import numpy as np

    images_dir = os.path.join(output_root, "images")
    labels_dir = os.path.join(output_root, "labels")

    for split in ["train", "val", "test"]:
        os.makedirs(os.path.join(images_dir, split), exist_ok=True)
        os.makedirs(os.path.join(labels_dir, split), exist_ok=True)

    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Source video not found: {video_path}")

    cap = cv2.VideoCapture(video_path)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = max(1, int(cap.get(cv2.CAP_PROP_FPS)))
    cap.release()

    extracted = extract_frames_from_video(
        video_path=video_path,
        output_dir=os.path.join(output_root, "extracted_raw"),
        stride=stride,
        prefix="gate_cctv"
    )

    if len(extracted) > max_frames:
        extracted = extracted[:max_frames]

    # Pre-train annotator using baseline YOLOv8n to bootstrap annotations
    try:
        from ultralytics import YOLO
        detector = YOLO("yolov8n.pt")
        has_yolo = True
    except Exception:
        detector = None
        has_yolo = False

    # Partition extracted frames into train (70%), val (20%), test (10%)
    n = len(extracted)
    n_train = max(1, int(n * 0.70))
    n_val = max(1, int(n * 0.20))

    splits_map = {
        "train": extracted[:n_train],
        "val": extracted[n_train:n_train + n_val],
        "test": extracted[n_train + n_val:] if (n_train + n_val) < n else extracted[-1:]
    }

    # Class ID mapping: 0: person, 1: bicycle, 2: car, 3: motorcycle, 4: bus, 5: truck
    coco_to_gate = {0: 0, 1: 1, 2: 2, 3: 3, 5: 4, 7: 5}

    for split_name, frame_paths in splits_map.items():
        for fpath in frame_paths:
            fname = os.path.basename(fpath)
            dest_img = os.path.join(images_dir, split_name, fname)
            shutil.copy2(fpath, dest_img)

            base = os.path.splitext(fname)[0]
            lbl_path = os.path.join(labels_dir, split_name, f"{base}.txt")

            boxes_lines = []
            if has_yolo and detector is not None:
                results = detector.predict(fpath, conf=0.35, verbose=False)
                if results and len(results) > 0:
                    r = results[0]
                    h_img, w_img = r.orig_shape
                    for box in r.boxes:
                        coco_cls = int(box.cls.item())
                        if coco_cls in coco_to_gate:
                            gate_cls = coco_to_gate[coco_cls]
                            xywhn = box.xywhn[0].tolist()
                            boxes_lines.append(
                                f"{gate_cls} {xywhn[0]:.6f} {xywhn[1]:.6f} {xywhn[2]:.6f} {xywhn[3]:.6f}"
                            )

            with open(lbl_path, "w", encoding="utf-8") as lf:
                lf.write("\n".join(boxes_lines) + ("\n" if boxes_lines else ""))

    # Generate negative background samples (empty labels) to suppress false positives
    if include_background_negatives:
        _add_background_negatives(images_dir, labels_dir, count_per_split=4)

    yaml_path = os.path.join(output_root, "data.yaml")
    create_data_yaml(
        output_path=yaml_path,
        dataset_root=os.path.abspath(output_root).replace("\\", "/"),
        train_rel="images/train",
        val_rel="images/val",
        test_rel="images/test"
    )

    return yaml_path


def _add_background_negatives(
    images_dir: str,
    labels_dir: str,
    count_per_split: int = 4
) -> None:
    """Generates neutral indoor/road background frames with 0-byte labels."""
    import cv2
    import numpy as np

    for split_name in ["train", "val"]:
        split_img_dir = os.path.join(images_dir, split_name)
        split_lbl_dir = os.path.join(labels_dir, split_name)
        os.makedirs(split_img_dir, exist_ok=True)
        os.makedirs(split_lbl_dir, exist_ok=True)

        for bg_idx in range(count_per_split):
            bg_name = f"bg_negative_scene_{split_name}_{bg_idx}.jpg"
            bg_img_path = os.path.join(split_img_dir, bg_name)
            bg_lbl_path = os.path.join(split_lbl_dir, f"bg_negative_scene_{split_name}_{bg_idx}.txt")

            h, w = 480, 640
            if bg_idx % 2 == 0:
                bg_img = np.full((h, w, 3), 220, dtype=np.uint8)
                cv2.circle(bg_img, (320, 240), 100, (180, 180, 180), -1)
            else:
                bg_img = np.full((h, w, 3), 90, dtype=np.uint8)
                noise = np.random.normal(0, 15, (h, w, 3)).astype(np.int16)
                bg_img = np.clip(bg_img.astype(np.int16) + noise, 0, 255).astype(np.uint8)

            cv2.imwrite(bg_img_path, bg_img)
            with open(bg_lbl_path, "w", encoding="utf-8") as lf:
                lf.write("")


# Canonical name -> gate class id mapping (0: person, 1: bicycle, 2: car, 3: motorcycle, 4: bus, 5: truck)
_NAME_TO_GATE_ID: Dict[str, int] = {
    "person": 0,
    "pedestrian": 0,
    "people": 0,
    "bicycle": 1,
    "bike": 1,
    "car": 2,
    "van": 2,
    "sedan": 2,
    "suv": 2,
    "motorcycle": 3,
    "motorbike": 3,
    "motor": 3,
    "tricycle": 3,
    "awning-tricycle": 3,
    "bus": 4,
    "truck": 5,
    "lorry": 5,
    "pickup": 5,
}

# VisDrone2019-DET integer class ID -> gate class ID
_VISDRONE_TO_GATE_ID: Dict[int, int] = {
    1: 0,   # pedestrian -> person
    2: 0,   # people -> person
    3: 1,   # bicycle -> bicycle
    4: 2,   # car -> car
    5: 2,   # van -> car
    6: 5,   # truck -> truck
    7: 3,   # tricycle -> motorcycle
    8: 3,   # awning-tricycle -> motorcycle
    9: 4,   # bus -> bus
    10: 3,  # motor -> motorcycle
}


def _clamp_norm(val: float) -> float:
    return max(0.0, min(1.0, float(val)))


def _load_source_class_map(source_dir: str) -> Optional[Dict[int, int]]:
    """Builds a source_id -> gate_id mapping if data.yaml or classes.txt exists."""
    for root, _, files in os.walk(source_dir):
        if "data.yaml" in files:
            try:
                with open(os.path.join(root, "data.yaml"), "r", encoding="utf-8") as f:
                    cfg = yaml.safe_load(f) or {}
                names = cfg.get("names")
                if isinstance(names, list):
                    names = {idx: n for idx, n in enumerate(names)}
                if isinstance(names, dict):
                    mapping: Dict[int, int] = {}
                    for k, v in names.items():
                        key = str(v).strip().lower()
                        if key in _NAME_TO_GATE_ID:
                            mapping[int(k)] = _NAME_TO_GATE_ID[key]
                    if mapping:
                        return mapping
            except Exception:
                pass
        if "classes.txt" in files:
            try:
                with open(os.path.join(root, "classes.txt"), "r", encoding="utf-8") as f:
                    lines = [ln.strip().lower() for ln in f if ln.strip()]
                mapping = {idx: _NAME_TO_GATE_ID[name] for idx, name in enumerate(lines) if name in _NAME_TO_GATE_ID}
                if mapping:
                    return mapping
            except Exception:
                pass
    return None


def ingest_extracted_split(
    source_dir: str,
    images_out_dir: str,
    labels_out_dir: str
) -> Dict[str, Any]:
    """
    Converts an unpacked dataset directory (VisDrone CSV, YOLO Darknet, or COCO JSON)
    into normalized 6-class YOLO gate format under images_out_dir and labels_out_dir.
    """
    import json
    import cv2

    os.makedirs(images_out_dir, exist_ok=True)
    os.makedirs(labels_out_dir, exist_ok=True)

    image_exts = {".jpg", ".jpeg", ".png"}
    image_files: List[str] = []
    txt_by_stem: Dict[str, str] = {}
    coco_json_paths: List[str] = []

    for root, _, files in os.walk(source_dir):
        for fname in files:
            ext = os.path.splitext(fname)[1].lower()
            fpath = os.path.join(root, fname)
            if ext in image_exts:
                image_files.append(fpath)
            elif ext == ".txt" and fname.lower() not in {"classes.txt", "readme.txt"}:
                stem = os.path.splitext(fname)[0]
                txt_by_stem[stem] = fpath
            elif ext == ".json":
                coco_json_paths.append(fpath)

    # Try COCO JSON first if present
    coco_boxes_by_filename: Dict[str, List[str]] = {}
    detected_format = "unlabeled"
    for json_path in coco_json_paths:
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict) or "images" not in data or "annotations" not in data:
                continue
            cat_map: Dict[int, int] = {}
            for cat in data.get("categories", []):
                cname = str(cat.get("name", "")).strip().lower()
                if cname in _NAME_TO_GATE_ID:
                    cat_map[int(cat["id"])] = _NAME_TO_GATE_ID[cname]
            img_info = {int(im["id"]): im for im in data.get("images", [])}
            for ann in data.get("annotations", []):
                cid = int(ann.get("category_id", -1))
                if cid not in cat_map:
                    continue
                im = img_info.get(int(ann.get("image_id", -1)))
                if not im:
                    continue
                iw = float(im.get("width", 0))
                ih = float(im.get("height", 0))
                bbox = ann.get("bbox", [])
                if iw <= 0 or ih <= 0 or len(bbox) != 4:
                    continue
                x, y, bw, bh = map(float, bbox)
                if bw <= 1 or bh <= 1:
                    continue
                xc = _clamp_norm((x + bw / 2.0) / iw)
                yc = _clamp_norm((y + bh / 2.0) / ih)
                wn = _clamp_norm(bw / iw)
                hn = _clamp_norm(bh / ih)
                fname_key = os.path.basename(str(im.get("file_name", "")))
                coco_boxes_by_filename.setdefault(fname_key, []).append(
                    f"{cat_map[cid]} {xc:.6f} {yc:.6f} {wn:.6f} {hn:.6f}"
                )
            if coco_boxes_by_filename:
                detected_format = "coco"
                break
        except Exception:
            continue

    source_class_map = _load_source_class_map(source_dir)
    images_copied = 0
    boxes_written = 0

    for img_path in sorted(image_files):
        fname = os.path.basename(img_path)
        stem = os.path.splitext(fname)[0]
        dest_img = os.path.join(images_out_dir, fname)
        shutil.copy2(img_path, dest_img)
        images_copied += 1

        out_lines: List[str] = []
        if detected_format == "coco":
            out_lines = coco_boxes_by_filename.get(fname, [])
        elif stem in txt_by_stem:
            lbl_src = txt_by_stem[stem]
            with open(lbl_src, "r", encoding="utf-8") as lf:
                raw_lines = [ln.strip() for ln in lf if ln.strip()]

            img_dims: Optional[Tuple[int, int]] = None
            for line in raw_lines:
                if "," in line:
                    # VisDrone CSV: bbox_left,bbox_top,bbox_width,bbox_height,score,object_category,truncation,occlusion
                    parts = [p.strip() for p in line.rstrip(",").split(",")]
                    if len(parts) < 6:
                        continue
                    detected_format = "visdrone"
                    try:
                        bx, by, bw, bh = map(float, parts[:4])
                        score = float(parts[4])
                        cat = int(float(parts[5]))
                    except ValueError:
                        continue
                    if score == 0 or cat not in _VISDRONE_TO_GATE_ID or bw <= 1 or bh <= 1:
                        continue
                    if img_dims is None:
                        img = cv2.imread(img_path)
                        if img is None:
                            break
                        img_dims = (img.shape[1], img.shape[0])
                    iw, ih = img_dims
                    if iw <= 0 or ih <= 0:
                        continue
                    xc = _clamp_norm((bx + bw / 2.0) / iw)
                    yc = _clamp_norm((by + bh / 2.0) / ih)
                    wn = _clamp_norm(bw / iw)
                    hn = _clamp_norm(bh / ih)
                    if wn <= 0 or hn <= 0:
                        continue
                    out_lines.append(f"{_VISDRONE_TO_GATE_ID[cat]} {xc:.6f} {yc:.6f} {wn:.6f} {hn:.6f}")
                else:
                    # YOLO Darknet format: cls xc yc w h
                    parts = line.split()
                    if len(parts) != 5:
                        continue
                    detected_format = "yolo"
                    try:
                        cls_id = int(float(parts[0]))
                        xc, yc, wn, hn = map(float, parts[1:])
                    except ValueError:
                        continue
                    if source_class_map is not None:
                        if cls_id not in source_class_map:
                            continue
                        gate_cls = source_class_map[cls_id]
                    elif 0 <= cls_id <= 5:
                        gate_cls = cls_id
                    else:
                        continue
                    out_lines.append(
                        f"{gate_cls} {_clamp_norm(xc):.6f} {_clamp_norm(yc):.6f} {_clamp_norm(wn):.6f} {_clamp_norm(hn):.6f}"
                    )

        dest_lbl = os.path.join(labels_out_dir, f"{stem}.txt")
        with open(dest_lbl, "w", encoding="utf-8") as out_f:
            out_f.write("\n".join(out_lines) + ("\n" if out_lines else ""))
        boxes_written += len(out_lines)

    return {
        "images_copied": images_copied,
        "boxes_written": boxes_written,
        "format_detected": detected_format,
    }


def download_and_prepare_gdrive_dataset(
    drive_ids: Dict[str, Optional[str]],
    output_root: str,
    include_background_negatives: bool = True,
    fallback_urls: Optional[Dict[str, str]] = None
) -> str:
    """
    Downloads split archives from Google Drive (via gdown) with automatic
    fallback to quota-free HTTPS mirrors (e.g., Ultralytics VisDrone assets)
    when Google Drive hits its 24h per-file download quota. Auto-detects and
    converts VisDrone, YOLO, or COCO annotations into the 6-class gate schema.
    """
    import urllib.request
    import zipfile

    default_mirrors = {
        "train": "https://github.com/ultralytics/assets/releases/download/v0.0.0/VisDrone2019-DET-train.zip",
        "val": "https://github.com/ultralytics/assets/releases/download/v0.0.0/VisDrone2019-DET-val.zip",
        "test": "https://github.com/ultralytics/assets/releases/download/v0.0.0/VisDrone2019-DET-test-dev.zip",
    }
    mirrors = fallback_urls if fallback_urls is not None else default_mirrors

    raw_dir = os.path.join(output_root, "_downloads")
    extract_base = os.path.join(output_root, "_unpacked")
    images_dir = os.path.join(output_root, "images")
    labels_dir = os.path.join(output_root, "labels")
    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(extract_base, exist_ok=True)

    for split_name in ["train", "val", "test"]:
        os.makedirs(os.path.join(images_dir, split_name), exist_ok=True)
        os.makedirs(os.path.join(labels_dir, split_name), exist_ok=True)

        file_id = drive_ids.get(split_name)
        mirror_url = mirrors.get(split_name)
        if not file_id and not mirror_url:
            continue

        archive_path = os.path.join(raw_dir, f"{split_name}_archive.zip")
        downloaded: Optional[str] = None

        if file_id:
            try:
                import gdown
                downloaded = gdown.download(id=file_id, output=archive_path, quiet=False, fuzzy=True)
            except Exception as exc:
                print(
                    f"[WARNING] Google Drive download failed for '{split_name}' "
                    f"(ID: {file_id}): {exc}"
                )
                downloaded = None

        if (not downloaded or not os.path.exists(downloaded)) and mirror_url:
            print(f"[INFO] Falling back to quota-free mirror for '{split_name}': {mirror_url}")
            urllib.request.urlretrieve(mirror_url, archive_path)
            downloaded = archive_path

        if not downloaded or not os.path.exists(downloaded):
            raise RuntimeError(
                f"Failed to download '{split_name}' dataset from both Google Drive "
                f"(ID: {file_id}) and mirror ({mirror_url})."
            )

        split_extract_dir = os.path.join(extract_base, split_name)
        os.makedirs(split_extract_dir, exist_ok=True)
        try:
            shutil.unpack_archive(downloaded, split_extract_dir)
        except shutil.ReadError:
            with zipfile.ZipFile(downloaded, "r") as zf:
                zf.extractall(split_extract_dir)

        stats = ingest_extracted_split(
            source_dir=split_extract_dir,
            images_out_dir=os.path.join(images_dir, split_name),
            labels_out_dir=os.path.join(labels_dir, split_name),
        )
        print(
            f"[INFO] Split '{split_name}': format={stats['format_detected']}, "
            f"images={stats['images_copied']}, boxes={stats['boxes_written']}"
        )

        # Free disk space in Colab after extracting & ingesting split
        shutil.rmtree(split_extract_dir, ignore_errors=True)
        if os.path.exists(downloaded):
            os.remove(downloaded)

    if include_background_negatives:
        _add_background_negatives(images_dir, labels_dir, count_per_split=15)

    yaml_path = os.path.join(output_root, "data.yaml")
    create_data_yaml(
        output_path=yaml_path,
        dataset_root=os.path.abspath(output_root).replace("\\", "/"),
        train_rel="images/train",
        val_rel="images/val",
        test_rel="images/test" if (drive_ids.get("test") or mirrors.get("test")) else "images/val"
    )
    return yaml_path


def ingest_visdrone_mot_split(
    mot_root: str,
    images_out_dir: str,
    labels_out_dir: str,
    frame_stride: int = 10
) -> Dict[str, Any]:
    """
    Converts an extracted VisDrone2019-MOT split directory
    (containing sequences/<seq>/*.jpg and annotations/<seq>.txt)
    into flat YOLO Darknet images and labels with 6 canonical gate classes.
    Uses frame_stride to prevent consecutive-frame redundancy and shrink upload size.
    """
    from PIL import Image

    os.makedirs(images_out_dir, exist_ok=True)
    os.makedirs(labels_out_dir, exist_ok=True)

    # Locate sequences/ and annotations/ even if nested one level deeper
    seq_root = os.path.join(mot_root, "sequences")
    ann_root = os.path.join(mot_root, "annotations")
    if not os.path.isdir(seq_root):
        for entry in os.listdir(mot_root):
            candidate_seq = os.path.join(mot_root, entry, "sequences")
            candidate_ann = os.path.join(mot_root, entry, "annotations")
            if os.path.isdir(candidate_seq) and os.path.isdir(candidate_ann):
                seq_root = candidate_seq
                ann_root = candidate_ann
                break

    if not os.path.isdir(seq_root) or not os.path.isdir(ann_root):
        raise FileNotFoundError(
            f"Expected 'sequences/' and 'annotations/' inside {mot_root}"
        )

    sequences_processed = 0
    images_copied = 0
    boxes_written = 0

    for seq_name in sorted(os.listdir(seq_root)):
        seq_dir = os.path.join(seq_root, seq_name)
        ann_file = os.path.join(ann_root, f"{seq_name}.txt")
        if not os.path.isdir(seq_dir) or not os.path.exists(ann_file):
            continue

        # Parse sequence annotation file:
        # <frame_index>,<target_id>,<bbox_left>,<bbox_top>,<bbox_width>,<bbox_height>,<score>,<cat>,<trunc>,<occ>
        boxes_by_frame: Dict[int, List[Tuple[float, float, float, float, int]]] = {}
        with open(ann_file, "r", encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line:
                    continue
                parts = [p.strip() for p in line.split(",")]
                if len(parts) < 8:
                    continue
                try:
                    frame_idx = int(parts[0])
                    bx, by, bw, bh = map(float, parts[2:6])
                    score = float(parts[6])
                    cat = int(float(parts[7]))
                except ValueError:
                    continue
                if score == 0 or cat not in _VISDRONE_TO_GATE_ID or bw <= 1 or bh <= 1:
                    continue
                boxes_by_frame.setdefault(frame_idx, []).append(
                    (bx, by, bw, bh, _VISDRONE_TO_GATE_ID[cat])
                )

        frame_files = sorted(
            fn for fn in os.listdir(seq_dir)
            if os.path.splitext(fn)[1].lower() in {".jpg", ".jpeg", ".png"}
        )
        if not frame_files:
            continue

        sequences_processed += 1
        img_w, img_h = Image.open(os.path.join(seq_dir, frame_files[0])).size
        if img_w <= 0 or img_h <= 0:
            continue

        for pos, fname in enumerate(frame_files):
            if pos % max(1, frame_stride) != 0:
                continue

            stem = os.path.splitext(fname)[0]
            try:
                frame_num = int(stem)
            except ValueError:
                frame_num = pos + 1

            src_img = os.path.join(seq_dir, fname)
            out_stem = f"{seq_name}_{stem}"
            shutil.copy2(src_img, os.path.join(images_out_dir, f"{out_stem}.jpg"))
            images_copied += 1

            yolo_lines: List[str] = []
            for bx, by, bw, bh, gate_cls in boxes_by_frame.get(frame_num, []):
                x1 = max(0.0, bx)
                y1 = max(0.0, by)
                x2 = min(float(img_w), bx + bw)
                y2 = min(float(img_h), by + bh)
                cw = x2 - x1
                ch = y2 - y1
                if cw <= 1.0 or ch <= 1.0:
                    continue
                xc = _clamp_norm((x1 + cw / 2.0) / img_w)
                yc = _clamp_norm((y1 + ch / 2.0) / img_h)
                wn = _clamp_norm(cw / img_w)
                hn = _clamp_norm(ch / img_h)
                if wn > 0 and hn > 0:
                    yolo_lines.append(f"{gate_cls} {xc:.6f} {yc:.6f} {wn:.6f} {hn:.6f}")

            with open(os.path.join(labels_out_dir, f"{out_stem}.txt"), "w", encoding="utf-8") as lf:
                lf.write("\n".join(yolo_lines) + ("\n" if yolo_lines else ""))
            boxes_written += len(yolo_lines)

    return {
        "sequences_processed": sequences_processed,
        "images_copied": images_copied,
        "boxes_written": boxes_written,
    }


def prepare_visdrone_mot_yolo_zip(
    train_mot_dir: str,
    val_mot_dir: str,
    output_zip_path: str,
    frame_stride: int = 10,
    include_background_negatives: bool = True
) -> Dict[str, Any]:
    """
    Converts extracted VisDrone2019-MOT train and val directories into a
    compact, Colab-ready YOLO dataset zip archive with relative data.yaml.
    """
    import tempfile
    import zipfile

    with tempfile.TemporaryDirectory() as staging_dir:
        images_dir = os.path.join(staging_dir, "images")
        labels_dir = os.path.join(staging_dir, "labels")

        train_stats = ingest_visdrone_mot_split(
            mot_root=train_mot_dir,
            images_out_dir=os.path.join(images_dir, "train"),
            labels_out_dir=os.path.join(labels_dir, "train"),
            frame_stride=frame_stride,
        )
        val_stats = ingest_visdrone_mot_split(
            mot_root=val_mot_dir,
            images_out_dir=os.path.join(images_dir, "val"),
            labels_out_dir=os.path.join(labels_dir, "val"),
            frame_stride=frame_stride,
        )

        if include_background_negatives:
            _add_background_negatives(images_dir, labels_dir, count_per_split=15)

        yaml_path = os.path.join(staging_dir, "data.yaml")
        create_data_yaml(
            output_path=yaml_path,
            dataset_root=".",
            train_rel="images/train",
            val_rel="images/val",
            test_rel="images/val",
        )

        os.makedirs(os.path.dirname(os.path.abspath(output_zip_path)), exist_ok=True)
        with zipfile.ZipFile(output_zip_path, "w", compression=zipfile.ZIP_STORED) as zf:
            for root, _, files in os.walk(staging_dir):
                for fname in files:
                    full_path = os.path.join(root, fname)
                    rel_path = os.path.relpath(full_path, staging_dir)
                    zf.write(full_path, rel_path)

    return {
        "output_zip": output_zip_path,
        "zip_size_mb": round(os.path.getsize(output_zip_path) / (1024 * 1024), 1),
        "train": train_stats,
        "val": val_stats,
    }



