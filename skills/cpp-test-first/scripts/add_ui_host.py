#!/usr/bin/env python3
"""add_ui_host.py - 既存の C++ のソリューションに、「画面を持つ MFC の DLL (UI DLL)」と、その画面を開くだけの「画面ホストの exe」と、
UI テスト (FlaUI) を足す。呼び出し側の exe がない (DLL だけの) 構成で、DLL が提供する画面を、UI テストで確かめるため。

Usage:
  python3 add_ui_host.py <SLN_DIR> [--name UiLayer] [--kind mfc-std-dll|mfc-ext-dll] [--logic 名前|none]
                         [--host-name 名前] [--namespace NS] [--no-ui-tests] [--dry-run]

  --name      UI DLL の名前 (既定: UiLayer)。名前に Ui / View / Dialog の語を含める (mfc-check が、画面を持つ層として扱う)
  --kind      mfc-std-dll (既定。標準 DLL。共有 MFC。ホストは MFC なしの Win32 exe) / mfc-ext-dll (拡張 DLL。ホストは MFC の exe)
  --logic     画面の規則 (挨拶の文) を置く、ロジック層の名前。省略時は、名前に Logic を含む DLL を探す。none: 置かない (ダイアログの中に書く)
  --host-name 画面ホストの exe の名前 (既定: <UI DLL の名前>Host)

作るもの:
  <UI DLL>/            標準 DLL / 拡張 DLL の一式 (add_layer.py と同じ) + サンプルのダイアログ (GreetingDialog.h/.cpp、<名前>.rc、Resource.h)
                       標準 DLL: 公開関数 ShowGreetingDialog(HWND) (先頭で AFX_MANAGE_STATE)。拡張 DLL: AFX_EXT_CLASS のクラス GreetingDialog
  <ホスト>/            画面を開くだけの exe (標準 DLL: MFC なしの Win32。拡張 DLL: MFC)。ダイアログが、そのまま、メインウィンドウになる
  <ロジック層>/        画面モデル (GreetingScreenModel.h ほか。ヘッダーだけ。MFC に依存しない)、共通の Observable.h / ScreenModelSupport.h と、<ロジック層>Test/TestGreetingScreenModel.cpp (単体テスト)。ロジック層がなければ、UI DLL に置く
  <ホスト>.UITests/    add_ui_tests.py が作る UI テストのプロジェクトと、GreetingDialogUiTests.cs
.slnx / .sln にも登録する。UI テストは、ウォッチャーの trigger_uitest.flag (uitest_once.sh) で実行する。
"""
import argparse
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import add_layer as AL  # noqa: E402
sys.path.insert(0, os.path.join(HERE, '..', '..', 'add-project', 'scripts'))
from layer_rules import is_ui_name  # noqa: E402  (層の規則は add-project/scripts/layer_rules.py)

DLG_ID = {'IDD_GREETING_DIALOG': 3001, 'IDC_GREETING_NAME_EDIT': 3002, 'IDC_GREETING_TEXT': 3003, 'IDC_GREETING_CLEAR_BUTTON': 3004, 'IDC_GREETING_ERROR_TEXT': 3005}
EMPTY_TEXT = '名前を入力してください'


def die(msg, code=2):
    print(f'ERROR: {msg}', file=sys.stderr)
    sys.exit(code)


# ------------------------------------------------------------------ vcxproj の編集 (既存のプロジェクトに、項目を足す)
def _nl(text):
    return '\r\n' if '\r\n' in text else '\n'


def add_group(text, element_lines):
    """Microsoft.Cpp.targets の import の前に、新しい ItemGroup を足す。"""
    nl = _nl(text)
    tgt = text.rfind('<Import Project="$(VCTargetsPath)\\Microsoft.Cpp.targets"')
    if tgt < 0:
        die('.vcxproj に Microsoft.Cpp.targets の import がない (想定外の形式)')
    ls = text.rfind('\n', 0, tgt) + 1
    return text[:ls] + f'  <ItemGroup>{nl}' + ''.join(element_lines) + f'  </ItemGroup>{nl}' + text[ls:]


def add_item(text, tag, element_lines):
    """同じ種類 (tag) の最後の項目の、ItemGroup の末尾に足す。なければ、新しい ItemGroup。"""
    ms = list(re.finditer(r'<%s Include="' % tag, text))
    if not ms:
        return add_group(text, element_lines)
    end = text.index('</ItemGroup>', ms[-1].start())
    ls = text.rfind('\n', 0, end) + 1
    return text[:ls] + ''.join(element_lines) + text[ls:]


def item_lines(tag, include, nl, filt=None):
    if filt:
        return [f'    <{tag} Include="{include}">{nl}', f'      <Filter>{filt}</Filter>{nl}', f'    </{tag}>{nl}']
    return [f'    <{tag} Include="{include}" />{nl}']


def ref_lines(name, guid, nl):
    return [f'    <ProjectReference Include="..\\{name}\\{name}.vcxproj">{nl}', f'      <Project>{guid}</Project>{nl}', f'    </ProjectReference>{nl}']


def read_text(path):
    return open(path, 'rb').read().decode('utf-8-sig')


def write_bom(path, text):
    with open(path, 'wb') as f:
        f.write(AL.BOM + text.encode('utf-8'))


def tag_of(path):
    return 'ClInclude' if path.endswith('.h') else ('ResourceCompile' if path.endswith('.rc') else 'ClCompile')


def add_to_vcxproj(text, paths):
    nl = _nl(text)
    for p in paths:
        text = add_item(text, tag_of(p), item_lines(tag_of(p), p, nl))
    return text


def add_to_filters(text, paths):
    """フィルターのファイルに足す (そのフィルターが定義されているときだけ。なければ、プロジェクト直下に出る)。"""
    nl = _nl(text)
    for p in paths:
        filt = AL.filter_name_for(p)
        if f'<Filter Include="{filt}">' not in text or not re.search(r'<%s Include="' % tag_of(p), text):
            continue
        text = add_item(text, tag_of(p), item_lines(tag_of(p), p, nl, filt))
    return text


