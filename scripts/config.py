"""全局配置。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class Config:
    """压缩配置。"""

    # 阈值（字节）— 3MB
    size_threshold: int = 3 * 1024 * 1024

    # 质量等级预设: (dpi, jpeg_quality)
    quality_presets: dict[str, tuple[int, int]] = None

    # 输出后缀
    output_suffix: str = "-Compressed"

    def __post_init__(self):
        if self.quality_presets is None:
            self.quality_presets = {
                "low": (72, 60),
                "medium": (150, 75),
                "high": (200, 85),
            }
