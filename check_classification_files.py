import json
import hashlib
from pathlib import Path
from collections import Counter

# ============================================================
# 配置
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

JSON_DIR = BASE_DIR / "output" / "qwen_classification"

# 自动扫描项目目录下所有图片
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".JPG", ".JPEG", ".PNG"}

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
# 主程序
# ============================================================

def main():

    print("=" * 70)
    print("Qwen 分类结果完整性检查")
    print("=" * 70)

    print(f"项目目录：{BASE_DIR}")
    print(f"JSON目录：{JSON_DIR}")
    print()

    # --------------------------------------------------------
    # 1. 找所有 JSON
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
    # 2. 找所有图片
    # --------------------------------------------------------

    print("正在扫描图片，请稍候...")

    image_files = []

    for p in BASE_DIR.rglob("*"):
        if not p.is_file():
            continue

        # 不扫描输出分类目录中的图片
        try:
            p.relative_to(JSON_DIR)
            continue
        except ValueError:
            pass

        if p.suffix in IMAGE_EXTS:
            image_files.append(p)

    print(f"项目图片总数：{len(image_files)}")
    print()

    # --------------------------------------------------------
    # 3. 建立文件名索引
    # --------------------------------------------------------

    name_index = {}

    for img in image_files:
        name_index.setdefault(img.name.lower(), []).append(img)

    # --------------------------------------------------------
    # 4. 开始检查 JSON
    # --------------------------------------------------------

    found = 0
    not_found = 0
    sha_match = 0
    sha_mismatch = 0
    duplicate_name = 0
    invalid_json = 0

    not_found_list = []
    mismatch_list = []
    duplicate_list = []

    category_counter = Counter()

    print("开始检查分类结果...")
    print()

    for index, json_path in enumerate(json_files, 1):

        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)

        except Exception as e:
            invalid_json += 1
            print(f"[JSON错误] {json_path.name}: {e}")
            continue

        source_file = data.get("source_file", "")
        sha256 = data.get("sha256", "")
        category = data.get("category", "")
        subcategory = data.get("subcategory", "")

        if category:
            category_counter[category] += 1

        if not source_file:
            not_found += 1
            not_found_list.append({
                "json": json_path.name,
                "reason": "缺少 source_file"
            })
            continue

        candidates = name_index.get(source_file.lower(), [])

        if not candidates:
            not_found += 1

            not_found_list.append({
                "json": json_path.name,
                "source_file": source_file,
                "reason": "找不到原图片"
            })

            continue

        found += 1

        # 同名文件超过一个
        if len(candidates) > 1:
            duplicate_name += 1

            duplicate_list.append({
                "json": json_path.name,
                "source_file": source_file,
                "candidates": [str(x) for x in candidates]
            })

        # ----------------------------------------------------
        # SHA256 检查
        # ----------------------------------------------------

        matched = False

        if sha256:

            for img in candidates:

                try:
                    actual_sha = calc_sha256(img)

                    if actual_sha.lower() == sha256.lower():
                        matched = True
                        sha_match += 1
                        break

                except Exception:
                    pass

        if sha256 and not matched:
            sha_mismatch += 1

            mismatch_list.append({
                "json": json_path.name,
                "source_file": source_file,
                "expected_sha256": sha256,
                "candidates": [str(x) for x in candidates]
            })

        # ----------------------------------------------------
        # 进度
        # ----------------------------------------------------

        if index % 100 == 0 or index == len(json_files):
            print(
                f"进度：{index}/{len(json_files)}"
            )

    # ========================================================
    # 输出结果
    # ========================================================

    print()
    print("=" * 70)
    print("检查完成")
    print("=" * 70)

    print(f"分类 JSON：{len(json_files)}")
    print(f"有效 JSON：{len(json_files) - invalid_json}")
    print(f"找到原图：{found}")
    print(f"找不到原图：{not_found}")
    print(f"SHA256 匹配：{sha_match}")
    print(f"SHA256 不匹配：{sha_mismatch}")
    print(f"同名图片：{duplicate_name}")
    print(f"JSON错误：{invalid_json}")

    print()
    print("分类统计：")

    for category, count in sorted(category_counter.items()):
        print(f"  {category}: {count}")

    # ========================================================
    # 保存检查报告
    # ========================================================

    report_dir = BASE_DIR / "output" / "qwen_classification" / "check_report"
    report_dir.mkdir(parents=True, exist_ok=True)

    report = {
        "json_total": len(json_files),
        "valid_json": len(json_files) - invalid_json,
        "found_images": found,
        "not_found_images": not_found,
        "sha256_match": sha_match,
        "sha256_mismatch": sha_mismatch,
        "duplicate_filename": duplicate_name,
        "invalid_json": invalid_json,
        "categories": dict(category_counter),
        "not_found": not_found_list,
        "sha_mismatch_list": mismatch_list,
        "duplicate_list": duplicate_list
    }

    report_file = report_dir / "classification_check_report.json"

    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(
            report,
            f,
            ensure_ascii=False,
            indent=2
        )

    print()
    print(f"检查报告：{report_file}")
    print()
    print("⚠️ 本程序只检查，没有移动、复制或删除任何图片。")
    print("=" * 70)


if __name__ == "__main__":
    main()