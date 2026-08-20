import json
from pathlib import Path


# ============================================================
# 配置
# ============================================================

DEDUP_DIR = Path("output/dedup")

SHA_UNIQUE_FILE = DEDUP_DIR / "unique_images.json"
SHA_DUPLICATE_FILE = DEDUP_DIR / "duplicate_images.json"

PHASH_GROUP_FILE = DEDUP_DIR / "perceptual_groups.json"
AUTO_CONFIRM_FILE = DEDUP_DIR / "auto_duplicate_candidates.json"

FINAL_UNIQUE_FILE = DEDUP_DIR / "final_unique_images.json"
FINAL_DUPLICATE_FILE = DEDUP_DIR / "final_duplicate_images.json"
FINAL_SUMMARY_FILE = DEDUP_DIR / "final_dedup_summary.json"


# ============================================================
# JSON 读取
# ============================================================

def load_json(path: Path):

    if not path.exists():
        raise FileNotFoundError(
            f"找不到文件：{path}"
        )

    with open(
        path,
        "r",
        encoding="utf-8"
    ) as f:

        return json.load(f)


# ============================================================
# JSON 保存
# ============================================================

def save_json(path: Path, data):

    with open(
        path,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            data,
            f,
            ensure_ascii=False,
            indent=2
        )


# ============================================================
# 从各种 JSON 结构中提取图片文件名
# ============================================================

def extract_filename(item):

    if isinstance(item, str):
        return item

    if not isinstance(item, dict):
        return None

    possible_keys = [
        "file",
        "filename",
        "file_name",
        "source_file",
        "image",
        "image_file",
        "name"
    ]

    for key in possible_keys:

        value = item.get(key)

        if isinstance(value, str):
            return Path(value).name

    return None


# ============================================================
# 读取 SHA256 唯一图片
# ============================================================

def load_sha_unique():

    data = load_json(
        SHA_UNIQUE_FILE
    )

    images = []

    if isinstance(data, list):

        source = data

    elif isinstance(data, dict):

        source = (
            data.get("images")
            or data.get("unique_images")
            or []
        )

    else:

        source = []

    for item in source:

        filename = extract_filename(item)

        if filename:
            images.append(filename)

    return images


# ============================================================
# 读取 SHA256 重复图片
# ============================================================

def load_sha_duplicates():

    data = load_json(
        SHA_DUPLICATE_FILE
    )

    duplicates = []

    if isinstance(data, list):

        source = data

    elif isinstance(data, dict):

        source = (
            data.get("duplicates")
            or data.get("duplicate_images")
            or []
        )

    else:

        source = []

    for item in source:

        if isinstance(item, str):

            duplicates.append(
                {
                    "duplicate": item,
                    "reason": "SHA256完全重复"
                }
            )

            continue

        if not isinstance(item, dict):
            continue

        duplicate = (
            item.get("duplicate")
            or item.get("file")
            or item.get("filename")
            or item.get("duplicate_file")
        )

        if duplicate:

            record = dict(item)

            record["duplicate"] = (
                Path(duplicate).name
            )

            record["reason"] = (
                "SHA256完全重复"
            )

            duplicates.append(record)

    return duplicates


# ============================================================
# 读取 pHash 自动确认结果
# ============================================================

def load_phash_auto():

    data = load_json(
        AUTO_CONFIRM_FILE
    )

    groups = (
        data.get("groups", [])
        if isinstance(data, dict)
        else []
    )

    result = []

    for group in groups:

        group_id = group.get(
            "group_id",
            ""
        )

        keep = group.get(
            "keep"
        )

        duplicates = group.get(
            "duplicates",
            []
        )

        if not keep:
            continue

        keep = Path(keep).name

        clean_duplicates = []

        for filename in duplicates:

            if isinstance(filename, str):

                clean_duplicates.append(
                    Path(filename).name
                )

        result.append(
            {
                "group_id": group_id,
                "keep": keep,
                "duplicates": clean_duplicates,
                "reason": "pHash高度相似，自动确认重复"
            }
        )

    return result


