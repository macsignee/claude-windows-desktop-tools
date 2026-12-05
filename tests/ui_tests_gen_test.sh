#!/usr/bin/env bash
# ui_tests_gen_test.sh - add_ui_tests.py と、new_solution.py --ui-tests flaui を検証する (Windows も .NET も不要)。
export LC_ALL=C
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NS="$ROOT/skills/new-solution/scripts/new_solution.py"
UI="$ROOT/skills/new-solution/scripts/add_ui_tests.py"
WC="$ROOT/skills/wpf-check/scripts/wpf_check.py"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
PASS=0; FAIL=0
ok() { if [ "$2" = 1 ]; then PASS=$((PASS+1)); else FAIL=$((FAIL+1)); echo "FAIL: $1"; fi; }
b() { [ "$1" = 0 ] && echo 1 || echo 0; }   # rc=0 なら 1

# --- WPF: 作成と同時に
python3 -I "$NS" "$T/WpfUi" --type wpf --layers data,logic,viewmodel --tests mstest --ui-tests flaui >"$T/o1" 2>&1; rc=$?
ok "WPF: new-solution --ui-tests flaui succeeds" "$(b $rc)"
for f in WpfUi.UITests.csproj UiTestBase.cs AppLocator.cs Screenshots.cs UiNative.cs MainWindowUiTests.cs; do
    ok "WPF: WpfUi.UITests/$f exists" "$([ -f "$T/WpfUi/WpfUi.UITests/$f" ] && echo 1 || echo 0)"
done
ok "WPF: slnx has the UITests project" "$(grep -q 'WpfUi.UITests/WpfUi.UITests.csproj' "$T/WpfUi/WpfUi.slnx" && echo 1 || echo 0)"
ok "WPF: csproj references FlaUI 5.0.0 + MSTest, net10.0-windows" "$(grep -q 'FlaUI.UIA3" Version="5.0.0"' "$T/WpfUi/WpfUi.UITests/WpfUi.UITests.csproj" && grep -q 'MSTest.TestFramework' "$T/WpfUi/WpfUi.UITests/WpfUi.UITests.csproj" && grep -q '<TargetFramework>net10.0-windows</TargetFramework>' "$T/WpfUi/WpfUi.UITests/WpfUi.UITests.csproj" && echo 1 || echo 0)"
ok "WPF: standard View -> sample tests use AutomationId (NameTextBox / GreetingText / ClearButton)" "$(grep -q 'Find("NameTextBox")' "$T/WpfUi/WpfUi.UITests/MainWindowUiTests.cs" && grep -q 'ClearButton' "$T/WpfUi/WpfUi.UITests/MainWindowUiTests.cs" && echo 1 || echo 0)"
ok "WPF: generated View has AutomationIds" "$(grep -q 'AutomationId="NameTextBox"' "$T/WpfUi/WpfUi/Views/MainWindow.xaml" && grep -q 'AutomationId="GreetingText"' "$T/WpfUi/WpfUi/Views/MainWindow.xaml" && grep -q 'AutomationId="ClearButton"' "$T/WpfUi/WpfUi/Views/MainWindow.xaml" && echo 1 || echo 0)"
ok "WPF: no leftover placeholders (__X__) in generated files" "$(grep -rq '__[A-Z]*__' "$T/WpfUi/WpfUi.UITests" && echo 0 || echo 1)"
ok "WPF: files are UTF-8 BOM + CRLF" "$(head -c 3 "$T/WpfUi/WpfUi.UITests/UiTestBase.cs" | od -An -tx1 | tr -d ' \n' | grep -q '^efbbbf' && grep -q $'\r' "$T/WpfUi/WpfUi.UITests/UiTestBase.cs" && echo 1 || echo 0)"
ok "WPF: CLAUDE.md has the UI test section" "$(grep -q '## UI テスト (FlaUI)' "$T/WpfUi/CLAUDE.md" && echo 1 || echo 0)"
ok "WPF: CLAUDE.md says UI tests are NOT part of build -> test, run on request (uitest_once.sh), /ui-test-first for the loop, --filter / --ui-timeout" "$(grep -q 'ビルド → テスト (`build_test_once.sh`) の流れには、含めない' "$T/WpfUi/CLAUDE.md" && grep -q 'uitest_once.sh "$PWD" 900' "$T/WpfUi/CLAUDE.md" && grep -q '/ui-test-first' "$T/WpfUi/CLAUDE.md" && grep -q -- '--filter' "$T/WpfUi/CLAUDE.md" && grep -q -- '--ui-timeout' "$T/WpfUi/CLAUDE.md" && ! grep -q '続けて `uitest_once.sh' "$T/WpfUi/CLAUDE.md" && echo 1 || echo 0)"
# --refresh-claude-md: 古い節 (流れの指示がない) を、最新にする。後ろの節は、残る
python3 - "$T/WpfUi/CLAUDE.md" <<'PY'
import sys,re
p=sys.argv[1]; t=open(p,encoding="utf-8").read()
i=t.index("## UI テスト (FlaUI)")
t=t[:i]+"## UI テスト (FlaUI)\n- 古い説明\n\n## 後ろの節\n- 残る\n"
open(p,"w",encoding="utf-8").write(t)
PY
python3 -I "$UI" "$T/WpfUi" --refresh-claude-md >"$T/o6" 2>&1; rc=$?
ok "refresh-claude-md: old section replaced, following section kept, only one UI section" "$([ $rc = 0 ] && ! grep -q '古い説明' "$T/WpfUi/CLAUDE.md" && grep -q 'uitest_once.sh "$PWD" 900' "$T/WpfUi/CLAUDE.md" && grep -q '## 後ろの節' "$T/WpfUi/CLAUDE.md" && [ "$(grep -c '## UI テスト (FlaUI)' "$T/WpfUi/CLAUDE.md")" = 1 ] && echo 1 || echo 0)"
out="$(python3 -I "$WC" "$T/WpfUi" --all)"; rc=$?
ok "WPF: wpf-check finds nothing (UI002 satisfied by the standard View)" "$([ $rc = 0 ] && grep -qF 'error 0 / warning 0 / info 0' <<<"$out" && echo 1 || echo 0)"

