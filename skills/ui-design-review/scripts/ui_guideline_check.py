#!/usr/bin/env python3
"""ui_guideline_check.py - UI デザインガイドライン (references/UI-Design-Guidelines.md) のうち、静的に判定できる規則を検査する。

WPF (XAML)、WinForms (*.Designer.cs)、MFC (.rc / .vcxproj) の、ソースを読むだけ。実行も、Windows も、要らない。
読み取り専用 (ファイルは、変えない)。

Usage: ui_guideline_check.py PROJECT_DIR [--all] [--json FILE] [--fail-on-warning]
終了コード: 0 = 完了 (指摘があっても 0。--fail-on-warning のときは、warning があれば 1)
            2 = 引数が不正 / 3 = 検査する対象 (XAML / Designer.cs / .rc / .vcxproj / .csproj) がない

指摘は、ガイドラインの規則の、**ヒューリスティック (推測) による検出**。必須の規則に対するものは warning、推奨は info。
例外: UIG-CTL101 は、必須の規則だが、違反かを静的に判定できず、人の確認を促すだけなので、info。
通ったことは、規則を満たすことを意味しない (見た目・操作・表示は、人が確認する)。
"""
import argparse
import io
import json
import os
import re
import sys
import unicodedata
import xml.sax

GUIDELINE_VERSION = "2.10"

SKIP_DIRS = {
    "bin", "obj", ".git", ".vs", ".claude", ".claude-logs", "node_modules", "packages",
    "TestResults", "Debug", "Release", "x64", "x86", "ipch", "poc",
}

# code: (規則 ID, 重大度, 一行の説明)。重大度: 必須の規則への指摘は warning、推奨は info (例外: UIG-CTL101)
RULES = {
    "UIG-KEY006": ("UI-KEY-006", "warning", "アクセスキーが、同じ画面で重複している"),
    "UIG-KEY003": ("UI-KEY-003", "warning", "装飾・表示専用の要素に、タブ停止を設定している (明示した設定だけを見る)"),
    "UIG-KEY003R": ("UI-KEY-003", "warning", "選択・コピーできる読取専用の値が、タブ停止から外されている (UI-CTL-022。明示した設定だけを見る)"),
    "UIG-CTL091": ("UI-CTL-091", "warning", "破壊的な操作のボタンが、既定のボタンになっている"),
    "UIG-CTL024": ("UI-CTL-024", "warning", "パスワードなどの機密値の入力欄と思われるものが、伏せ字になっていない"),
    "UIG-LAY007": ("UI-LAY-007", "info", "既定のボタンが、1 つの画面に複数ある"),
    "UIG-LAY006": ("UI-LAY-006", "info", "ダイアログの標準ボタンの並び・位置が、規則に沿っていない (座標からの見積り)"),
    "UIG-LAY005T": ("UI-LAY-005", "info", "ボタンの幅が、文字列に対して足りない (文字切れのおそれ。見積り)"),
    "UIG-CTL003": ("UI-CTL-003", "warning", "アイコンだけのボタンに、アクセシブル名がない"),
    "UIG-CTL003T": ("UI-CTL-003", "warning", "アイコンだけのボタンに、ツールチップがない"),
    "UIG-ACC001": ("UI-ACC-001", "warning", "入力コントロールに、アクセシブル名がない"),
    "UIG-LAY005": ("UI-LAY-005", "warning", "コントロールを、座標 (Canvas) で配置している"),
    "UIG-TYP001": ("UI-TYP-001", "warning", "独自のフォントを指定している"),
    "UIG-LOC001": ("UI-LOC-001", "warning", "表示文字列が、XAML に直書きされている"),
    "UIG-DPI001": ("UI-DPI-001", "warning", "AutoScaleMode が None (DPI に追従しない)"),
    "UIG-DPI002": ("UI-DPI-002", "warning", "DPI 認識モードの宣言が見つからない"),
    "UIG-CTL100": ("UI-CTL-100", "warning", "MFC: Common Controls 6.0 以降のマニフェストの記述が見つからない"),
    "UIG-CTL100V": ("UI-CTL-100", "warning", "MFC: Common Controls のバージョンが 6.0 未満、または、記述が衝突している"),
    "UIG-CTL100U": ("UI-CTL-100", "warning", "MFC: Unicode 文字セットでビルドされていない"),
    "UIG-CTL101": ("UI-CTL-101", "info", "MFC の DLL に、ダイアログがある (ユーザー DLL のマニフェストは、静的に確認できない)"),
}

# 機密値 (UI-CTL-024) の入力欄と推測する名前。名前による推測なので、誤検出・検出漏れがありうる
SECRET_NAME = re.compile(r"password|passwd|pwd|passcode|パスワード|暗証", re.I)
DESTRUCTIVE = re.compile(r"削除|消去|破棄|初期化|上書|リセット|Delete|Remove|Discard|Overwrite|Erase|Format\b|Reset\b", re.I)
ICON_FONT = re.compile(r"^(Segoe (MDL2|Fluent)|Marlett|Webdings|Wingdings)", re.I)
SAFE_FONT = re.compile(r"^(Segoe UI|Yu Gothic|Meiryo|MS UI Gothic|Consolas|Cascadia|Courier New|Lucida Console)", re.I)
DPI_EVIDENCE = re.compile(r"dpiaware|SetProcessDpiAwareness|SetProcessDPIAware|ApplicationHighDpiMode|HighDpiMode|PerMonitor", re.I)

findings = []
stats = {"xaml": 0, "designer": 0, "rc": 0, "dotnet_projects": 0, "mfc_projects": 0}


