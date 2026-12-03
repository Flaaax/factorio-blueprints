"""从 Factorio 蓝图本导出字符串生成仓库说明。"""

import base64
import json
import re
import zlib
from pathlib import Path


def read_book(path):
    exchange_string = path.read_text(encoding="utf-8-sig").strip()
    if not exchange_string.startswith("0"):
        raise ValueError("需要以 0 开头的 Factorio 蓝图交换字符串")
    data = json.loads(zlib.decompress(base64.b64decode(exchange_string[1:], validate=True)))
    if "blueprint_book" not in data:
        raise ValueError("导出字符串的根项目必须是蓝图本")
    return data["blueprint_book"]


def count_contents(book):
    books = blueprints = 0
    for entry in book.get("blueprints", []):
        if "blueprint_book" in entry:
            nested_books, nested_blueprints = count_contents(entry["blueprint_book"])
            books += 1 + nested_books
            blueprints += nested_blueprints
        elif "blueprint" in entry:
            blueprints += 1
    return books, blueprints


def display_name(item):
    name = item.get("label", "").replace("\r", " ").replace("\n", " ")
    return re.sub(r"([\\`*_{}\[\]()<>#+\-.!|&~])", r"\\\1", name) if name.strip() else "（未命名）"


def render_readme(book):
    version = book["version"]
    game_version = f"{version >> 48}.{(version >> 32) & 0xFFFF}"
    entries = book.get("blueprints", [])
    root_books = sum("blueprint_book" in entry for entry in entries)
    root_blueprints = sum("blueprint" in entry for entry in entries)
    total_books, total_blueprints = count_contents(book)
    lines = [
        "# Factorio 蓝图收藏",
        "",
        "[蓝图.txt](蓝图.txt) 保存可导入 Factorio 的蓝图本交换字符串。",
        "",
        f"- 对应游戏版本：Factorio {game_version}",
        f"- 蓝图本数量：根目录 {root_books} 个，含嵌套共 {total_books} 个",
        f"- 根目录蓝图数量：{root_blueprints} 张",
        f"- 递归蓝图总数：{total_blueprints} 张",
        "",
        "蓝图本计数从根蓝图本的内容开始。蓝图计数仅包含蓝图。",
        "",
        f"## 根目录 · {display_name(book)}",
        "",
        "按蓝图本中的槽位顺序列出。",
        "",
    ]
    for entry in sorted(entries, key=lambda entry: entry["index"]):
        for key, kind in (("blueprint_book", "蓝图本"), ("blueprint", "蓝图")):
            if key in entry:
                lines.append(f"- 槽位 {entry['index']} · {kind} · {display_name(entry[key])}")

    lines.extend([
        "",
        "## 更新规则",
        "",
        "更新 `蓝图.txt` 后运行 `python generate_readme.py`，并将重新生成的 `README.md` 一并提交。",
        "提交说明须附上对应游戏版本、蓝图本数量、根目录蓝图数量和带时区的 ISO 8601 时间戳。",
        "",
    ])
    return "\n".join(lines)


if __name__ == "__main__":
    repository = Path(__file__).resolve().parent
    root_book = read_book(repository / "蓝图.txt")
    (repository / "README.md").write_text(render_readme(root_book), encoding="utf-8", newline="\n")