# ------------------------------------------------------------------ ソリューションの読み取り
def solution_projects(sln_path):
    text = read_text(sln_path)
    if sln_path.lower().endswith('.slnx'):
        return [os.path.splitext(os.path.basename(m.group(1)))[0] for m in re.finditer(r'<Project\s+[^>]*?Path="([^"]+\.vcxproj)"', text, re.I)]
    return [os.path.splitext(os.path.basename(m.group(1).replace('\\', '/')))[0]
            for m in re.finditer(r'Project\("\{[^}]+\}"\)\s*=\s*"[^"]*"\s*,\s*"([^"]+\.vcxproj)"', text, re.I)]


def logic_info(sln_dir, sln_path, logic_arg):
    """ロジック層の情報 (なければ None)。"""
    if logic_arg == 'none':
        return None
    names = solution_projects(sln_path)
    if logic_arg:
        if logic_arg not in names:
            die(f'--logic のプロジェクトが、ソリューションにない: {logic_arg}')
        name = logic_arg
    else:
        def is_lib(n):
            vp = os.path.join(sln_dir, n, f'{n}.vcxproj')
            return os.path.isfile(vp) and re.search(r'<ConfigurationType>(?:DynamicLibrary|StaticLibrary)</ConfigurationType>', read_text(vp)) is not None
        found = [n for n in names if re.search(r'logic', n, re.I) and not re.search(r'Tests?$', n) and is_lib(n)]
        if not found:
            return None
        name = found[0]
    info = AL.read_dll_info(sln_dir, name)
    vtext = read_text(os.path.join(sln_dir, name, f'{name}.vcxproj'))
    lib = '<ConfigurationType>StaticLibrary</ConfigurationType>' in vtext
    mfc_std = (not lib) and '_USRDLL' in vtext and '_AFXEXT' not in vtext and 'UseOfMfc' in vtext
    ns = info['ns'] or AL.default_namespace(sln_path)
    return {'name': name, 'guid': info['guid'], 'ns': ns, 'lib': lib, 'mfc_std': mfc_std,
            'api': os.path.isfile(os.path.join(sln_dir, name, f'{name}Api.h')) or ('_AFXEXT' in vtext and os.path.isfile(os.path.join(sln_dir, name, f'{name}.h'))),   # 公開マクロのヘッダー (MFC 拡張 DLL は <名前>.h)
            'pch': os.path.isfile(os.path.join(sln_dir, name, 'pch.h')),
            'test': name + 'Test' if os.path.isfile(os.path.join(sln_dir, name + 'Test', f'{name}Test.vcxproj')) else None}


# ------------------------------------------------------------------ ひな形
SM_INTERFACE_H = '''#pragma once
#include <functional>
#include <string>
#include "Observable.h"
#include "ScreenModelSupport.h"

namespace @@SNS@@
{
    // 画面の通知の識別 (通知と、誤りの対象の欄を、兼ねる)。宣言の順序: 入力欄、表示、実行可否、検査、全体。
    enum class GreetingProperty : int
    {
        Name,
        Greeting,
        CanClear,
        IsValid,
        All,
    };

    // 挨拶の画面の、ダイアログから見た姿 (画面モデル)。MFC のウィンドウのクラス・HWND・リソース ID を、持ち込まない。
    // 画面モデルは、UI スレッドからだけ呼ぶ。
    // 変更の通知の窓口 (AddHandler / RemoveHandler) は、Subscribable (Observable.h。C# の INotifyPropertyChanged に当たる) を継承して持つ。
    // ダイアログは、OnInitDialog で AddHandler、OnDestroy で RemoveHandler する。画面モデルと Fake は、Observable を継承すれば、実装を書かなくてよい。
    class GreetingScreenModelInterface : public virtual Subscribable
    {
    public:
        virtual ~GreetingScreenModelInterface() = default;

        virtual std::wstring GetName() const = 0;
        virtual void SetName(const std::wstring& name) = 0;
        virtual std::wstring GetGreeting() const = 0;
        virtual bool CanClear() const = 0;
        virtual bool IsValid() const = 0;
        virtual ValidationResult Validate() const = 0;
        virtual void Clear() = 0;
    };
}
'''

SM_MESSAGES_H = '''#pragma once
#include <format>
#include <string>

namespace @@SNS@@::GreetingMessages
{
    // 挨拶の画面の文章を、ここに 1 か所にまとめる (日本語。国際化が必要になったとき、ここを、リソース (STRINGTABLE) を引く実装に置き換える)。
    inline std::wstring AskName()
    {
        return L"@@EMPTY@@";
    }

    inline std::wstring Hello(const std::wstring& name)
    {
        return std::format(L"こんにちは、{} さん", name);
    }

    inline std::wstring NameTooLong(int max)
    {
        return std::format(L"名前は {} 文字以内で入力してください", max);
    }
}
'''

