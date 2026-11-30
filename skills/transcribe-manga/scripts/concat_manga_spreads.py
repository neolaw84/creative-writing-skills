#!/usr/bin/env python3
"""
concat_manga_spreads.py - Manga & Storyboard Batch Centerfold Concatenator

Stitches a batch of manga pages into a single composite image with:
  - Horizontal RTL (Right-to-Left) centerfold layout for facing spreads:
      [ Left Page (N+1) ] | Gutter | [ Right Page (N) ]
  - Vertical TTB (Top-to-Bottom) stacking for batches > 2 pages.
  - Support for arbitrary standalone pages (covers, publisher credits, colophons).
  - Clear visual header banners and gutter lines for unambiguous multimodal LLM reading.

Usage:
  python concat_manga_spreads.py --input-dir "extracted_pages/" --from 2 --to 5 --output "batch_p02_p05.png"
  python concat_manga_spreads.py --input-dir "extracted_pages/" --from 1 --to 1 --standalone-pages 1 --output "batch_p01.png"
"""

import os
import sys
import argparse
from pathlib import Path
from typing import List, Tuple, Optional, Set

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError as e:
    print(f"Error: Missing Pillow ({e}). Run: pip install pillow")
    sys.exit(1)


def parse_page_list(pages_str: Optional[str]) -> Set[int]:
    """Parse comma-separated page numbers or ranges, e.g. '1,2,5-7'."""
    if not pages_str:
        return set()
    result = set()
    for part in pages_str.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start, end = part.split("-", 1)
            result.update(range(int(start), int(end) + 1))
        else:
            result.add(int(part))
    return result


def find_page_image(input_dir: Path, page_num: int) -> Optional[Path]:
    """Find the image file corresponding to page_num in input_dir."""
    patterns = [
        f"page_{page_num:02d}.png",
        f"page_{page_num:03d}.png",
        f"page_{page_num}.png",
        f"page_{page_num:02d}.jpg",
        f"page_{page_num:03d}.jpg",
        f"page_{page_num}.jpg",
        f"page_{page_num:02d}.webp",
        f"page_{page_num}.webp",
    ]
    for pat in patterns:
        candidate = input_dir / pat
        if candidate.exists():
            return candidate
    # Fallback search
    for f in input_dir.iterdir():
        if f.stem in (f"page_{page_num}", f"page_{page_num:02d}", f"page_{page_num:03d}"):
            return f
    return None


def draw_label_banner(draw: ImageDraw.ImageDraw, text: str, x: int, y: int, width: int, height: int,
                      bg_color: Tuple[int, int, int] = (30, 30, 30),
                      text_color: Tuple[int, int, int] = (255, 255, 255),
                      font: Optional[ImageFont.ImageFont] = None):
    """Draw a styled header banner with text over a page."""
    draw.rectangle([x, y, x + width, y + height], fill=bg_color)
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    text_x = x + (width - text_w) // 2
    text_y = y + (height - text_h) // 2
    draw.text((text_x, text_y), text, fill=text_color, font=font)


