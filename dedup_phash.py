import json
import time
from pathlib import Path

from PIL import Image
import imagehash


# ============================================================
# 基础配置
# ============================================================

UNIQUE_JSON = Path(
    "output/dedup/unique_images.json"
)

OUTPUT_DIR = Path(
    "output/dedup"
)

# ------------------------------------------------------------
# pHash 阈值
# ------------------------------------------------------------
#
# pHash距离越小，图片越相似。
#
# 0 ~ 5   ：高度相似，重点检查
# 6 ~ 10  ：可能相似，人工检查
# > 10    ：通常不认为是重复
#
# 第一轮先使用 5。
# 不直接删除任何图片。
#

HIGH_SIMILARITY_THRESHOLD = 5

REVIEW_THRESHOLD = 10


# ============================================================
# 读取唯一图片列表
# ============================================================

def load_unique_images():

    if not UNIQUE_JSON.exists():

        raise RuntimeError(
            "找不到 unique_images.json："
            f"{UNIQUE_JSON.resolve()}"
        )

    with open(
        UNIQUE_JSON,
        "r",
        encoding="utf-8"
    ) as f:

        data = json.load(f)

    images = data.get(
        "images",
        []
    )

    if not images:

        raise RuntimeError(
            "unique_images.json 中没有图片数据。"
        )

    return images


# ============================================================
# 计算 pHash
# ============================================================

def calculate_phash(image_path):

    with Image.open(image_path) as img:

        # 统一转 RGB
        img = img.convert("RGB")

        return imagehash.phash(img)


# ============================================================
# 保存 JSON
# ============================================================