SM_MODEL_H = '''#pragma once
#include <cstddef>
#include "GreetingMessages.h"
#include "GreetingScreenModelInterface.h"
#include "Observable.h"

namespace @@SNS@@
{
    // 挨拶の画面の振る舞い (画面モデル)。画面に依存しない (MFC の型を使わない) ので、単体テストで確かめる。状態は、ここだけが持つ。
    // Observable を public 継承する: AddHandler / RemoveHandler は、Observable が実装する (転送を書かない)。
    // public にするのは、具体型 (GreetingScreenModel model) の model.AddHandler が、使えるようにするため (単体テストなど)。
    class GreetingScreenModel : public GreetingScreenModelInterface, public Observable
    {
    public:
        std::wstring GetName() const override
        {
            return m_name;
        }

        void SetName(const std::wstring& name) override
        {
            Update(m_name, name, GreetingProperty::Name);
        }

        std::wstring GetGreeting() const override
        {
            return m_name.empty() ? GreetingMessages::AskName() : GreetingMessages::Hello(m_name);
        }

        bool CanClear() const override
        {
            return !m_name.empty();
        }

        bool IsValid() const override
        {
            return Validate().empty();
        }

        ValidationResult Validate() const override
        {
            ValidationResult errors;
            if (m_name.size() > static_cast<std::size_t>(MAX_NAME_LENGTH))
            {
                errors.push_back({ { static_cast<int>(GreetingProperty::Name) }, GreetingMessages::NameTooLong(MAX_NAME_LENGTH) });
            }
            return errors;
        }

        void Clear() override
        {
            if (m_name.empty())
            {
                return;
            }
            m_name.clear();
            // 複数の値 (名前・挨拶・クリアの可否・検査) が変わる操作は、最後に、全体 (All) を 1 回だけ通知する。
            Raise(static_cast<int>(GreetingProperty::All));
        }

    private:
        static constexpr int MAX_NAME_LENGTH = 20;

        // 入力欄の値を入れ替え、変えた欄と、そこから決まる値の変更を、通知する。欄が増えても、setter は 1 行で済む。
        void Update(std::wstring& field, const std::wstring& value, GreetingProperty property)
        {
            if (field == value)
            {
                return;                                              // 同じ値なら、何もしない (通知も出さない)
            }
            field = value;
            Raise(static_cast<int>(property));                       // 変えた欄
            // 入力欄が変わると、これらも変わる。入力欄に共通なので、setter ごとではなく、ここ 1 か所に並べる。
            Raise(static_cast<int>(GreetingProperty::Greeting));
            Raise(static_cast<int>(GreetingProperty::CanClear));
            Raise(static_cast<int>(GreetingProperty::IsValid));
        }

        std::wstring m_name;
    };
}
'''

SM_UI_H = '''#pragma once
#include <afxwin.h>
#include <string>

// 画面モデル (std::wstring) と、MFC (CString) の境界の変換。
// プロジェクトの文字セットで、CString は揺らぐ (Unicode は CStringW、MBCS は CStringA)。その差を、ここだけで吸収する。
// Unicode では、コピーだけ。MBCS では、ANSI (CP_ACP) との変換になり、ANSI に表せない文字は '?' になる。
inline CString ToCString(const std::wstring& s)
{
    return CString(s.c_str(), static_cast<int>(s.size()));
}

inline std::wstring ToWString(const CString& s)
{
    const CStringW w(s);
    return std::wstring(w.GetString(), w.GetLength());
}
'''

GREETING_TEST = '''#include <gtest/gtest.h>
#include "GreetingScreenModel.h"

using @@SNS@@::GreetingProperty;
using @@SNS@@::GreetingScreenModel;

TEST(GreetingScreenModelTest, Constructor_NameEmpty_AsksForNameAndDisablesClear)
{
    GreetingScreenModel model;

    EXPECT_EQ(model.GetGreeting(), L"@@EMPTY@@");
    EXPECT_FALSE(model.CanClear());
}

TEST(GreetingScreenModelTest, SetName_Name_GreetsWithName)
{
    GreetingScreenModel model;

    model.SetName(L"太郎");

    EXPECT_EQ(model.GetGreeting(), L"こんにちは、太郎 さん");
    EXPECT_TRUE(model.CanClear());
}

TEST(GreetingScreenModelTest, Clear_NameSet_ClearsNameAndDisablesClear)
{
    GreetingScreenModel model;
    model.SetName(L"太郎");

    model.Clear();

    EXPECT_EQ(model.GetName(), L"");
    EXPECT_FALSE(model.CanClear());
}

TEST(GreetingScreenModelTest, SetName_Changed_NotifiesTheFieldAndDerivedValues)
{
    GreetingScreenModel model;
    std::vector<int> received;
    model.AddHandler([&received](int property) { received.push_back(property); });

    model.SetName(L"太郎");

    // 変えた欄 (Name) と、そこから決まる値 (挨拶・クリアの可否・検査)。ダイアログは、通知を受けて、出力を更新する。
    const std::vector<int> expected{ static_cast<int>(GreetingProperty::Name), static_cast<int>(GreetingProperty::Greeting),
                                     static_cast<int>(GreetingProperty::CanClear), static_cast<int>(GreetingProperty::IsValid) };
    EXPECT_EQ(received, expected);
}

TEST(GreetingScreenModelTest, Clear_NameSet_NotifiesAllOnce)
{
    GreetingScreenModel model;
    model.SetName(L"太郎");
    std::vector<int> received;
    model.AddHandler([&received](int property) { received.push_back(property); });

    model.Clear();

    ASSERT_EQ(received.size(), 1u);                              // 複数の値が変わる操作は、All を 1 回だけ
    EXPECT_EQ(received[0], static_cast<int>(GreetingProperty::All));
}

TEST(GreetingScreenModelTest, SetName_SameValue_DoesNotNotify)
{
    GreetingScreenModel model;
    model.SetName(L"太郎");
    int count = 0;
    model.AddHandler([&count](int) { ++count; });

    model.SetName(L"太郎");

    EXPECT_EQ(count, 0);
}

TEST(GreetingScreenModelTest, RemoveHandler_Removed_StopsNotifying)
{
    GreetingScreenModel model;
    int count = 0;
    const int id = model.AddHandler([&count](int) { ++count; });
    model.RemoveHandler(id);

    model.SetName(L"太郎");

    EXPECT_EQ(count, 0);
}

TEST(GreetingScreenModelTest, Validate_NameTooLong_ReturnsAnErrorForName)
{
    GreetingScreenModel model;
    model.SetName(std::wstring(21, L'あ'));

    const ValidationResult errors = model.Validate();

    ASSERT_EQ(errors.size(), 1u);
    EXPECT_EQ(errors[0].properties, std::vector<int>{ static_cast<int>(GreetingProperty::Name) });
    EXPECT_EQ(errors[0].message, L"名前は 20 文字以内で入力してください");
    EXPECT_FALSE(model.IsValid());
}

TEST(GreetingScreenModelTest, Validate_NameWithinLimit_IsValid)
{
    GreetingScreenModel model;
    model.SetName(L"太郎");

    EXPECT_TRUE(model.Validate().empty());
    EXPECT_TRUE(model.IsValid());
}
'''


