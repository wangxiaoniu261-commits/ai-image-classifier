import json
import hashlib
import time
from pathlib import Path


# ============================================================
# 基础配置
# ============================================================

INPUT_DIR = Path("input")

OUTPUT_DIR = Path("output/dedup")

SUPPORTED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".bmp",
}


# ============================================================
# SHA256
# ============================================================

def calculate_sha256(image_path: Path) -> str:
    """
    计算文件 SHA256。

    完全相同的文件：
    SHA256 一定相同。
    """

    sha256 = hashlib.sha256()

    with open(image_path, "rb") as f:

        while True:

            chunk = f.read(1024 * 1024)

            if not chunk:
                break

            sha256.update(chunk)

    return sha256.hexdigest()


# ============================================================
# 获取图片
# ============================================================

def get_images():

    if not INPUT_DIR.exists():

        raise RuntimeError(
            f"找不到 input 文件夹：{INPUT_DIR.resolve()}"
        )

    images = []

    for path in INPUT_DIR.iterdir():

        if not path.is_file():
            continue

        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        images.append(path)

    images.sort(
        key=lambda p: p.name.lower()
    )

    return images


# ============================================================
# 保存 JSON
# ============================================================

def save_json(
    path: Path,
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
    print("装修图片重复文件筛选")
    print("=" * 70)
    print()

    # --------------------------------------------------------
    # 创建输出目录
    # --------------------------------------------------------

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # --------------------------------------------------------
    # 获取图片
    # --------------------------------------------------------

    images = get_images()

    print(
        f"发现图片：{len(images)} 张"
    )

    print()

    if not images:

        print(
            "input 文件夹中没有找到图片。"
        )

        return

    # --------------------------------------------------------
    # SHA256 → 第一张图片
    # --------------------------------------------------------

    hash_to_original = {}

    # --------------------------------------------------------
    # 唯一图片
    # --------------------------------------------------------

    unique_images = []

    # --------------------------------------------------------
    # 重复图片
    # --------------------------------------------------------

    duplicate_images = []

    # --------------------------------------------------------
    # 处理统计
    # --------------------------------------------------------

    failed_images = []

    start_time = time.time()

    # ========================================================
    # 开始扫描
    # ========================================================

    for index, image_path in enumerate(
        images,
        start=1
    ):

        print(
            f"[{index}/{len(images)}] "
            f"{image_path.name}"
        )

        try:

            sha256 = calculate_sha256(
                image_path
            )

        except Exception as e:

            print(
                f"  [ERROR] "
                f"{type(e).__name__}: {e}"
            )

            failed_images.append({

                "source_file":
                    image_path.name,

                "path":
                    str(image_path),

                "error":
                    str(e)

            })

            continue

        # ----------------------------------------------------
        # 判断是否重复
        # ----------------------------------------------------

        if sha256 in hash_to_original:

            original = hash_to_original[
                sha256
            ]

            duplicate_record = {

                "source_file":
                    image_path.name,

                "duplicate_of":
                    original["source_file"],

                "sha256":
                    sha256,

                "path":
                    str(image_path),

                "original_path":
                    original["path"],

            }

            duplicate_images.append(
                duplicate_record
            )

            print(
                "  [DUPLICATE] "
                f"与 {original['source_file']} 完全相同"
            )

        else:

            record = {

                "source_file":
                    image_path.name,

                "sha256":
                    sha256,

                "path":
                    str(image_path),

            }

            hash_to_original[
                sha256
            ] = record

            unique_images.append(
                record
            )

            print(
                "  [UNIQUE]"
            )

    # ========================================================
    # 统计
    # ========================================================

    elapsed = (
        time.time()
        - start_time
    )

    total_images = len(images)

    unique_count = len(
        unique_images
    )

    duplicate_count = len(
        duplicate_images
    )

    failed_count = len(
        failed_images
    )

    if total_images > 0:

        duplicate_rate = (
            duplicate_count
            / total_images
            * 100
        )

    else:

        duplicate_rate = 0

    # ========================================================
    # 保存唯一图片清单
    # ========================================================

    unique_path = (
        OUTPUT_DIR
        / "unique_images.json"
    )

    save_json(
        unique_path,
        {

            "total_images":
                total_images,

            "unique_count":
                unique_count,

            "images":
                unique_images

        }
    )

    # ========================================================
    # 保存重复图片清单
    # ========================================================

    duplicate_path = (
        OUTPUT_DIR
        / "duplicate_images.json"
    )

    save_json(
        duplicate_path,
        {

            "duplicate_count":
                duplicate_count,

            "images":
                duplicate_images

        }
    )

    # ========================================================
    # 保存失败文件
    # ========================================================

    failed_path = (
        OUTPUT_DIR
        / "failed_images.json"
    )

    save_json(
        failed_path,
        {

            "failed_count":
                failed_count,

            "images":
                failed_images

        }
    )

    # ========================================================
    # 保存汇总
    # ========================================================

    summary = {

        "input_dir":
            str(INPUT_DIR),

        "output_dir":
            str(OUTPUT_DIR),

        "total_images":
            total_images,

        "unique_images":
            unique_count,

        "duplicate_images":
            duplicate_count,

        "failed_images":
            failed_count,

        "duplicate_rate_percent":
            round(
                duplicate_rate,
                2
            ),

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
        / "dedup_summary.json"
    )

    save_json(
        summary_path,
        summary
    )

    # ========================================================
    # 最终结果
    # ========================================================

    print()
    print("=" * 70)
    print("重复图片筛选完成")
    print("=" * 70)

    print(
        f"原始图片："
        f"{total_images} 张"
    )

    print(
        f"唯一图片："
        f"{unique_count} 张"
    )

    print(
        f"重复图片："
        f"{duplicate_count} 张"
    )

    print(
        f"读取失败："
        f"{failed_count} 张"
    )

    print(
        f"重复率："
        f"{duplicate_rate:.2f}%"
    )

    print()

    print(
        "唯一图片清单："
        f"{unique_path}"
    )

    print(
        "重复图片清单："
        f"{duplicate_path}"
    )

    print(
        "失败图片清单："
        f"{failed_path}"
    )

    print(
        "统计结果："
        f"{summary_path}"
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