# --- 目で確かめる (スローモーション) とトレース
ok "visible mode: UiTestBase reads UITEST_SLOWMO_MS, writes the trace, brings the window to front" "$(grep -q 'UITEST_SLOWMO_MS' "$T/WpfUi/WpfUi.UITests/UiTestBase.cs" && grep -q 'UiTrace.Write' "$T/WpfUi/WpfUi.UITests/UiTestBase.cs" && grep -q 'BringToFront' "$T/WpfUi/WpfUi.UITests/UiTestBase.cs" && grep -q 'ui-trace.txt' "$T/WpfUi/WpfUi.UITests/UiNative.cs" && echo 1 || echo 0)"
ok "Screenshots falls back to a screen capture on the user's desktop when PrintWindow is blank" "$(grep -q 'IsBlank' "$T/WpfUi/WpfUi.UITests/Screenshots.cs" && grep -q 'Capture.Element' "$T/WpfUi/WpfUi.UITests/Screenshots.cs" && echo 1 || echo 0)"
# --refresh-support-files: ツールが持つファイルだけを最新にし、テストの本体は触らない
echo '// old' > "$T/WpfUi/WpfUi.UITests/UiTestBase.cs"; rm -f "$T/WpfUi/WpfUi.UITests/UiNative.cs"
echo '// my test' > "$T/WpfUi/WpfUi.UITests/MainWindowUiTests.cs"
python3 -I "$UI" "$T/WpfUi" --refresh-support-files >"$T/o7" 2>&1; rc=$?
ok "refresh-support-files: support files regenerated, the test body untouched" "$([ $rc = 0 ] && grep -q 'UITEST_SLOWMO_MS' "$T/WpfUi/WpfUi.UITests/UiTestBase.cs" && [ -f "$T/WpfUi/WpfUi.UITests/UiNative.cs" ] && [ "$(cat "$T/WpfUi/WpfUi.UITests/MainWindowUiTests.cs")" = '// my test' ] && echo 1 || echo 0)"

# --- 二重実行は、何も書かない (rc=3)
python3 -I "$UI" "$T/WpfUi" >/dev/null 2>&1; rc=$?
ok "WPF: running again refuses (rc=3, nothing overwritten)" "$([ $rc = 3 ] && echo 1 || echo 0)"

# --- WPF: 後付け (--ui-tests flaui だけ)
python3 -I "$NS" "$T/WpfLate" --type wpf --layers logic,viewmodel --tests none >/dev/null 2>&1
python3 -I "$NS" "$T/WpfLate" --ui-tests flaui >"$T/o2" 2>&1; rc=$?
ok "WPF: retrofit (--ui-tests flaui only) succeeds" "$(b $rc)"
ok "WPF: retrofit created WpfLate.UITests" "$([ -f "$T/WpfLate/WpfLate.UITests/WpfLate.UITests.csproj" ] && echo 1 || echo 0)"

# --- dry-run は、何も書かない
python3 -I "$NS" "$T/WpfDry" --type wpf --layers none --tests none --ui-tests flaui --dry-run >"$T/o3" 2>&1; rc=$?
ok "dry-run for a new solution writes nothing" "$([ $rc = 0 ] && [ ! -e "$T/WpfDry" ] && grep -q 'UITests' "$T/o3" && echo 1 || echo 0)"

# --- AutomationId のない View (標準でない) -> 一般のひな形 + NOTE
mkdir -p "$T/Plain"; python3 -I "$NS" "$T/Plain" --type wpf --layers logic --tests none >/dev/null 2>&1
sed -i 's/ AutomationProperties.AutomationId="[A-Za-z]*"//' "$T/Plain/Plain/Views/MainWindow.xaml" 2>/dev/null
python3 -I "$UI" "$T/Plain" >"$T/o4" 2>&1; rc=$?
ok "non-standard View: generic sample (window opens only) and a NOTE about AutomationId" "$([ $rc = 0 ] && ! grep -q 'Find("NameTextBox")' "$T/Plain/Plain.UITests/MainWindowUiTests.cs" && grep -q 'NOTE: View に' "$T/o4" && echo 1 || echo 0)"
out="$(python3 -I "$WC" "$T/Plain" --all)"
ok "non-standard View: wpf-check UI002 warns about the controls (UITests project exists)" "$(grep -qF 'UI002' <<<"$out" && echo 1 || echo 0)"

