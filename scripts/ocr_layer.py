"""OCR 文本层生成 — 为扫描页添加可搜索文字。"""

from __future__ import annotations

import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

import fitz


def add_ocr_layer(
    src_path: Path,
    dst_path: Path,
    page_indices: list[int] | None = None,
    ocr_dpi: int = 200,
    progress=None,
) -> None:
    """为指定页面添加 OCR 文本层。"""
    from rapidocr_onnxruntime import RapidOCR

    ocr = RapidOCR()
    doc = fitz.open(src_path)

    pages_to_process = page_indices if page_indices is not None else list(range(doc.page_count))

    for idx in pages_to_process:
        if progress:
            progress(idx + 1, len(pages_to_process))

        page = doc.load_page(idx)
        # 如果页面已有较多文本则跳过
        if len(page.get_text().strip()) > 50:
            continue

        # 渲染页面为图片（200 DPI），记录缩放比例
        ocr_dpi = 200
        pix = page.get_pixmap(dpi=ocr_dpi)
        img_bytes = pix.tobytes("png")
        # 像素坐标 → PDF 点坐标的缩放比例
        scale_x = page.rect.width / pix.width
        scale_y = page.rect.height / pix.height

        # OCR 识别
        result, _ = ocr(img_bytes)
        if not result or len(result) == 0:
            continue

        # 插入隐形文本
        for line in result:
            if len(line) < 2:
                continue
            # rapidocr 返回格式: [bbox, text, conf]
            bbox = line[0]
            text = line[1]
            if not text or not bbox:
                continue

            # bbox 为 [[x1,y1],[x2,y1],[x2,y2],[x1,y2]] 或 [x1,y1,x2,y2]
            if isinstance(bbox[0], (list, tuple)):
                x0, y0 = bbox[0]
                x1, y1 = bbox[2]
            else:
                x0, y0, x1, y1 = bbox[0], bbox[1], bbox[2], bbox[3]

            # 像素坐标 → PDF 点坐标
            x0 *= scale_x
            y0 *= scale_y
            x1 *= scale_x
            y1 *= scale_y

            rect = fitz.Rect(x0, y0, x1, y1)
            # 根据行高计算字号
            line_height = y1 - y0
            fontsize = max(min(line_height * 0.8, 12), 4)

            # 使用 insert_text 在文本框左上角插入
            page.insert_text(
                rect.tl,
                text,
                fontsize=fontsize,
                color=(0, 0, 0),
                render_mode=3,  # 隐形模式
            )

    doc.save(dst_path, garbage=4, deflate=True)
    doc.close()