def concat_batch(
    input_dir: str,
    from_page: int,
    to_page: int,
    output_path: str,
    standalone_pages: Set[int],
    spread_offset: int = 1,
    max_width: Optional[int] = 2048,
    gutter_width: int = 16,
    row_gap: int = 24,
    banner_height: int = 40,
    bg_color: Tuple[int, int, int] = (20, 20, 20),
    gutter_line_color: Tuple[int, int, int] = (90, 90, 90),
):
    input_path = Path(input_dir)
    if not input_path.exists():
        print(f"Error: Input directory '{input_dir}' not found.")
        sys.exit(1)

    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    # 1. Group pages into rows
    # Each row is either:
    #   - ("standalone", page_num)
    #   - ("spread", (page_right, page_left))  # In Japanese RTL, page_right is read first!
    #   - ("single_spread", (page_num, side))  # When spread is missing partner
    rows = []
    p = from_page
    while p <= to_page:
        if p in standalone_pages:
            rows.append(("standalone", p))
            p += 1
            continue

        # Regular facing spread pairing
        p_next = p + 1
        if p_next <= to_page and (p_next not in standalone_pages):
            # In Japanese RTL:
            # p is the earlier page -> placed on the RIGHT
            # p_next is the later page -> placed on the LEFT
            rows.append(("spread", (p, p_next)))
            p += 2
        else:
            # Trailing single page in a spread
            rows.append(("single_spread", (p, "RIGHT")))
            p += 1

    print(f"Planning composite for pages {from_page} to {to_page}:")
    for idx, r in enumerate(rows, 1):
        if r[0] == "standalone":
            print(f"  Row {idx}: [ STANDALONE PAGE {r[1]} ]")
        elif r[0] == "spread":
            print(f"  Row {idx}: [ Page {r[1][1]} (Left) ] | Gutter | [ Page {r[1][0]} (Right) ] (RTL)")
        elif r[0] == "single_spread":
            print(f"  Row {idx}: [ Page {r[1][0]} ({r[1][1]}) ] (Unpaired)")

    # 2. Load images for each row and compute target dimensions
    try:
        font = ImageFont.load_default(size=18)
    except TypeError:
        font = ImageFont.load_default()

    rendered_rows = []
    for r_type, r_data in rows:
        if r_type == "standalone":
            p_num = r_data
            img_path = find_page_image(input_path, p_num)
            if not img_path:
                print(f"Error: Image for page {p_num} not found in '{input_dir}'.")
                sys.exit(1)
            img = Image.open(img_path).convert("RGB")
            rendered_rows.append(("standalone", p_num, img))

        elif r_type == "spread":
            p_right, p_left = r_data
            path_r = find_page_image(input_path, p_right)
            path_l = find_page_image(input_path, p_left)
            if not path_r or not path_l:
                print(f"Error: Missing image for page {p_right} or {p_left} in '{input_dir}'.")
                sys.exit(1)
            img_r = Image.open(path_r).convert("RGB")
            img_l = Image.open(path_l).convert("RGB")

            # Standardize height within the spread row
            target_h = max(img_r.height, img_l.height)
            if img_r.height != target_h:
                new_w = int(img_r.width * (target_h / img_r.height))
                img_r = img_r.resize((new_w, target_h), Image.Resampling.LANCZOS)
            if img_l.height != target_h:
                new_w = int(img_l.width * (target_h / img_l.height))
                img_l = img_l.resize((new_w, target_h), Image.Resampling.LANCZOS)

            rendered_rows.append(("spread", (p_right, p_left), (img_r, img_l)))

        elif r_type == "single_spread":
            p_num, side = r_data
            img_path = find_page_image(input_path, p_num)
            if not img_path:
                print(f"Error: Image for page {p_num} not found in '{input_dir}'.")
                sys.exit(1)
            img = Image.open(img_path).convert("RGB")
            rendered_rows.append(("single_spread", (p_num, side), img))

    # 3. Determine max row width to create uniform canvas
    max_row_width = 0
    row_heights = []
    for item in rendered_rows:
        r_type = item[0]
        if r_type == "standalone":
            _, _, img = item
            w = img.width
            h = img.height + banner_height
        elif r_type == "spread":
            _, _, (img_r, img_l) = item
            w = img_l.width + gutter_width + img_r.width
            h = max(img_r.height, img_l.height) + banner_height
        elif r_type == "single_spread":
            _, _, img = item
            # Allocate double width so single page sits cleanly in its half
            w = (img.width * 2) + gutter_width
            h = img.height + banner_height
        max_row_width = max(max_row_width, w)
        row_heights.append(h)

    total_canvas_height = sum(row_heights) + (len(rendered_rows) - 1) * row_gap

    # Create master canvas
    canvas = Image.new("RGB", (max_row_width, total_canvas_height), color=bg_color)
    draw = ImageDraw.Draw(canvas)

    # 4. Render rows onto canvas
    current_y = 0
    for idx, item in enumerate(rendered_rows):
        r_type = item[0]

        if r_type == "standalone":
            _, p_num, img = item
            # Center standalone page horizontally
            offset_x = (max_row_width - img.width) // 2
            # Draw header banner
            banner_text = f"--- [ STANDALONE PAGE {p_num:02d} ] ---"
            draw_label_banner(draw, banner_text, offset_x, current_y, img.width, banner_height,
                              bg_color=(45, 45, 55), text_color=(240, 240, 240), font=font)
            # Paste page image
            canvas.paste(img, (offset_x, current_y + banner_height))

        elif r_type == "spread":
            _, (p_right, p_left), (img_r, img_l) = item
            content_w = img_l.width + gutter_width + img_r.width
            offset_x = (max_row_width - content_w) // 2

            # In Japanese RTL:
            # Left page position: [offset_x]
            # Gutter position: [offset_x + img_l.width]
            # Right page position: [offset_x + img_l.width + gutter_width]
            x_l = offset_x
            x_r = offset_x + img_l.width + gutter_width

            # Draw Left Banner
            banner_l = f"PAGE {p_left:02d} [LEFT / 2nd]"
            draw_label_banner(draw, banner_l, x_l, current_y, img_l.width, banner_height,
                              bg_color=(35, 45, 60), text_color=(180, 220, 255), font=font)

            # Draw Right Banner
            banner_r = f"PAGE {p_right:02d} [RIGHT / 1st (Start)]"
            draw_label_banner(draw, banner_r, x_r, current_y, img_r.width, banner_height,
                              bg_color=(60, 40, 35), text_color=(255, 210, 180), font=font)

            # Paste images
            canvas.paste(img_l, (x_l, current_y + banner_height))
            canvas.paste(img_r, (x_r, current_y + banner_height))

            # Draw center gutter divider line
            gutter_center_x = x_l + img_l.width + (gutter_width // 2)
            draw.line([(gutter_center_x, current_y), (gutter_center_x, current_y + row_heights[idx])],
                      fill=gutter_line_color, width=2)

        elif r_type == "single_spread":
            _, (p_num, side), img = item
            half_w = (max_row_width - gutter_width) // 2
            if side == "RIGHT":
                x = max_row_width - img.width
                banner_text = f"PAGE {p_num:02d} [RIGHT / 1st]"
                draw_label_banner(draw, banner_text, x, current_y, img.width, banner_height,
                                  bg_color=(60, 40, 35), text_color=(255, 210, 180), font=font)
                canvas.paste(img, (x, current_y + banner_height))
            else:
                x = 0
                banner_text = f"PAGE {p_num:02d} [LEFT / 2nd]"
                draw_label_banner(draw, banner_text, x, current_y, img.width, banner_height,
                                  bg_color=(35, 45, 60), text_color=(180, 220, 255), font=font)
                canvas.paste(img, (x, current_y + banner_height))

        # Advance Y and draw row divider if not last row
        current_y += row_heights[idx]
        if idx < len(rendered_rows) - 1:
            draw.line([(0, current_y + row_gap // 2), (max_row_width, current_y + row_gap // 2)],
                      fill=(50, 50, 50), width=1)
            current_y += row_gap

    # 5. Optional downscale if exceeding max_width
    if max_width and canvas.width > max_width:
        ratio = max_width / canvas.width
        new_w = max_width
        new_h = int(canvas.height * ratio)
        print(f"Resizing composite from {canvas.width}x{canvas.height} to {new_w}x{new_h} (max_width={max_width})")
        canvas = canvas.resize((new_w, new_h), Image.Resampling.LANCZOS)

    # 6. Save image
    canvas.save(output_file, quality=95)
    print(f"\nSuccessfully generated batch composite: {output_file} ({canvas.width}x{canvas.height} px)")
    return output_file


def main():
    parser = argparse.ArgumentParser(description="Stitch manga pages into RTL centerfold composite with TTB stacking.")
    parser.add_argument("--input-dir", "-i", required=True, help="Directory containing extracted manga pages.")
    parser.add_argument("--from", "-f", dest="from_page", type=int, required=True, help="Starting page number (1-indexed).")
    parser.add_argument("--to", "-t", dest="to_page", type=int, required=True, help="Ending page number (1-indexed, inclusive).")
    parser.add_argument("--output", "-o", required=True, help="Output path for the composite image.")
    parser.add_argument("--standalone-pages", default="", help="Comma-separated list or ranges of standalone pages (e.g. '1,2').")
    parser.add_argument("--spread-offset", type=int, default=1, help="Parity offset for facing spreads (default: 1).")
    parser.add_argument("--max-width", type=int, default=2048, help="Max width constraint in pixels (default: 2048, 0 to disable).")
    parser.add_argument("--gutter", type=int, default=16, help="Gutter pixel width between facing pages (default: 16).")
    parser.add_argument("--row-gap", type=int, default=24, help="Gap between stacked rows in pixels (default: 24).")

    args = parser.parse_args()
    standalone = parse_page_list(args.standalone_pages)
    max_w = args.max_width if args.max_width > 0 else None

    concat_batch(
        input_dir=args.input_dir,
        from_page=args.from_page,
        to_page=args.to_page,
        output_path=args.output,
        standalone_pages=standalone,
        spread_offset=args.spread_offset,
        max_width=max_w,
        gutter_width=args.gutter,
        row_gap=args.row_gap,
    )


if __name__ == "__main__":
    main()
