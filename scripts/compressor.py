"""核心压缩引擎 — 大小检查 → 结构分析 → 图片优化 → OCR → 重建。"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

import fitz
from rich.console import Console
from rich.panel import Panel

from .config import Config
from .detector import profile_pdf
from .image_optimizer import optimize_pdf_images
from .ocr_layer import add_ocr_layer

console = Console()


def human_size(size: int) -> str:
    """人性化显示文件大小。"""
    if size == 0:
        return "0 B"
    for unit in ("B", "KB", "MB", "GB"):
        if abs(size) < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def compress_pdf(
    src_path: Path,
    config: Config,
    quality: str = "medium",
    force: bool = False,
    enable_ocr: bool = True,
) -> Path | None:
    """压缩单份 PDF，返回输出路径或 None。"""
    src_path = Path(src_path)
    if not src_path.exists():
        console.print(f"[red]文件不存在: {src_path}[/red]")
        return None

    file_size = src_path.stat().st_size
    console.print(
        Panel(
            f"文件: {src_path.name}\n大小: {human_size(file_size)}",
            title="PDF 压缩",
            border_style="blue",
        )
    )

    # 1. 大小检查
    if file_size <= config.size_threshold and not force:
        console.print(
            f"[yellow]文件 {human_size(file_size)} 未超过阈值 "
            f"{human_size(config.size_threshold)}，跳过压缩。[/yellow]"
        )
        console.print("如需强制压缩，请使用 --force")
        return None

    # 2. 结构分析
    console.print("\n[dim]步骤 1/3: 分析 PDF 结构 ...[/dim]")
    profile = profile_pdf(src_path)
    console.print(f"  页数: {profile.total_pages}")
    console.print(f"  文本页: {profile.text_pages}, 扫描页: {profile.image_pages}")
    console.print(f"  判定: {profile.verdict}")
    console.print(f"  图片体积: {human_size(profile.total_image_bytes)}")

    # 3. 根据 PDF 类型选择压缩策略
    dpi, jpeg_quality = config.quality_presets.get(quality, config.quality_presets["medium"])
    temp_path = src_path.parent / f"{src_path.stem}-temp{src_path.suffix}"
    orig = file_size

    if profile.verdict == "text":
        # text 类型：不压缩，直接跳过
        console.print("[dim]步骤 2/3: 文本型 PDF，无需图片压缩，跳过[/dim]")
        shutil.copy2(src_path, temp_path)
        after_img = orig
    else:
        # image/mixed 类型：逐页渲染重建
        console.print(f"\n[dim]步骤 2/3: 图片优化 (DPI={dpi}, 质量={jpeg_quality}) ...[/dim]")
        try:
            orig, after_img = optimize_pdf_images(
                src_path,
                temp_path,
                dpi=dpi,
                jpeg_quality=jpeg_quality,
                progress=lambda i, t: console.print(
                    f"  [dim]处理第 {i}/{t} 页 ...[/dim]", end="\r"
                ),
            )
            console.print("")  # 结束 \r 行
            console.print(f"  图片优化后: {human_size(after_img)} (原 {human_size(orig)})")
        except Exception as e:
            console.print(f"[red]图片优化失败: {e}[/red]")
            shutil.copy2(src_path, temp_path)
            after_img = orig

    # 4. OCR 文本层
    output_path = src_path.parent / f"{src_path.stem}{config.output_suffix}{src_path.suffix}"

    if enable_ocr and profile.verdict in ("image", "mixed"):
        console.print("\n[dim]步骤 3/3: OCR 文本层 ...[/dim]")
        try:
            # 确定需要 OCR 的页面
            ocr_pages = [
                p.index for p in profile.pages if not p.has_text
            ]
            # OCR DPI 和质量联动
            ocr_dpi = 200 if quality in ("medium", "high") else 150
            add_ocr_layer(
                temp_path,
                output_path,
                page_indices=ocr_pages,
                ocr_dpi=ocr_dpi,
                progress=lambda i, t: console.print(
                    f"  [dim]OCR 第 {i}/{t} 页 ...[/dim]", end="\r"
                ),
            )
            console.print("")  # 结束 \r 行
        except Exception as e:
            console.print(f"[yellow]OCR 失败，跳过文本层: {e}[/yellow]")
            shutil.move(str(temp_path), str(output_path))
    else:
        shutil.move(str(temp_path), str(output_path))

    # 清理临时文件
    if temp_path.exists():
        temp_path.unlink()

    final_size = output_path.stat().st_size

    # 若实际进行了压缩且体积未减小，回退原文件
    if final_size >= file_size and profile.verdict != "text":
        console.print("[yellow]压缩后体积未减小，保留原文件[/yellow]")
        if output_path.exists():
            output_path.unlink()
        shutil.copy2(src_path, output_path)
        final_size = output_path.stat().st_size
        ratio = 0.0
    elif profile.verdict == "text":
        console.print("[yellow]文本型 PDF，无需压缩[/yellow]")
        if output_path.exists():
            output_path.unlink()
        return None
    else:
        ratio = (1 - final_size / file_size) * 100

    console.print(f"\n[green]已保存: {output_path}[/green]")
    console.print(f"  原大小: {human_size(file_size)}")
    console.print(f"  压缩后: {human_size(final_size)}")
    console.print(f"  压缩率: {ratio:.1f}%")

    return output_path


def batch_compress(
    src_dir: Path,
    config: Config,
    quality: str = "medium",
    force: bool = False,
    enable_ocr: bool = True,
) -> list[Path]:
    """批量压缩目录下的 PDF。"""
    src_dir = Path(src_dir)
    if not src_dir.exists():
        console.print(f"[red]目录不存在: {src_dir}[/red]")
        return []

    pdfs = sorted(src_dir.glob("*.pdf"))
    if not pdfs:
        console.print("[yellow]该目录下未找到 .pdf 文件[/yellow]")
        return []

    console.print(f"发现 {len(pdfs)} 个 PDF，开始批量压缩 ...")
    results: list[Path] = []
    for pdf in pdfs:
        console.print(f"\n[dim]--- {pdf.name} ---[/dim]")
        try:
            out = compress_pdf(
                pdf, config, quality=quality, force=force, enable_ocr=enable_ocr,
            )
            if out:
                results.append(out)
        except Exception as e:
            console.print(f"[red]失败: {pdf.name} — {e}[/red]")

    console.print(f"\n[green]批量完成: {len(results)}/{len(pdfs)} 个成功[/green]")
    return results
