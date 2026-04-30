"""图片提取、压缩与重建。

通过逐页渲染为压缩图片来重建 PDF，确保图片压缩效果可靠。
"""

from __future__ import annotations

import io
import os
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

import fitz
from PIL import Image


def optimize_pdf_images(
    src_path: Path,
    dst_path: Path,
    dpi: int = 150,
    jpeg_quality: int = 75,
    progress=None,
) -> tuple[int, int]:
    """压缩 PDF 中的图片，返回 (原始大小, 输出大小)。

    将每页渲染为图片后进行 JPEG 压缩，以重建方式写入新 PDF。
    """
    original_size = src_path.stat().st_size
    tmp_path = dst_path.with_suffix(".tmp.pdf")

    doc = fitz.open(src_path)
    doc_out = fitz.open()

    for page_index in range(doc.page_count):
        if progress:
            progress(page_index + 1, doc.page_count)

        page = doc.load_page(page_index)

        # 渲染页面为图片
        pix = page.get_pixmap(dpi=dpi, alpha=False)

        # 使用 Pillow 进行 JPEG 压缩
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=jpeg_quality, optimize=True)
        jpeg_bytes = buf.getvalue()

        # 创建新页面并插入压缩后的图片
        new_page = doc_out.new_page(
            width=page.rect.width,
            height=page.rect.height,
        )
        new_page.insert_image(new_page.rect, stream=jpeg_bytes)

    doc.close()
    doc_out.save(tmp_path, garbage=4, deflate=True)
    doc_out.close()

    # 移动到最终路径
    if dst_path.exists():
        dst_path.unlink()
    os.replace(tmp_path, dst_path)

    output_size = dst_path.stat().st_size
    return original_size, output_size