# --- MFC (C++): 混在になる
python3 -I "$NS" "$T/MfcDlg" --type mfc-dialog --layers none --tests none --ui-tests flaui >"$T/o5" 2>&1; rc=$?
ok "MFC: new-solution --ui-tests flaui succeeds" "$(b $rc)"
ok "MFC: UITests project added to the slnx (mixed C++ + .NET)" "$(grep -q 'MfcDlg.vcxproj' "$T/MfcDlg/MfcDlg.slnx" && grep -q 'MfcDlg.UITests/MfcDlg.UITests.csproj' "$T/MfcDlg/MfcDlg.slnx" && echo 1 || echo 0)"
ok "MFC: standard dialog -> sample tests use the control IDs (1001 / 1002 / 1003 = AutomationId)" "$(f="$T/MfcDlg/MfcDlg.UITests/MainWindowUiTests.cs"; grep -q 'NameEdit = "1001"' "$f" && grep -q 'GreetingText = "1002"' "$f" && grep -q 'ClearButton = "1003"' "$f" && grep -q 'Greeting_NameEntered_ShowsGreeting' "$f" && ! grep -q '__ID_' "$f" && echo 1 || echo 0)"
ok "MFC: the generated dialog defines those IDs, and the .rc has the Edit / static / button" "$(r="$T/MfcDlg/MfcDlg/MfcDlg.rc"; grep -q 'EDITTEXT *IDC_NAME_EDIT' "$r" && grep -q 'IDC_GREETING_TEXT' "$r" && grep -q 'PUSHBUTTON *"クリア(&C)",IDC_CLEAR_BUTTON' "$r" && echo 1 || echo 0)"
python3 -I "$NS" "$T/MfcSdi" --type mfc --layers none --tests none --ui-tests flaui >"$T/o5b" 2>&1; rc=$?
ok "MFC (SDI): new-solution --ui-tests flaui succeeds" "$(b $rc)"
ok "MFC (SDI, no standard dialog): generic sample (window opens only)" "$(f="$T/MfcSdi/MfcSdi.UITests/MainWindowUiTests.cs"; grep -q 'MainWindow_Opens_WithTitle' "$f" && ! grep -q 'Greeting_NameEntered' "$f" && echo 1 || echo 0)"
ok "MFC: NOTE about the mixed solution" "$(grep -q '混在' "$T/o5" && echo 1 || echo 0)"

# --- 異常系
python3 -I "$UI" "$T/Plain" --app NoSuchApp >/dev/null 2>&1; rc=$?
ok "unknown --app is rejected" "$([ $rc != 0 ] && echo 1 || echo 0)"
python3 -I "$UI" "/no/such/dir" >/dev/null 2>&1; rc=$?
ok "missing folder is rejected" "$([ $rc != 0 ] && echo 1 || echo 0)"


