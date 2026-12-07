#!/usr/bin/env python3
"""new_solution.py - フォルダの中に、「フォルダ名と同名の .slnx」と、メインのプロジェクト (と、必要なら層・テスト) を作る。

Usage:
  新規:        python3 new_solution.py <FOLDER> --type mfc|mfc-mdi|mfc-dialog|win32|console|dll|lib --layers none|logic|data|logic,data
                                       --tests none|gtest [--layer-kind dll|lib|mfc-lib|mfc-ext-dll|mfc-std-dll] [--namespace NS] [--toolset v145]
                                       [--gtest auto|vcpkg|source] [--dry-run]
               WPF (.NET): python3 new_solution.py <FOLDER> --type wpf --layers none|data|logic|viewmodel の組み合わせ --tests none|mstest
                                       [--namespace NS] [--tfm net10.0] [--mstest-version V] [--testsdk-version V] [--dry-run]
                           (層は、WPF 非依存のクラスライブラリ。viewmodel を作らないと、ViewModel は、アプリの中)
               または、--spec <仕様書> で、仕様書の「構成案」から、省略した項目を読み取る (明示した引数が優先)
  改行コードの規則 (.gitattributes) の確認と追加 (すでにあるプロジェクト用):
               python3 new_solution.py <FOLDER> --check-git          (読み取りだけ。状態と、提案の要否を出す)
               python3 new_solution.py <FOLDER> --add-gitattributes  (最小版の .gitattributes を作る。git の操作は、しない)
  テストの後付け: python3 new_solution.py <FOLDER> --tests gtest [--gtest auto|vcpkg|source] [--dry-run]
                 (すでにソリューションがあるフォルダで。テストのない DLL に、対応するテスト exe を足す)
                 .NET のソリューションなら: python3 new_solution.py <FOLDER> --tests mstest [--dry-run]
                 (テストのないクラスライブラリに、<名前>.Tests を足す)

  FOLDER   ソリューションを作るフォルダ。**フォルダ名が、ソリューション名・メインのプロジェクト名になる**
           (例: .../MFCTDDTest -> MFCTDDTest.slnx と、MFCTDDTest/MFCTDDTest.vcxproj)
  --type   メインの種類: mfc (MFC SDI) / mfc-mdi (MFC MDI) / mfc-dialog (MFC ダイアログベース) / win32 (Win32 デスクトップ) / console / dll / lib (静的ライブラリ)
           / winforms (WinForms、画面モデル。.NET。Form は IMainScreenModel を表示して操作を呼び、MainScreenModel が状態と規則を持つ。層は data / logic だけ)
           / csharp-dll (C# のクラスライブラリ。.NET。メイン自身が、テスト (MSTest) の対象。層は data / logic だけ)
           / wpf (WPF、MVVM。.NET。ソリューションは .slnx、各プロジェクトは SDK 形式の .csproj。NuGet の復元は、ウォッチャーのビルドが行う)
  --layers 作る層: logic -> LogicLayer、data -> DataLayer。none は、層を作らない。
           名前を変えるなら logic:OrderLogic,data:OrderData のように指定する (省略時の既定の名前は、作成後に変更もできる)
  --layer-kind 層の種類: 既定は、メインが MFC (mfc / mfc-mdi / mfc-dialog。MFC 三層) のとき mfc-ext-dll、MFC でないメインのとき dll。標準 DLL (mfc-std-dll)・通常の DLL (dll) は、明示して指定する / dll (通常の DLL) / lib (静的ライブラリ) / mfc-lib (MFC の静的ライブラリ。StaticLibrary、共有 MFC (UseOfMfc=Dynamic)、pch.h。メインが MFC (mfc / mfc-mdi / mfc-dialog) のときだけ。使う側の MFC の exe・MFC 標準 DLL・テスト exe も、UseOfMfc=Dynamic) / mfc-ext-dll (MFC 拡張 DLL。MFC の型・シリアライズを持ち込む層。メインが MFC (mfc / mfc-mdi / mfc-dialog) のときだけ) / mfc-std-dll (MFC 標準 DLL。共有 MFC。CWinApp 派生の theApp。エクスポート関数の先頭に AFX_MANAGE_STATE。メインは何でもよい)。全部の層に、同じ種類を使う
  --tests  gtest: 作った DLL / 静的ライブラリ (層と、メインが dll / lib ならメイン) に、<名前>Test (GoogleTest の exe) を作る。none: テストを作らない
  --gtest  GoogleTest の入れ方: auto (既定。vcpkg。すでに gtest プロジェクトがあれば source) /
           vcpkg (vcpkg.json に gtest を入れ、テスト exe に main.cpp を置く。baseline と install は、ウォッチャー経由: package_once.sh) /
           source (ThirdParty/googletest をビルド。ソースは、ウォッチャー経由で取得する: gtest_once.sh)。旧 NuGet 方式 (nuget) は、v2.31.0 で廃止
  --spec   仕様書 (docs/specs/*.md) の「## 構成案」の、次の行を読む: - メインの種類: / - 層: / - 層の種類: / - テスト: / - 名前空間: / - UIテスト: (none | flaui) / - TFM: (.NET のみ。例 net10.0)
           新規作成のときは、さらに、仕様書を取り込む (spec_import.py): 仕様書と「元:」のメモを docs/specs/・docs/ideas/ に置く (すでにあれば、そのまま)、
           「具体例」「境界値と異常系」の表から、テストケースの種 docs/specs/<名前>.cases.md を作る、CLAUDE.md に「## 仕様書」の節を足す

組み合わせの注意: メインが exe で --layers none のとき、--tests gtest は、テスト対象がないので、エラー (終了コード 2)。
          メインが dll / lib なら、メイン自身がテスト対象。
新規作成では、CLAUDE.md / .gitignore / .gitattributes (改行コードの規則。拡張子を列挙しない最小版) も作る (どれも、すでにあれば、上書きしない)。
テストの後付け (すでにソリューションがある) では、これらを作らない。
x64 の Debug / Release だけ。GoogleTest の vcpkg 方式は、vcpkg.json を書くだけで、取得はしない (このスクリプトは、ネットワークを使わない)。

終了コード: 0 成功 / 2 引数・組み合わせ・フォルダの問題 / 3 すでにある (何も書かない)
このスクリプトは、同じ skills フォルダの cpp-test-first/scripts/add_layer.py (C++) と、csharp-test-first/scripts/add_project.py (WPF) を、読み込んで使う
(WPF のものは、--type wpf / --tests mstest のときだけ、読み込む)。
"""
import argparse
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'cpp-test-first', 'scripts'))
sys.path.insert(0, HERE)
import msbuild_source as MS   # noqa: E402
try:
    import add_layer as AL
except ImportError:
    print('ERROR: cpp-test-first/scripts/add_layer.py が見つからない (cpp-test-first Skill も、配布されている必要がある)')
    sys.exit(2)

import add_ui_host as AUH   # noqa: E402  (画面モデルのひな形。mfc-dialog のメインにも使う)

die = AL.die

# 言語が混ざる指定 (.NET に C++ の層、C++ に .NET のテスト) で止めるときの案内。混在は /new-solution では作らない (正式な手順は /add-project)。
# エラー文の先頭に置く (文頭に「mstest に変える」があると、Claude が、その選択肢を出してしまう。TEST-PLAN 2-70 の MX1c)
MIX_HINT = '言語が混ざるソリューション (.NET + C++) は、/new-solution では作らない。片方で作り、/add-project で、もう片方の層を足す'
KIND = {'wpf': 'WPF (MVVM)', 'winforms': 'WinForms (ScreenModel)', 'csharp-dll': 'C# クラスライブラリ', 'mfc': 'MFC SDI', 'mfc-mdi': 'MFC MDI', 'mfc-dialog': 'MFC ダイアログ', 'mfc-lib': 'MFC 静的ライブラリ', 'mfc-ext-dll': 'MFC 拡張 DLL', 'mfc-std-dll': 'MFC 標準 DLL', 'win32': 'Win32 デスクトップ', 'console': 'コンソール', 'dll': 'DLL', 'lib': '静的ライブラリ'}
DOTNET_TYPES = ('wpf', 'winforms', 'csharp-dll')
MFC_TYPES = ('mfc', 'mfc-mdi', 'mfc-dialog')   # MFC の exe (mfc は SDI)
EXE_TYPES = ('console', 'win32') + MFC_TYPES    # exe の種類 (名前が Test で終わると、出力名を変える)
LIBRARY_TYPES = ('dll', 'lib')   # メイン自身が、テストの対象になる種類
LAYER_NAMES = {'data': 'DataLayer', 'logic': 'LogicLayer'}   # 作る順 (依存される側から)
WPF_LAYER_NAMES = {'data': 'DataLayer', 'logic': 'LogicLayer', 'viewmodel': 'ViewModels'}
WPF_LAYER_ORDER = ('data', 'logic', 'viewmodel')

# ---------------- メイン (exe) のソース ----------------
CONSOLE_MAIN = '''#include <iostream>

int main()
{
    std::cout << "@@NAME@@" << std::endl;
    return 0;
}
'''

WIN32_MAIN = '''#include <windows.h>
#include <cwchar>

namespace
{
    const wchar_t kClassName[] = L"@@NAME@@Window";

    LRESULT CALLBACK WndProc(HWND hWnd, UINT msg, WPARAM wParam, LPARAM lParam)
    {
        switch (msg)
        {
        case WM_PAINT:
        {
            PAINTSTRUCT ps;
            HDC hdc = ::BeginPaint(hWnd, &ps);
            const wchar_t text[] = L"@@NAME@@";
            ::TextOutW(hdc, 10, 10, text, static_cast<int>(std::wcslen(text)));
            ::EndPaint(hWnd, &ps);
            return 0;
        }
        case WM_DESTROY:
            ::PostQuitMessage(0);
            return 0;
        }
        return ::DefWindowProcW(hWnd, msg, wParam, lParam);
    }
}

int APIENTRY wWinMain(_In_ HINSTANCE hInstance, _In_opt_ HINSTANCE, _In_ LPWSTR, _In_ int nCmdShow)
{
    WNDCLASSEXW wc = {};
    wc.cbSize = sizeof(wc);
    wc.style = CS_HREDRAW | CS_VREDRAW;
    wc.lpfnWndProc = WndProc;
    wc.hInstance = hInstance;
    wc.hCursor = ::LoadCursorW(nullptr, IDC_ARROW);
    wc.hbrBackground = reinterpret_cast<HBRUSH>(COLOR_WINDOW + 1);
    wc.lpszClassName = kClassName;
    if (!::RegisterClassExW(&wc))
    {
        return 0;
    }

    HWND hWnd = ::CreateWindowW(kClassName, L"@@NAME@@", WS_OVERLAPPEDWINDOW,
        CW_USEDEFAULT, 0, CW_USEDEFAULT, 0, nullptr, nullptr, hInstance, nullptr);
    if (hWnd == nullptr)
    {
        return 0;
    }
    ::ShowWindow(hWnd, nCmdShow);
    ::UpdateWindow(hWnd);

    MSG msg;
    while (::GetMessageW(&msg, nullptr, 0, 0) > 0)
    {
        ::TranslateMessage(&msg);
        ::DispatchMessageW(&msg);
    }
    return static_cast<int>(msg.wParam);
}
'''

# Common Controls 6.0 以降 (ビジュアルスタイル) を使うための、コンパイラ指令 (UI デザインガイドライン UI-CTL-100)。
# 書式は、Microsoft Learn「Build Requirements for Windows Common Controls」(MFC) の、公式の例のとおり (ia64 は除く。それ以外は、else の '*')。
MFC_CC_MANIFEST = r'''
// Common Controls 6.0 以降 (ビジュアルスタイル) を使う (UI デザインガイドライン UI-CTL-100)。
// 文字セット (Unicode / MBCS) を問わず、適用できる (ウィザードは UNICODE のときだけ付けるが、MBCS でも効く)。
#if defined _M_IX86
#pragma comment(linker,"/manifestdependency:\"type='win32' name='Microsoft.Windows.Common-Controls' version='6.0.0.0' processorArchitecture='x86' publicKeyToken='6595b64144ccf1df' language='*'\"")
#elif defined _M_X64
#pragma comment(linker,"/manifestdependency:\"type='win32' name='Microsoft.Windows.Common-Controls' version='6.0.0.0' processorArchitecture='amd64' publicKeyToken='6595b64144ccf1df' language='*'\"")
#else
#pragma comment(linker,"/manifestdependency:\"type='win32' name='Microsoft.Windows.Common-Controls' version='6.0.0.0' processorArchitecture='*' publicKeyToken='6595b64144ccf1df' language='*'\"")
#endif
'''

# ウィザードの構成 (framework.h / targetver.h / pch.h / pch.cpp)。Common Controls 6.0 の指令は、ウィザードと同じく framework.h に置く。
MFC_TARGETVER_H = '''#pragma once

// SDKDDKVer.h をインクルードすると、利用できる最も上位の Windows プラットフォームが定義される。
// 以前の Windows 用にビルドするときは、SDKDDKVer.h の前に WinSDKVer.h をインクルードし、_WIN32_WINNT を設定する。

#include <SDKDDKVer.h>
'''
MFC_FRAMEWORK_H = '''#pragma once

#ifndef VC_EXTRALEAN
#define VC_EXTRALEAN            // Windows ヘッダーから使用されていない部分を除外する。
#endif

#include "targetver.h"

#define _ATL_CSTRING_EXPLICIT_CONSTRUCTORS      // 一部の CString コンストラクターは明示的。

// 一般的で無視しても安全な MFC の警告メッセージの一部の非表示を解除する。
#define _AFX_ALL_WARNINGS

#include <afxwin.h>         // MFC のコアおよび標準コンポーネント
#include <afxext.h>         // MFC の拡張部分

#ifndef _AFX_NO_OLE_SUPPORT
#include <afxdtctl.h>       // MFC の Internet Explorer 4 コモン コントロール サポート
#endif
#ifndef _AFX_NO_AFXCMN_SUPPORT
#include <afxcmn.h>         // MFC の Windows コモン コントロール サポート
#endif
''' + MFC_CC_MANIFEST
MFC_PCH_H = '''#pragma once

// プリコンパイル済みヘッダー。ここに列挙したファイルは、1 回だけコンパイルされる。
// 頻繁に更新するファイルを、ここに追加しない (追加すると、ビルドが、遅くなる)。
#include "framework.h"
'''
MFC_PCH_CPP = '''// pch.cpp: プリコンパイル済みヘッダーに対応するソース ファイル。
// プリコンパイル済みヘッダーを使うときは、このソース ファイルが必要 (削除しない)。

#include "pch.h"
'''
# res\ フォルダ (ウィザードの構成)。rc2 は、Visual Studio のリソース エディターでは、編集しないリソースを書くファイル (ASCII のみ)。
MFC_RC2 = '''//
// @@NAME@@.rc2 - resources not edited directly by Visual Studio
//

#ifdef APSTUDIO_INVOKED
#error this file is not editable by Visual Studio
#endif //APSTUDIO_INVOKED

/////////////////////////////////////////////////////////////////////////////
// Add manually edited resources here...

/////////////////////////////////////////////////////////////////////////////
'''