RESOURCE_H = '''#pragma once
// ダイアログのリソース ID。値は、呼び出す側の exe の ID と、重ならない範囲 (3000 台) にしてある
// (拡張 DLL は、exe のリソースと、同じ検索の列に入る)。UI テストは、コントロール ID の数値で部品を探す。
#define IDD_GREETING_DIALOG             3001
#define IDC_GREETING_NAME_EDIT          3002
#define IDC_GREETING_TEXT               3003
#define IDC_GREETING_CLEAR_BUTTON       3004
#define IDC_GREETING_ERROR_TEXT         3005

#ifdef APSTUDIO_INVOKED
#ifndef APSTUDIO_READONLY_SYMBOLS
#define _APS_NEXT_RESOURCE_VALUE        3002
#define _APS_NEXT_COMMAND_VALUE         32771
#define _APS_NEXT_CONTROL_VALUE         3006
#define _APS_NEXT_SYMED_VALUE           3000
#endif
#endif
'''

RC = '''#include "Resource.h"
#include "afxres.h"

// この .rc は、UTF-8 (BOM 付き) で書く。リソース コンパイラーに、UTF-8 だと伝える (日本語の文言を含むため)。
#pragma code_page(65001)

LANGUAGE LANG_JAPANESE, SUBLANG_DEFAULT

IDD_GREETING_DIALOG DIALOGEX 0, 0, 240, 100
STYLE DS_SETFONT | DS_MODALFRAME | DS_FIXEDSYS | WS_POPUP | WS_CAPTION | WS_SYSMENU
CAPTION "あいさつ"
FONT 9, "MS Shell Dlg", 0, 0, 0x1
BEGIN
    LTEXT           "名前(&N):",IDC_STATIC,7,9,30,8
    EDITTEXT        IDC_GREETING_NAME_EDIT,40,7,193,14,ES_AUTOHSCROLL
    LTEXT           "",IDC_GREETING_TEXT,7,30,226,8
    LTEXT           "",IDC_GREETING_ERROR_TEXT,7,45,226,8
    PUSHBUTTON      "クリア(&C)",IDC_GREETING_CLEAR_BUTTON,7,79,50,14
    DEFPUSHBUTTON   "OK",IDOK,129,79,50,14
    PUSHBUTTON      "キャンセル",IDCANCEL,183,79,50,14
END
'''

DIALOG_H = '''#pragma once
#include <afxwin.h>
#include "GreetingScreenModelInterface.h"
#include "Resource.h"

// DLL が提供する画面 (名前を入れると、挨拶を表示する)。状態と規則は、画面モデル (GreetingScreenModelInterface) が持つ。
// ダイアログは、画面モデルの状態を表示し、操作 (SetName / Clear) を呼ぶだけ。
class @@EXPORT@@GreetingDialog : public CDialog
{
    DECLARE_DYNAMIC(GreetingDialog)

public:
    enum { IDD = IDD_GREETING_DIALOG };

    GreetingDialog(@@SNS@@::GreetingScreenModelInterface& model, CWnd* parent = nullptr);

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
    @@SNS@@::GreetingScreenModelInterface& m_model;
    int m_handlerId = 0;
    bool m_validateOnExchange = false;   // 確定 (OnOK) のときだけ true。逐次更新 (EN_CHANGE) では、検査しない (Fail() は、全選択するので、打つたびに失敗すると、次の 1 文字が全部を置き換えてしまう)
    bool m_updating = true;    // 初期値は true。OnInitDialog の終わりで false にする (CDialog::OnInitDialog の UpdateData(FALSE) の間の通知を止める)
};
'''

