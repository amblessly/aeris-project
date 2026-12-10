# AERIS AI / Human Detection Real-Data Evaluation Report

**Audit ID:** real_hardware_audit_20261210  
**Date:** 2026-12-10 20:13:00+08:00 (Asia/Manila)  
**Status:** BLOCKED FOR ACCURACY METRICS (NO LABELED GROUND TRUTH)

## 1. What Was Actually Verified
- The running system uses **real AMG8833 thermal frames** (8x8, 64 pixels) from I2C address 0x69 (confirmed by live API and DB evidence).
- The detection pipeline is **heuristic thermal-region detection** (`app/sensors/thermal_processing.py` + `app/ai/human_detection.py`).
- The system explicitly labels this as **not human identification** (API note: "General thermal-region detection from real AMG8833 readings; not human identification").
- No trained ML/AI model file/inference path was identified for this detection path; the method is rule-based/heuristic.

## 2. Method (Actual)
- Input: AMG8833 8x8 temperature frame (°C).
- Background model: per-pixel EMA baseline (slow adaptation; warm pixels updated very slowly).
- Warm pixel criteria: delta over average/background threshold and strong-absolute guard.
- Segmentation: 4-neighborhood connected components.
- Region metrics: pixel count, bbox, centroid, max/mean/delta, heuristic confidence.
- Output: `person_detected` (meaningful warm region detected, legacy field name), `detection_type` (`thermal_object`/`none`), `regions[]`, `confidence` (heuristic).
- Key config (from code): `THERMAL_PRESENCE_DELTA_C=3.0`, `THERMAL_PRESENCE_MIN_PIXELS=4`, `AMG8833_POLL_HZ=5`.

## 3. Real Evaluation Data Collected in This Audit
- Labeled ground-truth samples: **0**
- Labeled empty-scene samples: **0**
- Labeled human-present samples: **0**
- Live API capture: detection available=true, person_detected=false, regions=[], background_ready=true (single observed state at capture time).

## 4. Metrics (NOT FABRICATED)

| Metric | Value | Reason |
|---|---:|---|
| True Positives (TP) | NOT COMPUTED | No labeled ground truth |
| True Negatives (TN) | NOT COMPUTED | No labeled ground truth |
| False Positives (FP) | NOT COMPUTED | No labeled ground truth |
| False Negatives (FN) | NOT COMPUTED | No labeled ground truth |
| Accuracy | NOT COMPUTED | No labeled ground truth |
| Precision | NOT COMPUTED | No labeled ground truth |
| Recall / Sensitivity | NOT COMPUTED | No labeled ground truth |
| Specificity | NOT COMPUTED | No labeled ground truth |
| F1-score | NOT COMPUTED | No labeled ground truth |
| Confusion Matrix | NOT COMPUTED | No labeled ground truth |

**No defensible accuracy percentage can be reported for this audit.**

## 5. Why Metrics Are Invalid Without More Data
- TP/TN/FP/FN require each trial to have an independent ground-truth label (human present / not present) and the system prediction for the same trial.
- The current DB/API evidence shows real detections/frames but not labeled ground-truth annotations.
- Any accuracy number without this would be fabricated.

## 6. Minimum Evidence Required to Complete a Real Evaluation
1. Define a privacy-safe test protocol (no identifying imagery; record conditions and labels).
2. Collect N labeled empty-scene trials (varied ambient temps/backgrounds).
3. Collect N labeled human-present trials (varied distances/positions/occupancy), with explicit ground truth per trial.
4. Save trial-level raw CSV/JSON: timestamp, ambient notes, ground_truth, predicted_label, confidence, max/avg/min temp, region_count.
5. Compute confusion matrix and metrics from the labeled set only.
6. Report sample counts, class balance, and limitations.

## 7. Evidence
- `docs/test_evidence/real_hardware_audit_20261210/ai_detection_evaluation.json`
- `docs/test_evidence/real_hardware_audit_20261210/api_status.json`
- `docs/test_evidence/real_hardware_audit_20261210/api_thermal_latest.json`
- `docs/test_evidence/real_hardware_audit_20261210/db_snapshot.json`
- `app/sensors/thermal_processing.py`
- `app/ai/human_detection.py`
