import json
import hashlib
import shutil
from pathlib import Path
from collections import Counter

# ============================================================
# 配置
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

JSON_DIR = BASE_DIR / "output" / "qwen_classification"

# 分类照片最终保存位置
DEST_DIR = BASE_DIR / "output" / "classified_photos"

# 图片格式
IMAGE_EXTS = {
    ".jpg", ".jpeg", ".png",
    ".JPG", ".JPEG", ".PNG"
}

# ============================================================
# SHA256
# ============================================================

def calc_sha256(path, chunk_size=1024 * 1024):
    h = hashlib.sha256()

    with open(path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)

    return h.hexdigest()


# ============================================================
# 扫描所有原始图片
# ============================================================

def build_image_index():

    print("正在扫描原始图片，请稍候...")

    image_index = {}

    for path in BASE_DIR.rglob("*"):

        if not path.is_file():
            continue

        # 排除输出分类目录，避免把已经复制的照片再次作为原图
        try:
            path.relative_to(DEST_DIR)
            continue
        except ValueError:
            pass

        if path.suffix not in IMAGE_EXTS:
            continue

        # 使用文件名建立候选列表
        key = path.name.lower()

        image_index.setdefault(key, []).append(path)

    print(f"扫描到原始图片：{sum(len(v) for v in image_index.values())}")
    print()

    return image_index


# ============================================================
# 根据文件名 + SHA256 精确寻找原图
# ============================================================

def find_source_image(source_file, expected_sha256, image_index):

    candidates = image_index.get(source_file.lower(), [])

    if not candidates:
        return None, "找不到原图片"

    # 优先使用 SHA256 精确匹配
    if expected_sha256:

        for path in candidates:

            try:
                actual_sha = calc_sha256(path)

                if actual_sha.lower() == expected_sha256.lower():
                    return path, "sha256匹配"

            except Exception:
                continue

        return None, "文件名存在但SHA256不匹配"

    # 没有 SHA256 时，如果只有一个候选文件，可以使用
    if len(candidates) == 1:
        return candidates[0], "文件名匹配"

    return None, "同名图片无法确定"


# ============================================================
# 清理分类名称
# ============================================================

def clean_category(value):

    if not value:
        return "99_待确认"

    value = str(value).strip()

    # 处理已经出现过的 UTF-8/GBK 乱码
    replacements = {
        "01_璁捐鎰忓悜": "01_设计意向",
        "02_鏉愭枡浜у搧": "02_材料产品",
        "03_鏂藉伐鐜板満": "03_施工现场",
        "04_璁捐鍥剧焊": "04_设计图纸",
        "05_鏂囧瓧璇存槑": "05_文字说明",
        "99_寰呯‘璁�": "99_待确认",
    }

    return replacements.get(value, value)


def clean_subcategory(value):

    if not value:
        return ""

    value = str(value).strip()

    replacements = {
        "瀹㈠巺": "客厅",
        "鍘ㄦ埧": "厨房",
        "鍗у": "卧室",
        "鐜勫叧": "玄关",
        "椁愬巺": "餐厅",
    }

    return replacements.get(value, value)


# ============================================================
# 主程序
# ============================================================

