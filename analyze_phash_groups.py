import json
import time
from pathlib import Path
from collections import defaultdict


# ============================================================
# 基础配置
# ============================================================

OUTPUT_DIR = Path("output/dedup")

HIGH_SIMILARITY_FILE = (
    OUTPUT_DIR / "perceptual_duplicates.json"
)

REVIEW_FILE = (
    OUTPUT_DIR / "perceptual_review.json"
)

GROUPS_FILE = (
    OUTPUT_DIR / "perceptual_groups.json"
)

SUMMARY_FILE = (
    OUTPUT_DIR / "perceptual_groups_summary.json"
)

# ============================================================
# 是否把“人工复核”关系也加入分组
# ============================================================
#
# True：
#   743 对高度相似
#   +
#   158 对人工复核
#   一起形成相似组
#
# False：
#   只使用高度相似的743对
#
# 当前建议 True。
#

INCLUDE_REVIEW = True


# ============================================================
# 读取 JSON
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
# Union-Find
# ============================================================
#
# 用于把：
#
# A <-> B
# B <-> C
#
# 自动合并成：
#
# A
# B
# C
#
# 一个相似图片组。
#

class UnionFind:

    def __init__(self):

        self.parent = {}

        self.rank = {}

    def add(self, x):

        if x not in self.parent:

            self.parent[x] = x

            self.rank[x] = 0

    def find(self, x):

        self.add(x)

        if self.parent[x] != x:

            self.parent[x] = self.find(
                self.parent[x]
            )

        return self.parent[x]

    def union(self, a, b):

        root_a = self.find(a)
        root_b = self.find(b)

        if root_a == root_b:

            return

        rank_a = self.rank[root_a]
        rank_b = self.rank[root_b]

        if rank_a < rank_b:

            self.parent[root_a] = root_b

        elif rank_a > rank_b:

            self.parent[root_b] = root_a

        else:

            self.parent[root_b] = root_a

            self.rank[root_a] += 1


# ============================================================
# 获取图片名称
# ============================================================

def get_image_name(record, key):

    value = record.get(key)

    if value:

        return str(value)

    return ""


# ============================================================
# 获取 pHash 距离
# ============================================================

def get_distance(record):

    value = record.get(
        "phash_distance"
    )

    if value is None:

        return 999999

    try:

        return int(value)

    except Exception:

        return 999999


# ============================================================
# 读取相似关系
# ============================================================

def load_relations():

    print(
        "读取 pHash 相似关系..."
    )

    high_data = load_json(
        HIGH_SIMILARITY_FILE
    )

    review_data = load_json(
        REVIEW_FILE
    )

    high_images = high_data.get(
        "images",
        []
    )

    review_images = review_data.get(
        "images",
        []
    )

    print(
        f"高度相似关系："
        f"{len(high_images)} 对"
    )

    print(
        f"人工复核关系："
        f"{len(review_images)} 对"
    )

    print()

    relations = []

    # --------------------------------------------------------
    # 高度相似
    # --------------------------------------------------------

    for record in high_images:

        image_a = get_image_name(
            record,
            "image_a"
        )

        image_b = get_image_name(
            record,
            "image_b"
        )

        if not image_a or not image_b:

            continue

        relations.append({

            "image_a": image_a,

            "image_b": image_b,

            "path_a":
                record.get(
                    "path_a",
                    ""
                ),

            "path_b":
                record.get(
                    "path_b",
                    ""
                ),

            "sha256_a":
                record.get(
                    "sha256_a",
                    ""
                ),

            "sha256_b":
                record.get(
                    "sha256_b",
                    ""
                ),

            "phash_distance":
                get_distance(
                    record
                ),

            "relation":
                "高度相似"

        })

    # --------------------------------------------------------
    # 人工复核
    # --------------------------------------------------------

    if INCLUDE_REVIEW:

        for record in review_images:

            image_a = get_image_name(
                record,
                "image_a"
            )

            image_b = get_image_name(
                record,
                "image_b"
            )

            if not image_a or not image_b:

                continue

            relations.append({

                "image_a": image_a,

                "image_b": image_b,

                "path_a":
                    record.get(
                        "path_a",
                        ""
                    ),

                "path_b":
                    record.get(
                        "path_b",
                        ""
                    ),

                "sha256_a":
                    record.get(
                        "sha256_a",
                        ""
                    ),

                "sha256_b":
                    record.get(
                        "sha256_b",
                        ""
                    ),

                "phash_distance":
                    get_distance(
                        record
                    ),

                "relation":
                    "需要人工复核"

            })

    return relations