def add(code, path, line, message, hint=""):
    rule, sev, _ = RULES[code]
    findings.append({"code": code, "rule": rule, "severity": sev, "file": path, "line": line,
                     "message": message, "hint": hint})


def read_text(path):
    b = open(path, "rb").read()
    if b.startswith((b"\xff\xfe", b"\xfe\xff")):
        return b.decode("utf-16", errors="replace")
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("cp932", errors="replace")


def walk_files(root):
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not x.startswith("."))
        for f in sorted(files):
            yield os.path.join(d, f)


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def amp_key(label):
    s = label.replace("&&", "")
    m = re.search(r"&(\S)", s)
    return m.group(1).lower() if m else None


def underscore_key(label):
    s = label.replace("__", "")
    m = re.search(r"_([A-Za-z0-9])", s)
    return m.group(1).lower() if m else None


# --------------------------------------------------------------------------- XAML
class Node:
    __slots__ = ("tag", "attrs", "line", "children", "parent", "text")

    def __init__(self, tag, attrs, line, parent):
        self.tag, self.attrs, self.line, self.parent = tag, attrs, line, parent
        self.children, self.text = [], ""


class Builder(xml.sax.ContentHandler):
    def __init__(self):
        super().__init__()
        self.root, self.stack, self.loc = None, [], None

    def setDocumentLocator(self, loc):
        self.loc = loc

    def startElement(self, name, attrs):
        parent = self.stack[-1] if self.stack else None
        n = Node(name, dict(attrs.items()), self.loc.getLineNumber() if self.loc else 0, parent)
        if parent:
            parent.children.append(n)
        else:
            self.root = n
        self.stack.append(n)

    def endElement(self, name):
        self.stack.pop()

    def characters(self, content):
        if self.stack:
            self.stack[-1].text += content


def parse_xaml(path):
    b = open(path, "rb").read()
    h = Builder()
    try:
        xml.sax.parse(io.BytesIO(b), h)
    except Exception:
        return None
    return h.root


def local(tag):
    return tag.split(":")[-1]


def walk(n):
    yield n
    for c in n.children:
        yield from walk(c)


TEMPLATE_TAGS = {"DataTemplate", "ControlTemplate", "HierarchicalDataTemplate", "ItemsPanelTemplate", "Style", "ResourceDictionary"}


def in_template(n):
    p = n.parent
    while p:
        lt = local(p.tag)
        if lt in TEMPLATE_TAGS or lt.endswith(".Resources") or lt.endswith(".Triggers"):
            return True
        p = p.parent
    return False


def name_of(n):
    return n.attrs.get("x:Name") or n.attrs.get("Name") or ""


def has_text(n):
    for d in walk(n):
        if local(d.tag).endswith(".ToolTip"):
            continue
        for k in ("Content", "Text", "Header"):
            v = d.attrs.get(k)
            if v and v.strip():
                return True
        if d.text.strip():
            return True
    return False


def content_elements(n):
    out = []
    for d in walk(n):
        if d is n:
            continue
        lt = local(d.tag)
        if "." in lt or lt in ("Setter", "Style", "Trigger"):
            continue
        out.append(d)
    return out


def has_tooltip(n):
    if "ToolTip" in n.attrs or "ToolTipService.ToolTip" in n.attrs:
        return True
    return any(local(c.tag).endswith(".ToolTip") for c in n.children)


def has_acc_name(n):
    return "AutomationProperties.Name" in n.attrs or "AutomationProperties.LabeledBy" in n.attrs


# UI-KEY-003: 既定で、タブ停止にならない、表示専用の要素。これらに、明示してタブ停止を設定していたら指摘する
DISPLAY_ONLY_TAGS = {"TextBlock", "Label", "Image", "Rectangle", "Ellipse", "Path", "Line", "Separator"}


def is_true(v):
    return v is not None and v.strip().lower() == "true"


def is_false(v):
    return v is not None and v.strip().lower() == "false"


BUTTON_TAGS = {"Button", "ToggleButton", "RepeatButton"}
INPUT_TAGS = {"TextBox", "PasswordBox", "ComboBox", "DatePicker"}
CANVAS_CHILD_TAGS = {"Button", "TextBox", "ComboBox", "CheckBox", "RadioButton", "Label", "TextBlock",
                     "ListBox", "DatePicker", "PasswordBox", "Slider", "ToggleButton"}