# --- UiDialogs.cs (ダイアログ・メニュー・コンボなどの、操作の道具): 3 つのフレームワークで、同じファイルが作られる
D="$T/WpfUi/WpfUi.UITests/UiDialogs.cs"
ok "UiDialogs.cs exists in WPF UITests (and is listed in the add_ui_tests output)" "$([ -f "$D" ] && grep -q 'UiDialogs.cs' "$T/o1" && echo 1 || echo 0)"
ok "UiDialogs: key API present (Click / WaitModal / ExpandMenu / MenuCommand / SelectComboItem / SelectListItem / SetSlider / SetScrollBar / SelectTab / PressDialogButton / AnswerMessageBox / PickFile / FindWindow / DumpTree)" "$(ok_all=1; for m in 'string Click(' 'Window? WaitModal(' 'void ExpandMenu(' 'void MenuCommand(' 'string SelectComboItem(' 'string SelectListItem(' 'string SetSlider(' 'string SetScrollBar(' 'void SelectTab(' 'string PressDialogButton(' 'string AnswerMessageBox(' 'string PickFile(' 'Window? FindWindow(' 'string DumpTree('; do grep -qF "$m" "$D" || ok_all=0; done; echo $ok_all)"
ok "UiDialogs: switches by FrameworkId / window handle (WPF / WinForm / Win32)" "$(grep -q 'FrameworkId' "$D" && grep -q 'BM_CLICK' "$D" && grep -q 'CB_SETCURSEL' "$D" && grep -q 'WM_COMMAND' "$D" && echo 1 || echo 0)"
ok "UiDialogs: WPF menu on a separate desktop gives an actionable failure (run_watcher_visible.cmd)" "$(grep -q 'run_watcher_visible.cmd' "$D" && echo 1 || echo 0)"
ok "UiDialogs: braces are balanced" "$(python3 - "$D" <<'PY'
import sys
t=open(sys.argv[1],encoding='utf-8-sig').read()
print(1 if t.count('{')==t.count('}') and t.count('(')==t.count(')') else 0)
PY
)"
ok "UiDialogs: UTF-8 BOM + CRLF, namespace filled" "$(head -c 3 "$D" | od -An -tx1 | tr -d ' \n' | grep -q '^efbbbf' && grep -q $'\r' "$D" && grep -q 'namespace WpfUi.UITests;' "$D" && echo 1 || echo 0)"
ok "UiTestBase: OpenModal / WaitWindow wrappers" "$(grep -q 'Window OpenModal(' "$T/WpfUi/WpfUi.UITests/UiTestBase.cs" && grep -q 'WaitWindow(string title)' "$T/WpfUi/WpfUi.UITests/UiTestBase.cs" && echo 1 || echo 0)"
ok "CLAUDE.md: tells to use UiDialogs and the pure-function + smoke-test split" "$(grep -q 'UiDialogs' "$T/WpfUi/CLAUDE.md" && grep -q '煙テスト' "$T/WpfUi/CLAUDE.md" && grep -q 'run_watcher_visible.cmd' "$T/WpfUi/CLAUDE.md" && echo 1 || echo 0)"
# refresh-support-files は、UiDialogs.cs も、作り直す (古いプロジェクトへ、後から、足せる)
rm -f "$D"
python3 -I "$UI" "$T/WpfUi" --refresh-support-files >"$T/o8" 2>&1; rc=$?
ok "refresh-support-files: UiDialogs.cs is (re)created" "$([ $rc = 0 ] && [ -f "$D" ] && echo 1 || echo 0)"
# WinForms / MFC (C++) でも、同じファイル
python3 -I "$NS" "$T/WfUi" --type winforms --layers logic --tests mstest --ui-tests flaui >/dev/null 2>&1
ok "WinForms: UiDialogs.cs generated" "$([ -f "$T/WfUi/WfUi.UITests/UiDialogs.cs" ] && echo 1 || echo 0)"
python3 -I "$NS" "$T/MfcUi" --type mfc-dialog --layers logic --tests none --ui-tests flaui >/dev/null 2>&1
ok "MFC (C++): UiDialogs.cs generated" "$([ -f "$T/MfcUi/MfcUi.UITests/UiDialogs.cs" ] && echo 1 || echo 0)"
ok "Fake screens (PR C): UiTestBase resolves UITEST_FAKE_SCREENS > uitest.settings fake_screens= > empty, merges [FakeScreen] of the test method, passes APP_FAKE_SCREENS (null when empty), traces fake_screens" "$(b="$T/WfUi/WfUi.UITests/UiTestBase.cs"; grep -q 'UITEST_FAKE_SCREENS' "$b" && grep -q 'fake_screens=' "$b" && grep -q 'typeof(FakeScreenAttribute)' "$b" && grep -q 'SetEnvironmentVariable("APP_FAKE_SCREENS", FakeScreens.Length > 0 ? FakeScreens : null)' "$b" && grep -q 'fake_screens: ' "$b" && grep -q 'class FakeScreenAttribute : Attribute' "$b" && grep -q '^fake_screens=' "$T/WfUi/WfUi.UITests/uitest.settings" && echo 1 || echo 0)"
ok "Fake screens (PR C): WinForms sample has a [FakeScreen(\"Main\", \"NameEntered\")] UI test" "$(grep -q 'FakeScreen("Main", "NameEntered")' "$T/WfUi/WfUi.UITests/MainWindowUiTests.cs" && echo 1 || echo 0)"
ok "Fake screens (v2.118.0): WinForms sample has a [FakeScreen(\"Main\", \"InvalidName\")] UI test for NameErrorLabel" "$(f="$T/WfUi/WfUi.UITests/MainWindowUiTests.cs"; grep -q 'FakeScreen("Main", "InvalidName")' "$f" && grep -q 'Find("NameErrorLabel")' "$f" && echo 1 || echo 0)"
ok "Fake screens (PR C): MFC sample has a [FakeScreen(\"Main\", \"InvalidName\")] UI test for IDC_ERROR_TEXT (1004)" "$(f="$T/MfcUi/MfcUi.UITests/MainWindowUiTests.cs"; grep -q 'FakeScreen("Main", "InvalidName")' "$f" && grep -q 'Find("1004")' "$f" && echo 1 || echo 0)"
python3 -I "$NS" "$T/WpfScn" --type wpf --layers data,logic,viewmodel --tests mstest --ui-tests flaui >/dev/null 2>&1
ok "Fake screens (PR C): WPF sample has a [FakeScreen(\"Main\", \"InvalidName\")] UI test for NameErrorText, and DebugScenarios.cs applies the scenario to the real ViewModel in App.xaml.cs" "$(f="$T/WpfScn/WpfScn.UITests/MainWindowUiTests.cs"; grep -q 'FakeScreen("Main", "InvalidName")' "$f" && grep -q 'Find("NameErrorText")' "$f" && grep -q 'ApplyMainScenario(scenarios, viewModel)' "$T/WpfScn/WpfScn/App.xaml.cs" && grep -q 'MainViewModel model' "$T/WpfScn/WpfScn/DebugScenarios.cs" && echo 1 || echo 0)"

# 既存のソリューション (v2.125.11 より前に作った。シナリオの切り替えのファイルが ScreenModelSelector.cs / .h) にも、シナリオの UI テストを足せる
python3 -I "$NS" "$T/WpfOld" --type wpf --layers data,logic,viewmodel --tests mstest --ui-tests none >/dev/null 2>&1
mv "$T/WpfOld/WpfOld/DebugScenarios.cs" "$T/WpfOld/WpfOld/ScreenModelSelector.cs" 2>/dev/null
python3 -I "$UI" "$T/WpfOld" >/dev/null 2>&1
ok "old name (ScreenModelSelector.cs): WPF solution still gets the [FakeScreen] scenario UI test" "$(grep -q 'FakeScreen("Main", "InvalidName")' "$T/WpfOld/WpfOld.UITests/MainWindowUiTests.cs" 2>/dev/null && echo 1 || echo 0)"
python3 -I "$NS" "$T/WfOld" --type winforms --layers data,logic --tests mstest --ui-tests none >/dev/null 2>&1
mv "$T/WfOld/WfOld/DebugScenarios.cs" "$T/WfOld/WfOld/ScreenModelSelector.cs" 2>/dev/null
python3 -I "$UI" "$T/WfOld" >/dev/null 2>&1
ok "old name (ScreenModelSelector.cs): WinForms solution still gets the [FakeScreen] scenario UI test" "$(grep -q 'FakeScreen("Main"' "$T/WfOld/WfOld.UITests/MainWindowUiTests.cs" 2>/dev/null && echo 1 || echo 0)"
# v2.125.11〜16 に作ったソリューション (ファイルが ScenarioSelector.cs / .h) にも
python3 -I "$NS" "$T/WpfMid" --type wpf --layers data,logic,viewmodel --tests mstest --ui-tests none >/dev/null 2>&1
mv "$T/WpfMid/WpfMid/DebugScenarios.cs" "$T/WpfMid/WpfMid/ScenarioSelector.cs" 2>/dev/null
python3 -I "$UI" "$T/WpfMid" >/dev/null 2>&1
ok "middle name (ScenarioSelector.cs, v2.125.11-16): WPF solution still gets the [FakeScreen] scenario UI test" "$(grep -q 'FakeScreen("Main", "InvalidName")' "$T/WpfMid/WpfMid.UITests/MainWindowUiTests.cs" 2>/dev/null && echo 1 || echo 0)"
python3 -I "$NS" "$T/WfMid" --type winforms --layers data,logic --tests mstest --ui-tests none >/dev/null 2>&1
mv "$T/WfMid/WfMid/DebugScenarios.cs" "$T/WfMid/WfMid/ScenarioSelector.cs" 2>/dev/null
python3 -I "$UI" "$T/WfMid" >/dev/null 2>&1
ok "middle name (ScenarioSelector.cs, v2.125.11-16): WinForms solution still gets the [FakeScreen] scenario UI test" "$(grep -q 'FakeScreen("Main"' "$T/WfMid/WfMid.UITests/MainWindowUiTests.cs" 2>/dev/null && echo 1 || echo 0)"

