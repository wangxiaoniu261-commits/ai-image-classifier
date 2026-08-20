# AI 图片自动分类工具 - 项目指南

## 工作流

```
准备图片 → 去重 → AI 分类 → 归档整理 → 完成
```

## 可用技能

| 技能 | 触发方式 | 说明 |
|------|----------|------|
| `organize-classification` | `/organize-classification` | 执行最终分类整理 |

## 核心命令

```bash
# 交互式菜单
python run.py

# 只运行去重流程
python run.py dedup

# 只运行 AI 分类
python run.py classify

# 只运行归档整理
python run.py archive

# 运行完整流程
python run.py all

# 启动人工复核工具
python run.py review

# 检查分类完整性
python run.py check
```

## 依赖

```txt
Pillow>=12.3.0        # 图片处理
ImageHash>=4.3.2      # pHash 视觉查重
dashscope>=1.27.0     # 阿里云通义千问 VL API
```

## 目录结构

```
AI 图片自动分类工具/
├── input/                        # 放入待处理图片
├── output/                       # 处理结果输出
│   ├── dedup/                    # 去重结果
│   ├── qwen_classification/      # AI 分类 JSON
│   ├── 01_设计意向/              # 设计意向分类结果
│   ├── 02_材料产品/              # 材料产品分类结果
│   └── ...
├── run.py                        # 统一入口
├── config.json                   # 配置文件
└── requirements.txt              # Python 依赖
```

## 配置密钥

AI 分类需要阿里云通义千问 API 密钥：

```bash
# Windows PowerShell
$env:DASHSCOPE_API_KEY="sk-xxxxxxxx"

# Windows CMD
set DASHSCOPE_API_KEY=sk-xxxxxxxx
```
