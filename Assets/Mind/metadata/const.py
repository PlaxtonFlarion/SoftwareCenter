# -*- coding: utf-8 -*-
# Notes: ==== Runtime ====

# 展示元数据供客户端和发布工具读取，官网在无客户端依赖时解析字面量。
APP_DESC    = r"Mind"
APP_CN      = r"代理思维"
APP_VERSION = r"1.3.2"
APP_YEAR    = r"2026"
APP_LICENSE = r"Proprietary License"
if (
    not APP_DESC.strip() or APP_DESC != APP_DESC.strip()
    or APP_DESC.endswith(".") or not APP_DESC.isprintable()
    or any(char in APP_DESC for char in "\\/:*?\"<>|{}[]")
):
    raise ValueError("显示名必须是可用于应用包文件名的纯文本")
if not APP_CN.strip() or not APP_CN.isprintable() or any(char in APP_CN for char in "[]"):
    raise ValueError("中文显示名必须为非空纯文本")

CHARSET     = r"UTF-8"
IGNORE      = r"ignore"

AUTHOR  = r"AceKeppel"
EMAIL   = r"AceKeppel@outlook.com"
APP_URL = r"https://github.com/PlaxtonFlarion/SoftwareCenter"

# 既有命令、存储命名空间、协议注册名与发布主体独立于显示名。
APP_ITEM = "ProxyMind"
APP_NAME = "mind"
SERVICE_NAME = "Mind"
PUBLISHER = "Mind Technologies Inc."
WINDOWS_ENGINE = "MindEngine"
MACOS_BUNDLE_ID = "Mind"
WINDOWS_ICON = "schematic/resources/icons/app_windows_icn.ico"
MACOS_ICON = "schematic/resources/images/macos/app_macos_icn.png"

COPYRIGHT = f"Copyright (C) {APP_YEAR} {APP_DESC}. All rights reserved."

DECLARE = f"""\
[bold][bold #00D7AF]>>> {APP_DESC} :: {APP_CN} <<<[/]
[bold #FF8787]Copyright (C)[/] {APP_YEAR} {APP_DESC}. All rights reserved.
Version [bold #FFD75F]{APP_VERSION}[/] :: Licensed software. Authorization required.
{'-' * 59}
"""

LIC_FILE        = f"{APP_NAME}_signature.lic"
SCHEMATIC       = r"schematic"
SUPPORTS        = r"supports"
STRUCTURE       = r"Structure"
SRC_OPERA_PLACE = "Mind_Mix"
SRC_TOTAL_PLACE = "Mind_Report"
PREF            = f"{APP_NAME}_pref.json"
R_TOTAL_TAG     = r"PM"
R_COLLECTION    = "Mind_Collection"
R_RECOVERY      = "Mind_Recovery"
R_LOG_FILE      = f"{APP_NAME}.log"

SHOW_LEVEL = r"INFO"
NOTE_LEVEL = r"DEBUG"
PRINT_HEAD = f"[bold #8B8B8B]{APP_DESC} ::[/]"

SUC = r"[bold #FFFFFF on #32CD32]"
WRN = r"[bold #000000 on #FFFF00]"
ERR = r"[bold #FFFFFF on #FF6347]"

PRINT_FORMAT = r"<level>{level: <8}</level> | <level>{message}</level>"


if __name__ == '__main__':
    pass