# uitest.settings: UI テストの既定 (ウォッチャーが読む)。WPF は visible (WPF のメニューは別のデスクトップで開かない)、それ以外は separate
sv() { sed 's/\r$//; s/^\xEF\xBB\xBF//; s/#.*$//' "$1" | grep -E '^[[:space:]]*desktop[[:space:]]*=' | tr -d ' \n'; }
ok "uitest.settings: WPF -> desktop=visible" "$([ "$(sv "$T/WpfUi/WpfUi.UITests/uitest.settings")" = 'desktop=visible' ] && echo 1 || echo 0)"
ok "uitest.settings: WinForms -> desktop=separate" "$([ "$(sv "$T/WfUi/WfUi.UITests/uitest.settings")" = 'desktop=separate' ] && echo 1 || echo 0)"
ok "uitest.settings: MFC (C++) -> desktop=separate" "$([ "$(sv "$T/MfcUi/MfcUi.UITests/uitest.settings")" = 'desktop=separate' ] && echo 1 || echo 0)"
ok "uitest.settings: has slowmo=0 and explains the options (comments)" "$(grep -q '^slowmo=0' "$T/WpfUi/WpfUi.UITests/uitest.settings" && grep -q 'uitest_once.sh --visible' "$T/WfUi/WfUi.UITests/uitest.settings" && echo 1 || echo 0)"
# refresh-support-files: 既存の設定 (利用者の選択) は、上書きしない。なければ、足す
printf 'desktop=separate\n' > "$T/WpfUi/WpfUi.UITests/uitest.settings"
python3 -I "$UI" "$T/WpfUi" --refresh-support-files >/dev/null 2>&1
ok "refresh-support-files: an existing uitest.settings is kept" "$([ "$(sv "$T/WpfUi/WpfUi.UITests/uitest.settings")" = 'desktop=separate' ] && echo 1 || echo 0)"
rm -f "$T/WpfUi/WpfUi.UITests/uitest.settings"
python3 -I "$UI" "$T/WpfUi" --refresh-support-files >/dev/null 2>&1
ok "refresh-support-files: a missing uitest.settings is added (WPF: visible)" "$([ "$(sv "$T/WpfUi/WpfUi.UITests/uitest.settings")" = 'desktop=visible' ] && echo 1 || echo 0)"
# 第 2 弾の取り込み (実機の PoC: WinForms / WPF / MFC) で、UiDialogs に足した道具
D="$T/WpfUi/WpfUi.UITests/UiDialogs.cs"
ok "UiDialogs (batch 2): new helpers present" "$(ok_all=1; for m in 'void PostKey(IntPtr hwnd, int vk)' 'void FocusAndKeys(' 'AutomationElement[] ListItems(' 'void ClickColumnHeader(' 'int NumericValue(' 'string SetNumeric(' 'void ToggleTreeNode(' 'void OpenDropDown(' 'AutomationElement? FindCalendar(' 'void ForceCloseDialog(' 'Window GetAppWindow(' 'void SelectTab(AutomationElement tab, int index)' 'class Vk'; do grep -qF "$m" "$D" || ok_all=0; done; echo $ok_all)"
ok "UiDialogs: SendMessage goes through SendMessageTimeout (5 s), no raw SendMessage import" "$(grep -q 'SendMessageTimeout' "$D" && ! grep -q 'static extern IntPtr SendMessage(IntPtr' "$D" && grep -q '5000' "$D" && echo 1 || echo 0)"
ok "UiDialogs: SelectTab for windowed tabs uses TCM_GETCURSEL + arrow keys (UIA TabItem is unreliable), WPF uses UIA" "$(grep -q 'TCM_GETCURSEL' "$D" && grep -q 'params string\[\] tabNamesInOrder' "$D" && echo 1 || echo 0)"
ok "UiDialogs: PressDialogButton closes the dialog by force when it fails" "$(awk '/public static string PressDialogButton/{f=1} f&&/ForceCloseDialog\(dialog\)/{ok=1} /public static string MessageBoxText/{f=0} END{exit !ok}' "$D" && echo 1 || echo 0)"
ok "UiTestBase: the main window is chosen by UiDialogs.GetAppWindow (not the input indicator overlay)" "$(grep -q 'UiDialogs.GetAppWindow(App, Automation' "$T/WpfUi/WpfUi.UITests/UiTestBase.cs" && grep -q 'UAC_InputIndicatorOverlayWnd' "$D" && echo 1 || echo 0)"