DIALOG_CPP = '''#include "pch.h"
#include "GreetingDialog.h"
#include "ScreenModelUi.h"
@@INCLUDES@@
IMPLEMENT_DYNAMIC(GreetingDialog, CDialog)

GreetingDialog::GreetingDialog(@@SNS@@::GreetingScreenModelInterface& model, CWnd* parent)
    : CDialog(IDD, parent)
    , m_model(model)
{
}

void GreetingDialog::DoDataExchange(CDataExchange* pDX)
{
    CDialog::DoDataExchange(pDX);
    // 標準の DDX。CString のメンバーで受ける (変換で失敗しない)。DDV と、型付きのメンバーの DDX_Text は使わない
    // (失敗すると、MFC がメッセージボックスを出し、画面モデルの検査 (Validate) と誤りの表示から外れるため)。
    DDX_Text(pDX, IDC_GREETING_NAME_EDIT, m_name);
    if (pDX->m_bSaveAndValidate)
    {
        ExchangeModel(pDX);      // 全部の DDX のあとに、1 回 (欄にまたがる規則があるため)
    }
}

BOOL GreetingDialog::OnInitDialog()
{
    CDialog::OnInitDialog();     // 中で UpdateData(FALSE) が走る (メンバーは、まだ空。m_updating が true なので、通知は止まる)
    m_handlerId = m_model.AddHandler([this](int) { OnModelChanged(); });   // 通知を受ける登録
    LoadFromModel();             // 画面モデル → メンバー
    UpdateData(FALSE);           // メンバー → コントロール (DDX)
    RefreshOutputs();
    m_updating = false;
    return TRUE;
}

void GreetingDialog::OnDestroy()
{
    // 通知の登録は、閉じるときに、必ず解除する (しないと、閉じたあとの通知で、壊れたダイアログを呼ぶ)。
    m_model.RemoveHandler(m_handlerId);
    CDialog::OnDestroy();
}

HBRUSH GreetingDialog::OnCtlColor(CDC* dc, CWnd* wnd, UINT ctlColor)
{
    HBRUSH brush = CDialog::OnCtlColor(dc, wnd, ctlColor);
    // 誤りの文章は、赤字にする (色だけに頼らない。文章そのものが、誤りを伝える)。
    if (wnd->GetDlgCtrlID() == IDC_GREETING_ERROR_TEXT)
    {
        dc->SetTextColor(RGB(192, 0, 0));
    }
    return brush;
}

void GreetingDialog::OnInputChanged()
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
void GreetingDialog::OnOK()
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

void GreetingDialog::ExchangeModel(CDataExchange* pDX)   // DDV は使わない (検査は、画面モデルの Validate())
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

int GreetingDialog::ControlOf(const ValidationError& error) const
{
    if (!error.properties.empty() && error.properties.front() == static_cast<int>(@@SNS@@::GreetingProperty::Name))
    {
        return IDC_GREETING_NAME_EDIT;
    }
    return 0;
}

void GreetingDialog::OnClear()
{
    m_model.Clear();             // 結果は、通知 (OnModelChanged) で、入力欄に映る
    // クリアボタンが無効になるので、フォーカスを入力欄へ戻す。
    GetDlgItem(IDC_GREETING_NAME_EDIT)->SetFocus();
}

// 画面モデルが、自分で値を変えたとき (Clear など)。入力欄の変更への反応ではない通知で、入力欄を書き戻す。
void GreetingDialog::OnModelChanged()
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
void GreetingDialog::LoadFromModel()
{
    m_name = ToCString(m_model.GetName());
}

void GreetingDialog::SaveToModel()
{
    m_model.SetName(ToWString(m_name));
}

// 出力のコントロール (挨拶、誤りの文章、クリアの有効・無効) だけを更新する。入力欄は、書かない。
void GreetingDialog::RefreshOutputs()
{
    ShowText(IDC_GREETING_TEXT, ToCString(m_model.GetGreeting()));

    // 検査の誤り: 最初の 1 件の文章を表示する (欄ごとの表示は、誤りの対象の欄 (properties) で振り分ける)。
    CString error;
    for (const auto& e : m_model.Validate())
    {
        error = ToCString(e.message);
        break;
    }
    ShowText(IDC_GREETING_ERROR_TEXT, error);

    // 誤りの欄は、誤りがないとき隠す (空の LTEXT は、UIA が、直前の兄弟 (挨拶) の文字を、Name として借りるため。
    // 隠した欄は、UIA の木に出ない。ダイアログは固定配置なので、ほかのコントロールは動かない)。
    CWnd* errorControl = GetDlgItem(IDC_GREETING_ERROR_TEXT);
    const bool showError = !error.IsEmpty();
    const bool shownNow = (errorControl->GetStyle() & WS_VISIBLE) != 0;   // 子の可視判定 (ウィンドウとして見えるか) は使わない (親が、まだ表示されていない OnInitDialog の間は、常に false になるため、自分のスタイルを見る)
    if (shownNow != showError)
    {
        errorControl->ShowWindow(showError ? SW_SHOW : SW_HIDE);
    }

    // 有効・無効は、最後に、まとめて適用する (CanXxx・IsValid は、複数の値に依存するので、更新漏れを防ぐ)。
    GetDlgItem(IDC_GREETING_CLEAR_BUTTON)->EnableWindow(m_model.CanClear());
    // OK は、誤りがないときだけ有効にする (誤りの理由は、上の赤文字の欄に、常に見えている。押しても反応しないボタンは、無効にする)。
    // 空の名前は、誤りではないので、有効のまま。OnOK の検査は、Enter キーなどの経路の安全網。
    GetDlgItem(IDOK)->EnableWindow(m_model.IsValid());
}

// 違うときだけ書く (同じ文字を書き戻すと、再描画と通知が、無駄に起きる)。
void GreetingDialog::ShowText(int id, const CString& text)
{
    CString current;
    GetDlgItemText(id, current);
    if (current != text)
    {
        SetDlgItemText(id, text);
    }
}

BEGIN_MESSAGE_MAP(GreetingDialog, CDialog)
    ON_WM_DESTROY()
    ON_WM_CTLCOLOR()
    ON_EN_CHANGE(IDC_GREETING_NAME_EDIT, &GreetingDialog::OnInputChanged)
    ON_BN_CLICKED(IDC_GREETING_CLEAR_BUTTON, &GreetingDialog::OnClear)
END_MESSAGE_MAP()
@@SHOW@@'''


SHOW_H = '''#pragma once
#include <windows.h>
#include "@@NAME@@Api.h"

namespace @@NS@@
{
    // 画面 (GreetingDialog) を、モーダルで開く。戻り値は、IDOK か IDCANCEL。parent は、nullptr でよい。
    @@UP@@_API int ShowGreetingDialog(HWND parent);
}
'''

SHOW_CPP = '''
namespace @@NS@@
{
    int ShowGreetingDialog(HWND parent)
    {
        // 共有 MFC の標準 DLL: エクスポートする関数は、先頭で、これを呼ぶ (オブジェクト変数の宣言よりも前)。
        AFX_MANAGE_STATE(AfxGetStaticModuleState());
        // 画面モデルを作って、ダイアログへ渡す (組み立てる場所)。
        @@SNS@@::GreetingScreenModel model;
        GreetingDialog dialog(model, CWnd::FromHandle(parent));
        return static_cast<int>(dialog.DoModal());
    }
}
'''

HOST_STD_MAIN = '''#include <windows.h>
#include "ShowGreeting.h"

// 画面ホスト: UI DLL の画面を開くだけの exe。ダイアログが、そのまま、メインウィンドウになる (UI テストが、この exe を起動する)。
int APIENTRY wWinMain(_In_ HINSTANCE, _In_opt_ HINSTANCE, _In_ LPWSTR, _In_ int)
{
    return @@NS@@::ShowGreetingDialog(nullptr) == IDOK ? 0 : 1;
}
'''

HOST_EXT_PCH = '''#pragma once
#include <SDKDDKVer.h>
#define VC_EXTRALEAN
#include <afxwin.h>
#include <afxext.h>
'''

HOST_EXT_APP_H = '''#pragma once
#include "pch.h"

// 画面ホスト: UI DLL (MFC 拡張 DLL) の画面を開くだけの exe。ダイアログが、そのまま、メインウィンドウになる。
class HostApp : public CWinApp
{
public:
    BOOL InitInstance() override;
};
'''