def check_xaml(path, rel, loc):
    root = parse_xaml(path)
    if root is None or local(root.tag) in ("ResourceDictionary", "Application"):
        return
    stats["xaml"] += 1

    # アクセスキーの重複 (UI-KEY-006)。メニューは、メニューごとに、別の範囲
    scopes = {}
    for n in walk(root):
        if in_template(n):
            continue
        for attr in ("Content", "Header"):
            v = n.attrs.get(attr)
            if not v or v.startswith("{"):
                continue
            k = underscore_key(v)
            if k is None:
                continue
            p, scope = n.parent, "window"
            while p:
                if local(p.tag) in ("Menu", "ContextMenu", "MenuItem"):
                    scope = id(p)
                    break
                p = p.parent
            scopes.setdefault((scope, k), []).append(n)
    for (_, k), nodes in scopes.items():
        if len(nodes) > 1:
            add("UIG-KEY006", rel, nodes[1].line,
                "アクセスキー _%s が、この画面で %d 回使われている (行 %s)" % (k.upper(), len(nodes), ", ".join(str(x.line) for x in nodes)),
                "別の文字にする (UI-KEY-006)")

    defaults = []
    for n in walk(root):
        if in_template(n):
            continue
        lt = local(n.tag)
        if lt in BUTTON_TAGS and n.attrs.get("IsDefault", "").lower() == "true":
            defaults.append(n)
            label = " ".join([n.attrs.get("Content", ""), name_of(n), n.attrs.get("Command", ""),
                              n.attrs.get("AutomationProperties.AutomationId", "")])
            if DESTRUCTIVE.search(label):
                add("UIG-CTL091", rel, n.line, "破壊的な操作と思われるボタン (%s) が、IsDefault になっている" % (n.attrs.get("Content") or name_of(n)),
                    "既定のボタンを、安全な側 (キャンセルなど) にする。確認ダイアログも同様 (UI-CTL-091)")
        if lt in BUTTON_TAGS and not has_text(n) and content_elements(n):
            if not has_acc_name(n):
                add("UIG-CTL003", rel, n.line, "アイコンだけのボタン (%s) に、AutomationProperties.Name がない" % (name_of(n) or lt),
                    "AutomationProperties.Name を付ける (UI-CTL-003)")
            if not has_tooltip(n):
                add("UIG-CTL003T", rel, n.line, "アイコンだけのボタン (%s) に、ToolTip がない" % (name_of(n) or lt),
                    "ToolTip を付ける (UI-CTL-003)")
        if lt in DISPLAY_ONLY_TAGS and (is_true(n.attrs.get("Focusable")) or is_true(n.attrs.get("IsTabStop"))) \
                and not is_true(n.attrs.get("IsTextSelectionEnabled")):
            add("UIG-KEY003", rel, n.line, "表示専用の %s (%s) に、タブ停止 (Focusable / IsTabStop = True) を設定している" % (lt, name_of(n) or "x:Name なし"),
                "タブ停止を外す。選択・コピーさせたい値は、読取専用の TextBox にする (UI-KEY-003)")
        if lt == "TextBox" and is_true(n.attrs.get("IsReadOnly")) and (is_false(n.attrs.get("Focusable")) or is_false(n.attrs.get("IsTabStop"))):
            add("UIG-KEY003R", rel, n.line, "読取専用の TextBox (%s) が、タブ停止から外されている (Focusable / IsTabStop = False)" % (name_of(n) or "x:Name なし"),
                "選択・コピーできる読取専用の値には、タブ停止を設定する。コピーさせない値なら、TextBox でなく TextBlock にする (UI-KEY-003 / UI-CTL-022)")
        if lt == "TextBox" and SECRET_NAME.search(" ".join([name_of(n), n.attrs.get("AutomationProperties.Name", ""),
                                                           n.attrs.get("AutomationProperties.AutomationId", "")])):
            add("UIG-CTL024", rel, n.line, "パスワードの入力欄と思われる TextBox (%s) が、伏せ字になっていない" % (name_of(n) or "x:Name なし"),
                "PasswordBox にする (UI-CTL-024)")
        if lt in INPUT_TAGS and not has_acc_name(n):
            add("UIG-ACC001", rel, n.line, "%s (%s) に、アクセシブル名がない" % (lt, name_of(n) or "x:Name なし"),
                "AutomationProperties.Name / LabeledBy を付ける。Label の Target は、アクセスキー用で、名前にならない。TextBlock も、名前にならない (UI-ACC-001)")
        if lt == "Canvas":
            pos = [c for c in n.children if local(c.tag) in CANVAS_CHILD_TAGS
                   and any(k in c.attrs for k in ("Canvas.Left", "Canvas.Top", "Canvas.Right", "Canvas.Bottom"))]
            if pos:
                add("UIG-LAY005", rel, n.line, "Canvas で、%d 個のコントロールを、座標で配置している" % len(pos),
                    "Grid / StackPanel / DockPanel にする (UI-LAY-005)")
        for k in ("FontFamily",):
            v = n.attrs.get(k)
            if v and not v.startswith("{"):
                first = v.split(",")[0].strip()
                if not SAFE_FONT.match(first) and not ICON_FONT.match(first):
                    add("UIG-TYP001", rel, n.line, "FontFamily=\"%s\" を指定している" % v, "Windows 標準の UI フォントに従う (UI-TYP-001)")
        if lt == "Setter" and n.attrs.get("Property") == "FontFamily":
            v = n.attrs.get("Value", "")
            if v and not v.startswith("{"):
                first = v.split(",")[0].strip()
                if not SAFE_FONT.match(first) and not ICON_FONT.match(first):
                    add("UIG-TYP001", rel, n.line, "Setter で FontFamily=\"%s\" を指定している" % v, "Windows 標準の UI フォントに従う (UI-TYP-001)")
    if len(defaults) > 1:
        add("UIG-LAY007", rel, defaults[1].line, "IsDefault のボタンが %d 個ある" % len(defaults), "既定のボタンは、1 つにする (UI-LAY-007)")

    # 表示文字列の直書き (UI-LOC-001): 件数だけを、集計する
    for n in walk(root):
        lt = local(n.tag)
        keys = ["Content", "Header", "Title", "ToolTip"] + (["Text"] if lt in ("TextBlock", "Run") else [])
        for k in keys:
            v = n.attrs.get(k)
            if v and not v.startswith("{") and re.search(r"[A-Za-z぀-ヿ一-鿿]", v):
                loc["count"] += 1
                if loc["first"] is None:
                    loc["first"] = (rel, n.line)


# --------------------------------------------------------------------------- ボタンの配置と文字切れ (UI-LAY-006 / UI-LAY-005。座標からの見積り)
# 標準ボタンの ID (MFC)。機能のボタン (「注文入力...」「クリア」など) は、これ以外
STD_IDS = {"IDOK", "IDCANCEL", "IDYES", "IDNO", "IDABORT", "IDRETRY", "IDIGNORE", "IDCLOSE", "IDHELP", "ID_APPLY_NOW"}
LAYOUT_HINT = "OK → キャンセルの順で、ウィンドウ下端の行末側に、同じ行・同じ大きさでまとめる。機能のボタンは、別のグループに置く (UI-LAY-006)"