# 目視確認 (プレビュー): UI テストは裏で実行し、見たいときだけ、画面を、ユーザーのデスクトップに出す
B="$T/WpfUi/WpfUi.UITests/UiTestBase.cs"; PV="$T/WpfUi/WpfUi.UITests/PreviewUiTests.cs"
ok "UiTestBase: HoldForViewing (UITEST_HOLD_SEC, ends early when the app exits) and Snap" "$(grep -q 'UITEST_HOLD_SEC' "$B" && grep -q 'void HoldForViewing(' "$B" && grep -q 'App.HasExited' "$B" && grep -q 'void Snap(string name, Window? window = null)' "$B" && echo 1 || echo 0)"
ok "UiTestBase: Step(name, action) (v2.126.4): logs 'step:' to the trace, on failure logs 'step FAILED', saves a screenshot named after the step, and throws AssertFailedException with the step name first" "$(grep -q 'protected void Step(string name, Action action)' "$B" && grep -q 'UiTrace.Write(\$"step: {name}")' "$B" && grep -q 'step FAILED: {name}' "$B" && grep -q -- '-step-{name}' "$B" && grep -q 'throw new AssertFailedException(\$"ステップ「{name}」で失敗' "$B" && echo 1 || echo 0)"
ok "PreviewUiTests.cs generated: [TestCategory(\"Preview\")], calls HoldForViewing, no assertions" "$([ -f "$PV" ] && grep -q 'TestCategory("Preview")' "$PV" && grep -q 'HoldForViewing(' "$PV" && ! grep -q 'Assert\.' "$PV" && grep -q -- '--preview' "$PV" && echo 1 || echo 0)"
ok "no unescaped < > inside the generated XML doc comments of UiTestBase (CS1570)" "$(! grep -E '^\s*///.*<[a-z]+>-' "$B" && echo 1 || echo 0)"
ok "UiTestBase: present mode (UITEST_PRESENT) highlights the element before it is used (Find / OpenModal), does nothing otherwise" "$(grep -q 'UITEST_PRESENT' "$B" && grep -q 'void Highlight(AutomationElement element)' "$B" && grep -q 'DrawHighlight(' "$B" && grep -q 'Highlight(element);' "$B" && grep -q 'Highlight(opener);' "$B" && echo 1 || echo 0)"
rm -f "$PV"
python3 -I "$UI" "$T/WpfUi" --refresh-support-files >/dev/null 2>&1
ok "refresh-support-files: a missing PreviewUiTests.cs is added, an existing one is kept" "$([ -f "$PV" ] && echo '// mine' > "$PV" && python3 -I "$UI" "$T/WpfUi" --refresh-support-files >/dev/null 2>&1 && [ "$(cat "$PV")" = '// mine' ] && echo 1 || echo 0)"

ok "UiTestBase: Find retries for 5 s (no false Red right after launch); StopApp is null-safe (Automation? / App?); Snap can take a dialog window" "$(grep -q 'while (sw.ElapsedMilliseconds < 5000)' "$B" && grep -q 'Automation?.Dispose()' "$B" && grep -q 'App?.Dispose()' "$B" && grep -q '5 秒探しても' "$B" && echo 1 || echo 0)"
ok "UiDialogs is a partial class (project-specific helpers go in a separate file; --refresh-support-files overwrites UiDialogs.cs)" "$(grep -q 'internal static partial class UiDialogs' "$T/WpfUi/WpfUi.UITests/UiDialogs.cs" && echo 1 || echo 0)"

ok "UiTestBase (v2.69.0): Find(root, id) finds parts inside a dialog / sub-window with the same retry, trace and highlight; Find(id) is the main-window case of it" "$(grep -q 'AutomationElement Find(string automationId) => FindIn(MainWindow, automationId)' "$B" && grep -q 'AutomationElement Find(AutomationElement root, string automationId) => FindIn(root, automationId)' "$B" && grep -q 'private AutomationElement FindIn(AutomationElement root, string automationId)' "$B" && grep -q 'root.FindFirstDescendant(cf => cf.ByAutomationId(automationId))' "$B" && grep -q 'while (sw.ElapsedMilliseconds < 5000)' "$B" && echo 1 || echo 0)"

ok "UiTestBase (v2.70.0): ModelMode = UITEST_MODEL > uitest.settings model= > fake; StartApp sets APP_MODEL before launching the app and traces the model; AppLocator.SolutionDir; uitest.settings has model=fake" "$(a="$(grep -n -F 'SetEnvironmentVariable("APP_MODEL"' "$B" | head -1 | cut -d: -f1)"; b="$(grep -n -F 'Application.Launch(exe)' "$B" | head -1 | cut -d: -f1)"; grep -q -F 'protected string ModelMode' "$B" && grep -q -F 'GetEnvironmentVariable("UITEST_MODEL")' "$B" && grep -q -F 'StartsWith("model="' "$B" && grep -q -F 'SetEnvironmentVariable("APP_MODEL", ModelMode)' "$B" && grep -q -F 'model: {ModelMode}' "$B" && grep -q 'public static string SolutionDir()' "$T/WpfUi/WpfUi.UITests/AppLocator.cs" && grep -qE $'^model=fake\r?$' "$T/WpfUi/WpfUi.UITests/uitest.settings" && [ -n "$a" ] && [ -n "$b" ] && [ "$a" -lt "$b" ] && echo 1 || echo 0)"