HOST_EXT_APP_CPP = '''#include "pch.h"
#include "HostApp.h"
#include "GreetingDialog.h"
#include "GreetingScreenModel.h"

HostApp theApp;

BOOL HostApp::InitInstance()
{
    // DPI 認識モードは、.vcxproj のマニフェストツールの設定 (EnableDpiAwareness) で、宣言している。
    CWinApp::InitInstance();

    // 画面モデルを作って、ダイアログへ渡す (組み立てる場所)。
    @@SNS@@::GreetingScreenModel model;
    GreetingDialog dialog(model);
    m_pMainWnd = &dialog;
    dialog.DoModal();

    // ダイアログを閉じたら、メッセージループに入らずに、アプリケーションを終える。
    return FALSE;
}
'''

UITESTS_CS = '''using FlaUI.Core.AutomationElements;
using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace @@NS@@;

/// <summary>@@UI@@ (@@KIND@@) が提供する画面 (GreetingDialog) の、煙テスト。
/// 画面ホスト (@@HOST@@.exe) が、ダイアログを、そのまま、メインウィンドウとして開く。部品は、リソースのコントロール ID の数値で探す (@@UI@@/Resource.h)。
/// 挨拶の文の規則は、画面モデルの単体テスト (TestGreetingScreenModel.cpp) で確かめる。ここは、画面と規則が、つながっていることを確かめる。</summary>
[TestClass]
public class GreetingDialogUiTests : UiTestBase
{
    private const string NameEdit = "3002";
    private const string GreetingText = "3003";
    private const string ClearButton = "3004";

    [TestMethod]
    public void GreetingDialog_Opened_AsksForName()
    {
        Assert.IsTrue(WaitFor(() => Find(GreetingText).Name == "@@EMPTY@@"));
        Assert.IsFalse(Find(ClearButton).IsEnabled);
    }

    [TestMethod]
    public void GreetingDialog_NameEntered_ShowsGreeting()
    {
        Find(NameEdit).AsTextBox().Text = "太郎";   // ValuePattern (キー入力を使わない)
        Assert.IsTrue(WaitFor(() => Find(GreetingText).Name == "こんにちは、太郎 さん"));
        Assert.IsTrue(Find(ClearButton).IsEnabled);
    }

    [TestMethod]
    public void GreetingDialog_ClearClicked_EmptiesNameAndAsksForName()
    {
        Find(NameEdit).AsTextBox().Text = "太郎";
        Assert.IsTrue(WaitFor(() => Find(ClearButton).IsEnabled));
        UiDialogs.Click(Find(ClearButton));
        Assert.IsTrue(WaitFor(() => Find(NameEdit).AsTextBox().Text == ""));
        Assert.IsTrue(WaitFor(() => Find(GreetingText).Name == "@@EMPTY@@"));
    }
}
'''


def fill(t, **kv):
    for k, v in kv.items():
        t = t.replace(f'@@{k}@@', v)
    return t


def claude_md_section(ui, host, kind, logic):
    lk = 'MFC 標準 DLL (共有 MFC)' if kind == 'mfc-std-dll' else 'MFC 拡張 DLL'
    out = f'''
## 画面を持つ DLL (UI DLL) と、画面ホスト
- `{ui}`: {lk}。サンプルのダイアログ (`GreetingDialog`。`{ui}/Resource.h` の ID は 3000 台) を提供する。**画面を持つ層なので、`mfc-check` の LAY001 / LAY002 (ライブラリの GUI) の対象外** (名前に Ui / View / Dialog を含む DLL)。
- `{host}`: 画面ホストの exe。UI DLL の画面を開くだけで、ダイアログが、そのまま、メインウィンドウになる。**UI テスト (`{host}.UITests`) は、この exe を起動する。**
'''
    if kind == 'mfc-std-dll':
        out += '- 標準 DLL の公開関数 (`ShowGreetingDialog`) は、先頭で `AFX_MANAGE_STATE(AfxGetStaticModuleState());` を呼ぶ。ホストは、MFC なしの Win32 exe。\n'
    else:
        out += '- 拡張 DLL の画面は、ホスト (MFC の exe。`UseOfMfc=Dynamic`) のリソースの検索の列に入る。ホストの ID は、3000 より小さい値にする。\n'
    where = f'ロジック層 `{logic["name"]}`' if logic else f'UI DLL `{ui}`'
    out += f'- **画面の状態と規則 (挨拶の文、入力の検査、クリアの有効・無効) は、画面モデル (`GreetingScreenModel`。**すべての画面で必須**) に置く。** {where} の `GreetingScreenModel.h` / `GreetingScreenModelInterface.h` / `GreetingMessages.h` (ヘッダーだけ。MFC の型を使わない)。ダイアログは、`GreetingScreenModelInterface&` を受け取り、状態を表示して操作を呼ぶだけ。入力は、標準の `DoDataExchange` (`DDX_Text`。`CString` のメンバー。**DDV と、型付きのメンバーの `DDX_Text` は使わない。** 検査は、画面モデルの `Validate()` の 1 か所) で読む。入力欄の `EN_CHANGE` で `UpdateData(TRUE)` → `SaveToModel()` し、出力のコントロール (挨拶・誤りの文章・クリアの有効・無効) だけを `RefreshOutputs` で更新する (違うときだけ書く)。入力欄は、画面モデルが自分で値を変えたとき (`Clear` など) だけ、`OnModelChanged` で書き戻す。通知は `Observable.h` (窓口は `Subscribable` (`AddHandler` / `RemoveHandler`。画面のインターフェースが仮想継承し、画面モデルは `Observable` を public 継承して、転送を書かない)。複数の値を変える操作は最後に全体を 1 回)、誤りは `ScreenModelSupport.h` (`ValidationError`、`RepositoryException`)。文字列は `std::wstring` で、MFC 側の境界で `ScreenModelUi.h` の `ToCString` / `ToWString` が変換する (MBCS でも、ここだけで吸収する)。規則は、単体テスト (`TestGreetingScreenModel.cpp`) で確かめ、UI テストは、つながりと主要な操作だけを確かめる。詳細は、規約 `mfc-cpp.md`。\n'
    if not logic:
        out += '- ロジック層がないので、画面モデルは、UI DLL に置いてある。ロジック層を作ったら、ヘッダーを移して、単体テストを足す。\n'
    return out


