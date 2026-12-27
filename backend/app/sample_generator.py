"""Generate realistic synthetic nail sample images for instant testing and demos."""

from __future__ import annotations

import io
from typing import Dict

import cv2
import numpy as np
from PIL import Image


def _make_nail_sample(variant: str) -> bytes:
    """Create a 480x480 synthetic finger+nail photo representing a specific visual cue."""
    w, h = 480, 480
    rng = np.random.default_rng(42)

    # Neutral soft studio backdrop
    img = np.full((h, w, 3), (226, 222, 218), dtype=np.uint8)  # BGR

    # Finger silhouette
    finger_mask = np.zeros((h, w), dtype=np.uint8)
    cv2.ellipse(finger_mask, (240, 320), (112, 210), 0, 0, 360, 255, -1)
    skin_bgr = np.array([154, 178, 216], dtype=np.float32)  # warm natural skin tone
    noise = rng.normal(0, 3.0, (h, w, 3)).astype(np.float32)

    for c in range(3):
        img[:, :, c] = np.where(
            finger_mask > 0,
            np.clip(skin_bgr[c] + noise[:, :, c], 0, 255),
            img[:, :, c],
        ).astype(np.uint8)

    # Shading around finger edges for 3D depth
    dist = cv2.distanceTransform(finger_mask, cv2.DIST_L2, 5)
    max_d = max(1.0, float(dist.max()))
    shade = 0.78 + 0.24 * np.clip(dist / max_d, 0, 1)
    for c in range(3):
        img[:, :, c] = np.where(
            finger_mask > 0,
            np.clip(img[:, :, c].astype(np.float32) * shade, 0, 255),
            img[:, :, c],
        ).astype(np.uint8)

    # Nail plate mask
    nail_mask = np.zeros((h, w), dtype=np.uint8)
    cv2.ellipse(nail_mask, (240, 220), (74, 102), 0, 0, 360, 255, -1)

    # Variant base colors (BGR)
    if variant == "healthy":
        nail_bgr = np.array([178, 186, 224], dtype=np.float32)  # healthy pinkish peach
    elif variant == "pale":
        nail_bgr = np.array([218, 220, 226], dtype=np.float32)  # pale washed-out bed
    elif variant == "yellow_fungal":
        nail_bgr = np.array([115, 198, 220], dtype=np.float32)  # amber-yellow
    elif variant == "cyanosis":
        nail_bgr = np.array([202, 152, 148], dtype=np.float32)  # bluish-violet
    elif variant == "melanonychia":
        nail_bgr = np.array([172, 182, 218], dtype=np.float32)
    elif variant == "beaus_lines":
        nail_bgr = np.array([176, 184, 220], dtype=np.float32)
    else:
        nail_bgr = np.array([178, 186, 224], dtype=np.float32)

    nail_noise = rng.normal(0, 2.5, (h, w, 3)).astype(np.float32)
    for c in range(3):
        img[:, :, c] = np.where(
            nail_mask > 0,
            np.clip(nail_bgr[c] + nail_noise[:, :, c], 0, 255),
            img[:, :, c],
        ).astype(np.uint8)

    # Add lunula (pale crescent near cuticle at bottom of nail)
    lunula_mask = np.zeros((h, w), dtype=np.uint8)
    cv2.ellipse(lunula_mask, (240, 305), (52, 28), 0, 180, 360, 255, -1)
    lunula_mask = cv2.bitwise_and(lunula_mask, nail_mask)
    if variant not in ("pale", "yellow_fungal"):
        for c in range(3):
            img[:, :, c] = np.where(
                lunula_mask > 0,
                np.clip(img[:, :, c].astype(np.float32) * 0.65 + 238 * 0.35, 0, 255),
                img[:, :, c],
            ).astype(np.uint8)

    # Variant-specific visual cues
    if variant == "yellow_fungal":
        # Rough grainy texture & thickened tip
        grain = rng.normal(0, 14.0, (h, w, 3)).astype(np.float32)
        for c in range(3):
            img[:, :, c] = np.where(
                nail_mask > 0,
                np.clip(img[:, :, c].astype(np.float32) + grain[:, :, c], 0, 255),
                img[:, :, c],
            ).astype(np.uint8)
        cv2.ellipse(img, (240, 148), (60, 24), 0, 0, 360, (130, 205, 225), -1)
        img = cv2.GaussianBlur(img, (3, 3), 0)

    elif variant == "melanonychia":
        # Distinct dark vertical pigment band along nail
        band_mask = np.zeros((h, w), dtype=np.uint8)
        cv2.rectangle(band_mask, (226, 120), (242, 320), 255, -1)
        band_mask = cv2.bitwise_and(band_mask, nail_mask)
        for c, val in enumerate([48, 56, 82]):
            img[:, :, c] = np.where(
                band_mask > 0,
                np.clip(img[:, :, c].astype(np.float32) * 0.25 + val * 0.75, 0, 255),
                img[:, :, c],
            ).astype(np.uint8)

    elif variant == "beaus_lines":
        # Transverse horizontal grooves
        for y_line in [195, 240]:
            groove = np.zeros((h, w), dtype=np.uint8)
            cv2.ellipse(groove, (240, y_line), (66, 6), 0, 0, 180, 255, 4)
            groove = cv2.bitwise_and(groove, nail_mask)
            for c in range(3):
                img[:, :, c] = np.where(
                    groove > 0,
                    np.clip(img[:, :, c].astype(np.float32) * 0.62, 0, 255),
                    img[:, :, c],
                ).astype(np.uint8)

    # Subtle specular highlight along nail plate
    hl_mask = np.zeros((h, w), dtype=np.uint8)
    cv2.ellipse(hl_mask, (218, 205), (14, 54), 5, 0, 360, 255, -1)
    hl_mask = cv2.GaussianBlur(cv2.bitwise_and(hl_mask, nail_mask), (15, 15), 0)
    alpha_hl = (hl_mask.astype(np.float32) / 255.0) * 0.22
    for c in range(3):
        img[:, :, c] = np.clip(
            img[:, :, c].astype(np.float32) * (1 - alpha_hl) + 255 * alpha_hl, 0, 255
        ).astype(np.uint8)

    # Cuticle rim
    cv2.ellipse(img, (240, 220), (74, 102), 0, 0, 360, (128, 145, 185), 2)

    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    buf = io.BytesIO()
    Image.fromarray(rgb).save(buf, format="PNG")
    return buf.getvalue()


SAMPLE_PROFILES: Dict[str, Dict[str, str]] = {
    "healthy": {
        "title": "Healthy Pink Nail",
        "subtitle": "Balanced perfusion, smooth nail plate",
    },
    "pale": {
        "title": "Pale Nail Bed",
        "subtitle": "Low pink tone (anemia/pallor cue)",
    },
    "yellow_fungal": {
        "title": "Yellow Thickened Nail",
        "subtitle": "Yellow-amber hue + rough texture",
    },
    "cyanosis": {
        "title": "Bluish Tint (Cyanosis)",
        "subtitle": "Cool bluish nail bed undertone",
    },
    "melanonychia": {
        "title": "Dark Vertical Band",
        "subtitle": "Longitudinal pigment streak (red-flag test)",
    },
    "beaus_lines": {
        "title": "Horizontal Grooves",
        "subtitle": "Transverse Beau's lines pattern",
    },
}


def get_sample_image(variant: str) -> bytes:
    if variant not in SAMPLE_PROFILES:
        variant = "healthy"
    return _make_nail_sample(variant)
