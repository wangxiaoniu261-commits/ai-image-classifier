# -*- coding: utf-8 -*-

import json
import shutil
from pathlib import Path


# ============================================================
# 基础路径
# ============================================================

INPUT_DIR = Path("input")
QWEN_DIR = Path("output/qwen_test")
OUTPUT_DIR = Path("output")


# ============================================================
# 分类目录
# ============================================================

CATEGORY_DIRS = {
    "01_设计意向": [
        "客厅",
        "卧室",
        "厨房",
        "卫生间",
        "餐厅",
        "玄关",
        "阳台",
        "书房",
        "户外",
        "其他空间",
    ],
    "02_材料产品": [],
    "03_施工现场": [],
    "04_设计图纸": [],
    "05_文字说明": [],
    "99_待确认": [],
}


# ============================================================
# 创建目录
# ============================================================

def create_directories():

    for category, subcategories in CATEGORY_DIRS.items():

        category_path = OUTPUT_DIR / category
        category_path.mkdir(parents=True, exist_ok=True)

        for subcategory in subcategories:

            (
                category_path / subcategory
            ).mkdir(
                parents=True,
                exist_ok=True,
            )


# ============================================================
# 文本标准化
# ============================================================

def text(value):

    if value is None:
        return ""

    if isinstance(value, list):
        return " ".join(
            str(x) for x in value
        ).lower()

    return str(value).lower()


def combined_text(data):

    fields = [
        "image_type",
        "main_content",
        "category",
        "subcategory",
        "archive_recommendation",
        "archive_reason",
        "construction_stage",
        "materials",
        "design_elements",
        "important_text",
        "keywords",
        "summary",
    ]

    return " ".join(
        text(data.get(field))
        for field in fields
    )


# ============================================================
# 获取原图
# ============================================================

def find_source_image(source_file):

    if not source_file:
        return None

    path = INPUT_DIR / source_file

    if path.exists():
        return path

    return None


# ============================================================
# 获取空间
# ============================================================

def get_space(data):

    value = data.get("space")

    if isinstance(value, list):

        if not value:
            return ""

        value = value[0]

    if not value:
        return ""

    value = str(value).strip()

    mapping = {
        "客厅": "客厅",
        "卧室": "卧室",
        "主卧": "卧室",
        "次卧": "卧室",
        "厨房": "厨房",
        "卫生间": "卫生间",
        "洗手间": "卫生间",
        "浴室": "卫生间",
        "厕所": "卫生间",
        "餐厅": "餐厅",
        "玄关": "玄关",
        "门厅": "玄关",
        "阳台": "阳台",
        "露台": "阳台",
        "书房": "书房",
        "庭院": "户外",
        "花园": "户外",
        "户外": "户外",
    }

    return mapping.get(value, "")


# ============================================================
# 1. 文字说明
# ============================================================

def is_text_description(data):

    image_type = text(
        data.get("image_type")
    )

    category = text(
        data.get("category")
    )

    main_content = text(
        data.get("main_content")
    )

    combined = " ".join(
        [
            image_type,
            category,
            main_content,
        ]
    )

    keywords = [
        "文字截图",
        "文字说明",
        "说明文字",
        "文章截图",
        "知识截图",
        "教程截图",
        "经验分享",
        "装修经验",
        "技术文章",
        "设计观点",
        "评论截图",
        "聊天截图",
        "对话截图",
        "小红书截图",
        "公众号截图",
        "产品说明书",
        "说明书",
        "规范截图",
        "工艺说明",
        "施工说明",
    ]

    for keyword in keywords:

        if keyword in combined:
            return True

    # category 已经明确是文字资料
    if category in {
        "文字说明",
        "参考资料",
    }:

        # 参考资料如果本身是空间案例，不在这里截断
        if get_space(data):
            return False

        return True

    return False


# ============================================================
# 2. 施工现场
# ============================================================

def is_construction(data):

    category = text(
        data.get("category")
    )

    image_type = text(
        data.get("image_type")
    )

    stage = text(
        data.get("construction_stage")
    )

    main_content = text(
        data.get("main_content")
    )

    combined = " ".join(
        [
            category,
            image_type,
            stage,
            main_content,
        ]
    )

    keywords = [
        "施工现场",
        "施工过程",
        "施工",
        "拆除",
        "水电施工",
        "泥瓦施工",
        "木工施工",
        "油漆施工",
        "安装施工",
        "吊顶施工",
        "砌墙",
        "拆墙",
        "铺砖",
        "刷墙",
        "布线",
        "开槽",
        "打孔",
        "现场施工",
    ]

    for keyword in keywords:

        if keyword in combined:
            return True

    if category in {
        "施工过程",
        "施工现场",
    }:
        return True

    return False


