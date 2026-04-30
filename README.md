# PDF Compress

智能压缩 PDF 文件：自动检测体积，压缩嵌入图片，为扫描页添加可搜索 OCR 文本层。

## 功能特性

- **阈值触发** — 默认仅当 PDF > 3MB 时执行压缩，避免不必要的处理
- **智能分类** — 自动识别 text / image / mixed 类型，text 类型直接跳过
- **图片压缩** — 逐页渲染重建方式：渲染 → JPEG 压缩 → 插入新 PDF
- **OCR 增强** — 对无文本页的扫描件自动添加隐形可搜索文字（RapidOCR）
- **无损回退** — 若压缩后体积未减小，自动保留原文件
- **三级质量** — low (72dpi) / medium (150dpi) / high (200dpi)

## 安装

```bash
pip install -r requirements.txt
```

依赖：PyMuPDF、Pillow、rich、rapidocr-onnxruntime

## 使用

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
python -m scripts batch ./pdfs/ --quality low --no-ocr
```

### 分析 PDF 结构

```bash
python -m scripts info doc.pdf
```

## 质量等级

| 等级 | DPI | JPEG 质量 | 体积缩减 | 适用场景 |
|------|-----|-----------|---------|---------|
| low | 72 | 60 | 最大 | 邮件发送、网页预览 |
| medium | 150 | 75 | 中等 | 日常存档 |
| high | 200 | 85 | 较小 | 打印用途，清晰度优先 |

## 输出命名

- `report.pdf` → `report-Compressed.pdf`

## 压缩流程

1. **大小检测** — 若 ≤ 3MB 且未使用 `--force`，直接跳过
2. **结构分析** — 逐页检测文本层、图片数量与体积
3. **类型判定** — text 类型跳过，image/mixed 类型执行图片优化
4. **图片优化** — 压缩嵌入图片（降采样 + JPEG 有损压缩）
5. **OCR 增强** — 对无文本页的扫描件添加隐形可搜索文字
6. **体积回退** — 若压缩后体积未减小，保留原文件

## 项目结构

```
├── SKILL.md
├── requirements.txt
└── scripts/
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

## License

MIT
