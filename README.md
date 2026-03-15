<p align="center">
  <img src="kaggle_129605_logos_header.png" alt="Dal Shemagh Detection Challenge" width="100%"/>
</p>

<h1 align="center">Dal Shemagh Detection Challenge — "Wear It Right"</h1>

<p align="center">
  <b>Ranked 17th out of 147 teams</b><br>
  Public Score: <b>0.772</b> &nbsp;|&nbsp; Private Score: <b>0.752</b>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Model-YOLOv11x-blue?style=flat-square" />
  <img src="https://img.shields.io/badge/Framework-Ultralytics-purple?style=flat-square" />
  <img src="https://img.shields.io/badge/GPU-L4-green?style=flat-square" />
  <img src="https://img.shields.io/badge/Rank-17%2F147-gold?style=flat-square" />
</p>

---

## About the Competition

Inspired by Saudi Arabian cultural heritage, the **"Wear It Right"** challenge (hosted by [Dal](https://www.kaggle.com/competitions/dal-shemagh-detection-challenge)) asks participants to build AI models that can:

1. **Detect** the presence of a person and a shemagh in an image
2. **Localize** the person's head and the shemagh with bounding boxes
3. **Classify** whether the shemagh is worn correctly on the head (`right_place`)

The evaluation metric combines two components equally:

$$\text{Final Score} = 0.5 \times \text{mAP@[0.5:0.95]} + 0.5 \times \text{F1-Score}$$

- **mAP@[0.5:0.95]** — standard object detection metric for bounding box quality
- **F1-Score** — binary classification accuracy for the `right_place` prediction

---

## Our Approach

We treated this as a **two-stage problem**: first detect objects with a powerful detector, then apply spatial reasoning to determine if the shemagh is worn correctly. Here's the full pipeline:

### Phase 1 — Data Preparation

The dataset consists of 640×640 images with two object classes: `head` (class 0) and `shemagh` (class 1). Each training image has YOLO-format label files and a CSV with `right_place` ground truth.

We built a **stratified train/val split** (80/20) to preserve the distribution of rare categories. Images were bucketed by their content profile:

| Category | Description |
|----------|-------------|
| `true` | Shemagh correctly on head |
| `both_false` | Head and shemagh present, but not worn correctly |
| `head_only` | Only head visible |
| `shemagh_only` | Only shemagh visible |
| `neither` | No head or shemagh |

The `right_place = True` cases were extremely rare (~5 images), so we reserved 4 for training and 1 for validation to avoid data starvation.

### Phase 2 — YOLOv11x Training

We trained **YOLOv11x** (the extra-large variant) using Ultralytics on a Google Colab L4 GPU. Two training runs were conducted with different hyperparameter configurations:

**Run 1 — Baseline**
| Parameter | Value |
|-----------|-------|
| Epochs | 300 (early stop at patience=50) |
| Image size | 640 |
| Optimizer | AdamW |
| Learning rate | 0.001 → cosine decay to 0.01× |
| Warmup | 5 epochs |
| Augmentation | Mosaic + MixUp (0.15) + Copy-Paste (0.3) |

**Run 2 — Tuned**
| Parameter | Value |
|-----------|-------|
| Learning rate | 0.0005 (lower for stability) |
| Warmup | 10 epochs (longer warmup) |
| Weight decay | 0.001 (stronger regularization) |
| MixUp | 0.2 (more aggressive) |
| Copy-Paste | 0.4 (more aggressive) |
| Degrees | 15° (more rotation) |
| Close mosaic | epoch 20 (earlier) |

Both runs were compared on validation mAP@0.5:0.95, and the better model was selected automatically.

### Phase 3 — Threshold Calibration for `right_place`

This is the core of our classification strategy. Instead of training a separate classifier, we used **spatial reasoning on the detector's own outputs**:

> *If a high-confidence head and a high-confidence shemagh overlap spatially, with the head above the shemagh and both horizontally aligned — the shemagh is being worn correctly.*

Three thresholds control this logic:
- **`conf_thr`** — minimum detection confidence to consider a box
- **`iou_thr`** — minimum IoU between head and shemagh (or head-center-inside-shemagh)
- **`horiz_thr`** — maximum horizontal offset between head and shemagh centers

We ran a **grid search** over all threshold combinations on the full training set (inferenced at low conf=0.1 to capture all candidates), optimizing for F1-score against the ground truth `right_place` labels.

### Phase 4 — Test-Time Augmentation & Submission

Final inference used:
- **TTA** (test-time augmentation) enabled via Ultralytics `augment=True`
- Low conf=0.1 for `right_place` classification (capture all potential detections)
- Higher conf=0.25 for the bounding boxes written to the submission CSV
- The calibrated spatial thresholds from Phase 3

### Phase 5 — Manual Review & Correction

We built a custom **interactive review tool** (`tools/review_submission.py`) — a Flask + Canvas-based web app that lets you:
- Browse every test image with predicted bounding boxes overlaid
- **Select, move, resize** any bounding box directly on the canvas
- **Add new** head/shemagh boxes by drawing on the image
- **Delete** incorrect detections
- **Toggle** the `right_place` classification per image
- Changes auto-save on navigation; export to `submission_corrected.csv`

This manual pass caught edge cases the model struggled with — partially occluded faces, shemaghs draped over shoulders vs. worn on the head, and unusual camera angles.

---

## Results

| Metric | Score |
|--------|-------|
| **Public Score** | 0.772 |
| **Private Score** | 0.752 |
| **Rank** | **17 / 147 teams** |

---

## Repository Structure

```
dal-shemagh-competition/
├── README.md                      # This file
├── kaggle_129605_logos_header.png  # Competition banner
├── dal_shemagh_pipeline.ipynb     # Full training pipeline (Colab notebook)
├── submission_corrected.csv       # Final submission (after manual review)
└── tools/
    └── review_submission.py       # Interactive bbox review & correction tool
```

---

## How to Run

### Training Pipeline (Google Colab)

1. Open `dal_shemagh_pipeline.ipynb` in Google Colab
2. Set your Kaggle API token in the setup cell
3. Run all cells — the notebook handles everything from data download to submission generation

### Review Tool (Local)

```bash
pip install flask pillow
python tools/review_submission.py
```

Opens a browser UI at `http://127.0.0.1:7860` for interactive bbox editing.

---

## Tech Stack

- **[Ultralytics YOLOv11x](https://docs.ultralytics.com/)** — object detection
- **Google Colab (L4 GPU)** — training environment
- **Flask + HTML5 Canvas** — manual review tool
- **Python** — data processing, threshold calibration, submission generation

---

## License

This project was built for the [Dal Shemagh Detection Challenge](https://www.kaggle.com/competitions/dal-shemagh-detection-challenge) on Kaggle. The dataset is provided by the competition organizers.
