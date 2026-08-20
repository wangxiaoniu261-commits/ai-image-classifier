import json
from pathlib import Path


RULE_FILE = Path("rules/categories.json")


def load_categories():
    with open(RULE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def classify(data):
    """
    第一版图片分类规则：

    01_设计意向
    02_材料产品
    03_施工现场
    04_设计图纸
    05_文字说明
    99_待确认

    只有设计意向进一步区分空间。
    """

    categories = load_categories()["categories"]

    category = str(data.get("category", "")).strip()
    subcategory = str(data.get("subcategory", "")).strip()

    image_type = str(data.get("image_type", "")).strip()

    # -------------------------
    # 一级分类映射
    # -------------------------

    if (
        "设计" in category
        or "案例" in category
        or "室内" in category
    ):
        final_category = "01_设计意向"

    elif (
        "材料" in category
        or "产品" in category
    ):
        final_category = "02_材料产品"

    elif (
        "施工" in category
        or "拆除" in category
        or "工程" in category
    ):
        final_category = "03_施工现场"

    elif (
        "图纸" in category
        or "施工图" in category
    ):
        final_category = "04_设计图纸"

    elif (
        "文字" in category
        or "说明" in category
        or "参考" in category
    ):
        final_category = "05_文字说明"

    else:
        # 根据图片类型再次判断
        if "图纸" in image_type:
            final_category = "04_设计图纸"

        elif "施工" in image_type:
            final_category = "03_施工现场"

        elif (
            "材料" in image_type
            or "产品" in image_type
        ):
            final_category = "02_材料产品"

        else:
            final_category = "99_待确认"

    # -------------------------
    # 设计意向 → 空间
    # -------------------------

    if final_category == "01_设计意向":

        space_text = " ".join(
            data.get("space", [])
            if isinstance(data.get("space"), list)
            else [str(data.get("space", ""))]
        )

        spaces = categories["01_设计意向"]

        matched_space = None

        for space in spaces:

            if space == "其他空间":
                continue

            if space in space_text:
                matched_space = space
                break

        if matched_space is None:
            matched_space = "其他空间"

        final_subcategory = matched_space

    else:
        final_subcategory = ""

    return {
        "category": final_category,
        "subcategory": final_subcategory
    }