# ============================================================
# 构建相似图片组
# ============================================================

def build_groups(relations):

    print(
        "开始构建相似图片组..."
    )

    uf = UnionFind()

    # --------------------------------------------------------
    # 建立连接
    # --------------------------------------------------------

    for relation in relations:

        image_a = relation[
            "image_a"
        ]

        image_b = relation[
            "image_b"
        ]

        uf.union(
            image_a,
            image_b
        )

    # --------------------------------------------------------
    # 获取所有图片
    # --------------------------------------------------------

    groups = defaultdict(list)

    all_images = set()

    for relation in relations:

        image_a = relation[
            "image_a"
        ]

        image_b = relation[
            "image_b"
        ]

        all_images.add(
            image_a
        )

        all_images.add(
            image_b
        )

    # --------------------------------------------------------
    # 根据根节点分组
    # --------------------------------------------------------

    for image in all_images:

        root = uf.find(
            image
        )

        groups[root].append(
            image
        )

    return groups


# ============================================================
# 构建图片关系索引
# ============================================================

def build_relation_index(relations):

    relation_index = defaultdict(
        list
    )

    for relation in relations:

        image_a = relation[
            "image_a"
        ]

        image_b = relation[
            "image_b"
        ]

        relation_index[
            frozenset(
                [image_a, image_b]
            )
        ].append(
            relation
        )

    return relation_index


# ============================================================
# 获取组内关系
# ============================================================

def get_group_relations(
    image_names,
    relations
):

    image_set = set(
        image_names
    )

    result = []

    for relation in relations:

        if (
            relation["image_a"]
            in image_set
            and
            relation["image_b"]
            in image_set
        ):

            result.append(
                relation
            )

    return result


# ============================================================
# 生成相似图片组
# ============================================================

def create_group_records(
    groups,
    relations
):

    records = []

    # --------------------------------------------------------
    # 按组大小排序
    #
    # 大组优先。
    # --------------------------------------------------------

    sorted_groups = sorted(
        groups.values(),
        key=lambda x: (
            -len(x),
            sorted(x)[0]
        )
    )

    for index, image_names in enumerate(
        sorted_groups,
        start=1
    ):

        image_names = sorted(
            image_names
        )

        group_relations = (
            get_group_relations(
                image_names,
                relations
            )
        )

        distances = [

            r["phash_distance"]

            for r in group_relations

            if isinstance(
                r["phash_distance"],
                int
            )

        ]

        high_count = sum(

            1

            for r in group_relations

            if r["relation"]
            == "高度相似"

        )

        review_count = sum(

            1

            for r in group_relations

            if r["relation"]
            == "需要人工复核"

        )

        if distances:

            min_distance = min(
                distances
            )

            max_distance = max(
                distances
            )

            average_distance = (
                sum(distances)
                / len(distances)
            )

        else:

            min_distance = None

            max_distance = None

            average_distance = None

        record = {

            "group_id":
                f"GROUP_{index:04d}",

            "image_count":
                len(image_names),

            "images":
                image_names,

            "relation_count":
                len(group_relations),

            "high_similarity_relations":
                high_count,

            "review_relations":
                review_count,

            "min_phash_distance":
                min_distance,

            "max_phash_distance":
                max_distance,

            "average_phash_distance":
                (
                    round(
                        average_distance,
                        2
                    )
                    if average_distance
                    is not None
                    else None
                ),

            "status":
                "待人工确认",

            "relations":
                group_relations

        }

        records.append(
            record
        )

    return records


# ============================================================
# 生成统计
# ============================================================