def display_text(s):
    """アクセスキーの & を除いた、表示される文字列 (&& は、& 1 文字)。"""
    return s.replace("&&", "\0").replace("&", "").replace("\0", "&")


def text_width(s, full, half):
    """文字列の幅の見積り。全角 (East Asian Width が W / F) は full、それ以外は half。"""
    return sum(full if unicodedata.east_asian_width(ch) in ("W", "F") else half for ch in display_text(s))


def rows_overlap(a, b):
    return a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]


def layout_findings(buttons, width, height, gap_limit):
    """ボタン (dict: text, x, y, w, h, line, std, role) の並びと位置の、指摘 (行, メッセージ) の一覧。
    座標は、同じ親の中のものだけを渡す。role は、"ok" / "cancel" / None。左から右に書く言語を前提にする。"""
    out = []
    ok = next((b for b in buttons if b.get("role") == "ok"), None)
    cancel = next((b for b in buttons if b.get("role") == "cancel"), None)
    std = [b for b in buttons if b["std"]]
    if ok and cancel and rows_overlap(ok, cancel):
        if ok["x"] > cancel["x"]:
            out.append((ok["line"], "OK がキャンセルの右側にある (順序が逆。OK → キャンセルの順 (行頭 → 行末) にする)"))
        elif ok["y"] != cancel["y"] or ok["h"] != cancel["h"]:
            out.append((ok["line"], "OK とキャンセルの、上下の位置・高さがそろっていない (OK: y=%d h=%d / キャンセル: y=%d h=%d)" % (ok["y"], ok["h"], cancel["y"], cancel["h"])))
    if ok and cancel and std and width and height:
        left, right, top = min(b["x"] for b in std), max(b["x"] + b["w"] for b in std), min(b["y"] for b in std)
        if (left + right) / 2.0 < width / 2.0:
            out.append((ok["line"], "標準ボタンが、行末側 (右側) にない (ウィンドウ下端の行末側にまとめる)"))
        elif top < height / 2.0:
            out.append((ok["line"], "標準ボタンが、ウィンドウの下端にない (ウィンドウ下端の行末側にまとめる)"))
    for b in buttons:
        if b["std"]:
            continue
        for s in std:
            if not rows_overlap(b, s):
                continue
            gap = max(b["x"] - (s["x"] + s["w"]), s["x"] - (b["x"] + b["w"]))
            if gap <= gap_limit:
                out.append((b["line"], "機能のボタン (%s) が、標準ボタンと同じ行で、隣り合っている (標準ボタンのグループに混ざって見える)" % display_text(b["text"])))
                break
    return out


def clip_findings(buttons, full, half, pad):
    """固定の幅のボタンのうち、文字列の見積りの幅が、ボタンの幅を超えるもの。"""
    return [(b["line"], "ボタン (%s) の幅 %d に対し、文字列の見積りは %d (文字切れのおそれ。実機の 100%% / 125%% / 150%% と、OS 既定のフォントで確認する)"
             % (display_text(b["text"]), b["w"], text_width(b["text"], full, half) + pad))
            for b in buttons if text_width(b["text"], full, half) + pad > b["w"]]


# --------------------------------------------------------------------------- WinForms (Designer.cs)
MENU_TYPE = re.compile(r"ToolStrip|MenuItem|MenuStrip|ContextMenu", re.I)


def check_designer_buttons(rel, types, texts, newline, accept, cancel_var, results, loc, size, noclip, parent, cell, client):
    """WinForms のボタンの並び (UI-LAY-006) と、文字切れのおそれ (UI-LAY-005)。単位は px (100% の表示)。"""
    btns = [v for v, tp in types.items() if tp == "Button"]
    if not btns:
        return
    ok_var = accept if accept in btns else next((v for v in btns if results.get(v) == "OK"), None)
    cancel = cancel_var if cancel_var in btns else next((v for v in btns if results.get(v) == "Cancel"), None)

    def entry(v):
        d = {"text": texts.get(v, ("", 0))[0], "line": newline.get(v, 0),
             "std": v in (ok_var, cancel) or results.get(v, "None") not in ("None", "")}
        d["role"] = "ok" if v == ok_var else ("cancel" if v == cancel else None)
        return d

    # (1) 座標 (Location と Size) で配置している。同じ親 (parent) のものだけを比べる
    by_parent = {}
    for v in btns:
        if v in loc and v in size:
            d = entry(v)
            d.update({"x": loc[v][0], "y": loc[v][1], "w": size[v][0], "h": size[v][1]})
            by_parent.setdefault(parent.get(v), []).append(d)
    for par, items in by_parent.items():
        width, height = client if par is None else size.get(par, (0, 0))
        for ln, msg in layout_findings(items, width, height, 12):
            add("UIG-LAY006", rel, ln, msg, LAYOUT_HINT)
    # (2) TableLayoutPanel の (列, 行) で配置している
    if (ok_var in cell and cancel in cell and parent.get(ok_var) == parent.get(cancel)
            and cell[ok_var][1] == cell[cancel][1] and cell[ok_var][0] > cell[cancel][0]):
        add("UIG-LAY006", rel, newline.get(ok_var, 0),
            "OK (列 %d) がキャンセル (列 %d) の後ろにある (順序が逆。OK → キャンセルの順 (行頭 → 行末) にする)" % (cell[ok_var][0], cell[cancel][0]), LAYOUT_HINT)
    # (3) 文字切れのおそれ: 幅が固定のボタン (AutoSize と Dock = Fill は、幅が文字列・レイアウトに従う)
    fixed = []
    for v in btns:
        if v in size and v not in noclip and texts.get(v, ("", 0))[0]:
            d = entry(v)
            d.update({"w": size[v][0], "h": size[v][1]})
            fixed.append(d)
    for ln, msg in clip_findings(fixed, 12, 6, 12):
        add("UIG-LAY005T", rel, ln, msg, "幅を広げるか、AutoSize = true にする (UI-LAY-005)")


