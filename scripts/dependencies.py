"""依赖检查。"""

from __future__ import annotations

import importlib.util
import sys


def _has(module: str) -> bool:
    return importlib.util.find_spec(module) is not None


def check_required() -> bool:
    """检查核心依赖。"""
    missing = []
    for name, pkg in [("fitz", "PyMuPDF"), ("PIL", "Pillow"), ("rich", "rich")]:
        if not _has(name):
            missing.append(pkg)
    if missing:
        print(f"[缺失依赖] {', '.join(missing)}")
        print(f"请运行: pip install {' '.join(missing)}")
        return False
    return True


def check_ocr() -> bool:
    """检查 OCR 依赖。"""
    if not _has("rapidocr_onnxruntime"):
        print("[缺失依赖] rapidocr-onnxruntime — 处理扫描件时需要")
        print("请运行: pip install rapidocr-onnxruntime")
        return False
    return True
