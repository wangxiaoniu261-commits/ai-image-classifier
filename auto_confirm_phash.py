import json
from pathlib import Path


# ============================================================
# 配置
# ============================================================

GROUPS_FILE = Path(
    "output/dedup/perceptual_groups.json"
)

OUTPUT_DIR = Path(
    "output/dedup"
)

OUTPUT_FILE = (
    OUTPUT_DIR
    / "auto_duplicate_candidates.json"
)

SUMMARY_FILE = (
    OUTPUT_DIR
    / "auto_confirm_summary.json"
)


# ============================================================
# 读取 JSON
# ============================================================

def load_json(path):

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
# 保存 JSON
# ============================================================

def save_json(path, data):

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
# 主程序
# ============================================================

def main():

    print()
    print("=" * 70)
    print("pHash 高度相似图片批量确认")
    print("=" * 70)
    print()

    data = load_json(
        GROUPS_FILE
    )

    groups = data.get(
        "groups",
        []
    )

    print(
        f"读取相似组：{len(groups)}"
    )

    candidates = []

    skipped_review = []

    skipped_single = []

    # ========================================================
    # 分析每个组
    # ========================================================

    for group in groups:

        group_id = group.get(
            "group_id",
            ""
        )

        images = group.get(
            "images",
            []
        )

        image_count = len(
            images
        )

        high_count = group.get(
            "high_similarity_relations",
            0
        )

        review_count = group.get(
            "review_relations",
            0
        )

        # ----------------------------------------------------
        # 少于两张
        # ----------------------------------------------------

        if image_count < 2:

            skipped_single.append(
                group_id
            )

            continue

        # ----------------------------------------------------
        # 有人工复核关系
        # ----------------------------------------------------

        if review_count > 0:

            skipped_review.append(
                {
                    "group_id": group_id,
                    "image_count": image_count,
                    "high_similarity_relations": high_count,
                    "review_relations": review_count,
                    "images": images
                }
            )

            continue

        # ----------------------------------------------------
        # 必须存在高度相似关系
        # ----------------------------------------------------

        if high_count <= 0:

            continue

        # ----------------------------------------------------
        # 自动保留第一张
        #
        # 为了让结果稳定，按照文件名排序
        # ----------------------------------------------------

        sorted_images = sorted(
            images,
            key=lambda x: x.lower()
        )

        keep_image = (
            sorted_images[0]
        )

        duplicate_images = (
            sorted_images[1:]
        )

        candidates.append(
            {
                "group_id": group_id,

                "image_count":
                    image_count,

                "high_similarity_relations":
                    high_count,

                "review_relations":
                    review_count,

                "keep":
                    keep_image,

                "duplicates":
                    duplicate_images,

                "reason":
                    "组内全部为高度相似关系，"
                    "没有人工复核关系，"
                    "自动保留文件名排序第一张"
            }
        )

    # ========================================================
    # 保存候选结果
    # ========================================================

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    save_json(
        OUTPUT_FILE,
        {
            "description":
                "pHash高度相似图片自动确认候选。"
                "本文件仅记录结果，不删除或移动原始图片。",

            "groups":
                candidates
        }
    )

    # ========================================================
    # 统计
    # ========================================================

    total_groups = len(
        groups
    )

    auto_groups = len(
        candidates
    )

    review_groups = len(
        skipped_review
    )

    auto_duplicate_count = sum(
        len(item["duplicates"])
        for item in candidates
    )

    auto_keep_count = auto_groups

    # ========================================================
    # 保存复核组
    # ========================================================

    review_file = (
        OUTPUT_DIR
        / "phash_manual_review_groups.json"
    )

    save_json(
        review_file,
        {
            "description":
                "存在人工复核关系，"
                "暂不自动确认的pHash相似组。",

            "groups":
                skipped_review
        }
    )

    # ========================================================
    # Summary
    # ========================================================

    summary = {

        "total_groups":
            total_groups,

        "auto_confirm_groups":
            auto_groups,

        "auto_keep_images":
            auto_keep_count,

        "auto_duplicate_images":
            auto_duplicate_count,

        "manual_review_groups":
            review_groups,

        "single_image_groups":
            len(skipped_single),

        "output_file":
            str(OUTPUT_FILE),

        "manual_review_file":
            str(review_file),

        "note":
            "本程序没有删除、移动或修改任何原始图片。"
    }

    save_json(
        SUMMARY_FILE,
        summary
    )

    # ========================================================
    # 输出
    # ========================================================

    print()
    print("=" * 70)
    print("自动确认分析完成")
    print("=" * 70)

    print(
        f"相似组总数：{total_groups}"
    )

    print(
        f"自动确认组：{auto_groups}"
    )

    print(
        f"自动保留图片：{auto_keep_count}"
    )

    print(
        f"自动标记重复：{auto_duplicate_count}"
    )

    print(
        f"需要人工复核组：{review_groups}"
    )

    print()

    print(
        f"自动确认结果："
        f"{OUTPUT_FILE}"
    )

    print(
        f"人工复核结果："
        f"{review_file}"
    )

    print(
        f"统计结果："
        f"{SUMMARY_FILE}"
    )

    print()

    print(
        "注意："
        "本程序没有删除、移动或修改任何原始图片。"
    )

    print("=" * 70)


# ============================================================
# 程序入口
# ============================================================

if __name__ == "__main__":

    main()