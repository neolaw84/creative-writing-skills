#!/usr/bin/env python3
"""
extract_manga_pages.py - Manga & Storyboard Page Extractor

Extracts high-resolution manga pages and storyboard frames from PDF files,
automatically filtering out web browser headers, ad banners, and filler pages.
Generates indexed image assets and a structured manifest.json.

Usage:
    python extract_manga_pages.py --input "path/to/manga.pdf" --output "extracted_pages/"
"""

import os
import sys
import json
import argparse
from pathlib import Path

try:
    import fitz  # PyMuPDF
    from PIL import Image
    import io
except ImportError as e:
    print(f"Error: Missing required package ({e}). Ensure fitz (PyMuPDF) and Pillow are installed.")
    sys.exit(1)


def is_ad_or_banner(width: int, height: int) -> bool:
    """Identify common online web ad banner dimensions or extreme aspect ratios."""
    # Standard web ads: 300x250, 728x90, 160x600, etc.
    if width <= 400 and height <= 400:
        return True
    aspect = width / height if height > 0 else 0
    if aspect > 2.5 or aspect < 0.2:
        return True
    return False


def extract_pages(pdf_path: str, output_dir: str, min_width: int = 600, min_height: int = 800):
    pdf_path = Path(pdf_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if not pdf_path.exists():
        print(f"Error: PDF file '{pdf_path}' not found.")
        sys.exit(1)

    doc = fitz.open(pdf_path)
    total_pdf_pages = len(doc)
    print(f"Opened PDF: {pdf_path.name} ({total_pdf_pages} pages)")

    manifest = []
    extracted_idx = 1

    for page_num in range(total_pdf_pages):
        page = doc[page_num]
        image_list = page.get_images(full=True)

        # Filter out web headers/footers if on first/last page with minimal story content
        page_rect = page.rect
        extracted_from_page = 0

        for img_info in image_list:
            xref = img_info[0]
            base_img = doc.extract_image(xref)
            img_bytes = base_img["image"]
            img_ext = base_img["ext"]
            width = base_img["width"]
            height = base_img["height"]

            # Filter out advertisements or UI banners
            if is_ad_or_banner(width, height):
                print(f"  [Skip Ad/Banner] PDF Page {page_num + 1}: {width}x{height} ({img_ext})")
                continue

            if width < min_width or height < min_height:
                print(f"  [Skip Thumbnail/Icon] PDF Page {page_num + 1}: {width}x{height}")
                continue

            # Save full manga page
            out_filename = f"page_{extracted_idx:02d}.png"
            out_filepath = output_dir / out_filename

            # Convert to PNG for uniform lossless handling
            image = Image.open(io.BytesIO(img_bytes))
            image.save(out_filepath, format="PNG")

            manifest_entry = {
                "manga_page_number": extracted_idx,
                "source_pdf_page": page_num + 1,
                "file_name": out_filename,
                "file_path": str(out_filepath),
                "width": width,
                "height": height,
                "aspect_ratio": round(width / height, 3)
            }
            manifest.append(manifest_entry)
            print(f"  [Extracted Page {extracted_idx:02d}] From PDF Page {page_num + 1}: {width}x{height} -> {out_filename}")
            extracted_idx += 1
            extracted_from_page += 1

        # Fallback: Render vector/hybrid page to pixmap if no raw image extracted
        if extracted_from_page == 0 and page_rect.width > 200:
            pix = page.get_pixmap(dpi=200)
            if pix.width >= min_width and pix.height >= min_height and not is_ad_or_banner(pix.width, pix.height):
                out_filename = f"page_{extracted_idx:02d}.png"
                out_filepath = output_dir / out_filename
                pix.save(out_filepath)
                manifest.append({
                    "manga_page_number": extracted_idx,
                    "source_pdf_page": page_num + 1,
                    "file_name": out_filename,
                    "file_path": str(out_filepath),
                    "width": pix.width,
                    "height": pix.height,
                    "aspect_ratio": round(pix.width / pix.height, 3)
                })
                print(f"  [Rendered Page {extracted_idx:02d}] From PDF Page {page_num + 1}: {pix.width}x{pix.height} -> {out_filename}")
                extracted_idx += 1

    manifest_path = output_dir / "manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(f"\nExtraction complete. {len(manifest)} pages extracted to '{output_dir}'.")
    print(f"Manifest written to '{manifest_path}'.")


def main():
    parser = argparse.ArgumentParser(description="Extract manga & storyboard pages from PDF.")
    parser.add_argument("--input", "-i", required=True, help="Path to input PDF file.")
    parser.add_argument("--output", "-o", default="extracted_pages", help="Output directory path.")
    parser.add_argument("--min-width", type=int, default=600, help="Minimum width for story pages.")
    parser.add_argument("--min-height", type=int, default=800, help="Minimum height for story pages.")
    args = parser.parse_args()

    extract_pages(args.input, args.output, args.min_width, args.min_height)


if __name__ == "__main__":
    main()