def main():

    print("=" * 70)
    print("Qwen 分类照片安全复制程序")
    print("=" * 70)
    print()

    print(f"JSON目录：{JSON_DIR}")
    print(f"目标目录：{DEST_DIR}")
    print()

    # --------------------------------------------------------
    # JSON
    # --------------------------------------------------------

    json_files = sorted(JSON_DIR.glob("*.json"))

    # 排除统计文件
    json_files = [
        p for p in json_files
        if p.name.lower() != "classification_summary.json"
    ]

    print(f"分类 JSON：{len(json_files)}")
    print()

    # --------------------------------------------------------
    # 建立原图索引
    # --------------------------------------------------------

    image_index = build_image_index()

    # --------------------------------------------------------
    # 创建目标目录
    # --------------------------------------------------------

    DEST_DIR.mkdir(parents=True, exist_ok=True)

    # --------------------------------------------------------
    # 统计
    # --------------------------------------------------------

    copied = 0
    existed = 0
    not_found = 0
    sha_mismatch = 0
    duplicate_conflict = 0
    errors = 0

    category_counter = Counter()

    not_found_list = []
    conflict_list = []
    error_list = []

    # ========================================================
    # 处理 JSON
    # ========================================================

    print("开始复制分类照片...")
    print()

    for index, json_path in enumerate(json_files, 1):

        try:

            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            source_file = data.get("source_file", "")
            expected_sha256 = data.get("sha256", "")

            category = clean_category(
                data.get("category", "")
            )

            subcategory = clean_subcategory(
                data.get("subcategory", "")
            )

            if not source_file:
                not_found += 1

                not_found_list.append({
                    "json": json_path.name,
                    "reason": "缺少source_file"
                })

                continue

            # ------------------------------------------------
            # 找原图
            # ------------------------------------------------

            source_path, status = find_source_image(
                source_file,
                expected_sha256,
                image_index
            )

            if source_path is None:

                if status == "文件名存在但SHA256不匹配":
                    sha_mismatch += 1
                else:
                    not_found += 1

                not_found_list.append({
                    "json": json_path.name,
                    "source_file": source_file,
                    "reason": status
                })

                continue

            # ------------------------------------------------
            # 目标目录
            # ------------------------------------------------

            if subcategory:

                target_dir = (
                    DEST_DIR
                    / category
                    / subcategory
                )

            else:

                target_dir = (
                    DEST_DIR
                    / category
                )

            target_dir.mkdir(
                parents=True,
                exist_ok=True
            )

            target_path = target_dir / source_file

            # ------------------------------------------------
            # 已存在
            # ------------------------------------------------

            if target_path.exists():

                try:

                    target_sha = calc_sha256(target_path)

                    if (
                        expected_sha256
                        and target_sha.lower()
                        == expected_sha256.lower()
                    ):
                        existed += 1
                        category_counter[category] += 1
                        continue

                    # 文件名一样，但内容不同
                    duplicate_conflict += 1

                    conflict_list.append({
                        "json": json_path.name,
                        "source_file": source_file,
                        "target": str(target_path),
                        "reason": "目标文件已存在，但SHA256不同"
                    })

                    continue

                except Exception as e:

                    errors += 1

                    error_list.append({
                        "json": json_path.name,
                        "source_file": source_file,
                        "error": str(e)
                    })

                    continue

            # ------------------------------------------------
            # 执行复制
            # ------------------------------------------------

            try:

                shutil.copy2(
                    source_path,
                    target_path
                )

                copied += 1
                category_counter[category] += 1

            except Exception as e:

                errors += 1

                error_list.append({
                    "json": json_path.name,
                    "source_file": source_file,
                    "error": str(e)
                })

        except Exception as e:

            errors += 1

            error_list.append({
                "json": json_path.name,
                "error": str(e)
            })

        # ----------------------------------------------------
        # 进度
        # ----------------------------------------------------

        if index % 100 == 0 or index == len(json_files):

            print(
                f"进度：{index}/{len(json_files)}"
            )

    # ========================================================
    # 最终统计
    # ========================================================

    print()
    print("=" * 70)
    print("分类复制完成")
    print("=" * 70)

    print(f"JSON总数：{len(json_files)}")
    print(f"成功复制：{copied}")
    print(f"目标已存在：{existed}")
    print(f"找不到原图片：{not_found}")
    print(f"SHA256不匹配：{sha_mismatch}")
    print(f"目标文件冲突：{duplicate_conflict}")
    print(f"处理错误：{errors}")

    print()
    print("最终分类统计：")

    for category, count in sorted(category_counter.items()):

        print(
            f"  {category}：{count}"
        )

    # ========================================================
    # 保存报告
    # ========================================================

    report_dir = (
        JSON_DIR
        / "copy_report"
    )

    report_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    report = {

        "json_total": len(json_files),

        "copied": copied,

        "already_exists": existed,

        "not_found": not_found,

        "sha256_mismatch": sha_mismatch,

        "duplicate_conflict": duplicate_conflict,

        "errors": errors,

        "categories": dict(category_counter),

        "not_found_list": not_found_list,

        "conflict_list": conflict_list,

        "error_list": error_list
    }

    report_file = (
        report_dir
        / "copy_report.json"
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
    print(f"复制报告：{report_file}")

    print()
    print("原始图片未被删除。")
    print("本程序只执行复制，不执行移动。")

    print("=" * 70)


if __name__ == "__main__":
    main()
