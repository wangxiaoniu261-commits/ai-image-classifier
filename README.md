# AI图片自动分类工具

一键完成 **装修图片去重 → AI智能分类 → 自动归档**，适用于装修公司、设计师、项目管理等场景。

---

## 功能概述

| 阶段 | 功能 | 说明 |
|------|------|------|
| **第一步：文件去重** | SHA256 完全重复检测 | 字节级完全相同的文件 |
| **第二步：视觉查重** | pHash 感知哈希相似度检测 | 找出视觉相似的图片（截图、连拍、微调等） |
| **第三步：人工复核** | 浏览器可视化工具 | 对比相似图片，决定保留/删除 |
| **第四步：AI分类** | 调用通义千问 VL 大模型 | 自动识别图片内容并分类 |
| **第五步：归档整理** | 按分类目录自动整理 | 安全复制，原始文件不动 |

---

## 目录结构

```
AI图片自动分类工具/
│
├── config.json                  # 全局配置文件（阈值、分类规则等）
├── requirements.txt             # Python 依赖
├── README.md                    # 本文件
│
├── rules/
│   └── categories.json          # 分类规则定义
│
├── classifier/
│   ├── __init__.py
│   └── classifier.py            # 规则分类器
│
├── input/                       # 【用户放入待处理图片】
│
├── output/                      # 【处理结果输出目录】
│   ├── dedup/                   #   去重结果
│   ├── qwen_classification/     #   AI 分类 JSON
│   └── classified_photos/       #   最终分类照片
│
├── archive/                     # 归档目录
│
│── ── 去重阶段脚本 ──────────
├── dedup_images.py              # 第1步：SHA256 完全重复检测
├── dedup_phash.py               # 第2步：pHash 视觉相似度检测
├── analyze_phash_groups.py      # 第3步：相似图片分组（Union-Find）
├── review_phash.py              # 第4步：启动浏览器人工复核工具
├── auto_confirm_phash.py        # 第5步：自动确认高度相似图片
├── finalize_dedup.py            # 第6步：生成最终去重清单
│
│── ── AI分类阶段脚本 ──────────
├── run_classifier.py            # 调用 Qwen VL 模型分析图片
│
│── ── 归档阶段脚本 ──────────
├── copy_classified_safe.py      # 安全复制分类照片（SHA256校验）
├── organize_final_classification.py     # 最终分类整理
├── check_classification_files.py # 分类结果完整性检查
├── archive_images.py            # 图片归档
│
└── duplicate_checker.py         # 备用：一键去重工具（旧版）
```

---

## 安装步骤

### 1. 环境要求

- Python 3.10 或更高版本
- Windows / macOS / Linux

### 2. 安装依赖

```bash
# 进入项目目录
cd AI图片自动分类工具

# 创建虚拟环境（推荐）
python -m venv venv

# 激活虚拟环境
# Windows：
venv\Scripts\activate
# macOS/Linux：
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 3. 配置 AI 模型密钥

AI 分类功能需要阿里云通义千问 API 密钥：

1. 注册 [阿里云](https://www.aliyun.com/) 并开通 [模型服务灵积](https://dashscope.aliyun.com/)
2. 获取 API Key
3. 设置环境变量：

```bash
# Windows (CMD)
set DASHSCOPE_API_KEY=sk-xxxxxxxxxxxxxxxx

# Windows (PowerShell)
$env:DASHSCOPE_API_KEY="sk-xxxxxxxxxxxxxxxx"