def main():
    ap = argparse.ArgumentParser(description='画面を持つ MFC の DLL と、画面ホストの exe と、UI テストを足す')
    ap.add_argument('sln_dir')
    ap.add_argument('--name', default='UiLayer')
    ap.add_argument('--kind', choices=['mfc-std-dll', 'mfc-ext-dll'], default='mfc-std-dll')
    ap.add_argument('--logic')
    ap.add_argument('--host-name')
    ap.add_argument('--namespace')
    ap.add_argument('--toolset')
    ap.add_argument('--no-ui-tests', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    ident = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')
    ui = a.name
    host = a.host_name or f'{ui}Host'
    for n in (ui, host):
        if not ident.match(n):
            die(f'名前が不正 (英数字と _ のみ、先頭は英字か _): {n}')
    if not is_ui_name(ui):
        print(f'NOTE: {ui} の名前に Ui / View / Dialog の語がないので、mfc-check は、ライブラリの GUI (LAY001) を、指摘する。--ui {ui} で、画面を持つ層として、指定する')
    if re.search(r'Tests?$', ui) or re.search(r'Tests?$', host):
        die('名前が Test で終わるものは、使えない (ウォッチャーが、テストとして実行する)')
    sln_dir = os.path.abspath(a.sln_dir)
    if not os.path.isdir(sln_dir):
        die(f'フォルダがない: {sln_dir}')
    sln = AL.find_solution(sln_dir)
    sln_text = read_text(sln)
    for d in (ui, host):
        if os.path.exists(os.path.join(sln_dir, d)) or re.search(r'["/\\]' + re.escape(d) + r'\.vcxproj', sln_text):
            die(f'すでに存在する: {d} (何も書いていない)', 3)

    toolset = a.toolset or AL.detect_toolset(sln_dir)
    AL.set_platforms(AL.detect_platforms(sln_dir))   # 新しい画面ホストは、このソリューションのプラットフォームに、そろえる
    ns = a.namespace or AL.default_namespace(sln)
    up = ui.upper()
    logic = logic_info(sln_dir, sln, a.logic)
    sns = logic['ns'] if logic else ns                    # 画面モデルの名前空間
    sm_dir = logic['name'] if logic else ui               # 画面モデルのファイルを置くフォルダ (ロジック層がなければ、UI DLL)
    if os.path.exists(os.path.join(sln_dir, sm_dir, 'GreetingScreenModel.h')):
        die(f'すでに存在する: {sm_dir}/GreetingScreenModel.h (何も書いていない)', 3)
    # 共通の部品 (実物のヘッダーを、そのままコピーする)。すでにあるときは、足さない
    common = {}
    for fn in ('Observable.h', 'ScreenModelSupport.h'):
        if not os.path.exists(os.path.join(sln_dir, sm_dir, fn)):
            with open(os.path.join(HERE, '..', 'assets', fn), encoding='utf-8') as f:
                common[fn] = f.read()
    sm_files = {
        'GreetingScreenModelInterface.h': fill(SM_INTERFACE_H, SNS=sns),
        'GreetingMessages.h': fill(SM_MESSAGES_H, SNS=sns, EMPTY=EMPTY_TEXT),
        'GreetingScreenModel.h': fill(SM_MODEL_H, SNS=sns),
    }
    sm_files.update(common)

    ug, hg = AL.new_guid(), AL.new_guid()
    files, plain, edits = {}, {}, {}      # 新しいファイル (BOM 付き) / 新しいファイル (BOM なし。今は、空) / 既存のファイルの編集 (パス -> 関数)

    # ---- UI DLL
    uses = [logic['name']] if logic else []
    base = AL.dll_files(ui, ns, uses, toolset, ug, kind=a.kind)
    std = a.kind == 'mfc-std-dll'
    new_items = ['GreetingDialog.h', 'GreetingDialog.cpp', 'ScreenModelUi.h', f'{ui}.rc', 'Resource.h'] + (['ShowGreeting.h'] if std else [])
    if not logic:
        new_items += list(sm_files)       # ロジック層がないので、画面モデルは、UI DLL に置く
    vtext = base[f'{ui}/{ui}.vcxproj']
    vtext = add_to_vcxproj(vtext, new_items)
    if logic:
        vtext = add_group(vtext, ref_lines(logic['name'], logic['guid'], _nl(vtext)))
    base[f'{ui}/{ui}.vcxproj'] = vtext
    all_items = [m.group(1) for m in re.finditer(r'<(?:ClInclude|ClCompile|ResourceCompile) Include="([^"]+)"', vtext)]
    base[f'{ui}/{ui}.vcxproj.filters'] = AL.vcxproj_filters(all_items)
    files.update(base)
    includes = ('#include "GreetingScreenModel.h"\n#include "ShowGreeting.h"\n' if std else '')
    files[f'{ui}/GreetingDialog.h'] = fill(DIALOG_H, EXPORT='' if std else 'AFX_EXT_CLASS ', SNS=sns)
    files[f'{ui}/GreetingDialog.cpp'] = fill(DIALOG_CPP, INCLUDES=includes, SNS=sns,
                                             SHOW=fill(SHOW_CPP, NS=ns, SNS=sns) if std else '')
    files[f'{ui}/ScreenModelUi.h'] = SM_UI_H
    if not logic:
        for fn, text in sm_files.items():
            files[f'{ui}/{fn}'] = text
    files[f'{ui}/Resource.h'] = RESOURCE_H
    files[f'{ui}/{ui}.rc'] = RC   # UTF-8 (BOM 付き)・CRLF。日本語の文言を含むため、#pragma code_page(65001)
    if std:
        files[f'{ui}/ShowGreeting.h'] = fill(SHOW_H, NAME=ui, NS=ns, UP=up)

    # ---- 画面ホスト
    if std:
        items = ['main.cpp']
        files[f'{host}/main.cpp'] = fill(HOST_STD_MAIN, NS=ns)
        files[f'{host}/{host}.vcxproj'] = AL.vcxproj(host, hg, 'Application', toolset, items, [(ui, ug)], [f'$(ProjectDir)..\\{ui}'], '_WINDOWS;', 'Windows')
    else:
        items = ['pch.h', 'HostApp.h', 'HostApp.cpp']
        files[f'{host}/pch.h'] = HOST_EXT_PCH
        files[f'{host}/HostApp.h'] = HOST_EXT_APP_H
        files[f'{host}/HostApp.cpp'] = fill(HOST_EXT_APP_CPP, SNS=sns)
        files[f'{host}/{host}.vcxproj'] = AL.vcxproj(host, hg, 'Application', toolset, items, [(ui, ug)], [f'$(ProjectDir)..\\{ui}'] + ([f'$(ProjectDir)..\\{logic["name"]}'] if logic else []), '_WINDOWS;', 'Windows', mfc=True)
    files[f'{host}/{host}.vcxproj.filters'] = AL.vcxproj_filters(items)
    projects = [(ui, ug), (host, hg)]

    # ---- ロジック層 (画面モデル) と、その単体テスト。画面モデルは、ヘッダーだけで書いてある (DLL の境界に、std の型を出さない)
    notes = []
    if logic:
        ln = logic['name']
        for fn, text in sm_files.items():
            files[f'{ln}/{fn}'] = text
        for fn in ('.vcxproj', '.vcxproj.filters'):
            p = f'{ln}/{ln}{fn}'
            if os.path.isfile(os.path.join(sln_dir, p)):
                edits[p] = (lambda t, fn=fn: (add_to_vcxproj if fn == '.vcxproj' else add_to_filters)(t, list(sm_files)))
        if logic['test']:
            tn = logic['test']
            files[f'{tn}/TestGreetingScreenModel.cpp'] = fill(GREETING_TEST, SNS=sns, EMPTY=EMPTY_TEXT)
            for fn in ('.vcxproj', '.vcxproj.filters'):
                p = f'{tn}/{tn}{fn}'
                if os.path.isfile(os.path.join(sln_dir, p)):
                    edits[p] = (lambda t, fn=fn: (add_to_vcxproj if fn == '.vcxproj' else add_to_filters)(t, ['TestGreetingScreenModel.cpp']))
        else:
            notes.append(f'NOTE: {ln} のテストのプロジェクトがないので、画面モデルの単体テストは、作らない (cpp-test-first の add_layer.py --tests-only で、足せる)')
    else:
        notes.append('NOTE: ロジック層がないので、画面モデル (GreetingScreenModel ほか) は、UI DLL に置いた。ロジック層を作ったら、ヘッダーを移して、単体テストを足す')

    print(f'ソリューション : {os.path.basename(sln)}')
    print(f'UI DLL         : {ui} ({"MFC 標準 DLL (共有 MFC)" if std else "MFC 拡張 DLL"})')
    print(f'画面ホスト     : {host} ({"MFC なしの Win32 exe" if std else "MFC の exe (UseOfMfc=Dynamic)"})')
    print(f'ロジック層     : {logic["name"] if logic else "なし"}')
    print(f'名前空間       : {ns}')
    for rel in list(files) + list(plain):
        print(f'  + {rel}')
    for rel in edits:
        print(f'  ~ {rel}')
    print(f'  ~ {os.path.basename(sln)} ({len(projects)} プロジェクトを追加: {", ".join(n for n, _ in projects)})')
    if not a.no_ui_tests:
        print(f'  + {host}.UITests/ (add_ui_tests.py --app {host}) と GreetingDialogUiTests.cs')
    for n in notes:
        print(n)
    if a.dry_run:
        print('(dry-run: 何も書いていない)')
        return

    AL.write_files(sln_dir, files)
    for rel, text in plain.items():
        p = os.path.join(sln_dir, *rel.split('/'))
        with open(p, 'wb') as f:
            f.write(AL.to_crlf(text).encode('ascii'))
    for rel, fn in edits.items():
        p = os.path.join(sln_dir, *rel.split('/'))
        write_bom(p, fn(read_text(p)))
    AL.register(sln, projects)

    md = os.path.join(sln_dir, 'CLAUDE.md')
    if os.path.isfile(md):
        t = read_text(md)
        if '## 画面を持つ DLL (UI DLL)' not in t:
            bom = open(md, 'rb').read(3) == AL.BOM
            with open(md, 'wb') as f:
                f.write((AL.BOM if bom else b'') + (t.rstrip('\n') + '\n' + claude_md_section(ui, host, a.kind, logic)).encode('utf-8'))

    if not a.no_ui_tests:
        script = os.path.join(HERE, '..', '..', 'new-solution', 'scripts', 'add_ui_tests.py')
        if not os.path.isfile(script):
            die('add_ui_tests.py が見つからない (new-solution Skill も、配布されている必要がある)')
        sys.stdout.flush()
        r = subprocess.run([sys.executable, '-I', script, sln_dir, '--app', host])
        if r.returncode != 0:
            sys.exit(r.returncode)
        csproj = os.path.join(sln_dir, f'{host}.UITests', f'{host}.UITests.csproj')
        m = re.search(r'<RootNamespace>([^<]+)</RootNamespace>', read_text(csproj)) if os.path.isfile(csproj) else None
        root = m.group(1) if m else f'{host}.UITests'
        AL.write_files(sln_dir, {f'{host}.UITests/GreetingDialogUiTests.cs': fill(
            UITESTS_CS, NS=root, UI=ui, KIND='MFC 標準 DLL' if std else 'MFC 拡張 DLL', HOST=host, EMPTY=EMPTY_TEXT)})
        print(f'  + {host}.UITests/GreetingDialogUiTests.cs')
    print('完了。')


if __name__ == '__main__':
    main()