def check_designer(path, rel):
    text = read_text(path)
    if "InitializeComponent" not in text or "System.Windows.Forms" not in text and "SuspendLayout" not in text:
        return
    stats["designer"] += 1
    types, texts, images, accnames = {}, {}, {}, set()
    newline, masked = {}, set()          # 生成の行 (UIG-CTL024)、伏せ字にしているコントロール
    tabstop, readonly = {}, set()        # TabStop の明示 (UIG-KEY003 / KEY003R)
    accept, accept_line = None, 0
    loc, size, noclip, results, parent, cell = {}, {}, set(), {}, {}, {}   # 配置の検査 (UI-LAY-006 / 005)
    cancel_var, client = None, (0, 0)
    for i, line in enumerate(text.split("\n"), 1):
        m = re.search(r"^\s*(?:this\.)?(\w+)\.Location\s*=\s*new\s+(?:System\.Drawing\.)?Point\s*\(\s*(-?\d+)\s*,\s*(-?\d+)\s*\)", line)
        if m:
            loc[m.group(1)] = (int(m.group(2)), int(m.group(3)))
        m = re.search(r"^\s*(?:this\.)?(\w+)\.Size\s*=\s*new\s+(?:System\.Drawing\.)?Size\s*\(\s*(\d+)\s*,\s*(\d+)\s*\)", line)
        if m:
            size[m.group(1)] = (int(m.group(2)), int(m.group(3)))
        m = re.search(r"^\s*(?:this\.)?ClientSize\s*=\s*new\s+(?:System\.Drawing\.)?Size\s*\(\s*(\d+)\s*,\s*(\d+)\s*\)", line)
        if m:
            client = (int(m.group(1)), int(m.group(2)))
        m = re.search(r"^\s*(?:this\.)?(\w+)\.(?:AutoSize\s*=\s*true|Dock\s*=\s*(?:System\.Windows\.Forms\.)?DockStyle\.Fill)", line)
        if m:
            noclip.add(m.group(1))
        m = re.search(r"^\s*(?:this\.)?(\w+)\.DialogResult\s*=\s*(?:System\.Windows\.Forms\.)?DialogResult\.(\w+)", line)
        if m:
            results[m.group(1)] = m.group(2)
        m = re.search(r"^\s*(?:this\.)?CancelButton\s*=\s*(?:this\.)?(\w+)", line)
        if m:
            cancel_var = m.group(1)
        m = re.search(r"^\s*(?:this\.)?(\w+)\.Controls\.Add\(\s*(?:this\.)?(\w+)\s*(?:,\s*(\d+)\s*,\s*(\d+)\s*)?\)", line)
        if m:
            parent[m.group(2)] = m.group(1)
            if m.group(3) is not None:
                cell[m.group(2)] = (int(m.group(3)), int(m.group(4)))
        m = re.search(r"^\s*(?:this\.)?(\w+)\s*=\s*new\s+(?:System\.Windows\.Forms\.)?(\w+)\s*\(", line)
        if m:
            types[m.group(1)] = m.group(2)
            newline.setdefault(m.group(1), i)
        m = re.search(r"^\s*(?:this\.)?(\w+)\.(?:UseSystemPasswordChar\s*=\s*true|PasswordChar\s*=\s*'(?!\\0))", line)
        if m:
            masked.add(m.group(1))
        m = re.search(r"^\s*(?:this\.)?(\w+)\.TabStop\s*=\s*(true|false)\s*;", line)
        if m:
            tabstop[m.group(1)] = (m.group(2) == "true", i)
        m = re.search(r"^\s*(?:this\.)?(\w+)\.ReadOnly\s*=\s*true\s*;", line)
        if m:
            readonly.add(m.group(1))
        m = re.search(r"^\s*(?:this\.)?(\w+)\.Text\s*=\s*\"((?:[^\"\\]|\\.)*)\"\s*;", line)
        if m:
            texts[m.group(1)] = (m.group(2), i)
        m = re.search(r"^\s*(?:this\.)?(\w+)\.(?:Image|ImageIndex|ImageKey|BackgroundImage)\s*=", line)
        if m:
            images.setdefault(m.group(1), i)
        m = re.search(r"^\s*(?:this\.)?(\w+)\.(?:AccessibleName|ToolTipText)\s*=", line)
        if m:
            accnames.add(m.group(1))
        m = re.search(r"AcceptButton\s*=\s*(?:this\.)?(\w+)", line)
        if m:
            accept, accept_line = m.group(1), i
        m = re.search(r"AutoScaleMode\s*=\s*(?:System\.Windows\.Forms\.)?AutoScaleMode\.(\w+)", line)
        if m and m.group(1) == "None":
            add("UIG-DPI001", rel, i, "AutoScaleMode が None になっている", "AutoScaleMode.Dpi または Font にする (UI-DPI-001)")
    check_designer_buttons(rel, types, texts, newline, accept, cancel_var, results, loc, size, noclip, parent, cell, client)
    seen = {}
    for var, (s, ln) in texts.items():
        if MENU_TYPE.search(types.get(var, "")):
            continue
        k = amp_key(s.replace("\\\"", "\""))
        if k:
            seen.setdefault(k, []).append((var, ln))
    for k, items in seen.items():
        if len(items) > 1:
            add("UIG-KEY006", rel, items[1][1], "アクセスキー &%s が、%d 個のコントロールで使われている (%s)" % (k.upper(), len(items), ", ".join(v for v, _ in items)),
                "別の文字にする (UI-KEY-006)")
    if accept and accept in texts and DESTRUCTIVE.search(texts[accept][0] + " " + accept):
        add("UIG-CTL091", rel, accept_line, "破壊的な操作と思われるボタン (%s) が、AcceptButton になっている" % accept,
            "AcceptButton を、安全な側にする (UI-CTL-091)")
    for var, t in types.items():
        if t in ("TextBox", "MaskedTextBox") and SECRET_NAME.search(var) and var not in masked:
            add("UIG-CTL024", rel, newline.get(var, 0), "パスワードの入力欄と思われる %s (%s) が、伏せ字になっていない" % (t, var),
                "UseSystemPasswordChar = true にする (UI-CTL-024)")
    for var, (on, ln) in tabstop.items():
        t = types.get(var, "")
        if on and t in ("Label", "PictureBox", "GroupBox"):
            add("UIG-KEY003", rel, ln, "表示専用の %s (%s) に、TabStop = true を設定している" % (t, var),
                "TabStop を外す。選択・コピーさせたい値は、ReadOnly の TextBox にする (UI-KEY-003)")
        if not on and t in ("TextBox", "MaskedTextBox", "RichTextBox") and var in readonly:
            add("UIG-KEY003R", rel, ln, "読取専用の %s (%s) が、TabStop = false になっている" % (t, var),
                "選択・コピーできる読取専用の値には、タブ停止を設定する (UI-KEY-003 / UI-CTL-022)")
    for var, ln in images.items():
        if types.get(var) in ("Button", "ToolStripButton") and not texts.get(var, ("", 0))[0].strip() and var not in accnames:
            add("UIG-CTL003", rel, ln, "アイコンだけのボタン (%s) に、AccessibleName がない" % var, "AccessibleName を付ける (UI-CTL-003)")


