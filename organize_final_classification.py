import json
import shutil
from pathlib import Path
from collections import Counter

# ============================================================
# 路径
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

JSON_DIR = BASE_DIR / "output" / "qwen_classification"
SOURCE_DIR = BASE_DIR / "output" / "classified_photos"
OUTPUT_DIR = BASE_DIR / "output"

IMAGE_EXTS = {
    ".jpg", ".jpeg", ".png",
    ".JPG", ".JPEG", ".PNG"
}

# ============================================================
# 01_设计意向：只允许这 9 个空间 + 其他
# ============================================================

ALLOWED_SPACES = {
    "客厅",
    "厨房",
    "卧室",
    "卫生间",
    "玄关",
    "书房",
    "阳台",
    "庭院",
    "室外",
}

# 原 JSON 中可能出现的乱码
SUBCATEGORY_MAP = {
    "瀹㈠巺": "客厅",
    "鍘ㄦ埧": "厨房",
    "鍗у": "卧室",
    "鐜勫叧": "玄关",
    "椁愬巺": "餐厅",
    "鍗敓闂": "卫生间",
    "涔﹁埞": "书房",
    "闃冲彴": "阳台",
    "搴櫌": "庭院",
    "瀹ゅ": "室外",
}


def clean_subcategory(value):
    if not value:
        return ""

    value = str(value).strip()

    return SUBCATEGORY_MAP.get(value, value)


# ============================================================
# 查找 classified_photos 中的图片
# ============================================================

def build_image_index():

    print("正在扫描 classified_photos...")

    index = {}

    for path in SOURCE_DIR.rglob("*"):

        if not path.is_file():
            continue

        if path.suffix not in IMAGE_EXTS:
            continue

        index.setdefault(
            path.name.lower(),
            []
        ).append(path)

    count = sum(len(v) for v in index.values())

    print(f"classified_photos 图片数量：{count}")
    print()

    return index


# ============================================================
# 主程序
# ============================================================

def main():

    print("=" * 70)
    print("最终分类整理程序")
    print("数据来源：原有 Qwen JSON")
    print("不重新调用模型")
    print("=" * 70)
    print()

    # --------------------------------------------------------
    # JSON
    # --------------------------------------------------------

    json_files = sorted(
        JSON_DIR.glob("*.json")
    )

    json_files = [
        p for p in json_files
        if p.name.lower()
        != "classification_summary.json"
    ]

    print(f"分类 JSON：{len(json_files)}")

    # --------------------------------------------------------
    # 图片索引
    # --------------------------------------------------------

    image_index = build_image_index()

    # --------------------------------------------------------
    # 统计
    # --------------------------------------------------------

    copied = 0
    already_exists = 0
    not_found = 0
    conflicts = 0
    errors = 0

    category_count = Counter()

    not_found_list = []
    conflict_list = []
    error_list = []

    # ========================================================
    # 处理
    # ========================================================

    for i, json_path in enumerate(
        json_files,
        1
    ):

        try:

            with open(
                json_path,
                "r",
                encoding="utf-8"
            ) as f:

                data = json.load(f)

            source_file = data.get(
                "source_file",
                ""
            )

            category = data.get(
                "category",
                ""
            )

            subcategory = clean_subcategory(
                data.get(
                    "subcategory",
                    ""
                )
            )

            # ------------------------------------------------
            # 一级分类
            # ------------------------------------------------

            if not category:
                category = "99_待确认"

            # ------------------------------------------------
            # 01_设计意向
            # ------------------------------------------------

            if category == "01_设计意向":

                if subcategory in ALLOWED_SPACES:

                    final_subcategory = subcategory

                else:

                    # 例如原来的“餐厅”
                    # 不新增分类，统一进入“其他”
                    final_subcategory = "其他"

            else:

                # 其他一级分类不使用二级空间分类
                final_subcategory = ""

            # ------------------------------------------------
            # 查找图片
            # ------------------------------------------------

            candidates = image_index.get(
                source_file.lower(),
                []
            )

            if not candidates:

                not_found += 1

                not_found_list.append({
                    "json": json_path.name,
                    "source_file": source_file
                })

                continue

            # 正常情况下只有一个
            source_path = candidates[0]

            # ------------------------------------------------
            # 最终目标目录
            # ------------------------------------------------

            if category == "01_设计意向":

                target_dir = (
                    OUTPUT_DIR
                    / category
                    / final_subcategory
                )

            else:

                target_dir = (
                    OUTPUT_DIR
                    / category
                )

            target_dir.mkdir(
                parents=True,
                exist_ok=True
            )

            target_path = (
                target_dir
                / source_file
            )

            # ------------------------------------------------
            # 已存在
            # ------------------------------------------------

            if target_path.exists():

                already_exists += 1

                category_count[
                    f"{category}\\{final_subcategory}"
                    if category == "01_设计意向"
                    else category
                ] += 1

                continue

            # ------------------------------------------------
            # 复制
            # ------------------------------------------------

            shutil.copy2(
                source_path,
                target_path
            )

            copied += 1

            key = (
                f"{category}\\{final_subcategory}"
                if category == "01_设计意向"
                else category
            )

            category_count[key] += 1

        except Exception as e:

            errors += 1

            error_list.append({
                "json": json_path.name,
                "error": str(e)
            })

        # ----------------------------------------------------
        # 进度
        # ----------------------------------------------------

        if i % 100 == 0 or i == len(json_files):

            print(
                f"进度：{i}/{len(json_files)}"
            )

    # ========================================================
    # 结果
    # ========================================================

    print()
    print("=" * 70)
    print("最终分类整理完成")
    print("=" * 70)

    print(f"JSON总数：{len(json_files)}")
    print(f"成功复制：{copied}")
    print(f"目标已存在：{already_exists}")
    print(f"找不到图片：{not_found}")
    print(f"冲突：{conflicts}")
    print(f"处理错误：{errors}")

    print()
    print("最终分类统计：")

    for key, count in sorted(
        category_count.items()
    ):

        print(
            f"  {key}：{count}"
        )

    # ========================================================
    # 保存报告
    # ========================================================

    report_dir = (
        JSON_DIR
        / "final_organization_report"
    )

    report_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    report = {
        "json_total": len(json_files),
        "copied": copied,
        "already_exists": already_exists,
        "not_found": not_found,
        "conflicts": conflicts,
        "errors": errors,
        "categories": dict(category_count),
        "not_found_list": not_found_list,
        "conflict_list": conflict_list,
        "error_list": error_list,
    }

    report_file = (
        report_dir
        / "final_organization_report.json"
    )

    with open(
        report_file,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            report,
            f,
            ensure_ascii=False,
            indent=2
        )

    print()
    print(
        f"报告：{report_file}"
    )

    print()
    print("原 classified_photos 未修改。")
    print("原始图片未删除。")
    print("本程序没有调用任何 AI 模型。")

    print("=" * 70)


if __name__ == "__main__":
    main()