# ============================================================
# 3. 设计图纸
# ============================================================

def is_drawing(data):

    category = text(
        data.get("category")
    )

    image_type = text(
        data.get("image_type")
    )

    main_content = text(
        data.get("main_content")
    )

    combined = " ".join(
        [
            category,
            image_type,
            main_content,
        ]
    )

    keywords = [
        "施工图",
        "设计图",
        "图纸",
        "平面图",
        "立面图",
        "剖面图",
        "节点图",
        "柜体图",
        "水电图",
        "cad",
        "cad图",
        "户型图",
        "布置图",
        "设备图",
        "详图",
        "工程图",
    ]

    for keyword in keywords:

        if keyword in combined:
            return True

    if category in {
        "图纸",
        "设计图纸",
    }:
        return True

    return False


# ============================================================
# 4. 判断是否是“完整空间”
# ============================================================

def has_space_scene(data):

    space = get_space(data)

    if not space:
        return False

    image_type = text(
        data.get("image_type")
    )

    main_content = text(
        data.get("main_content")
    )

    category = text(
        data.get("category")
    )

    combined = " ".join(
        [
            image_type,
            main_content,
            category,
        ]
    )

    # 明确属于空间/案例/设计
    scene_keywords = [
        "室内设计",
        "设计案例",
        "装修案例",
        "空间设计",
        "室内空间",
        "案例实拍",
        "空间实拍",
        "效果图",
        "家居设计",
        "装修效果",
        "客厅",
        "卧室",
        "厨房",
        "卫生间",
        "餐厅",
        "玄关",
        "阳台",
        "书房",
    ]

    for keyword in scene_keywords:

        if keyword in combined:
            return True

    # 如果模型明确给出了空间，
    # 且不是明显的产品照片，也认为可能是空间资料
    if image_type in {
        "室内设计案例",
        "案例实拍",
        "效果图",
        "空间照片",
        "室内照片",
    }:
        return True

    return False


# ============================================================
# 5. 判断是否是“单独产品”
# ============================================================

def is_single_product(data):

    category = text(
        data.get("category")
    )

    subcategory = text(
        data.get("subcategory")
    )

    image_type = text(
        data.get("image_type")
    )

    main_content = text(
        data.get("main_content")
    )

    archive = text(
        data.get("archive_recommendation")
    )

    combined = " ".join(
        [
            category,
            subcategory,
            image_type,
            main_content,
            archive,
        ]
    )

    # 明确产品类别
    if category in {
        "产品",
        "材料",
        "材料产品",
    }:
        return True

    product_keywords = [
        "水龙头",
        "水槽",
        "花洒",
        "马桶",
        "浴缸",
        "浴室柜",
        "瓷砖",
        "地砖",
        "墙砖",
        "石材",
        "地板",
        "木地板",
        "木饰面",
        "灯具",
        "吊灯",
        "壁灯",
        "射灯",
        "家具",
        "沙发",
        "餐桌",
        "餐椅",
        "床",
        "床头柜",
        "衣柜",
        "橱柜",
        "门窗",
        "门锁",
        "五金",
        "五金件",
        "插座",
        "开关",
        "电器",
        "冰箱",
        "洗衣机",
        "油烟机",
        "燃气灶",
        "家电",
    ]

    # 关键：
    # 如果图片已经明确是完整空间，
    # 产品关键词不能直接把它抢走
    if has_space_scene(data):

        return False

    for keyword in product_keywords:

        if keyword in combined:
            return True

    return False


# ============================================================
# 6. 普通生活照片
# ============================================================

def is_normal_life_photo(data):

    image_type = text(
        data.get("image_type")
    )

    if image_type in {
        "普通生活照片",
        "生活照片",
        "普通照片",
    }:
        return True

    return False


# ============================================================
# 核心分类
# ============================================================

