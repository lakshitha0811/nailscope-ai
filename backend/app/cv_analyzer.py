"""Computer-vision nail quality checker, ROI segmenter, and visual biomarker extractor."""

from __future__ import annotations

import base64
import io
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np
from PIL import Image, ImageOps


@dataclass
class QualityReport:
    overall_score: int
    sharpness_score: int
    lighting_score: int
    framing_score: int
    is_acceptable: bool
    warnings: List[str]


@dataclass
class VisualBiomarkers:
    dominant_hex: str
    mean_rgb: List[int]
    mean_lab: List[float]
    nail_coverage_pct: float
    pallor_index: float
    yellowing_index: float
    cyanosis_index: float
    dark_streak_score: float
    white_patch_score: float
    distal_band_contrast: float
    texture_roughness: float
    horizontal_ridge_score: float


def _clamp(val: float, low: float = 0.0, high: float = 100.0) -> float:
    return float(max(low, min(high, val)))


def _encode_png_data_url(bgr_img: np.ndarray) -> str:
    rgb = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(rgb)
    buf = io.BytesIO()
    pil_img.save(buf, format="PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _segment_nail_roi(bgr: np.ndarray) -> Tuple[np.ndarray, Tuple[int, int, int, int], float]:
    """
    Locate the primary nail plate near the center of the frame.
    Uses central-core color similarity against surrounding skin/backdrop so the
    extracted ROI isolates the nail plate rather than the entire finger.
    Returns (binary_mask_uint8, bounding_box_xywh, coverage_pct).
    """
    h, w = bgr.shape[:2]
    center_x, center_y = w // 2, h // 2
    img_area = float(h * w)

    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)

    # Sample the core nail seed near center (user is guided to center the nail)
    seed_mask = np.zeros((h, w), dtype=np.uint8)
    cv2.ellipse(seed_mask, (center_x, center_y - int(h * 0.03)), (int(w * 0.08), int(h * 0.11)), 0, 0, 360, 255, -1)
    seed_lab = lab[seed_mask > 0]
    seed_med = np.median(seed_lab, axis=0) if seed_lab.size else np.array([170.0, 135.0, 135.0])

    # Search window for the nail plate (up to ~35% of frame)
    search_mask = np.zeros((h, w), dtype=np.uint8)
    cv2.ellipse(search_mask, (center_x, center_y - int(h * 0.02)), (int(w * 0.24), int(h * 0.30)), 0, 0, 360, 255, -1)

    # Also sample outer ring inside search_mask boundary to estimate surrounding skin/backdrop
    ring_outer = np.zeros((h, w), dtype=np.uint8)
    cv2.ellipse(ring_outer, (center_x, center_y - int(h * 0.02)), (int(w * 0.29), int(h * 0.35)), 0, 0, 360, 255, -1)
    ring_mask = (ring_outer > 0) & (search_mask == 0)
    ring_lab = lab[ring_mask]
    ring_med = np.median(ring_lab, axis=0) if ring_lab.size else seed_med

    # Distance to central nail seed vs distance to surrounding skin/ring
    dist_to_seed = np.linalg.norm((lab - seed_med) * np.array([0.55, 1.25, 1.25]), axis=2)
    dist_to_ring = np.linalg.norm((lab - ring_med) * np.array([0.55, 1.25, 1.25]), axis=2)

    seed_ring_sep = float(np.linalg.norm((seed_med - ring_med) * np.array([0.55, 1.25, 1.25])))

    if seed_ring_sep >= 8.0:
        # Pixel belongs to nail if closer to seed (or within tight tolerance) and inside search window
        cand = ((dist_to_seed <= dist_to_ring * 1.05) & (dist_to_seed < 42.0) & (search_mask > 0)).astype(np.uint8) * 255
        # Always include central seed so dark streaks inside the nail aren't dropped
        cand = cv2.bitwise_or(cand, seed_mask)
    else:
        # Uniform nail/skin tone: use tight adaptive central ellipse
        cand = np.zeros((h, w), dtype=np.uint8)
        cv2.ellipse(cand, (center_x, center_y - int(h * 0.03)), (int(w * 0.14), int(h * 0.20)), 0, 0, 360, 255, -1)

    k_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
    k_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    cand = cv2.morphologyEx(cand, cv2.MORPH_CLOSE, k_close)
    cand = cv2.morphologyEx(cand, cv2.MORPH_OPEN, k_open)

    contours, _ = cv2.findContours(cand, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    best_mask = None
    best_score = -1.0

    for cnt in contours:
        area = cv2.contourArea(cnt)
        area_ratio = area / img_area
        if area_ratio < 0.03 or area_ratio > 0.34:
            continue
        m = cv2.moments(cnt)
        if m["m00"] == 0:
            continue
        cx = m["m10"] / m["m00"]
        cy = m["m01"] / m["m00"]
        dist_center = np.hypot((cx - center_x) / w, (cy - center_y) / h)
        if dist_center > 0.25:
            continue
        score = area_ratio * (1.2 - dist_center)
        if score > best_score:
            best_score = score
            mask_tmp = np.zeros((h, w), dtype=np.uint8)
            cv2.drawContours(mask_tmp, [cnt], -1, 255, -1)
            best_mask = mask_tmp

    if best_mask is None:
        best_mask = np.zeros((h, w), dtype=np.uint8)
        cv2.ellipse(
            best_mask,
            (center_x, center_y - int(h * 0.03)),
            (int(w * 0.14), int(h * 0.20)),
            0,
            0,
            360,
            255,
            -1,
        )

    ys, xs = np.where(best_mask > 0)
    x1, x2 = int(xs.min()), int(xs.max())
    y1, y2 = int(ys.min()), int(ys.max())
    bbox = (x1, y1, max(1, x2 - x1), max(1, y2 - y1))
    coverage_pct = round(float(np.sum(best_mask > 0) / img_area * 100.0), 1)
    return best_mask, bbox, coverage_pct


def analyze_nail_image(image_bytes: bytes) -> Dict[str, Any]:
    """
    Analyze a nail photograph for image quality and extract clinical visual biomarkers.
    Returns quality report, biomarkers, and base64-encoded annotated preview + thumbnail.
    """
    pil_img = Image.open(io.BytesIO(image_bytes))
    pil_img = ImageOps.exif_transpose(pil_img).convert("RGB")

    max_dim = 640
    w_orig, h_orig = pil_img.size
    scale = min(1.0, max_dim / float(max(w_orig, h_orig)))
    new_w = max(120, int(w_orig * scale))
    new_h = max(120, int(h_orig * scale))
    resized = pil_img.resize((new_w, new_h), Image.Resampling.LANCZOS)

    rgb = np.array(resized, dtype=np.uint8)
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

    mask, bbox, coverage_pct = _segment_nail_roi(bgr)
    x, y, bw, bh = bbox
    roi_bgr = bgr[y : y + bh, x : x + bw]
    roi_mask = mask[y : y + bh, x : x + bw] > 0

    # --- 1. Image Quality Assessment ---
    gray_roi = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2GRAY)
    lap_var = float(cv2.Laplacian(gray_roi, cv2.CV_64F).var())
    sharpness_score = int(round(_clamp((lap_var / 95.0) * 100.0, 22.0, 100.0)))

    lab_full = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    l_full = lab_full[:, :, 0].astype(np.float32) * (100.0 / 255.0)
    mean_l_full = float(np.mean(l_full))
    overexposed_pct = float(np.mean(l_full > 94.0) * 100.0)
    underexposed_pct = float(np.mean(l_full < 14.0) * 100.0)

    lum_penalty = 0.0
    if mean_l_full < 35.0:
        lum_penalty = (35.0 - mean_l_full) * 2.1
    elif mean_l_full > 86.0:
        lum_penalty = (mean_l_full - 86.0) * 2.2
    lighting_score = int(
        round(_clamp(100.0 - lum_penalty - overexposed_pct * 0.9 - underexposed_pct * 0.9, 10.0, 100.0))
    )

    if 6.0 <= coverage_pct <= 40.0:
        framing_score = 94
    elif coverage_pct < 6.0:
        framing_score = int(round(_clamp(40.0 + coverage_pct * 8.0, 25.0, 90.0)))
    else:
        framing_score = int(round(_clamp(94.0 - (coverage_pct - 40.0) * 1.4, 45.0, 94.0)))

    overall_quality = int(round(0.38 * sharpness_score + 0.37 * lighting_score + 0.25 * framing_score))

    warnings: List[str] = []
    if sharpness_score < 35:
        warnings.append("Image appears soft or slightly out of focus — hold camera steady ~15 cm away and tap the nail to focus.")
    if mean_l_full < 34.0:
        warnings.append("Lighting is quite dim — brighter indirect daylight improves color accuracy.")
    elif mean_l_full > 86.0 or overexposed_pct > 25.0:
        warnings.append("Strong glare or overexposure detected — tilt slightly away from direct flash/lamp.")
    if coverage_pct < 5.0:
        warnings.append("Nail appears small in the frame — move slightly closer so the nail fills the center guide.")

    quality = QualityReport(
        overall_score=overall_quality,
        sharpness_score=sharpness_score,
        lighting_score=lighting_score,
        framing_score=framing_score,
        is_acceptable=overall_quality >= 35,
        warnings=warnings,
    )

    # --- 2. Visual Biomarker Extraction inside ROI Mask ---
    roi_rgb = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2RGB)
    roi_lab = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2LAB)
    roi_hsv = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2HSV)

    valid_rgb = roi_rgb[roi_mask]
    valid_lab = roi_lab[roi_mask]
    valid_hsv = roi_hsv[roi_mask]

    if valid_rgb.size == 0:
        valid_rgb = roi_rgb.reshape(-1, 3)
        valid_lab = roi_lab.reshape(-1, 3)
        valid_hsv = roi_hsv.reshape(-1, 3)

    med_rgb = np.median(valid_rgb, axis=0).astype(int).tolist()
    dominant_hex = "#{:02X}{:02X}{:02X}".format(med_rgb[0], med_rgb[1], med_rgb[2])

    l_vals = valid_lab[:, 0].astype(np.float32) * (100.0 / 255.0)
    a_vals = valid_lab[:, 1].astype(np.float32) - 128.0
    b_vals = valid_lab[:, 2].astype(np.float32) - 128.0

    mean_l = float(np.mean(l_vals))
    mean_a = float(np.mean(a_vals))
    mean_b = float(np.mean(b_vals))

    h_vals = valid_hsv[:, 0].astype(np.float32)
    s_vals = valid_hsv[:, 1].astype(np.float32)
    v_vals = valid_hsv[:, 2].astype(np.float32)

    # A. Pallor Index: high luminance + low pink redness (a*)
    low_redness = _clamp((9.5 - mean_a) * 8.5, 0.0, 100.0)
    high_brightness = _clamp((mean_l - 65.0) * 2.5, 0.0, 100.0)
    pallor_index = round(_clamp(0.65 * low_redness + 0.35 * high_brightness, 0.0, 100.0), 1)

    # B. Yellowing Index
    yellow_hsv_frac = float(np.mean((h_vals >= 14) & (h_vals <= 36) & (s_vals >= 42) & (v_vals >= 60)))
    b_yellow_score = _clamp((mean_b - 13.5) * 4.2, 0.0, 100.0)
    yellowing_index = round(_clamp(0.55 * b_yellow_score + 0.45 * (yellow_hsv_frac * 130.0), 0.0, 100.0), 1)

    # C. Cyanosis Index
    cyan_hsv_frac = float(np.mean((h_vals >= 92) & (h_vals <= 145) & (s_vals >= 24) & (v_vals >= 35)))
    blue_lab_score = _clamp((-mean_b + 0.5) * 7.5 + max(0.0, 8.0 - mean_a) * 2.5, 0.0, 100.0)
    cyanosis_index = round(_clamp(0.55 * blue_lab_score + 0.45 * (cyan_hsv_frac * 140.0), 0.0, 100.0), 1)

    # D. Dark Longitudinal Streak Score (interior 70% rows, interior 76% columns to exclude curved edge shadow)
    roi_l_2d = roi_lab[:, :, 0].astype(np.float32) * (100.0 / 255.0)
    roi_l_masked = np.where(roi_mask, roi_l_2d, np.nan)
    h_r, w_r = roi_l_masked.shape
    if h_r >= 16 and w_r >= 16:
        inner = roi_l_masked[int(h_r * 0.15) : int(h_r * 0.85), int(w_r * 0.12) : int(w_r * 0.88)]
        col_medians = np.nanmedian(inner, axis=0)
        valid_cols = col_medians[~np.isnan(col_medians)]
        if valid_cols.size >= 8:
            nail_med_l = float(np.nanmedian(inner))
            darkest_col_l = float(np.percentile(valid_cols, 5))
            bright_col_l = float(np.percentile(valid_cols, 80))
            contrast_drop = max(0.0, nail_med_l - darkest_col_l)
            band_locality = max(0.0, bright_col_l - darkest_col_l)
            dark_streak_score = round(_clamp((contrast_drop * 2.1 + band_locality * 1.1) - 14.0, 0.0, 100.0), 1)
        else:
            dark_streak_score = 0.0
    else:
        dark_streak_score = 0.0

    # E. White Patch / Ground-Glass Leukonychia Score
    white_frac = float(np.mean((l_vals >= 76.0) & (s_vals <= 44.0)))
    white_patch_score = round(_clamp(white_frac * 115.0, 0.0, 100.0), 1)

    # F. Distal Band Contrast (Terry's nails)
    if h_r >= 20:
        prox_l = float(np.nanmean(roi_l_masked[: int(h_r * 0.68), :]))
        dist_l = float(np.nanmean(roi_l_masked[int(h_r * 0.75) :, :]))
        if not np.isnan(prox_l) and not np.isnan(dist_l):
            distal_band_contrast = round(_clamp((prox_l - dist_l - 4.0) * 4.5, 0.0, 100.0), 1)
        else:
            distal_band_contrast = 0.0
    else:
        distal_band_contrast = 0.0

    # G. Texture Roughness & Horizontal Ridge (Beau's lines) Score inside eroded interior mask
    erode_k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    interior_mask = cv2.erode(roi_mask.astype(np.uint8) * 255, erode_k) > 0
    if not np.any(interior_mask):
        interior_mask = roi_mask

    gray_f = gray_roi.astype(np.float32)
    gx = cv2.Sobel(gray_f, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray_f, cv2.CV_32F, 0, 1, ksize=3)
    gx_roi = np.abs(gx)[interior_mask]
    gy_roi = np.abs(gy)[interior_mask]

    if gx_roi.size > 0:
        grad_mag = float(np.mean(np.sqrt(gx_roi ** 2 + gy_roi ** 2)))
        texture_roughness = round(_clamp((grad_mag - 5.5) * 2.5, 0.0, 100.0), 1)
        mean_gx = float(np.mean(gx_roi)) + 1e-4
        mean_gy = float(np.mean(gy_roi))
        ratio_y_x = mean_gy / mean_gx
        horizontal_ridge_score = round(
            _clamp((ratio_y_x - 1.12) * 58.0 + max(0.0, mean_gy - 8.0) * 1.6, 0.0, 100.0), 1
        )
    else:
        texture_roughness = 0.0
        horizontal_ridge_score = 0.0

    biomarkers = VisualBiomarkers(
        dominant_hex=dominant_hex,
        mean_rgb=med_rgb,
        mean_lab=[round(mean_l, 1), round(mean_a, 1), round(mean_b, 1)],
        nail_coverage_pct=coverage_pct,
        pallor_index=pallor_index,
        yellowing_index=yellowing_index,
        cyanosis_index=cyanosis_index,
        dark_streak_score=dark_streak_score,
        white_patch_score=white_patch_score,
        distal_band_contrast=distal_band_contrast,
        texture_roughness=texture_roughness,
        horizontal_ridge_score=horizontal_ridge_score,
    )

    # --- 3. Generate Annotated Inspection Image ---
    annotated = bgr.copy()
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    overlay = annotated.copy()
    overlay[mask == 0] = (overlay[mask == 0] * 0.55).astype(np.uint8)
    annotated = cv2.addWeighted(overlay, 0.65, annotated, 0.35, 0)
    cv2.drawContours(annotated, contours, -1, (184, 168, 20), 2)

    bracket_len = max(10, min(bw, bh) // 6)
    color_br = (212, 188, 6)
    x2, y2 = x + bw, y + bh
    for (px, py, dx, dy) in [
        (x, y, 1, 1),
        (x2, y, -1, 1),
        (x, y2, 1, -1),
        (x2, y2, -1, -1),
    ]:
        cv2.line(annotated, (px, py), (px + dx * bracket_len, py), color_br, 2)
        cv2.line(annotated, (px, py), (px, py + dy * bracket_len), color_br, 2)

    annotated_data_url = _encode_png_data_url(annotated)
    thumb = cv2.resize(bgr, (180, max(100, int(180 * new_h / new_w))), interpolation=cv2.INTER_AREA)
    thumbnail_data_url = _encode_png_data_url(thumb)

    return {
        "quality": asdict(quality),
        "biomarkers": asdict(biomarkers),
        "annotated_image": annotated_data_url,
        "thumbnail_image": thumbnail_data_url,
        "image_dimensions": {"width": w_orig, "height": h_orig},
    }
