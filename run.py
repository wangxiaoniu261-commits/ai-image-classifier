# -*- coding: utf-8 -*-
"""
AI图片自动分类工具 - 统一入口

使用方法：
    python run.py                  # 交互式菜单
    python run.py dedup            # 只运行去重流程
    python run.py classify         # 只运行AI分类
    python run.py archive          # 只运行归档整理
    python run.py all              # 运行完整流程
    python run.py review           # 启动人工复核工具
    python run.py check            # 检查分类完整性
"""

import subprocess
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent


# 各步骤脚本定义
STEPS = {
    "dedup": [
        ("第1步：SHA256 完全重复检测", "dedup_images.py"),
        ("第2步：pHash 视觉相似度检测", "dedup_phash.py"),
        ("第3步：相似图片分组分析", "analyze_phash_groups.py"),
        ("第4步：自动确认高度相似图片", "auto_confirm_phash.py"),
        ("第5步：生成最终去重清单", "finalize_dedup.py"),
    ],
    "classify": [
        ("第6步：AI智能分类（Qwen VL）", "run_classifier.py"),
    ],
    "archive": [
        ("第7步：安全复制分类照片", "copy_classified_safe.py"),
        ("第8步：最终分类整理", "organize_final_classification.py"),
        ("第9步：分类完整性检查", "check_classification_files.py"),
    ],
}


def run_script(script_name: str) -> bool:
    """运行单个脚本，返回是否成功"""
    script_path = PROJECT_DIR / script_name

    if not script_path.exists():
        print(f"\n[ERROR] 找不到脚本：{script_path}")
        return False

    print(f"\n{'=' * 70}")
    print(f"正在执行：{script_name}")
    print(f"{'=' * 70}\n")

    result = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(PROJECT_DIR),
    )

    return result.returncode == 0


def run_stage(stage_name: str) -> bool:
    """运行一个阶段的所有脚本"""
    if stage_name not in STEPS:
        print(f"[ERROR] 未知阶段：{stage_name}")
        print(f"可用阶段：{', '.join(STEPS.keys())}")
        return False

    scripts = STEPS[stage_name]

    for description, script_name in scripts:
        print(f"\n>>> {description}")

        if not run_script(script_name):
            print(f"\n[ERROR] {description} 执行失败，流程中断。")
            return False

    return True


def run_all() -> bool:
    """运行完整流程"""
    for stage_name in STEPS:
        if not run_stage(stage_name):
            return False

    print("\n" + "=" * 70)
    print("完整流程执行完毕！")
    print("=" * 70)
    return True


def run_review():
    """启动人工复核工具"""
    run_script("review_phash.py")


def run_check():
    """运行完整性检查"""
    run_script("check_classification_files.py")


def interactive_menu():
    """交互式菜单"""
    print()
    print("=" * 70)
    print("AI 图片自动分类工具")
    print("=" * 70)
    print()
    print("请选择要执行的操作：")
    print()
    print("  1. 运行完整流程（去重 → AI分类 → 归档）")
    print("  2. 只运行去重流程")
    print("  3. 只运行 AI 分类")
    print("  4. 只运行归档整理")
    print("  5. 启动人工复核工具")
    print("  6. 检查分类完整性")
    print("  0. 退出")
    print()

    choice = input("请输入编号 (0-6)：").strip()

    menu = {
        "1": lambda: run_all(),
        "2": lambda: run_stage("dedup"),
        "3": lambda: run_stage("classify"),
        "4": lambda: run_stage("archive"),
        "5": run_review,
        "6": run_check,
        "0": lambda: print("再见！"),
    }

    handler = menu.get(choice)

    if handler is None:
        print("无效选择，退出。")
        return

    handler()


def main():
    if len(sys.argv) < 2:
        interactive_menu()
        return

    command = sys.argv[1].lower()

    commands = {
        "all": run_all,
        "dedup": lambda: run_stage("dedup"),
        "classify": lambda: run_stage("classify"),
        "archive": lambda: run_stage("archive"),
        "review": run_review,
        "check": run_check,
    }

    handler = commands.get(command)

    if handler is None:
        print(f"未知命令：{command}")
        print(f"可用命令：{', '.join(commands.keys())}")
        print()
        print(__doc__)
        sys.exit(1)

    handler()


if __name__ == "__main__":
    main()
