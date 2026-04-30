"""PDF 结构分析 — 页数、图片密度、文本层检测。"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

import fitz


@dataclass
class PageProfile:
    """单页分析结果。"""

    index: int
    has_text: bool
    image_count: int
    image_total_bytes: int


@dataclass
class PDFProfile:
    """整份 PDF 分析结果。"""

    path: Path
    total_pages: int
    file_size: int
    pages: list[PageProfile] = field(default_factory=list)

    @property
    def text_pages(self) -> int:
        return sum(1 for p in self.pages if p.has_text)

    @property
    def image_pages(self) -> int:
        return sum(1 for p in self.pages if not p.has_text)

    @property
    def total_image_bytes(self) -> int:
        return sum(p.image_total_bytes for p in self.pages)

    @property
    def verdict(self) -> str:
        """判定类型: text / image / mixed"""
        if self.total_pages == 0:
            return "text"
        text_ratio = self.text_pages / self.total_pages
        if text_ratio >= 0.85:
            return "text"
        if text_ratio <= 0.15:
            return "image"
        return "mixed"


def profile_pdf(path: Path) -> PDFProfile:
    """分析 PDF 结构。"""
    doc = fitz.open(path)
    profile = PDFProfile(
        path=path,
        total_pages=doc.page_count,
        file_size=path.stat().st_size,
    )
    for i in range(doc.page_count):
        page = doc.load_page(i)
        text = page.get_text().strip()
        has_text = len(text) > 10
        image_list = page.get_images(full=True)
        image_total = 0
        for img_index, img in enumerate(image_list, start=1):
            xref = img[0]
            base_image = doc.extract_image(xref)
            if base_image:
                image_total += len(base_image["image"])
        profile.pages.append(
            PageProfile(
                index=i,
                has_text=has_text,
                image_count=len(image_list),
                image_total_bytes=image_total,
            )
        )
    doc.close()
    return profile
