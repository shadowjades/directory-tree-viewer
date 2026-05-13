#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
目录树查看器 — 本地桌面应用
============================
依赖：仅使用 Python 标准库（os, tkinter, threading）
无需安装任何第三方包，双击即可运行。

运行方式：
    python directory_tree_viewer.py
    或直接双击（需关联 .py 文件到 Python）
"""

import os
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import threading


# ── 核心逻辑：递归遍历目录树 ──────────────────────────────────────────────

def build_tree_lines(root_dir, warnings=None):
    """
    递归遍历 root_dir，返回树形文本行列表和警告列表。
    - 文件夹优先于文件
    - 同层按名称排序（不区分大小写）
    - 隐藏文件/文件夹（名称以 '.' 开头）默认跳过
    - 权限不足时静默跳过，将路径加入 warnings
    """
    lines = []
    if warnings is None:
        warnings = []

    # 用列表收集条目，方便排序
    try:
        entries = os.listdir(root_dir)
    except PermissionError:
        warnings.append(f"⚠️ 无法访问：{root_dir}")
        return lines
    except OSError as e:
        warnings.append(f"⚠️ 无法访问：{root_dir}（{e}）")
        return lines

    # 过滤隐藏文件
    entries = [e for e in entries if not e.startswith('.')]

    # 分类并排序
    dirs = []
    files = []
    for entry in entries:
        full = os.path.join(root_dir, entry)
        # 路径可能无法访问（如已删除的符号链接），用 try 保护
        try:
            is_dir = os.path.isdir(full)
        except OSError:
            continue  # 不可访问的条目直接跳过
        if is_dir:
            dirs.append(entry)
        else:
            files.append(entry)

    dirs.sort(key=str.lower)
    files.sort(key=str.lower)
    sorted_entries = dirs + files

    for i, entry in enumerate(sorted_entries):
        full = os.path.join(root_dir, entry)
        try:
            is_dir = os.path.isdir(full)
        except OSError:
            continue

        is_last = (i == len(sorted_entries) - 1)
        prefix_branch = '└─' if is_last else '├─'

        if is_dir:
            lines.append(f"{prefix_branch} 📁 {entry}")
            # 递归进入子目录
            sub_lines = build_tree_lines(full, warnings)
            indent = '   ' if is_last else '│  '
            for sub_line in sub_lines:
                lines.append(f"{indent}{sub_line}")
        else:
            lines.append(f"{prefix_branch} 📄 {entry}")

    return lines


def generate_tree(root_dir):
    """
    生成完整树形文本，返回 (tree_text, warnings_list)。
    """
    folder_name = os.path.basename(root_dir) or root_dir
    warnings = []
    lines = [f"📁 {folder_name}"]
    child_lines = build_tree_lines(root_dir, warnings)
    lines.extend(child_lines)
    if not child_lines:
        lines.append("（文件夹为空）")
    return '\n'.join(lines), warnings


# ── GUI 主窗口 ───────────────────────────────────────────────────────────

class DirectoryTreeApp:
    """目录树查看器主窗口"""

    def __init__(self, root):
        self.root = root
        self.root.title("目录树查看器")
        self.root.geometry("800x600")
        self.root.minsize(600, 400)

        self.current_folder = None
        self.tree_text = ""

        self._build_ui()

    # ── 界面构建 ─────────────────────────────────────────────────────

    def _build_ui(self):
        # ---- 顶部工具栏 ----
        toolbar = tk.Frame(self.root)
        toolbar.pack(fill=tk.X, padx=8, pady=(8, 4))

        tk.Label(toolbar, text="选择文件夹并生成目录树").pack(side=tk.LEFT)

        # ---- 中间：文件夹选择行 ----
        select_frame = tk.Frame(self.root)
        select_frame.pack(fill=tk.X, padx=8, pady=4)

        self.folder_path_var = tk.StringVar()
        self.folder_entry = tk.Entry(
            select_frame,
            textvariable=self.folder_path_var,
            state='readonly',
            width=60,
        )
        self.folder_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))

        self.select_btn = tk.Button(
            select_frame,
            text="📂 选择文件夹",
            command=self._on_select_folder,
        )
        self.select_btn.pack(side=tk.LEFT, padx=2)

        self.generate_btn = tk.Button(
            select_frame,
            text="🔄 生成目录树",
            command=self._on_generate,
            state=tk.DISABLED,
        )
        self.generate_btn.pack(side=tk.LEFT, padx=2)

        # ---- 状态标签 ----
        self.status_var = tk.StringVar()
        self.status_label = tk.Label(
            self.root,
            textvariable=self.status_var,
            fg='gray',
        )
        self.status_label.pack(fill=tk.X, padx=8, pady=(0, 4))

        # ---- 树形文本显示区 ----
        self.text_area = scrolledtext.ScrolledText(
            self.root,
            wrap=tk.NONE,       # 文本不自动换行，需要时用水平滚动
            font=('Consolas', 10),
            spacing2=0,
        )
        self.text_area.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 4))

        # ---- 底部按钮栏 ----
        bottom_frame = tk.Frame(self.root)
        bottom_frame.pack(fill=tk.X, padx=8, pady=(0, 8))

        self.copy_btn = tk.Button(
            bottom_frame,
            text="📋 复制到剪贴板",
            command=self._on_copy,
            state=tk.DISABLED,
        )
        self.copy_btn.pack(side=tk.LEFT, padx=2)

        self.export_btn = tk.Button(
            bottom_frame,
            text="💾 导出为 TXT",
            command=self._on_export,
            state=tk.DISABLED,
        )
        self.export_btn.pack(side=tk.LEFT, padx=2)

        # 可点击的 GitHub 风格的响应区域悬停颜色（可选，仅作装饰）
        # ...

    # ── 事件处理 ─────────────────────────────────────────────────────

    def _on_select_folder(self):
        """选择文件夹后自动生成目录树"""
        folder = filedialog.askdirectory(title="请选择文件夹")
        if not folder:
            return
        self.current_folder = folder
        self.folder_path_var.set(folder)
        self._on_generate()

    def _on_generate(self):
        """启动后台线程生成目录树，避免界面假死"""
        folder = self.current_folder
        if not folder:
            return

        # 禁用控件
        self._set_ui_state(tk.DISABLED)
        self.status_var.set("正在解析，请稍候…")
        self.text_area.delete('1.0', tk.END)
        self.text_area.insert('1.0', "正在解析，请稍候…\n")
        self.root.update_idletasks()

        # 在后台线程中进行 I/O 密集操作
        def worker():
            tree_str, warnings = generate_tree(folder)
            # 回到主线程更新 UI
            self.root.after(0, lambda: self._on_generate_done(tree_str, warnings))

        threading.Thread(target=worker, daemon=True).start()

    def _on_generate_done(self, tree_str, warnings):
        """生成完成后的 UI 更新（在主线程执行）"""
        self.tree_text = tree_str

        # 显示树形结构
        self.text_area.delete('1.0', tk.END)
        self.text_area.insert('1.0', tree_str)

        # 恢复控件状态
        has_content = bool(tree_str.strip())
        if has_content:
            self.copy_btn.config(state=tk.NORMAL)
            self.export_btn.config(state=tk.NORMAL)
        else:
            self.copy_btn.config(state=tk.DISABLED)
            self.export_btn.config(state=tk.DISABLED)

        self.select_btn.config(state=tk.NORMAL)
        self.generate_btn.config(state=tk.NORMAL)

        # 状态消息（含警告）
        if warnings:
            status = "; ".join(warnings)
            self.status_var.set(status)
            self.status_label.config(fg='orange')
        elif "文件夹为空" in tree_str:
            self.status_var.set("文件夹为空，无内容可展示。")
            self.status_label.config(fg='gray')
        else:
            line_count = tree_str.count('\n') + 1
            self.status_var.set(f"✅ 生成完毕，共 {line_count} 行。")
            self.status_label.config(fg='green')

    def _on_copy(self):
        """复制树形文本到剪贴板"""
        if not self.tree_text:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(self.tree_text)
        self.status_var.set("✅ 已复制到剪贴板")
        self.status_label.config(fg='green')
        # 在 3 秒后恢复之前的状态消息
        self.root.after(3000, lambda: self.status_var.set(""))

    def _on_export(self):
        """导出为 TXT 文件"""
        if not self.tree_text:
            return

        # 默认文件名
        folder_name = os.path.basename(self.current_folder.rstrip(os.sep)) or "untitled"
        default_name = f"目录树_{folder_name}.txt"

        file_path = filedialog.asksaveasfilename(
            title="导出目录树为 TXT",
            defaultextension=".txt",
            initialfile=default_name,
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")],
        )
        if not file_path:
            return

        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(self.tree_text)
            self.status_var.set(f"✅ 已导出到：{file_path}")
            self.status_label.config(fg='green')
        except OSError as e:
            messagebox.showerror("导出失败", f"无法写入文件：\n{e}")

    # ── 辅助方法 ─────────────────────────────────────────────────────

    def _set_ui_state(self, state):
        """统一设置控件启用/禁用状态"""
        self.select_btn.config(state=state)
        self.generate_btn.config(state=state)
        self.copy_btn.config(state=state)
        self.export_btn.config(state=state)


# ── 程序入口 ─────────────────────────────────────────────────────────────

def main():
    root = tk.Tk()
    app = DirectoryTreeApp(root)
    root.mainloop()


if __name__ == '__main__':
    main()