def make_ico(rgb):
    """16x16 の、単色のアイコン (32 ビット)。ウィザードの既定のアイコンの代わりの、置き場所の確保用 (あとで、差し替える)。"""
    import struct
    r, g, b = rgb
    n = 16
    px = bytearray()
    for y in range(n):                       # 下の行から (BMP の並び)
        for x in range(n):
            edge = x in (0, n - 1) or y in (0, n - 1)
            px += bytes((b // 2, g // 2, r // 2, 255)) if edge else bytes((b, g, r, 255))
    mask = bytes(n * 4)                      # AND マスク (16 行 x 4 バイト。すべて 0 = 不透明)
    dib = struct.pack('<IiiHHIIiiII', 40, n, n * 2, 1, 32, 0, len(px) + len(mask), 0, 0, 0, 0)
    body = dib + bytes(px) + mask
    entry = struct.pack('<BBBBHHII', n, n, 0, 0, 1, 32, len(body), 22)
    return struct.pack('<HHH', 0, 1, 1) + entry + body


# ---- MFC SDI (ウィザードの「MFC アプリケーション」SDI、メニュー バーとツール バー、ステータス バーの見た目と操作) ----
# 寄せる: CWinAppEx / CFrameWndEx、メニュー バー・ツール バー・ステータス バー、メニュー、アクセラレータ、バージョン情報、MRU、右クリック メニュー。
# 寄せない (決定済み): C 接頭辞 (AboutDlg)、x64 のみ、印刷・プレビュー、OLE、SHARED_HANDLERS、Win32 の構成。
# コードは、raw 文字列 (r''') で書く (TRACE0 の "\n" などを、そのまま出力するため)。
MFC_SDI_FRAMEWORK_H = MFC_FRAMEWORK_H.replace(
    '#endif\n\n// Common Controls 6.0',
    '#endif\n\n#include <afxcontrolbars.h>     // MFC におけるリボンとコントロール バーのサポート\n\n// Common Controls 6.0')
assert MFC_SDI_FRAMEWORK_H != MFC_FRAMEWORK_H, 'framework.h の置換に失敗した'

MFC_FILES = {
    'targetver.h': MFC_TARGETVER_H,
    'framework.h': MFC_SDI_FRAMEWORK_H,
    'pch.h': MFC_PCH_H,
    'pch.cpp': MFC_PCH_CPP,
    'Resource.h': r'''#pragma once
//{{NO_DEPENDENCIES}}
// ウィザードが生成する Resource.h と同じ ID (IDR_SAMPLETYPE は、ウィザードの IDR_<名前>TYPE の代わり)。

#define IDD_ABOUTBOX                100
#define IDR_POPUP_EDIT              119
#define ID_STATUSBAR_PANE1          120
#define ID_STATUSBAR_PANE2          121
#define IDS_STATUS_PANE1            122
#define IDS_STATUS_PANE2            123
#define IDS_TOOLBAR_STANDARD        124
#define IDS_TOOLBAR_CUSTOMIZE       125
#define ID_VIEW_CUSTOMIZE           126
#define IDR_MAINFRAME               128
#define IDR_MAINFRAME_256           129
#define IDR_SAMPLETYPE              130
#define IDR_HELP_MENU               131
#define IDS_EDIT_MENU               306

// 新しいオブジェクトの次の既定値
//
#ifdef APSTUDIO_INVOKED
#ifndef APSTUDIO_READONLY_SYMBOLS
#define _APS_NEXT_RESOURCE_VALUE    310
#define _APS_NEXT_CONTROL_VALUE     1000
#define _APS_NEXT_SYMED_VALUE       310
#define _APS_NEXT_COMMAND_VALUE     32771
#endif
#endif
''',
    'SampleApp.h': r'''#pragma once
#include "pch.h"

// アプリケーション本体 (UI 層)。ウィザードの MFC アプリ (SDI) と同じ構成 (CWinAppEx)。
class SampleApp : public CWinAppEx
{
public:
    SampleApp() noexcept;

    BOOL InitInstance() override;

    BOOL  m_bHiColorIcons;

    virtual void PreLoadState();
    virtual void LoadCustomState();
    virtual void SaveCustomState();

    afx_msg void OnAppAbout();
    DECLARE_MESSAGE_MAP()
};

extern SampleApp theApp;
''',
    'SampleApp.cpp': r'''#include "pch.h"
#include "afxwinappex.h"
#include "afxdialogex.h"
#include "SampleApp.h"
#include "MainFrame.h"
#include "SampleDoc.h"
#include "SampleView.h"
#include "Resource.h"

BEGIN_MESSAGE_MAP(SampleApp, CWinAppEx)
    ON_COMMAND(ID_APP_ABOUT, &SampleApp::OnAppAbout)
    // 標準のファイル基本ドキュメント コマンド。
    // CWinApp は、ID_FILE_NEW と ID_FILE_OPEN を割り当てない (ウィザードのアプリも、ここで割り当てている。TN022)。
    // 割り当てがないと、コマンドが App まで届いても、ハンドラーが見つからず、メニュー項目が、常に、グレーアウトする。
    ON_COMMAND(ID_FILE_NEW, &CWinAppEx::OnFileNew)
    ON_COMMAND(ID_FILE_OPEN, &CWinAppEx::OnFileOpen)
END_MESSAGE_MAP()

SampleApp::SampleApp() noexcept
{
    m_bHiColorIcons = TRUE;

    // TODO: 下のアプリケーション ID 文字列を一意の ID 文字列で置換する。推奨される
    // 文字列の形式は CompanyName.ProductName.SubProduct.VersionInformation。
    SetAppID(_T("@@NAME@@.AppID.NoVersion"));
}

// 唯一の SampleApp オブジェクト
SampleApp theApp;

BOOL SampleApp::InitInstance()
{
    // DPI 認識モードは、.vcxproj のマニフェストツールの設定 (EnableDpiAwareness) で、宣言している (UI-DPI-002)。

    // ビジュアル スタイル (ComCtl32.dll Version 6 以降) のために、InitCommonControlsEx() が要る。
    INITCOMMONCONTROLSEX InitCtrls;
    InitCtrls.dwSize = sizeof(InitCtrls);
    InitCtrls.dwICC = ICC_WIN95_CLASSES;
    InitCommonControlsEx(&InitCtrls);

    CWinAppEx::InitInstance();

    EnableTaskbarInteraction(FALSE);

    // 設定が格納されているレジストリ キーを変更する。
    // TODO: 会社名または組織名などの適切な文字列に、この文字列を変更する。
    SetRegistryKey(_T("アプリケーション ウィザードで生成されたローカル アプリケーション"));
    LoadStdProfileSettings(4);  // 標準の INI ファイルのオプションをロードする (MRU を含む)

    InitContextMenuManager();

    InitKeyboardManager();

    InitTooltipManager();
    CMFCToolTipInfo ttParams;
    ttParams.m_bVislManagerTheme = TRUE;
    theApp.GetTooltipManager()->SetTooltipParams(AFX_TOOLTIP_TYPE_ALL,
        RUNTIME_CLASS(CMFCToolTipCtrl), &ttParams);

    // アプリケーション用のドキュメント テンプレートを登録する。ドキュメント テンプレートは、
    // ドキュメント、フレーム ウィンドウ、ビューを結合する。
    auto* pDocTemplate = new CSingleDocTemplate(
        IDR_MAINFRAME,
        RUNTIME_CLASS(SampleDoc),
        RUNTIME_CLASS(MainFrame),       // メイン SDI フレーム ウィンドウ
        RUNTIME_CLASS(SampleView));
    AddDocTemplate(pDocTemplate);

    // DDE、file open など標準のシェル コマンドのコマンド ラインを解析する。
    CCommandLineInfo cmdInfo;
    ParseCommandLine(cmdInfo);

    // コマンド ラインで指定されたディスパッチ コマンドを処理する。
    if (!ProcessShellCommand(cmdInfo))
    {
        return FALSE;
    }

    // メイン ウィンドウが初期化されたので、表示と更新を行う。
    m_pMainWnd->ShowWindow(SW_SHOW);
    m_pMainWnd->UpdateWindow();
    return TRUE;
}

// アプリケーションのバージョン情報に使われる AboutDlg ダイアログ (ウィザードでは C 付きの名前。自作クラスには C を付けない)
class AboutDlg : public CDialogEx
{
    DECLARE_DYNAMIC(AboutDlg)

public:
    AboutDlg() noexcept;

    // ダイアログ データ
#ifdef AFX_DESIGN_TIME
    enum { IDD = IDD_ABOUTBOX };
#endif

protected:
    virtual void DoDataExchange(CDataExchange* pDX);    // DDX/DDV サポート

    DECLARE_MESSAGE_MAP()
};

IMPLEMENT_DYNAMIC(AboutDlg, CDialogEx)

AboutDlg::AboutDlg() noexcept : CDialogEx(IDD_ABOUTBOX)
{
}

void AboutDlg::DoDataExchange(CDataExchange* pDX)
{
    CDialogEx::DoDataExchange(pDX);
}

BEGIN_MESSAGE_MAP(AboutDlg, CDialogEx)
END_MESSAGE_MAP()

// ダイアログを実行するためのアプリケーション コマンド
void SampleApp::OnAppAbout()
{
    AboutDlg aboutDlg;
    aboutDlg.DoModal();
}

// SampleApp のカスタマイズの読み込みと保存方法

void SampleApp::PreLoadState()
{
    BOOL bNameValid;
    CString strName;
    bNameValid = strName.LoadString(IDS_EDIT_MENU);
    ASSERT(bNameValid);
    GetContextMenuManager()->AddMenu(strName, IDR_POPUP_EDIT);
}

void SampleApp::LoadCustomState()
{
}

void SampleApp::SaveCustomState()
{
}
''',
    'MainFrame.h': r'''#pragma once
#include "pch.h"

class MainFrame : public CFrameWndEx
{
protected: // シリアル化からのみ作成する。
    MainFrame() noexcept;
    DECLARE_DYNCREATE(MainFrame)

public:
    virtual BOOL PreCreateWindow(CREATESTRUCT& cs);

    // 実装
public:
    virtual ~MainFrame();
#ifdef _DEBUG
    virtual void AssertValid() const;
    virtual void Dump(CDumpContext& dc) const;
#endif

protected:  // コントロール バー用メンバー
    CMFCMenuBar       m_wndMenuBar;
    CMFCToolBar       m_wndToolBar;
    CMFCStatusBar     m_wndStatusBar;

    // 生成された、メッセージ割り当て関数
protected:
    afx_msg int OnCreate(LPCREATESTRUCT lpCreateStruct);
    afx_msg void OnViewCustomize();
    afx_msg LRESULT OnToolbarCreateNew(WPARAM wp, LPARAM lp);
    DECLARE_MESSAGE_MAP()
};
''',
    'MainFrame.cpp': r'''#include "pch.h"
#include "SampleApp.h"
#include "MainFrame.h"
#include "Resource.h"

#ifdef _DEBUG
#define new DEBUG_NEW
#endif

IMPLEMENT_DYNCREATE(MainFrame, CFrameWndEx)

BEGIN_MESSAGE_MAP(MainFrame, CFrameWndEx)
    ON_WM_CREATE()
    ON_COMMAND(ID_VIEW_CUSTOMIZE, &MainFrame::OnViewCustomize)
    ON_REGISTERED_MESSAGE(AFX_WM_CREATETOOLBAR, &MainFrame::OnToolbarCreateNew)
END_MESSAGE_MAP()

static UINT indicators[] =
{
    ID_SEPARATOR,           // ステータス ライン インジケーター
    ID_INDICATOR_CAPS,
    ID_INDICATOR_NUM,
    ID_INDICATOR_SCRL,
};

// MainFrame コンストラクション/デストラクション

MainFrame::MainFrame() noexcept
{
}

MainFrame::~MainFrame()
{
}

int MainFrame::OnCreate(LPCREATESTRUCT lpCreateStruct)
{
    if (CFrameWndEx::OnCreate(lpCreateStruct) == -1)
        return -1;

    BOOL bNameValid;

    if (!m_wndMenuBar.Create(this))
    {
        TRACE0("メニュー バーを作成できませんでした\n");
        return -1;      // 作成できない場合
    }

    m_wndMenuBar.SetPaneStyle(m_wndMenuBar.GetPaneStyle() | CBRS_SIZE_DYNAMIC | CBRS_TOOLTIPS | CBRS_FLYBY);

    // アクティブになったときメニュー バーにフォーカスを移動しない
    CMFCPopupMenu::SetForceMenuFocus(FALSE);

    if (!m_wndToolBar.CreateEx(this, TBSTYLE_FLAT, WS_CHILD | WS_VISIBLE | CBRS_TOP | CBRS_GRIPPER | CBRS_TOOLTIPS | CBRS_FLYBY | CBRS_SIZE_DYNAMIC) ||
        !m_wndToolBar.LoadToolBar(theApp.m_bHiColorIcons ? IDR_MAINFRAME_256 : IDR_MAINFRAME))
    {
        TRACE0("ツール バーの作成に失敗しました。\n");
        return -1;      // 作成できない場合
    }

    CString strToolBarName;
    bNameValid = strToolBarName.LoadString(IDS_TOOLBAR_STANDARD);
    ASSERT(bNameValid);
    m_wndToolBar.SetWindowText(strToolBarName);

    CString strCustomize;
    bNameValid = strCustomize.LoadString(IDS_TOOLBAR_CUSTOMIZE);
    ASSERT(bNameValid);
    m_wndToolBar.EnableCustomizeButton(TRUE, ID_VIEW_CUSTOMIZE, strCustomize);

    if (!m_wndStatusBar.Create(this))
    {
        TRACE0("ステータス バーの作成に失敗しました。\n");
        return -1;      // 作成できない場合
    }
    m_wndStatusBar.SetIndicators(indicators, sizeof(indicators) / sizeof(UINT));

    // TODO: ツール バーおよびメニュー バーをドッキング可能にしない場合は、この 5 つの行を削除する
    m_wndMenuBar.EnableDocking(CBRS_ALIGN_ANY);
    m_wndToolBar.EnableDocking(CBRS_ALIGN_ANY);
    EnableDocking(CBRS_ALIGN_ANY);
    DockPane(&m_wndMenuBar);
    DockPane(&m_wndToolBar);

    // Visual Studio 2005 スタイルのドッキング ウィンドウ動作を有効にする
    CDockingManager::SetDockingMode(DT_SMART);
    // Visual Studio 2005 スタイルのドッキング ウィンドウの自動非表示動作を有効にする
    EnableAutoHidePanes(CBRS_ALIGN_ANY);

    // すべてのユーザー インターフェイス要素の描画に使用される、ビジュアル マネージャーを設定する
    CMFCVisualManager::SetDefaultManager(RUNTIME_CLASS(CMFCVisualManagerVS2008));

    // ツール バーとドッキング ウィンドウ メニューの配置変更を有効にする
    EnablePaneMenu(TRUE, ID_VIEW_CUSTOMIZE, strCustomize, ID_VIEW_TOOLBAR);

    // ツール バーのクイック (Alt キーを押しながらドラッグ) カスタマイズを有効にする
    CMFCToolBar::EnableQuickCustomization();

    return 0;
}

BOOL MainFrame::PreCreateWindow(CREATESTRUCT& cs)
{
    if (!CFrameWndEx::PreCreateWindow(cs))
        return FALSE;
    // TODO: この位置で CREATESTRUCT cs を修正して Window クラスまたはスタイルを修正する。

    return TRUE;
}

// MainFrame の診断

#ifdef _DEBUG
void MainFrame::AssertValid() const
{
    CFrameWndEx::AssertValid();
}

void MainFrame::Dump(CDumpContext& dc) const
{
    CFrameWndEx::Dump(dc);
}
#endif //_DEBUG

// MainFrame メッセージ ハンドラー

void MainFrame::OnViewCustomize()
{
    CMFCToolBarsCustomizeDialog* pDlgCust = new CMFCToolBarsCustomizeDialog(this, TRUE /* メニューをスキャンする */);
    pDlgCust->Create();
}

LRESULT MainFrame::OnToolbarCreateNew(WPARAM wp, LPARAM lp)
{
    LRESULT lres = CFrameWndEx::OnToolbarCreateNew(wp, lp);
    if (lres == 0)
    {
        return 0;
    }

    CMFCToolBar* pUserToolbar = (CMFCToolBar*)lres;
    ASSERT_VALID(pUserToolbar);

    BOOL bNameValid;
    CString strCustomize;
    bNameValid = strCustomize.LoadString(IDS_TOOLBAR_CUSTOMIZE);
    ASSERT(bNameValid);

    pUserToolbar->EnableCustomizeButton(TRUE, ID_VIEW_CUSTOMIZE, strCustomize);
    return lres;
}
''',
    'SampleDoc.h': r'''#pragma once
#include "pch.h"

class SampleDoc : public CDocument
{
protected: // シリアル化からのみ作成する。
    SampleDoc() noexcept;
    DECLARE_DYNCREATE(SampleDoc)

    // オーバーライド
public:
    virtual BOOL OnNewDocument();
    virtual void Serialize(CArchive& ar);

    // 実装
public:
    virtual ~SampleDoc();
#ifdef _DEBUG
    virtual void AssertValid() const;
    virtual void Dump(CDumpContext& dc) const;
#endif

    // 生成された、メッセージ割り当て関数
protected:
    DECLARE_MESSAGE_MAP()
};
''',
    'SampleDoc.cpp': r'''#include "pch.h"
#include "SampleApp.h"
#include "SampleDoc.h"

#ifdef _DEBUG
#define new DEBUG_NEW
#endif

IMPLEMENT_DYNCREATE(SampleDoc, CDocument)

BEGIN_MESSAGE_MAP(SampleDoc, CDocument)
END_MESSAGE_MAP()

// SampleDoc コンストラクション/デストラクション

SampleDoc::SampleDoc() noexcept
{
    // TODO: この位置に 1 度だけ呼ばれる構築用のコードを追加する。
}

SampleDoc::~SampleDoc()
{
}

BOOL SampleDoc::OnNewDocument()
{
    if (!CDocument::OnNewDocument())
        return FALSE;

    // TODO: この位置に再初期化処理を追加する。
    // (SDI ドキュメントはこのドキュメントを再利用する。)

    return TRUE;
}

// SampleDoc のシリアル化

void SampleDoc::Serialize(CArchive& ar)
{
    if (ar.IsStoring())
    {
        // TODO: 格納するコードをここに追加する。
    }
    else
    {
        // TODO: 読み込むコードをここに追加する。
    }
}

// SampleDoc の診断

#ifdef _DEBUG
void SampleDoc::AssertValid() const
{
    CDocument::AssertValid();
}

void SampleDoc::Dump(CDumpContext& dc) const
{
    CDocument::Dump(dc);
}
#endif //_DEBUG
''',
    'SampleView.h': r'''#pragma once
#include "pch.h"
#include "SampleDoc.h"

class SampleView : public CView
{
protected: // シリアル化からのみ作成する。
    SampleView() noexcept;
    DECLARE_DYNCREATE(SampleView)

    // 属性
public:
    SampleDoc* GetDocument() const;

    // オーバーライド
public:
    virtual void OnDraw(CDC* pDC);  // このビューを描画するためにオーバーライドされる。

    // 実装
public:
    virtual ~SampleView();
#ifdef _DEBUG
    virtual void AssertValid() const;
    virtual void Dump(CDumpContext& dc) const;
#endif

    // 生成された、メッセージ割り当て関数
protected:
    afx_msg void OnRButtonUp(UINT nFlags, CPoint point);
    afx_msg void OnContextMenu(CWnd* pWnd, CPoint point);
    DECLARE_MESSAGE_MAP()
};

#ifndef _DEBUG  // SampleView.cpp のデバッグ バージョン
inline SampleDoc* SampleView::GetDocument() const
{
    return reinterpret_cast<SampleDoc*>(m_pDocument);
}
#endif
''',
    'SampleView.cpp': r'''#include "pch.h"
#include "SampleApp.h"
#include "SampleDoc.h"
#include "SampleView.h"
#include "Resource.h"

#ifdef _DEBUG
#define new DEBUG_NEW
#endif

IMPLEMENT_DYNCREATE(SampleView, CView)

BEGIN_MESSAGE_MAP(SampleView, CView)
    ON_WM_CONTEXTMENU()
    ON_WM_RBUTTONUP()
END_MESSAGE_MAP()

// SampleView コンストラクション/デストラクション

SampleView::SampleView() noexcept
{
    // TODO: 構築コードをここに追加する。
}

SampleView::~SampleView()
{
}

// SampleView の描画

void SampleView::OnDraw(CDC* pDC)
{
    SampleDoc* pDoc = GetDocument();
    ASSERT_VALID(pDoc);
    if (!pDoc)
        return;

    // TODO: この場所にネイティブ データ用の描画コードを追加する。
}

void SampleView::OnRButtonUp(UINT /* nFlags */, CPoint point)
{
    ClientToScreen(&point);
    OnContextMenu(this, point);
}

void SampleView::OnContextMenu(CWnd* /* pWnd */, CPoint point)
{
    theApp.GetContextMenuManager()->ShowPopupMenu(IDR_POPUP_EDIT, point.x, point.y, this, TRUE);
}

// SampleView の診断

#ifdef _DEBUG
void SampleView::AssertValid() const
{
    CView::AssertValid();
}

void SampleView::Dump(CDumpContext& dc) const
{
    CView::Dump(dc);
}

SampleDoc* SampleView::GetDocument() const // デバッグ以外のバージョンはインラインである。
{
    ASSERT(m_pDocument->IsKindOf(RUNTIME_CLASS(SampleDoc)));
    return (SampleDoc*)m_pDocument;
}
#endif //_DEBUG
''',
}

MFC_RC_TAIL = '''
#ifndef APSTUDIO_INVOKED
/////////////////////////////////////////////////////////////////////////////
// Resources edited outside Visual Studio.
#include "res\\@@NAME@@.rc2"
#endif
'''

MFC_MRU_STRINGS = ''.join(f'    ID_FILE_MRU_FILE{i:<8}"指定のドキュメントを開く"\n' for i in range(1, 17))

MFC_RC = r'''#include "Resource.h"
#ifndef APSTUDIO_INVOKED
#include "targetver.h"
#endif
#include "afxres.h"
#include "verrsrc.h"

// この .rc は、UTF-8 (BOM 付き) で書く。リソース コンパイラーに、UTF-8 だと伝える (日本語の文言を含むため)。
#pragma code_page(65001)

LANGUAGE LANG_JAPANESE, SUBLANG_DEFAULT

/////////////////////////////////////////////////////////////////////////////
//
// アイコン
//

// アプリケーションのアイコンをすべてのシステム上で維持するために、最も小さい ID 値のアイコンが最初に配置される。
IDR_MAINFRAME           ICON         "res\\@@NAME@@.ico"
IDR_SAMPLETYPE          ICON         "res\\@@NAME@@Doc.ico"

/////////////////////////////////////////////////////////////////////////////
//
// ビットマップ
//

IDR_MAINFRAME           BITMAP                  "res\\Toolbar.bmp"
IDR_MAINFRAME_256       BITMAP                  "res\\Toolbar256.bmp"

/////////////////////////////////////////////////////////////////////////////
//
// ツール バー
//

IDR_MAINFRAME TOOLBAR 16, 15
BEGIN
    BUTTON      ID_FILE_NEW
    BUTTON      ID_FILE_OPEN
    BUTTON      ID_FILE_SAVE
    SEPARATOR
    BUTTON      ID_EDIT_CUT
    BUTTON      ID_EDIT_COPY
    BUTTON      ID_EDIT_PASTE
    SEPARATOR
    BUTTON      ID_APP_ABOUT
END

IDR_MAINFRAME_256 TOOLBAR 16, 15
BEGIN
    BUTTON      ID_FILE_NEW
    BUTTON      ID_FILE_OPEN
    BUTTON      ID_FILE_SAVE
    SEPARATOR
    BUTTON      ID_EDIT_CUT
    BUTTON      ID_EDIT_COPY
    BUTTON      ID_EDIT_PASTE
    SEPARATOR
    BUTTON      ID_APP_ABOUT
END

/////////////////////////////////////////////////////////////////////////////
//
// メニュー
//

IDR_MAINFRAME MENU
BEGIN
    POPUP "ファイル(&F)"
    BEGIN
        MENUITEM "新規作成(&N)\tCtrl+N",                ID_FILE_NEW
        MENUITEM "開く(&O)...\tCtrl+O",                 ID_FILE_OPEN
        MENUITEM "上書き保存(&S)\tCtrl+S",              ID_FILE_SAVE
        MENUITEM "名前を付けて保存(&A)...",             ID_FILE_SAVE_AS
        MENUITEM SEPARATOR
        MENUITEM "最近使ったファイル",                  ID_FILE_MRU_FILE1,GRAYED
        MENUITEM SEPARATOR
        MENUITEM "アプリケーションの終了(&X)",          ID_APP_EXIT
    END
    POPUP "編集(&E)"
    BEGIN
        MENUITEM "元に戻す(&U)\tCtrl+Z",                ID_EDIT_UNDO
        MENUITEM SEPARATOR
        MENUITEM "切り取り(&T)\tCtrl+X",                ID_EDIT_CUT
        MENUITEM "コピー(&C)\tCtrl+C",                  ID_EDIT_COPY
        MENUITEM "貼り付け(&P)\tCtrl+V",                ID_EDIT_PASTE
    END
    POPUP "表示(&V)"
    BEGIN
        POPUP "ツール バーとドッキング ウィンドウ(&T)"
        BEGIN
            MENUITEM "<placeholder>",                   ID_VIEW_TOOLBAR
        END
        MENUITEM "ステータス バー(&S)",                 ID_VIEW_STATUS_BAR
    END
    POPUP "ヘルプ(&H)"
    BEGIN
        MENUITEM "@@NAME@@について(&A)...",            ID_APP_ABOUT
    END
END

IDR_POPUP_EDIT MENU
BEGIN
    POPUP "編集"
    BEGIN
        MENUITEM "切り取り(&T)\tCtrl+X",                ID_EDIT_CUT
        MENUITEM "コピー(&C)\tCtrl+C",                  ID_EDIT_COPY
        MENUITEM "貼り付け(&P)\tCtrl+V",                ID_EDIT_PASTE
    END
END

IDR_HELP_MENU MENU
BEGIN
    MENUITEM "@@NAME@@について(&A)...",                ID_APP_ABOUT
END

/////////////////////////////////////////////////////////////////////////////
//
// アクセラレータ
//

IDR_MAINFRAME ACCELERATORS
BEGIN
    "N",            ID_FILE_NEW,            VIRTKEY,CONTROL
    "O",            ID_FILE_OPEN,           VIRTKEY,CONTROL
    "S",            ID_FILE_SAVE,           VIRTKEY,CONTROL
    "Z",            ID_EDIT_UNDO,           VIRTKEY,CONTROL
    "X",            ID_EDIT_CUT,            VIRTKEY,CONTROL
    "C",            ID_EDIT_COPY,           VIRTKEY,CONTROL
    "V",            ID_EDIT_PASTE,          VIRTKEY,CONTROL
    VK_BACK,        ID_EDIT_UNDO,           VIRTKEY,ALT
    VK_DELETE,      ID_EDIT_CUT,            VIRTKEY,SHIFT
    VK_INSERT,      ID_EDIT_COPY,           VIRTKEY,CONTROL
    VK_INSERT,      ID_EDIT_PASTE,          VIRTKEY,SHIFT
    VK_F6,          ID_NEXT_PANE,           VIRTKEY
    VK_F6,          ID_PREV_PANE,           VIRTKEY,SHIFT
END

/////////////////////////////////////////////////////////////////////////////
//
// ダイアログ
//

IDD_ABOUTBOX DIALOGEX 0, 0, 170, 62
STYLE DS_SETFONT | DS_MODALFRAME | DS_FIXEDSYS | WS_POPUP | WS_CAPTION | WS_SYSMENU
CAPTION "@@NAME@@ について"
FONT 9, "MS UI Gothic"
BEGIN
    ICON            IDR_MAINFRAME,IDC_STATIC,14,14,21,20
    LTEXT           "@@NAME@@、バージョン 1.0",IDC_STATIC,42,14,114,8,SS_NOPREFIX
    LTEXT           "Copyright (C) 2026",IDC_STATIC,42,26,114,8
    DEFPUSHBUTTON   "OK",IDOK,113,41,50,14,WS_GROUP
END

/////////////////////////////////////////////////////////////////////////////
//
// バージョン
//

VS_VERSION_INFO     VERSIONINFO
  FILEVERSION       1,0,0,1
  PRODUCTVERSION    1,0,0,1
 FILEFLAGSMASK VS_FFI_FILEFLAGSMASK
#ifdef _DEBUG
 FILEFLAGS VS_FF_DEBUG
#else
 FILEFLAGS 0x0L
#endif
 FILEOS VOS_NT_WINDOWS32
 FILETYPE VFT_APP
 FILESUBTYPE VFT2_UNKNOWN
BEGIN
    BLOCK "StringFileInfo"
    BEGIN
        BLOCK "041104B0"
        BEGIN
            VALUE "CompanyName", "TODO: <会社名>"
            VALUE "FileDescription", "@@NAME@@"
            VALUE "FileVersion",     "1.0.0.1"
            VALUE "InternalName",    "@@NAME@@.exe"
            VALUE "LegalCopyright", "TODO: (c) <Company name>.  All rights reserved."
            VALUE "OriginalFilename","@@NAME@@.exe"
            VALUE "ProductName", "TODO: <製品名>"
            VALUE "ProductVersion",  "1.0.0.1"
        END
    END
    BLOCK "VarFileInfo"
    BEGIN
        VALUE "Translation", 0x0411, 1200
    END
END

/////////////////////////////////////////////////////////////////////////////
//
// ストリング テーブル
//

STRINGTABLE
BEGIN
    IDR_MAINFRAME           "@@NAME@@\n\n@@NAME@@\n\n\n@@NAME@@.Document\n@@NAME@@ Document"
END

STRINGTABLE
BEGIN
    AFX_IDS_APP_TITLE       "@@NAME@@"
    AFX_IDS_IDLEMESSAGE     "準備完了"
END

STRINGTABLE
BEGIN
    ID_INDICATOR_EXT        "EXT"
    ID_INDICATOR_CAPS       "CAP"
    ID_INDICATOR_NUM        "NUM"
    ID_INDICATOR_SCRL       "SCRL"
    ID_INDICATOR_OVR        "OVR"
    ID_INDICATOR_REC        "REC"
END

STRINGTABLE
BEGIN
    ID_FILE_NEW             "新しいドキュメントを作成\n新規作成"
    ID_FILE_OPEN            "既存のドキュメントを開く\n開く"
    ID_FILE_CLOSE           "作業中のドキュメントを閉じる\n閉じる"
    ID_FILE_SAVE            "作業中のドキュメントを上書きして保存\n保存"
    ID_FILE_SAVE_AS         "作業中のドキュメントを新しい名前で保存\n名前をつけて保存"
    ID_APP_ABOUT            "プログラム情報、バージョン、著作権を表示します。\nバージョン情報"
    ID_APP_EXIT             "アプリケーションを終了し、ドキュメントの保存を指示\n終了"
@@MRU@@    ID_NEXT_PANE            "次のウィンドウに切り替える\n次のペイン"
    ID_PREV_PANE            "前のウィンドウに切り替える\n前のペイン"
    ID_WINDOW_SPLIT         "作業中のウィンドウを分割\n分割"
    ID_EDIT_CLEAR           "選択範囲を消去\n消去"
    ID_EDIT_CLEAR_ALL       "すべて消去\nすべて消去"
    ID_EDIT_COPY            "選択範囲をコピーしてクリップボードに保存\nコピー"
    ID_EDIT_CUT             "選択範囲を切り取ってクリップボードに保存\n切り取り"
    ID_EDIT_FIND            "指定した文字列の検索\n検索"
    ID_EDIT_PASTE           "クリップボードの内容を貼り付け\n貼り付け"
    ID_EDIT_REPEAT          "直前に行った動作を繰り返す\n繰り返し"
    ID_EDIT_REPLACE         "指定した文字列を他の文字列で置換\n置換"
    ID_EDIT_SELECT_ALL      "ファイル内のすべてを選択\nすべて選択"
    ID_EDIT_UNDO            "直前に行った動作を元に戻す\n元に戻す"
    ID_EDIT_REDO            "取り消した操作をやり直す\nやり直す"
    ID_VIEW_STATUS_BAR      "ステータス バーの表示/非表示\nステータス バーの表示切り替え"
END

STRINGTABLE
BEGIN
    AFX_IDS_SCSIZE          "ウィンドウのサイズを変更"
    AFX_IDS_SCMOVE          "ウィンドウの位置を変更"
    AFX_IDS_SCMINIMIZE      "ウィンドウを最小化する"
    AFX_IDS_SCMAXIMIZE      "ウィンドウを最大化する"
    AFX_IDS_SCNEXTWINDOW    "次のドキュメント ウィンドウに切り替える"
    AFX_IDS_SCPREVWINDOW    "前のドキュメント ウィンドウに切り替える"
    AFX_IDS_SCCLOSE         "作業中のウィンドウを閉じ、変更したドキュメントの保存を指示"
    AFX_IDS_SCRESTORE       "ウィンドウを通常のサイズに戻す"
    AFX_IDS_SCTASKLIST      "タスク一覧をアクティブにする"
END

STRINGTABLE
BEGIN
    IDS_STATUS_PANE1        "ペイン 1"
    IDS_STATUS_PANE2        "ペイン 2"
    IDS_TOOLBAR_STANDARD    "標準"
    IDS_TOOLBAR_CUSTOMIZE   "カスタマイズ..."
    IDS_EDIT_MENU           "編集"
END
'''.replace('@@MRU@@', MFC_MRU_STRINGS) + MFC_RC_TAIL


def make_bmp(width, height, pixel):
    """24 ビットの BMP (下の行から、各行は 4 バイトの倍数)。pixel(x, y) -> (r, g, b)。y は上から数える。"""
    import struct
    row = (width * 3 + 3) // 4 * 4
    body = bytearray()
    for y in range(height - 1, -1, -1):
        line = bytearray()
        for x in range(width):
            r, g, b = pixel(x, y)
            line += bytes((b, g, r))
        body += line + bytes(row - len(line))
    head = b'BM' + struct.pack('<IHHI', 54 + len(body), 0, 0, 54) \
        + struct.pack('<IiiHHIIiiII', 40, width, height, 1, 24, 0, len(body), 0, 0, 0, 0)
    return head + bytes(body)


# ツール バーのボタンの絵 (16 x 15)。背景は、ウィザードと同じ RGB(192, 192, 192) (透過色)。あとで、本物の絵に差し替える (置き場所の確保用)。
_TB_BG = (192, 192, 192)
_TB_ICONS = [  # (x0, y0, x1, y1, 色) の四角 (外側の枠 + 中身)。新規作成・開く・保存・切り取り・コピー・貼り付け・バージョン情報
    [(3, 1, 12, 13, (60, 60, 60)), (4, 2, 11, 12, (255, 255, 255))],
    [(1, 4, 14, 13, (120, 90, 0)), (2, 5, 13, 12, (240, 200, 70))],
    [(2, 1, 13, 13, (30, 50, 120)), (4, 2, 11, 6, (255, 255, 255)), (5, 9, 10, 13, (150, 160, 190))],
    [(3, 1, 5, 8, (170, 30, 30)), (10, 1, 12, 8, (170, 30, 30)), (4, 8, 11, 13, (90, 90, 90))],
    [(2, 1, 9, 9, (60, 60, 60)), (3, 2, 8, 8, (255, 255, 255)), (6, 5, 13, 13, (60, 60, 60)), (7, 6, 12, 12, (255, 255, 255))],
    [(3, 3, 12, 13, (110, 70, 20)), (5, 1, 10, 4, (90, 90, 90)), (4, 5, 11, 12, (255, 255, 255))],
    [(2, 2, 13, 13, (30, 70, 160)), (3, 3, 12, 12, (90, 150, 230)), (7, 5, 8, 6, (255, 255, 255)), (7, 8, 8, 11, (255, 255, 255))],
]


def make_toolbar_bmp():
    def pixel(x, y):
        icon, cx = x // 16, x % 16
        c = _TB_BG
        for x0, y0, x1, y1, col in _TB_ICONS[icon]:
            if x0 <= cx <= x1 and y0 <= y <= y1:
                c = col
        return c
    return make_bmp(16 * len(_TB_ICONS), 15, pixel)


def make_user_images_bmp(n=11):
    """userimages.bmp (ウィザードの構成。ツール バーのカスタマイズで、利用者が使う絵の置き場所)。16 x 15 の絵が、n 個。"""
    def pixel(x, y):
        cx = x % 16
        return (90, 150, 230) if 3 <= cx <= 12 and 3 <= y <= 11 else _TB_BG
    return make_bmp(16 * n, 15, pixel)

# ---- MFC MDI (ウィザードの「MFC アプリケーション」MDI、タブ付き MDI、メニュー バーとツール バー、ステータス バー) ----
# SDI と同じもの (framework.h・pch・SampleApp.h・文書・ビュー) は、SDI の定義を使う。違うもの (アプリの文書テンプレート、フレーム 2 種、メニュー 2 種) だけ書く。
# 注意: CMDIFrameWndEx::OnCreateClient は、MDI のクライアント領域をサブクラス化する。MainFrame が OnCreateClient を上書きして
#       CreateClient(lpcs, nullptr) を呼ぶと、それを飛ばす (v2.60.1 の上書きは、CMDIFrameWnd の素のひな形のためのもので、やめた)。
#       既定の実装は、IDR_MAINFRAME のメニューの「右から 2 番目」を Window メニューと推測するので、IDR_MAINFRAME のメニューは、3 項目 (ファイル・表示・ヘルプ) にする (ウィザードと同じ。mfc-check の MDI001)。
def _replace_once(text, old, new):
    assert text.count(old) == 1, f'ひな形の置換に失敗した: {old[:40]!r}'
    return text.replace(old, new)


_mdi_app = _replace_once(MFC_FILES['SampleApp.cpp'], '#include "MainFrame.h"\n', '#include "MainFrame.h"\n#include "ChildFrame.h"\n')
_mdi_app = _replace_once(_mdi_app, r'''    auto* pDocTemplate = new CSingleDocTemplate(
        IDR_MAINFRAME,
        RUNTIME_CLASS(SampleDoc),
        RUNTIME_CLASS(MainFrame),       // メイン SDI フレーム ウィンドウ
        RUNTIME_CLASS(SampleView));
    AddDocTemplate(pDocTemplate);
''', r'''    auto* pDocTemplate = new CMultiDocTemplate(
        IDR_SAMPLETYPE,
        RUNTIME_CLASS(SampleDoc),
        RUNTIME_CLASS(ChildFrame),      // カスタム MDI 子フレーム
        RUNTIME_CLASS(SampleView));
    AddDocTemplate(pDocTemplate);

    // メイン MDI フレーム ウィンドウを作成する。
    auto* pMainFrame = new MainFrame;
    if (!pMainFrame->LoadFrame(IDR_MAINFRAME))
    {
        delete pMainFrame;
        return FALSE;
    }
    m_pMainWnd = pMainFrame;
''')
_mdi_app = _replace_once(_mdi_app, r'''    m_pMainWnd->ShowWindow(SW_SHOW);
    m_pMainWnd->UpdateWindow();
''', r'''    pMainFrame->ShowWindow(m_nCmdShow);
    pMainFrame->UpdateWindow();
''')

MFC_MDI_FILES = {k: MFC_FILES[k] for k in ('targetver.h', 'framework.h', 'pch.h', 'pch.cpp', 'SampleApp.h')}
MFC_MDI_FILES.update({
    'Resource.h': _replace_once(MFC_FILES['Resource.h'], '#define IDS_EDIT_MENU               306\n',
                                '#define IDS_EDIT_MENU               306\n#define ID_WINDOW_MANAGER           132\n'),
    'SampleApp.cpp': _mdi_app,
    'MainFrame.h': r'''#pragma once
#include "pch.h"

class MainFrame : public CMDIFrameWndEx
{
    DECLARE_DYNAMIC(MainFrame)
public:
    MainFrame() noexcept;

    // オーバーライド
public:
    virtual BOOL PreCreateWindow(CREATESTRUCT& cs);

    // 実装
public:
    virtual ~MainFrame();
#ifdef _DEBUG
    virtual void AssertValid() const;
    virtual void Dump(CDumpContext& dc) const;
#endif

protected:  // コントロール バー用メンバー
    CMFCMenuBar       m_wndMenuBar;
    CMFCToolBar       m_wndToolBar;
    CMFCStatusBar     m_wndStatusBar;

    // 生成された、メッセージ割り当て関数
protected:
    afx_msg int OnCreate(LPCREATESTRUCT lpCreateStruct);
    afx_msg void OnWindowManager();
    afx_msg void OnViewCustomize();
    afx_msg LRESULT OnToolbarCreateNew(WPARAM wp, LPARAM lp);
    DECLARE_MESSAGE_MAP()
};
''',
    'MainFrame.cpp': r'''#include "pch.h"
#include "SampleApp.h"
#include "MainFrame.h"
#include "Resource.h"

#ifdef _DEBUG
#define new DEBUG_NEW
#endif

// MainFrame

IMPLEMENT_DYNAMIC(MainFrame, CMDIFrameWndEx)

BEGIN_MESSAGE_MAP(MainFrame, CMDIFrameWndEx)
    ON_WM_CREATE()
    ON_COMMAND(ID_WINDOW_MANAGER, &MainFrame::OnWindowManager)
    ON_COMMAND(ID_VIEW_CUSTOMIZE, &MainFrame::OnViewCustomize)
    ON_REGISTERED_MESSAGE(AFX_WM_CREATETOOLBAR, &MainFrame::OnToolbarCreateNew)
END_MESSAGE_MAP()

static UINT indicators[] =
{
    ID_SEPARATOR,           // ステータス ライン インジケーター
    ID_INDICATOR_CAPS,
    ID_INDICATOR_NUM,
    ID_INDICATOR_SCRL,
};

// MainFrame コンストラクション/デストラクション

MainFrame::MainFrame() noexcept
{
}

MainFrame::~MainFrame()
{
}

int MainFrame::OnCreate(LPCREATESTRUCT lpCreateStruct)
{
    if (CMDIFrameWndEx::OnCreate(lpCreateStruct) == -1)
        return -1;

    BOOL bNameValid;

    CMDITabInfo mdiTabParams;
    mdiTabParams.m_style = CMFCTabCtrl::STYLE_3D_ONENOTE; // 使用可能なその他の視覚スタイル...
    mdiTabParams.m_bActiveTabCloseButton = TRUE;      // タブ領域の右部に [閉じる] ボタンを配置するには、FALSE に設定する
    mdiTabParams.m_bTabIcons = FALSE;    // MDI タブでドキュメント アイコンを有効にするには、TRUE に設定する
    mdiTabParams.m_bAutoColor = TRUE;    // MDI タブの自動色設定を無効にするには、FALSE に設定する
    mdiTabParams.m_bDocumentMenu = TRUE; // タブ領域の右端にあるドキュメント メニューを有効にする
    EnableMDITabbedGroups(TRUE, mdiTabParams);

    if (!m_wndMenuBar.Create(this))
    {
        TRACE0("メニュー バーを作成できませんでした\n");
        return -1;      // 作成できない場合
    }

    m_wndMenuBar.SetPaneStyle(m_wndMenuBar.GetPaneStyle() | CBRS_SIZE_DYNAMIC | CBRS_TOOLTIPS | CBRS_FLYBY);

    // アクティブになったときメニュー バーにフォーカスを移動しない
    CMFCPopupMenu::SetForceMenuFocus(FALSE);

    if (!m_wndToolBar.CreateEx(this, TBSTYLE_FLAT, WS_CHILD | WS_VISIBLE | CBRS_TOP | CBRS_GRIPPER | CBRS_TOOLTIPS | CBRS_FLYBY | CBRS_SIZE_DYNAMIC) ||
        !m_wndToolBar.LoadToolBar(theApp.m_bHiColorIcons ? IDR_MAINFRAME_256 : IDR_MAINFRAME))
    {
        TRACE0("ツール バーの作成に失敗しました。\n");
        return -1;      // 作成できない場合
    }

    CString strToolBarName;
    bNameValid = strToolBarName.LoadString(IDS_TOOLBAR_STANDARD);
    ASSERT(bNameValid);
    m_wndToolBar.SetWindowText(strToolBarName);

    CString strCustomize;
    bNameValid = strCustomize.LoadString(IDS_TOOLBAR_CUSTOMIZE);
    ASSERT(bNameValid);
    m_wndToolBar.EnableCustomizeButton(TRUE, ID_VIEW_CUSTOMIZE, strCustomize);

    if (!m_wndStatusBar.Create(this))
    {
        TRACE0("ステータス バーの作成に失敗しました。\n");
        return -1;      // 作成できない場合
    }
    m_wndStatusBar.SetIndicators(indicators, sizeof(indicators) / sizeof(UINT));

    // TODO: ツール バーおよびメニュー バーをドッキング可能にしない場合は、この 5 つの行を削除する
    m_wndMenuBar.EnableDocking(CBRS_ALIGN_ANY);
    m_wndToolBar.EnableDocking(CBRS_ALIGN_ANY);
    EnableDocking(CBRS_ALIGN_ANY);
    DockPane(&m_wndMenuBar);
    DockPane(&m_wndToolBar);

    // Visual Studio 2005 スタイルのドッキング ウィンドウ動作を有効にする
    CDockingManager::SetDockingMode(DT_SMART);
    // Visual Studio 2005 スタイルのドッキング ウィンドウの自動非表示動作を有効にする
    EnableAutoHidePanes(CBRS_ALIGN_ANY);

    // すべてのユーザー インターフェイス要素の描画に使用される、ビジュアル マネージャーを設定する
    CMFCVisualManager::SetDefaultManager(RUNTIME_CLASS(CMFCVisualManagerVS2008));

    // 拡張ウィンドウ管理ダイアログ ボックスを有効にする
    EnableWindowsDialog(ID_WINDOW_MANAGER, ID_WINDOW_MANAGER, TRUE);

    // ツール バーとドッキング ウィンドウ メニューの配置変更を有効にする
    EnablePaneMenu(TRUE, ID_VIEW_CUSTOMIZE, strCustomize, ID_VIEW_TOOLBAR);

    // ツール バーのクイック (Alt キーを押しながらドラッグ) カスタマイズを有効にする
    CMFCToolBar::EnableQuickCustomization();

    // ウィンドウ タイトル バーでドキュメント名とアプリケーション名の順序を切り替える。これにより、
    // ドキュメント名を縮小版で表示できるため、タスク バーの使用性が向上する。
    ModifyStyle(0, FWS_PREFIXTITLE);

    return 0;
}

BOOL MainFrame::PreCreateWindow(CREATESTRUCT& cs)
{
    if (!CMDIFrameWndEx::PreCreateWindow(cs))
        return FALSE;
    // TODO: この位置で CREATESTRUCT cs を修正して Window クラスまたはスタイルを修正する。

    return TRUE;
}

// MainFrame の診断

#ifdef _DEBUG
void MainFrame::AssertValid() const
{
    CMDIFrameWndEx::AssertValid();
}

void MainFrame::Dump(CDumpContext& dc) const
{
    CMDIFrameWndEx::Dump(dc);
}
#endif //_DEBUG

// MainFrame メッセージ ハンドラー

void MainFrame::OnWindowManager()
{
    ShowWindowsDialog();
}

void MainFrame::OnViewCustomize()
{
    CMFCToolBarsCustomizeDialog* pDlgCust = new CMFCToolBarsCustomizeDialog(this, TRUE /* メニューをスキャンする */);
    pDlgCust->Create();
}

LRESULT MainFrame::OnToolbarCreateNew(WPARAM wp, LPARAM lp)
{
    LRESULT lres = CMDIFrameWndEx::OnToolbarCreateNew(wp, lp);
    if (lres == 0)
    {
        return 0;
    }

    CMFCToolBar* pUserToolbar = (CMFCToolBar*)lres;
    ASSERT_VALID(pUserToolbar);

    BOOL bNameValid;
    CString strCustomize;
    bNameValid = strCustomize.LoadString(IDS_TOOLBAR_CUSTOMIZE);
    ASSERT(bNameValid);

    pUserToolbar->EnableCustomizeButton(TRUE, ID_VIEW_CUSTOMIZE, strCustomize);
    return lres;
}
''',
    'ChildFrame.h': r'''#pragma once
#include "pch.h"

class ChildFrame : public CMDIChildWndEx
{
    DECLARE_DYNCREATE(ChildFrame)
public:
    ChildFrame() noexcept;

    // オーバーライド
public:
    virtual BOOL PreCreateWindow(CREATESTRUCT& cs);

    // 実装
public:
    virtual ~ChildFrame();
#ifdef _DEBUG
    virtual void AssertValid() const;
    virtual void Dump(CDumpContext& dc) const;
#endif

    // 生成された、メッセージ割り当て関数
protected:
    DECLARE_MESSAGE_MAP()
};
''',
    'ChildFrame.cpp': r'''#include "pch.h"
#include "SampleApp.h"
#include "ChildFrame.h"

#ifdef _DEBUG
#define new DEBUG_NEW
#endif

// ChildFrame

IMPLEMENT_DYNCREATE(ChildFrame, CMDIChildWndEx)

BEGIN_MESSAGE_MAP(ChildFrame, CMDIChildWndEx)
END_MESSAGE_MAP()

// ChildFrame コンストラクション/デストラクション

ChildFrame::ChildFrame() noexcept
{
    // TODO: メンバー初期化コードをここに追加する。
}

ChildFrame::~ChildFrame()
{
}

BOOL ChildFrame::PreCreateWindow(CREATESTRUCT& cs)
{
    // TODO: CREATESTRUCT cs を変更して、Window クラスまたはスタイルを変更する。
    if (!CMDIChildWndEx::PreCreateWindow(cs))
        return FALSE;

    cs.style = WS_CHILD | WS_VISIBLE | WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU
        | FWS_ADDTOTITLE | WS_THICKFRAME;

    return TRUE;
}

// ChildFrame の診断

#ifdef _DEBUG
void ChildFrame::AssertValid() const
{
    CMDIChildWndEx::AssertValid();
}

void ChildFrame::Dump(CDumpContext& dc) const
{
    CMDIChildWndEx::Dump(dc);
}
#endif //_DEBUG
''',
    'SampleDoc.h': MFC_FILES['SampleDoc.h'],
    'SampleDoc.cpp': MFC_FILES['SampleDoc.cpp'],
    'SampleView.h': MFC_FILES['SampleView.h'],
    'SampleView.cpp': MFC_FILES['SampleView.cpp'],
})

# MDI の .rc: SDI の .rc から、メニュー・文書の文字列・ウィンドウの文字列だけを差し替える。
# メニューは 2 つ: IDR_MAINFRAME (子ウィンドウがないとき。ファイル・表示・ヘルプ) と、IDR_SAMPLETYPE (子ウィンドウがあるとき。ファイル・編集・表示・ウィンドウ・ヘルプ)。
_sdi_menu_start = MFC_RC.index('IDR_MAINFRAME MENU\n')
_sdi_menu_end = MFC_RC.index('IDR_POPUP_EDIT MENU\n')
_mdi_menus = r'''IDR_MAINFRAME MENU
BEGIN
    POPUP "ファイル(&F)"
    BEGIN
        MENUITEM "新規作成(&N)\tCtrl+N",                ID_FILE_NEW
        MENUITEM "開く(&O)...\tCtrl+O",                 ID_FILE_OPEN
        MENUITEM "閉じる(&C)",                          ID_FILE_CLOSE
        MENUITEM SEPARATOR
        MENUITEM "最近使ったファイル",                  ID_FILE_MRU_FILE1,GRAYED
        MENUITEM SEPARATOR
        MENUITEM "アプリケーションの終了(&X)",          ID_APP_EXIT
    END
    POPUP "表示(&V)"
    BEGIN
        POPUP "ツール バーとドッキング ウィンドウ(&T)"
        BEGIN
            MENUITEM "<placeholder>",                   ID_VIEW_TOOLBAR
        END
        MENUITEM "ステータス バー(&S)",                 ID_VIEW_STATUS_BAR
    END
    POPUP "ヘルプ(&H)"
    BEGIN
        MENUITEM "@@NAME@@について(&A)...",            ID_APP_ABOUT
    END
END

IDR_SAMPLETYPE MENU
BEGIN
    POPUP "ファイル(&F)"
    BEGIN
        MENUITEM "新規作成(&N)\tCtrl+N",                ID_FILE_NEW
        MENUITEM "開く(&O)...\tCtrl+O",                 ID_FILE_OPEN
        MENUITEM "閉じる(&C)",                          ID_FILE_CLOSE
        MENUITEM "上書き保存(&S)\tCtrl+S",              ID_FILE_SAVE
        MENUITEM "名前を付けて保存(&A)...",             ID_FILE_SAVE_AS
        MENUITEM SEPARATOR
        MENUITEM "最近使ったファイル",                  ID_FILE_MRU_FILE1,GRAYED
        MENUITEM SEPARATOR
        MENUITEM "アプリケーションの終了(&X)",          ID_APP_EXIT
    END
    POPUP "編集(&E)"
    BEGIN
        MENUITEM "元に戻す(&U)\tCtrl+Z",                ID_EDIT_UNDO
        MENUITEM SEPARATOR
        MENUITEM "切り取り(&T)\tCtrl+X",                ID_EDIT_CUT
        MENUITEM "コピー(&C)\tCtrl+C",                  ID_EDIT_COPY
        MENUITEM "貼り付け(&P)\tCtrl+V",                ID_EDIT_PASTE
    END
    POPUP "表示(&V)"
    BEGIN
        POPUP "ツール バーとドッキング ウィンドウ(&T)"
        BEGIN
            MENUITEM "<placeholder>",                   ID_VIEW_TOOLBAR
        END
        MENUITEM "ステータス バー(&S)",                 ID_VIEW_STATUS_BAR
    END
    POPUP "ウィンドウ(&W)"
    BEGIN
        MENUITEM "新しいウィンドウを開く(&N)",         ID_WINDOW_NEW
    END
    POPUP "ヘルプ(&H)"
    BEGIN
        MENUITEM "@@NAME@@について(&A)...",            ID_APP_ABOUT
    END
END

'''
MFC_MDI_RC = MFC_RC[:_sdi_menu_start] + _mdi_menus + MFC_RC[_sdi_menu_end:]
MFC_MDI_RC = _replace_once(MFC_MDI_RC,
    r'''    IDR_MAINFRAME           "@@NAME@@\n\n@@NAME@@\n\n\n@@NAME@@.Document\n@@NAME@@ Document"''',
    r'''    IDR_MAINFRAME           "@@NAME@@"
    IDR_SAMPLETYPE          "\n@@NAME@@\n@@NAME@@\n\n\n@@NAME@@.Document\n@@NAME@@ Document"''')
MFC_MDI_RC = _replace_once(MFC_MDI_RC, '    ID_NEXT_PANE ', r'''    ID_WINDOW_NEW           "作業中のドキュメントが表示された新しいウィンドウを表示\n新規ウィンドウ"
    ID_WINDOW_ARRANGE       "ウィンドウの下部にアイコンを整列\nアイコンの整列"
    ID_WINDOW_CASCADE       "ウィンドウを重ねて表示\n重ねて表示"
    ID_WINDOW_TILE_HORZ     "ウィンドウを並べて表示\n並べて表示"
    ID_WINDOW_TILE_VERT     "ウィンドウを並べて表示\n並べて表示"
    ID_NEXT_PANE ''')
MFC_MDI_RC = _replace_once(MFC_MDI_RC, '    AFX_IDS_SCTASKLIST      "タスク一覧をアクティブにする"\n',
    '    AFX_IDS_SCTASKLIST      "タスク一覧をアクティブにする"\n    AFX_IDS_MDICHILD        "ウィンドウをアクティブにする"\n')
MFC_MDI_RC = _replace_once(MFC_MDI_RC, '    IDS_EDIT_MENU           "編集"\n',
    '    IDS_EDIT_MENU           "編集"\n    ID_WINDOW_MANAGER       "ウィンドウ(&W)..."\n')


# ---- MFC ダイアログベース ----
MFC_DIALOG_FILES = {
    'targetver.h': MFC_TARGETVER_H,
    'framework.h': MFC_FRAMEWORK_H,
    'pch.h': MFC_PCH_H,
    'pch.cpp': MFC_PCH_CPP,
    'Resource.h': '''#pragma once
#define IDR_MAINFRAME           128
#define IDD_SAMPLE_DIALOG       101
#define IDC_NAME_EDIT           1001
#define IDC_GREETING_TEXT       1002
#define IDC_CLEAR_BUTTON        1003
#define IDC_ERROR_TEXT          1004
''',
    # ダイアログ ベースは、ドキュメントを持たず、File メニューの「新規作成」「開く」を要らない: メッセージマップを持たない。
    # SDI の SampleApp.h を共有しない (共有すると、DECLARE_MESSAGE_MAP だけが入り、BEGIN_MESSAGE_MAP がなく、リンクエラー = MAP004)。
    'SampleApp.h': '''#pragma once
#include "pch.h"

// アプリケーション本体 (UI 層)。
class SampleApp : public CWinApp
{
public:
    BOOL InitInstance() override;
};
''',
    'SampleApp.cpp': '''#include "pch.h"
#include "SampleApp.h"
#include "SampleDlg.h"
#include "SampleScreenModel.h"
#ifdef _DEBUG
#include "DebugScenarios.h"
#endif
#include "ScreenModelUi.h"

SampleApp theApp;

#ifdef _DEBUG
namespace
{
    // Main 画面のシナリオの初期状態を、画面モデルに当てる。知らないシナリオなら、false。
    // シナリオ: 空 (そのまま)、"NameEntered" (名前が入力ずみ)、"InvalidName" (名前が長すぎて、検査の誤りがある)。
    bool ApplyMainScenario(@@NS@@::SampleScreenModelInterface& model, const std::wstring& scenario)
    {
        if (scenario.empty())
        {
            return true;
        }
        if (scenario == L"NameEntered")
        {
            model.SetName(L"太郎");
            return true;
        }
        if (scenario == L"InvalidName")
        {
            model.SetName(std::wstring(21, L'あ'));
            return true;
        }
        return false;
    }
}
#endif

BOOL SampleApp::InitInstance()
{
    // DPI 認識モードは、.vcxproj のマニフェストツールの設定 (EnableDpiAwareness) で、宣言している (UI-DPI-002)。
    CWinApp::InitInstance();

    // 画面モデルを、組み立てる (composition root)。
    @@NS@@::SampleScreenModel model;
#ifdef _DEBUG
    // Debug のときだけ、環境変数 APP_FAKE_SCREENS で、画面ごとに、シナリオの初期状態を当てる (DebugScenarios.h も、Debug のときだけ、コンパイルされる)。
    // 一覧にあるのに、アプリにない画面・シナリオは、黙って無視せず、エラーで止める。
    const auto scenarios = DebugScenarios::ReadScenarios();
    const auto unknown = DebugScenarios::UnknownScreens(scenarios, { L"Main" });
    if (!unknown.empty())
    {
        AfxMessageBox(CString(L"APP_FAKE_SCREENS に、アプリにない画面がある: ") + ToCString(unknown.front()), MB_ICONERROR);
        return FALSE;
    }
    if (const auto scenario = DebugScenarios::ScenarioFor(scenarios, L"Main"))
    {
        if (!ApplyMainScenario(model, *scenario))
        {
            AfxMessageBox(CString(L"Main に、シナリオがない: ") + ToCString(*scenario), MB_ICONERROR);
            return FALSE;
        }
    }
#endif

    // 画面の状態と規則は、画面モデルが持つ。ダイアログは、画面モデルを受け取って、表示と操作だけをする。
    SampleDlg dlg(model);
    m_pMainWnd = &dlg;
    dlg.DoModal();

    // ダイアログを閉じたら、メッセージループに入らずに、アプリケーションを終える。
    return FALSE;
}
''',
    'SampleDlg.h': '''#pragma once
#include "pch.h"
#include "Resource.h"
#include "SampleScreenModelInterface.h"

// 状態と規則は、画面モデル (SampleScreenModelInterface) が持つ。ダイアログは、状態を表示し、操作 (SetName / Clear) を呼ぶだけ。
class SampleDlg : public CDialog
{
    DECLARE_DYNAMIC(SampleDlg)

public:
    enum { IDD = IDD_SAMPLE_DIALOG };

    explicit SampleDlg(@@NS@@::SampleScreenModelInterface& model, CWnd* pParent = nullptr);

protected:
    void DoDataExchange(CDataExchange* pDX) override;
    BOOL OnInitDialog() override;
    void OnOK() override;       // 確定。CDialog::OnOK() は呼ばず、検査 (DoDataExchange の中) に通ったときだけ閉じる

    afx_msg void OnDestroy();
    afx_msg HBRUSH OnCtlColor(CDC* dc, CWnd* wnd, UINT ctlColor);
    afx_msg void OnInputChanged();
    afx_msg void OnClear();
    DECLARE_MESSAGE_MAP()

private:
    // 画面モデルが、自分で値を変えたとき (Clear など)。入力欄の変更への反応ではない通知で、入力欄を書き戻す。
    void OnModelChanged();

    // メンバー (DDX の受け渡し用の一時の値。状態の持ち主は、画面モデル) と、画面モデルの間。
    void LoadFromModel();
    void SaveToModel();

    // DoDataExchange の中で、確定 (OK) のときだけ、Validate() を行う。誤りがあれば、誤りの欄にフォーカスを移し、全選択して、UpdateData(TRUE) を失敗させる。
    void ExchangeModel(CDataExchange* pDX);
    int ControlOf(const ValidationError& error) const;   // 誤りの対象の欄 → コントロール ID (欄に紐づかない誤りは 0)

    // 出力のコントロール (挨拶、誤りの文章、クリアの有効・無効) だけを、更新する。入力欄は、書かない。
    void RefreshOutputs();

    // 違うときだけ書く (同じ文字を書き戻すと、再描画と通知が、無駄に起きる)。
    void ShowText(int id, const CString& text);

    CString m_name;            // DDX の受け渡し用 (DDX_Text。DDV は使わない)
    @@NS@@::SampleScreenModelInterface& m_model;
    int m_handlerId = 0;
    bool m_validateOnExchange = false;   // 確定 (OnOK) のときだけ true。逐次更新 (EN_CHANGE) では、検査しない (Fail() は、全選択するので、打つたびに失敗すると、次の 1 文字が全部を置き換えてしまう)
    bool m_updating = true;    // 初期値は true。OnInitDialog の終わりで false にする (CDialog::OnInitDialog の UpdateData(FALSE) の間の通知を止める)
};
''',
    'SampleDlg.cpp': '''#include "pch.h"
#include "SampleDlg.h"
#include "ScreenModelUi.h"

IMPLEMENT_DYNAMIC(SampleDlg, CDialog)

SampleDlg::SampleDlg(@@NS@@::SampleScreenModelInterface& model, CWnd* pParent)
    : CDialog(IDD, pParent)
    , m_model(model)
{
}

void SampleDlg::DoDataExchange(CDataExchange* pDX)
{
    CDialog::DoDataExchange(pDX);
    // 標準の DDX。CString のメンバーで受ける (変換で失敗しない)。DDV と、型付きのメンバーの DDX_Text は使わない
    // (失敗すると、MFC がメッセージボックスを出し、画面モデルの検査 (Validate) と誤りの表示から外れるため)。
    DDX_Text(pDX, IDC_NAME_EDIT, m_name);
    if (pDX->m_bSaveAndValidate)
    {
        ExchangeModel(pDX);      // 全部の DDX のあとに、1 回 (欄にまたがる規則があるため)
    }
}

BOOL SampleDlg::OnInitDialog()
{
    CDialog::OnInitDialog();     // 中で UpdateData(FALSE) が走る (メンバーは、まだ空。m_updating が true なので、通知は止まる)

    // アプリのアイコン (res\\<名前>.ico。IDR_MAINFRAME) を、タイトルバーとタスクバーに設定する。
    // CDialog は、アイコンを、自動では読み込まない (ウィザードのダイアログベースのアプリも、同じ)。
    HICON icon = AfxGetApp()->LoadIcon(IDR_MAINFRAME);
    SetIcon(icon, TRUE);     // 大きいアイコン (タスクバー、Alt+Tab)
    SetIcon(icon, FALSE);    // 小さいアイコン (タイトルバー)

    m_handlerId = m_model.AddHandler([this](int) { OnModelChanged(); });   // 通知を受ける登録
    LoadFromModel();             // 画面モデル → メンバー
    UpdateData(FALSE);           // メンバー → コントロール (DDX)
    RefreshOutputs();
    m_updating = false;
    return TRUE;
}

void SampleDlg::OnDestroy()
{
    // 通知の登録は、閉じるときに、必ず解除する (しないと、閉じたあとの通知で、壊れたダイアログを呼ぶ)。
    m_model.RemoveHandler(m_handlerId);
    CDialog::OnDestroy();
}

HBRUSH SampleDlg::OnCtlColor(CDC* dc, CWnd* wnd, UINT ctlColor)
{
    HBRUSH brush = CDialog::OnCtlColor(dc, wnd, ctlColor);
    // 誤りの文章は、赤字にする (色だけに頼らない。文章そのものが、誤りを伝える)。
    if (wnd->GetDlgCtrlID() == IDC_ERROR_TEXT)
    {
        dc->SetTextColor(RGB(192, 0, 0));
    }
    return brush;
}

void SampleDlg::OnInputChanged()
{
    if (m_updating)
    {
        return;
    }
    m_updating = true;
    UpdateData(TRUE);            // DDX: コントロール → メンバー → 画面モデル (中の ExchangeModel が SaveToModel を行う。通知は、m_updating が止める。検査はしない)
    RefreshOutputs();            // 出力のコントロールだけを更新する
    m_updating = false;
}

// 確定。誤りがあれば、閉じない (誤りの欄へのフォーカスと全選択は、ExchangeModel の Fail())。
void SampleDlg::OnOK()
{
    m_validateOnExchange = true;                 // 確定のときだけ、DoDataExchange で検査する
    m_updating = true;                           // SaveToModel の通知で、OnModelChanged が UpdateData(FALSE) を呼ばない (UpdateData の最中の再入は、ASSERT)
    const bool ok = UpdateData(TRUE);            // 読み取り・画面モデルへの受け渡し・検査を、1 回で行う
    m_updating = false;
    m_validateOnExchange = false;
    if (!ok)
    {
        return;                                  // 誤りの文章は、画面内に、すでに表示されている (RefreshOutputs)
    }
    EndDialog(IDOK);                             // CDialog::OnOK() は呼ばない (中で、もう一度 UpdateData(TRUE) が走る)
}

void SampleDlg::ExchangeModel(CDataExchange* pDX)   // DDV は使わない (検査は、画面モデルの Validate())
{
    SaveToModel();                               // メンバー → 画面モデル (通知は、m_updating が止める)
    if (!m_validateOnExchange)
    {
        return;                                  // 逐次更新のときは、検査しない
    }
    const auto errors = m_model.Validate();
    if (errors.empty())
    {
        return;
    }
    if (const int id = ControlOf(errors.front()); id != 0)
    {
        pDX->PrepareEditCtrl(id);                // 誤りの欄を決める (フォーカスと全選択)。0 や -1 は、渡さない (ASSERT)
    }
    pDX->Fail();                                 // UpdateData(TRUE) が FALSE を返す (メッセージボックスは出ない)
}

int SampleDlg::ControlOf(const ValidationError& error) const
{
    if (!error.properties.empty() && error.properties.front() == static_cast<int>(@@NS@@::SampleProperty::Name))
    {
        return IDC_NAME_EDIT;
    }
    return 0;
}

void SampleDlg::OnClear()
{
    m_model.Clear();             // 結果は、通知 (OnModelChanged) で、入力欄に映る
    // クリアボタンが無効になるので、フォーカスを入力欄へ戻す。
    GetDlgItem(IDC_NAME_EDIT)->SetFocus();
}

// 画面モデルが、自分で値を変えたとき (Clear など)。入力欄の変更への反応ではない通知で、入力欄を書き戻す。
void SampleDlg::OnModelChanged()
{
    if (m_updating)
    {
        return;
    }
    m_updating = true;
    LoadFromModel();
    UpdateData(FALSE);           // DDX: メンバー → コントロール
    RefreshOutputs();
    m_updating = false;
}

// メンバーは、DDX の受け渡し用の一時の値。状態の持ち主は、画面モデル。
void SampleDlg::LoadFromModel()
{
    m_name = ToCString(m_model.GetName());
}

void SampleDlg::SaveToModel()
{
    m_model.SetName(ToWString(m_name));
}

// 出力のコントロール (挨拶、誤りの文章、クリアの有効・無効) だけを更新する。入力欄は、書かない。
void SampleDlg::RefreshOutputs()
{
    ShowText(IDC_GREETING_TEXT, ToCString(m_model.GetGreeting()));

    // 検査の誤り: 最初の 1 件の文章を表示する (欄ごとの表示は、誤りの対象の欄 (properties) で振り分ける)。
    CString error;
    for (const auto& e : m_model.Validate())
    {
        error = ToCString(e.message);
        break;
    }
    ShowText(IDC_ERROR_TEXT, error);

    // 誤りの欄は、誤りがないとき隠す (空の LTEXT は、UIA が、直前の兄弟 (挨拶) の文字を、Name として借りるため。
    // 隠した欄は、UIA の木に出ない。ダイアログは固定配置なので、ほかのコントロールは動かない)。
    CWnd* errorControl = GetDlgItem(IDC_ERROR_TEXT);
    const bool showError = !error.IsEmpty();
    const bool shownNow = (errorControl->GetStyle() & WS_VISIBLE) != 0;   // 子の可視判定 (ウィンドウとして見えるか) は使わない (親が、まだ表示されていない OnInitDialog の間は、常に false になるため、自分のスタイルを見る)
    if (shownNow != showError)
    {
        errorControl->ShowWindow(showError ? SW_SHOW : SW_HIDE);
    }

    // 有効・無効は、最後に、まとめて適用する (CanXxx・IsValid は、複数の値に依存するので、更新漏れを防ぐ)。
    GetDlgItem(IDC_CLEAR_BUTTON)->EnableWindow(m_model.CanClear());
    // OK は、誤りがないときだけ有効にする (誤りの理由は、上の赤文字の欄に、常に見えている。押しても反応しないボタンは、無効にする)。
    // 空の名前は、誤りではないので、有効のまま。OnOK の検査は、Enter キーなどの経路の安全網。
    GetDlgItem(IDOK)->EnableWindow(m_model.IsValid());
}

// 違うときだけ書く (同じ文字を書き戻すと、再描画と通知が、無駄に起きる)。
void SampleDlg::ShowText(int id, const CString& text)
{
    CString current;
    GetDlgItemText(id, current);
    if (current != text)
    {
        SetDlgItemText(id, text);
    }
}

BEGIN_MESSAGE_MAP(SampleDlg, CDialog)
    ON_WM_DESTROY()
    ON_WM_CTLCOLOR()
    ON_EN_CHANGE(IDC_NAME_EDIT, &SampleDlg::OnInputChanged)
    ON_BN_CLICKED(IDC_CLEAR_BUTTON, &SampleDlg::OnClear)
END_MESSAGE_MAP()
''',
}

MFC_DIALOG_RC = '''#include "Resource.h"
#include "afxres.h"

// この .rc は、UTF-8 (BOM 付き) で書く。リソース コンパイラーに、UTF-8 だと伝える (日本語の文言を含むため)。
#pragma code_page(65001)

LANGUAGE LANG_JAPANESE, SUBLANG_DEFAULT

IDR_MAINFRAME ICON "res\\\\@@NAME@@.ico"

IDD_SAMPLE_DIALOG DIALOGEX 0, 0, 240, 100
STYLE DS_SETFONT | DS_MODALFRAME | DS_FIXEDSYS | WS_POPUP | WS_CAPTION | WS_SYSMENU
CAPTION "@@NAME@@"
FONT 9, "MS Shell Dlg", 0, 0, 0x1
BEGIN
    LTEXT           "名前(&N):",IDC_STATIC,7,9,30,8
    EDITTEXT        IDC_NAME_EDIT,40,7,193,14,ES_AUTOHSCROLL
    LTEXT           "",IDC_GREETING_TEXT,7,30,226,8
    LTEXT           "",IDC_ERROR_TEXT,7,45,226,8
    PUSHBUTTON      "クリア(&C)",IDC_CLEAR_BUTTON,7,79,50,14
    DEFPUSHBUTTON   "OK",IDOK,129,79,50,14
    PUSHBUTTON      "キャンセル",IDCANCEL,183,79,50,14
END
''' + MFC_RC_TAIL

# --type -> (ソースの一式, .rc)
MFC_VARIANTS = {
    'mfc': (MFC_FILES, MFC_RC),
    'mfc-mdi': (MFC_MDI_FILES, MFC_MDI_RC),
    'mfc-dialog': (MFC_DIALOG_FILES, MFC_DIALOG_RC),
}

BRANCH_RULE = """
## ブランチと PR (git のリポジトリのとき)
- 作業ごとに、`git switch -c <種別>/<名前>` でブランチを切る (種別: feat / fix / docs / test / refactor)。`main` へ直接コミットしない。
- コミットは、頼まれたときに、ブランチ上で行う。メッセージは、通常の日本語 (簡潔な口調にしない)。1 行目に要約、必要なら空行のあとに理由。
- `git switch` したら、Visual Studio で「すべて再読み込み」するよう伝える。
- 「PR の説明を書いて」と頼まれたら、`git log main..HEAD` と `git diff main...HEAD --stat` を読み、`PR.md` に書く。1 行目がタイトル、以降が本文 (変更の要約・テスト結果・確認してほしい点)。
- 「PR を作って」と頼まれたら、push 済みを `git-remote` で確かめ、WSL の `gh` で作る: `gh pr create --base main --title "$(head -n1 PR.md)" --body "$(tail -n +2 PR.md)"` (`allowed_domains`: github.com・api.github.com)。マージしない。
- `PR.md` は、コミットしない (`.gitignore` にないクローンでは、`git check-ignore -q PR.md` で確かめ、無ければ `.git/info/exclude` に足す)。
"""


GITIGNORE = '''.vs/
x64/
Win32/
obj/
*.user
# GoogleTest: vcpkg の取得結果 (vcpkg_installed/)、旧 NuGet 方式 (廃止) のパッケージ (packages\\)、ソース方式のソース (ウォッチャーが取得したもの)
vcpkg_installed/
packages/
ThirdParty/googletest/
# ウォッチャーと Claude (Skill) が、ソリューションのフォルダに作る一時ファイル
.claude-logs/
trigger_*.flag
build_result.txt
build_error.log
test_result.txt
test_error.log
gtest_result.txt
gtest_error.log
package_result.txt
package_error.log
package_output.txt
vs_result.txt
vs_error.log
vs_output.txt
vs_debug_output.txt
git_result.txt
git_error.log
git_output.txt
# PR の説明 (Claude が書く。コミットしない)
PR.md
'''


GITATTRIBUTES = """# 改行コードの規則。保存 (リポジトリ内) は LF に正規化し、作業フォルダは CRLF にする (Visual Studio の既定に合わせる)。
# WSL の git と Windows の Git の、どちらで操作しても、同じ結果になる (設定 core.autocrlf より、こちらが優先される)。
# 拡張子は列挙しない: text=auto が、中身から、テキストかバイナリかを自動で判定する (バイナリ・UTF-16 は、変換されない)。
* text=auto eol=crlf

# このファイル自身は、LF のまま
.gitattributes text eol=lf

# LF でないと動かないものだけを、例外として足す
*.sh text eol=lf

# 変換したくないものは、ここに足す (例: *.xyz -text)。後ろの行が、前の行より優先される。
"""


def claude_md(name, kind, layers, tests, layer_kind='dll', gtest_mode='vcpkg', platforms=('x64',)):
    """layers: [(key, 名前), ...]"""
    default = all(nm == LAYER_NAMES[k] for k, nm in layers)
    layer_txt = ('なし' if not layers else
                 ','.join(k if default else f'{k}:{nm}' for k, nm in layers))
    test_txt = 'あり (GoogleTest)' if tests else 'なし'
    lk = {'lib': '静的ライブラリ', 'mfc-lib': 'MFC の静的ライブラリ', 'mfc-ext-dll': 'MFC 拡張 DLL', 'mfc-std-dll': 'MFC 標準 DLL'}.get(layer_kind, 'DLL')
    if layer_kind == 'mfc-std-dll':
        lk_note = ('- ロジック層・データ層は、MFC 標準 DLL (共有 MFC。`UseOfMfc=Dynamic`、`_USRDLL`。`_AFXEXT` は付けない。`CWinApp` 派生の `theApp`)。'
                   '**エクスポートする関数は、先頭で `AFX_MANAGE_STATE(AfxGetStaticModuleState());` を呼ぶ。** MFC のオブジェクト (`CObject` 派生・`CString`) を、DLL の境界で受け渡さない (必要なら拡張 DLL `--layer-kind mfc-ext-dll`)。'
                   '**.cpp は、先頭で `#include "pch.h"` する** (`cpp-test-first` の `DLL-LAYOUT.md`)。')
    elif layer_kind == 'mfc-lib':
        lk_note = ('- ロジック層・データ層は、MFC の静的ライブラリ (`StaticLibrary`、共有 MFC `UseOfMfc=Dynamic`。MFC が `_AFXDLL` を定義する)。公開マクロ (dllexport / dllimport)・`dllmain.cpp`・`_AFXEXT`・`_USRDLL` は、ない (リンク時に、使う側に取り込まれる)。'
                   '**使う側 (MFC の exe、MFC 標準 DLL、テスト exe) も、`UseOfMfc=Dynamic` にする** (違うと、MFC のランタイムが 2 つになる、または `LNK2005` / `LNK2038`。`mfc-check` の LIB001)。'
                   '使う側からは、プロジェクト参照 (`/add-project` の `add_reference.py`) で、リンクする。**.cpp は、先頭で `#include "pch.h"` する** (`cpp-test-first` の `DLL-LAYOUT.md`)。')
    elif layer_kind == 'mfc-ext-dll':
        lk_note = ('- ロジック層・データ層は、MFC 拡張 DLL (`UseOfMfc=Dynamic`、`_AFXEXT`。`_USRDLL` は付けない)。`CObject` 派生クラスには `AFX_EXT_CLASS`、それ以外の公開には `<名前>_API` を付ける。'
                   'テスト exe も、同じ共有 MFC ランタイム (`UseOfMfc=Dynamic`) を使う。**.cpp は、先頭で `#include "pch.h"` する** (`cpp-test-first` の `DLL-LAYOUT.md`)。')
    else:
        lk_note = (f'- ロジック層・データ層は、{lk}。**メインが MFC のときの既定は、MFC 拡張 DLL (`--layer-kind mfc-ext-dll`。MFC 三層)** で、これは、`--layer-kind dll` を明示して作った、MFC を使わない通常の{lk}である (MFC のメインでないときの既定は、通常の DLL)。'
                   'MFC の型 (`CObject` 派生・シリアライズ) を持ち込む場合は、MFC 拡張 DLL (`--layer-kind mfc-ext-dll`。メインが MFC のとき) にする。MFC のリソース・ダイアログを持つ、MFC なしの exe からも使う DLL は、MFC 標準 DLL (`--layer-kind mfc-std-dll`) (`cpp-test-first` の `DLL-LAYOUT.md`)。')
    out = f"""# CLAUDE.md ({name})

C++ のプロトタイプ。ソリューション: `{name}.slnx` (フォルダ名と同名)。

## このソリューションの設定
- メイン: {name} ({kind})
- 層: {layer_txt}
- テスト: {test_txt}

(この 3 行は、スラッシュコマンド (`/brainstorm` `/add-feature` `/update-from-ideas`) が読む。手で変えるときは、実際の構成と合わせること。)

## 進め方 (スラッシュコマンド)
1. `/brainstorm`: 壁打ちで、考えを広げる (`docs/ideas/<機能名>.md`)。
2. `/update-from-ideas`: メモを整理して、正式な仕様書にする (`docs/specs/<機能名>.md`)。
3. `/add-feature <仕様書>`: 計画 → 承認 → 実装 (テストありなら、テスト先行の Red → Green) → 検証 (任意。使わず、通常の依頼で、実装してもよい。)
4. `/ui-test-first [画面の説明]`: (UI テストのプロジェクトがあるとき) 画面を、プロンプトで作りながら、UI テストを先に書いて、絞って (`--filter`)、繰り返し実行する。**UI テストは、ビルド → テストの流れには、含まれない** (求めたときと、このループだけ)。
5. `/ui-design-review`: (画面があるとき) 画面を作る前の計画 (守る規則) と、作った画面のレビュー (UI デザインガイドライン。規則 ID `UI-XXX-nnn`)。
"""
    if layers:
        out += f"""
## 層と依存の向き
UI / メイン → ロジック → データ (のインターフェース)
{lk_note}
- UI 層には、業務ルールを書かない。
- ロジック層・データ層に、GUI の型・関数 (`AfxMessageBox`・`CWnd`・ダイアログ) を置かない。エラーの表示は UI 層が行い、ロジック層は結果 (文字列・`bool`) を返す (`mfc-check` の LAY001)。
- 層のプロジェクト名は、作成時に決めた名前 (既定は `LogicLayer` / `DataLayer`)。変更したら、この文書も直す。
"""
    out += r"""
## ビルド
- Windows 側のウォッチャー (`run_watcher.cmd`) 経由で、Skill (`auto-build` / `build-test-loop`) が行う。出力先: `x64\Debug\`。
- 新しい `.cpp` / `.h` は、`.vcxproj` (と `.filters`) に追加する。
"""
    if 'Win32' in platforms:
        only = platforms == ('Win32',)
        out = out.replace('出力先: `x64\\Debug\\`。', '出力先: `<プラットフォーム>\\<構成>\\` (x64 は `x64\\Debug\\`、Win32 は `Win32\\Debug\\`)。')
        out += ('- **プラットフォーム: ' + ('Win32 のみ' if only else 'x64 と Win32') + '。** ウォッチャーがビルドする Platform は、**ウォッチャーの起動の引数**で決まる (引数なしは x64)。'
                + ('このソリューションは Win32 だけなので、**必ず** ' if only else 'Win32 でビルドするときは、')
                + '`run_watcher.cmd <フォルダ> "" Win32` で、ウォッチャーを起動する (1 つのウォッチャーは、1 つの Platform 専用。起動時の表示 `Build : <構成>|<Platform>` を確かめる)。\n'
                '- 新しい層・テストは、このソリューションのプラットフォームに、そろえる (`/add-project`)。\n')
    else:
        out += '- プラットフォームは x64 だけ。Win32 は、あとから `/add-project platform Win32` で足せる。\n'
    if layers and kind not in (KIND['dll'], KIND['lib']):
        out += f"""- Visual Studio で実行 (F5) するときは、メインの `{name}` を、**スタートアッププロジェクトに設定する** (層は DLL / ライブラリなので、単体では起動できない)。`{name}.slnx` の `DefaultStartup="true"` で、最初に開くときは、メインが選ばれる。ただし、`.vs/` の個人の設定 (`.suo`) が、すでにあれば、そちらが優先される (DLL が選ばれていたら、メインを、右クリックの「スタートアップ プロジェクトに設定」で選び直す)。
"""
    if tests:
        out += r"""
## テスト (GoogleTest)
- DLL (または静的ライブラリ) ごとに、`<名前>Test.exe`。ウォッチャーは、`*Test.exe` を、すべて、テストとして実行する。
  メインが exe で、名前が `Test` で終わる場合は、出力名を `<名前>_Main.exe` にしてある (アプリが、テストとして起動されないように)。
"""
        if gtest_mode == 'source':
            out += r"""- GoogleTest は、**ソース** (`ThirdParty\googletest\`) を、ソリューション内の静的ライブラリ `gtest` としてビルドしている (NuGet 不要)。
  ソースは、ウォッチャー経由で取得する (`trigger_gtest.flag`。`gtest_once.sh`)。`ThirdParty/googletest/` は、`.gitignore` 済み (クローンし直したら、再取得する)。
"""
        else:
            out += r"""- GoogleTest は、**vcpkg** (マニフェストモード。ソリューション直下の `vcpkg.json`、トリプレット `x64-windows-static-md`)。取得は、ウォッチャー経由
  (`package_once.sh <dir> --timeout 1800 'vcpkg baseline' 'vcpkg install'`。初回は、数十秒から数分)。`vcpkg_installed/` は、`.gitignore` 済み。
- テスト exe は、自前の `main.cpp` (`main()` を書いたもの) を持つ。vcpkg の `gtest_main` は、自動ではリンクされない。出力に「Running main() from ...」の行は出ない。
- GoogleTest は C++17 以上が必要 (プロジェクトは C++20)。
"""
    is_mfc = kind in (KIND['mfc'], KIND['mfc-mdi'], KIND['mfc-dialog']) or (bool(layers) and layer_kind in ('mfc-lib', 'mfc-ext-dll', 'mfc-std-dll'))
    mfc_rule = ('- MFC を使うコード (MFC のメイン、MFC の層) は、`.claude/rules/mfc-cpp.md` も読んでから書く (ウィザード生成の `*Dlg` / `*View` / `*Doc` / `MainFrm` 以外のファイルでは、自動では読み込まれない)。\n'
                if is_mfc else f'- このソリューションは、MFC を使わない{" (Win32 API と C++)" if kind == KIND["win32"] else ""}。MFC の規約 (`mfc-cpp.md`) は、適用しない。MFC のクラス (`CString` `CWnd` など) を、持ち込まない。\n')
    where = f'ロジック層 `{dict(layers)["logic"]}`' if 'logic' in dict(layers) else f'メイン `{name}`'
    sm_rule = (f'- **画面の状態と規則 (挨拶の文、入力の検査、クリアの有効・無効) は、画面モデル (`SampleScreenModel`。すべての画面で必須) に置く。** {where} の `SampleScreenModel.h` / `SampleScreenModelInterface.h` / `SampleMessages.h` (ヘッダーだけ。MFC の型を使わない)。ダイアログ (`SampleDlg`) は、`SampleScreenModelInterface&` を受け取り、状態を表示して操作を呼ぶだけ (通知は `Observable.h`: 窓口は `Subscribable` で、画面のインターフェースが仮想継承し、画面モデルは `Observable` を public 継承する。`OnInitDialog` で `AddHandler`、`OnDestroy` で `RemoveHandler`)。入力は、標準の `DoDataExchange` (`DDX_Text`。`CString` のメンバー。**DDV と、型付きのメンバーの `DDX_Text` は使わない。** 検査は、画面モデルの `Validate()` の 1 か所) で読む。入力欄の `EN_CHANGE` で `UpdateData(TRUE)` → `SaveToModel()` し、出力のコントロール (挨拶・誤りの文章・クリアの有効・無効) だけを `RefreshOutputs` で更新する (違うときだけ書く)。入力欄は、画面モデルが自分で値を変えたとき (`Clear` など) だけ、`OnModelChanged` で書き戻す。文字列は `std::wstring` で、MFC 側の境界で `ScreenModelUi.h` の `ToCString` / `ToWString` が変換する。規則は、単体テストで確かめ、UI テストは、つながりと主要な操作だけを確かめる。詳細は、規約 `mfc-cpp.md`。\n'
               if kind == KIND['mfc-dialog'] else '')
    out += f"""
## 規約
- C++20。ファイルは UTF-8 (BOM 付き)、改行は CRLF。`.rc` は UTF-8 (BOM 付き。`#pragma code_page(65001)`)、言語は日本語 (`LANG_JAPANESE`)。`res\\*.rc2` は ASCII (BOM なし)。
- C++ の規約: `.claude/rules/cpp-common.md` (`.cpp` / `.h` を扱うときに、自動で読み込まれる)。
{mfc_rule}{sm_rule}- `git commit` / `git push` は、ユーザーの指示があるときだけ。
- Git を、Visual Studio (Windows) と WSL の両方で操作するときは、`.claude/rules/git-wsl.md` を読む (改行は `.gitattributes` が決める。WSL の `git` は `core.autocrlf false` / `core.fileMode false`。コミットの前に、`git status --short` と `git diff --stat` で、全ファイルが変更に見えないか確かめる)。
"""
    out += BRANCH_RULE
    return out


def update_claude_md_tests(folder, name, gmode='vcpkg'):
    """既存の CLAUDE.md の「テスト:」の行を、「あり (GoogleTest)」にする。なければ、追記する。"""
    p = os.path.join(folder, 'CLAUDE.md')
    if not os.path.isfile(p):
        return 'CLAUDE.md がない (何も更新していない)'
    text = open(p, encoding='utf-8').read()
    changed = False
    if re.search(r'^- テスト: .*$', text, re.M):
        new = re.sub(r'^- テスト: .*$', '- テスト: あり (GoogleTest)', text, count=1, flags=re.M)
        changed = new != text
        text = new
    else:
        text += '\n## このソリューションの設定 (追記)\n- テスト: あり (GoogleTest)\n'
        changed = True
    if '## テスト (GoogleTest)' not in text:
        gline = ('- GoogleTest は、ソース (`ThirdParty\\googletest\\`) を、静的ライブラリ `gtest` としてビルドしている (NuGet 不要)。取得は、`gtest_once.sh`。'
                 if gmode == 'source' else
                 "- GoogleTest は、vcpkg (マニフェストモード、`vcpkg.json`、`x64-windows-static-md`)。取得は、`package_once.sh <dir> --timeout 1800 'vcpkg baseline' 'vcpkg install'`。"
                 'テスト exe は、自前の `main.cpp` を持つ (`gtest_main` は、自動ではリンクされない)。')
        text += '''
## テスト (GoogleTest)
- DLL (または静的ライブラリ) ごとに、`<名前>Test.exe`。ウォッチャーは、`*Test.exe` を、すべて、テストとして実行する。
''' + gline + '\n'
        changed = True
    if changed:
        with open(p, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
    return 'CLAUDE.md の「テスト:」を更新した' if changed else 'CLAUDE.md は、すでに「テスト: あり」'


# ---------------- 既存のプロジェクト: 改行コードの規則 (.gitattributes) の確認と追加 ----------------
def _git(folder, *args):
    """読み取り専用の git 呼び出し。戻り値: (終了コード, 標準出力, 標準エラー)"""
    env = dict(os.environ, GIT_OPTIONAL_LOCKS='0')
    try:
        r = subprocess.run(['git', '-c', 'core.quotepath=false', '-C', folder] + list(args),
                           capture_output=True, text=True, encoding='utf-8', errors='replace', env=env, timeout=60)
        return r.returncode, r.stdout, r.stderr.strip()
    except FileNotFoundError:
        return 127, '', 'git が見つからない'
    except subprocess.TimeoutExpired:
        return 124, '', 'git が、時間内に終わらない'


def check_git(folder):
    """改行コードの規則があるかを、読み取りだけで調べる。1 行目: GITATTRIBUTES: <状態>。
    状態: ok / propose / lf-only / declined / not-a-repo / unknown。提案が要るのは propose だけ。"""
    if not os.path.isdir(folder):
        die(f'フォルダがない: {folder}')
    # 見送りの記録 (CLAUDE.md の「- 改行コードの提案: 見送り」)
    cm = os.path.join(folder, 'CLAUDE.md')
    declined = os.path.isfile(cm) and re.search(r'^- 改行コードの提案: 見送り', open(cm, encoding='utf-8-sig').read(), re.M)
    rc, top, err = _git(folder, 'rev-parse', '--show-toplevel')
    if rc != 0:
        if 'not a git repository' in err.lower():
            print('GITATTRIBUTES: not-a-repo')
            print('git のリポジトリではない (提案しない)。')
        else:
            print('GITATTRIBUTES: unknown')
            print(f'git の確認に失敗した: {err} (WSL から /mnt/c のリポジトリを読むと、safe.directory の警告が出ることがある)')
        return
    rc, files, err = _git(folder, 'ls-files')
    tracked = [f for f in files.split('\n') if f][:20]
    ruled = None
    for f in tracked:
        rc2, out, _ = _git(folder, 'check-attr', 'text', 'eol', '--', f)
        if rc2 == 0 and re.search(r': text: (?!unspecified)', out):
            ruled = out.strip().replace('\n', ' / ')
            break
    if ruled:
        print('GITATTRIBUTES: ok')
        print(f'改行コードの規則がある ({ruled})。')
        return
    rc, eol, err = _git(folder, 'ls-files', '--eol')
    if rc != 0:
        print('GITATTRIBUTES: unknown')
        print(f'git ls-files --eol に失敗した: {err}')
        return
    stored_crlf = working_crlf = mixed = 0
    for ln in eol.split('\n'):
        m = re.match(r'i/(\S+)\s+w/(\S+)\s', ln)
        if not m:
            continue
        i, w = m.group(1), m.group(2)
        stored_crlf += i == 'crlf'
        working_crlf += w == 'crlf'
        mixed += (i == 'mixed') + (w == 'mixed')
    total = len([x for x in eol.split('\n') if x])
    if declined:
        print('GITATTRIBUTES: declined')
        print('規則はないが、CLAUDE.md に「改行コードの提案: 見送り」とある (提案しない)。')
        return
    if stored_crlf + working_crlf + mixed == 0:
        print('GITATTRIBUTES: lf-only')
        print(f'規則はないが、CRLF のファイルがない ({total} ファイル。提案しない)。Visual Studio で保存して、CRLF が混ざるようになったら、改めて確認する。')
        return
    print('GITATTRIBUTES: propose')
    print(f'改行コードの規則 (.gitattributes) がない。保存が CRLF={stored_crlf} / 作業フォルダが CRLF={working_crlf} / 混在={mixed} (追跡中 {total} ファイル)。')
    print('WSL の git と、Windows の Git (+ Visual Studio) で、同じファイルを触ると、改行だけの差分が、全行変更に見えることがある。')
    print('提案: 次の最小版 (拡張子を列挙しない) を、このフォルダの .gitattributes にする。')
    for ln in GITATTRIBUTES.split('\n'):
        if ln and not ln.startswith('#'):
            print(f'    {ln}')
    print('導入の手順 (追加すると、保存が CRLF のファイルが、一斉に「変更あり」に見える。1 回だけ、正規化が要る):')
    print('    1. .gitattributes を作る (このコマンドの --add-gitattributes)')
    print('    2. ユーザーが、git add --renormalize . を実行して、git status で、改行だけの変更であることを確認し、1 回コミットする')
    print('    (このコマンドは、git のステージ・コミットを、しない)')


def add_gitattributes(folder):
    if not os.path.isdir(folder):
        die(f'フォルダがない: {folder}')
    p = os.path.join(folder, '.gitattributes')
    if os.path.exists(p):
        die('すでに .gitattributes がある (何も書いていない)', 3)
    write_plain(folder, '.gitattributes', GITATTRIBUTES)
    print(f'+ {p}')
    print('作成した (git の操作は、していない)。次は、ユーザーが、git add --renormalize . を実行して、git status で、')
    print('改行だけの変更であることを確認し、1 回コミットする。それまでは、git diff に、改行だけの差分が、大量に出る。')
    print('完了。')


IDENT = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')


def parse_layers(v, names=None, order=('data', 'logic'), ident=None):
    """'none' / 'logic' / 'data' / 'logic,data' / 'logic:OrderLogic,data:OrderData' -> [(key, 名前), ...] (データが先)。
    WPF は、names=WPF_LAYER_NAMES、order=WPF_LAYER_ORDER (viewmodel も許す)"""
    names = names or LAYER_NAMES
    if v == 'none':
        return []
    got = {}
    for t in v.split(','):
        key, _, nm = t.strip().partition(':')
        if key not in names:
            die(f'--layers の値が不正: {t.strip()} (none / {" / ".join(order)} の組み合わせ。名前は logic:OrderLogic のように指定できる)')
        nm = nm.strip() or names[key]
        if not (ident or IDENT).match(nm):
            die(f'層の名前が不正 (英数字と _ のみ、先頭は英字か _{"。WPF は、SampleApp.Domain のように、. で区切ってもよい" if ident else ""}): {nm}')
        got[key] = nm
    return [(k, got[k]) for k in order if k in got]


def existing_solutions(folder):
    return [f for f in sorted(os.listdir(folder)) if f.lower().endswith(('.sln', '.slnx'))]


def slnx_text(projects, startup=None, platforms=('x64',)):
    """startup: 最初に開くときの、スタートアッププロジェクトの名前 (DefaultStartup="true")。個人の設定 (.suo) が、あれば、そちらが優先される。
    platforms: プロジェクトの名前 (x64 / Win32)。.slnx では、Win32 は x86 と書く (Visual Studio が、プロジェクトの Win32 に対応づける)"""
    plats = ''.join(f'    <Platform Name="{"x86" if pl == "Win32" else pl}" />\n' for pl in sorted(platforms, key=lambda x: x != 'x64'))
    out = '<Solution>\n  <Configurations>\n    <BuildType Name="Debug" />\n    <BuildType Name="Release" />\n' + plats + '  </Configurations>\n'
    for n, g in projects:
        mark = ' DefaultStartup="true"' if n == startup else ''
        out += f'  <Project Path="{n}/{n}.vcxproj" Id="{g.strip("{}").lower()}"{mark} />\n'
    return out + '</Solution>\n'


def plan_common(a, folder):
    """共通の Directory.Build.props / .targets (msbuild-common) の置き方を決める。戻り値: (置くファイル, NOTE の行, モード, 正本のフォルダ)。
    正本の場所と、モード (参照型 / コピー型) の決め方は、msbuild_source.py。すでにある薄いファイルは、作らない。"""
    try:
        src, origin = MS.resolve(folder if os.path.isdir(folder) else None, a.common_dir)
        mode = MS.decide_mode(a.common, origin)
        MS.check_source(src, mode)
    except MS.SourceError as e:
        die(str(e))
    files, notes = MS.files_for(src, mode), []
    for fn in MS.THIN:
        if os.path.exists(os.path.join(folder, fn)):
            del files[fn]
            notes.append(f'NOTE: すでに {fn} があるので、薄い版は作らない。共通ファイルを使うには、手で Import すること (macsignee/msbuild-common の README.md)')
    if mode == 'reference':
        notes.append(MS.reference_note(src))
    return files, notes, mode, src


def write_bytes(folder, files):
    for rel, data in files.items():
        p = os.path.join(folder, *rel.split('/'))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(data)


def write_plain(folder, rel, text, crlf=False):
    p = os.path.join(folder, *rel.split('/'))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    text = text.replace('\r\n', '\n')
    if crlf:
        text = text.replace('\n', '\r\n')
    with open(p, 'wb') as f:
        f.write(text.encode('utf-8'))


# 画面モデルの切り替え (Debug のときだけ、環境変数 APP_FAKE_SCREENS を読む)。メインのプロジェクトに置く (UI 側)
DEBUG_SCENARIOS_H = '''#pragma once
#ifdef _DEBUG
#include <cstdlib>
#include <optional>
#include <string>
#include <vector>

// 画面のシナリオ (状態の再現) の切り替え。環境変数 APP_FAKE_SCREENS (画面名のカンマ区切り。画面名:シナリオ名 も可。例: Main:InvalidName) を読む。
// **このヘッダーの中身は、Debug のときだけ、コンパイルされる** (Release には、シナリオの切り替えが、残らない。呼び出す側も、#ifdef _DEBUG で囲む)。
// UI テストが、起動の前に、環境変数を設定する。
// 組み立てる場所 (InitInstance) が、読んだ結果を、本物の画面モデルに、初期状態として当てる。本物がまだない画面のつなぎは、別に Fake の画面モデル
// (インターフェースを実装) を書き、InitInstance で選ぶ。
namespace DebugScenarios
{
    struct Entry
    {
        std::wstring screen;
        std::wstring scenario;   // 空もある (既定のシナリオ)
    };

    inline std::wstring Trim(const std::wstring& s)
    {
        const auto first = s.find_first_not_of(L" \\t");
        if (first == std::wstring::npos)
        {
            return L"";
        }
        return s.substr(first, s.find_last_not_of(L" \\t") - first + 1);
    }

    inline std::vector<Entry> Parse(const std::wstring& text)
    {
        std::vector<Entry> entries;
        std::size_t pos = 0;
        while (pos <= text.size())
        {
            const auto end = text.find(L',', pos);
            const std::wstring item = Trim(text.substr(pos, end == std::wstring::npos ? std::wstring::npos : end - pos));
            if (!item.empty())
            {
                const auto colon = item.find(L':');
                if (colon == std::wstring::npos)
                {
                    entries.push_back({ item, L"" });
                }
                else
                {
                    entries.push_back({ Trim(item.substr(0, colon)), Trim(item.substr(colon + 1)) });
                }
            }
            if (end == std::wstring::npos)
            {
                break;
            }
            pos = end + 1;
        }
        return entries;
    }

    // APP_FAKE_SCREENS を読む。
    inline std::vector<Entry> ReadScenarios()
    {
        wchar_t* raw = nullptr;
        std::size_t length = 0;
        if (_wdupenv_s(&raw, &length, L"APP_FAKE_SCREENS") == 0 && raw != nullptr)
        {
            const std::wstring text(raw);
            std::free(raw);
            return Parse(text);
        }
        return {};
    }

    // 画面 screen にシナリオを当てるなら、そのシナリオ名 (空もある) を返す。当てないなら、空。
    inline std::optional<std::wstring> ScenarioFor(const std::vector<Entry>& entries, const std::wstring& screen)
    {
        for (const auto& e : entries)
        {
            if (e.screen == screen)
            {
                return e.scenario;
            }
        }
        return std::nullopt;
    }

    // 一覧にあるのに、アプリにない画面の名前。あれば、起動時に、エラーで止める (黙って無視しない)。
    inline std::vector<std::wstring> UnknownScreens(const std::vector<Entry>& entries, const std::vector<std::wstring>& known)
    {
        std::vector<std::wstring> unknown;
        for (const auto& e : entries)
        {
            bool found = false;
            for (const auto& k : known)
            {
                found = found || (k == e.screen);
            }
            if (!found)
            {
                unknown.push_back(e.screen);
            }
        }
        return unknown;
    }
}
#endif
'''


def sample_screen_model(ns):
    """mfc-dialog のメインの画面モデル (ヘッダーだけ) と、その単体テストと、共通部品。add_ui_host.py (UI DLL のサンプル) の
    ひな形を、Greeting -> Sample に読み替えて使う。返す: (画面モデルのファイル, 単体テスト)"""
    def ren(t):
        t = AUH.fill(t, SNS=ns, EMPTY=AUH.EMPTY_TEXT)
        return re.sub(r'Greeting(ScreenModel|Messages|Property)', r'Sample\1', t)
    sm = {
        'SampleScreenModelInterface.h': ren(AUH.SM_INTERFACE_H),
        'SampleMessages.h': ren(AUH.SM_MESSAGES_H),
        'SampleScreenModel.h': ren(AUH.SM_MODEL_H),
    }
    for fn in ('Observable.h', 'ScreenModelSupport.h'):
        with open(os.path.join(HERE, '..', '..', 'cpp-test-first', 'assets', fn), encoding='utf-8') as f:
            sm[fn] = f.read()
    return sm, ren(AUH.GREETING_TEST)


def main_files(name, mtype, ns, toolset, guid, sm_in_main=True, incs=()):
    """メインのプロジェクトのファイル一式を返す: (files, BOM なしで書く相対パス, バイナリ (相対パス -> bytes))"""
    files, plain, binaries = {}, set(), {}
    if mtype in LIBRARY_TYPES:
        files.update(AL.dll_files(name, ns, [], toolset, guid, kind=mtype))
    elif mtype == 'console':
        files[f'{name}/main.cpp'] = CONSOLE_MAIN.replace('@@NAME@@', name)
        files[f'{name}/{name}.vcxproj'] = AL.vcxproj(name, guid, 'Application', toolset, ['main.cpp'], [], [], '_CONSOLE;', 'Console')
        files[f'{name}/{name}.vcxproj.filters'] = AL.vcxproj_filters(['main.cpp'])
    elif mtype == 'win32':
        files[f'{name}/main.cpp'] = WIN32_MAIN.replace('@@NAME@@', name)
        files[f'{name}/{name}.vcxproj'] = AL.vcxproj(name, guid, 'Application', toolset, ['main.cpp'], [], [], '_WINDOWS;', 'Windows')
        files[f'{name}/{name}.vcxproj.filters'] = AL.vcxproj_filters(['main.cpp'])
    else:
        mfc_files, mfc_rc = MFC_VARIANTS[mtype]
        for fn, body in mfc_files.items():
            files[f'{name}/{fn}'] = body.replace('@@NAME@@', name).replace('@@NS@@', ns)
        extra = []
        if mtype == 'mfc-dialog':
            # 画面モデル (ヘッダーだけ)。ロジック層があれば、そちらに置く (create_mode)。ここには、UI の境界の変換だけ置く
            files[f'{name}/ScreenModelUi.h'] = AUH.SM_UI_H
            extra.append('ScreenModelUi.h')
            files[f'{name}/DebugScenarios.h'] = DEBUG_SCENARIOS_H
            extra += ['DebugScenarios.h']
            if sm_in_main:
                sm, _t = sample_screen_model(ns)
                for fn, text in sm.items():
                    files[f'{name}/{fn}'] = text
                    extra.append(fn)
        rc = f'{name}.rc'
        files[f'{name}/{rc}'] = mfc_rc.replace('@@NAME@@', name)   # UTF-8 (BOM 付き)・CRLF。日本語の文言を含むため、#pragma code_page(65001)
        # res\ フォルダ (ウィザードの構成): rc2 (テキスト)、アプリのアイコン。SDI・MDI は、文書のアイコンも。
        files[f'{name}/res/{name}.rc2'] = MFC_RC2.replace('@@NAME@@', name)
        plain.add(f'{name}/res/{name}.rc2')
        binaries[f'{name}/res/{name}.ico'] = make_ico((0x2B, 0x6C, 0xB0))
        res_items = [f'res\\{name}.ico']
        if mtype != 'mfc-dialog':
            binaries[f'{name}/res/{name}Doc.ico'] = make_ico((0x3A, 0x8F, 0x4E))
            res_items.append(f'res\\{name}Doc.ico')
        if mtype in ('mfc', 'mfc-mdi'):   # SDI・MDI: ウィザードと同じ、ツール バーのビットマップ (置き場所の確保用の絵)
            for bmp, data in (('Toolbar.bmp', make_toolbar_bmp()), ('Toolbar256.bmp', make_toolbar_bmp()),
                              ('userimages.bmp', make_user_images_bmp())):
                binaries[f'{name}/res/{bmp}'] = data
                res_items.append(f'res\\{bmp}')
        res_items.append(f'res\\{name}.rc2')
        items = list(mfc_files) + extra + [rc] + res_items
        files[f'{name}/{name}.vcxproj'] = AL.vcxproj(name, guid, 'Application', toolset, items, [], list(incs), '_WINDOWS;', 'Windows', mfc=True, wizard=True)
        files[f'{name}/{name}.vcxproj.filters'] = AL.vcxproj_filters(items)
    return files, plain, binaries


# ---------------- WPF (.NET) ----------------
def load_ap():
    """csharp-test-first/scripts/add_project.py を、読み込む (WPF のときだけ)。"""
    d = os.path.join(HERE, '..', '..', 'csharp-test-first', 'scripts')
    if d not in sys.path:
        sys.path.insert(0, d)
    try:
        import add_project as AP
    except ImportError:
        die('csharp-test-first/scripts/add_project.py が見つからない (csharp-test-first Skill も、配布されている必要がある)')
    return AP


def add_ui_tests_flaui(folder, dry_run=False, new=False):
    """--ui-tests flaui: 同じフォルダの add_ui_tests.py で、<アプリ名>.UITests (MSTest + FlaUI) を足す。"""
    script = os.path.join(HERE, 'add_ui_tests.py')
    if not os.path.isfile(script):
        die('add_ui_tests.py が見つからない (new-solution/scripts/ に、ある)')
    if dry_run and new:
        print('UI テスト       : <アプリ名>.UITests (MSTest + FlaUI) を足す (ウォッチャーの trigger_uitest.flag で実行。通常のテストには、含まれない)')
        return
    import subprocess
    sys.stdout.flush()   # 出力が、パイプのとき、親の出力が、子の出力より後に出ないように
    cmd = [sys.executable, '-I', script, folder] + (['--dry-run'] if dry_run else [])
    r = subprocess.run(cmd)
    if r.returncode != 0:
        sys.exit(r.returncode)


def claude_md_wpf(name, layers, tests, tfm, vm_in_app, ns):
    """layers: [(key, 名前), ...]"""
    default = all(nm == WPF_LAYER_NAMES[k] for k, nm in layers)
    layer_txt = ('なし' if not layers else ','.join(k if default else f'{k}:{nm}' for k, nm in layers))
    test_txt = 'あり (MSTest)' if tests else 'なし'
    out = f"""# CLAUDE.md ({name})

WPF (.NET、MVVM) のプロトタイプ。ソリューション: `{name}.slnx` (フォルダ名と同名)。

## このソリューションの設定
- メイン: {name} (WPF (MVVM))
- 層: {layer_txt}
- テスト: {test_txt}

(この 3 行は、スラッシュコマンド (`/brainstorm` `/add-feature` `/update-from-ideas`) が読む。手で変えるときは、実際の構成と合わせること。)

## 進め方 (スラッシュコマンド)
1. `/brainstorm`: 壁打ちで、考えを広げる (`docs/ideas/<機能名>.md`)。
2. `/update-from-ideas`: メモを整理して、正式な仕様書にする (`docs/specs/<機能名>.md`)。
3. `/add-feature <仕様書>`: 計画 → 承認 → 実装 (テストありなら、テスト先行の Red → Green) → 検証 (任意。使わず、通常の依頼で、実装してもよい。)
4. `/ui-design-review`: 画面を作る前の計画 (守る規則) と、作った画面のレビュー (UI デザインガイドライン。規則 ID `UI-XXX-nnn`)。

## 層と依存の向き
View (WPF アプリ) → ViewModel → ロジック → データ (のインターフェース)。逆向きの参照は禁止。
"""
    if layers:
        labels = {'viewmodel': 'ViewModel', 'logic': 'ロジック', 'data': 'データ'}
        out += "\n| 層 | プロジェクト | 種類 | テスト |\n|---|---|---|---|\n"
        out += f"| View | `{name}` | WPF アプリ (`{tfm}-windows`) | しない (画面。ビルドと、`wpf-check` と、目視) |\n"
        for k, nm in reversed(layers):
            tcell = f'`{nm}.Tests` (MSTest)' if tests else 'なし'
            out += f"| {labels[k]} | `{nm}` | クラスライブラリ (`{tfm}`。**WPF 非依存**) | {tcell} |\n"
    out += f"""
- 名前空間: `{ns}` (ライブラリは `{ns}.<Data|Logic|ViewModels>`。名前が `SampleApp.Domain` のように `.` を含むときは、その名前)。
- アプリの構成: `App.xaml` / `Views/` / `ViewModels/` (ViewModel 層がないとき) / `Resources/` (共通の色・余白・スタイル)。**`DataContext` は、`App.xaml.cs` の `OnStartup` (組み立てる場所) で設定する** (`MainWindow` のコードビハインドには、書かない)。
- **ViewModel は、WPF の型 (`Window` / `MessageBox` / `Application.Current` / `Dispatcher`) を使わない。** ダイアログなどは、インターフェース (`IDialogService` など) に分ける。
"""
    if vm_in_app:
        out += "- ViewModel 層を作っていないので、ViewModel は、アプリの `ViewModels/` フォルダにある (テストできない。テストしたくなったら、`ViewModels` ライブラリに切り出す)。\n"
    out += f"""- MVVM の基底クラス (`ObservableObject` / `RelayCommand`) は、**自前の最小実装** (NuGet 不要)。推奨の CommunityToolkit.Mvvm を使うときは、`add-package` Skill で追加して、置き換える (規約 `wpf-csharp.md` の 8)。Prism は、使うのは自由だが、推奨しない。

## ビルドとテスト
- Windows 側のウォッチャー (`run_watcher.cmd`) 経由で、Skill (`auto-build` / `build-test-loop`) が行う。NuGet の復元は、ビルドが行う (`/restore`)。
- **パッケージの追加は、`add-package` Skill** (`.csproj` を、手で書き換えない)。
- XAML / ViewModel を編集したら、`wpf-check` (画面に何も出ない、起動時に例外、などの、コンパイルでは見つからない不具合の静的検査)。
- 新しい `.cs` / `.xaml` は、SDK 形式なので、`.csproj` に追加しなくてよい (自動で含まれる)。
- Visual Studio で実行 (F5) するときは、`{name}` が、スタートアッププロジェクト (`{name}.slnx` の `DefaultStartup="true"`)。ただし、`.vs/` の個人の設定が、すでにあれば、そちらが優先される。
"""
    if tests:
        out += """
## テスト (MSTest)
- ライブラリごとに、`<名前>.Tests` (MSTest v3、`Microsoft.NET.Test.Sdk`)。ウォッチャーは、`dotnet test --no-build` で、すべて実行する。
- テストファイルは、`<クラス名>Tests.cs`。テスト名は、`メソッド_条件_期待` の形。テスト先行は、`csharp-test-first` Skill。
"""
    out += """
## 規約
- 規約は、ユーザー共通の `.claude/rules/csharp-common.md` (C# の共通部分。`.cs` を扱うときに、自動で読み込まれる) と、`.claude/rules/wpf-csharp.md` (**WPF プログラミング規約**の、WPF / XAML / MVVM の部分。`.xaml`、`ViewModels/` `Views/` の下、`*ViewModel*.cs` を扱うときに、読み込まれる)。`.editorconfig` が、書式を定める。機械で判定できる項目は、`wpf-check` が確かめる。
- ファイルは UTF-8 (BOM 付き)、改行は CRLF、インデントはスペース 4 (`.csproj` は 2)。括弧は Allman。コメントは日本語。
- `git commit` / `git push` は、ユーザーの指示があるときだけ。
- Git を、Visual Studio (Windows) と WSL の両方で操作するときは、`.claude/rules/git-wsl.md` を読む (改行は `.gitattributes` が決める。WSL の `git` は `core.autocrlf false` / `core.fileMode false`。コミットの前に、`git status --short` と `git diff --stat` で、全ファイルが変更に見えないか確かめる)。
"""
    out += BRANCH_RULE
    return out


def claude_md_winforms(name, layers, tests, tfm, ns):
    """layers: [(key, 名前), ...]"""
    default = all(nm == WPF_LAYER_NAMES[k] for k, nm in layers)
    layer_txt = ('なし' if not layers else ','.join(k if default else f'{k}:{nm}' for k, nm in layers))
    test_txt = 'あり (MSTest)' if tests else 'なし'
    lnames = dict(layers)
    out = f"""# CLAUDE.md ({name})

WinForms (.NET、画面モデル) のプロトタイプ。ソリューション: `{name}.slnx` (フォルダ名と同名)。

## このソリューションの設定
- メイン: {name} (WinForms (ScreenModel))
- 層: {layer_txt}
- テスト: {test_txt}

(この 3 行は、スラッシュコマンド (`/brainstorm` `/add-feature` `/update-from-ideas`) が読む。手で変えるときは、実際の構成と合わせること。)

## 進め方 (スラッシュコマンド)
1. `/brainstorm`: 壁打ちで、考えを広げる (`docs/ideas/<機能名>.md`)。
2. `/update-from-ideas`: メモを整理して、正式な仕様書にする (`docs/specs/<機能名>.md`)。
3. `/add-feature <仕様書>`: 計画 → 承認 → 実装 (テストありなら、テスト先行の Red → Green) → 検証 (任意。使わず、通常の依頼で、実装してもよい。)
4. `/ui-design-review`: 画面を作る前の計画 (守る規則) と、作った画面のレビュー (UI デザインガイドライン。規則 ID `UI-XXX-nnn`)。

## 層と依存の向き
View (WinForms アプリ) → 画面モデル (ロジック) → データ (のインターフェース)。逆向きの参照は禁止。
"""
    if layers:
        labels = {'logic': 'ロジック (画面モデル)', 'data': 'データ'}
        out += "\n| 層 | プロジェクト | 種類 | テスト |\n|---|---|---|---|\n"
        out += f"| View | `{name}` | WinForms アプリ (`{tfm}-windows`) | しない (画面。ビルドと、目視) |\n"
        for k, nm in reversed(layers):
            tcell = f'`{nm}.Tests` (MSTest)' if tests else 'なし'
            out += f"| {labels[k]} | `{nm}` | クラスライブラリ (`{tfm}`。**WinForms 非依存**) | {tcell} |\n"
    out += f"""
- 名前空間: `{ns}` (ライブラリは `{ns}.<Data|Logic>`。名前が `SampleApp.Domain` のように `.` を含むときは、その名前)。
- アプリの構成: `Program.cs` (**組み立てる場所 = composition root**。`Form` と画面モデルを作って結ぶ) / `Forms/` (`Form` と `*.Designer.cs`){'' if 'logic' in lnames else ' / `ScreenModels/` (ロジック層がないとき)'}。
- **画面の状態と規則 (入力の検査、表示する文字、ボタンの有効・無効) は、画面モデル (`<画面名>ScreenModel`。すべての画面で必須) に置く。** `Form` は、画面モデルの状態を表示し、操作を呼ぶ**だけ** (`Bind` で結ぶ)。画面モデルは、WinForms の型 (`Form` / `Control` / `MessageBox` / `Application`) を使わず、UI スレッドからだけ呼ぶ。検査は `Validate()` (.NET 標準の `ValidationResult`) と `IsValid`。文章を作る処理は、`MainMessages` のように、1 か所にまとめる。ダイアログなどが要るときは、インターフェース (`IDialogService` など) に分け、**Presenter (任意)** が呼ぶ。詳細は、規約 `winforms-view-model.md`。
- **操作する (UI テストで探す) コントロールには、`Name` を付ける** (`NameTextBox` / `ClearButton` のように、役割が分かる名前。UI Automation の `AutomationId` になる)。
"""
    if 'logic' not in lnames:
        if tests:
            out += f"- ロジック層を作っていないので、`IMainScreenModel` / `MainScreenModel` は、アプリの `ScreenModels/` フォルダにある。**テストは、`{name}.Tests` (アプリを参照する。TFM は、アプリと同じ `{tfm}-windows`) が、`ScreenModels/` を対象にする。** `Form` (`Forms/`) は、テストしない。業務ロジックが増えたら、ロジック層 (クラスライブラリ) に切り出す。\n"
        else:
            out += "- ロジック層を作っていないので、`IMainScreenModel` / `MainScreenModel` は、アプリの `ScreenModels/` フォルダにある。テストするなら、`--tests mstest` (後付けもできる。`<アプリ名>.Tests` が、`ScreenModels/` を対象にする)、または、ロジック層に切り出す。\n"
    out += f"""
## ビルドとテスト
- Windows 側のウォッチャー (`run_watcher.cmd`) 経由で、Skill (`auto-build` / `build-test-loop`) が行う。NuGet の復元は、ビルドが行う (`/restore`)。
- **パッケージの追加は、`add-package` Skill** (`.csproj` を、手で書き換えない)。
- 新しい `.cs` は、SDK 形式なので、`.csproj` に追加しなくてよい (自動で含まれる)。
- **Form / `*.Designer.cs` / 画面モデル / Presenter を編集したら、`winforms-check`** (画面が空になる、UI テストが要素を探せない、画面モデルや Presenter に WinForms が混ざる、などの、コンパイルでは見つからない不具合の静的検査。`winforms-check` Skill の `scripts/winforms_check.py "$PWD"`)。
- **`*.Designer.cs` は、Visual Studio のデザイナーが書き直す。** 手で編集するときは、`InitializeComponent` の形 (`// コントロール名` のコメント、プロパティの代入、`Controls.Add`) を保つ。イベントは、Designer の `+=` と、`Form` のハンドラーの名前を、そろえる。
- Visual Studio で実行 (F5) するときは、`{name}` が、スタートアッププロジェクト (`{name}.slnx` の `DefaultStartup="true"`)。ただし、`.vs/` の個人の設定が、すでにあれば、そちらが優先される。
"""
    if tests:
        out += """
## テスト (MSTest)
- ライブラリごとに、`<名前>.Tests` (MSTest v3、`Microsoft.NET.Test.Sdk`)。ウォッチャーは、`dotnet test --no-build` で、すべて実行する。
- 画面モデルのテストは、画面モデルを直接呼んで、状態・実行可否・検査・通知を確かめる (`MainScreenModelTests`。Form も、`IView` の偽物も要らない)。リポジトリは、Fake を渡す。
- テストファイルは、`<クラス名>Tests.cs`。テスト名は、`メソッド_条件_期待` の形。テスト先行は、`csharp-test-first` Skill (WPF 以外の .NET のソリューションでも、同じ手順)。
"""
    out += """
## 規約
- 規約 (**WinForms プログラミング規約**) の全文は、ユーザー共通の `.claude/rules/winforms-csharp.md` (`*.Designer.cs`、`Forms/` の下を扱うときに、読み込まれる。Presenter (任意) を書くときは、自分で読む) と `winforms-view-model.md` (画面モデル。`ScreenModels/`、`*ScreenModel*.cs` を扱うときに、読み込まれる)。C# の共通部分 (5 / 10 / 11 / 12 / 13 / 15 / 16 / 17 章) は、`.claude/rules/csharp-common.md` を使う (`.cs` を扱うときに、自動で読み込まれる)。**WPF の規約 (`wpf-csharp.md`) は、適用しない。** 機械で判定できる項目は、`winforms-check` が確かめる。`.editorconfig` が、書式を定める。
- ファイルは UTF-8 (BOM 付き)、改行は CRLF、インデントはスペース 4 (`.csproj` は 2)。括弧は Allman。コメントは日本語。
- `git commit` / `git push` は、ユーザーの指示があるときだけ。
- Git を、Visual Studio (Windows) と WSL の両方で操作するときは、`.claude/rules/git-wsl.md` を読む (改行は `.gitattributes` が決める。WSL の `git` は `core.autocrlf false` / `core.fileMode false`。コミットの前に、`git status --short` と `git diff --stat` で、全ファイルが変更に見えないか確かめる)。
"""
    out += BRANCH_RULE
    return out


def claude_md_csharp_dll(name, layers, tests, tfm, ns):
    """layers: [(key, 名前), ...]"""
    default = all(nm == WPF_LAYER_NAMES[k] for k, nm in layers)
    layer_txt = ('なし' if not layers else ','.join(k if default else f'{k}:{nm}' for k, nm in layers))
    test_txt = 'あり (MSTest)' if tests else 'なし'
    out = f"""# CLAUDE.md ({name})

C# のクラスライブラリ (.NET)。ソリューション: `{name}.slnx` (フォルダ名と同名)。画面 (UI) は、持たない。

## このソリューションの設定
- メイン: {name} (C# クラスライブラリ)
- 層: {layer_txt}
- テスト: {test_txt}

(この 3 行は、スラッシュコマンド (`/brainstorm` `/add-feature` `/update-from-ideas`) が読む。手で変えるときは、実際の構成と合わせること。)

## 進め方 (スラッシュコマンド)
1. `/brainstorm`: 壁打ちで、考えを広げる (`docs/ideas/<機能名>.md`)。
2. `/update-from-ideas`: メモを整理して、正式な仕様書にする (`docs/specs/<機能名>.md`)。
3. `/add-feature <仕様書>`: 計画 → 承認 → 実装 (テストありなら、テスト先行の Red → Green) → 検証 (任意。使わず、通常の依頼で、実装してもよい。)

## 構成と依存の向き
"""
    out += "\n| 種類 | プロジェクト | 対象 | テスト |\n|---|---|---|---|\n"
    tcell = lambda nm: f'`{nm}.Tests` (MSTest)' if tests else 'なし'
    out += f"| メイン | `{name}` | クラスライブラリ (`{tfm}`) | {tcell(name)} |\n"
    for k, nm in reversed(layers):
        out += f"| {'ロジック' if k == 'logic' else 'データ'}層 | `{nm}` | クラスライブラリ (`{tfm}`) | {tcell(nm)} |\n"
    out += f"""
- 依存の向き: メイン → ロジック → データ。逆向きの参照は禁止。
- 名前空間: `{ns}` (層は `{ns}.<Data|Logic>`。名前が `SampleApp.Domain` のように `.` を含むときは、その名前)。
- 公開する型・メンバーは、テストから使える形にする (テストできない公開 API を作らない)。

## ビルドとテスト
- Windows 側のウォッチャー (`run_watcher.cmd`) 経由で、Skill (`auto-build` / `build-test-loop`) が行う。NuGet の復元は、ビルドが行う (`/restore`)。
- **パッケージの追加は、`add-package` Skill** (`.csproj` を、手で書き換えない)。
- 新しい `.cs` は、SDK 形式なので、`.csproj` に追加しなくてよい (自動で含まれる)。
"""
    if tests:
        out += """
## テスト (MSTest)
- プロジェクトごとに、`<名前>.Tests` (MSTest v3、`Microsoft.NET.Test.Sdk`)。ウォッチャーは、`dotnet test --no-build` で、すべて実行する。
- テストファイルは、`<クラス名>Tests.cs`。テスト名は、`メソッド_条件_期待` の形。テスト先行は、`csharp-test-first` Skill (WPF 以外の .NET のソリューションでも、同じ手順)。
"""
    out += """
## 規約
- C# の規約は、ユーザー共通の `.claude/rules/csharp-common.md` (5 C# コーディング規約 / 10 非同期 / 11 依存性注入 / 12 例外 / 13 ログ / 15 コメント / 16 テスト / 17 禁止事項)。WPF / XAML / MVVM の規約 (`wpf-csharp.md`) は、適用しない。`.editorconfig` が、書式を定める。
- ファイルは UTF-8 (BOM 付き)、改行は CRLF、インデントはスペース 4 (`.csproj` は 2)。括弧は Allman。コメントは日本語。
- `git commit` / `git push` は、ユーザーの指示があるときだけ。
- Git を、Visual Studio (Windows) と WSL の両方で操作するときは、`.claude/rules/git-wsl.md` を読む (改行は `.gitattributes` が決める。WSL の `git` は `core.autocrlf false` / `core.fileMode false`。コミットの前に、`git status --short` と `git diff --stat` で、全ファイルが変更に見えないか確かめる)。
"""
    out += BRANCH_RULE
    return out


def create_wpf(a, folder, name):
    AP = load_ap()
    dll = a.type == 'csharp-dll'   # メイン自身が、クラスライブラリ (テストの対象になる)
    winforms = a.type == 'winforms'
    kind_label = KIND[a.type]
    missing = [k for k, v in (('--layers', a.layers), ('--tests', a.tests)) if v is None]
    if missing:
        die(f'新規作成には、{" / ".join(missing)} が必要 (省略した項目は、ユーザーに質問して、決めること)')
    if a.tests == 'gtest':
        die(MIX_HINT + '。(--tests gtest は C++ 用。WPF (.NET) は、--tests mstest (または none))')
    if a.layer_kind or a.gtest or a.gtest_from or a.toolset:
        die(MIX_HINT + '。(--layer-kind / --gtest / --toolset は C++ 用。WPF では、指定できない)')
    if dll and a.ui_tests == 'flaui':
        die('--ui-tests flaui は、画面のあるアプリ (wpf) 用。csharp-dll には、画面がない')
    if dll or winforms:
        layer_names_all = {k: v for k, v in WPF_LAYER_NAMES.items() if k != 'viewmodel'}
        layers = parse_layers(a.layers, layer_names_all, ('data', 'logic'), AP.PROJ_NAME)
    else:
        layers = parse_layers(a.layers, WPF_LAYER_NAMES, WPF_LAYER_ORDER, AP.PROJ_NAME)
    tests = a.tests == 'mstest'
    # アプリ (View) は、テストしない。ただし WinForms でロジック層がないときは、アプリの ScreenModels/ が、テストの対象 (<名前>.Tests)
    app_tested = winforms and 'logic' not in dict(layers)
    if tests and not layers and not dll and not winforms:
        die('--tests mstest は、テスト対象 (層) が必要。WPF のアプリ (View) は、テストしない。--layers を指定するか、--tests none にする')
    ns = a.namespace or AP.default_namespace(name + '.slnx')
    if not all(IDENT.match(x) for x in ns.split('.')):
        die(f'名前空間が不正 (英数字と _ のみ。. で区切る): {ns}')
    tfm = a.tfm or AP.DEFAULT_TFM
    if not re.match(r'^net\d+\.\d+$', tfm):
        die(f'--tfm が不正 (例: net8.0): {tfm}')
    mver = a.mstest_version or AP.MSTEST_VER
    sver = a.testsdk_version or AP.TESTSDK_VER
    for v in (mver, sver):
        if not re.match(r'^[0-9][0-9A-Za-z.+-]{0,63}$', v):
            die(f'バージョンが不正: {v}')

    lnames = dict(layers)
    layer_names = [nm for _, nm in layers]
    test_targets = ([name] if dll or (app_tested and tests) else []) + layer_names   # テストを作る対象 (csharp-dll は、メイン自身も)
    dirs = [name] + layer_names + ([nm + '.Tests' for nm in test_targets] if tests else [])
    if len(set(dirs)) != len(dirs):
        die('プロジェクト名が重複している (フォルダ名が、層の名前などと同じ?)')
    for d in dirs:
        if os.path.exists(os.path.join(folder, d)):
            die(f'すでに存在する: {d} (何も書いていない)', 3)

    # 層の依存: データ ← ロジック ← ViewModel ← View。上の層は、すぐ下の層 (なければ、その下) を参照する
    uses_of = {}
    for k, nm in layers:
        below = [lnames[x] for x in ('logic', 'data') if x in lnames and WPF_LAYER_ORDER.index(x) < WPF_LAYER_ORDER.index(k)]
        uses_of[k] = below[:1]
    vm_in_app = 'viewmodel' not in lnames
    presenter_ns = AP.layer_namespace(ns, 'logic', lnames['logic']) if 'logic' in lnames else f'{ns}.ScreenModels'   # 画面モデルの名前空間
    app_uses = [nm for _, nm in reversed(layers)]
    files = {}
    projects = [(name, AP.new_guid())]
    if dll:
        files.update(AP.lib_files(name, ns, app_uses, tfm))
        if tests:
            files.update(AP.test_files(name, ns, tfm, mver, sver))
            projects.append((name + '.Tests', AP.new_guid()))
    elif winforms:
        files.update(AP.winforms_app_files(name, ns, tfm, app_uses, presenter_ns, 'logic' not in lnames))
        if app_tested and tests:
            files.update(AP.test_files(name, presenter_ns, tfm, mver, sver, 'app-screenmodel'))
            projects.append((name + '.Tests', AP.new_guid()))
    else:
        files.update(AP.wpf_app_files(name, ns, tfm, app_uses, vm_in_app, lnames.get('viewmodel')))
    for k, nm in layers:
        lns = AP.layer_namespace(ns, k, nm)
        lkind = 'viewmodel' if k == 'viewmodel' else ('screenmodel' if winforms and k == 'logic' else ('data' if k == 'data' else 'lib'))
        files.update(AP.lib_files(nm, lns, uses_of[k], tfm, lkind))
        projects.append((nm, AP.new_guid()))
        if tests:
            files.update(AP.test_files(nm, lns, tfm, mver, sver, lkind))
            projects.append((nm + '.Tests', AP.new_guid()))
    common_files, common_notes, common_mode, common_src = plan_common(a, folder)

    vm_where = 'アプリの ViewModels フォルダ' if vm_in_app else lnames.get('viewmodel')
    layer_desc = ', '.join(f'{nm} ({k})' for k, nm in layers) + f' (クラスライブラリ、{tfm}、{"WinForms" if winforms else "WPF"} 非依存)' if layers else 'なし'
    print(f'フォルダ       : {folder}')
    print(f'ソリューション : {name}.slnx (フォルダ名と同名)')
    if dll:
        print(f'メイン         : {name} ({kind_label}、{tfm}。テストの対象)')
    elif winforms:
        print(f'メイン         : {name} ({kind_label}、{AP.windows_tfm(tfm)}。画面モデルは、{lnames["logic"] if "logic" in lnames else "アプリの ScreenModels フォルダ"})')
    else:
        print(f'メイン         : {name} ({kind_label}、{AP.windows_tfm(tfm)}。ViewModel は、{vm_where})')
        print('MVVM の基底    : 自前の最小実装 (ObservableObject / RelayCommand。NuGet 不要)。推奨の CommunityToolkit.Mvvm に替えるときは、あとから、add-package で置き換える')
    print(f'層             : {layer_desc}')
    print(f'テスト         : {"あり (MSTest): " + ", ".join(nm + ".Tests" for nm in test_targets) if tests else "なし"}')
    print(f'名前空間       : {ns}')
    if tests:
        print(f'MSTest         : MSTest {mver} / Microsoft.NET.Test.Sdk {sver} (新しい版は、add-package の nuget versions で確認する)')
    print(f'  + {name}.slnx ({len(projects)} プロジェクト)')
    for rel in files:
        print(f'  + {rel}')
    for rel in common_files:
        print(f'  + {rel}')
    for n in common_notes:
        print(n)
    extras = [x for x in ('.editorconfig', 'CLAUDE.md', '.gitignore', '.gitattributes') if not os.path.exists(os.path.join(folder, x))]
    for e in extras:
        print(f'  + {e}')
    if a.dry_run:
        print('NUGET: 初回のビルドで、MSTest を復元する (ホストが nuget.org に届くこと)' if tests else 'NUGET: パッケージなし')
        print('(dry-run: 何も書いていない)')
        return

    os.makedirs(folder, exist_ok=True)
    AP.write_files(folder, files)
    write_bytes(folder, common_files)
    write_plain(folder, f'{name}.slnx', AP.slnx_text(projects, None if dll else name), crlf=True)
    if '.editorconfig' in extras:
        write_plain(folder, '.editorconfig', AP.EDITORCONFIG, crlf=True)
    if 'CLAUDE.md' in extras:
        write_plain(folder, 'CLAUDE.md', (claude_md_csharp_dll(name, layers, tests, tfm, ns) if dll
                    else claude_md_winforms(name, layers, tests, tfm, ns) if winforms
                    else claude_md_wpf(name, layers, tests, tfm, vm_in_app, ns)).rstrip('\n') + '\n' + MS.claude_note(True, common_mode, common_src))
    if '.gitignore' in extras:
        write_plain(folder, '.gitignore', AP.GITIGNORE)
    if '.gitattributes' in extras:
        write_plain(folder, '.gitattributes', GITATTRIBUTES)
    print('完了。')


def update_claude_md_mstest(folder):
    p = os.path.join(folder, 'CLAUDE.md')
    if not os.path.isfile(p):
        return 'CLAUDE.md がない (何も更新していない)'
    text = open(p, encoding='utf-8').read()
    changed = False
    if re.search(r'^- テスト: .*$', text, re.M):
        new = re.sub(r'^- テスト: .*$', '- テスト: あり (MSTest)', text, count=1, flags=re.M)
        changed, text = new != text, new
    else:
        text += '\n## このソリューションの設定 (追記)\n- テスト: あり (MSTest)\n'
        changed = True
    if '## テスト (MSTest)' not in text:
        text += ('\n## テスト (MSTest)\n'
                 '- ライブラリごとに、`<名前>.Tests` (MSTest v3、`Microsoft.NET.Test.Sdk`)。ウォッチャーは、`dotnet test --no-build` で、すべて実行する。\n')
        changed = True
    if changed:
        with open(p, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
    return 'CLAUDE.md の「テスト:」を更新した' if changed else 'CLAUDE.md は、すでに「テスト: あり」'


def has_dotnet_projects(folder):
    return any(os.path.isfile(os.path.join(folder, d, f'{d}.csproj')) for d in os.listdir(folder)
               if os.path.isdir(os.path.join(folder, d)))


def add_tests_wpf(a, folder, name, sln_name):
    if a.type is not None or a.layers is not None or a.spec is not None:
        die('すでにソリューションがあるフォルダでは、--tests mstest だけを指定できる (--type / --layers / --spec は、指定できない)')
    AP = load_ap()
    sln = os.path.join(folder, sln_name)
    todo = AP.libraries_without_tests(folder)
    if not todo:
        die('テストを足せるクラスライブラリがない (ないか、すべてに、すでに <名前>.Tests がある)。'
            'WPF のアプリ (View) は、テストしない (WinForms は、ロジック層がなければ、アプリの ScreenModels/ をテストする)。先に、層 (クラスライブラリ) を作ること')
    mver = a.mstest_version or AP.MSTEST_VER
    sver = a.testsdk_version or AP.TESTSDK_VER
    files, projects = {}, []
    for ln in todo:
        info = AP.read_lib_info(folder, ln)
        lns = a.namespace or info['ns'] or AP.default_namespace(sln_name)
        if info['is_exe']:   # ロジック層のない WinForms のアプリ (ScreenModels/ が、テストの対象)
            files.update(AP.test_files(ln, (info['ns'] or AP.default_namespace(sln_name)) + '.ScreenModels', info['tfm'], mver, sver, 'app-screenmodel'))
        else:
            files.update(AP.test_files(ln, lns, info['tfm'], mver, sver, 'viewmodel' if info['is_vm'] else ('screenmodel' if info['is_presenter'] else 'lib')))
        projects.append((ln + '.Tests', AP.new_guid()))
    print(f'ソリューション : {sln_name} (すでにある)')
    print(f'テストの後付け : {", ".join(todo)} に、<名前>.Tests を足す (MSTest {mver})')
    for rel in files:
        print(f'  + {rel}')
    print(f'  ~ {sln_name} ({len(projects)} プロジェクトを追加)')
    if a.dry_run:
        print('(dry-run: 何も書いていない)')
        return
    AP.write_files(folder, files)
    AP.register(sln, projects)
    print(update_claude_md_mstest(folder))
    print('完了。NuGet の復元は、ウォッチャーのビルド (/restore) が行う。')


def create_mode(a, folder, name):
    if a.type in DOTNET_TYPES:
        if a.platforms:
            die('--platforms は C++ (mfc / mfc-mdi / mfc-dialog / win32 / console / dll / lib) 用。.NET は、AnyCPU')
        create_wpf(a, folder, name)
        return
    if a.tests == 'mstest':
        die(MIX_HINT + '。(--tests mstest は .NET (wpf / csharp-dll) 用。C++ は、--tests gtest)')
    if a.tfm or a.mstest_version or a.testsdk_version:
        die('--tfm / --mstest-version / --testsdk-version は WPF (.NET) 用')
    missing = [k for k, v in (('--type', a.type), ('--layers', a.layers), ('--tests', a.tests)) if v is None]
    if missing:
        die(f'新規作成には、{" / ".join(missing)} が必要 (省略した項目は、ユーザーに質問して、決めること)')
    layers = parse_layers(a.layers)
    tests = a.tests == 'gtest'
    try:
        platforms = AL.set_platforms(a.platforms or 'x64')
    except ValueError as e:
        die(f'--platforms が不正: {e}')
    if tests and not layers and a.type not in LIBRARY_TYPES:
        die('--tests gtest は、テスト対象 (DLL / 静的ライブラリ) が必要。メインが exe で --layers none のときは、指定できない '
            '(層を作るか、--tests none にする)')
    ns = a.namespace or AL.default_namespace(name + '.slnx')
    toolset = a.toolset or 'v145'
    lkind = a.layer_kind or ('mfc-ext-dll' if a.type in MFC_TYPES else 'dll')   # メインが MFC (MFC 三層) なら、層は MFC 拡張 DLL。標準 DLL (mfc-std-dll)・通常の DLL (dll) は、明示して指定する (v2.116.0)
    if lkind == 'mfc-ext-dll' and a.type not in MFC_TYPES:
        die('--layer-kind mfc-ext-dll (MFC 拡張 DLL) は、メインが MFC (mfc / mfc-mdi / mfc-dialog) のときだけ指定できる '
            '(MFC のランタイムを持たない exe は、拡張 DLL を使えない)')
    if lkind == 'mfc-lib' and a.type not in MFC_TYPES:
        die('--layer-kind mfc-lib (MFC の静的ライブラリ) は、メインが MFC (mfc / mfc-mdi / mfc-dialog) のときだけ指定できる '
            '(使う側が、UseOfMfc=Dynamic の exe でないと、リンクできない。MFC なしの exe は、MFC の静的ライブラリを使えない)')

    # 事前の確認 (何も書く前に、すべて確かめる)
    layer_names = [nm for _, nm in layers]
    targets = ([name] if a.type in LIBRARY_TYPES else []) + layer_names   # テストの対象
    dirs = [name] + layer_names + ([t + 'Test' for t in targets] if tests else [])
    if len(set(dirs)) != len(dirs):
        die('プロジェクト名が重複している (フォルダ名が、層の名前などと同じ?)')
    for d in dirs:
        if os.path.exists(os.path.join(folder, d)):
            die(f'すでに存在する: {d} (何も書いていない)', 3)

    gmode, gstat, gfiles, gprojects, gguid = None, None, {}, [], None
    if tests:
        gmode, gstat = AL.decide_gtest_mode(folder, a.gtest or 'auto')
        if gmode == 'source' and os.path.exists(os.path.join(folder, 'gtest')) and \
                not os.path.isfile(os.path.join(folder, 'gtest', 'gtest.vcxproj')):
            die('すでに存在する: gtest (GoogleTest の静的ライブラリの、フォルダ名と重なる)', 3)
        gfiles, gprojects, gguid = AL.plan_gtest(folder, gmode, toolset)

    mg = AL.new_guid()
    logic_name = dict(layers).get('logic')
    sm_layer = a.type == 'mfc-dialog' and logic_name is not None   # 画面モデルを、ロジック層に置く
    files, plain, binaries = main_files(name, a.type, ns, toolset, mg, sm_in_main=not sm_layer,
                                        incs=[f'$(ProjectDir)..\\{logic_name}'] if sm_layer else [])
    projects = [(name, mg)]
    dll_list = [(name, mg, [], a.type)] if a.type in LIBRARY_TYPES else []
    data_name = dict(layers).get('data')
    for k, ln in layers:
        lg = AL.new_guid()
        uses = [data_name] if (k == 'logic' and data_name) else []
        files.update(AL.dll_files(ln, ns, uses, toolset, lg, kind=lkind))
        projects.append((ln, lg))
        dll_list.append((ln, lg, uses, lkind))
    if tests:
        for dn, dg, uses, _kind in dll_list:
            tg = AL.new_guid()
            files.update(AL.test_files(dn, ns, uses, toolset, dg, tg, gtest_mode=gmode, gtest_guid=gguid, mfc_ext=(_kind in ('mfc-ext-dll', 'mfc-lib'))))
            projects.append((dn + 'Test', tg))
        files.update(gfiles)
        projects += gprojects
    if sm_layer:
        # 画面モデルは、ロジック層に置く (ヘッダーだけ。メインは、インクルードのパスで読む)。単体テストは、ロジック層のテストへ
        sm, sm_test = sample_screen_model(ns)

        def add_items(vpath, items):
            files[vpath] = AUH.add_to_vcxproj(files[vpath], items)
            files[vpath + '.filters'] = AUH.add_to_filters(files[vpath + '.filters'], items)
        for fn, text in sm.items():
            files[f'{logic_name}/{fn}'] = text
        add_items(f'{logic_name}/{logic_name}.vcxproj', list(sm))
        if tests:
            files[f'{logic_name}Test/TestSampleScreenModel.cpp'] = sm_test
            add_items(f'{logic_name}Test/{logic_name}Test.vcxproj', ['TestSampleScreenModel.cpp'])

    print(f'フォルダ       : {folder}')
    print(f'ソリューション : {name}.slnx (フォルダ名と同名)')
    print(f'メイン         : {name} ({KIND[a.type]}、{" / ".join(platforms)} の Debug / Release)')
    if platforms != ('x64',):
        print(f'プラットフォーム: {", ".join(platforms)} (.slnx は {", ".join("x86" if p == "Win32" else p for p in platforms)})。ウォッチャーは、`run_watcher.cmd <フォルダ> "" Win32` のように、Platform を指定して起動する')
    print(f'層             : {", ".join(f"{nm} ({k})" for k, nm in layers) + f" ({KIND[lkind]})" if layers else "なし"}')
    print(f'テスト         : {"あり (GoogleTest): " + ", ".join(t + "Test" for t in targets) if tests else "なし"}')
    print(f'名前空間       : {ns}')
    print(f'PlatformToolset: {toolset}')
    print(f'  + {name}.slnx ({len(projects)} プロジェクト)')
    common_files, common_notes, common_mode, common_src = plan_common(a, folder)
    for rel in list(files) + list(binaries) + list(common_files):
        print(f'  + {rel}')
    for n in common_notes:
        print(n)
    extras = [x for x in ('CLAUDE.md', '.gitignore', '.gitattributes') if not os.path.exists(os.path.join(folder, x))]
    for e in extras:
        print(f'  + {e}')
    if a.dry_run:
        if tests:
            print(AL.describe_gtest(gmode, gstat))
            if a.type in EXE_TYPES and re.search(r'(Test|Tests)$', name):
                print(f'MAIN_EXE_TARGETNAME: {name} -> {name}_Main (予定)')
        print('(dry-run: 何も書いていない)')
        return

    os.makedirs(folder, exist_ok=True)
    AL.write_files(folder, {k: v for k, v in files.items() if k not in plain})
    for rel in plain:
        write_plain(folder, rel, files[rel], crlf=True)
    for rel, data in binaries.items():
        bp = os.path.join(folder, *rel.split('/'))
        os.makedirs(os.path.dirname(bp), exist_ok=True)
        with open(bp, 'wb') as f:
            f.write(data)
    write_bytes(folder, common_files)
    write_plain(folder, f'{name}.slnx', slnx_text(projects, name if a.type in EXE_TYPES else None, platforms), crlf=True)
    if 'CLAUDE.md' in extras:
        write_plain(folder, 'CLAUDE.md', claude_md(name, KIND[a.type], layers, tests, lkind, gmode or 'vcpkg', platforms).rstrip('\n') + '\n' + MS.claude_note(False, common_mode, common_src))
    if '.gitignore' in extras:
        write_plain(folder, '.gitignore', GITIGNORE)
    if '.gitattributes' in extras:
        write_plain(folder, '.gitattributes', GITATTRIBUTES)
    if tests:
        finish_tests(folder, gmode)
    print('完了。')


def finish_tests(folder, gmode):
    print(AL.finish_gtest(folder, gmode))
    for n in AL.protect_main_exes(folder):
        print(f'MAIN_EXE_TARGETNAME: {n} -> {n}_Main (ウォッチャーが、アプリをテストとして実行しないため)')


def add_tests_mode(a, folder, name, sln_name):
    if a.type is not None or a.layers is not None or a.spec is not None:
        die('すでにソリューションがあるフォルダでは、--tests gtest だけを指定できる (--type / --layers / --spec は、指定できない)')
    sln = os.path.join(folder, sln_name)
    toolset = a.toolset or AL.detect_toolset(folder)
    AL.set_platforms(AL.detect_platforms(folder))   # 後付けのテストは、このソリューションのプラットフォームに、そろえる
    todo = []
    for vp in sorted(os.listdir(folder)):
        pf = os.path.join(folder, vp, f'{vp}.vcxproj')
        if not os.path.isfile(pf) or vp == 'gtest':
            continue
        text = open(pf, encoding='utf-8-sig').read()
        if '<ConfigurationType>DynamicLibrary</ConfigurationType>' not in text and \
                '<ConfigurationType>StaticLibrary</ConfigurationType>' not in text:
            continue
        if os.path.exists(os.path.join(folder, vp + 'Test')):
            continue
        todo.append(vp)
    if not todo:
        die('テストを足せる DLL / 静的ライブラリ がない (ないか、すべてに、すでに <名前>Test がある)。'
            'メインが exe なら、先に層 (DLL) を作ること')
    gmode, gstat = AL.decide_gtest_mode(folder, a.gtest or 'auto')
    gfiles, gprojects, gguid = AL.plan_gtest(folder, gmode, toolset)
    files, projects = {}, []
    for dn in todo:
        info = AL.read_dll_info(folder, dn)
        ns = a.namespace or info['ns'] or AL.default_namespace(sln_name)
        tg = AL.new_guid()
        files.update(AL.test_files(dn, ns, info['uses'], toolset, info['guid'], tg, baseline_link=info['has_info'],
                                   gtest_mode=gmode, gtest_guid=gguid))
        projects.append((dn + 'Test', tg))
        if not info['has_info']:
            print(f'NOTE: {dn}ModuleInfo.h がないので、{dn}Test のベースラインは、DLL を呼ばない (リンクは、確かめられない)')
    files.update(gfiles)
    projects += gprojects
    print(f'ソリューション : {sln_name} (すでにある)')
    print(f'テストの後付け : {", ".join(todo)} に、<名前>Test を足す (GoogleTest)')
    for rel in files:
        print(f'  + {rel}')
    print(f'  ~ {sln_name} ({len(projects)} プロジェクトを追加)')
    if a.dry_run:
        print(AL.describe_gtest(gmode, gstat))
        for n in AL.protect_main_exes(folder, dry=True):
            print(f'MAIN_EXE_TARGETNAME: {n} -> {n}_Main (予定)')
        print('(dry-run: 何も書いていない)')
        return
    AL.write_files(folder, files)
    AL.register(sln, projects)
    finish_tests(folder, gmode)
    print(update_claude_md_tests(folder, name, gmode))
    print('完了。')


SPEC_KEYS = {'メインの種類': 'type', '層': 'layers', '層の種類': 'layer_kind', 'テスト': 'tests', '名前空間': 'namespace',
             'UIテスト': 'ui_tests', 'TFM': 'tfm', 'プラットフォーム': 'platforms'}
SPEC_ALLOWED = {'type': ('wpf', 'winforms', 'csharp-dll', 'mfc', 'mfc-mdi', 'mfc-dialog', 'win32', 'console', 'dll', 'lib'), 'layer_kind': ('dll', 'lib', 'mfc-lib', 'mfc-ext-dll', 'mfc-std-dll'),
                'tests': ('none', 'gtest', 'mstest'), 'ui_tests': ('none', 'flaui')}


def read_spec_config(path):
    """仕様書の「## 構成案」から、`- <キー>: <値>` の行を読む。値は、最初の空白までの 1 語 (後ろは、根拠の説明として無視する)。
    決まっていない項目 (未定・未決・?・空) は、読み飛ばす (呼び出し側が、ユーザーに質問する)。戻り値: dict"""
    if not os.path.isfile(path):
        die(f'仕様書がない: {path}')
    text = open(path, encoding='utf-8-sig').read().replace('\r\n', '\n')
    m = re.search(r'^## 構成案[^\n]*\n(.*?)(?=^## |\Z)', text, re.M | re.S)
    if not m:
        die(f'仕様書に「## 構成案」の節がない: {path} (/update-from-ideas で、構成案を作る)')
    cfg = {}
    for ln in m.group(1).split('\n'):
        mm = re.match(r'^\s*-\s*([^:：]+)[:：]\s*(.*)$', ln)
        if not mm or mm.group(1).strip() not in SPEC_KEYS:
            continue
        key = SPEC_KEYS[mm.group(1).strip()]
        val = mm.group(2).strip()
        val = val.split()[0] if val else ''
        if val in ('', '未定', '未決', '?', '？', '-', 'ー'):
            continue
        if key in SPEC_ALLOWED and val not in SPEC_ALLOWED[key]:
            die(f'構成案の値が不正: {mm.group(1).strip()}: {val} (使える値: {", ".join(SPEC_ALLOWED[key])})')
        cfg[key] = val
    return cfg


def apply_spec(a):
    """--spec の値を、省略された引数に入れる (明示した引数が優先)。読み取った内容を表示する。"""
    cfg = read_spec_config(a.spec)
    used = []
    for key, val in cfg.items():
        if key == 'tfm' and (a.type or cfg.get('type')) not in DOTNET_TYPES:
            print(f'注意: 構成案の TFM ({val}) は、.NET 用。C++ では、読み飛ばす')
            continue
        if key == 'tfm' and not re.match(r'^net\d+\.\d+$', val):
            die(f'構成案の値が不正: TFM: {val} (例: net8.0)')
        if key == 'platforms':
            if (a.type or cfg.get('type')) in DOTNET_TYPES:
                print(f'注意: 構成案のプラットフォーム ({val}) は、C++ 用。.NET では、読み飛ばす')
                continue
            try:
                AL.normalize_platforms(val)
            except ValueError as e:
                die(f'構成案の値が不正: プラットフォーム: {val} ({e})')
        if getattr(a, key, None) is None:
            setattr(a, key, val)
            used.append(f'{key}={val}')
    print(f'構成案 ({a.spec}) から読み取った: {", ".join(used) if used else "(なし。すべて、引数で指定済み、または、構成案で未定)"}')


def check_spec_format(path):
    """--spec の仕様書の版・構造を、何かを作る前に検査する。誤りなら BAD_SPEC: を出して rc=2 (ファイルがない・読めない場合は、既存の経路に任せる)。"""
    sys.path.insert(0, HERE)
    import spec_import as SI
    try:
        SI.check_file(path)
    except SI.SpecError as e:
        print(f'BAD_SPEC: {e}')
        sys.exit(2)


def import_spec(a, folder):
    """--spec の仕様書を、新しいソリューションへ取り込む (spec_import.py。仕様書・メモの配置、テストケースの種、CLAUDE.md の節)。"""
    sys.path.insert(0, HERE)
    import spec_import as SI
    label = {'gtest': 'GoogleTest (自動テスト)', 'mstest': 'MSTest (自動テスト)'}.get(a.tests)
    p = SI.plan(folder, a.spec, label)
    print('仕様書の取り込み:')
    for ln in SI.describe(p):
        print(ln)
    if a.dry_run:
        print('(dry-run: 何も書いていない)')
        return
    SI.apply(folder, p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder')
    ap.add_argument('--type', choices=['wpf', 'winforms', 'csharp-dll', 'mfc', 'mfc-mdi', 'mfc-dialog', 'win32', 'console', 'dll', 'lib'])
    ap.add_argument('--layers')
    ap.add_argument('--tests', choices=['none', 'gtest', 'mstest'])
    ap.add_argument('--tfm')
    ap.add_argument('--mstest-version')
    ap.add_argument('--testsdk-version')
    ap.add_argument('--namespace')
    ap.add_argument('--toolset')
    ap.add_argument('--gtest-from')
    ap.add_argument('--gtest', choices=['auto', 'vcpkg', 'source', 'nuget'])
    ap.add_argument('--layer-kind', choices=['dll', 'lib', 'mfc-lib', 'mfc-ext-dll', 'mfc-std-dll'])
    ap.add_argument('--ui-tests', choices=['none', 'flaui'])
    ap.add_argument('--common', choices=['auto', 'copy', 'reference'], default='auto', help='共通の Directory.Build.* の置き方 (既定 auto: 外の正本の場所が決まれば参照型、なければコピー型)')
    ap.add_argument('--common-dir', help='外の正本 (msbuild-common) のフォルダ (WSL のパス。省略時は、環境変数 MSBUILD_COMMON_DIR)')
    ap.add_argument('--platforms', help='C++ のプラットフォーム: x64 (既定) / x64,Win32 / Win32 (x86 は Win32 の別名)')
    ap.add_argument('--spec')
    ap.add_argument('--check-git', action='store_true')
    ap.add_argument('--add-gitattributes', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    if a.gtest == 'nuget' or a.gtest_from:
        die(AL.GTEST_NUGET_REMOVED)

    if a.spec:
        check_spec_format(a.spec)
    folder = os.path.abspath(a.folder)
    if a.check_git:
        check_git(folder)
        return
    if a.add_gitattributes:
        add_gitattributes(folder)
        return
    name = os.path.basename(folder.rstrip('/\\'))
    if not re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', name):
        die(f'フォルダ名が、ソリューション名として使えない (英数字と _ のみ、先頭は英字か _): {name}')
    if not os.path.isdir(folder):
        if not os.path.isdir(os.path.dirname(folder)):
            die(f'フォルダも、その親も、ない: {folder}')
    sols = existing_solutions(folder) if os.path.isdir(folder) else []
    if a.spec and not sols:
        apply_spec(a)
    # C++ は、名前が Test で終わるメインを、TargetName の変更で扱える (MFCTDDTest。テストあり)。.NET は、そうでない
    if not sols and a.type in ('wpf', 'winforms', 'csharp-dll') and re.search(r'tests?$', name, re.I):
        die(f'名前が Test / Tests で終わっている ({name})。ウォッチャーは、末尾が test / tests (大文字小文字を問わない) のプロジェクトを、テストのプロジェクトと見なし、アプリに dotnet test を走らせて ENV_ERROR になる。別のフォルダ名 (例: {name}App) にすること')
    if len(sols) > 1:
        die(f'ソリューションが複数ある ({", ".join(sols)})。どれを使うか、ユーザーに確認すること')
    if sols and a.platforms:
        die('--platforms は、新規作成のときだけ。すでにあるソリューションに Win32 を足すには、/add-project platform Win32 (add_platform.py)')
    if sols and a.ui_tests == 'flaui' and a.tests is None:
        add_ui_tests_flaui(folder, a.dry_run)
        return
    if sols:
        dotnet = has_dotnet_projects(folder)
        if a.tests == 'mstest':
            if not dotnet:
                die(MIX_HINT + '。(--tests mstest は、.NET (WPF) のソリューション用。このソリューションには、.csproj のプロジェクトがない。C++ は --tests gtest)')
            add_tests_wpf(a, folder, name, sols[0])
        elif a.tests == 'gtest':
            if dotnet:
                die(MIX_HINT + '。(--tests gtest は、C++ 用。.NET (WPF) のソリューションは、--tests mstest)')
            add_tests_mode(a, folder, name, sols[0])
        else:
            die(f'すでにソリューションがある ({sols[0]})。何も書いていない。テストを後付けするなら、--tests gtest (C++) か --tests mstest (.NET) だけを指定する', 3)
    else:
        create_mode(a, folder, name)
        if a.ui_tests == 'flaui':
            add_ui_tests_flaui(folder, a.dry_run, new=True)
        if a.spec:
            import_spec(a, folder)
        if not a.dry_run:
            print('次: ベースラインの確認へ、質問せずに進む。ウォッチャーの起動も、MSBUILD_COMMON_DIR も、確認しない (問題は WATCHER_NOT_RUNNING・ENV_ERROR で分かる。そのとき案内する)。')


if __name__ == '__main__':
    main()