# --------------------------------------------------------------------------- MFC (.rc / .vcxproj)
CTRL_RE = re.compile(r'^\s*(DEFPUSHBUTTON|PUSHBUTTON|LTEXT|RTEXT|CTEXT|CONTROL|GROUPBOX|AUTOCHECKBOX|AUTORADIOBUTTON|CHECKBOX|RADIOBUTTON|AUTO3STATE|STATE3)\s+"((?:[^"]|"")*)"')
DLG_RE = re.compile(r"^\s*(\w+)\s+DIALOG(?:EX)?\b")
DLG_SIZE_RE = re.compile(r"^\s*\w+\s+DIALOG(?:EX)?\s+-?\d+\s*,\s*-?\d+\s*,\s*(\d+)\s*,\s*(\d+)")
BTN_RE = re.compile(r'^\s*(DEFPUSHBUTTON|PUSHBUTTON)\s+"((?:[^"]|"")*)"\s*,\s*(\w+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(\d+)\s*,\s*(\d+)')


def check_rc(path, rel):
    text = read_text(path)
    dialogs = 0
    state, name, controls, edits = 0, "", [], []
    btns, dsize = [], (0, 0)
    tabs = []                       # (種類, 説明, 行) のタブ停止の指摘候補 (UIG-KEY003 / KEY003R)
    for i, line in enumerate(text.split("\n"), 1):
        m = DLG_RE.match(line)
        if m and state == 0:
            state, name, controls, edits = 1, m.group(1), [], []
            btns, tabs = [], []
            ms = DLG_SIZE_RE.match(line)
            dsize = (int(ms.group(1)), int(ms.group(2))) if ms else (0, 0)
            continue
        if state == 1 and line.strip() == "BEGIN":
            state = 2
            continue
        if state == 2 and line.strip() == "END":
            dialogs += 1
            seen, defs = {}, []
            for kind, s, ln in controls:
                k = amp_key(s.replace('""', '"'))
                if k:
                    seen.setdefault(k, []).append(ln)
                if kind == "DEFPUSHBUTTON":
                    defs.append((s, ln))
            for k, lns in seen.items():
                if len(lns) > 1:
                    add("UIG-KEY006", rel, lns[1], "ダイアログ %s: アクセスキー &%s が、%d 回使われている (行 %s)" % (name, k.upper(), len(lns), ", ".join(map(str, lns))),
                        "別の文字にする (UI-KEY-006)")
            for eid, eln, style in edits:
                if SECRET_NAME.search(eid) and "ES_PASSWORD" not in style:
                    add("UIG-CTL024", rel, eln, "ダイアログ %s: パスワードの入力欄と思われる EDITTEXT (%s) に、ES_PASSWORD がない" % (name, eid),
                        "ES_PASSWORD スタイルを付ける (UI-CTL-024)")
            for kind, what, ln in tabs:
                if kind == "static":
                    add("UIG-KEY003", rel, ln, "ダイアログ %s: 表示専用の %s に、WS_TABSTOP を設定している" % (name, what),
                        "WS_TABSTOP を外す。選択・コピーさせたい値は、ES_READONLY の EDITTEXT にする (UI-KEY-003)")
                else:
                    add("UIG-KEY003R", rel, ln, "ダイアログ %s: 読取専用の EDITTEXT (%s) が、NOT WS_TABSTOP になっている" % (name, what),
                        "選択・コピーできる読取専用の値には、タブ停止を設定する (UI-KEY-003 / UI-CTL-022)")
            for s, ln in defs:
                if DESTRUCTIVE.search(s):
                    add("UIG-CTL091", rel, ln, "ダイアログ %s: 破壊的な操作と思われるボタン (%s) が、DEFPUSHBUTTON になっている" % (name, s),
                        "既定のボタンを、安全な側にする (UI-CTL-091)")
            if len(defs) > 1:
                add("UIG-LAY007", rel, defs[1][1], "ダイアログ %s: DEFPUSHBUTTON が %d 個ある" % (name, len(defs)), "既定のボタンは、1 つにする (UI-LAY-007)")
            for ln, msg in layout_findings(btns, dsize[0], dsize[1], 8):
                add("UIG-LAY006", rel, ln, "ダイアログ %s: %s" % (name, msg), LAYOUT_HINT)
            for ln, msg in clip_findings(btns, 8, 4, 8):
                add("UIG-LAY005T", rel, ln, "ダイアログ %s: %s" % (name, msg), "幅を広げる (UI-LAY-005)。幅は、文字列の幅 + 余白で決める")
            state = 0
            continue
        if state == 2:
            mb = BTN_RE.match(line)
            if mb:
                bid = mb.group(3)
                btns.append({"text": mb.group(2).replace('""', '"'), "x": int(mb.group(4)), "y": int(mb.group(5)), "w": int(mb.group(6)), "h": int(mb.group(7)),
                             "line": i, "std": bid in STD_IDS, "role": "ok" if bid == "IDOK" else ("cancel" if bid == "IDCANCEL" else None)})
            m = CTRL_RE.match(line)
            if m:
                controls.append((m.group(1), m.group(2), i))
            m = re.match(r"^\s*EDITTEXT\s+(\w+)\s*,(.*)$", line)
            if m:
                edits.append((m.group(1), i, m.group(2)))
                if "ES_READONLY" in m.group(2) and re.search(r"\bNOT\s+WS_TABSTOP\b", m.group(2)):
                    tabs.append(("readonly", m.group(1), i))
            m = re.match(r"^\s*(LTEXT|CTEXT|RTEXT|ICON)\b(.*)$", line)
            if m and re.search(r"\bWS_TABSTOP\b", re.sub(r"\bNOT\s+WS_TABSTOP\b", "", m.group(2))):
                tabs.append(("static", m.group(1), i))
    if dialogs:
        stats["rc"] += 1
    return dialogs


