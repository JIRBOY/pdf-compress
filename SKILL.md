---
name: pdf-compress
description: 当 PDF 文件超过 3MB 时，自动进行图片压缩与 OCR 文本层优化，输出同名-Compressed.pdf。
type: workflow
---

# PDF 压缩优化技能

智能压缩 PDF 文件：自动检测体积，压缩嵌入图片，为扫描页添加可搜索 OCR 文本层。

## 何时触发

- 用户需要压缩 PDF 文件体积
- PDF 文件超过 3MB，需要减小体积
- 扫描件 PDF 需要添加可搜索的文本层
- 批量压缩目录下的多个 PDF

## 核心原则

1. **阈值触发** — 默认仅当 PDF > 3MB 时执行压缩，避免不必要的处理
2. **质量可控** — 三级质量预设（low / medium / high），按需选择
3. **OCR 增强** — 对无文本层的扫描页自动添加隐形文字，保持原貌的同时可搜索/复制
4. **无损回退** — 若压缩后体积未减小，自动保留原图；OCR 失败不影响图片压缩结果

## 项目结构

```
pdf-compress/
├── SKILL.md              # 本文件
├── requirements.txt      # Python 依赖
└── scripts/              # 核心代码
    ├── __init__.py
    ├── __main__.py       # python -m scripts
    ├── cli.py            # CLI 入口 (compress / batch / info)
    ├── compressor.py     # 核心压缩引擎
    ├── image_optimizer.py# 图片提取与压缩
    ├── ocr_layer.py      # OCR 文本层生成
    ├── detector.py       # PDF 结构分析
    ├── dependencies.py   # 依赖检查
    └── config.py         # 配置（阈值、质量预设）
```

## 依赖

**必需**
- `PyMuPDF` — PDF 解析、重建、文本层插入
- `Pillow` — 图片压缩与格式转换
- `rich` — CLI 输出美化

**OCR 必需（处理扫描件时）**
- `rapidocr-onnxruntime` — 中文/英文 OCR

安装命令：
```bash
pip install -r requirements.txt
```

## 使用方式

### 压缩单个 PDF

```bash
# 自动判断（>3MB 才压缩）
python -m scripts compress doc.pdf

# 强制压缩（忽略阈值）
python -m scripts compress doc.pdf --force

# 指定质量等级
python -m scripts compress doc.pdf --quality low

# 禁用 OCR（纯图片压缩）
python -m scripts compress doc.pdf --no-ocr
```

### 批量压缩

```bash
python -m scripts batch ./pdfs/
```

### 分析 PDF 结构

```bash
python -m scripts info doc.pdf
```

## 质量等级预设

| 等级 | DPI | JPEG 质量 | 体积缩减 | 适用场景 |
|------|-----|-----------|---------|---------|
| low | 72 | 60 | 最大 | 邮件发送、网页预览 |
| medium | 150 | 75 | 中等 | **默认推荐**，日常存档 |
| high | 200 | 85 | 较小 | 打印用途，清晰度优先 |

## 输出命名

- 单文件：`原文件名-Compressed.pdf`
- 示例：`report.pdf` → `report-Compressed.pdf`

## 压缩流程

1. **大小检测** — 若 ≤ 3MB 且未使用 `--force`，直接跳过
2. **结构分析** — 逐页检测文本层、图片数量与体积
3. **图片优化** — 压缩嵌入图片（降采样 + JPEG 有损压缩）
4. **OCR 增强** — 对无文本页的扫描件添加隐形可搜索文字
5. **重建输出** — 生成优化后的 PDF

## 常见问题

**Q: 压缩后文件反而变大了？**
A: 工具会自动检测，若压缩后体积未减小则回退原图，通常发生在本身已是高压缩的 PDF 上。

**Q: OCR 识别率低？**
A: 当前使用 RapidOCR ONNX 模型，对标准印刷体效果最佳。手写体或低质量扫描件识别率可能下降。

**Q: 可以调整 3MB 阈值吗？**
A: 修改 `scripts/config.py` 中的 `size_threshold` 值（单位：字节）。