def save_json(
    path,
    data
):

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
    print("装修图片第二层视觉查重：pHash")
    print("=" * 70)
    print()

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # --------------------------------------------------------
    # 读取唯一图片
    # --------------------------------------------------------

    images = load_unique_images()

    total = len(images)

    print(
        f"待检测图片：{total} 张"
    )

    print(
        f"高度相似阈值："
        f"pHash距离 <= {HIGH_SIMILARITY_THRESHOLD}"
    )

    print(
        f"人工复核阈值："
        f"pHash距离 <= {REVIEW_THRESHOLD}"
    )

    print()

    # --------------------------------------------------------
    # 计算所有 pHash
    # --------------------------------------------------------

    hashes = []

    failed_images = []

    start_time = time.time()

    print("第一阶段：计算图片 pHash")
    print()

    for index, item in enumerate(
        images,
        start=1
    ):

        image_path = Path(
            item["path"]
        )

        print(
            f"[{index}/{total}] "
            f"{image_path.name}"
        )

        try:

            phash = calculate_phash(
                image_path
            )

            hashes.append({

                "source_file":
                    item["source_file"],

                "path":
                    str(image_path),

                "sha256":
                    item["sha256"],

                "phash":
                    str(phash)

            })

        except Exception as e:

            print(
                f"  [ERROR] "
                f"{type(e).__name__}: {e}"
            )

            failed_images.append({

                "source_file":
                    item["source_file"],

                "path":
                    str(image_path),

                "error":
                    str(e)

            })

    print()

    print(
        f"pHash计算完成："
        f"{len(hashes)} 张"
    )

    print(
        f"读取失败："
        f"{len(failed_images)} 张"
    )

    print()

    # ========================================================
    # 第二阶段：两两比较
    # ========================================================

    print("=" * 70)
    print("第二阶段：比较图片视觉相似度")
    print("=" * 70)
    print()

    high_similarity = []

    review_similarity = []

    comparison_count = 0

    hash_count = len(hashes)

    # --------------------------------------------------------
    # 两两比较
    # --------------------------------------------------------

    for i in range(
        hash_count
    ):

        hash_a = imagehash.hex_to_hash(
            hashes[i]["phash"]
        )

        for j in range(
            i + 1,
            hash_count
        ):

            hash_b = imagehash.hex_to_hash(
                hashes[j]["phash"]
            )

            distance = (
                hash_a
                - hash_b
            )

            comparison_count += 1

            # ------------------------------------------------
            # 高度相似
            # ------------------------------------------------

            if (
                distance
                <= HIGH_SIMILARITY_THRESHOLD
            ):

                record = {

                    "image_a":
                        hashes[i]["source_file"],

                    "image_b":
                        hashes[j]["source_file"],

                    "path_a":
                        hashes[i]["path"],

                    "path_b":
                        hashes[j]["path"],

                    "sha256_a":
                        hashes[i]["sha256"],

                    "sha256_b":
                        hashes[j]["sha256"],

                    "phash_distance":
                        int(distance),

                    "status":
                        "高度相似"

                }

                high_similarity.append(
                    record
                )

                print(
                    "[高度相似]"
                    f" {hashes[i]['source_file']}"
                    f" <-> "
                    f"{hashes[j]['source_file']}"
                    f" | distance={distance}"
                )

            # ------------------------------------------------
            # 可能相似
            # ------------------------------------------------

            elif (
                distance
                <= REVIEW_THRESHOLD
            ):

                record = {

                    "image_a":
                        hashes[i]["source_file"],

                    "image_b":
                        hashes[j]["source_file"],

                    "path_a":
                        hashes[i]["path"],

                    "path_b":
                        hashes[j]["path"],

                    "sha256_a":
                        hashes[i]["sha256"],

                    "sha256_b":
                        hashes[j]["sha256"],

                    "phash_distance":
                        int(distance),

                    "status":
                        "需要人工复核"

                }

                review_similarity.append(
                    record
                )

    # ========================================================
    # 保存结果
    # ========================================================

    print()

    print(
        "保存视觉查重结果..."
    )

    # --------------------------------------------------------
    # 高度相似
    # --------------------------------------------------------

    high_similarity_path = (
        OUTPUT_DIR
        / "perceptual_duplicates.json"
    )

    save_json(
        high_similarity_path,
        {

            "threshold":
                HIGH_SIMILARITY_THRESHOLD,

            "count":
                len(high_similarity),

            "images":
                high_similarity

        }
    )

    # --------------------------------------------------------
    # 人工复核
    # --------------------------------------------------------

    review_path = (
        OUTPUT_DIR
        / "perceptual_review.json"
    )

    save_json(
        review_path,
        {

            "threshold":
                REVIEW_THRESHOLD,

            "count":
                len(review_similarity),

            "images":
                review_similarity

        }
    )

    # --------------------------------------------------------
    # pHash结果
    # --------------------------------------------------------

    phash_path = (
        OUTPUT_DIR
        / "image_phash.json"
    )

    save_json(
        phash_path,
        {

            "count":
                len(hashes),

            "images":
                hashes

        }
    )

    # --------------------------------------------------------
    # 失败文件
    # --------------------------------------------------------

    failed_path = (
        OUTPUT_DIR
        / "phash_failed_images.json"
    )

    save_json(
        failed_path,
        {

            "count":
                len(failed_images),

            "images":
                failed_images

        }
    )

    # ========================================================
    # 统计
    # ========================================================

    elapsed = (
        time.time()
        - start_time
    )

    summary = {

        "input_unique_images":
            total,

        "phash_success":
            len(hashes),

        "phash_failed":
            len(failed_images),

        "comparisons":
            comparison_count,

        "high_similarity_count":
            len(high_similarity),

        "review_similarity_count":
            len(review_similarity),

        "high_similarity_threshold":
            HIGH_SIMILARITY_THRESHOLD,

        "review_threshold":
            REVIEW_THRESHOLD,

        "elapsed_seconds":
            round(
                elapsed,
                2
            ),

        "finished_at":
            time.strftime(
                "%Y-%m-%d %H:%M:%S"
            )

    }

    summary_path = (
        OUTPUT_DIR
        / "phash_summary.json"
    )

    save_json(
        summary_path,
        summary
    )

    # ========================================================
    # 最终输出
    # ========================================================

    print()
    print("=" * 70)
    print("pHash 第二层视觉查重完成")
    print("=" * 70)

    print(
        f"输入唯一图片："
        f"{total}"
    )

    print(
        f"成功计算 pHash："
        f"{len(hashes)}"
    )

    print(
        f"读取失败："
        f"{len(failed_images)}"
    )

    print(
        f"图片比较次数："
        f"{comparison_count:,}"
    )

    print()

    print(
        f"高度相似："
        f"{len(high_similarity)} 对"
    )

    print(
        f"需要人工复核："
        f"{len(review_similarity)} 对"
    )

    print()

    print(
        f"高度相似结果："
        f"{high_similarity_path}"
    )

    print(
        f"人工复核结果："
        f"{review_path}"
    )

    print(
        f"pHash数据："
        f"{phash_path}"
    )

    print(
        f"统计结果："
        f"{summary_path}"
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