def version_tuple(v):
    return tuple(int(x) for x in v.split(".") if x.isdigit())


def project_files(proj_dir):
    for p in walk_files(proj_dir):
        yield p


def attr_region(t, pos):
    """pos を含む、XML のタグ (<...>)、または、1 行 (#pragma など) の文字列を返す。"""
    lt, gt = t.rfind("<", 0, pos), t.find(">", pos)
    if lt != -1 and gt != -1 and "<" not in t[pos:gt] and ">" not in t[lt:pos]:
        return t[lt:gt]
    a = t.rfind("\n", 0, pos) + 1
    b = t.find("\n", pos)
    return t[a: len(t) if b == -1 else b]


def check_mfc_project(vcx, root):
    proj_dir = os.path.dirname(vcx)
    rel = os.path.relpath(vcx, root)
    stats["mfc_projects"] += 1
    vtext = read_text(vcx)
    # Unicode 文字セット
    for m in re.finditer(r"<CharacterSet>(\w+)</CharacterSet>", vtext):
        if m.group(1) != "Unicode":
            add("UIG-CTL100U", rel, line_of(vtext, m.start()), "CharacterSet が %s になっている" % m.group(1),
                "Unicode 文字セットにする。Common Controls は Unicode のみ対応 (UI-CTL-100)")
            break
    # Common Controls のマニフェスト
    versions = []
    dpi = bool(DPI_EVIDENCE.search(vtext))
    has_dialog = False
    for p in project_files(proj_dir):
        ext = os.path.splitext(p)[1].lower()
        if ext not in (".h", ".hpp", ".cpp", ".rc", ".rc2", ".manifest", ".vcxproj", ".props"):
            continue
        t = read_text(p)
        if DPI_EVIDENCE.search(t):
            dpi = True
        if ext == ".rc" and re.search(r"\bDIALOG(EX)?\b", t):
            has_dialog = True
        for m in re.finditer(r"Microsoft\.Windows\.Common-Controls", t):
            vm = re.search(r"version\s*=\s*['\"]?([\d.]+)", attr_region(t, m.start()))
            if vm:
                versions.append((version_tuple(vm.group(1)), os.path.relpath(p, root), line_of(t, m.start())))
    for d in (root,):
        for fn in ("Directory.Build.props", "Directory.Build.targets"):
            fp = os.path.join(d, fn)
            if os.path.isfile(fp) and DPI_EVIDENCE.search(read_text(fp)):
                dpi = True
    # 実行ファイル (テスト用の exe を除く) だけが、マニフェストと DPI の宣言を持つ。
    # 拡張 DLL・標準 DLL の層と、GoogleTest の exe は、対象外 (誤検知になる)
    gui_exe = (re.search(r"<ConfigurationType>\s*Application\s*</ConfigurationType>", vtext) is not None
               and not re.search(r"Tests?\.vcxproj$", vcx, re.I))
    if not versions and gui_exe:
        add("UIG-CTL100", rel, 1, "Common Controls (Microsoft.Windows.Common-Controls) のマニフェストの記述が、ソース・リソース・プロジェクトのどこにもない",
            "pch.h などに、`#pragma comment(linker, \"/manifestdependency:...\")` を書く。実行ファイルは、リソース ID 1 (UI-CTL-100)")
    elif versions:
        distinct = sorted({v for v, _, _ in versions})
        if distinct[0] < (6,) or len(distinct) > 1:
            _, f, ln = versions[0]
            add("UIG-CTL100V", f, ln, "Common Controls の指定が、6.0 未満、または、異なる版が混在している (%s)" % ", ".join(".".join(map(str, v)) for v in distinct),
                "6.0.0.0 に、そろえる。内容が衝突すると、マニフェストが壊れて、起動しない (UI-CTL-100)")
    if not dpi and gui_exe:
        add("UIG-DPI002", rel, 1, "DPI 認識モードの宣言 (dpiAware など) が、プロジェクトの中に見つからない",
            "アプリケーションマニフェストなどで、DPI 認識モードを明示する (UI-DPI-002)")
    if has_dialog and re.search(r"<ConfigurationType>DynamicLibrary</ConfigurationType>", vtext):
        add("UIG-CTL101", rel, 1, "MFC の DLL に、ダイアログがある", "ユーザー DLL は、マニフェストをリソース ID 2 で組み込む。手作業で確認する (UI-CTL-101)")