def create_summary(
    relations,
    group_records
):

    group_count = len(
        group_records
    )

    image_count = sum(

        record["image_count"]

        for record in group_records

    )

    size_2 = 0
    size_3_5 = 0
    size_6_10 = 0
    size_over_10 = 0

    for record in group_records:

        count = record[
            "image_count"
        ]

        if count == 2:

            size_2 += 1

        elif 3 <= count <= 5:

            size_3_5 += 1

        elif 6 <= count <= 10:

            size_6_10 += 1

        elif count > 10:

            size_over_10 += 1

    high_count = sum(

        1

        for r in relations

        if r["relation"]
        == "高度相似"

    )

    review_count = sum(

        1

        for r in relations

        if r["relation"]
        == "需要人工复核"

    )

    return {

        "total_similarity_relations":
            len(relations),

        "high_similarity_relations":
            high_count,

        "review_relations":
            review_count,

        "similarity_group_count":
            group_count,

        "images_in_similarity_groups":
            image_count,

        "group_size_2":
            size_2,

        "group_size_3_to_5":
            size_3_5,

        "group_size_6_to_10":
            size_6_10,

        "group_size_over_10":
            size_over_10,

        "include_review":
            INCLUDE_REVIEW,

        "finished_at":
            time.strftime(
                "%Y-%m-%d %H:%M:%S"
            )

    }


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
    print("pHash 相似图片分组分析")
    print("=" * 70)
    print()

    # --------------------------------------------------------
    # 检查目录
    # --------------------------------------------------------

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # --------------------------------------------------------
    # 读取关系
    # --------------------------------------------------------

    relations = load_relations()

    if not relations:

        print(
            "没有发现任何 pHash 相似关系。"
        )

        return

    # --------------------------------------------------------
    # 构建分组
    # --------------------------------------------------------

    groups = build_groups(
        relations
    )

    print(
        f"发现相似图片组："
        f"{len(groups)} 组"
    )

    print()

    # --------------------------------------------------------
    # 生成组记录
    # --------------------------------------------------------

    group_records = (
        create_group_records(
            groups,
            relations
        )
    )

    # --------------------------------------------------------
    # 保存主结果
    # --------------------------------------------------------

    result = {

        "group_count":
            len(group_records),

        "include_review":
            INCLUDE_REVIEW,

        "groups":
            group_records

    }

    save_json(
        GROUPS_FILE,
        result
    )

    # --------------------------------------------------------
    # 保存统计
    # --------------------------------------------------------

    summary = create_summary(
        relations,
        group_records
    )

    save_json(
        SUMMARY_FILE,
        summary
    )

    # ========================================================
    # 输出前20个最大的相似组
    # ========================================================

    print("=" * 70)
    print("最大的相似图片组")
    print("=" * 70)
    print()

    for record in group_records[:20]:

        print(
            f"{record['group_id']} "
            f"| "
            f"{record['image_count']} 张 "
            f"| "
            f"高度相似关系："
            f"{record['high_similarity_relations']} "
            f"| "
            f"复核关系："
            f"{record['review_relations']}"
        )

        for image_name in record[
            "images"
        ][:10]:

            print(
                f"    {image_name}"
            )

        if record[
            "image_count"
        ] > 10:

            print(
                "    ..."
            )

        print()

    # ========================================================
    # 最终统计
    # ========================================================

    print("=" * 70)
    print("pHash 相似图片分组完成")
    print("=" * 70)

    print(
        f"相似关系总数："
        f"{summary['total_similarity_relations']}"
    )

    print(
        f"高度相似关系："
        f"{summary['high_similarity_relations']}"
    )

    print(
        f"人工复核关系："
        f"{summary['review_relations']}"
    )

    print()

    print(
        f"相似图片组："
        f"{summary['similarity_group_count']}"
    )

    print(
        f"涉及图片数量："
        f"{summary['images_in_similarity_groups']}"
    )

    print()

    print(
        f"2张图片的组："
        f"{summary['group_size_2']}"
    )

    print(
        f"3～5张图片的组："
        f"{summary['group_size_3_to_5']}"
    )

    print(
        f"6～10张图片的组："
        f"{summary['group_size_6_to_10']}"
    )

    print(
        f"超过10张图片的组："
        f"{summary['group_size_over_10']}"
    )

    print()

    print(
        f"分组结果："
        f"{GROUPS_FILE}"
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
    