def classify(data):

    # --------------------------------------------------------
    # 第一优先级：施工现场
    # --------------------------------------------------------

    if is_construction(data):

        return (
            "03_施工现场",
            "",
        )

    # --------------------------------------------------------
    # 第二优先级：设计图纸
    # --------------------------------------------------------

    if is_drawing(data):

        return (
            "04_设计图纸",
            "",
        )

    # --------------------------------------------------------
    # 第三优先级：完整空间场景
    #
    # 这一条现在排在产品前面
    # --------------------------------------------------------

    if has_space_scene(data):

        space = get_space(data)

        if space:

            return (
                "01_设计意向",
                space,
            )

        return (
            "01_设计意向",
            "其他空间",
        )

    # --------------------------------------------------------
    # 第四优先级：文字说明
    # --------------------------------------------------------

    if is_text_description(data):

        return (
            "05_文字说明",
            "",
        )

    # --------------------------------------------------------
    # 第五优先级：单独产品/材料
    # --------------------------------------------------------

    if is_single_product(data):

        return (
            "02_材料产品",
            "",
        )

    # --------------------------------------------------------
    # 第六优先级：普通生活照片
    # --------------------------------------------------------

    if is_normal_life_photo(data):

        return (
            "99_待确认",
            "",
        )

    # --------------------------------------------------------
    # 最后
    # --------------------------------------------------------

    return (
        "99_待确认",
        "",
    )


# ============================================================
# 复制图片
# ============================================================

def copy_image(
    source_path,
    category,
    subcategory,
):

    if subcategory:

        target_dir = (
            OUTPUT_DIR
            / category
            / subcategory
        )

    else:

        target_dir = (
            OUTPUT_DIR
            / category
        )

    target_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    target_path = (
        target_dir
        / source_path.name
    )

    if target_path.exists():

        return False, target_path

    shutil.copy2(
        source_path,
        target_path,
    )

    return True, target_path


# ============================================================
# 主程序
# ============================================================

def main():

    print()
    print("=" * 70)
    print("装修图片 AI 分类整理程序 V2")
    print("=" * 70)
    print()

    create_directories()

    json_files = sorted(
        QWEN_DIR.glob("*.json")
    )

    json_files = [
        p
        for p in json_files
        if p.name != "processing_summary.json"
    ]

    print(
        f"JSON总数：{len(json_files)}"
    )

    if not json_files:

        print(
            "没有找到 Qwen 分析结果。"
        )

        return

    valid_json = 0
    copied = 0
    existed = 0
    missing = 0
    errors = 0

    statistics = {}

    # ========================================================
    # 开始
    # ========================================================

    for index, json_path in enumerate(
        json_files,
        start=1,
    ):

        try:

            with open(
                json_path,
                "r",
                encoding="utf-8",
            ) as f:

                data = json.load(f)

            if not isinstance(
                data,
                dict,
            ):
                errors += 1
                continue

            valid_json += 1

            source_file = data.get(
                "source_file"
            )

            source_path = find_source_image(
                source_file
            )

            if source_path is None:

                print(
                    f"[MISSING] {source_file}"
                )

                missing += 1

                continue

            # ------------------------------------------------
            # 分类
            # ------------------------------------------------

            category, subcategory = classify(
                data
            )

            # ------------------------------------------------
            # 复制
            # ------------------------------------------------

            copied_now, target_path = copy_image(
                source_path,
                category,
                subcategory,
            )

            if subcategory:

                stat_key = (
                    f"{category}\\{subcategory}"
                )

            else:

                stat_key = category

            statistics[stat_key] = (
                statistics.get(
                    stat_key,
                    0,
                )
                + 1
            )

            if copied_now:

                copied += 1

                print(
                    f"[{index}/{len(json_files)}] "
                    f"{source_file}"
                    f" → "
                    f"{stat_key}"
                )

            else:

                existed += 1

        except Exception as e:

            errors += 1

            print(
                f"[ERROR] "
                f"{json_path.name}: {e}"
            )

    # ========================================================
    # 统计
    # ========================================================

    print()
    print("=" * 70)

    print(
        f"JSON总数：{len(json_files)}"
    )

    print(
        f"有效JSON：{valid_json}"
    )

    print(
        f"成功复制：{copied}"
    )

    print(
        f"目标已存在：{existed}"
    )

    print(
        f"找不到原图片：{missing}"
    )

    print(
        f"处理错误：{errors}"
    )

    print()

    print(
        "最终分类统计："
    )

    for key in sorted(statistics):

        print(
            f"  {key}："
            f"{statistics[key]}"
        )

    print()

    print(
        f"分类图片目录：{OUTPUT_DIR}"
    )

    print("=" * 70)


# ============================================================
# 程序入口
# ============================================================

if __name__ == "__main__":
    main()