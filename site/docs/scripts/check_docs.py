# -*- coding: utf-8 -*-
# Notes: ==== Runtime ====

"""校验命令文档、官网清单和生成页之间的契约。"""

import argparse
import ast
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit


SCRIPT_ROOT = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_ROOT.parents[3]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sync_docs import (  # noqa: E402
    load_manifest,
    local_markdown_links,
    read_product_literals,
    resolve_roots,
    validate_publication,
)


SLASH_DOC = "docs/interactive-mode.md"
CLI_DOC = "docs/cli-usage.md"
SLASH_SOURCE = "frontends/tui/prompting/commands.py"
CLI_SOURCE = "frontends/cli/arguments.py"


def _literal_string(node: ast.AST, literals: dict[str, str]) -> str | None:
    """只解析注册表的字符串和元数据引用，不求值任意表达式。"""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "const":
        return literals[node.attr]
    if isinstance(node, ast.JoinedStr):
        parts: list[str] = []
        for part in node.values:
            if isinstance(part, ast.FormattedValue) and part.conversion == -1 and part.format_spec is None:
                part = part.value
            value = _literal_string(part, literals)
            if value is None:
                raise ValueError("unsupported expression in registered command")
            parts.append(value)
        return "".join(parts)
    return None


def _slash_command_names(source_root: Path) -> tuple[str, ...]:
    """从 TUI 命令注册表读取规范名称和可执行别名。"""
    source = source_root / SLASH_SOURCE
    if not source.exists():
        raise FileNotFoundError(f"slash command source not found: {source}")

    tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
    literals = read_product_literals(source_root)
    names: list[str] = []

    for node in ast.walk(tree):
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue

        target_nodes = (
            node.targets
            if isinstance(node, ast.Assign)
            else (node.target,)
        )
        if not any(
            isinstance(target, ast.Name) and target.id == "TUI_COMMANDS"
            for target in target_nodes
        ):
            continue

        value = node.value
        if not isinstance(value, ast.Tuple):
            continue

        for item in value.elts:
            if not isinstance(item, ast.Call) or len(item.args) < 2:
                continue

            command = _literal_string(item.args[1], literals)
            if command:
                names.append(command)

            for keyword in item.keywords:
                if keyword.arg != "aliases" or not isinstance(keyword.value, ast.Tuple):
                    continue
                names.extend(
                    alias
                    for alias_node in keyword.value.elts
                    if (alias := _literal_string(alias_node, literals))
                )

        break

    if not names:
        raise ValueError(f"no TUI commands found in {source}")
    return tuple(dict.fromkeys(names))


def _cli_command_paths(source_root: Path) -> tuple[str, ...]:
    """从 CLI parser 的静态注册字典读取命令层级。

    文档同步任务不应导入应用运行时。CLI parser 的导入链会加载配置、MCP
    和其他可选依赖，因此这里只解析 `command_parsers` 的 AST。
    """
    source = source_root / CLI_SOURCE
    literals = read_product_literals(source_root)
    if not source.exists():
        raise FileNotFoundError(f"CLI command source not found: {source}")

    tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            targets = node.targets
            value = node.value
        elif isinstance(node, ast.AnnAssign):
            targets = (node.target,)
            value = node.value
        else:
            continue
        if not any(
            isinstance(target, ast.Name) and target.id == "command_parsers"
            for target in targets
        ):
            continue
        if not isinstance(value, ast.Dict):
            break

        paths: list[str] = []
        for key in value.keys:
            if not isinstance(key, ast.Tuple):
                continue
            parts = tuple(
                value
                for item in key.elts
                if (value := _literal_string(item, literals)) is not None
            )
            if len(parts) != len(key.elts) or parts == ("e",):
                continue
            paths.append(" ".join((literals["APP_NAME"], *parts)))
        if paths:
            return tuple(paths)
        break

    raise ValueError(f"no CLI command registry found in {source}")


def _missing_tokens(document: Path, tokens: tuple[str, ...]) -> tuple[str, ...]:
    """返回文档中缺失的命令文本。"""
    text = document.read_text(encoding="utf-8")
    return tuple(token for token in tokens if token not in text)


def _validate_manifest(source_root: Path, site_root: Path) -> list[str]:
    """校验发布清单完整性、源文件及正文链接目标。"""
    entries = load_manifest(site_root)
    return list(validate_publication(source_root, entries))


def _validate_generated_pages(site_root: Path) -> list[str]:
    """校验生成页存在且正文地址指向已生成的页面。"""
    target_root = site_root / "src" / "content" / "docs" / "generated"
    errors: list[str] = []
    entries = load_manifest(site_root)

    for entry in entries:
        target = target_root / entry.target
        if not target.exists():
            errors.append(f"generated page missing: {entry.target}")

    if not target_root.exists():
        return errors

    for page in target_root.glob("*.md"):
        text = page.read_text(encoding="utf-8")
        for path in local_markdown_links(text):
            target = page.parent / path
            if not target.exists():
                errors.append(
                    f"broken generated link: {page.name} -> {path}"
                )
        for path in re.findall(r"\]\((/generated/[^\s)]+)\)", text):
            route = urlsplit(path).path
            target = target_root / f"{route.removeprefix('/generated/').rstrip('/')}.md"
            if not target.is_file():
                errors.append(f"broken generated route: {page.name} -> {path}")

    return errors


def validate(*, generated: bool = False) -> tuple[str, ...]:
    """执行命令覆盖、manifest 和可选生成页校验。"""
    source_root, site_root = resolve_roots()
    errors = _validate_manifest(source_root, site_root)

    slash_doc = source_root / SLASH_DOC
    cli_doc = source_root / CLI_DOC

    missing_slash = _missing_tokens(slash_doc, _slash_command_names(source_root))
    errors.extend(f"slash command missing from {SLASH_DOC}: {name}" for name in missing_slash)

    missing_cli = _missing_tokens(cli_doc, _cli_command_paths(source_root))
    errors.extend(f"CLI command missing from {CLI_DOC}: {name}" for name in missing_cli)

    if generated:
        errors.extend(_validate_generated_pages(site_root))

    return tuple(errors)


def main() -> int:
    """运行文档校验并输出可操作的失败原因。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--generated",
        action="store_true",
        help="同时校验 src/content/docs/generated 中的页面和内部链接",
    )
    arguments = parser.parse_args()

    errors = validate(generated=arguments.generated)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1

    suffix = " and generated pages" if arguments.generated else ""
    print(f"documentation contract ok for commands, manifest and source links{suffix}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
