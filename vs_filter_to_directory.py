import xml.etree.ElementTree as ET
from pathlib import Path
import shutil
import argparse

NS = {"msb": "http://schemas.microsoft.com/developer/msbuild/2003"}

FILE_TAGS = {
    "ClCompile",
    "ClInclude",
    "None",
    "CustomBuild",
}

def prompt_if_none(value, message, default=None, cast=Path):
    if value is not None:
        return value

    prompt = message
    if default is not None:
        prompt += f" [{default}]"
    prompt += ": "

    entered = input(prompt).strip()
    if entered:
        entered = entered.strip("\"'")
        return cast(entered).expanduser().resolve()

    if default is not None:
        return cast(default).expanduser().resolve()

    return None


def main():
    parser = argparse.ArgumentParser(
        description="Export Visual Studio .vcxproj.filters layout as real directories (copy only)"
    )
    parser.add_argument("--project-root", type=Path)
    parser.add_argument("--filters", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--uncategorized", type=str)

    args = parser.parse_args()

    project_root = prompt_if_none(
        args.project_root,
        "Project root directory (.vcxproj location)",
        "."
    )

    filters_file = prompt_if_none(
        args.filters,
        ".vcxproj.filters file path"
    )

    export_root = prompt_if_none(
        args.output,
        "Output directory",
        "ExportedLayout"
    )

    uncategorized_name = (
        args.uncategorized
        if args.uncategorized
        else input("Uncategorized directory name [Uncategorized]: ").strip() or "Uncategorized"
    )

    uncategorized_dir = export_root / uncategorized_name
    uncategorized_dir.mkdir(parents=True, exist_ok=True)

    # --- XML 読み込み ---
    tree = ET.parse(filters_file)
    root = tree.getroot()

    # --- Filter 定義 → ディレクトリ作成 ---
    filters = set()
    for f in root.findall(".//msb:Filter", NS):
        name = f.attrib.get("Include")
        if name:
            filters.add(name)

    for f in filters:
        (export_root / Path(*f.split("\\"))).mkdir(parents=True, exist_ok=True)

    # --- ファイルコピー ---
    for tag in FILE_TAGS:
        for item in root.findall(f".//msb:{tag}", NS):
            include = item.attrib.get("Include")
            if not include:
                continue

            # Windows パス → OS 非依存 Path
            src = project_root / Path(*include.split("\\"))
            if not src.exists():
                print(f"[WARN] missing: {src}")
                continue

            filter_node = item.find("msb:Filter", NS)
            if filter_node is not None and filter_node.text:
                dst_dir = export_root / Path(*filter_node.text.split("\\"))
            else:
                dst_dir = uncategorized_dir

            dst_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst_dir / src.name)

    print("Export completed successfully.")


if __name__ == "__main__":
    main()
