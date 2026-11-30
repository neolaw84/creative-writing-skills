#!/usr/bin/env python3
"""
analyze_manga_layout.py - Manga & Storyboard Computer Vision Layout Helper

Assists in detecting panel boundaries, gutters, ballpark aspect ratios,
and candidate polyptych divisions across manga pages.

Usage:
    python analyze_manga_layout.py --image "extracted_pages/page_01.png"
"""

import sys
import argparse
from pathlib import Path

try:
    import cv2
    import numpy as np
except ImportError as e:
    print(f"Error: Missing required packages ({e}). Ensure opencv-python and numpy are installed.")
    sys.exit(1)


def ballpark_aspect_ratio(w: int, h: int) -> str:
    """Map width and height to intuitive storyboard / manga ballpark aspect ratios."""
    if h == 0:
        return "~1:1"
    ratio = w / h
    if 0.9 <= ratio <= 1.15:
        return "~1:1 (Square)"
    elif 1.15 < ratio <= 1.45:
        return "~4:3 (Landscape / Standard)"
    elif 1.45 < ratio <= 2.2:
        return "~16:9 (Cinematic Widescreen / Wide Tier)"
    elif ratio > 2.2:
        return "~3:1 (Panoramic Horizontal Strip)"
    elif 0.65 <= ratio < 0.9:
        return "~3:4 or ~2:3 (Portrait)"
    elif 0.35 <= ratio < 0.65:
        return "~1:2 (Vertical Strip)"
    else:
        return "~1:3 (Narrow Vertical Strip)"


def analyze_layout(image_path: str):
    image_path = Path(image_path)
    if not image_path.exists():
        print(f"Error: Image '{image_path}' not found.")
        sys.exit(1)

    img = cv2.imread(str(image_path))
    if img is None:
        print(f"Error: Failed to read image '{image_path}'.")
        sys.exit(1)

    h, w, _ = img.shape
    total_area = w * h
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Threshold: manga gutters are typically pure white (or black in dark flashbacks)
    _, thresh = cv2.threshold(gray, 240, 255, cv2.THRESH_BINARY_INV)

    contours, hierarchy = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    panels = []
    for c in contours:
        x_c, y_c, w_c, h_c = cv2.boundingRect(c)
        area = w_c * h_c
        area_pct = (area / total_area) * 100

        # Filter out tiny specks, stray text, or page numbers
        if area_pct >= 4.0:
            panels.append({
                "bbox": [x_c, y_c, w_c, h_c],
                "area_pct": round(area_pct, 1),
                "ballpark_aspect": ballpark_aspect_ratio(w_c, h_c),
                "width": w_c,
                "height": h_c,
                "top": y_c,
                "bottom": y_c + h_c,
                "left": x_c,
                "right": x_c + w_c
            })

    # Sort panels in Japanese Reading Order: Top to Bottom, then Right to Left
    # Group into vertical tiers with a 5% height tolerance
    tier_tolerance = h * 0.05
    panels.sort(key=lambda p: p["top"])

    tiers = []
    current_tier = []
    current_tier_y = -1

    for p in panels:
        if current_tier_y == -1 or abs(p["top"] - current_tier_y) <= tier_tolerance:
            current_tier.append(p)
            current_tier_y = p["top"] if current_tier_y == -1 else min(current_tier_y, p["top"])
        else:
            # Sort previous tier from Right to Left (descending X)
            current_tier.sort(key=lambda item: item["left"], reverse=True)
            tiers.append(current_tier)
            current_tier = [p]
            current_tier_y = p["top"]

    if current_tier:
        current_tier.sort(key=lambda item: item["left"], reverse=True)
        tiers.append(current_tier)

    # Flatten sorted panels
    ordered_panels = [p for tier in tiers for p in tier]

    print(f"\n========================================================")
    print(f"Layout Analysis for: {image_path.name} ({w}x{h} px)")
    print(f"Detected Tiers: {len(tiers)} | Total Substantial Panels: {len(ordered_panels)}")
    print(f"========================================================")

    panel_idx = 1
    for t_idx, tier in enumerate(tiers, 1):
        print(f"\n--- Tier {t_idx} ({len(tier)} panel{'s' if len(tier) > 1 else ''}) ---")
        # Check potential polyptych: multiple panels in the same tier spanning across vertical gutters
        if len(tier) >= 2:
            print(f"  * Note: Multiple panels in Tier {t_idx}. Inspect for polyptych (divided image across gutters)!")

        for p in tier:
            size_label = "Small" if p["area_pct"] < 15 else "Medium" if p["area_pct"] < 30 else "Large" if p["area_pct"] < 65 else "Splash / Full Page"
            print(f"  Panel {panel_idx}: {size_label} (~{p['area_pct']}%) | Ratio: {p['ballpark_aspect']} | Bounds: [x={p['left']}, y={p['top']}, w={p['width']}, h={p['height']}]")
            panel_idx += 1

    print("\nReminder: Japanese reading order applied (Right-to-Left, Top-to-Bottom).")


def main():
    parser = argparse.ArgumentParser(description="Analyze manga page layout and panel structure.")
    parser.add_argument("--image", "-i", required=True, help="Path to input manga page image.")
    args = parser.parse_args()
    analyze_layout(args.image)


if __name__ == "__main__":
    main()
