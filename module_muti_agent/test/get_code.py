#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
from datetime import datetime

# ================= 配置区域 =================
# 帮我看agent_sse_api的代码 中涉及到的get_graph_app()
# 我希望程序运行的时候 就初始每个agent 而不是每次调用或者第一次调用的时候才初始化

# 1. 这里改为列表，可以放多个目录
SOURCE_DIRS = [
    r"D:\lyh\code_space\admin-backend\module_muti_agent\api",
    r"D:\lyh\code_space\admin-backend\module_muti_agent\agents",
    r"D:\lyh\code_space\admin-backend\module_muti_agent\service",
    # r"D:\lyh\code_space\admin-backend\module_muti_agent\test\streamlit"
]

# 2. 输出文件路径
# (这里默认存在第一个目录下面，你也可以直接写死一个绝对路径，比如 r"D:\output.txt")
OUT_FILE = os.path.join(SOURCE_DIRS[0], "combined_nodes.txt")

# ===========================================

def main():
    # 用于收集所有文件的列表，格式: (显示用的路径标识, 绝对路径)
    py_files = []

    print(f"[-] 准备扫描 {len(SOURCE_DIRS)} 个目录...")

    for target_dir in SOURCE_DIRS:
        if not os.path.isdir(target_dir):
            print(f"[WARN] 目录不存在，跳过：{target_dir}")
            continue

        # 递归遍历当前 target_dir
        for root, dirs, files in os.walk(target_dir):
            for f in files:
                if not f.endswith(".py"):
                    continue
                
                fpath = os.path.join(root, f)

                # 避免把输出文件自己再写进去
                if os.path.abspath(fpath) == os.path.abspath(OUT_FILE):
                    continue

                # 计算相对路径
                rel_path = os.path.relpath(fpath, target_dir)
                
                # 为了区分不同目录下的同名文件，我们在显示路径前加上目录名
                # 例如: [api] views.py
                dir_name = os.path.basename(target_dir)
                display_path = f"[{dir_name}] {rel_path}"
                
                py_files.append((display_path, fpath))

    # 按路径排序，结构更清晰
    py_files.sort(key=lambda x: x[0])

    if not py_files:
        print("[WARN] 没有找到任何 .py 文件。")
        return

    # 准备文件头
    header = [
        "# ================================================",
        "# Combined Python Sources (nodes)",
        f"# Generated at: {datetime.now().isoformat(timespec='seconds')}",
        f"# Total files: {len(py_files)}",
        "# Scanned Directories:",
    ]
    # 把扫描的目录也列在头部注释里
    for d in SOURCE_DIRS:
        header.append(f"#  - {d}")
    header.append("# ================================================\n")

    written = 0
    try:
        with open(OUT_FILE, "w", encoding="utf-8", errors="replace") as out:
            out.write("\n".join(header))

            for display_path, fpath in py_files:
                try:
                    with open(fpath, "r", encoding="utf-8", errors="replace") as fp:
                        content = fp.read()
                except Exception as e:
                    out.write(f"\n# === FILE: {display_path} (READ ERROR: {e}) ===\n")
                    continue

                out.write(f"\n# === FILE: {display_path} ===\n")
                out.write(content.rstrip() + "\n")
                written += 1
                
        print(f"[OK] 已成功合并 {written} 个文件")
        print(f"[OK] 输出文件位置: {OUT_FILE}")

    except Exception as e:
        print(f"[ERROR] 写入输出文件失败: {e}")

if __name__ == "__main__":
    main()