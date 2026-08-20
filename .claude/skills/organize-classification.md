---
name: organize-classification
description: 执行 AI 图片最终分类整理流程（从 Qwen JSON → 按目录归档）
---

# 最终分类整理 Skill

## 触发条件

用户要求：
- "执行最终分类整理"
- "运行 organize_final_classification"
- "整理已分类的图片"
- 或处于完整工作流中，上一步已完成 AI 分类（run_classifier.py）

## 前置检查

执行前，先确认前置步骤的输出目录是否存在且有数据：

```bash
# 第6步（run_classifier.py）的产物
ls output/qwen_classification/

# 第7步（copy_classified_safe.py）的产物
ls output/classified_photos/
```

- **不存在或为空** → 先执行前置流程：`python run.py classify`，然后 `python run.py archive`（会自动执行第7步）
- **存在且有数据** → 可以执行最终归档

## 执行步骤

### 1. 运行程序

在项目根目录下执行：

```bash
cd F:\03-others\03-704装修\01-装修记录\AI图片自动分类工具
python organize_final_classification.py
```

或直接使用统一入口：

```bash
python run.py archive
```

### 2. 查看结果

程序输出包含：
- JSON 总数 / 成功复制 / 目标已存在 / 找不到图片 / 错误数
- 各分类的统计计数
- 报告路径

### 3. 读取报告

```bash
cat output/qwen_classification/final_organization_report/final_organization_report.json
```

重点关注：
- `copied`: 成功整理的数量
- `not_found`: 找不到对应图片的文件（可能已删除或路径变更）
- `errors`: 处理出错的文件列表
- `categories`: 各分类的分布统计

### 4. 验证输出

```bash
ls output/01_设计意向/          # 设计意向分类
ls output/02_材料产品/          # 材料产品分类
ls output/03_施工现场/          # 施工现场分类
ls output/04_设计图纸/          # 设计图纸分类
ls output/05_文字说明/          # 文字说明分类
ls output/99_待确认/            # 待确认分类
```

### 5. 后续建议

- 如果 `not_found` 数量较多，检查 input 目录是否已被删除
- 如果有 `99_待确认` 类别的照片，建议手动检查后重新分类
- 如需继续，可运行 `python check_classification_files.py` 进行完整性检查

## 注意事项

1. **数据流向**：数据来源是 `output/qwen_classification/*.json` + `output/classified_photos/`，不会修改原始文件
2. **分类规则**：01_设计意向的二级空间只允许 ALLOWED_SPACES 中的值，超出部分进入"其他"
3. **重复处理**：已存在于目标目录的文件会跳过并计入"目标已存在"
4. **安全保证**：原 classified_photos 未修改，原始 input 未删除

## 依赖

仅使用 Python 标准库：`json`, `shutil`, `pathlib`, `collections`
无需额外 pip 安装