ok "red highlight (v2.72.0): UiDialogs.OnTarget hook; every UiDialogs operation on an element (Click / SelectComboItem / SelectListItem / SetSlider / SelectTab x2 / SetNumeric / PressDialogButton / PickFile) calls Target(...); StartApp sets OnTarget = Highlight and StopApp clears it; Highlight skips a repeat of the same rectangle within 0.8 s" "$(D="$T/WpfUi/WpfUi.UITests/UiDialogs.cs"; n=$(grep -c -F ' Target(' "$D"); grep -q -F 'public static Action<AutomationElement>? OnTarget { get; set; }' "$D" && grep -q -F 'internal static void Target(AutomationElement? element)' "$D" && [ "$n" -ge 9 ] && grep -q -F 'UiDialogs.OnTarget = Highlight;' "$B" && grep -q -F 'UiDialogs.OnTarget = null;' "$B" && grep -q -F 'rect == _lastHighlightRect' "$B" && grep -q -F 'TotalMilliseconds < 800' "$B" && awk '/public static string PressDialogButton/{f=1} f&&/Target\(dialog.FindFirstDescendant/{ok=1} /public static string AnswerMessageBox/{f=0} END{exit ok?0:1}' "$D" && awk '/public static string PickFile/{f=1} f&&/Target\(edit\)/{ok=1} END{exit ok?0:1}' "$D" && echo 1 || echo 0)"

ok "UiTestBase (v2.73.0): StopApp sends CloseMainWindow itself (FlaUI's App.Close() waits ~5 s on its own, which a separate-desktop WPF always used up), waits ExitWaitMs (virtual, 1500 ms), then kills; the exit is traced (exit: closed / exit: killed after)" "$(grep -q -F 'protected virtual int ExitWaitMs => 1500;' "$B" && grep -q -F 'WaitExit(ExitWaitMs)' "$B" && ! grep -q -F 'WaitExit(5000)' "$B" && grep -q -F 'exit: closed (' "$B" && grep -q -F 'exit: killed after' "$B" && grep -q -F 'App.Kill();' "$B" && grep -q -F 'Process.GetProcessById(App.ProcessId).CloseMainWindow()' "$B" && ! grep -q -F 'App.Close();' "$B" && echo 1 || echo 0)"

ok "red highlight (v2.74.2): the frame is drawn with blocking: true (shown, removed, then the action starts; with false the opener's frame stayed over the dialog it opened - DG8), the repeat check uses the time the frame was removed, OpenModal has no extra sleep after Highlight(opener)" "$(grep -q -F 'element.DrawHighlight(true, System.Drawing.Color.Red' "$B" && ! grep -q -F 'DrawHighlight(false' "$B" && a="$(grep -n -F 'DrawHighlight(true' "$B" | head -1 | cut -d: -f1)" && b="$(grep -n -F '_lastHighlightAt = DateTime.UtcNow;' "$B" | head -1 | cut -d: -f1)" && [ -n "$a" ] && [ -n "$b" ] && [ "$a" -lt "$b" ] && awk '/protected Window OpenModal/{f=1} f&&/Highlight\(opener\);/{h=1; next} f&&h&&/Thread.Sleep\(SlowMoMs\)/{bad=1} f&&/UiDialogs.Click\(opener\)/{exit} END{exit (h&&!bad)?0:1}' "$B" && echo 1 || echo 0)"
SD="$T/WpfUi/WpfUi.UITests/UiDialogs.cs"; SM="$T/WpfUi/WpfUi.UITests/MainWindowUiTests.cs"
ok "UiDialogs.SetText (v2.75.0): tries LegacyIAccessible.SetValue first (a separate desktop spends ~2 s in ValuePattern.SetValue), checks the value by reading it back, then falls back to ValuePattern.SetValue" "$(sa="$(grep -n -F 'LegacyIAccessible.Pattern.SetValue(text)' "$SD" | head -1 | cut -d: -f1)"; sb="$(grep -n -F 'Value.Pattern.SetValue(text)' "$SD" | head -1 | cut -d: -f1)"; grep -q -F 'public static string SetText(AutomationElement element, string text)' "$SD" && [ -n "$sa" ] && [ -n "$sb" ] && [ "$sa" -lt "$sb" ] && grep -q -F 'if (ReadText(element) == text) return "LegacyIAccessible.SetValue";' "$SD" && grep -q -F 'private static string? ReadText(AutomationElement element)' "$SD" && echo 1 || echo 0)"
ok "UiDialogs.SetText (v2.75.0): highlights the target (Target) before it acts (--present)" "$(awk '/public static string SetText/{f=1} f&&/Target\(element\);/{ok=1} /private static string\? ReadText/{exit} END{exit ok?0:1}' "$SD" && echo 1 || echo 0)"
ok "UiDialogs.SetText (v2.75.0): the sample tests (WPF, WinForms, MFC) use SetText / Click instead of .Text = / .Invoke()" "$(n=0; for f in "$T"/*/*.UITests/MainWindowUiTests.cs; do grep -q -F 'Greeting_NameEntered_ShowsGreeting' "$f" || continue; n=$((n+1)); grep -q -F 'UiDialogs.SetText(name, ' "$f" || exit 1; grep -q -F 'name.Text = ' "$f" && exit 1; grep -q -F '.AsButton().Invoke()' "$f" && exit 1; grep -q -F 'UiDialogs.Click(' "$f" || exit 1; done; [ "$n" -ge 1 ] && echo 1 || echo 0)"

