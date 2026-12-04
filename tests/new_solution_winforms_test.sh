#!/usr/bin/env bash
# new_solution_winforms_test.sh - new_solution.py の WinForms (--type winforms) を、疑似フォルダで検証する。
# Windows も .NET も不要 (コンパイルは、実機で確認する)。
# Usage: tests/new_solution_winforms_test.sh      (最後に PASS/FAIL の件数。失敗があれば rc=1)
export LC_ALL=C
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NS="$ROOT/skills/new-solution/scripts/new_solution.py"
T="${TMPDIR:-/tmp}/nswf_$$"
rm -rf "$T"; mkdir -p "$T"
trap 'rm -rf "$T"' EXIT
pass=0; fail=0
ok() { if [ "$2" = 1 ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $1"; fi; }
mk() { mkdir -p "$T/$1"; echo "$T/$1"; }
wellformed() { python3 -c "import xml.etree.ElementTree as ET,sys; ET.parse(sys.argv[1])" "$1" 2>/dev/null; }
bom_crlf() { [ "$(head -c3 "$1" | xxd -p)" = efbbbf ] && [ "$(grep -vc $'\r$' "$1")" = 0 ]; }
cs() { tr -d '\r' < "$1" | sed '1s/^\xef\xbb\xbf//'; }

# ---------------------------------------------------------------- 層 + テスト
D="$(mk WfApp)"
python3 "$NS" "$D" --type winforms --layers data,logic --tests mstest >"$T/wf_out.txt"; rc=$?
ok "full: rc=0" $([ $rc = 0 ] && echo 1 || echo 0)
ok "full (R18): the output ends with the NEXT line: go to the baseline without asking about the watcher or MSBUILD_COMMON_DIR" "$([ "$(tail -1 "$T/wf_out.txt" | grep -c '^次: ベースラインの確認へ、質問せずに進む。.*MSBUILD_COMMON_DIR')" = 1 ] && echo 1 || echo 0)"
DD="$(mk WfDry)"
python3 "$NS" "$DD" --type winforms --layers data,logic --tests mstest --dry-run >"$T/wf_dry.txt" 2>&1
ok "full (R18): the dry-run does not print the NEXT line" "$([ "$(grep -c '^次: ベースラインの確認へ' "$T/wf_dry.txt")" = 0 ] && echo 1 || echo 0)"
ok "full: app + 2 layers + 2 test projects (the app is not tested)" "$(for p in WfApp DataLayer LogicLayer DataLayer.Tests LogicLayer.Tests; do [ -f "$D/$p/$p.csproj" ] || exit 1; done; [ ! -d "$D/WfApp.Tests" ] && echo 1 || echo 0)"
ok "full: slnx has 5 projects, the app is the default startup" "$([ "$(grep -c '<Project Path=' "$D/WfApp.slnx")" = 5 ] && grep -q 'WfApp/WfApp.csproj" Id="[0-9a-f-]*" DefaultStartup="true"' "$D/WfApp.slnx" && echo 1 || echo 0)"
ok "full: app is WinExe + UseWindowsForms + net10.0-windows, no UseWPF; layers are plain net10.0" "$(c="$D/WfApp/WfApp.csproj"; grep -q '<OutputType>WinExe' "$c" && grep -q '<UseWindowsForms>true' "$c" && grep -q 'net10.0-windows' "$c" && ! grep -q 'UseWPF' "$c" && ! grep -q 'UseWindowsForms\|windows\|UseWPF' "$D/LogicLayer/LogicLayer.csproj" "$D/DataLayer/DataLayer.csproj" && echo 1 || echo 0)"
ok "full: the app references both layers; Logic -> Data" "$(grep -q 'LogicLayer.csproj' "$D/WfApp/WfApp.csproj" && grep -q 'DataLayer.csproj' "$D/WfApp/WfApp.csproj" && grep -q 'DataLayer.csproj' "$D/LogicLayer/LogicLayer.csproj" && echo 1 || echo 0)"
ok "full: IMainScreenModel / MainScreenModel / MainMessages are in the Logic layer (ScreenModels/, namespace WfApp.Logic), not in the app" "$(for f in IMainScreenModel MainScreenModel MainMessages; do grep -q 'namespace WfApp.Logic;' "$D/LogicLayer/ScreenModels/$f.cs" || exit 1; done; [ ! -d "$D/WfApp/ScreenModels" ] && [ ! -d "$D/WfApp/Presenters" ] && echo 1 || echo 0)"
ok "full: the Logic layer does not use WinForms types (comments aside)" "$(! cat "$D/LogicLayer/ScreenModels/IMainScreenModel.cs" "$D/LogicLayer/ScreenModels/MainScreenModel.cs" "$D/LogicLayer/ScreenModels/MainMessages.cs" | grep -v '^ *///' | grep -q 'Windows.Forms\|System.Drawing\|MessageBox\|Control\b' && echo 1 || echo 0)"
ok "full: MainScreenModelTests (9 tests) is in LogicLayer.Tests; it calls the screen model directly (no fake view)" "$(grep -c '\[TestMethod\]' "$D/LogicLayer.Tests/MainScreenModelTests.cs" | grep -q 9 && grep -q 'new MainScreenModel()' "$D/LogicLayer.Tests/MainScreenModelTests.cs" && ! grep -q 'IMainView\|FakeMainView' "$D/LogicLayer.Tests/MainScreenModelTests.cs" && grep -q 'namespace WfApp.Logic.Tests;' "$D/LogicLayer.Tests/MainScreenModelTests.cs" && echo 1 || echo 0)"
ok "full: the screen model uses the standard ValidationResult (MemberNames), Validate() / IsValid, and keeps its text in MainMessages" "$(m="$D/LogicLayer/ScreenModels/MainScreenModel.cs"; grep -q 'System.ComponentModel.DataAnnotations' "$m" && grep -q 'IReadOnlyList<ValidationResult> Validate()' "$m" && grep -q 'public bool IsValid' "$m" && grep -q 'MainMessages.NameTooLong' "$m" && ! grep -q '"名前は\|"こんにちは' "$m" && grep -q 'internal static class MainMessages' "$D/LogicLayer/ScreenModels/MainMessages.cs" && echo 1 || echo 0)"
ok "full: RepositoryException (user-facing message) is in the Data layer, with tests in DataLayer.Tests" "$(grep -q 'namespace WfApp.Data;' "$D/DataLayer/RepositoryException.cs" && grep -q 'class RepositoryException : Exception' "$D/DataLayer/RepositoryException.cs" && [ "$(grep -c '\[TestMethod\]' "$D/DataLayer.Tests/RepositoryExceptionTests.cs")" = 2 ] && echo 1 || echo 0)"
ok "full: Program.cs is the composition root (creates the screen model and the form, binds them, Application.Run), STAThread, usings sorted" "$(f="$D/WfApp/Program.cs"; grep -q '\[STAThread\]' "$f" && grep -q 'ApplicationConfiguration.Initialize' "$f" && grep -q 'new MainScreenModel()' "$f" && grep -q 'form.Bind(model)' "$f" && grep -q 'Application.Run(form)' "$f" && [ "$(cs "$f" | grep '^using' | tr '\n' ' ')" = "using WfApp.Forms; using WfApp.Logic; " ] && echo 1 || echo 0)"
ok "full (PR C): Program.cs applies the scenario (APP_FAKE_SCREENS via DebugScenarios) to the real screen model, and stops on an unknown screen" "$(f="$D/WfApp/Program.cs"; grep -q 'DebugScenarios.ReadScenarios()' "$f" && grep -q 'ThrowIfUnknown(scenarios, "Main")' "$f" && grep -q 'new MainScreenModel()' "$f" && grep -q 'ApplyMainScenario(scenarios, model)' "$f" && echo 1 || echo 0)"
ok "full (PR C): DebugScenarios.cs is compiled only in Debug (the whole file is inside #if DEBUG ... #endif)" "$(f="$D/WfApp/DebugScenarios.cs"; [ "$(sed '1s/^\xef\xbb\xbf//' "$f" | grep -v '^[[:space:]]*$' | head -1 | tr -d '\r')" = '#if DEBUG' ] && [ "$(grep -v '^[[:space:]]*$' "$f" | tail -1 | tr -d '\r')" = '#endif' ] && [ "$(sed '1s/^\xef\xbb\xbf//' "$f" | grep -c '^#if')" = 1 ] && grep -q 'GetEnvironmentVariable("APP_FAKE_SCREENS")' "$f" && echo 1 || echo 0)"
ok "full (PR C): Program.cs calls DebugScenarios only inside #if DEBUG (the screen model is created outside it)" "$(f="$D/WfApp/Program.cs"; m=$(grep -n 'new MainScreenModel()' "$f" | head -1 | cut -d: -f1); a=$(grep -n '^#if DEBUG' "$f" | head -1 | cut -d: -f1); r=$(grep -n 'DebugScenarios.ReadScenarios()' "$f" | head -1 | cut -d: -f1); p=$(grep -n 'ApplyMainScenario(scenarios, model)' "$f" | head -1 | cut -d: -f1); e=$(grep -n '^#endif' "$f" | head -1 | cut -d: -f1); [ -n "$m" ] && [ -n "$a" ] && [ -n "$e" ] && [ "$m" -lt "$a" ] && [ "$a" -lt "$r" ] && [ "$p" -lt "$e" ] && echo 1 || echo 0)"
ok "full (PR C): DebugScenarios.ApplyMainScenario has the scenarios (NameEntered / InvalidName) and rejects an unknown one; no Fake class is generated" "$(f="$D/WfApp/DebugScenarios.cs"; grep -q 'IMainScreenModel model' "$f" && grep -q 'NameEntered' "$f" && grep -q 'InvalidName' "$f" && grep -q 'InvalidOperationException' "$f" && [ ! -e "$D/WfApp/Fakes" ] && echo 1 || echo 0)"
ok "full: MainForm only shows the screen model and calls its operations (Bind), with a parameterless constructor for the designer" "$(f="$D/WfApp/Forms/MainForm.cs"; grep -q 'partial class MainForm : Form' "$f" && ! grep -q 'MainForm : Form,' "$f" && grep -q 'public void Bind(IMainScreenModel model)' "$f" && grep -q 'public MainForm()' "$f" && grep -q '_model.Clear\|_model?.Clear' "$f" && ! grep -q 'IMainView\|Presenter' "$f" && echo 1 || echo 0)"
ok "full: Designer: controls are named (NameTextBox / GreetingLabel / ClearButton) and Name matches the field" "$(f="$D/WfApp/Forms/MainForm.Designer.cs"; for n in MainTable NameTextBox GreetingLabel ClearButton; do grep -q "private [A-Za-z]* $n;" "$f" && grep -q "$n.Name = \"$n\";" "$f" || exit 1; done; echo 1)"
ok "full: the Form is recognized by the VS designer: SubType Form in the csproj, and an explicit using System.Windows.Forms (VS did not recognize MainForm.cs without them)" "$(grep -q '<Compile Update="Forms\\MainForm.cs">' "$D/WfApp/WfApp.csproj" && grep -q '<SubType>Form</SubType>' "$D/WfApp/WfApp.csproj" && [ "$(cs "$D/WfApp/Forms/MainForm.cs" | grep '^using' | tr '\n' ' ')" = "using System.Windows.Forms; using WfApp.Logic; " ] && wellformed "$D/WfApp/WfApp.csproj" && echo 1 || echo 0)"
ok "full: MainForm exposes no public property (nothing for the designer to serialize: WFO1000 cannot occur)" "$(! grep -q 'public string\|public bool\|public int\|DesignerSerializationVisibility' "$D/WfApp/Forms/MainForm.cs" && echo 1 || echo 0)"
ok "full: Designer: every event handler (+=) exists in MainForm.cs" "$(h="$(grep -o '+= [A-Za-z_]*;' "$D/WfApp/Forms/MainForm.Designer.cs" | sed 's/+= //;s/;//')"; [ -n "$h" ] && for x in $h; do grep -q "void $x(" "$D/WfApp/Forms/MainForm.cs" || exit 1; done; echo 1)"
# v2.118.0: MainForm を DataBindings にそろえる (手引き 3.3)。誤りの文章 (ErrorText) を、画面モデルと Form に足す
ok "full (v2.118.0): IMainScreenModel declares ErrorText (the error messages as one text), and MainScreenModel raises it on Name" "$(i="$D/LogicLayer/ScreenModels/IMainScreenModel.cs"; m="$D/LogicLayer/ScreenModels/MainScreenModel.cs"; grep -q 'string ErrorText { get; }' "$i" && grep -q 'public string ErrorText' "$m" && grep -q 'OnPropertyChanged(nameof(ErrorText))' "$m" && echo 1 || echo 0)"
ok "full (v2.118.0): MainScreenModelTests covers ErrorText (empty when valid, the message when too long, and the notification)" "$(f="$D/LogicLayer.Tests/MainScreenModelTests.cs"; grep -q 'ErrorText_NameTooLong' "$f" && grep -q 'ErrorText_NameWithinLimit' "$f" && grep -q '"ErrorText"' "$f" && echo 1 || echo 0)"
ok "full (v2.118.0): MainForm binds the controls with DataBindings (one line each), without Render() or a TextChanged handler" "$(f="$D/WfApp/Forms/MainForm.cs"; [ "$(grep -c 'DataBindings.Add' "$f")" = 4 ] && grep -q 'nameof(IMainScreenModel.Name)' "$f" && grep -q 'DataSourceUpdateMode.OnPropertyChanged' "$f" && grep -q 'nameof(IMainScreenModel.ErrorText)' "$f" && grep -q 'nameof(IMainScreenModel.CanClear)' "$f" && ! grep -q 'Render()\|TextChanged\|PropertyChanged +=' "$f" && echo 1 || echo 0)"
ok "full (v2.118.0): Designer has NameErrorLabel (Name = field, no TextChanged handler on NameTextBox, the error text is red)" "$(f="$D/WfApp/Forms/MainForm.Designer.cs"; grep -q 'private Label NameErrorLabel;' "$f" && grep -q 'NameErrorLabel.Name = "NameErrorLabel";' "$f" && grep -q 'NameErrorLabel.ForeColor' "$f" && ! grep -q 'TextChanged' "$f" && echo 1 || echo 0)"
ok "full: Designer: InitializeComponent is called by the constructor; Dispose is overridden" "$(grep -q 'InitializeComponent();' "$D/WfApp/Forms/MainForm.cs" && grep -q 'protected override void Dispose' "$D/WfApp/Forms/MainForm.Designer.cs" && echo 1 || echo 0)"
ok "full: .cs / .csproj are BOM + CRLF" "$(for f in WfApp/WfApp.csproj WfApp/Program.cs WfApp/Forms/MainForm.cs WfApp/Forms/MainForm.Designer.cs LogicLayer/ScreenModels/MainScreenModel.cs LogicLayer/ScreenModels/MainMessages.cs LogicLayer.Tests/MainScreenModelTests.cs DataLayer/RepositoryException.cs; do bom_crlf "$D/$f" || exit 1; done; echo 1)"
ok "full: csproj are well-formed XML" "$(for f in WfApp/WfApp.csproj LogicLayer/LogicLayer.csproj LogicLayer.Tests/LogicLayer.Tests.csproj; do wellformed "$D/$f" || exit 1; done; echo 1)"
ok "full: CLAUDE.md records main / layers / tests, mentions the screen model, Name and the Designer" "$(c="$D/CLAUDE.md"; grep -qx -- '- メイン: WfApp (WinForms (ScreenModel))' "$c" && grep -qx -- '- 層: data,logic' "$c" && grep -qx -- '- テスト: あり (MSTest)' "$c" && grep -q 'IMainScreenModel\|画面モデル' "$c" && grep -q 'Designer.cs' "$c" && grep -q 'AutomationId' "$c" && ! grep -q 'wpf-check\|XAML を編集' "$c" && echo 1 || echo 0)"

# ---------------------------------------------------------------- ロジック層なし (画面モデルは、アプリの中)
D="$(mk NoLogic)"
python3 "$NS" "$D" --type winforms --layers data --tests mstest >/dev/null
ok "no logic layer: the screen model lives in the app (ScreenModels/), namespace NoLogic.ScreenModels" "$(grep -q 'namespace NoLogic.ScreenModels;' "$D/NoLogic/ScreenModels/MainScreenModel.cs" && grep -q 'namespace NoLogic.ScreenModels;' "$D/NoLogic/ScreenModels/IMainScreenModel.cs" && grep -q 'using NoLogic.ScreenModels;' "$D/NoLogic/Forms/MainForm.cs" && echo 1 || echo 0)"
ok "no logic layer: CLAUDE.md says so" "$(grep -q 'ロジック層を作っていない' "$D/CLAUDE.md" && echo 1 || echo 0)"
ok "CLAUDE.md: /ui-design-review の案内 (v2.97.2)" "$(grep -q '/ui-design-review' "$D/CLAUDE.md" && echo 1 || echo 0)"
ok "no logic layer + mstest: NoLogic.Tests targets the app's ScreenModels (windows tfm, references the app, namespace NoLogic.ScreenModels.Tests), plus DataLayer.Tests" "$(c="$D/NoLogic.Tests/NoLogic.Tests.csproj"; grep -q 'net10.0-windows' "$c" && grep -qF 'NoLogic\NoLogic.csproj' "$c" && grep -q 'Microsoft.NET.Test.Sdk' "$c" && grep -q 'namespace NoLogic.ScreenModels.Tests;' "$D/NoLogic.Tests/MainScreenModelTests.cs" && [ "$(grep -c '\[TestMethod\]' "$D/NoLogic.Tests/MainScreenModelTests.cs")" = 9 ] && [ ! -f "$D/NoLogic.Tests/NoLogicInfoTests.cs" ] && [ -f "$D/DataLayer.Tests/DataLayer.Tests.csproj" ] && [ "$(grep -c '<Project Path=' "$D/NoLogic.slnx")" = 4 ] && echo 1 || echo 0)"
ok "no logic layer + mstest: CLAUDE.md says the tests target ScreenModels/" "$(grep -q 'NoLogic.Tests' "$D/CLAUDE.md" && grep -q 'ScreenModels/' "$D/CLAUDE.md" && echo 1 || echo 0)"
D="$(mk AppOnly)"
python3 "$NS" "$D" --type winforms --layers none --tests none >/dev/null
ok "layers none + tests none: the app alone" "$([ -f "$D/AppOnly/ScreenModels/MainScreenModel.cs" ] && [ "$(grep -c '<Project Path=' "$D/AppOnly.slnx")" = 1 ] && grep -qx -- '- 層: なし' "$D/CLAUDE.md" && echo 1 || echo 0)"
python3 "$NS" "$D" --tests mstest >/dev/null; rc=$?
ok "layers none: retrofit --tests mstest adds AppOnly.Tests for the app's ScreenModels" "$([ $rc = 0 ] && [ -f "$D/AppOnly.Tests/MainScreenModelTests.cs" ] && grep -q 'net10.0-windows' "$D/AppOnly.Tests/AppOnly.Tests.csproj" && grep -q 'namespace AppOnly.ScreenModels.Tests;' "$D/AppOnly.Tests/MainScreenModelTests.cs" && grep -q 'AppOnly.Tests/AppOnly.Tests.csproj' "$D/AppOnly.slnx" && grep -qx -- '- テスト: あり (MSTest)' "$D/CLAUDE.md" && echo 1 || echo 0)"
D="$(mk Solo)"
python3 "$NS" "$D" --type winforms --layers none --tests mstest >/dev/null; rc=$?
ok "layers none + mstest at creation: Solo + Solo.Tests (2 projects), tests target ScreenModels" "$([ $rc = 0 ] && [ "$(grep -c '<Project Path=' "$D/Solo.slnx")" = 2 ] && grep -q 'namespace Solo.ScreenModels.Tests;' "$D/Solo.Tests/MainScreenModelTests.cs" && echo 1 || echo 0)"
ok "layers none + mstest: the retrofit finds nothing more to add (rc=3 or 2, nothing written)" "$(python3 "$NS" "$D" --tests mstest >/dev/null 2>&1; [ $? != 0 ] && echo 1 || echo 0)"

# ---------------------------------------------------------------- 名前の指定、後付け
D="$(mk Named)"
python3 "$NS" "$D" --type winforms --layers data:OrderData,logic:OrderLogic --tests none --namespace Acme.Shop --tfm net10.0 >/dev/null
ok "custom names / namespace / tfm" "$(grep -q 'namespace Acme.Shop.Logic;' "$D/OrderLogic/ScreenModels/MainScreenModel.cs" && grep -q 'net10.0-windows' "$D/Named/Named.csproj" && grep -q 'using Acme.Shop.Logic;' "$D/Named/Program.cs" && echo 1 || echo 0)"
python3 "$NS" "$D" --tests mstest >/dev/null; rc=$?
ok "retrofit --tests mstest: LogicLayer's tests include MainScreenModelTests" "$([ $rc = 0 ] && [ -f "$D/OrderLogic.Tests/MainScreenModelTests.cs" ] && [ -f "$D/OrderData.Tests/OrderData.Tests.csproj" ] && [ ! -f "$D/OrderData.Tests/MainScreenModelTests.cs" ] && echo 1 || echo 0)"

# ---------------------------------------------------------------- 異常系
D="$(mk Bad1)"
python3 "$NS" "$D" --type winforms --layers viewmodel --tests none >/dev/null 2>&1; rc=$?
ok "viewmodel layer is rejected for winforms (rc=2)" "$([ $rc = 2 ] && echo 1 || echo 0)"
# ---------------------------------------------------------------- UI テスト (FlaUI)
D="$(mk WfUi)"
python3 "$NS" "$D" --type winforms --layers logic --tests mstest --ui-tests flaui >/dev/null; rc=$?
U="$D/WfUi.UITests"
ok "ui-tests: created together with the solution (rc=0), project registered in the slnx" "$([ $rc = 0 ] && [ -f "$U/WfUi.UITests.csproj" ] && grep -q 'WfUi.UITests/WfUi.UITests.csproj' "$D/WfUi.slnx" && echo 1 || echo 0)"
ok "ui-tests: net10.0-windows + FlaUI.UIA3 + MSTest, does not reference the app" "$(grep -q 'net10.0-windows' "$U/WfUi.UITests.csproj" && grep -q 'FlaUI.UIA3' "$U/WfUi.UITests.csproj" && grep -q 'MSTest.TestFramework' "$U/WfUi.UITests.csproj" && ! grep -q 'ProjectReference' "$U/WfUi.UITests.csproj" && echo 1 || echo 0)"
ok "ui-tests: the template targets the WinForms form (NameTextBox / GreetingLabel / ClearButton by AutomationId = Name)" "$(f="$U/MainWindowUiTests.cs"; grep -q 'Find("NameTextBox")' "$f" && grep -q 'Find("GreetingLabel")' "$f" && grep -q 'Find("ClearButton")' "$f" && ! grep -q 'GreetingText' "$f" && echo 1 || echo 0)"
ok "ui-tests: the controls named by the template exist in the generated Designer.cs" "$(for n in NameTextBox GreetingLabel ClearButton; do grep -q "$n.Name = \"$n\";" "$D/WfUi/Forms/MainForm.Designer.cs" || exit 1; done; echo 1)"
ok "ui-tests: the screenshot takes the larger of the UIA rectangle and GetWindowRect" "$(grep -q 'GetWindowRect' "$U/Screenshots.cs" && grep -q 'Math.Max(width' "$U/Screenshots.cs" && echo 1 || echo 0)"
ok "ui-tests: the test process is made DPI aware at load, with a fallback scale by the window's DPI (the screenshot was cut at 380x230 on a scaled display)" "$(f="$U/Screenshots.cs"; grep -q 'ModuleInitializer' "$f" && grep -q 'SetProcessDpiAwarenessContext(new IntPtr(-4))' "$f" && grep -q 'GetDpiForWindow' "$f" && grep -q 'IsProcessDPIAware' "$f" && echo 1 || echo 0)"
ok "ui-tests: CLAUDE.md has the UI test section and says WinForms uses Name" "$(grep -q '## UI テスト (FlaUI)' "$D/CLAUDE.md" && grep -q 'WinForms: コントロールの `Name`' "$D/CLAUDE.md" && echo 1 || echo 0)"
ok "ui-tests: the normal MSTest projects are not affected (LogicLayer.Tests exists, no WfUi.Tests)" "$([ -d "$D/LogicLayer.Tests" ] && [ ! -d "$D/WfUi.Tests" ] && echo 1 || echo 0)"
D="$(mk WfUiLate)"
python3 "$NS" "$D" --type winforms --layers none --tests none >/dev/null
python3 "$NS" "$D" --ui-tests flaui >/dev/null; rc=$?
ok "ui-tests: retrofit on an existing WinForms solution (no layers)" "$([ $rc = 0 ] && [ -f "$D/WfUiLate.UITests/MainWindowUiTests.cs" ] && grep -q 'GreetingLabel' "$D/WfUiLate.UITests/MainWindowUiTests.cs" && echo 1 || echo 0)"
D="$(mk WfUiCustom)"
python3 "$NS" "$D" --type winforms --layers none --tests none >/dev/null
sed -i 's/GreetingLabel.Name = "GreetingLabel";/GreetingLabel.Name = "label1";/' "$D/WfUiCustom/Forms/MainForm.Designer.cs"
out="$(python3 "$NS" "$D" --ui-tests flaui)"
ok "ui-tests: a form that is not the standard one gets the generic template and a NOTE about Name" "$(! grep -q 'GreetingLabel' "$D/WfUiCustom.UITests/MainWindowUiTests.cs" && grep -q 'MainWindow_Opens_WithTitle' "$D/WfUiCustom.UITests/MainWindowUiTests.cs" && grep -q 'Name を付ける' <<<"$out" && echo 1 || echo 0)"
D="$(mk Bad2)"
python3 "$NS" "$D" --type winforms --layers none --tests none --ui-tests flaui >/dev/null 2>&1; rc=$?
ok "layers none + tests none + ui-tests: the app + UITests (2 projects)" "$([ $rc = 0 ] && [ "$(grep -c '<Project Path=' "$D/Bad2.slnx")" = 2 ] && echo 1 || echo 0)"

D="$(mk Spec)"; mkdir -p "$D/docs/specs"
printf '# s\n\n## 構成案\n- メインの種類: winforms\n- 層: logic\n- テスト: mstest\n' > "$D/docs/specs/f.md"
python3 "$NS" "$D" --spec "$D/docs/specs/f.md" >/dev/null; rc=$?
ok "--spec: winforms is accepted from the 構成案" "$([ $rc = 0 ] && [ -f "$D/LogicLayer.Tests/MainScreenModelTests.cs" ] && echo 1 || echo 0)"

# csharp-test-first: WinForms の読み替え表 (v2.34.0)
CTF="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/skills/csharp-test-first/SKILL.md"
ok "csharp-test-first: has the WPF -> WinForms mapping table (Presenter / IView Fake / Form / Program.cs / winforms-check / winforms-csharp.md)" "$(grep -q '^| 本文の用語 (WPF) | WinForms での読み替え |' "$CTF" && grep -q 'IView` の \*\*Fake\*\*' "$CTF" && grep -q '`Program.cs` (`Form` と Presenter を作って結ぶ' "$CTF" && grep -q '| `wpf-check` | `winforms-check` |' "$CTF" && grep -q '`.claude/rules/winforms-csharp.md` (WinForms 固有' "$CTF" && echo 1 || echo 0)"
ok "csharp-test-first: WinForms has no ViewModel layer; fixing the Fake and call sites must not change assertions" "$(grep -q 'WinForms に、ViewModel 層は、ない' "$CTF" && grep -q '期待値とアサーションは、変えない' "$CTF" && echo 1 || echo 0)"

# csharp-test-first: 守る手順・ソリューションがないとき・$SLN_DIR (v2.36.0)
ok "csharp-test-first: lists the 5 steps not to skip (confirm the Red, snapshot, check + TEST_GUARD, winforms-check/wpf-check, test files first in the final report)" "$(grep -q '^## 飛ばさない 5 つ' "$CTF" && grep -q '「機能を追加して」「TDD で」では、省けない' "$CTF" && grep -q 'test_guard.py snapshot "$SLN_DIR"' "$CTF" && grep -q 'test_guard.py check "$SLN_DIR"' "$CTF" && grep -q '最後の報告の先頭に、テストファイルの一覧' "$CTF" && echo 1 || echo 0)"
ok "csharp-test-first: no solution -> stop and tell the user to run /new-solution; do not call it through the Skill tool; Web / MAUI are out of scope" "$(grep -q '^- \*\*ソリューションがないとき\*\*' "$CTF" && grep -q '`/new-solution` を、`Skill` ツールで呼ばない' "$CTF" && grep -q 'ASP.NET Core などの Web、MAUI、Linux / macOS 向けの .NET は、このスキルの対象外' "$CTF" && echo 1 || echo 0)"
SK="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/skills"
ok "skills: the solution folder variable is \$SLN_DIR everywhere (no bare \$SLN), and it is defined as a folder, not a .slnx path" "$(! grep -rIq '\$SLN\b' "$SK" --include=*.md --include=*.sh && grep -q 'それを含むフォルダ' "$SK/csharp-test-first/SKILL.md" && grep -q 'それを含むフォルダ' "$SK/build-test-loop/SKILL.md" && echo 1 || echo 0)"

# csharp-test-first: セットアップを references/setup.md に分離 (v2.37.0)
ok "csharp-test-first: a test dropped before the Red (or kept although the stub passes it) must be named in the Red report" "$(grep -q 'Red の前に外したとき (スタブで通ってしまう、など) は、外したテストの名前と理由を、ここに書く' "$CTF" && grep -q '真偽の対のテストは、片方が通ることがある' "$CTF" && echo 1 || echo 0)"
ok "csharp-test-first: an empty folder (no solution) still starts with this skill (description) and the rule tells that the 0-byte character-special entries are sandbox masks, not an environment fault; ask the type when unknown" "$(head -n 4 "$CTF" | grep -q 'ソリューションが、まだない (空の) フォルダで頼まれたときも、まず、このスキルを使う' && grep -q '0 バイトのキャラクタ特殊ファイルが見えても、書き込み禁止の目隠しで、プロジェクトのファイルではない' "$CTF" && grep -q '環境の不具合と判断しない' "$CTF" && grep -q '種類 (WPF / WinForms / C++) が分からないときは、ユーザーに聞く' "$CTF" && echo 1 || echo 0)"
CREF="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/skills/csharp-test-first/references/setup.md"
ok "csharp-test-first: setup moved to references/setup.md (add_project.py, --kind viewmodel, the baseline step) and the SKILL.md keeps only a short entry with the safety rules" "$([ -f "$CREF" ] && grep -q 'add_project.py' "$CREF" && grep -q -- '--kind viewmodel' "$CREF" && grep -q 'ベースライン' "$CREF" && grep -q '^## セットアップ (層やテストが、足りないとき)' "$CTF" && grep -q 'references/setup.md' "$CTF" && grep -q '自分で `.csproj` や `.sln` / `.slnx` を手書きしない' "$CTF" && ! grep -q 'add_project.py "$SLN_DIR" DataLayer' "$CTF" && echo 1 || echo 0)"
ok "csharp-test-first: SKILL.md stays small (<= 32000 bytes; was 33111 before the split, 30606 at v2.37.0, 31395 at v2.39.0)" "$([ "$(wc -c < "$CTF" | tr -d ' ')" -le 32000 ] && echo 1 || echo 0)"
CSF_T="${TMPDIR:-/tmp}/csf_$$"; bash "$(dirname "$CTF")/../../install/install.sh" --skills-only --skills-dir "$CSF_T" >/dev/null 2>&1
ok "install.sh --skills-only copies csharp-test-first/references/setup.md (identical to the repo)" "$([ -f "$CSF_T/csharp-test-first/references/setup.md" ] && cmp -s "$CSF_T/csharp-test-first/references/setup.md" "$CREF" && echo 1 || echo 0)"
rm -rf "$CSF_T" 2>/dev/null

echo "PASS: $pass / FAIL: $fail"
[ "$fail" = 0 ]