# --------------------------------------------------------------------------- .NET (WPF / WinForms) の exe
def check_dotnet_project(csproj, root):
    t = read_text(csproj)
    if not re.search(r"<OutputType>\s*WinExe\s*</OutputType>", t, re.I):
        return
    if not re.search(r"<Use(WPF|WindowsForms)>\s*true\s*</Use(WPF|WindowsForms)>", t, re.I):
        return
    stats["dotnet_projects"] += 1
    proj_dir = os.path.dirname(csproj)
    dpi = bool(DPI_EVIDENCE.search(t))
    for p in project_files(proj_dir):
        ext = os.path.splitext(p)[1].lower()
        if ext in (".manifest", ".cs", ".props", ".config", ".csproj") and DPI_EVIDENCE.search(read_text(p)):
            dpi = True
            break
    if not dpi:
        for fn in ("Directory.Build.props", "Directory.Build.targets"):
            fp = os.path.join(root, fn)
            if os.path.isfile(fp) and DPI_EVIDENCE.search(read_text(fp)):
                dpi = True
    if not dpi:
        add("UIG-DPI002", os.path.relpath(csproj, root), 1, "DPI 認識モードの宣言 (app.manifest の dpiAware / ApplicationHighDpiMode など) が、見つからない",
            "アプリケーションマニフェストなどで、DPI 認識モードを明示する。DPI 非対応にしない (UI-DPI-002)")


# --------------------------------------------------------------------------- 実行
def main(argv):
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("project")
    ap.add_argument("--all", action="store_true", help="info (推奨の規則への指摘と、人の確認を促すもの) も表示する")
    ap.add_argument("--json", dest="json_out")
    ap.add_argument("--fail-on-warning", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 2
    root = os.path.abspath(a.project)
    if not os.path.isdir(root):
        print("ui-guideline-check: フォルダがない: %s" % a.project, file=sys.stderr)
        return 2

    loc = {"count": 0, "first": None}
    files = list(walk_files(root))
    for p in files:
        rel = os.path.relpath(p, root).replace(os.sep, "/")
        low = p.lower()
        if low.endswith(".xaml"):
            check_xaml(p, rel, loc)
        elif low.endswith(".designer.cs"):
            check_designer(p, rel)
        elif low.endswith(".rc"):
            check_rc(p, rel)
    for p in files:
        low = p.lower()
        if low.endswith(".vcxproj"):
            if re.search(r"<UseOfMfc>\s*(Dynamic|Static)\s*</UseOfMfc>", read_text(p)):
                check_mfc_project(p, root)
        elif low.endswith(".csproj"):
            check_dotnet_project(p, root)
    if loc["count"]:
        f, ln = loc["first"]
        add("UIG-LOC001", f, ln, "XAML に、表示文字列の直書きが、全部で %d 個ある (最初の 1 件の位置)" % loc["count"],
            "ローカライズが要る場合は、リソースにする (UI-LOC-001)")

    checked = sum(stats.values())
    if checked == 0:
        print("ui-guideline-check: 検査する対象 (XAML / *.Designer.cs / MFC の .rc・.vcxproj / WPF・WinForms の .csproj) がない")
        return 3

    for f in findings:
        f["file"] = f["file"].replace(os.sep, "/")
    counts = {"error": 0, "warning": sum(1 for f in findings if f["severity"] == "warning"),
              "info": sum(1 for f in findings if f["severity"] == "info")}
    shown = [f for f in findings if f["severity"] == "warning" or a.all]
    parts = ["XAML %d" % stats["xaml"], "Designer.cs %d" % stats["designer"], ".rc(ダイアログあり) %d" % stats["rc"],
             "MFC プロジェクト %d" % stats["mfc_projects"], ".NET の exe %d" % stats["dotnet_projects"]]
    print("ui-guideline-check (ガイドライン v%s): error 0 / warning %d (%s)" % (GUIDELINE_VERSION, counts["warning"], ", ".join(parts)))
    if counts["info"] and not a.all:
        print("  info %d 件は、--all で表示する" % counts["info"])
    for i, f in enumerate(shown, 1):
        print("[%d] %-7s %s (%s) %s" % (i, f["severity"], f["code"], f["rule"], f["message"]))
        print("      %s(%d)" % (f["file"], f["line"]))
        if f["hint"]:
            print("      → %s" % f["hint"])
    if a.json_out:
        with open(a.json_out, "w", encoding="utf-8") as fp:
            json.dump({"guideline_version": GUIDELINE_VERSION, "counts": counts, "stats": stats, "findings": findings}, fp, ensure_ascii=False, indent=2)
    if a.fail_on_warning and counts["warning"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