# ============================================================
# 主程序
# ============================================================

def main():

    print()
    print("=" * 70)
    print("最终去重清单生成")
    print("=" * 70)
    print()

    # --------------------------------------------------------
    # 读取第一层 SHA256
    # --------------------------------------------------------

    print("读取 SHA256 查重结果...")

    sha_unique = load_sha_unique()

    sha_duplicates = load_sha_duplicates()

    print(
        f"SHA256 唯一图片：{len(sha_unique)}"
    )

    print(
        f"SHA256 重复记录：{len(sha_duplicates)}"
    )

    # --------------------------------------------------------
    # 读取第二层 pHash
    # --------------------------------------------------------

    print()
    print("读取 pHash 自动确认结果...")

    phash_groups = load_phash_auto()

    print(
        f"pHash 自动确认组：{len(phash_groups)}"
    )

    # --------------------------------------------------------
    # 建立 SHA256 重复集合
    # --------------------------------------------------------

    sha_duplicate_names = set()

    for item in sha_duplicates:

        filename = item.get(
            "duplicate"
        )

        if filename:

            sha_duplicate_names.add(
                Path(filename).name
            )

    # --------------------------------------------------------
    # pHash 重复集合
    # --------------------------------------------------------

    phash_duplicate_names = set()

    phash_keep_names = set()

    for group in phash_groups:

        keep = group["keep"]

        phash_keep_names.add(
            keep
        )

        for filename in group["duplicates"]:

            phash_duplicate_names.add(
                filename
            )

    # --------------------------------------------------------
    # 防止同一图片同时出现在 keep 和 duplicate
    # --------------------------------------------------------

    phash_duplicate_names -= (
        phash_keep_names
    )

    # --------------------------------------------------------
    # 最终唯一图片
    # --------------------------------------------------------

    final_unique = []

    final_duplicate = []

    # ========================================================
    # SHA256 唯一图片进入下一层
    # ========================================================

    for filename in sha_unique:

        filename = Path(
            filename
        ).name

        # 如果已经被 pHash 判定为重复
        if filename in phash_duplicate_names:

            continue

        final_unique.append(
            {
                "file": filename,
                "status": "unique",
                "reason": (
                    "SHA256唯一，"
                    "且未被pHash自动判定为重复"
                )
            }
        )

    # ========================================================
    # SHA256 重复
    # ========================================================

    for item in sha_duplicates:

        filename = item.get(
            "duplicate"
        )

        if not filename:
            continue

        filename = Path(
            filename
        ).name

        record = {
            "file": filename,
            "status": "duplicate",
            "reason": "SHA256完全重复"
        }

        # 保留原始信息
        if "original" in item:

            record["original"] = (
                Path(
                    item["original"]
                ).name
            )

        final_duplicate.append(
            record
        )

    # ========================================================
    # pHash 重复
    # ========================================================

    for group in phash_groups:

        keep = group["keep"]

        for duplicate in group["duplicates"]:

            duplicate = Path(
                duplicate
            ).name

            final_duplicate.append(
                {
                    "file": duplicate,
                    "status": "duplicate",
                    "reason": (
                        "pHash高度相似"
                    ),
                    "group_id":
                        group["group_id"],
                    "keep":
                        keep
                }
            )

    # ========================================================
    # 去除最终唯一清单中的重复文件名
    # ========================================================

    unique_map = {}

    for item in final_unique:

        filename = item["file"]

        if filename not in unique_map:

            unique_map[filename] = item

    final_unique = list(
        unique_map.values()
    )

    # ========================================================
    # 去除重复清单中的重复文件名
    # ========================================================

    duplicate_map = {}

    for item in final_duplicate:

        filename = item["file"]

        if filename not in duplicate_map:

            duplicate_map[filename] = item

    final_duplicate = list(
        duplicate_map.values()
    )

    # ========================================================
    # 再次确保：
    #
    # 同一个文件不能同时出现在 unique 和 duplicate
    # ========================================================

    duplicate_names = set(
        item["file"]
        for item in final_duplicate
    )

    final_unique = [
        item
        for item in final_unique
        if item["file"]
        not in duplicate_names
    ]

    # ========================================================
    # 排序
    # ========================================================

    final_unique.sort(
        key=lambda x:
            x["file"].lower()
    )

    final_duplicate.sort(
        key=lambda x:
            x["file"].lower()
    )

    # ========================================================
    # 保存最终唯一清单
    # ========================================================

    save_json(
        FINAL_UNIQUE_FILE,
        {
            "description":
                "最终进入AI分类流程的图片清单。",

            "count":
                len(final_unique),

            "images":
                final_unique
        }
    )

    # ========================================================
    # 保存最终重复清单
    # ========================================================

    save_json(
        FINAL_DUPLICATE_FILE,
        {
            "description":
                "经过SHA256和pHash自动确认的重复图片。",

            "count":
                len(final_duplicate),

            "images":
                final_duplicate
        }
    )

    # ========================================================
    # 统计
    # ========================================================

    sha_unique_count = len(
        sha_unique
    )

    sha_duplicate_count = len(
        sha_duplicates
    )

    phash_duplicate_count = len(
        phash_duplicate_names
    )

    final_unique_count = len(
        final_unique
    )

    final_duplicate_count = len(
        final_duplicate
    )

    # --------------------------------------------------------
    # 理论检查
    # --------------------------------------------------------

    expected_unique = (
        sha_unique_count
        - phash_duplicate_count
    )

    consistency_check = (
        expected_unique
        == final_unique_count
    )

    summary = {

        "sha256": {

            "unique_images":
                sha_unique_count,

            "duplicate_images":
                sha_duplicate_count
        },

        "phash": {

            "auto_confirm_groups":
                len(phash_groups),

            "duplicate_images":
                phash_duplicate_count
        },

        "final": {

            "unique_images":
                final_unique_count,

            "duplicate_images":
                final_duplicate_count
        },

        "expected_unique_images":
            expected_unique,

        "consistency_check":
            consistency_check,

        "ready_for_qwen":
            final_unique_count,

        "note":
            "本程序没有删除、移动或修改任何原始图片。"
    }

    save_json(
        FINAL_SUMMARY_FILE,
        summary
    )

    # ========================================================
    # 输出
    # ========================================================

    print()
    print("=" * 70)
    print("最终去重完成")
    print("=" * 70)

    print()
    print(
        f"SHA256唯一图片："
        f"{sha_unique_count}"
    )

    print(
        f"SHA256完全重复："
        f"{sha_duplicate_count}"
    )

    print(
        f"pHash自动确认重复："
        f"{phash_duplicate_count}"
    )

    print()
    print(
        f"最终唯一图片："
        f"{final_unique_count}"
    )

    print(
        f"最终重复图片："
        f"{final_duplicate_count}"
    )

    print()

    print(
        f"一致性检查："
        f"{'通过' if consistency_check else '异常'}"
    )

    print()
    print(
        "下一阶段 Qwen3-VL-Plus 待处理："
        f"{final_unique_count} 张"
    )

    print()
    print(
        f"唯一清单："
        f"{FINAL_UNIQUE_FILE}"
    )

    print(
        f"重复清单："
        f"{FINAL_DUPLICATE_FILE}"
    )

    print(
        f"统计结果："
        f"{FINAL_SUMMARY_FILE}"
    )

    print()

    print(
        "注意：本程序没有删除、移动或修改任何原始图片。"
    )

    print("=" * 70)


# ============================================================
# 程序入口
# ============================================================

if __name__ == "__main__":
    main()