# macOS/Linux
export DASHSCOPE_API_KEY="sk-xxxxxxxxxxxxxxxx"
```

---

## 使用流程

### 完整流程（5步）

```
准备图片 → 去重 → AI分类 → 归档 → 完成
```

#### 第0步：准备图片

将所有待分类图片放入 `input/` 文件夹：

```
input/
├── 客厅设计1.jpg
├── 厨房效果图.png
├── 施工图.jpg
└── ...
```

#### 第1步：SHA256 完全重复检测

```bash
python dedup_images.py
```

**功能：** 扫描 `input/` 目录，计算每张图片的 SHA256 哈希值，找出完全相同的文件。

**输出：**
- `output/dedup/unique_images.json` — 唯一图片清单
- `output/dedup/duplicate_images.json` — 完全重复清单
- `output/dedup/dedup_summary.json` — 统计汇总

> 本步骤不删除、不移动任何文件。

#### 第2步：pHash 视觉相似度检测

```bash
python dedup_phash.py
```

**功能：** 对唯一图片计算感知哈希（pHash），两两比较找出视觉相似的图片。

**相似度阈值：**
| pHash 距离 | 含义 |
|------------|------|
| 0 ~ 5 | 高度相似（自动确认） |
| 6 ~ 10 | 可能相似（人工复核） |
| > 10 | 通常不是同一张 |

**输出：**
- `output/dedup/perceptual_duplicates.json` — 高度相似对
- `output/dedup/perceptual_review.json` — 需人工复核对
- `output/dedup/image_phash.json` — 所有图片 pHash 数据

#### 第3步：相似图片分组分析

```bash
python analyze_phash_groups.py
```

**功能：** 使用 Union-Find 算法，将 A↔B、B↔C 自动合并为一个相似组 {A, B, C}。

**输出：**
- `output/dedup/perceptual_groups.json` — 相似图片组
- `output/dedup/perceptual_groups_summary.json` — 分组统计

#### 第4步：人工复核（可选）

```bash
python review_phash.py
```

**功能：** 启动本地 Web 服务器，在浏览器中可视化对比相似图片。

打开浏览器后：
- 对每张图片点击 **"✓ 保留"** 或 **"✕ 重复"**
- 全部决定后点击 **"✓ 确认本组"**
- 决定自动保存在浏览器 localStorage 中

按 `Ctrl+C` 停止服务器。

如果不需要人工复核，可以直接跳到第5步。

#### 第5步：自动确认 + 生成最终去重清单

```bash
python auto_confirm_phash.py
python finalize_dedup.py
```

**功能：**
- 自动确认纯高度相似组（保留文件名排序第一张）
- 合并 SHA256 + pHash 结果，生成最终唯一图片清单

**输出：**
- `output/dedup/final_unique_images.json` — 最终唯一图片（进入AI分类）
- `output/dedup/final_duplicate_images.json` — 最终重复图片
- `output/dedup/final_dedup_summary.json` — 去重汇总

#### 第6步：AI 智能分类

```bash
python run_classifier.py
```

**功能：** 调用通义千问 VL 多模态大模型，分析每张唯一图片的内容。

**分类体系：**

| 一级分类 | 说明 | 二级分类（仅设计意向） |
|----------|------|----------------------|
| 01_设计意向 | 室内设计案例、效果图 | 客厅/卧室/厨房/卫生间/餐厅/玄关/阳台/书房/户外/其他 |
| 02_材料产品 | 建材、家具、家电单品 | — |
| 03_施工现场 | 施工过程照片 | — |
| 04_设计图纸 | 平面图、立面图、CAD | — |
| 05_文字说明 | 文章截图、知识分享 | — |
| 99_待确认 | 无法自动分类 | — |

**输出：**
- `output/qwen_classification/*.json` — 每张图片一个分类 JSON

#### 第7步：归档整理

```bash
# 安全复制（带SHA256校验）
python copy_classified_safe.py

# 最终分类整理
python organize_final_classification.py

# 检查完整性
python check_classification_files.py
```

**输出：**
- `output/classified_photos/01_设计意向/客厅/` — 按分类整理的图片
- 分类报告 JSON

---

## 一键运行（推荐）

如果只想快速走完全流程：

```bash
# Windows
run_all.bat

# macOS / Linux
bash run_all.sh
```

或只运行去重流程：

```bash
# Windows
run_dedup.bat

# macOS / Linux
bash run_dedup.sh
```

---

## 配置说明

### config.json

全局配置文件，可以调整：

```jsonc
{
  "dedup": {
    // pHash 高度相似阈值（<=此值自动确认）
    "phash_high_similarity_threshold": 5,
    // pHash 人工复核阈值（<=此值需人工判断）
    "phash_review_threshold": 10,
    // 是否把"人工复核"关系也加入分组
    "include_review_in_groups": true
  },

  "classification": {
    "model": "qwen-vl-plus",
    "categories": {
      "01_设计意向": ["客厅", "卧室", ...]
    }
  },

  "review_server": {
    "host": "127.0.0.1",
    "port": 8765
  }
}
```

### rules/categories.json

分类规则定义文件。可以自定义一级分类和二级空间分类。

---

## 安全保证

本工具遵循以下安全原则：

1. **原始文件永远不被删除** — 所有操作都是"复制"而非"移动"
2. **SHA256 校验** — 复制时验证文件完整性
3. **不覆盖已有文件** — 重名时自动添加后缀
4. **详细日志** — 每一步都生成 JSON 报告

---

## 自定义分类

如果需要修改分类体系：

1. 编辑 `rules/categories.json` 添加/修改分类
2. 编辑 `classifier/classifier.py` 修改分类规则
3. 编辑 `organize_final_classification.py` 中的 `ALLOWED_SPACES` 集合

---

## 故障排查

| 问题 | 解决方案 |
|------|---------|
| `ModuleNotFoundError` | 执行 `pip install -r requirements.txt` |
| `DASHSCOPE_API_KEY` 未设置 | 参考"安装步骤 → 配置AI模型密钥" |
| pHash 检测太慢 | 图片数量多时正常，请耐心等待 |
| 人工复核页面图片不显示 | 确保从项目根目录启动 `review_phash.py` |
| JSON 中出现乱码 | 程序已内置乱码修复映射，无需手动处理 |

---

## 技术栈

| 组件 | 说明 |
|------|------|
| Python 3.10+ | 运行环境 |
| Pillow | 图片读取与处理 |
| ImageHash | 感知哈希算法（pHash） |
| DashScope SDK | 阿里云通义千问 VL API |
| Union-Find 算法 | 相似图片分组 |
| 内置 HTTP Server | 人工复核 Web 界面 |

---

## 许可

本项目仅供个人学习和内部使用。