ok "UiDialogs.Click (v2.76.0): a WPF button tries LegacyIAccessible.DoDefaultAction (on another thread, 1 s wait) before UIA Invoke, which costs ~2 s in a separate desktop" "$(sa="$(grep -n -F 'legacy.DoDefaultAction()' "$SD" | head -1 | cut -d: -f1)"; sb="$(grep -n -F 'var invoke = element.Patterns.Invoke.PatternOrDefault' "$SD" | head -1 | cut -d: -f1)"; [ -n "$sa" ] && [ -n "$sb" ] && [ "$sa" -lt "$sb" ] && grep -q -F 'Framework(element) == "WPF" && element.Patterns.LegacyIAccessible.IsSupported' "$SD" && grep -q -F 'Task.Run(() => legacy.DoDefaultAction())' "$SD" && echo 1 || echo 0)"
ok "UiDialogs.CloseWindow (v2.77.0): closes a window with WM_CLOSE (PostMessage), falling back to Window.Close(), because FlaUI Window.Close() takes ~4 s" "$(grep -q -F 'public static string CloseWindow(AutomationElement window)' "$SD" && awk '/public static string CloseWindow/{f=1} f&&/PostMessage\(hwnd, WM_CLOSE/{a=1} f&&/window.AsWindow\(\).Close\(\)/{b=1} /public static void ForceCloseDialog/{exit} END{exit (a&&b)?0:1}' "$SD" && echo 1 || echo 0)"
# ---- attach モード (v2.106.0): デバッグ中のアプリに、アタッチして、きっかけの操作を撃つ ----
nbase=0
for f in "$T"/*/*.UITests/UiTestBase.cs; do
    [ -f "$f" ] || continue
    nbase=$((nbase+1)); k="$(basename "$(dirname "$(dirname "$f")")")"
    ok "attach ($k): UiTestBase reads UITEST_ATTACH_PROCESS and attaches with Application.Attach (instead of Launch)" "$(grep -q 'UITEST_ATTACH_PROCESS' "$f" && grep -q 'Application.Attach(' "$f" && grep -q 'Application.Launch(' "$f" && echo 1 || echo 0)"
    ok "attach ($k): the process must be an exe under the solution folder; none -> fail, two or more -> fail (PIDs listed); searched again for up to 15 s" "$(grep -q 'AppLocator.SolutionDir()' "$f" && grep -q 'StartsWith(' "$f" && grep -q 'ソリューションの下に見つからない' "$f" && grep -q '2 つ以上' "$f" && grep -q '15' "$f" && echo 1 || echo 0)"
    ok "attach ($k): UiTrace lines ATTACHED: <name> (pid N) and TRIGGERED: are written (uitest_once.sh reads them)" "$(grep -q 'UiTrace.Write(\$"ATTACHED: ' "$f" && grep -q 'UiTrace.Write("TRIGGERED:' "$f" && echo 1 || echo 0)"
    ok "attach ($k): Trigger(Action fire) runs fire on another task, waits at most 3 s, and may be called once" "$(b="$(awk '/protected void Trigger\(Action fire\)/{g=1} g{print} g&&/^    }/{exit}' "$f")"; echo "$b" | grep -q 'Task.Run' && echo "$b" | grep -q '7000' && echo "$b" | grep -q '_triggered' && echo 1 || echo 0)"
    ok "attach ($k): Trigger rethrows the inner exception of fire with its stack trace (ExceptionDispatchInfo), not 'throw e.InnerException'" "$(grep -q 'ExceptionDispatchInfo.Capture(' "$f" && ! grep -q 'throw e.InnerException' "$f" && echo 1 || echo 0)"
    ok "attach ($k): no raw <プロセス名> in a /// XML comment (CS1570 when documentation files are generated)" "$(grep -E '^\s*///.*<プロセス名>' "$f" >/dev/null && echo 0 || echo 1)"
    ok "attach ($k): Trigger marks itself as triggered only AFTER the wait (the lambda runs Find inside fire: it must not trip the guard), and waits longer than Find's 5 s retry (7 s), so a typo in an AutomationId fails instead of passing as 'stopped'" "$(b="$(awk '/protected void Trigger\(Action fire\)/{g=1} g{print} g&&/^    }/{exit}' "$f")"; w=$(echo "$b" | grep -n 'task.Wait' | head -1 | cut -d: -f1); a=$(echo "$b" | grep -n '_triggered = true' | head -1 | cut -d: -f1); [ -n "$w" ] && [ -n "$a" ] && [ "$a" -gt "$w" ] && echo "$b" | grep -q 'finally' && echo 1 || echo 0)"
    ok "attach ($k): after Trigger (attach mode) Find / FindIn fail at once with a clear message (the stopped app does not answer UIA)" "$(b="$(awk '/private AutomationElement FindIn\(/{g=1} g{print} g&&/^    }/{exit}' "$f")"; echo "$b" | grep -q '_triggered' && echo "$b" | grep -q 'きっかけ' && echo 1 || echo 0)"
    ok "attach ($k): StopApp in attach mode only traces: no close, no kill, no screenshot, no Dispose" "$(b="$(awk '/public void StopApp/{f=1} f&&/if \(Attaching\)/{g=1} g{print} g&&/return;/{exit}' "$f")"; [ -n "$b" ] && ! echo "$b" | grep -qE 'Kill|CloseMainWindow|Screenshots|Dispose' && echo 1 || echo 0)"
done
ok "attach: UiTestBase was checked for every kind that the tests generated (WPF / WinForms / MFC: at least 3)" "$([ "$nbase" -ge 3 ] && echo 1 || echo 0)"
echo "PASS=$PASS FAIL=$FAIL"
[ "$FAIL" = 0 ]
