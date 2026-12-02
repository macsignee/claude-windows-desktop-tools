#!/usr/bin/env bash
# mfc_check_test.sh - mfc_check.py の、各ルールの検出と、誤検出のなさ (正常なプロジェクト) を検証する。
# Usage: tests/mfc_check_test.sh      (最後に PASS/FAIL の件数。失敗があれば rc=1)
# 疑似の MFC プロジェクトを、$TMPDIR に作る (.rc は UTF-16)。Windows / Visual Studio は不要。
export LC_ALL=C
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
S="$ROOT/skills/mfc-check/scripts/mfc_check.py"
T="${TMPDIR:-/tmp}/mfcck_$$"
mkdir -p "$T"
trap 'rm -rf "$T"' EXIT
pass=0; fail=0
ok() { if [ "$2" = 1 ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $1"; fi; }
has() { grep -qF -- "$2" <<<"$1" && echo 1 || echo 0; }

python3 -I - "$T" <<'PYEOF'
import os, sys
T = sys.argv[1]
def w(path, text, enc="utf-8"):
    path = os.path.join(T, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = text.replace("\n", "\r\n")
    open(path, "wb").write(data.encode("utf-16") if enc == "utf-16" else data.encode(enc))
VCX = '<?xml version="1.0" encoding="utf-8"?>\n<Project xmlns="http://schemas.microsoft.com/developer/msbuild/2003">\n<PropertyGroup Label="Configuration"><ConfigurationType>%s</ConfigurationType><UseOfMfc>Dynamic</UseOfMfc></PropertyGroup>\n%s</Project>\n'
def defs(d):
    return f"<ItemDefinitionGroup><ClCompile><PreprocessorDefinitions>{d};%(PreprocessorDefinitions)</PreprocessorDefinitions></ClCompile></ItemDefinitionGroup>\n"
def vcx(kind, extra="", mfc="Dynamic"):
    return (VCX % (kind, extra)).replace("<UseOfMfc>Dynamic</UseOfMfc>", f"<UseOfMfc>{mfc}</UseOfMfc>")
EXT_MAIN = '''#include <afxwin.h>
#include <afxdllx.h>
static AFX_EXTENSION_MODULE ExtDLL = { false, nullptr };
extern "C" int APIENTRY DllMain(HINSTANCE hInstance, DWORD dwReason, LPVOID)
{
    if (dwReason == DLL_PROCESS_ATTACH)
    {
        if (!AfxInitExtensionModule(ExtDLL, hInstance)) return 0;
        new CDynLinkLibrary(ExtDLL);
    }
    else if (dwReason == DLL_PROCESS_DETACH)
    {
        AfxTermExtensionModule(ExtDLL);
    }
    return 1;
}
'''
STD_APP = "#include <afxwin.h>\nclass CStdApp : public CWinApp\n{\n};\nCStdApp theApp;\n"
STD_API_H = "#ifdef STD_EXPORTS\n#define STD_API __declspec(dllexport)\n#else\n#define STD_API __declspec(dllimport)\n#endif\nSTD_API int Foo();\nSTD_API const char* Bar(int x);\n"
STD_OK_CPP = '#include "Api.h"\n#include <afxwin.h>\nint Foo()\n{\n    // 先頭で呼ぶ\n    AFX_MANAGE_STATE(AfxGetStaticModuleState());\n    return 1;\n}\nconst char* Bar(int x)\n{\n    AFX_MANAGE_STATE(AfxGetStaticModuleState());\n    return "a";\n}\n'
def refs(*names):
    return "<ItemGroup>" + "".join(f'<ProjectReference Include="..\\{n}\\{n}.vcxproj" />' for n in names) + "</ItemGroup>\n"

# ---------------- 正常なプロジェクト ----------------
w("good/App/App.vcxproj", VCX % ("Application", ""))
w("good/App/resource.h", "#define IDR_MAINFRAME 128\n#define IDD_ABOUT 100\n#define IDC_RUN_BTN 1000\n#define IDC_NAME_EDIT 1001\n#define ID_TOOLS_RUN 32771\n")
w("good/App/App.rc", '''#include "resource.h"
#include "afxres.h"
IDR_MAINFRAME MENU
BEGIN
    POPUP "&Tools"
    BEGIN
        MENUITEM "&Run\\tCtrl+R",            ID_TOOLS_RUN
        MENUITEM "E&xit",                    ID_APP_EXIT
    END
END
IDR_MAINFRAME ACCELERATORS
BEGIN
    "R",            ID_TOOLS_RUN,           VIRTKEY, CONTROL, NOINVERT
END
IDD_ABOUT DIALOGEX 0, 0, 200, 100
CAPTION "About"
FONT 9, "MS Shell Dlg", 0, 0, 0x1
BEGIN
    DEFPUSHBUTTON   "OK",IDOK,10,10,50,14
    PUSHBUTTON      "Run",IDC_RUN_BTN,10,30,50,14
    EDITTEXT        IDC_NAME_EDIT,10,50,80,14,ES_AUTOHSCROLL
    LTEXT           "THE END of the dialog",IDC_STATIC,10,70,40,8
END
''', "utf-16")
w("good/App/MainView.h", '''#pragma once
class MainView : public CView
{
    DECLARE_DYNCREATE(MainView)
    DECLARE_MESSAGE_MAP()
public:
    afx_msg void OnToolsRun();
    afx_msg void OnUpdateToolsRun(CCmdUI* pCmdUI);
    afx_msg void OnBnClickedRunBtn();
    afx_msg void OnSize(UINT nType, int cx, int cy);
};
''')
w("good/App/MainView.cpp", '''#include "MainView.h"
// ON_COMMAND(ID_COMMENTED_OUT, OnNothing)  <- コメント内は無視される
BEGIN_MESSAGE_MAP(MainView, CView)
    ON_COMMAND(ID_TOOLS_RUN, &MainView::OnToolsRun)
    ON_UPDATE_COMMAND_UI(ID_TOOLS_RUN, &MainView::OnUpdateToolsRun)
    ON_BN_CLICKED(IDC_RUN_BTN, &MainView::OnBnClickedRunBtn)
    ON_WM_SIZE()
    ON_COMMAND(ID_APP_EXIT, &CWinApp::OnAppExit)
END_MESSAGE_MAP()
void MainView::OnToolsRun() {}
void MainView::OnUpdateToolsRun(CCmdUI* pCmdUI) {}
void MainView::OnBnClickedRunBtn() {}
void MainView::OnSize(UINT nType, int cx, int cy) {}
''')

w("good/App/AboutDlg.h", '''#pragma once
class AboutDlg : public CDialogEx
{
    DECLARE_DYNAMIC(AboutDlg)
public:
    AboutDlg();
    enum { IDD = IDD_ABOUT };
    CEdit m_name;
    CWnd m_any;
protected:
    virtual void DoDataExchange(CDataExchange* pDX);
    virtual BOOL OnInitDialog();
    DECLARE_MESSAGE_MAP()
public:
    afx_msg void OnBnClickedRunBtn();
};
''')
w("good/App/AboutDlg.cpp", '''#include "AboutDlg.h"
AboutDlg::AboutDlg() : CDialogEx(IDD_ABOUT) {}
void AboutDlg::DoDataExchange(CDataExchange* pDX)
{
    CDialogEx::DoDataExchange(pDX);
    DDX_Control(pDX, IDC_NAME_EDIT, m_name);
    if (UseEdit())
        DDX_Control(pDX, IDC_NAME_EDIT, m_any);
    else
        DDX_Control(pDX, IDC_RUN_BTN, m_any);
}
BOOL AboutDlg::OnInitDialog()
{
    CDialogEx::OnInitDialog();
    return TRUE;
}
BEGIN_MESSAGE_MAP(AboutDlg, CDialogEx)
    ON_BN_CLICKED(IDC_RUN_BTN, &AboutDlg::OnBnClickedRunBtn)
END_MESSAGE_MAP()
void AboutDlg::OnBnClickedRunBtn() {}
''')

# 実プロジェクト (DoubleBufferSample) で見つかった誤検出の形: 継承したハンドラ・宣言の末尾の final・入れ子クラスのマップ・
# 基底 (MFC) が持つ ON_WM_xxx・ON_WM_CTLCOLOR_REFLECT。いずれも、指摘が出てはならない
w("good/App/Derived.h", '''#pragma once
class BaseView : public CView
{
    DECLARE_DYNCREATE(BaseView)
    DECLARE_MESSAGE_MAP()
public:
    afx_msg void OnKeyDown(UINT nChar, UINT nRepCnt, UINT nFlags);
    afx_msg virtual void OnRButtonDblClk(UINT nFlags, CPoint point) final;
};
class DerivedView : public BaseView
{
    DECLARE_DYNCREATE(DerivedView)
    DECLARE_MESSAGE_MAP()
};
class Outer
{
    class InnerEdit : public CEdit
    {
        DECLARE_DYNAMIC(InnerEdit)
        DECLARE_MESSAGE_MAP()
    public:
        afx_msg HBRUSH CtlColor(CDC* pDC, UINT nCtlColor);
        afx_msg void OnEnChange();
    };
};
''')
w("good/App/Derived.cpp", '''#include "Derived.h"
BEGIN_MESSAGE_MAP(BaseView, CView)
    ON_WM_RBUTTONDBLCLK()
    ON_WM_PAINT()
END_MESSAGE_MAP()
BEGIN_MESSAGE_MAP(DerivedView, BaseView)
    ON_WM_KEYDOWN()
END_MESSAGE_MAP()
BEGIN_MESSAGE_MAP(Outer::InnerEdit, CEdit)
    ON_WM_CTLCOLOR_REFLECT()
    ON_CONTROL_REFLECT(EN_CHANGE, &Outer::InnerEdit::OnEnChange)
END_MESSAGE_MAP()
void BaseView::OnKeyDown(UINT nChar, UINT nRepCnt, UINT nFlags) {}
void BaseView::OnRButtonDblClk(UINT nFlags, CPoint point) {}
HBRUSH Outer::InnerEdit::CtlColor(CDC* pDC, UINT nCtlColor) { return nullptr; }
void Outer::InnerEdit::OnEnChange() {}
''')

# ---------------- 問題だらけのプロジェクト ----------------
w("bad/App/App.vcxproj", VCX % ("Application", ""))
w("bad/App/resource.h", '''#define IDR_MAINFRAME 128
#define IDD_ONE 101
#define IDD_TWO 101
#define IDC_X 1000
#define IDC_Y 1000
#define IDC_NODLG 1002
#define IDC_NOCTRL 1003
#define ID_A 32771
#define ID_B 32771
#define ID_NOUI 32773
#define ID_UNUSED 32799
#define IDD_FORM 102
#define IDC_EDIT1 1010
#define IDC_GO 1011
#define IDC_DEF2 1012
#define IDC_CHK 1013
#define IDC_GONE 1014
''')
w("bad/App/App.rc", '''#include "resource.h"
IDR_MAINFRAME MENU
BEGIN
    POPUP "&T"
    BEGIN
        MENUITEM "A",   ID_A
        MENUITEM "B",   ID_B
        MENUITEM "U",   ID_UNDEFINED
    END
END
IDR_NAMED MENU
BEGIN
    MENUITEM "N",   ID_A
END
IDD_ONE DIALOGEX 0, 0, 100, 100
BEGIN
    PUSHBUTTON      "X",IDC_X,10,10,50,14
    PUSHBUTTON      "Y",IDC_Y,10,30,50,14
END
IDD_TWO DIALOGEX 0, 0, 100, 100
BEGIN
    DEFPUSHBUTTON   "OK",IDOK,10,10,50,14
END
IDD_FORM DIALOGEX 0, 0, 100, 120
BEGIN
    EDITTEXT        IDC_EDIT1,10,10,50,14
    PUSHBUTTON      "Go",IDC_GO,10,30,50,14
    DEFPUSHBUTTON   "OK",IDOK,10,50,50,14
    DEFPUSHBUTTON   "&Alt",IDC_DEF2,10,70,50,14
    CHECKBOX        "&Allow",IDC_CHK,10,90,50,14
END
IDD_OLD AFX_DIALOG_LAYOUT
BEGIN
    0
END
GUIDELINES DESIGNINFO
BEGIN
    IDD_GHOST, DIALOG
    BEGIN
        LEFTMARGIN, 7
    END
END
''', "utf-16")
w("bad/App/BadView.h", '''#pragma once
class BadView : public CView
{
    DECLARE_MESSAGE_MAP()
public:
    afx_msg void OnB();
    afx_msg void OnWrong(int x);
    afx_msg void OnOrphan();
    void OnNoAfx();
    afx_msg void OnNoUi();
    afx_msg void OnNoDlg();
    afx_msg void OnA();
    afx_msg void OnA2();
    void DoDataExchange(CDataExchange* pDX);
};
class NoDecl : public CView
{
public:
    int x;
};
class NoMap : public CView
{
    DECLARE_MESSAGE_MAP()
};
''')
w("bad/App/BadView.cpp", '''#include "BadView.h"
BEGIN_MESSAGE_MAP(BadView, CView)
    ON_COMMAND(ID_A, &BadView::OnA)
    ON_COMMAND(ID_A, &BadView::OnA2)
    ON_COMMAND(ID_B, &BadView::OnB)
    ON_COMMAND(ID_NOUI, &BadView::OnNoUi)
    ON_COMMAND(ID_NOTDECLARED, &BadView::OnNotDeclared)
    ON_COMMAND(ID_WRONG, &BadView::OnWrong)
    ON_COMMAND(ID_NOAFX, &BadView::OnNoAfx)
    ON_BN_CLICKED(IDC_NODLG, &BadView::OnNoDlg)
END_MESSAGE_MAP()
BEGIN_MESSAGE_MAP(NoDecl, CView)
END_MESSAGE_MAP()
void BadView::OnA() {}
void BadView::OnA2() {}
void BadView::OnWrong(int x) {}
void BadView::OnNoAfx() {}
void BadView::OnNoUi() {}
void BadView::OnNoDlg() {}
void BadView::DoDataExchange(CDataExchange* pDX)
{
    DDX_Control(pDX, IDC_NOCTRL, m_ctrl);
}
''')

w("bad/App/BadDlg.h", '''#pragma once
class FormDlg : public CDialog
{
public:
    enum { IDD = IDD_FORM };
    CListCtrl m_edit;
    CButton m_a;
    CString m_text;
    virtual BOOL OnInitDialog();
    virtual void DoDataExchange(CDataExchange* pDX);
};
class MissingDlg : public CDialogEx
{
public:
    enum { IDD = IDD_MISSING };
};
''')
w("bad/App/BadDlg.cpp", '''#include "BadDlg.h"
BOOL FormDlg::OnInitDialog() { return TRUE; }
void FormDlg::DoDataExchange(CDataExchange* pDX)
{
    DDX_Control(pDX, IDC_EDIT1, m_edit);
    DDX_Text(pDX, IDC_GONE, m_text);
    DDX_Control(pDX, IDC_DEF2, m_a);
    DDX_Control(pDX, IDC_CHK, m_a);
}
''')

# ---------------- 層の依存 ----------------
w("layers/Main/Main.vcxproj", VCX % ("Application", ""))
w("layers/Main/Main.cpp", "int main() { return 0; }\n")
w("layers/LogicLayer/LogicLayer.vcxproj", VCX % ("DynamicLibrary", refs("Main")))
w("layers/LogicLayer/Logic.cpp", '#include <afxwin.h>\nvoid f() { CWnd* w = nullptr; }\n')
w("layers/LogicLayer/pch.h", '#include <afxwin.h>\n')
w("layers/DataLayer/DataLayer.vcxproj", VCX % ("StaticLibrary", refs("LogicLayer")))
w("layers/DataLayer/Data.cpp", "int g() { return 1; }\n")
w("ok-layers/Main/Main.vcxproj", VCX % ("Application", refs("LogicLayer")))
w("ok-layers/LogicLayer/LogicLayer.vcxproj", VCX % ("DynamicLibrary", refs("DataLayer") + defs("_AFXEXT")))
w("ok-layers/LogicLayer/Logic.cpp", '#include <afx.h>\n#include <afxtempl.h>\nCString f() { return CString(); }\n')
w("ok-layers/LogicLayer/dllmain.cpp", EXT_MAIN)
w("ok-layers/DataLayer/DataLayer.vcxproj", VCX % ("StaticLibrary", ""))
w("ok-layers/DataLayer/Data.cpp", "int g() { return 1; }\n")

# ---------------- MFC の DLL の設定 (DLL001〜DLL008) ----------------
w("dll-ok/App/App.vcxproj", vcx("Application", refs("ExtOk", "StdOk")))
w("dll-ok/App/main.cpp", "int main() { return 0; }\n")
w("dll-ok/ExtOk/ExtOk.vcxproj", vcx("DynamicLibrary", defs("_AFXEXT")))
w("dll-ok/ExtOk/dllmain.cpp", EXT_MAIN)
w("dll-ok/StdOk/StdOk.vcxproj", vcx("DynamicLibrary", defs("_USRDLL")))
w("dll-ok/StdOk/StdOk.cpp", STD_APP)
w("dll-ok/StdOk/Api.h", STD_API_H)
w("dll-ok/StdOk/Func.cpp", STD_OK_CPP)
w("dll-ok/StdStaticOk/StdStaticOk.vcxproj", vcx("DynamicLibrary", defs("_USRDLL"), "Static"))
w("dll-ok/StdStaticOk/StdStaticOk.cpp", STD_APP)
w("dll-ok/StdStaticOk/Api.h", STD_API_H)
w("dll-ok/StdStaticOk/Func.cpp", '#include "Api.h"\nint Foo()\n{\n    return 1;\n}\nconst char* Bar(int x)\n{\n    return "a";\n}\n')
w("dll-ok/Plain/Plain.vcxproj", vcx("DynamicLibrary", defs("_USRDLL"), "false"))
w("dll-ok/Plain/Plain.cpp", "int Plain() { return 1; }\n")

# ---------------- 画面を持つ層 (UI DLL): 名前に Ui / View / Dialog の語を含む DLL ----------------
UI_CODE = '#include <afxwin.h>\nclass GreetingDialog : public CDialog\n{\n};\nvoid f() { AfxMessageBox(L"x"); CWnd* w = nullptr; }\n'
w("ui-ok/App/App.vcxproj", vcx("Application", refs("UiLayer", "LogicLayer")))
w("ui-ok/App/main.cpp", "int main() { return 0; }\n")
w("ui-ok/UiLayer/UiLayer.vcxproj", vcx("DynamicLibrary", refs("LogicLayer") + defs("_USRDLL")))
w("ui-ok/UiLayer/Dlg.cpp", UI_CODE)
w("ui-ok/UiLayer/App.cpp", STD_APP)
w("ui-ok/LogicLayer/LogicLayer.vcxproj", vcx("DynamicLibrary", defs("_USRDLL")))
w("ui-ok/LogicLayer/Logic.cpp", "int g() { return 1; }\n" + STD_APP)
w("ui-bad/LogicLayer/LogicLayer.vcxproj", vcx("DynamicLibrary", refs("UiLayer") + defs("_USRDLL")))
w("ui-bad/LogicLayer/Logic.cpp", "int g() { return 1; }\n" + STD_APP)
w("ui-bad/UiLayer/UiLayer.vcxproj", vcx("DynamicLibrary", refs("App") + defs("_USRDLL")))
w("ui-bad/UiLayer/Dlg.cpp", UI_CODE + STD_APP)
w("ui-bad/App/App.vcxproj", vcx("Application"))
w("ui-bad/App/main.cpp", "int main() { return 0; }\n")
w("ui-name/PanelLayer/PanelLayer.vcxproj", vcx("DynamicLibrary", defs("_USRDLL")))
w("ui-name/PanelLayer/Dlg.cpp", UI_CODE + STD_APP)

w("dll-bad/Both/Both.vcxproj", vcx("DynamicLibrary", defs("_USRDLL;_AFXEXT")))
w("dll-bad/Both/dllmain.cpp", EXT_MAIN)
w("dll-bad/ExtStatic/ExtStatic.vcxproj", vcx("DynamicLibrary", defs("_AFXEXT"), "Static"))
w("dll-bad/ExtStatic/dllmain.cpp", EXT_MAIN)
w("dll-bad/ExtNoInit/ExtNoInit.vcxproj", vcx("DynamicLibrary", defs("_AFXEXT")))
w("dll-bad/ExtNoInit/a.cpp", "int f() { return 1; }\n")
w("dll-bad/ExtNoTerm/ExtNoTerm.vcxproj", vcx("DynamicLibrary", defs("_AFXEXT")))
w("dll-bad/ExtNoTerm/dllmain.cpp", '#include <afxwin.h>\n#include <afxdllx.h>\nstatic AFX_EXTENSION_MODULE ExtDLL = { false, nullptr };\nextern "C" int APIENTRY DllMain(HINSTANCE h, DWORD r, LPVOID)\n{\n    if (r == DLL_PROCESS_ATTACH) { AfxInitExtensionModule(ExtDLL, h); }\n    return 1;\n}\n')
w("dll-bad/NoKind/NoKind.vcxproj", vcx("DynamicLibrary"))
w("dll-bad/NoKind/a.cpp", "int f() { return 1; }\n")
w("dll-bad/StdNoApp/StdNoApp.vcxproj", vcx("DynamicLibrary", defs("_USRDLL")))
w("dll-bad/StdNoApp/a.cpp", "int f() { return 1; }\n")
w("dll-bad/StdNoState/StdNoState.vcxproj", vcx("DynamicLibrary", defs("_USRDLL")))
w("dll-bad/StdNoState/App.cpp", STD_APP)
w("dll-bad/StdNoState/Api.h", STD_API_H)
w("dll-bad/StdNoState/Func.cpp", '#include "Api.h"\n#include <afxwin.h>\nint Foo()\n{\n    return 1;\n}\nconst char* Bar(int x)\n{\n    CString s;\n    AFX_MANAGE_STATE(AfxGetStaticModuleState());\n    return "a";\n}\n')
w("dll-bad/MainStatic/MainStatic.vcxproj", vcx("Application", refs("ExtOk"), "Static"))
w("dll-bad/MainStatic/main.cpp", "int main() { return 0; }\n")
w("dll-bad/MainNoMfc/MainNoMfc.vcxproj", vcx("Application", refs("ExtOk"), "false"))
w("dll-bad/MainNoMfc/main.cpp", "int main() { return 0; }\n")
w("dll-bad/ExtOkTest/ExtOkTest.vcxproj", vcx("Application", refs("ExtOk"), "false"))
w("dll-bad/ExtOkTest/main.cpp", "int main() { return 0; }\n")
w("dll-bad/ExtOk/ExtOk.vcxproj", vcx("DynamicLibrary", defs("_AFXEXT")))
w("dll-bad/ExtOk/dllmain.cpp", EXT_MAIN)
# ---------------- UI004 (UI テストのプロジェクトがあるときの、IDC_STATIC のままの操作対象) ----------------
RC_UI = '''#include "resource.h"
#include "afxres.h"
IDD_MAIN DIALOGEX 0, 0, 200, 120
CAPTION "Main"
FONT 9, "MS Shell Dlg", 0, 0, 0x1
BEGIN
    DEFPUSHBUTTON   "OK",IDOK,10,10,50,14
    PUSHBUTTON      "Run",IDC_STATIC,10,30,50,14
    EDITTEXT        -1,10,50,80,14,ES_AUTOHSCROLL
    COMBOBOX        IDC_COMBO1,10,70,80,60,CBS_DROPDOWN
    COMBOBOX        IDC_COMBO1,10,90,80,60,CBS_DROPDOWN
    GROUPBOX        "Group",IDC_STATIC,5,5,190,100
    LTEXT           "label",IDC_STATIC,100,10,40,8
    CONTROL         "check",IDC_STATIC,"Button",BS_AUTOCHECKBOX | WS_TABSTOP,100,30,50,10
    CONTROL         "box",IDC_STATIC,"Button",BS_GROUPBOX,100,50,50,30
END
'''
RC_UI_OK = RC_UI.replace('PUSHBUTTON      "Run",IDC_STATIC', 'PUSHBUTTON      "Run",IDC_RUN_BTN').replace('EDITTEXT        -1', 'EDITTEXT        IDC_NAME_EDIT').replace('COMBOBOX        IDC_COMBO1,10,90', 'COMBOBOX        IDC_COMBO2,10,90').replace('"check",IDC_STATIC', '"check",IDC_CHECK1')
RES_UI = "#define IDD_MAIN 101\n#define IDC_RUN_BTN 1001\n#define IDC_NAME_EDIT 1002\n#define IDC_COMBO1 1003\n#define IDC_COMBO2 1004\n#define IDC_CHECK1 1005\n"
UITESTS = '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0-windows</TargetFramework></PropertyGroup></Project>'
for d, rc, ut in (("ui1", RC_UI, True), ("ui2", RC_UI, False), ("ui3", RC_UI_OK, True)):
    w(d + "/App/App.vcxproj", VCX % ("Application", ""))
    w(d + "/App/App.rc", rc, "utf-16")
    w(d + "/App/resource.h", RES_UI)
    w(d + "/App/App.cpp", "int main() { return 0; }\n")
    if ut:
        w(d + "/App.UITests/App.UITests.csproj", UITESTS)
# ---- DLG011 / DLG012: 画面モデルを使うダイアログの DDV_* と、型付きのメンバーの DDX_Text (v2.119.0) ----
RES_DDV = "#define IDD_ORDER 100\n#define IDD_GOOD 101\n#define IDD_LEGACY 102\n#define IDC_NAME 1001\n#define IDC_QTY 1002\n#define IDC_PRICE 1003\n#define IDC_CHK 1004\n"
RC_DDV = '''#include "resource.h"
#include "afxres.h"
IDD_ORDER DIALOGEX 0, 0, 200, 100
FONT 9, "MS Shell Dlg", 0, 0, 0x1
BEGIN
    EDITTEXT        IDC_NAME,10,10,80,14,ES_AUTOHSCROLL
    EDITTEXT        IDC_QTY,10,30,50,14,ES_AUTOHSCROLL
    EDITTEXT        IDC_PRICE,10,50,50,14,ES_AUTOHSCROLL
    CONTROL         "c",IDC_CHK,"Button",BS_AUTOCHECKBOX,10,70,50,14
    DEFPUSHBUTTON   "OK",IDOK,100,80,40,14
END
IDD_GOOD DIALOGEX 0, 0, 200, 100
FONT 9, "MS Shell Dlg", 0, 0, 0x1
BEGIN
    EDITTEXT        IDC_NAME,10,10,80,14,ES_AUTOHSCROLL
    EDITTEXT        IDC_QTY,10,30,50,14,ES_AUTOHSCROLL
    CONTROL         "c",IDC_CHK,"Button",BS_AUTOCHECKBOX,10,70,50,14
    DEFPUSHBUTTON   "OK",IDOK,100,80,40,14
END
IDD_LEGACY DIALOGEX 0, 0, 200, 100
FONT 9, "MS Shell Dlg", 0, 0, 0x1
BEGIN
    EDITTEXT        IDC_NAME,10,10,80,14,ES_AUTOHSCROLL
    EDITTEXT        IDC_QTY,10,30,50,14,ES_AUTOHSCROLL
    DEFPUSHBUTTON   "OK",IDOK,100,80,40,14
END
'''
w("ddv/App/App.vcxproj", VCX % ("Application", ""))
w("ddv/App/resource.h", RES_DDV)
w("ddv/App/App.rc", RC_DDV, "utf-16")
w("ddv/App/Dlgs.h", '''#pragma once
class OrderScreenModelInterface;
class OrderDlg : public CDialog
{
public:
    OrderDlg(OrderScreenModelInterface& model, CWnd* pParent = nullptr);
    enum { IDD = IDD_ORDER };
    CString m_name;
    unsigned int m_qty;
    double m_price;
    int m_check;
    virtual void DoDataExchange(CDataExchange* pDX);
private:
    OrderScreenModelInterface& m_model;
};
class GoodDlg : public CDialog
{
public:
    GoodDlg(OrderScreenModelInterface& model, CWnd* pParent = nullptr);
    enum { IDD = IDD_GOOD };
    CString m_name;
    CString m_qty;
    int m_check;
    virtual void DoDataExchange(CDataExchange* pDX);
private:
    OrderScreenModelInterface& m_model;
};
class LegacyDlg : public CDialog
{
public:
    enum { IDD = IDD_LEGACY };
    CString m_name;
    int m_qty;
    virtual void DoDataExchange(CDataExchange* pDX);
};
''')
w("ddv/App/Dlgs.cpp", '''#include "Dlgs.h"
void OrderDlg::DoDataExchange(CDataExchange* pDX)
{
    CDialog::DoDataExchange(pDX);
    DDX_Text(pDX, IDC_NAME, m_name);
    DDV_MaxChars(pDX, m_name, 20);
    DDX_Text(pDX, IDC_QTY, m_qty);
    DDV_MinMaxUInt(pDX, m_qty, 1, 99);
    DDX_Text(pDX, IDC_PRICE, m_price);
    DDX_Check(pDX, IDC_CHK, m_check);
}
void GoodDlg::DoDataExchange(CDataExchange* pDX)
{
    CDialog::DoDataExchange(pDX);
    DDX_Text(pDX, IDC_NAME, m_name);
    DDX_Text(pDX, IDC_QTY, m_qty);
    DDX_Check(pDX, IDC_CHK, m_check);
    ExchangeModel(pDX);
}
void LegacyDlg::DoDataExchange(CDataExchange* pDX)
{
    CDialog::DoDataExchange(pDX);
    DDX_Text(pDX, IDC_NAME, m_name);
    DDV_MaxChars(pDX, m_name, 20);
    DDX_Text(pDX, IDC_QTY, m_qty);
    DDV_MinMaxInt(pDX, m_qty, 1, 99);
}
''')
w("empty/readme.txt", "no mfc here\n")
# ---- APP001: CWinApp 派生クラスが、.rc のメニュー・ツールバーのアプリ標準 ID (ID_FILE_NEW / ID_FILE_OPEN / ID_FILE_PRINT_SETUP / ID_APP_ABOUT) を結びつけているか (v2.124.0) ----
RES_APP = "#define IDR_MAINFRAME 128\n#define IDD_ABOUTBOX 100\n#define ID_FILE_NEW 57600\n#define ID_FILE_OPEN 57601\n#define ID_FILE_PRINT_SETUP 57603\n#define ID_APP_ABOUT 57664\n#define ID_APP_EXIT 57665\n#define ID_FILE_SAVE 57603\n"
def rc_app(items):
    return '#include "resource.h"\n#include "afxres.h"\nIDR_MAINFRAME MENU\nBEGIN\n    POPUP "File"\n    BEGIN\n' + "".join(f'        MENUITEM "x", {i}\n' for i in items) + '    END\nEND\n'
def app_cpp(maps, extra=""):
    return ('#include <afxwin.h>\nclass SampleApp : public CWinApp\n{\npublic:\n    BOOL InitInstance() override;\n    afx_msg void OnAppAbout();\n    DECLARE_MESSAGE_MAP()\n};\n'
            + extra + 'BEGIN_MESSAGE_MAP(SampleApp, CWinApp)\n' + maps + 'END_MESSAGE_MAP()\n'
            'BOOL SampleApp::InitInstance() { return TRUE; }\nvoid SampleApp::OnAppAbout() {}\n')
ALL4 = ("ID_FILE_NEW", "ID_FILE_OPEN", "ID_FILE_PRINT_SETUP", "ID_APP_ABOUT", "ID_APP_EXIT")
# app1: ID_FILE_OPEN と ID_FILE_PRINT_SETUP の結びつけがない (メニューにはある)
# app2: すべて結びつけてある (ON_COMMAND と ON_COMMAND_EX。ID_APP_EXIT は CWinApp が処理するので、不要)
# app3: メニューにない ID は、結びつけがなくても指摘しない / CWinApp 派生クラスがないプロジェクト (ライブラリ) は対象外
for d, items, maps in (
    ("app1", ALL4, "    ON_COMMAND(ID_APP_ABOUT, &SampleApp::OnAppAbout)\n    ON_COMMAND(ID_FILE_NEW, &CWinApp::OnFileNew)\n"),
    ("app2", ALL4, "    ON_COMMAND(ID_APP_ABOUT, &SampleApp::OnAppAbout)\n    ON_COMMAND(ID_FILE_NEW, &CWinApp::OnFileNew)\n    ON_COMMAND_EX(ID_FILE_OPEN, &SampleApp::OnOpenEx)\n    ON_COMMAND(ID_FILE_PRINT_SETUP, &CWinApp::OnFilePrintSetup)\n"),
    ("app3", ("ID_FILE_SAVE", "ID_APP_EXIT"), "    ON_COMMAND(ID_APP_ABOUT, &SampleApp::OnAppAbout)\n"),
):
    w(d + "/App/App.vcxproj", VCX % ("Application", ""))
    w(d + "/App/resource.h", RES_APP)
    w(d + "/App/App.rc", rc_app(items), "utf-16")
    w(d + "/App/App.cpp", app_cpp(maps, "" if d != "app2" else "")
      .replace("afx_msg void OnAppAbout();", "afx_msg void OnAppAbout();\n    afx_msg BOOL OnOpenEx(UINT);"))
# app4: メインではなく、ほかのクラス (フレーム) の ON_COMMAND で結びつけている場合は、結びつけ済みとして扱う
w("app4/App/App.vcxproj", VCX % ("Application", ""))
w("app4/App/resource.h", RES_APP)
w("app4/App/App.rc", rc_app(("ID_FILE_NEW", "ID_FILE_OPEN")), "utf-16")
w("app4/App/App.cpp", app_cpp("    ON_COMMAND(ID_APP_ABOUT, &SampleApp::OnAppAbout)\n") +
  'class MainFrame : public CFrameWnd { public: afx_msg void OnNew(); afx_msg void OnOpen(); DECLARE_MESSAGE_MAP() };\n'
  'BEGIN_MESSAGE_MAP(MainFrame, CFrameWnd)\n    ON_COMMAND(ID_FILE_NEW, &MainFrame::OnNew)\n    ON_COMMAND(ID_FILE_OPEN, &MainFrame::OnOpen)\nEND_MESSAGE_MAP()\n'
  'void MainFrame::OnNew() {}\nvoid MainFrame::OnOpen() {}\n')
# app5: CWinApp 派生クラスのないプロジェクト (メニューだけを持つ DLL など) は、対象外
w("app5/Lib/Lib.vcxproj", VCX % ("DynamicLibrary", ""))
w("app5/Lib/resource.h", RES_APP)
w("app5/Lib/Lib.rc", rc_app(("ID_FILE_NEW", "ID_FILE_OPEN")), "utf-16")
w("app5/Lib/Lib.cpp", "#include <afxwin.h>\nvoid f() {}\n")

PYEOF

# ---- 正常なプロジェクト: 指摘なし (誤検出なし) ----
out="$(python3 -I "$S" "$T/good" --all)"; rc=$?
ok "good: rc=0" $([ $rc = 0 ] && echo 1 || echo 0)
ok "good: no findings (error 0 / warning 0 / info 0)" "$(has "$out" 'error 0 / warning 0 / info 0')"

# ---- UI004: UI テストのプロジェクトがあるとき、操作するコントロールの ID が IDC_STATIC のまま ----
out="$(python3 -I "$S" "$T/ui1" --all --max-lines 100)"
ok "UI004: PUSHBUTTON with IDC_STATIC" "$(has "$out" 'warning UI004 ダイアログ IDD_MAIN の操作できるコントロール (PUSHBUTTON "Run") の ID が IDC_STATIC のまま')"
ok "UI004: EDITTEXT with -1" "$(has "$out" '(EDITTEXT) の ID が -1 のまま')"
ok "UI004: CONTROL Button (checkbox) with IDC_STATIC" "$(has "$out" '(CONTROL "check") の ID が IDC_STATIC のまま')"
ok "UI004: duplicated control ID" "$(has "$out" 'コントロール ID IDC_COMBO1 が重複している')"
ok "UI004: exactly 4 findings (group box, static text and group-box CONTROL are not reported)" "$([ "$(grep -c ' UI004 ' <<<"$out")" = 4 ] && echo 1 || echo 0)"
out="$(python3 -I "$S" "$T/ui2" --all --max-lines 100)"
ok "UI004: not reported without a UITests project" "$([ "$(has "$out" ' UI004 ')" = 0 ] && echo 1 || echo 0)"
out="$(python3 -I "$S" "$T/ui3" --all --max-lines 100)"
ok "UI004: not reported when the controls have their own IDs" "$([ "$(has "$out" ' UI004 ')" = 0 ] && echo 1 || echo 0)"

# ---- DLG011 / DLG012: 画面モデルを使うダイアログの DDV_* と、型付きのメンバーの DDX_Text ----
out="$(python3 -I "$S" "$T/ddv" --all --max-lines 100)"
ok "DLG011: DDV_MaxChars in a screen-model dialog (names the class and the macro)" "$(has "$out" 'warning DLG011 OrderDlg: DDV_MaxChars')"
ok "DLG011: DDV_MinMaxUInt is reported too (one finding per DDV)" "$([ "$(grep -c ' DLG011 ' <<<"$out")" = 2 ] && echo 1 || echo 0)"
ok "DLG012: DDX_Text with an unsigned int member in a screen-model dialog" "$(has "$out" 'warning DLG012 OrderDlg: DDX_Text(IDC_QTY, m_qty) のメンバーの型 int')"
ok "DLG012: DDX_Text with a double member" "$(has "$out" 'DDX_Text(IDC_PRICE, m_price) のメンバーの型 double')"
ok "DLG012: exactly 2 findings (CString members and DDX_Check with an int are fine)" "$([ "$(grep -c ' DLG012 ' <<<"$out")" = 2 ] && echo 1 || echo 0)"
ok "DLG011/012: a screen-model dialog with CString DDX_Text and DDX_Check has no finding (GoodDlg)" "$([ "$(grep -c 'GoodDlg: DD[VX]_' <<<"$out")" = 0 ] && echo 1 || echo 0)"
ok "DLG011/012: a dialog that does not use a screen model is not reported even with DDV_ and a typed DDX_Text (LegacyDlg)" "$([ "$(grep -c 'LegacyDlg: DD[VX]_' <<<"$out")" = 0 ] && echo 1 || echo 0)"
ok "DLG011/012 are warnings (the exit code stays 0 without errors)" "$(python3 -I "$S" "$T/ddv" >/dev/null; [ $? = 0 ] && echo 1 || echo 0)"

# ---- APP001: CWinApp 派生クラスの、アプリ標準 ID の結びつけ ----
out="$(python3 -I "$S" "$T/app1" --all --max-lines 100)"
ok "APP001: ID_FILE_OPEN (in the menu, no ON_COMMAND) is reported" "$(has "$out" 'warning APP001 SampleApp: ID_FILE_OPEN')"
ok "APP001: ID_FILE_PRINT_SETUP is reported" "$(has "$out" 'APP001 SampleApp: ID_FILE_PRINT_SETUP')"
ok "APP001: exactly 2 findings (ID_FILE_NEW and ID_APP_ABOUT are bound, ID_APP_EXIT is handled by CWinApp)" "$([ "$(grep -c ' APP001 ' <<<"$out")" = 2 ] && echo 1 || echo 0)"
ok "APP001: it is a warning (the exit code stays 0 without errors)" "$(python3 -I "$S" "$T/app1" >/dev/null; [ $? = 0 ] && echo 1 || echo 0)"
out="$(python3 -I "$S" "$T/app2" --all --max-lines 100)"
ok "APP001: all bound (ON_COMMAND and ON_COMMAND_EX) -> no finding" "$([ "$(has "$out" ' APP001 ')" = 0 ] && echo 1 || echo 0)"
out="$(python3 -I "$S" "$T/app3" --all --max-lines 100)"
ok "APP001: IDs that are not in the menu are not reported" "$([ "$(has "$out" ' APP001 ')" = 0 ] && echo 1 || echo 0)"
out="$(python3 -I "$S" "$T/app4" --all --max-lines 100)"
ok "APP001: bound by another class (a frame) -> treated as bound" "$([ "$(has "$out" ' APP001 ')" = 0 ] && echo 1 || echo 0)"
out="$(python3 -I "$S" "$T/app5" --all --max-lines 100)"
ok "APP001: a project without a CWinApp-derived class is not checked" "$([ "$(has "$out" ' APP001 ')" = 0 ] && echo 1 || echo 0)"
for t in mfc mfc-mdi mfc-dialog; do
    python3 "$ROOT/skills/new-solution/scripts/new_solution.py" "$T/gen_app_${t//-/_}" --type "$t" --layers none --tests none >/dev/null 2>&1
    ok "APP001: generated --type $t has no APP001" "$([ -d "$T/gen_app_${t//-/_}" ] && [ "$(python3 -I "$S" "$T/gen_app_${t//-/_}" --all 2>&1 | grep -c ' APP001 ')" = 0 ] && echo 1 || echo 0)"
done

# ---- 問題だらけのプロジェクト: 各ルールが、検出される ----
out="$(python3 -I "$S" "$T/bad" --all --max-lines 200 --json "$T/bad.json")"; rc=$?
ok "bad: rc=1 (error あり)" $([ $rc = 1 ] && echo 1 || echo 0)
for code in RES001 RES002 RES003 RES004 RES005 MAP001 MAP002 MAP003 MAP004 MAP005 MAP006 MAP007 MAP008 UI001 UI002 UI003 DLG001 DLG002 DLG003 DLG004 DLG005 DLG006 DLG007 DLG008 DLG009 DLG010; do
    ok "bad: $code detected" "$(has "$out" " $code ")"
done
ok "bad: RES001 undefined ID is an error" "$(has "$out" 'error   RES001 未定義の ID: ID_UNDEFINED')"
ok "bad: RES001 named resource is only a warning" "$(has "$out" 'warning RES001 名前付きリソース: IDR_NAMED')"
ok "bad: RES002 names both IDs" "$(has "$out" 'ID_A=32771 と ID_B=32771')"
ok "bad: RES003 names the dialog" "$(has "$out" 'ダイアログ IDD_ONE')"
ok "bad: MAP001 for the undeclared handler" "$(has "$out" 'BadView::OnNotDeclared: メッセージマップにあるが、クラス (とプロジェクト内の基底クラス) に宣言されていない')"
ok "bad: MAP002 for the declared-only handler" "$(has "$out" 'BadView::OnB: 宣言されているが、定義が見つからない')"
ok "bad: MAP006 reports the parameter count" "$(has "$out" 'BadView::OnWrong: 引数の数が 1 個。ON_COMMAND の想定は 0 個')"
ok "bad: DLG001 DDX ID missing in the class's own dialog" "$(has "$out" 'FormDlg: DDX_Text の ID IDC_GONE が、ダイアログ IDD_FORM にない')"
ok "bad: DLG002 IDD not in .rc" "$(has "$out" 'MissingDlg: ダイアログ ID IDD_MISSING が .rc にない')"
ok "bad: DLG003 DDX_Control type vs control kind" "$(has "$out" 'DDX_Control(IDC_EDIT1, m_edit) の型 CListCtrl')"
ok "bad: DLG004 button without handler" "$(has "$out" 'ボタン IDC_GO に、ハンドラがない')"
ok "bad: DLG004 not reported for IDOK / default buttons handled by the base" "$([ "$(grep -c 'ボタン IDOK' <<<"$out")" = 0 ] && echo 1 || echo 0)"
ok "bad: DLG010 same member bound twice (names both IDs)" "$(has "$out" 'DDX_Control のメンバー m_a が、IDC_DEF2 と IDC_CHK の両方に渡されている')"
ok "bad: DLG010 is not reported for a member bound once" "$([ "$(grep -c 'DLG010' <<<"$out")" = 1 ] && echo 1 || echo 0)"
ok "bad: DLG005 two default buttons" "$(has "$out" 'ダイアログ IDD_FORM に、既定ボタンが 2 個ある')"
ok "bad: DLG006 OnInitDialog without base call" "$(has "$out" 'FormDlg::OnInitDialog が、基底クラスの OnInitDialog を呼んでいない')"
ok "bad: DLG007 DoDataExchange without base call" "$(has "$out" 'FormDlg::DoDataExchange が、基底クラスの DoDataExchange を呼んでいない')"
ok "bad: DLG008 duplicate mnemonic" "$(has "$out" 'ニーモニック &A が重複')"
ok "bad: UI003 skipped for DDX already checked as DLG001 (no double report)" "$([ "$(grep -c 'DDX/DDV のコントロール ID IDC_GONE' <<<"$out")" = 0 ] && echo 1 || echo 0)"
ok "bad: UI003 still reported for DDX in a non-dialog class" "$(has "$out" 'DDX/DDV のコントロール ID IDC_NOCTRL')"
ok "bad: DLG009 stale AFX_DIALOG_LAYOUT" "$(has "$out" 'AFX_DIALOG_LAYOUT IDD_OLD に対応するダイアログがない')"
ok "bad: stale layout is not reported as RES001" "$([ "$(grep -c 'RES001.*IDD_OLD' <<<"$out")" = 0 ] && echo 1 || echo 0)"
ok "bad: IDs in DESIGNINFO are not 'used' (no RES001 for IDD_GHOST)" "$([ "$(grep -c 'IDD_GHOST' <<<"$out")" = 0 ] && echo 1 || echo 0)"
ok "bad: standard IDs (IDOK) are not reported as undefined" "$([ "$(grep -c '未定義の ID: IDOK' <<<"$out")" = 0 ] && echo 1 || echo 0)"
ok "bad: json written" "$(python3 -c "import json,sys; d=json.load(open('$T/bad.json')); sys.exit(0 if d['counts']['error']>=8 and d['findings'] else 1)" && echo 1 || echo 0)"
out="$(python3 -I "$S" "$T/bad")"
ok "bad: info hidden by default" "$([ "$(grep -c ' info ' <<<"$out")" = 0 ] && echo 1 || echo 0)"

# ---- 層の依存 ----
out="$(python3 -I "$S" "$T/layers" --all --max-lines 100)"; rc=$?
ok "layers: rc=1" $([ $rc = 1 ] && echo 1 || echo 0)
ok "layers: LAY003 logic -> main" "$(has "$out" 'LogicLayer (logic) が Main (main) を参照している')"
ok "layers: LAY003 data -> logic" "$(has "$out" 'DataLayer (data) が LogicLayer (logic) を参照している')"
ok "layers: LAY001 GUI class in a library" "$(has "$out" 'GUI のクラス/関数 CWnd')"
ok "layers: LAY002 GUI header in a source file is a warning" "$(has "$out" 'warning LAY002')"
ok "layers: LAY002 in pch.h is only info" "$(has "$out" 'info    LAY002')"
out="$(python3 -I "$S" "$T/ok-layers" --all)"; rc=$?
ok "ok-layers: rc=0, no findings" "$([ $rc = 0 ] && [ "$(has "$out" 'error 0 / warning 0')" = 1 ] && echo 1 || echo 0)"

# ---- MFC の DLL の設定 ----
out="$(python3 -I "$S" "$T/dll-ok" --all --max-lines 100)"; rc=$?
ok "dll-ok: rc=0, error / warning なし、DLL の指摘なし (拡張 DLL・標準 DLL (共有/静的)・MFC なしの DLL が、正常。MFC の DLL の afxwin.h は、info の LAY002 だけ)" "$([ $rc = 0 ] && [ "$(has "$out" 'error 0 / warning 0')" = 1 ] && [ "$(grep -c ' DLL0' <<<"$out")" = 0 ] && echo 1 || echo 0)"
ok "dll-ok: MFC の DLL の LAY002 は info (warning にしない)" "$([ "$(has "$out" 'info    LAY002')" = 1 ] && [ "$(has "$out" 'warning LAY002')" = 0 ] && echo 1 || echo 0)"
out="$(python3 -I "$S" "$T/dll-bad" --all --max-lines 100)"; rc=$?
ok "dll-bad: rc=1" "$([ $rc = 1 ] && echo 1 || echo 0)"
ok "dll-bad: DLL001 _USRDLL と _AFXEXT の併用" "$(has "$out" 'Both: _USRDLL と _AFXEXT が、同じ構成で、両方')"
ok "dll-bad: DLL002 拡張 DLL で UseOfMfc が Dynamic でない" "$(has "$out" 'ExtStatic: MFC 拡張 DLL (_AFXEXT) だが、UseOfMfc が Dynamic でない')"
ok "dll-bad: DLL003 MFC 有効なのに _USRDLL も _AFXEXT もない" "$(has "$out" 'NoKind: UseOfMfc が有効だが')"
ok "dll-bad: DLL004 標準 DLL に CWinApp 派生がない" "$(has "$out" 'StdNoApp: MFC 標準 DLL に、CWinApp 派生')"
ok "dll-bad: DLL005 拡張 DLL に AfxInitExtensionModule がない" "$(has "$out" 'ExtNoInit: MFC 拡張 DLL に、DllMain の AfxInitExtensionModule がない')"
ok "dll-bad: DLL006 CDynLinkLibrary がない" "$(has "$out" 'ExtNoTerm: MFC 拡張 DLL に、new CDynLinkLibrary がない')"
ok "dll-bad: DLL006 AfxTermExtensionModule がない" "$(has "$out" 'ExtNoTerm: MFC 拡張 DLL に、AfxTermExtensionModule がない')"
ok "dll-bad: DLL007 AFX_MANAGE_STATE がない公開関数 (Foo)" "$(has "$out" '公開関数 Foo が、先頭で AFX_MANAGE_STATE を呼んでいない')"
ok "dll-bad: DLL007 AFX_MANAGE_STATE が先頭でない公開関数 (Bar)" "$(has "$out" '公開関数 Bar が、先頭で AFX_MANAGE_STATE を呼んでいない')"
ok "dll-bad: DLL008 静的 MFC のメインが拡張 DLL を参照" "$(has "$out" 'MainStatic: MFC 拡張 DLL ExtOk を参照しているが')"
ok "dll-bad: DLL008 MFC なしのメインが拡張 DLL を参照" "$(has "$out" 'MainNoMfc: MFC 拡張 DLL ExtOk を参照しているが')"
ok "dll-bad: DLL008 は、名前が Test で終わるプロジェクト (UseOfMfc=false で拡張 DLL を参照) を、検査しない (文書どおり)" "$([ "$(has "$out" 'ExtOkTest: MFC 拡張 DLL')" = 0 ] && echo 1 || echo 0)"
ok "mfc-check SKILL: DLL008 は、テスト (Test / Tests で終わる) を検査しない、と書いてある" "$(grep -q 'Test` / `Tests` で終わるプロジェクトは、検査しない' "$ROOT/skills/mfc-check/references/checks.md" && echo 1 || echo 0)"
ok "dll-bad: 正常なプロジェクト (ExtOk) には、指摘が出ない" "$([ "$(grep -c 'ExtOk: ' <<<"$out")" = 0 ] && echo 1 || echo 0)"

# ---- 画面を持つ層 (UI DLL) ----
out="$(python3 -I "$S" "$T/ui-ok" --all --max-lines 100)"; rc=$?
ok "ui-ok: 画面を持つ DLL (UiLayer) は、GUI のクラスを使っても、LAY001 / LAY002 が出ない (rc=0)" "$([ $rc = 0 ] && [ "$(has "$out" 'ライブラリ UiLayer')" = 0 ] && echo 1 || echo 0)"
out="$(python3 -I "$S" "$T/ui-bad" --all --max-lines 100)"; rc=$?
ok "ui-bad: ロジック層が、画面を持つ層を参照すると、LAY003" "$([ $rc = 1 ] && [ "$(has "$out" 'LogicLayer (logic) が UiLayer (ui) を参照している')" = 1 ] && echo 1 || echo 0)"
ok "ui-bad: 画面を持つ層が、メインを参照すると、LAY003" "$(has "$out" 'UiLayer (ui) が App (main) を参照している')"
out="$(python3 -I "$S" "$T/ui-name" --all)"; rc=$?
ok "ui-name: 名前に Ui / View / Dialog の語がない DLL は、GUI の使用を、LAY001 で指摘する" "$([ $rc = 1 ] && [ "$(has "$out" 'LAY001')" = 1 ] && echo 1 || echo 0)"
out="$(python3 -I "$S" "$T/ui-name" --all --ui PanelLayer)"; rc=$?
ok "ui-name: --ui PanelLayer で、画面を持つ層になり、LAY001 が出ない" "$([ $rc = 0 ] && [ "$(has "$out" 'LAY001')" = 0 ] && echo 1 || echo 0)"

# ---- 例外系 ----
out="$(python3 -I "$S" "$T/empty")"; rc=$?
ok "empty dir: rc=3, 'nothing to check'" "$([ $rc = 3 ] && [ "$(has "$out" 'nothing to check')" = 1 ] && echo 1 || echo 0)"
out="$(python3 -I "$S" "$T/no-such-dir")"; rc=$?
ok "bad args: rc=2" $([ $rc = 2 ] && echo 1 || echo 0)

# ---- 実プロジェクト (あれば。クラッシュしないこと。件数は問わない) ----
REAL="/mnt/c/workspace/macsignee/source/repos/cppsamples"
if [ -d "$REAL/GDiGraphicsSample" ]; then
    for d in CppSamples GDiGraphicsSample XMLiteSampleApp CharEncordingSample; do
        python3 -I "$S" "$REAL/$d" >/dev/null 2>"$T/err.txt"; rc=$?
        ok "real project $d: no crash (rc=$rc)" "$([ $rc -le 1 ] && [ ! -s "$T/err.txt" ] && echo 1 || echo 0)"
    done
fi

REAL2="/mnt/c/workspace/macsignee/source/repos/DoubleBufferSample"
if [ -d "$REAL2/DoubleBufferSample" ]; then
    out="$(python3 -I "$S" "$REAL2" 2>"$T/err2.txt")"; rc=$?
    # ソースに未コミットの変更がある間 (例: 確認のための一時的な編集) は、error が出てよい。クラッシュしないことだけを見る
    dirty="$(git -C "$REAL2" --no-optional-locks -c core.fileMode=false status --porcelain -- 'DoubleBufferSample/*.cpp' 'DoubleBufferSample/*.h' 'DoubleBufferSample/*.rc' 2>/dev/null)"
    if [ -z "$dirty" ]; then
        ok "real DoubleBufferSample: no crash, rc=0 (誤検出で error が出ない)" "$([ $rc = 0 ] && [ ! -s "$T/err2.txt" ] && echo 1 || echo 0)"
    else
        ok "real DoubleBufferSample: no crash (ソースに未コミットの変更があるので、rc は問わない)" "$([ $rc -le 1 ] && [ ! -s "$T/err2.txt" ] && echo 1 || echo 0)"
    fi
fi

# ---- ViewModel を含む名前は、画面を持つ層にしない (v2.53.4。solution_state.py と同じ規則)
ui_names="$(python3 -I - "$S" <<'PYEOF'
import importlib.util, sys
spec = importlib.util.spec_from_file_location("mck", sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
print(*[int(m.is_ui_name(n)) for n in ("ReportViewModel", "ViewModels", "ReportView", "UiLayer", "OrderDialog", "LogicLayer")])
PYEOF
)"
ok "is_ui_name: ReportViewModel / ViewModels は画面の層でない。ReportView / UiLayer / OrderDialog は画面の層。LogicLayer は違う" "$([ "$ui_names" = "0 0 1 1 1 0" ] && echo 1 || echo 0)"
# ---- MDI001: CMDIFrameWnd 派生が OnCreateClient を上書きせず、IDR_MAINFRAME のメニューが 2 項目未満 (v2.97.1。v2.60.1 の起動時 ASSERT の再発防止)
python3 -I - "$T" <<'PYEOF'
import os, sys
T = sys.argv[1]
def w(path, text):
    path = os.path.join(T, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").write(text.replace("\n", "\r\n").encode("utf-8"))
VCX = '<?xml version="1.0" encoding="utf-8"?>\n<Project xmlns="http://schemas.microsoft.com/developer/msbuild/2003">\n<PropertyGroup Label="Configuration"><ConfigurationType>Application</ConfigurationType><UseOfMfc>Dynamic</UseOfMfc></PropertyGroup>\n</Project>\n'
FRAME_PLAIN = "#pragma once\n#include <afxwin.h>\nclass CMainFrame : public CMDIFrameWnd\n{\n    DECLARE_DYNAMIC(CMainFrame)\n};\n"
FRAME_OVR = "#pragma once\n#include <afxwin.h>\nclass CMainFrame : public CMDIFrameWnd\n{\n    DECLARE_DYNAMIC(CMainFrame)\n    BOOL OnCreateClient(LPCREATESTRUCT lpcs, CCreateContext* pContext) override;\n};\n"
FRAME_CHILD = "#pragma once\n#include <afxwin.h>\nclass CBaseFrame : public CMDIFrameWnd\n{\n    DECLARE_DYNAMIC(CBaseFrame)\n    BOOL OnCreateClient(LPCREATESTRUCT lpcs, CCreateContext* pContext) override;\n};\nclass CMainFrame : public CBaseFrame\n{\n    DECLARE_DYNAMIC(CMainFrame)\n};\n"
FRAME_SDI = "#pragma once\n#include <afxwin.h>\nclass CMainFrame : public CFrameWnd\n{\n    DECLARE_DYNAMIC(CMainFrame)\n};\n"
RC1 = '#include "resource.h"\n#include "afxres.h"\nIDR_MAINFRAME MENU\nBEGIN\n    POPUP "&File"\n    BEGIN\n        MENUITEM "E&xit", ID_APP_EXIT\n    END\nEND\n'
RC4 = '#include "resource.h"\n#include "afxres.h"\nIDR_MAINFRAME MENU\nBEGIN\n    POPUP "&File"\n    BEGIN\n        MENUITEM "E&xit", ID_APP_EXIT\n        MENUITEM "&Open", ID_FILE_OPEN\n    END\n    POPUP "&Edit"\n    BEGIN\n        MENUITEM "&Undo", ID_EDIT_UNDO\n    END\n    POPUP "&Window"\n    BEGIN\n        MENUITEM "&Cascade", ID_WINDOW_CASCADE\n    END\n    POPUP "&Help"\n    BEGIN\n        MENUITEM "&About", ID_APP_ABOUT\n    END\nEND\n'
RESH = "#define IDR_MAINFRAME 128\n"
for name, frame, rc in [("mdi_bad", FRAME_PLAIN, RC1), ("mdi_override", FRAME_OVR, RC1), ("mdi_menu4", FRAME_PLAIN, RC4),
                        ("mdi_base_override", FRAME_CHILD, RC1), ("mdi_sdi", FRAME_SDI, RC1)]:
    w(f"{name}/App/App.vcxproj", VCX)
    w(f"{name}/App/resource.h", RESH)
    w(f"{name}/App/App.rc", rc)
    w(f"{name}/App/MainFrm.h", frame)
PYEOF
for c in mdi_bad mdi_override mdi_menu4 mdi_base_override mdi_sdi; do
  eval "mdi_out_$c=\"\$(python3 -I \"\$S\" \"\$T/$c\" 2>&1)\""
done
ok "MDI001: OnCreateClient を上書きせず、IDR_MAINFRAME のメニューが 1 項目 → warning" "$(has "$mdi_out_mdi_bad" 'MDI001')"
ok "MDI001: 報告の中に、フレームのクラス名 (CMainFrame) と、項目数がある" "$([ "$(has "$mdi_out_mdi_bad" 'CMainFrame')" = 1 ] && [ "$(has "$mdi_out_mdi_bad" '1 項目')" = 1 ] && echo 1 || echo 0)"
ok "MDI001: OnCreateClient を上書きしていれば、出ない" "$([ "$(has "$mdi_out_mdi_override" 'MDI001')" = 0 ] && echo 1 || echo 0)"
ok "MDI001: メニューが 4 項目 (File / Edit / Window / Help) なら、出ない" "$([ "$(has "$mdi_out_mdi_menu4" 'MDI001')" = 0 ] && echo 1 || echo 0)"
ok "MDI001: プロジェクトの中の基底クラスが OnCreateClient を上書きしていれば、派生のフレームでも出ない" "$([ "$(has "$mdi_out_mdi_base_override" 'MDI001')" = 0 ] && echo 1 || echo 0)"
ok "MDI001: SDI (CFrameWnd 派生) は、対象外" "$([ "$(has "$mdi_out_mdi_sdi" 'MDI001')" = 0 ] && echo 1 || echo 0)"
ok "MDI001: warning であり、error ではない (終了コード 0)" "$(python3 -I "$S" "$T/mdi_bad" >/dev/null 2>&1; [ $? = 0 ] && echo 1 || echo 0)"
# 生成物の MDI (v2.60.1 以降は OnCreateClient を上書きする) は、指摘なし
python3 "$ROOT/skills/new-solution/scripts/new_solution.py" "$T/gen_mdi" --type mfc-mdi --layers none --tests none >/dev/null 2>&1
ok "MDI001: 生成した --type mfc-mdi は、指摘なし" "$([ -d "$T/gen_mdi" ] && [ "$(python3 -I "$S" "$T/gen_mdi" 2>&1 | grep -c 'MDI001')" = 0 ] && echo 1 || echo 0)"

echo "PASS=$pass FAIL=$fail"
[ "$fail" = 0 ]
