"""CLI 入口 — compress / batch / info。

命令
----
- compress : 压缩单个 PDF（自动判断 >3MB）
- batch    : 批量压缩目录下的全部 PDF
- info     : 分析 PDF 结构（不执行压缩）

全局参数
--------
--quality          压缩质量: low / medium / high
--force            强制压缩（忽略 3MB 限制）
--no-ocr           禁用 OCR 文本层
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Windows 控制台 UTF-8 编码
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

from rich.console import Console

from .compressor import batch_compress, compress_pdf, human_size
from .config import Config
from .dependencies import check_ocr, check_required
from .detector import profile_pdf

console = Console()


def main():
    # 共享参数
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument(
        "--quality",
        choices=["low", "medium", "high"],
        default="medium",
        help="压缩质量: low=高压缩, medium=平衡, high=高质量 (默认: medium)",
    )
    shared.add_argument(
        "--force",
        action="store_true",
        help="强制压缩，忽略 3MB 阈值",
    )
    shared.add_argument(
        "--no-ocr",
        action="store_true",
        help="禁用 OCR 文本层",
    )

    parser = argparse.ArgumentParser(
        prog="pdf-compress",
        description="PDF 压缩优化 — 图片压缩 + OCR 文本层",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # compress
    p_compress = sub.add_parser("compress", parents=[shared], help="压缩单个 PDF")
    p_compress.add_argument("pdf", help="PDF 文件路径")

    # batch
    p_batch = sub.add_parser("batch", parents=[shared], help="批量压缩目录下的全部 PDF")
    p_batch.add_argument("dir", help="包含 PDF 的目录")

    # info
    p_info = sub.add_parser("info", help="分析 PDF 结构")
    p_info.add_argument("pdf", help="PDF 文件路径")

    args = parser.parse_args()

    config = Config()

    # 依赖检查
    if not check_required():
        sys.exit(1)

    if args.command == "compress":
        compress_pdf(
            Path(args.pdf),
            config,
            quality=args.quality,
            force=args.force,
            enable_ocr=not args.no_ocr,
        )
    elif args.command == "batch":
        batch_compress(
            Path(args.dir),
            config,
            quality=args.quality,
            force=args.force,
            enable_ocr=not args.no_ocr,
        )
    elif args.command == "info":
        cmd_info(args)


def cmd_info(args):
    """分析 PDF 结构。"""
    pdf_path = Path(args.pdf)
    if not pdf_path.exists():
        console.print(f"[red]文件不存在: {pdf_path}[/red]")
        sys.exit(1)

    profile = profile_pdf(pdf_path)
    console.print(f"文件: {pdf_path.name}")
    console.print(f"大小: {human_size(profile.file_size)}")
    console.print(f"页数: {profile.total_pages}")
    console.print(f"类型判定: {profile.verdict}")
    console.print(f"  文本页: {profile.text_pages}")
    console.print(f"  扫描页: {profile.image_pages}")
    console.print(f"图片体积: {human_size(profile.total_image_bytes)}")

    if profile.file_size > Config().size_threshold:
        console.print("[yellow]建议: 文件超过 3MB，可执行压缩[/yellow]")
    else:
        console.print("[green]文件未超过 3MB 阈值[/green]")


if __name__ == "__main__":
    main()
