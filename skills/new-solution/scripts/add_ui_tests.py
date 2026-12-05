#!/usr/bin/env python3
"""add_ui_tests.py - 既存のソリューション (WPF / WinForms / MFC などの C++) に、UI テストのプロジェクト <アプリ名>.UITests (MSTest + FlaUI) を足す。

Usage:
  python3 add_ui_tests.py <SLN_DIR> [--app 名前] [--namespace NS] [--tfm net10.0] [--flaui-version 5.0.0]
                          [--mstest-version V] [--testsdk-version V] [--dry-run]

  <SLN_DIR>   .sln / .slnx のあるフォルダ
  --app       UI テストの対象のアプリのプロジェクト名。省略時: .slnx の DefaultStartup、なければ、WPF / WinForms の exe、なければ、C++ の Application
  --namespace UI テストの名前空間の根 (既定: アプリ名 (. を除く))

作るもの (<アプリ名>.UITests/):
  <アプリ名>.UITests.csproj   MSTest + FlaUI.Core + FlaUI.UIA3 (net10.0-windows)
  UiTestBase.cs               テストごとに、アプリを起動し、終了する。失敗したときは、ウィンドウのスクリーンショットを残す
  AppLocator.cs               アプリの exe を探す (UITEST_* の環境変数。WPF / WinForms: bin\\<構成>\\<TFM>\\、C++: <プラットフォーム>\\<構成>\\)
  Screenshots.cs              PrintWindow によるウィンドウのスクリーンショット (別のデスクトップでも、撮れる)
  UiNative.cs                 デスクトップ名、前面表示、操作の記録 (ui-trace.txt)
  UiDialogs.cs                ダイアログ・メニュー・コンボ・スライダーなどの、操作の道具 (WinForms / WPF / MFC で、実機で確かめた方法を、FrameworkId で、自動で切り替える)
  uitest.settings             UI テストの既定 (desktop=visible: ユーザーのデスクトップ / separate: 別のデスクトップ、slowmo=N)。WPF は visible (WPF のメニューは、別のデスクトップで開かない)、それ以外は separate。ウォッチャーが読む
  PreviewUiTests.cs           目視確認 (プレビュー) 用のテスト。いまの画面を、ユーザーのデスクトップに出す (uitest_once.sh --filter "TestCategory=Preview" --preview)
  MainWindowUiTests.cs        ひな形のテスト (WPF / WinForms の標準の View なら、入力 → 挨拶 → クリア。それ以外は、ウィンドウが開くだけ)
.slnx / .sln にも登録する。ウォッチャーの trigger_uitest.flag (uitest_once.sh) で実行する。通常のテスト (trigger_test.flag) には含まれない。
"""
import argparse
import os
import re
import sys

# ひな形のシナリオの切り替えのファイル。v2.125.11 より前に作ったソリューションは ScreenModelSelector.*、v2.125.11〜16 は ScenarioSelector.*、v2.125.17 から DebugScenarios.*
SELECTOR_BASENAMES = ('DebugScenarios', 'ScenarioSelector', 'ScreenModelSelector')


def has_scenario_selector(folder, ext):
    return any(os.path.isfile(os.path.join(folder, n + ext)) for n in SELECTOR_BASENAMES)



HERE = os.path.dirname(os.path.abspath(__file__))
FLAUI_VER = '5.0.0'


def die(msg, rc=1):
    print(f'ERROR: {msg}', file=sys.stderr)
    sys.exit(rc)


def load_ap():
    d = os.path.join(HERE, '..', '..', 'csharp-test-first', 'scripts')
    if d not in sys.path:
        sys.path.insert(0, d)
    try:
        import add_project as AP
    except ImportError:
        die('csharp-test-first/scripts/add_project.py が見つからない (csharp-test-first Skill も、配布されている必要がある)')
    return AP


# ------------------------------------------------------------------ ひな形
CSPROJ = '''<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <TargetFramework>__TFM__</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <RootNamespace>__NS__.UITests</RootNamespace>
    <IsPackable>false</IsPackable>
    <IsTestProject>true</IsTestProject>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="__SDK__" />
    <PackageReference Include="MSTest.TestAdapter" Version="__MSTEST__" />
    <PackageReference Include="MSTest.TestFramework" Version="__MSTEST__" />
    <PackageReference Include="FlaUI.Core" Version="__FLAUI__" />
    <PackageReference Include="FlaUI.UIA3" Version="__FLAUI__" />
  </ItemGroup>

</Project>
'''

BASE_CS = '''using FlaUI.Core;
using FlaUI.Core.AutomationElements;
using FlaUI.UIA3;
using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace __NS__.UITests;

/// <summary>
/// UI テストの基底。テストごとに、アプリを起動し、終了する。失敗したときは、ウィンドウのスクリーンショットを残す
/// (環境変数 UITEST_SCREENSHOT_DIR。ウォッチャーの trigger_uitest.flag が、渡す)。
/// 操作は、UIA のパターン (Invoke / Value) を使う。マウスやキーボードの入力は、使わない
/// (別のデスクトップでも動き、ユーザーの作業と干渉しない)。要素は、AutomationId で探す。
///
/// 動いたことを、確かめるために:
///  - 操作の記録 (トレース) を、ui-trace.txt (スクリーンショットと同じフォルダ) に残す。
///  - 環境変数 UITEST_SLOWMO_MS (ウォッチャーの -UiTestSlowMoMs) が 0 より大きいと、要素を探すたびに、その時間だけ待つ。
///    ユーザーのデスクトップ (WATCH_UI_DESKTOP=default) で実行すると、操作の様子を、目で見られる。
///    終了の前にも、その 2 倍の時間だけ、最後の状態を見せる。
/// </summary>
public abstract class UiTestBase
{
    public TestContext TestContext { get; set; } = null!;

    protected Application App { get; private set; } = null!;
    protected UIA3Automation Automation { get; private set; } = null!;
    protected Window MainWindow { get; private set; } = null!;

    /// <summary>対象のアプリのプロジェクト名 (= exe の名前)。</summary>
    protected virtual string AppName => "__APP__";

    private static int SlowMoMs =>
        int.TryParse(Environment.GetEnvironmentVariable("UITEST_SLOWMO_MS"), out var ms) && ms > 0 ? ms : 0;

    /// <summary>環境変数 UITEST_HOLD_SEC (uitest_once.sh の --hold / --preview)。目視確認のために、HoldForViewing が、画面を見せる秒数 (0 = 見せない)。</summary>
    private static int HoldSec =>
        int.TryParse(Environment.GetEnvironmentVariable("UITEST_HOLD_SEC"), out var s) && s > 0 ? s : 0;

    /// <summary>**いまの画面を、ユーザーに、目で見せる** (目視確認)。UI テストは、いつもは、裏 (別のデスクトップ) で実行し、見たいときだけ、
    /// `uitest_once.sh --preview` (= --visible --hold 60) で、このテストを、ユーザーのデスクトップで実行する。テストが、画面を、見せたい状態にしてから、これを呼ぶ。
    /// UITEST_HOLD_SEC 秒だけ待つ (指定がなければ、すぐ戻る)。ユーザーが、アプリのウィンドウを閉じると、早く終わる。</summary>
    protected void HoldForViewing(string what = "")
    {
        var hold = HoldSec;
        UiTrace.Write($"hold for viewing: {hold} s {what}");
        if (hold <= 0) return;
        if (UiNative.DesktopName() == "Default") UiNative.BringToFront(MainWindow);
        var sw = System.Diagnostics.Stopwatch.StartNew();
        while (sw.Elapsed.TotalSeconds < hold && !App.HasExited) Thread.Sleep(200);
    }

    /// <summary>いまの画面を、PNG に保存する (.claude-logs/ui-screenshots/{名前}-window.png)。Claude が、画像として読める (別のデスクトップでも、撮れる)。
    /// window を渡すと、そのウィンドウ (OpenModal が返した、ダイアログなど) を撮る。省略すると、メインウィンドウ。</summary>
    protected void Snap(string name, Window? window = null) => Screenshots.Save(window ?? MainWindow, name);

    /// <summary>連続操作のシナリオ (1 つのテストの中で、アプリを起動したまま、操作を続ける) の、1 ステップ。ステップ名を ui-trace.txt に残す。
    /// 失敗したら、ステップ名を失敗メッセージの先頭に付け、そのときの画面を残して、テストを失敗にする (どのステップで落ちたかが、すぐ分かる)。
    /// 例: Step("線色を赤にする", () => { ... }); Step("再び開いても、赤のまま", () => Assert.AreEqual("赤", ...));
    /// モードレスのダイアログのように、操作の連なり (開いたまま、続けて操作する) を確かめたいときに使う。1 操作ごとにテストを分けない。</summary>
    protected void Step(string name, Action action)
    {
        UiTrace.Write($"step: {name}");
        try
        {
            action();
        }
        catch (Exception ex) when (ex is not AssertInconclusiveException)
        {
            UiTrace.Write($"step FAILED: {name}: {ex.GetType().Name}: {ex.Message}");
            try { Screenshots.Save(MainWindow, $"{TestContext.TestName}-step-{name}"); } catch (Exception) { /* 画面の保存の失敗で、失敗の理由を隠さない */ }
            throw new AssertFailedException($"ステップ「{name}」で失敗: {ex.Message}", ex);
        }
    }

    /// <summary>アプリが使う Model (リポジトリなど。データベース・API の違いを隠すもの) を、Fake (メモリ上の実装) にするか、本物にするか。
    /// 環境変数 UITEST_MODEL (fake / real) > uitest.settings の model= > fake (既定)。StartApp が、環境変数 APP_MODEL として、アプリに渡す
    /// (アプリの、組み立てる場所 (App.xaml.cs / Program.cs) が読む。読まないアプリには、影響しない)。</summary>
    protected string ModelMode => _modelMode ??= ResolveModelMode();
    private string? _modelMode;

    private string ResolveModelMode()
    {
        var v = Environment.GetEnvironmentVariable("UITEST_MODEL");
        if (string.IsNullOrWhiteSpace(v))
        {
            try
            {
                var f = Path.Combine(AppLocator.SolutionDir(), AppName + ".UITests", "uitest.settings");
                if (File.Exists(f))
                {
                    foreach (var line in File.ReadLines(f))
                    {
                        var t = line.Trim();
                        if (t.StartsWith("model=", StringComparison.OrdinalIgnoreCase)) { v = t.Substring(6).Trim(); break; }
                    }
                }
            }
            catch (Exception) { /* 読めなければ、既定 (fake) */ }
        }
        return string.Equals((v ?? "").Trim(), "real", StringComparison.OrdinalIgnoreCase) ? "real" : "fake";
    }

    /// <summary>シナリオを当てる画面 (Fake の画面モデルを選ぶ画面を含む)。「画面名」または「画面名:シナリオ名」のカンマ区切り (例: Main:InvalidName)。
    /// 環境変数 UITEST_FAKE_SCREENS > uitest.settings の fake_screens= > 空 (すべて本物)。テストメソッドの [FakeScreen("画面名", "シナリオ名")] は、
    /// その画面だけを、上書きして足す。StartApp が、環境変数 APP_FAKE_SCREENS として、アプリに渡す (アプリの組み立てる場所が、Debug のときだけ読む)。</summary>
    protected string FakeScreens => _fakeScreens ??= ResolveFakeScreens();
    private string? _fakeScreens;

    private string ResolveFakeScreens()
    {
        var v = Environment.GetEnvironmentVariable("UITEST_FAKE_SCREENS");
        if (string.IsNullOrWhiteSpace(v))
        {
            try
            {
                var f = Path.Combine(AppLocator.SolutionDir(), AppName + ".UITests", "uitest.settings");
                if (File.Exists(f))
                {
                    foreach (var line in File.ReadLines(f))
                    {
                        var t = line.Trim();
                        if (t.StartsWith("fake_screens=", StringComparison.OrdinalIgnoreCase)) { v = t.Substring(13).Trim(); break; }
                    }
                }
            }
            catch (Exception) { /* 読めなければ、空 (すべて本物) */ }
        }
        var entries = (v ?? "").Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries).ToList();
        var method = GetType().GetMethod(TestContext.TestName ?? "");
        if (method != null)
        {
            foreach (var a in method.GetCustomAttributes(typeof(FakeScreenAttribute), true).Cast<FakeScreenAttribute>())
            {
                entries.RemoveAll(e => string.Equals(e.Split(':')[0], a.Screen, StringComparison.Ordinal));
                entries.Add(string.IsNullOrEmpty(a.Scenario) ? a.Screen : a.Screen + ":" + a.Scenario);
            }
        }
        return string.Join(",", entries);
    }

    /// <summary>環境変数 UITEST_ATTACH_PROCESS (ウォッチャーの trigger_uitest.flag の attach=&lt;プロセス名&gt;。uitest_once.sh --attach)。
    /// 設定されていると、アプリを起動せず、**VS のデバッガーが起動した、そのプロセスにアタッチ**する。デバッグのきっかけの UI 操作を、撃つためのモード。</summary>
    protected static string? AttachProcess
    {
        get
        {
            var v = Environment.GetEnvironmentVariable("UITEST_ATTACH_PROCESS");
            return string.IsNullOrWhiteSpace(v) ? null : v;
        }
    }

    /// <summary>アタッチのモードか。このとき、アプリは、閉じない・殺さない (デバッグ中)。</summary>
    protected static bool Attaching => AttachProcess != null;

    private bool _triggered;

    [TestInitialize]
    public void StartApp()
    {
        UiTrace.Write($"=== {TestContext.TestName}: start (desktop: {UiNative.DesktopName()}, slowmo: {SlowMoMs} ms, model: {ModelMode}{(FakeScreens.Length > 0 ? ", fake_screens: " + FakeScreens : "")}{(Presenting ? ", present" : "")}{(Attaching ? ", attach: " + AttachProcess : "")})");
        _triggered = false;
        if (Attaching)
        {
            AttachToRunningApp();
            return;
        }
        var exe = AppLocator.Find(AppName);
        Environment.SetEnvironmentVariable("APP_MODEL", ModelMode);   // 起動するアプリが、受け継ぐ
        Environment.SetEnvironmentVariable("APP_FAKE_SCREENS", FakeScreens.Length > 0 ? FakeScreens : null);   // 空なら、渡さない (すべて本物)
        UiDialogs.OnTarget = Highlight;   // UiDialogs の操作 (ダイアログ・サブウィンドウの中も) が、操作する要素を、赤い枠で囲む (プレゼンのモードだけ)
        App = Application.Launch(exe);
        Automation = new UIA3Automation();
        MainWindow = UiDialogs.GetAppWindow(App, Automation, TimeSpan.FromSeconds(15));
        UiTrace.Write($"launched: {exe} (title: {MainWindow.Title})");
        if (SlowMoMs > 0 || Presenting) UiNative.BringToFront(MainWindow);   // ユーザーのデスクトップで、見えるように、前面に出す
    }

    /// <summary>VS が起動したアプリ (exe が、ソリューションのフォルダの下の、同名のプロセス) に、アタッチする。最大 15 秒、探し直す。</summary>
    private void AttachToRunningApp()
    {
        var name = AttachProcess!;
        var prefix = Path.GetFullPath(AppLocator.SolutionDir()).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar) + Path.DirectorySeparatorChar;
        System.Diagnostics.Process[] matches;
        var sw = System.Diagnostics.Stopwatch.StartNew();
        while (true)
        {
            matches = System.Diagnostics.Process.GetProcessesByName(name).Where(p => IsUnder(p, prefix)).ToArray();
            if (matches.Length > 0 || sw.ElapsedMilliseconds >= 15000) break;
            Thread.Sleep(150);
        }
        if (matches.Length == 0)
        {
            throw new AssertFailedException($"プロセス '{name}' が、ソリューションの下に見つからない ({prefix})。VS で、デバッグを始めたか (vs_once.sh --debug --no-wait)");
        }
        if (matches.Length > 1)
        {
            throw new AssertFailedException($"プロセス '{name}' が、2 つ以上ある (PID: {string.Join(", ", matches.Select(p => p.Id))})。1 つだけにして、やり直す");
        }
        var pid = matches[0].Id;
        App = Application.Attach(pid);
        Automation = new UIA3Automation();
        MainWindow = UiDialogs.GetAppWindow(App, Automation, TimeSpan.FromSeconds(15));
        UiTrace.Write($"ATTACHED: {name} (pid {pid})");
    }

    private static bool IsUnder(System.Diagnostics.Process p, string prefix)
    {
        try { return p.MainModule?.FileName?.StartsWith(prefix, StringComparison.OrdinalIgnoreCase) == true; }
        catch (Exception) { return false; }   // 権限がない、すでに終了した、など
    }

    /// <summary>**デバッグのきっかけの UI 操作** を、撃つ。アタッチのモード (uitest_once.sh --attach) では、fire を別のタスクで実行し、最大 7 秒だけ待つ
    /// (止まったアプリに、同期の操作を送ると、戻らないことがあるため。戻らなければ、「止まった」と見なして戻る)。**この後は、UI に触れない**:
    /// アタッチのモードで、Trigger の後に Find を呼ぶと、すぐ失敗する (ブレークで止まったアプリは、UIA に応答しない)。1 つのテストで、1 回だけ。
    /// アタッチでない通常の実行では、fire を実行するだけ (縛りは、働かない)。
    /// 例 (きっかけ専用のテスト。[TestCategory("DebugTrigger")] を付ける。アタッチのときの既定の絞り込み。通常の実行は、このカテゴリを除く):
    ///   [TestMethod, TestCategory("DebugTrigger")]
    ///   public void Trigger_ClearButton()
    ///   {
    ///       UiDialogs.SetText(Find("NameTextBox"), "太郎");
    ///       Trigger(() => UiDialogs.Click(Find("ClearButton")));   // この後は、UI に触れない
    ///   }</summary>
    protected void Trigger(Action fire)
    {
        if (!Attaching)
        {
            fire();
            UiTrace.Write("TRIGGERED:");
            return;
        }
        if (_triggered) throw new AssertFailedException("Trigger は、1 つのテストで 1 回だけ呼べる (きっかけは、1 つ)");
        // fire の中の Find は、まだ許す (Find の探し直しは 5 秒まで。それより長く待つので、AutomationId の誤りは、失敗として、ここへ届く)。
        // 「きっかけの後」の縛りは、fire が戻ってから (または、待ちが切れてから) 効く。
        var task = Task.Run(fire);
        bool returned;
        try { returned = task.Wait(7000); }
        catch (AggregateException e) { System.Runtime.ExceptionServices.ExceptionDispatchInfo.Capture(e.InnerException ?? e).Throw(); throw; }   // 元のスタックトレースを残す
        finally { _triggered = true; }
        UiTrace.Write(returned ? "TRIGGERED:" : "TRIGGERED: (fire did not return in 7000 ms; treated as stopped)");
    }

    [TestCleanup]
    public void StopApp()
    {
        if (Attaching)
        {
            // デバッグ中のアプリは、閉じない・殺さない。UIA も使わない (止まっていると、固まる)。記録だけ残す
            UiTrace.Write($"=== {TestContext.TestName}: {TestContext.CurrentTestOutcome}");
            return;
        }
        UiDialogs.OnTarget = null;
        var outcome = TestContext.CurrentTestOutcome;
        try
        {
            if (outcome != UnitTestOutcome.Passed)
            {
                Screenshots.Save(MainWindow, TestContext.TestName ?? "test");
            }
            if (SlowMoMs > 0) Thread.Sleep(SlowMoMs * 2);   // 最後の状態を、見せる
        }
        catch (Exception)
        {
            // スクリーンショットの失敗で、テストの結果を、隠さない
        }

        try
        {
            // FlaUI の App.Close() は、アプリの終了を、自分で、約 5 秒待ってから、強制終了する (別のデスクトップの WPF は、毎回、待ち切る。実測)。
            // その待ちを避けるため、メインウィンドウを閉じる要求だけを、自分で送り、ExitWaitMs だけ待ってから、強制終了する。
            var exitWatch = System.Diagnostics.Stopwatch.StartNew();
            try { System.Diagnostics.Process.GetProcessById(App.ProcessId).CloseMainWindow(); }
            catch (Exception) { /* すでに終了している、など。次の WaitExit で、確かめる */ }
            if (WaitExit(ExitWaitMs)) UiTrace.Write($"exit: closed ({exitWatch.ElapsedMilliseconds} ms)");
            else
            {
                App.Kill();
                UiTrace.Write($"exit: killed after {exitWatch.ElapsedMilliseconds} ms (閉じる要求に、応えなかった)");
            }
        }
        catch (Exception)
        {
        }
        // StartApp が、途中で失敗したときも (Automation / App が null)、後始末と、結果の記録を、落とさない
        Automation?.Dispose();
        App?.Dispose();
        UiTrace.Write($"=== {TestContext.TestName}: {outcome}");
    }

    /// <summary>AutomationId で、メインウィンドウの中の要素を探す。なければ、テストを失敗にする。(MFC のコントロールは、リソースのコントロール ID が、AutomationId)
    /// ダイアログ・サブウィンドウの中は、Find(dlg, "Id") を使う。</summary>
    protected AutomationElement Find(string automationId) => FindIn(MainWindow, automationId);

    /// <summary>ダイアログ・サブウィンドウの中の要素を、AutomationId で探す (root に、OpenModal / WaitWindow が返した window を渡す)。
    /// Find と同じに、5 秒まで探し直し、操作の記録 (trace) を残し、プレゼンのモードでは赤い枠で囲む。</summary>
    protected AutomationElement Find(AutomationElement root, string automationId) => FindIn(root, automationId);

    private AutomationElement FindIn(AutomationElement root, string automationId)
    {
        if (Attaching && _triggered)
        {
            throw new AssertFailedException($"きっかけ (Trigger) の後は、UI に触れない。止まったアプリは、UIA に応答しない (Find: {automationId})。Trigger を、テストの最後の操作にする");
        }
        UiTrace.Write(ReferenceEquals(root, MainWindow) ? $"find: {automationId}" : $"find: {automationId} (in {root.Name})");
        if (SlowMoMs > 0) Thread.Sleep(SlowMoMs);
        // 起動直後・画面の切り替え直後は、まだ、描画されていない: 5 秒まで、探し直す (偽の Red を、避ける)
        AutomationElement? element = null;
        var sw = System.Diagnostics.Stopwatch.StartNew();
        do
        {
            try { element = root.FindFirstDescendant(cf => cf.ByAutomationId(automationId)); }
            catch (Exception) { /* UIA が、一時的に失敗する (開く途中・閉じる途中) */ }
            if (element != null) break;
            Thread.Sleep(150);
        }
        while (sw.ElapsedMilliseconds < 5000);
        if (element == null) throw new AssertFailedException($"AutomationId '{automationId}' の要素が、5 秒探しても、見つからない" + (ReferenceEquals(root, MainWindow) ? "" : $" ({root.Name} の中)"));
        Highlight(element);
        return element;
    }

    /// <summary>環境変数 UITEST_PRESENT = 1 (uitest_once.sh の --present)。UI テストを、デモ (プレゼン) として、再生するモード。</summary>
    private static bool Presenting => Environment.GetEnvironmentVariable("UITEST_PRESENT") == "1";

    /// <summary>プレゼンのモードのとき、これから操作する要素を、赤い枠で囲む (見ている人に、何を操作するかを、示す)。ふだんは、何もしない。
    /// Find / OpenModal と、UiDialogs の操作 (Click・PressDialogButton・PickFile・SelectComboItem など。StartApp が、UiDialogs.OnTarget に、これを設定する) が、呼ぶ。
    /// 同じ要素を、続けて (0.8 秒以内に) 囲むときは、2 回目を省く (Find のあとの Click など)。</summary>
    protected void Highlight(AutomationElement element)
    {
        if (!Presenting) return;
        try
        {
            var rect = element.BoundingRectangle;
            if (rect == _lastHighlightRect && (DateTime.UtcNow - _lastHighlightAt).TotalMilliseconds < 800) return;
            // blocking: true = 枠を出して、時間が来たら、消してから、戻る。操作は、枠が消えたあとに、始まる。
            // (blocking: false だと、枠が、操作のあとも残る: ダイアログを開くボタンの枠が、開いたダイアログの上に、描かれ続けた。実機の DG8)
            element.DrawHighlight(true, System.Drawing.Color.Red, TimeSpan.FromMilliseconds(Math.Max(SlowMoMs, 600)));
            _lastHighlightRect = rect;
            _lastHighlightAt = DateTime.UtcNow;   // 枠を消した時刻 (すぐ続く、同じ要素の操作 (Find のあとの Click など) では、省く)
        }
        catch (Exception) { /* 枠が描けなくても、テストを止めない */ }
    }
    private System.Drawing.Rectangle _lastHighlightRect;
    private DateTime _lastHighlightAt = DateTime.MinValue;

    /// <summary>ダイアログを開くボタン / メニュー項目を押して、モーダルなダイアログが、出るのを待つ (UiDialogs.Click が、フレームワークに合う方法で、押す)。MessageBox・ファイルダイアログも、同じ。</summary>
    protected Window OpenModal(AutomationElement opener)
    {
        Highlight(opener);   // 枠を出して、消してから、押す (プレゼンのモード。枠が、開いたダイアログの上に、残らない)
        var how = UiDialogs.Click(opener);
        UiTrace.Write($"open modal: {opener.Name} ({how})");
        return UiDialogs.WaitModal(MainWindow) ?? throw new AssertFailedException("モーダルなダイアログが、main.ModalWindows に出ない");
    }

    protected bool WaitModalClosed() => UiDialogs.WaitModalClosed(MainWindow);

    /// <summary>モードレスなウィンドウを、タイトルで待つ (メインの子 / トップレベルの、両方を探す)。</summary>
    protected Window? WaitWindow(string title) => UiDialogs.WaitWindow(App, Automation, MainWindow, title);

    protected bool WaitWindowClosed(string title) => UiDialogs.WaitWindowClosed(App, Automation, MainWindow, title);

    /// <summary>テストのあと、アプリが、自分で終了するのを待つ時間 (ミリ秒)。過ぎたら、強制終了する。
    /// ユーザーのデスクトップでは、0.2 秒ほどで終了する。**別のデスクトップ (--separate) の WPF は、閉じる要求に応えず、毎回、待ち切る** (実測: FlaUI の App.Close() で 5 秒) ので、短くしてある。
    /// 終了に時間がかかるアプリ (終了時の確認など) は、テストのクラスで override する。</summary>
    protected virtual int ExitWaitMs => 1500;

    protected bool WaitExit(int timeoutMs)
    {
        var sw = System.Diagnostics.Stopwatch.StartNew();
        while (sw.ElapsedMilliseconds < timeoutMs)
        {
            if (App.HasExited) return true;
            Thread.Sleep(100);
        }
        return App.HasExited;
    }

    /// <summary>条件が成り立つまで待つ (固定の Thread.Sleep を、使わない)。</summary>
    protected static bool WaitFor(Func<bool> condition, int timeoutMs = 5000)
    {
        var sw = System.Diagnostics.Stopwatch.StartNew();
        while (sw.ElapsedMilliseconds < timeoutMs)
        {
            if (condition()) return true;
            Thread.Sleep(100);
        }
        return condition();
    }
}

/// <summary>このテストメソッドの間だけ、画面 (画面名) に、シナリオ (状態の再現) を当てる (シナリオ名は、省略できる)。
/// 例: [TestMethod, FakeScreen("Main", "InvalidName")]。UiTestBase が、起動の前に、APP_FAKE_SCREENS として、アプリに渡す。
/// シナリオは、本物の画面モデルに、初期状態を当てる (誤りの表示など)。本物がまだない画面のつなぎは、別に Fake の画面モデルを書いて選ぶ。</summary>
[AttributeUsage(AttributeTargets.Method, AllowMultiple = true)]
public sealed class FakeScreenAttribute : Attribute
{
    public FakeScreenAttribute(string screen, string? scenario = null)
    {
        Screen = screen;
        Scenario = scenario;
    }

    public string Screen { get; }

    public string? Scenario { get; }
}
'''

NATIVE_CS = '''using System.Runtime.InteropServices;
using FlaUI.Core.AutomationElements;

namespace __NS__.UITests;

/// <summary>デスクトップ名の取得、ウィンドウの前面表示、操作の記録 (トレース)。</summary>
internal static class UiNative
{
    [DllImport("user32.dll")] private static extern IntPtr GetThreadDesktop(int threadId);
    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool GetUserObjectInformationW(IntPtr obj, int index, char[] info, int length, out int needed);
    [DllImport("kernel32.dll")] private static extern int GetCurrentThreadId();
    [DllImport("user32.dll")] private static extern bool SetForegroundWindow(IntPtr hwnd);

    /// <summary>このスレッドが属するデスクトップの名前。ユーザーのデスクトップは "Default"。ウォッチャーの別のデスクトップは "ClaudeUiTest..."。</summary>
    public static string DesktopName()
    {
        var buf = new char[256];
        return GetUserObjectInformationW(GetThreadDesktop(GetCurrentThreadId()), 2 /* UOI_NAME */, buf, buf.Length * 2, out _)
            ? new string(buf).TrimEnd('\0') : "(取得できない)";
    }

    public static void BringToFront(AutomationElement window)
    {
        try { SetForegroundWindow(window.Properties.NativeWindowHandle.ValueOrDefault); }
        catch (Exception) { }
    }
}

/// <summary>操作の記録。スクリーンショットと同じフォルダの ui-trace.txt に、追記する (ウォッチャーが、実行の前に、フォルダを空にする)。</summary>
internal static class UiTrace
{
    private static readonly object Gate = new();

    public static void Write(string message)
    {
        try
        {
            lock (Gate)
            {
                File.AppendAllText(Path.Combine(Screenshots.Dir, "ui-trace.txt"),
                    $"{DateTime.Now:HH:mm:ss.fff} {message}{Environment.NewLine}");
            }
        }
        catch (Exception)
        {
        }
    }
}
'''


LOCATOR_CS = '''namespace __NS__.UITests;

/// <summary>アプリの exe を探す。ウォッチャー (trigger_uitest.flag) が、環境変数 UITEST_SOLUTION_DIR / UITEST_CONFIGURATION / UITEST_PLATFORM を渡す。</summary>
internal static class AppLocator
{
    /// <summary>ソリューションのフォルダ。環境変数 UITEST_SOLUTION_DIR (ウォッチャーが渡す)。なければ、テストの exe から、上へ探す。</summary>
    public static string SolutionDir() => Environment.GetEnvironmentVariable("UITEST_SOLUTION_DIR") ?? FindSolutionDir();

    public static string Find(string appName)
    {
        var sol = SolutionDir();
        var cfg = Environment.GetEnvironmentVariable("UITEST_CONFIGURATION") ?? "Debug";
        var platform = Environment.GetEnvironmentVariable("UITEST_PLATFORM");
        var candidates = new List<string>();

        // .NET (WPF): <ソリューション>\\<アプリ>\\bin\\<構成>\\<TFM>\\<アプリ>.exe (プラットフォーム別の出力: bin\\<プラットフォーム>\\<構成>\\<TFM>)
        var bin = Path.Combine(sol, appName, "bin");
        if (Directory.Exists(bin))
        {
            var sep = Path.DirectorySeparatorChar;
            candidates.AddRange(Directory.EnumerateFiles(bin, appName + ".exe", SearchOption.AllDirectories)
                .Where(p => p.Contains(sep + cfg + sep)));
        }

        // C++ (MFC など): <ソリューション>\\<プラットフォーム>\\<構成>\\<アプリ>.exe
        foreach (var plat in new[] { platform, "x64", "Win32", "ARM64" }.Where(x => !string.IsNullOrEmpty(x)).Distinct())
        {
            var p = Path.Combine(sol, plat!, cfg, appName + ".exe");
            if (File.Exists(p)) candidates.Add(p);
        }

        return candidates.OrderByDescending(File.GetLastWriteTimeUtc).FirstOrDefault()
            ?? throw new FileNotFoundException(
                $"アプリの exe が、見つからない: {appName}.exe (ソリューション: {sol}、構成: {cfg})。先に、ビルドすること");
    }

    private static string FindSolutionDir()
    {
        var d = new DirectoryInfo(AppContext.BaseDirectory);
        while (d != null)
        {
            if (d.EnumerateFiles("*.slnx").Any() || d.EnumerateFiles("*.sln").Any()) return d.FullName;
            d = d.Parent;
        }
        return AppContext.BaseDirectory;
    }
}
'''

DIALOGS_CS = r'''using System.Runtime.InteropServices;
using System.Text.RegularExpressions;
using FlaUI.Core;
using FlaUI.Core.AutomationElements;
using FlaUI.Core.Definitions;
using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace __NS__.UITests;

/// <summary>
/// ダイアログ・メニュー・コンボなどの、操作の道具 (WinForms / WPF / MFC の、PoC で、実機で確かめた方法)。
/// フレームワークの違いは、要素の FrameworkId ("WPF" / "WinForm" / "Win32") と、ウィンドウハンドルの有無で、自動で、切り替える。
/// 連動の規則 (チェックで入力欄が有効になる、など) は、純粋な関数の単体テストで確かめる。UI テストは、ダイアログごとに、煙テスト 1 件に留める。
///
/// 実機で確かめた、注意:
///  - UIA の Invoke は、クリックの処理が終わるまで戻らない。その中で、ShowDialog / DoModal / MessageBox が、閉じるまで戻らないと、
///    WinForms / MFC では、以後の UIA の呼び出しが、すべて止まる (WPF は止まらない)。ウィンドウを持つボタンは、BM_CLICK を PostMessage (非同期) で押す。
///  - メニュー項目は、ウィンドウを持たない。WinForms (ToolStrip) は、アプリ側で、ダイアログを開く処理を BeginInvoke で遅らせる。
///    MFC (Win32 のメニュー) は、UIA の Invoke では、コマンドが動かない → フレームへ WM_COMMAND (コマンド ID) を PostMessage する (MenuCommand)。
///  - WPF のメニューのポップアップは、別のデスクトップでは、開かない。WPF の UI テストは、既定で、ユーザーのデスクトップで動く (uitest_once.sh --visible で、明示もできる。古いウォッチャーは、run_watcher_visible.cmd)。
///  - Win32 のコンボ / リスト: UIA の選択は、不安定 (コンボの展開は、ツリーを壊す) / 通知 (SELCHANGE) が、アプリへ飛ばない。Win32 メッセージで選ぶ。
///  - キーボード・マウスの入力 (SendInput) は、別のデスクトップでは、拒否される。
/// </summary>
internal static partial class UiDialogs
{
    /// <summary>これから操作する要素を、知らせる先。UiTestBase.StartApp が、Highlight (プレゼンのモードで、赤い枠) を設定する。
    /// 設定がなければ (UiTestBase を使わないとき) 何もしない。</summary>
    public static Action<AutomationElement>? OnTarget { get; set; }

    /// <summary>操作の直前に、要素を、OnTarget に知らせる。枠が描けなくても、操作を止めない。</summary>
    internal static void Target(AutomationElement? element)
    {
        if (element == null) return;
        try { OnTarget?.Invoke(element); }
        catch (Exception) { /* 枠が描けなくても、操作を止めない */ }
    }

    [DllImport("user32.dll")] private static extern bool PostMessage(IntPtr hWnd, uint msg, IntPtr wParam, IntPtr lParam);
    [DllImport("user32.dll", SetLastError = true)] private static extern IntPtr SendMessageTimeout(IntPtr hWnd, uint msg, IntPtr wParam, IntPtr lParam, uint flags, uint timeout, out IntPtr result);
    [DllImport("user32.dll")] private static extern IntPtr FindWindowEx(IntPtr parent, IntPtr after, string cls, string? text);
    [DllImport("user32.dll")] private static extern bool ScreenToClient(IntPtr hWnd, ref System.Drawing.Point pt);
    [DllImport("user32.dll")] private static extern IntPtr GetParent(IntPtr hWnd);
    [DllImport("user32.dll")] private static extern int GetDlgCtrlID(IntPtr hWnd);
    [DllImport("user32.dll")] private static extern IntPtr GetDlgItem(IntPtr hDlg, int id);

    private const uint WM_COMMAND = 0x0111, WM_HSCROLL = 0x0114;
    private const uint WM_KEYDOWN = 0x0100, WM_KEYUP = 0x0101, WM_SYSKEYDOWN = 0x0104, WM_SYSKEYUP = 0x0105, WM_SYSCHAR = 0x0106;
    private const uint BM_CLICK = 0x00F5, CB_SETCURSEL = 0x014E, LB_SETCURSEL = 0x0186;
    private const uint TBM_GETPOS = 0x0400, TBM_SETPOS = 0x0405, SBM_SETPOS = 0x00E0, SBM_GETPOS = 0x00E1;
    private const uint WM_CLOSE = 0x0010, WM_LBUTTONDOWN = 0x0201, WM_LBUTTONUP = 0x0202, TCM_GETCURSEL = 0x130B, UDM_SETPOS32 = 0x0471;

    /// <summary>キー (仮想キーコード)。PostKey に渡す。</summary>
    public static class Vk
    {
        public const int Space = 0x20, Return = 0x0D, PageUp = 0x21, PageDown = 0x22, Left = 0x25, Up = 0x26, Right = 0x27, Down = 0x28, F4 = 0x73;
    }

    /// <summary>SendMessage (同期) は、相手のアプリの UI スレッドが固まる (未処理の例外のダイアログで止まる、など) と、永久に戻らず、テストのプロセスごと、
    /// ウォッチャーの制限時間で、強制終了される (実機で確認: ListView を「並べて表示」に切り替える処理で、28 分間、止まった)。5 秒で、あきらめて、失敗にする。</summary>
    private static IntPtr SendMessage(IntPtr hWnd, uint msg, IntPtr wParam, IntPtr lParam)
    {
        if (SendMessageTimeout(hWnd, msg, wParam, lParam, 0x0002 /* SMTO_ABORTIFHUNG */, 5000, out var result) == IntPtr.Zero)
        {
            throw new AssertFailedException($"SendMessage(0x{msg:X}) が、5 秒で応答しない (アプリが固まっている。未処理の例外のダイアログが、出ている可能性)");
        }

        return result;
    }

    // ---------------------------------------------------------------- 判定と待ち

    /// <summary>アプリのメインウィンドウ。**App.GetMainWindow は、まれに、アプリのウィンドウでなく、入力インジケーターの小窓 (UAC_InputIndicatorOverlayWnd) を返す**
    /// (実機で確認: MFC の既存のテストが、不安定に失敗した。失敗時の main が、その小窓だった)。そのクラスを除き、タイトルのあるトップレベルのウィンドウを選ぶ。</summary>
    public static Window GetAppWindow(Application app, AutomationBase automation, TimeSpan? timeout = null)
    {
        var limit = timeout ?? TimeSpan.FromSeconds(15);
        var found = WaitFor(() => app.GetAllTopLevelWindows(automation)
            .FirstOrDefault(w => w.Properties.ClassName.ValueOrDefault != "UAC_InputIndicatorOverlayWnd" && !string.IsNullOrEmpty(w.Title)), limit);
        return found ?? app.GetMainWindow(automation, TimeSpan.FromSeconds(5))
            ?? throw new InvalidOperationException("メインウィンドウが、出ない");
    }

    /// <summary>"WPF" / "WinForm" / "Win32" (MFC を含む)。</summary>
    public static string Framework(AutomationElement e)
    {
        try { return e.Properties.FrameworkId.ValueOrDefault ?? ""; }
        catch (Exception) { return ""; }
    }

    public static IntPtr Hwnd(AutomationElement e)
    {
        try { return e.Properties.NativeWindowHandle.ValueOrDefault; }
        catch (Exception) { return IntPtr.Zero; }
    }

    /// <summary>probe が、null 以外を返すまで、待つ (例外は、無視して、再試行)。</summary>
    public static T? WaitFor<T>(Func<T?> probe, TimeSpan? timeout = null) where T : class
    {
        var end = DateTime.UtcNow + (timeout ?? TimeSpan.FromSeconds(5));
        do
        {
            try
            {
                var v = probe();
                if (v != null) return v;
            }
            catch (Exception)
            {
                // 開く途中・閉じる途中は、UIA が、一時的に失敗する
            }

            Thread.Sleep(100);
        }
        while (DateTime.UtcNow < end);
        return null;
    }

    // ---------------------------------------------------------------- ダイアログを開く・検出する

    /// <summary>入力欄に、文字列を設定する。**別のデスクトップでは、UIA の ValuePattern.SetValue に、約 2 秒の固定の待ちが入る** (実測。WPF・WinForms・MFC で同じ)。
    /// LegacyIAccessible.SetValue (MSAA 経由。同じ条件で、5〜13 ms) を先に試し、**設定した値を、読み戻して、一致すれば**、それで済ませる。
    /// 使えない (パスワード欄、独自描画の部品など)・値が合わないときは、ValuePattern に戻る (従来どおり)。戻り値: 使った方法。</summary>
    public static string SetText(AutomationElement element, string text)
    {
        Target(element);
        var tried = new List<string>();
        if (element.Patterns.LegacyIAccessible.IsSupported)
        {
            try
            {
                element.Patterns.LegacyIAccessible.Pattern.SetValue(text);
                if (ReadText(element) == text) return "LegacyIAccessible.SetValue";
                tried.Add("LegacyIAccessible.SetValue: 読み戻した値が、一致しない");
            }
            catch (Exception ex) { tried.Add($"LegacyIAccessible.SetValue: {ex.GetType().Name}: {ex.Message}"); }
        }
        if (element.Patterns.Value.IsSupported)
        {
            element.Patterns.Value.Pattern.SetValue(text);
            return "ValuePattern.SetValue" + (tried.Count > 0 ? " (" + string.Join("; ", tried) + ")" : "");
        }
        throw new AssertFailedException($"テキストを設定できない (ValuePattern に非対応)。試した方法: {string.Join("; ", tried)}");
    }

    private static string? ReadText(AutomationElement element)
    {
        try { return element.Patterns.Value.IsSupported ? element.Patterns.Value.Pattern.Value.ValueOrDefault : element.Name; }
        catch (Exception) { return null; }
    }

    /// <summary>ボタンなどを、押す。ウィンドウを持つ要素 (WinForms / MFC のボタン、標準ダイアログのボタン) は、BM_CLICK を PostMessage (非同期)。
    /// ウィンドウを持たない要素 (WPF のボタン、WinForms のメニュー項目) は、UIA の Invoke を、別スレッドで呼ぶ。使った方法を、返す。</summary>
    public static string Click(AutomationElement element)
    {
        Target(element);
        var hwnd = Hwnd(element);
        if (hwnd != IntPtr.Zero && element.ControlType != ControlType.MenuItem)
        {
            PostMessage(hwnd, BM_CLICK, IntPtr.Zero, IntPtr.Zero);
            return "BM_CLICK";
        }

        if (Framework(element) == "Win32" && element.ControlType == ControlType.MenuItem)
        {
            throw new InvalidOperationException("Win32 (MFC) のメニュー項目は、UIA の Invoke では、コマンドが動かない。UiDialogs.MenuCommand(MainWindow, コマンド ID) を使う");
        }

        // WPF のボタン: UIA の Invoke は、別のデスクトップで約 2 秒かかる。LegacyIAccessible.DoDefaultAction は、数 ms (実機で計測)。先に試す。
        // ダイアログを開くボタンで ShowDialog の中から戻らないことがあるので、別スレッドで呼び、1 秒だけ待つ。失敗したら、Invoke に戻る
        if (Framework(element) == "WPF" && element.Patterns.LegacyIAccessible.IsSupported)
        {
            try
            {
                var legacy = element.Patterns.LegacyIAccessible.Pattern;
                var act = Task.Run(() => legacy.DoDefaultAction());
                act.Wait(TimeSpan.FromSeconds(1));
                return "LegacyIAccessible.DoDefaultAction";
            }
            catch (Exception) { /* Invoke に戻る */ }
        }

        var invoke = element.Patterns.Invoke.PatternOrDefault
            ?? throw new InvalidOperationException($"Invoke パターンがない ({element.ControlType} '{element.Name}')。WPF の、サブメニューを持つ項目は、ExpandMenu で開く");
        var task = Task.Run(() => invoke.Invoke());
        try { task.Wait(TimeSpan.FromSeconds(1)); }   // ダイアログが閉じるまで戻らない場合 (WPF) は、待たずに、先へ進む
        catch (AggregateException ex) { throw ex.GetBaseException(); }
        return "Invoke (別スレッド)";
    }

    /// <summary>メインウィンドウの、モーダルなダイアログ (最初の 1 つ) を、待つ。MessageBox・標準ファイルダイアログも、ここに出る。</summary>
    public static Window? WaitModal(Window main, TimeSpan? timeout = null) =>
        WaitFor(() => main.ModalWindows.FirstOrDefault(), timeout);

    public static bool WaitModalClosed(Window main, TimeSpan? timeout = null) =>
        WaitFor(() => main.ModalWindows.Length == 0 ? new object() : null, timeout) != null;

    /// <summary>モードレスなウィンドウを、タイトルで探す。オーナーつきの Window / Form は、UIA3 では、メインの子として出る (UIA2 ではトップレベル)。両方を探す。</summary>
    public static Window? FindWindow(Application app, AutomationBase automation, Window main, string title)
    {
        var top = app.GetAllTopLevelWindows(automation).FirstOrDefault(w => w.Title == title);
        if (top != null) return top;
        return main.FindAllChildren(cf => cf.ByControlType(ControlType.Window)).Select(e => e.AsWindow()).FirstOrDefault(w => w.Title == title);
    }

    public static Window? WaitWindow(Application app, AutomationBase automation, Window main, string title, TimeSpan? timeout = null) =>
        WaitFor(() => FindWindow(app, automation, main, title), timeout);

    public static bool WaitWindowClosed(Application app, AutomationBase automation, Window main, string title, TimeSpan? timeout = null) =>
        WaitFor(() => FindWindow(app, automation, main, title) == null ? new object() : null, timeout) != null;

    // ---------------------------------------------------------------- メニュー

    private static string NormalizeMenuName(string? name)
    {
        var s = (name ?? "").Replace("&", "");
        var tab = s.IndexOf('\t');
        if (tab >= 0) s = s[..tab];
        s = Regex.Replace(s, @"\s+Ctrl\+\w+$", "");   // ショートカットの表記
        s = Regex.Replace(s, @"\([A-Za-z0-9]\)$", ""); // ニーモニックの表記 (例: ファイル(F))
        return s.Replace("...", "").Trim();
    }

    /// <summary>メニュー項目を、表示名で探す (ニーモニックの &amp; / (F)、ショートカットの表記、... は、無視)。WinForms の ToolStripMenuItem は、AutomationId が空。</summary>
    public static AutomationElement? FindMenuItem(AutomationBase automation, Window main, string name)
    {
        bool Match(AutomationElement e) => string.Equals(NormalizeMenuName(e.Name), NormalizeMenuName(name), StringComparison.OrdinalIgnoreCase);
        return main.FindAllDescendants(cf => cf.ByControlType(ControlType.MenuItem)).FirstOrDefault(Match)
            ?? automation.GetDesktop().FindAllDescendants(cf => cf.ByControlType(ControlType.MenuItem)).FirstOrDefault(Match);
    }

    private static void PostSysKey(IntPtr hwnd, char mnemonic)
    {
        var vk = char.ToUpperInvariant(mnemonic);
        var down = (IntPtr)0x20000001;
        PostMessage(hwnd, WM_SYSKEYDOWN, (IntPtr)vk, down);
        PostMessage(hwnd, WM_SYSCHAR, (IntPtr)char.ToLowerInvariant(mnemonic), down);
        PostMessage(hwnd, WM_SYSKEYUP, (IntPtr)vk, unchecked((IntPtr)0xE0000001));
    }

    /// <summary>メニューを開く。Win32 (MFC): UIA の Expand は効かないので、Alt + ニーモニックを PostMessage し、ポップアップ (#32768) が開いたことを確かめる (3 回まで)。
    /// WPF / WinForms: UIA の Expand。WPF は、別のデスクトップでは、ポップアップが開かない → 分かりやすい例外にする。</summary>
    public static void ExpandMenu(AutomationBase automation, Window main, string menuName, char mnemonic = '\0')
    {
        var menu = WaitFor(() => FindMenuItem(automation, main, menuName))
            ?? throw new AssertFailedException($"メニュー '{menuName}' が、UIA のツリーに出ない");
        if (Framework(menu) == "Win32")
        {
            var m = mnemonic != '\0' ? mnemonic : NormalizeMenuName(menuName)[0];
            for (var attempt = 0; attempt < 3; attempt++)
            {
                if (attempt > 0)
                {
                    try { main.SetForeground(); main.Focus(); } catch (Exception) { /* 無視 */ }
                    Thread.Sleep(300);
                }

                PostSysKey(Hwnd(main), m);
                if (WaitFor(() => automation.GetDesktop().FindFirstChild(cf => cf.ByClassName("#32768")), TimeSpan.FromSeconds(1.5)) != null)
                {
                    Thread.Sleep(300);
                    return;
                }
            }

            throw new AssertFailedException($"メニュー '{menuName}' が、Alt + '{m}' で開かない");
        }

        menu.Patterns.ExpandCollapse.Pattern.Expand();
        var shown = WaitFor(() => menu.FindAllDescendants(cf => cf.ByControlType(ControlType.MenuItem)).Length > 0 ? new object() : null, TimeSpan.FromSeconds(2));
        if (shown == null)
        {
            throw new AssertFailedException(
                $"メニュー '{menuName}' が、展開しても、サブ項目が出ない。WPF のメニューのポップアップは、別のデスクトップでは、開かない (desktop: {UiNative.DesktopName()})。" +
                "WPF の UI テストは、既定で、ユーザーのデスクトップで動く (新しいウォッチャー)。uitest_once.sh --visible で実行する (ウォッチャーが古いときは、再配置して再起動、または run_watcher_visible.cmd)");
        }

        Thread.Sleep(200);
    }

    public static void CollapseMenu(AutomationBase automation, Window main, string menuName)
    {
        try { FindMenuItem(automation, main, menuName)!.Patterns.ExpandCollapse.Pattern.Collapse(); }
        catch (Exception)
        {
            var hwnd = Hwnd(main);   // Win32 のメニュー: Esc を送って、閉じる
            PostMessage(hwnd, WM_KEYDOWN, (IntPtr)0x1B, (IntPtr)0x00010001);
            PostMessage(hwnd, WM_KEYUP, (IntPtr)0x1B, unchecked((IntPtr)0xC0010001));
        }

        Thread.Sleep(300);
    }

    /// <summary>メニューのコマンドを、フレームへ WM_COMMAND (コマンド ID) で PostMessage する (Win32 / MFC)。UIA にも、マウスにも頼らず、非同期なので、止まらない。</summary>
    public static void MenuCommand(Window main, int commandId) =>
        PostMessage(Hwnd(main), WM_COMMAND, (IntPtr)commandId, IntPtr.Zero);

    // ---------------------------------------------------------------- コンボ・リスト・スライダー・スクロールバー・タブ

    public static string ComboText(AutomationElement combo)
    {
        try
        {
            var v = combo.Patterns.Value.PatternOrDefault?.Value.ValueOrDefault;
            if (v != null) return v;
        }
        catch (Exception)
        {
            // 次の方法
        }

        return combo.AsComboBox().SelectedItem?.Text ?? "(選択なし)";
    }

    /// <summary>コンボで、項目を選ぶ。ウィンドウを持つコンボ (WinForms / MFC): CB_SETCURSEL + 親へ WM_COMMAND(CBN_SELCHANGE)。項目の位置が要るので、knownItems (表示の順の、全項目) を、渡す。
    /// WPF: UIA の ComboBox.Select。選べたかは、読み戻して確かめる。使った方法を、返す。</summary>
    public static string SelectComboItem(AutomationElement combo, string text, params string[] knownItems)
    {
        Target(combo);
        var tried = new List<string>();
        var methods = new List<(string Name, Action Do)>();
        var hwnd = Hwnd(combo);
        var index = Array.IndexOf(knownItems, text);
        if (hwnd != IntPtr.Zero && index >= 0)
        {
            methods.Add(("CB_SETCURSEL + WM_COMMAND(CBN_SELCHANGE)", () =>
            {
                SendMessage(hwnd, CB_SETCURSEL, (IntPtr)index, IntPtr.Zero);
                SendMessage(GetParent(hwnd), WM_COMMAND, (IntPtr)((1 << 16) | (GetDlgCtrlID(hwnd) & 0xFFFF)), hwnd);   // CBN_SELCHANGE = 1
            }));
        }

        methods.Add(("ComboBox.Select (UIA)", () => combo.AsComboBox().Select(text)));
        foreach (var (name, doit) in methods)
        {
            try
            {
                doit();
                Thread.Sleep(250);
                if (ComboText(combo) == text) return name;
                tried.Add($"{name}: 読み戻し='{ComboText(combo)}'");
            }
            catch (Exception ex) { tried.Add($"{name}: {ex.GetType().Name}: {ex.Message}"); }
        }

        throw new AssertFailedException($"コンボで '{text}' を選べない。試した方法: " + string.Join(" / ", tried));
    }

    /// <summary>リストボックスの、index 番目を、選ぶ。ウィンドウを持つリスト: LB_SETCURSEL + 親へ WM_COMMAND(LBN_SELCHANGE) (UIA の Select では、通知が、アプリへ飛ばない)。WPF: UIA の Select。</summary>
    public static string SelectListItem(AutomationElement list, int index)
    {
        Target(list);
        var hwnd = Hwnd(list);
        if (hwnd != IntPtr.Zero)
        {
            SendMessage(hwnd, LB_SETCURSEL, (IntPtr)index, IntPtr.Zero);
            SendMessage(GetParent(hwnd), WM_COMMAND, (IntPtr)((1 << 16) | (GetDlgCtrlID(hwnd) & 0xFFFF)), hwnd);   // LBN_SELCHANGE = 1
            Thread.Sleep(250);
            return "LB_SETCURSEL + WM_COMMAND(LBN_SELCHANGE)";
        }

        list.AsListBox().Items[index].Select();
        Thread.Sleep(250);
        return "SelectionItem.Select (UIA)";
    }

    /// <summary>スライダー (TrackBar / Slider) の、いまの値。ウィンドウを持つ: TBM_GETPOS。WPF: RangeValue。</summary>
    public static int SliderValue(AutomationElement slider)
    {
        var hwnd = Hwnd(slider);
        return hwnd != IntPtr.Zero
            ? (int)SendMessage(hwnd, TBM_GETPOS, IntPtr.Zero, IntPtr.Zero)
            : (int)slider.Patterns.RangeValue.Pattern.Value.Value;
    }

    /// <summary>スライダーの値を設定する。RangeValue → LegacyIAccessible.SetValue → TBM_SETPOS + WM_HSCROLL の順に試し、読み戻して、確かめる (WinForms の TrackBar は、RangeValue がない)。</summary>
    public static string SetSlider(AutomationElement slider, int value)
    {
        Target(slider);
        var methods = new (string Name, Action Do)[]
        {
            ("RangeValue.SetValue", () => slider.Patterns.RangeValue.Pattern.SetValue(value)),
            ("LegacyIAccessible.SetValue", () => slider.Patterns.LegacyIAccessible.Pattern.SetValue(value.ToString())),
            ("TBM_SETPOS + WM_HSCROLL", () =>
            {
                var hwnd = Hwnd(slider);
                SendMessage(hwnd, TBM_SETPOS, (IntPtr)1, (IntPtr)value);
                SendMessage(GetParent(hwnd), WM_HSCROLL, (IntPtr)((value << 16) | 4 /* TB_THUMBPOSITION */), hwnd);
            }),
        };
        return TryUntil("スライダー", value, methods, () => SliderValue(slider));
    }

    /// <summary>スクロールバーの、いまの位置。ウィンドウを持つ: SBM_GETPOS (UIA の RangeValue は、MFC では 0〜100 に正規化された値)。WPF: RangeValue。</summary>
    public static int ScrollBarValue(AutomationElement scrollBar)
    {
        var hwnd = Hwnd(scrollBar);
        return hwnd != IntPtr.Zero
            ? (int)SendMessage(hwnd, SBM_GETPOS, IntPtr.Zero, IntPtr.Zero)
            : (int)scrollBar.Patterns.RangeValue.Pattern.Value.Value;
    }

    /// <summary>スクロールバーの位置を設定する。RangeValue → SBM_SETPOS + WM_HSCROLL(SB_THUMBPOSITION) の順に試し、SBM_GETPOS で読み戻して、確かめる。</summary>
    public static string SetScrollBar(AutomationElement scrollBar, int value)
    {
        var methods = new (string Name, Action Do)[]
        {
            ("RangeValue.SetValue", () => scrollBar.Patterns.RangeValue.Pattern.SetValue(value)),
            ("SBM_SETPOS + WM_HSCROLL(SB_THUMBPOSITION)", () =>
            {
                var hwnd = Hwnd(scrollBar);
                SendMessage(hwnd, SBM_SETPOS, (IntPtr)value, (IntPtr)1);
                SendMessage(GetParent(hwnd), WM_HSCROLL, (IntPtr)((value << 16) | 4 /* SB_THUMBPOSITION */), hwnd);
            }),
        };
        return TryUntil("スクロールバー", value, methods, () => ScrollBarValue(scrollBar));
    }

    private static string TryUntil(string what, int expected, (string Name, Action Do)[] methods, Func<int> read)
    {
        var tried = new List<string>();
        foreach (var (name, doit) in methods)
        {
            try
            {
                doit();
                Thread.Sleep(250);
                var actual = read();
                if (actual == expected) return name;
                tried.Add($"{name}: 読み戻し={actual}");
            }
            catch (Exception ex) { tried.Add($"{name}: {ex.GetType().Name}: {ex.Message}"); }
        }

        throw new AssertFailedException($"{what}を {expected} にできない。試した方法: " + string.Join(" / ", tried));
    }

    /// <summary>タブを、名前で選ぶ。WPF: UIA の SelectTabItem。**WinForms / MFC (ウィンドウを持つ Tab): UIA の TabItem は、信用できない**
    /// (実機で確認: 選択中のタブが、一覧から消える / 最後のタブが、出ない / Select() が、1 つ右隣のタブを選ぶ)。
    /// ネイティブの TCM_GETCURSEL で、いまの位置を聞き、左右の矢印キー (PostMessage) で動かして、TCM_GETCURSEL で、確かめる。
    /// そのため、WinForms / MFC では、**タブの名前を、並び順で全部渡す** (`SelectTab(tab, "ガイド", "サイズ", "ガイド")`)。
    /// 選ばれていないタブの中の要素は、UIA のツリーに出ない。</summary>
    public static void SelectTab(AutomationElement tab, string name, params string[] tabNamesInOrder)
    {
        Target(tab);
        var hwnd = Hwnd(tab);
        if (hwnd == IntPtr.Zero)
        {
            tab.AsTab().SelectTabItem(name);
            Thread.Sleep(300);
            return;
        }

        var index = Array.IndexOf(tabNamesInOrder, name);
        if (index < 0)
        {
            throw new AssertFailedException($"WinForms / MFC の Tab は、タブの名前を、並び順で、全部渡すこと (name='{name}'、渡された: [{string.Join(", ", tabNamesInOrder)}])");
        }

        SelectTab(tab, index);
    }

    /// <summary>タブを、順番 (0 始まり) で選ぶ (ウィンドウを持つ Tab: TCM_GETCURSEL + 矢印キー。WPF: UIA の TabItem の SelectionItem)。</summary>
    public static void SelectTab(AutomationElement tab, int index)
    {
        Target(tab);
        var hwnd = Hwnd(tab);
        if (hwnd == IntPtr.Zero)
        {
            var items = tab.FindAllDescendants(cf => cf.ByControlType(ControlType.TabItem));
            if (index >= items.Length) throw new AssertFailedException($"タブ {index} がない (TabItem x{items.Length})");
            items[index].Patterns.SelectionItem.Pattern.Select();
            Thread.Sleep(300);
            return;
        }

        try { tab.Focus(); } catch (Exception) { /* フォーカスできなくても、キーは、送る */ }
        Thread.Sleep(200);
        var path = new List<int>();
        for (var guard = 0; guard < 20; guard++)
        {
            var cur = (int)SendMessage(hwnd, TCM_GETCURSEL, IntPtr.Zero, IntPtr.Zero);
            path.Add(cur);
            if (cur == index) return;
            PostKey(hwnd, cur < index ? Vk.Right : Vk.Left);
            Thread.Sleep(150);
        }

        throw new AssertFailedException($"タブ {index} に、移れない (TCM_GETCURSEL の経路: {string.Join("->", path)})");
    }

    // ---------------------------------------------------------------- キー・列ヘッダー・スピン・ツリーのチェック・日付 (実機の PoC の第 2 弾で確かめた方法)

    /// <summary>ウィンドウへ、キー (Vk.*) を、PostMessage する (別のデスクトップでも動く。SendInput は、別のデスクトップでは拒否される)。</summary>
    public static void PostKey(IntPtr hwnd, int vk)
    {
        if (hwnd == IntPtr.Zero) throw new AssertFailedException("ウィンドウハンドルが、ない (WPF の要素には、キーを PostMessage できない)");
        PostMessage(hwnd, WM_KEYDOWN, (IntPtr)vk, IntPtr.Zero);
        PostMessage(hwnd, WM_KEYUP, (IntPtr)vk, IntPtr.Zero);
        Thread.Sleep(250);
    }

    public static void PostKey(AutomationElement e, int vk) => PostKey(Hwnd(e), vk);

    /// <summary>要素にフォーカスして、キーを順に送る (ウィンドウを持つ要素)。例: チェック付きの DateTimePicker は、フォーカスが先にチェックへ来るので、Vk.Right で日付の欄へ進んでから Vk.Up。</summary>
    public static void FocusAndKeys(AutomationElement e, params int[] vks)
    {
        try { e.Focus(); } catch (Exception) { /* フォーカスできなくても、続ける */ }
        Thread.Sleep(250);
        foreach (var vk in vks) PostKey(e, vk);
    }

    /// <summary>ListView の項目。GridView の WPF ListView は、DataGrid として出て、項目は DataItem。それ以外 (WinForms / MFC / WPF のアイコン表示) は、ListItem。</summary>
    public static AutomationElement[] ListItems(AutomationElement list) =>
        list.FindAllDescendants(cf => cf.ByControlType(ControlType.ListItem).Or(cf.ByControlType(ControlType.DataItem)));

    /// <summary>ListView の列ヘッダーを、クリックする (並べ替え)。ウィンドウを持つ ListView (WinForms / MFC): UIA の Invoke / DoDefaultAction は、ColumnClick を起こさない
    /// (実機で確認) ので、ヘッダー (SysHeader32) へ、WM_LBUTTONDOWN / UP を PostMessage する。WPF の GridViewColumnHeader: UIA の Invoke。</summary>
    public static void ClickColumnHeader(AutomationElement list, AutomationElement header)
    {
        var hList = Hwnd(list);
        if (hList == IntPtr.Zero)
        {
            header.Patterns.Invoke.Pattern.Invoke();
            return;
        }

        var hHeader = FindWindowEx(hList, IntPtr.Zero, "SysHeader32", null);
        if (hHeader == IntPtr.Zero) throw new AssertFailedException("SysHeader32 が、見つからない");
        var r = header.BoundingRectangle;
        var pt = new System.Drawing.Point(r.Left + r.Width / 2, r.Top + r.Height / 2);
        ScreenToClient(hHeader, ref pt);
        var lp = (IntPtr)((pt.Y << 16) | (pt.X & 0xFFFF));
        PostMessage(hHeader, WM_LBUTTONDOWN, (IntPtr)1, lp);
        PostMessage(hHeader, WM_LBUTTONUP, IntPtr.Zero, lp);
        Thread.Sleep(300);
    }

    /// <summary>数値の入力 (スピン / NumericUpDown / WPF の TextBox + RepeatButton) の、いまの値 (Value パターンの文字、なければ RangeValue)。</summary>
    public static int NumericValue(AutomationElement e)
    {
        if (e.Patterns.Value.IsSupported && int.TryParse(e.Patterns.Value.Pattern.Value.Value, out var v)) return v;
        return (int)e.Patterns.RangeValue.Pattern.Value.Value;
    }

    /// <summary>数値の入力を設定する。edit: 値を読む要素 (MFC: バディの編集欄 / WinForms: NumericUpDown 自身 / WPF: TextBox)。spin: スピン自身 (なければ null)。
    /// 試す順: spin の RangeValue (WinForms の NumericUpDown。編集欄への SetValue は、フォーカスが外れるまで、確定しない) → UDM_SETPOS32 (MFC のスピン。編集欄が追従し、EN_CHANGE が飛ぶ)
    /// → edit の Value.SetValue (MFC / WPF)。**MFC のスピンの上下ボタンの Invoke は、値が変わらず、RangeValue もない** (実機で確認)。範囲外は、アプリの規則に従う (WPF の TextBox は、そのまま)。</summary>
    public static string SetNumeric(AutomationElement edit, int value, AutomationElement? spin = null)
    {
        Target(edit);
        var methods = new List<(string Name, Action Do)>();
        if (spin != null)
        {
            methods.Add(("RangeValue.SetValue (スピン)", () => spin!.Patterns.RangeValue.Pattern.SetValue(value)));
            methods.Add(("UDM_SETPOS32", () => SendMessage(Hwnd(spin!), UDM_SETPOS32, IntPtr.Zero, (IntPtr)value)));
        }

        methods.Add(("Value.SetValue (編集欄)", () => edit.Patterns.Value.Pattern.SetValue(value.ToString())));
        return TryUntil("数値", value, methods.ToArray(), () => NumericValue(edit));
    }

    /// <summary>ツリーのノードのチェックを、切り替える。WPF: ノードの中の CheckBox の Toggle (アプリは、Checked / Unchecked で受けること。Click は、起こらない)。
    /// ウィンドウを持つ TreeView (WinForms / MFC): **UIA の Toggle パターンは、あっても、ToggleState が変わらないことがある (MFC: 変わらない)** ので、
    /// ノードを選んで、ツリーへ Vk.Space を PostMessage する (TVN_KEYDOWN / KeyDown が、アプリに届く)。</summary>
    public static void ToggleTreeNode(AutomationElement tree, AutomationElement node)
    {
        var hwnd = Hwnd(tree);
        if (hwnd == IntPtr.Zero)
        {
            var box = node.FindFirstDescendant(cf => cf.ByControlType(ControlType.CheckBox)) ?? throw new AssertFailedException("ノードの中に、CheckBox がない");
            box.Patterns.Toggle.Pattern.Toggle();
            return;
        }

        node.Patterns.SelectionItem.Pattern.Select();
        Thread.Sleep(250);
        PostKey(hwnd, Vk.Space);
    }

    /// <summary>日付ピッカーの、ドロップダウン (カレンダー) を、開く。ExpandCollapse があれば Expand (WPF の DatePicker / WinForms の DateTimePicker)。
    /// なければ (MFC のネイティブの CDateTimeCtrl は、UIA で Pane、Legacy だけ)、フォーカスして Vk.F4。</summary>
    public static void OpenDropDown(AutomationElement picker)
    {
        if (picker.Patterns.ExpandCollapse.IsSupported)
        {
            picker.Patterns.ExpandCollapse.Pattern.Expand();
        }
        else
        {
            FocusAndKeys(picker, Vk.F4);
        }

        Thread.Sleep(500);
    }

    /// <summary>開いているカレンダー (デスクトップ直下を探す。ポップアップの、別のウィンドウ)。ウィンドウを持つ (SysMonthCal32): そのハンドルへ、PostKey (Vk.PageDown = 次の月、矢印 = 日、Vk.Return = 確定)。
    /// **ウィンドウを持つ DateTimePicker のカレンダーは、UIA の Invoke / DoDefaultAction (日のセル、次月ボタン) が効かない** (実機で確認)。
    /// WPF のカレンダー: 日のセルは、Button (クラス CalendarDayButton、名前は '2026年1月15日')。Invoke / SelectionItem で選ぶ。</summary>
    public static AutomationElement? FindCalendar(AutomationBase automation) =>
        automation.GetDesktop().FindFirstDescendant(cf => cf.ByClassName("SysMonthCal32").Or(cf.ByControlType(ControlType.Calendar)));

    // ---------------------------------------------------------------- OS 標準のダイアログ (MessageBox・ファイルダイアログ)

    /// <summary>標準ダイアログ (#32770) の、コントロール ID のボタンを、押して、ダイアログが閉じるのを待つ。UIA では、ボタンのウィンドウハンドルが、0 になることがある (ファイルダイアログ)。
    /// ダイアログのハンドルから GetDlgItem で探して BM_CLICK → ダイアログへ WM_COMMAND → UIA の Invoke、の順に試す。使った方法を、返す。
    /// MessageBox の ID: はい = 6、いいえ = 7、OK = 1、キャンセル = 2。ファイルダイアログの 開く / 保存 = 1、キャンセル = 2。</summary>
    public static string PressDialogButton(Window main, AutomationElement dialog, int id)
    {
        try { Target(dialog.FindFirstDescendant(cf => cf.ByAutomationId(id.ToString()))); } catch (Exception) { /* 見つからなくても、操作は、続ける */ }
        var methods = new (string Name, Action Do)[]
        {
            ("BM_CLICK (GetDlgItem)", () =>
            {
                var b = GetDlgItem(Hwnd(dialog), id);
                if (b == IntPtr.Zero) throw new InvalidOperationException($"GetDlgItem({id}) が 0");
                PostMessage(b, BM_CLICK, IntPtr.Zero, IntPtr.Zero);
            }),
            ("WM_COMMAND (ダイアログへ)", () => PostMessage(Hwnd(dialog), WM_COMMAND, (IntPtr)id, GetDlgItem(Hwnd(dialog), id))),
            ("Invoke (UIA、別スレッド)", () =>
            {
                var b = dialog.FindFirstDescendant(cf => cf.ByAutomationId(id.ToString())) ?? throw new InvalidOperationException($"ボタン {id} が、見つからない");
                Task.Run(() => b.AsButton().Invoke()).Wait(TimeSpan.FromSeconds(1));
            }),
        };
        var tried = new List<string>();
        foreach (var (name, doit) in methods)
        {
            try
            {
                doit();
                if (WaitModalClosed(main, TimeSpan.FromSeconds(3))) return name;
                tried.Add($"{name}: 閉じない");
            }
            catch (Exception ex) { tried.Add($"{name}: {ex.GetType().Name}: {ex.Message}"); }
        }

        // 閉じないまま残ると、次のステップが、前のダイアログを読む (実機で確認: 結果が 1 段ずつずれた)。強制的に閉じてから、失敗にする
        ForceCloseDialog(dialog);
        throw new AssertFailedException($"ダイアログのボタン {id} で、閉じない。試した方法: " + string.Join(" / ", tried));
    }

    /// <summary>ダイアログ・ウィンドウを、「× で閉じる」操作で、閉じる (WM_CLOSE を PostMessage)。FlaUI の Window.Close() は、閉じるのを待つ間に、約 4 秒かかる (実機で計測) ので、使わない。
    /// ハンドルがない要素は、Window.Close() に戻る。使った方法を、返す。呼んだあとは、WaitModalClosed で、閉じたことを確かめる。</summary>
    public static string CloseWindow(AutomationElement window)
    {
        Target(window);
        var hwnd = Hwnd(window);
        if (hwnd != IntPtr.Zero)
        {
            PostMessage(hwnd, WM_CLOSE, IntPtr.Zero, IntPtr.Zero);
            return "WM_CLOSE";
        }
        window.AsWindow().Close();
        return "Window.Close";
    }

    /// <summary>ダイアログを、強制的に閉じる (WM_CLOSE)。ボタンの押下に失敗したとき、開いたまま残らないように。</summary>
    public static void ForceCloseDialog(AutomationElement dialog)
    {
        var hwnd = Hwnd(dialog);
        if (hwnd != IntPtr.Zero) PostMessage(hwnd, WM_CLOSE, IntPtr.Zero, IntPtr.Zero);
        Thread.Sleep(300);
    }

    /// <summary>MessageBox の、文言 (Static の文字を、連結)。</summary>
    public static string MessageBoxText(AutomationElement box) =>
        string.Join(" | ", box.FindAllDescendants(cf => cf.ByControlType(ControlType.Text)).Select(t => t.Name).Where(n => !string.IsNullOrEmpty(n)));

    /// <summary>MessageBox の、はい / いいえ (OK / キャンセルなら、PressDialogButton で、1 / 2) を押して、閉じるのを待つ。</summary>
    public static string AnswerMessageBox(Window main, AutomationElement box, bool yes) => PressDialogButton(main, box, yes ? 6 : 7);

    /// <summary>ファイルダイアログの、ファイル名の入力欄。「開く」は id 1148、「名前を付けて保存」は id 1001 (ComboBox FileNameControlHost の中)。
    /// Edit を、ControlType だけで探すと、一覧の項目の、読み取り専用の Edit を拾う。</summary>
    public static AutomationElement FileNameEdit(AutomationElement dialog) =>
        new[] { "1148", "1001" }.Select(id => dialog.FindFirstDescendant(cf => cf.ByAutomationId(id).And(cf.ByControlType(ControlType.Edit)))).FirstOrDefault(e => e != null)
        ?? dialog.FindFirstDescendant(cf => cf.ByAutomationId("FileNameControlHost"))?.FindFirstDescendant(cf => cf.ByControlType(ControlType.Edit))
        ?? throw new AssertFailedException("ファイル名の入力欄が、見つからない");

    /// <summary>ファイルダイアログに、パスを入れて、開く / 保存 (accept = true) か、キャンセル (false) を押す。</summary>
    public static string PickFile(Window main, AutomationElement dialog, string path, bool accept = true)
    {
        if (accept) { var edit = FileNameEdit(dialog); Target(edit); edit.Patterns.Value.Pattern.SetValue(path); }
        Thread.Sleep(300);
        return PressDialogButton(main, dialog, accept ? 1 : 2);
    }

    // ---------------------------------------------------------------- 診断

    /// <summary>要素のツリーを、AutomationId / ControlType / Name / ClassName 付きで、文字列にする。Win32 のダイアログは、ツリーが深く・重複することがあるので、深さと、ノード数に、上限を付ける。</summary>
    public static string DumpTree(AutomationElement root, int maxDepth = 12, int maxNodes = 1500)
    {
        var sb = new System.Text.StringBuilder();
        var nodes = 0;
        void Walk(AutomationElement e, int depth)
        {
            if (depth > maxDepth || ++nodes > maxNodes)
            {
                if (nodes == maxNodes + 1) sb.AppendLine($"... (上限: 深さ {maxDepth} / {maxNodes} ノード)");
                return;
            }

            string P(Func<string?> f) { try { return f() ?? ""; } catch (Exception) { return "?"; } }
            sb.AppendLine($"{new string(' ', depth * 2)}[{P(() => e.Properties.ControlType.ValueOrDefault.ToString())}] id='{P(() => e.Properties.AutomationId.ValueOrDefault)}' name='{P(() => e.Properties.Name.ValueOrDefault)}' class='{P(() => e.Properties.ClassName.ValueOrDefault)}'");
            AutomationElement[] kids;
            try { kids = e.FindAllChildren(); } catch (Exception) { return; }
            foreach (var k in kids) Walk(k, depth + 1);
        }

        Walk(root, 0);
        return sb.ToString();
    }

    /// <summary>ウィンドウ (ダイアログ) の、スクリーンショットを、ui-screenshots に残す (<名前>-window.png)。</summary>
    public static void Shot(AutomationElement window, string name) => Screenshots.Save(window, name);
}
'''

SHOTS_CS = '''using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;

namespace __NS__.UITests;

/// <summary>
/// テストのプロセスを、DPI 対応 (Per-Monitor V2) にする。アセンブリの読み込み時に、1 回だけ (ウィンドウや UI Automation を使う前)。
/// 非対応のままだと、UI Automation の矩形が縮小されて、スクリーンショットの右下が切れる。
/// </summary>
internal static class DpiAwareness
{
    [DllImport("user32.dll")] private static extern bool SetProcessDpiAwarenessContext(IntPtr value);

    [ModuleInitializer]
    internal static void Enable()
    {
        try
        {
            SetProcessDpiAwarenessContext(new IntPtr(-4));   // DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2。すでに決まっていれば、失敗するだけ
        }
        catch (Exception)
        {
        }
    }
}

/// <summary>
/// ウィンドウのスクリーンショットを、PNG で保存する (WSL の Claude が、画像として読める)。
/// PrintWindow (ウィンドウ自身に描かせる) を使う: 別のデスクトップでは、画面のコピーが、黒くなる。
/// (WPF は、ハードウェアアクセラレーションの描画だと、白くなる。ウォッチャーが、別のデスクトップの UI テストの間だけ、ソフトウェアレンダリングにする。)
/// ユーザーのデスクトップで、PrintWindow の結果が、空白 (1 色) だったときは、画面のコピー (FlaUI の Capture) に切り替える。
/// </summary>
internal static class Screenshots
{
    [DllImport("user32.dll")] private static extern bool PrintWindow(IntPtr hwnd, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] private static extern bool GetWindowRect(IntPtr hwnd, out Rect rect);
    [DllImport("user32.dll")] private static extern uint GetDpiForWindow(IntPtr hwnd);
    [DllImport("user32.dll")] private static extern bool IsProcessDPIAware();

    [StructLayout(LayoutKind.Sequential)]
    private struct Rect
    {
        public int Left, Top, Right, Bottom;
    }

    public static string Dir
    {
        get
        {
            var d = Environment.GetEnvironmentVariable("UITEST_SCREENSHOT_DIR");
            if (string.IsNullOrEmpty(d)) d = Path.Combine(AppContext.BaseDirectory, "ui-screenshots");
            return Directory.CreateDirectory(d).FullName;
        }
    }

    public static void Save(FlaUI.Core.AutomationElements.AutomationElement window, string testName)
    {
        var name = string.Concat(testName.Select(c => Path.GetInvalidFileNameChars().Contains(c) ? '_' : c));
        var path = Path.Combine(Dir, name + "-window.png");
        var hwnd = window.Properties.NativeWindowHandle.ValueOrDefault;
        var r = window.BoundingRectangle;
        // UIA の矩形と、ウィンドウ自身の矩形 (GetWindowRect) の、大きいほうに合わせる
        var width = r.Width;
        var height = r.Height;
        if (GetWindowRect(hwnd, out var wr))
        {
            width = Math.Max(width, wr.Right - wr.Left);
            height = Math.Max(height, wr.Bottom - wr.Top);
        }
        // このプロセスが DPI 非対応だと、矩形は、縮小された値で返る (PrintWindow は、実際の大きさで描くので、右下が切れる。実機で確認)。
        // 起動時に DPI 対応にしている (DpiAwareness) が、できなかったときは、対象のウィンドウの DPI で、拡大する。
        var dpi = GetDpiForWindow(hwnd);
        if (dpi > 96 && !IsProcessDPIAware())
        {
            width = (int)Math.Ceiling(width * dpi / 96.0);
            height = (int)Math.Ceiling(height * dpi / 96.0);
        }
        using var bmp = new System.Drawing.Bitmap(Math.Max(1, width), Math.Max(1, height));
        using (var g = System.Drawing.Graphics.FromImage(bmp))
        {
            var hdc = g.GetHdc();
            try { PrintWindow(hwnd, hdc, 2 /* PW_RENDERFULLCONTENT */); }
            finally { g.ReleaseHdc(hdc); }
        }
        if (IsBlank(bmp) && UiNative.DesktopName() == "Default")
        {
            FlaUI.Core.Capturing.Capture.Element(window).ToFile(path);   // ユーザーのデスクトップなら、画面のコピーで、撮れる
            UiTrace.Write("screenshot: PrintWindow was blank; used a screen capture");
            return;
        }
        bmp.Save(path, System.Drawing.Imaging.ImageFormat.Png);
        UiTrace.Write("screenshot: " + path);
    }

    /// <summary>格子状に、点を取って、すべて同じ色なら、空白とみなす。</summary>
    private static bool IsBlank(System.Drawing.Bitmap bmp)
    {
        var first = bmp.GetPixel(0, 0);
        for (var x = 0; x < bmp.Width; x += Math.Max(1, bmp.Width / 10))
        {
            for (var y = 0; y < bmp.Height; y += Math.Max(1, bmp.Height / 10))
            {
                if (bmp.GetPixel(x, y) != first) return false;
            }
        }
        return true;
    }
}
'''


TESTS_WPF_CS = '''using FlaUI.Core.AutomationElements;
using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace __NS__.UITests;

/// <summary>ひな形の UI テスト (WPF の標準の View: NameTextBox / GreetingText / ClearButton)。画面に合わせて、書き換える。</summary>
[TestClass]
public class MainWindowUiTests : UiTestBase
{
    [TestMethod]
    public void MainWindow_Opens_WithTitle()
    {
        Assert.IsFalse(string.IsNullOrEmpty(MainWindow.Title));
    }

    [TestMethod]
    public void Greeting_NameEntered_ShowsGreeting()
    {
        var name = Find("NameTextBox");
        UiDialogs.SetText(name, "太郎");   // 別のデスクトップでも速い (LegacyIAccessible。使えなければ ValuePattern)

        Assert.IsTrue(WaitFor(() => Find("GreetingText").Name == "こんにちは、太郎 さん"),
            "挨拶が、変わらない: " + Find("GreetingText").Name);
    }

    [TestMethod]
    public void ClearButton_Invoked_ClearsName()
    {
        var name = Find("NameTextBox");
        UiDialogs.SetText(name, "太郎");
        Assert.IsTrue(WaitFor(() => Find("ClearButton").IsEnabled), "クリアボタンが、有効にならない");

        UiDialogs.Click(Find("ClearButton"));   // WinForms / MFC は BM_CLICK、WPF は DoDefaultAction (どちらも速い。UIA の Invoke は、別のデスクトップで約 2 秒かかる)

        Assert.IsTrue(WaitFor(() => string.IsNullOrEmpty(name.AsTextBox().Text)), "クリアしても、入力欄が空にならない");
    }__FAKE_TESTS__
}
'''

TESTS_WINFORMS_CS = '''using FlaUI.Core.AutomationElements;
using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace __NS__.UITests;

/// <summary>ひな形の UI テスト (WinForms の標準の Form: NameTextBox / GreetingLabel / ClearButton。AutomationId は、コントロールの Name)。画面に合わせて、書き換える。</summary>
[TestClass]
public class MainWindowUiTests : UiTestBase
{
    [TestMethod]
    public void MainWindow_Opens_WithTitle()
    {
        Assert.IsFalse(string.IsNullOrEmpty(MainWindow.Title));
    }

    [TestMethod]
    public void Greeting_NameEntered_ShowsGreeting()
    {
        var name = Find("NameTextBox");
        UiDialogs.SetText(name, "太郎");   // 別のデスクトップでも速い (LegacyIAccessible。使えなければ ValuePattern)

        Assert.IsTrue(WaitFor(() => Find("GreetingLabel").Name == "こんにちは、太郎 さん"),
            "挨拶が、変わらない: " + Find("GreetingLabel").Name);
    }

    [TestMethod]
    public void ClearButton_Invoked_ClearsName()
    {
        var name = Find("NameTextBox");
        UiDialogs.SetText(name, "太郎");
        Assert.IsTrue(WaitFor(() => Find("ClearButton").IsEnabled), "クリアボタンが、有効にならない");

        UiDialogs.Click(Find("ClearButton"));   // WinForms / MFC は BM_CLICK、WPF は DoDefaultAction (どちらも速い。UIA の Invoke は、別のデスクトップで約 2 秒かかる)

        Assert.IsTrue(WaitFor(() => string.IsNullOrEmpty(name.AsTextBox().Text)), "クリアしても、入力欄が空にならない");
    }__FAKE_TESTS__
}
'''

FAKE_TESTS_WINFORMS = '''

    // シナリオ (状態の再現)。[FakeScreen] の間だけ、メイン画面に、シナリオの初期状態が当たる。
    [TestMethod, FakeScreen("Main", "NameEntered")]
    public void FakeScreen_NameEntered_ShowsGreetingAndEnablesClear()
    {
        Assert.IsTrue(WaitFor(() => Find("GreetingLabel").Name == "こんにちは、太郎 さん"),
            "挨拶が、出ない: " + Find("GreetingLabel").Name);
        Assert.IsTrue(Find("ClearButton").IsEnabled, "クリアボタンが、有効でない");
    }'''

# 誤りの欄 (NameErrorLabel) が、Designer にあるときだけ足す (v2.118.0 より前に作った Form には、ない)
FAKE_TESTS_WINFORMS_ERROR = '''

    [TestMethod, FakeScreen("Main", "InvalidName")]
    public void FakeScreen_InvalidName_ShowsTheErrorText()
    {
        Assert.IsTrue(WaitFor(() => Find("NameErrorLabel").Name == "名前は 20 文字以内で入力してください"),
            "誤りの文章が、出ない: " + Find("NameErrorLabel").Name);
    }'''

FAKE_TESTS_WPF = '''

    // シナリオ (状態の再現)。[FakeScreen] の間だけ、メイン画面に、シナリオの初期状態が当たる。
    [TestMethod, FakeScreen("Main", "InvalidName")]
    public void FakeScreen_InvalidName_ShowsTheErrorText()
    {
        Assert.IsTrue(WaitFor(() => Find("NameErrorText").Name == "名前は 20 文字以内で入力してください"),
            "誤りの文章が、出ない: " + Find("NameErrorText").Name);
    }'''

TESTS_MFC_CS = '''using FlaUI.Core.AutomationElements;
using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace __NS__.UITests;

/// <summary>
/// ひな形の UI テスト (MFC の標準のダイアログ: IDC_NAME_EDIT / IDC_GREETING_TEXT / IDC_CLEAR_BUTTON)。画面に合わせて、書き換える。
/// MFC では、コントロールの ID (Resource.h の数値) が、AutomationId。
/// </summary>
[TestClass]
public class MainWindowUiTests : UiTestBase
{
    private const string NameEdit = "__ID_NAME__";        // IDC_NAME_EDIT
    private const string GreetingText = "__ID_GREETING__"; // IDC_GREETING_TEXT
    private const string ClearButton = "__ID_CLEAR__";    // IDC_CLEAR_BUTTON

    [TestMethod]
    public void MainWindow_Opens_WithTitle()
    {
        Assert.IsFalse(string.IsNullOrEmpty(MainWindow.Title));
    }

    [TestMethod]
    public void Greeting_NameEntered_ShowsGreeting()
    {
        var name = Find(NameEdit);
        UiDialogs.SetText(name, "太郎");   // 別のデスクトップでも速い (LegacyIAccessible。使えなければ ValuePattern)

        Assert.IsTrue(WaitFor(() => Find(GreetingText).Name == "こんにちは、太郎 さん"),
            "挨拶が、変わらない: " + Find(GreetingText).Name);
    }

    [TestMethod]
    public void ClearButton_Invoked_ClearsName()
    {
        var name = Find(NameEdit);
        UiDialogs.SetText(name, "太郎");
        Assert.IsTrue(WaitFor(() => Find(ClearButton).IsEnabled), "クリアボタンが、有効にならない");

        UiDialogs.Click(Find(ClearButton));   // MFC のボタンは、BM_CLICK で押す (UiDialogs)

        Assert.IsTrue(WaitFor(() => string.IsNullOrEmpty(name.AsTextBox().Text)), "クリアしても、入力欄が空にならない");
    }__FAKE_TESTS__
}
'''

FAKE_TESTS_MFC = '''

    // シナリオ (状態の再現)。[FakeScreen] の間だけ、メイン画面に、シナリオの初期状態が当たる。
    [TestMethod, FakeScreen("Main", "InvalidName")]
    public void FakeScreen_InvalidName_ShowsTheErrorText()
    {
        Assert.IsTrue(WaitFor(() => Find("__ID_ERROR__").Name == "名前は 20 文字以内で入力してください"),
            "誤りの文章が、出ない: " + Find("__ID_ERROR__").Name);
    }'''

TESTS_GENERIC_CS = '''using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace __NS__.UITests;

/// <summary>
/// ひな形の UI テスト。ウィンドウが開くことだけを、確かめる。画面に合わせて、テストを足す。
///  - WPF: 操作したいコントロールに、AutomationProperties.AutomationId を付ける。Find("Id") で探し、
///    UiDialogs.SetText(el, "...") / UiDialogs.Click(el) で操作する (別のデスクトップでは、UIA の ValuePattern / InvokePattern は、約 2 秒遅い。SetText は LegacyIAccessible を先に使う)。
///  - WinForms: 操作したいコントロールに、Name を付ける (Name が、AutomationId になる)。使い方は、WPF と同じ。
///  - MFC: コントロールの ID (リソースの ID の数値。IDOK = "1"、IDCANCEL = "2") が、AutomationId。IDC_STATIC は、ID で探せない (Name = 表示の文字)。
/// </summary>
[TestClass]
public class MainWindowUiTests : UiTestBase
{
    [TestMethod]
    public void MainWindow_Opens_WithTitle()
    {
        Assert.IsFalse(string.IsNullOrEmpty(MainWindow.Title));
    }
}
'''


# ------------------------------------------------------------------ ソリューションの読み取り
def project_paths(sln_path):
    text = open(sln_path, encoding='utf-8-sig').read()
    if sln_path.lower().endswith('.slnx'):
        items = [(m.group(1), 'DefaultStartup="true"' in m.group(0))
                 for m in re.finditer(r'<Project\s+[^>]*?Path="([^"]+\.(?:csproj|vcxproj))"[^>]*/?>', text, re.I)]
    else:
        items = [(m.group(1), False) for m in re.finditer(r'Project\("\{[^}]+\}"\)\s*=\s*"[^"]*"\s*,\s*"([^"]+\.(?:csproj|vcxproj))"', text, re.I)]
    return [(p.replace('\\', '/'), start) for p, start in items]


def classify(sln_dir, rel):
    """('wpf' | 'winforms' | 'cpp' | None, 名前, TFM)"""
    path = os.path.join(sln_dir, *rel.split('/'))
    name = os.path.splitext(os.path.basename(rel))[0]
    if not os.path.isfile(path):
        return None, name, None
    text = open(path, encoding='utf-8-sig', errors='replace').read()
    if rel.lower().endswith('.csproj'):
        if re.search(r'<UseWPF>\s*true\s*</UseWPF>', text, re.I) and re.search(r'<OutputType>\s*(Win)?Exe\s*</OutputType>', text, re.I):
            tfm = re.search(r'<TargetFramework>([^<]+)</TargetFramework>', text)
            return 'wpf', name, tfm.group(1) if tfm else None
        if re.search(r'<UseWindowsForms>\s*true\s*</UseWindowsForms>', text, re.I) and re.search(r'<OutputType>\s*(Win)?Exe\s*</OutputType>', text, re.I):
            tfm = re.search(r'<TargetFramework>([^<]+)</TargetFramework>', text)
            return 'winforms', name, tfm.group(1) if tfm else None
        return None, name, None
    if re.search(r'<ConfigurationType>\s*Application\s*</ConfigurationType>', text):
        return 'cpp', name, None
    return None, name, None


def choose_app(sln_dir, sln_path, app_arg):
    projs = [(rel, start, *classify(sln_dir, rel)) for rel, start in project_paths(sln_path)]
    apps = [p for p in projs if p[2] and not re.search(r'(Tests?|UITests)$', p[3])]
    if app_arg:
        for p in apps:
            if p[3] == app_arg:
                return p
        die(f'--app {app_arg} が、アプリ (WPF / WinForms の exe / C++ の Application) として見つからない。候補: {", ".join(p[3] for p in apps) or "なし"}')
    if not apps:
        die('UI テストの対象にできるアプリ (WPF / WinForms の exe / C++ の Application) が、ソリューションにない')
    started = [p for p in apps if p[1]]
    if started:
        return started[0]
    dotnet_gui = [p for p in apps if p[2] in ('wpf', 'winforms')]
    return (dotnet_gui or apps)[0]


PREVIEW_CS = '''using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace __NS__.UITests;

/// <summary>目視確認 (プレビュー) 用のテスト。アサーションは、置かない: 画面を、見せたい状態にして、HoldForViewing を呼ぶだけ。
/// UI テストは、いつもは、裏 (別のデスクトップ) で実行する。見たいときだけ、次のように、ユーザーのデスクトップに出す:
///   uitest_once.sh "$PWD" --filter "TestCategory=Preview" --preview        (60 秒。--preview 120 で、120 秒。ウィンドウを閉じると、早く終わる)
/// 画面 (ダイアログなど) を足したら、その画面を開くプレビューを、ここに足す (/ui-test-first)。HoldForViewing の前に、Snap("名前") で、Claude 用の画像も残せる。
/// 通常の実行 (--preview なし) では、HoldForViewing が、すぐ戻るので、速い。
/// </summary>
[TestClass]
public class PreviewUiTests : UiTestBase
{
    [TestMethod]
    [TestCategory("Preview")]
    public void Preview_MainWindow()
    {
        Snap("preview-main");
        HoldForViewing("メインウィンドウ");
    }
}
'''


def settings_text(kind):
    # フレームワークごとの違いは、ウォッチャーでなく、このファイルが持つ (WPF のメニューのポップアップは、別のデスクトップで開かない: DESIGN 4.36)
    desktop = 'visible' if kind == 'wpf' else 'separate'
    why = ('WPF のメニューのポップアップは、別のデスクトップでは、開かない (実機で確認)。メニューを使わなければ、separate でよい'
           if kind == 'wpf' else 'ウィンドウが画面に出ず、PC を普通に使える。目で確かめたいときは、uitest_once.sh --visible')
    return (f'# UI テストの既定 (ウォッチャーが読む)。1 回ごとの指定 (uitest_once.sh --visible / --separate) が、これより優先される。\n'
            f'# desktop: visible = ユーザーのデスクトップ (実行中は、PC に触らない) / separate (または invisible) = 別のデスクトップ\n'
            f'# {why}\n'
            f'desktop={desktop}\n'
            f'# slowmo: 操作の間の待ち (ミリ秒)。目で確かめるときだけ (例: 800)\n'
            f'slowmo=0\n'
            f'# model: アプリが使う Model (リポジトリなど。データベース・API の違いを隠すもの) を、fake (メモリ上の実装。速く、安定) にするか、real (本物) にするか。\n'
            f'# UI テストが、環境変数 APP_MODEL として、アプリに渡す (アプリの、組み立てる場所が、読む)。結合のときだけ、real。環境変数 UITEST_MODEL が、これより優先される\n'
            f'model=fake\n'
            f'# fake_screens: シナリオ (状態の再現) を当てる画面 (画面名のカンマ区切り。画面名:シナリオ名 も可。例: Main:InvalidName)。空 = すべて本物。\n'
            f'# UI テストが、環境変数 APP_FAKE_SCREENS として、アプリに渡す (アプリは、Debug のときだけ読む)。環境変数 UITEST_FAKE_SCREENS が、これより優先される。\n'
            f'fake_screens=\n'
            f'# timeout: ウォッチャーが、このプロジェクトの UI テストを強制終了するまでの時間 (秒。既定 600)。UI テストが多い、重いときは、書く。1 回だけなら、uitest_once.sh --ui-timeout\n'
            f'# timeout=1800\n')


def fill(t, **kv):
    for k, v in kv.items():
        t = t.replace(f'__{k}__', v)
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dir')
    ap.add_argument('--app')
    ap.add_argument('--namespace')
    ap.add_argument('--tfm')
    ap.add_argument('--flaui-version', default=FLAUI_VER)
    ap.add_argument('--mstest-version')
    ap.add_argument('--testsdk-version')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--refresh-support-files', action='store_true', help='すでにある <アプリ名>.UITests の、UiTestBase.cs / AppLocator.cs / Screenshots.cs / UiNative.cs / UiDialogs.cs を、最新のひな形で上書きする (テストの本体 MainWindowUiTests.cs は、触らない)。CLAUDE.md の節も、更新する')
    ap.add_argument('--refresh-claude-md', action='store_true', help='すでにある <アプリ名>.UITests は、そのままにして、CLAUDE.md の「UI テスト (FlaUI)」の節だけを、最新にする')
    a = ap.parse_args()

    AP = load_ap()
    sln_dir = os.path.abspath(a.dir)
    if not os.path.isdir(sln_dir):
        die(f'フォルダがない: {a.dir}')
    sln = AP.find_solution(sln_dir)
    rel, _start, kind, app, app_tfm = choose_app(sln_dir, sln, a.app)
    ui = app + '.UITests'
    if a.refresh_claude_md:
        print(update_claude_md(sln_dir, ui, app, refresh=True))
        return
    if a.refresh_support_files:
        if not os.path.isdir(os.path.join(sln_dir, ui)):
            die(f'{ui} がない (先に、add_ui_tests.py で足す)')
        ns0 = a.namespace or AP.type_prefix(app)
        kv0 = dict(NS=ns0, APP=app, TFM='', SDK='', MSTEST='', FLAUI='')
        sup = {f'{ui}/UiTestBase.cs': fill(BASE_CS, **kv0), f'{ui}/AppLocator.cs': fill(LOCATOR_CS, **kv0),
               f'{ui}/Screenshots.cs': fill(SHOTS_CS, **kv0), f'{ui}/UiNative.cs': fill(NATIVE_CS, **kv0),
               f'{ui}/UiDialogs.cs': fill(DIALOGS_CS, **kv0)}
        settings_rel = f'{ui}/uitest.settings'
        settings_new = not os.path.exists(os.path.join(sln_dir, settings_rel))   # 既存の設定 (利用者の選択) は、上書きしない
        for r in sup:
            print(f'  ~ {r}')
        if settings_new:
            print(f'  + {settings_rel} (desktop={"visible" if kind == "wpf" else "separate"})')
        preview_rel = f'{ui}/PreviewUiTests.cs'
        preview_new = not os.path.exists(os.path.join(sln_dir, preview_rel))   # 既存のテスト (利用者が足したプレビュー) は、上書きしない
        if preview_new:
            print(f'  + {preview_rel}')
        if a.dry_run:
            print('(dry-run: 何も書いていない)')
            return
        if settings_new:
            sup[settings_rel] = settings_text(kind)
        if preview_new:
            sup[preview_rel] = fill(PREVIEW_CS, **kv0)
        AP.write_files(sln_dir, sup)
        print(update_claude_md(sln_dir, ui, app, refresh=True))
        print('完了。テストの本体 (MainWindowUiTests.cs) は、変えていない。')
        return
    if os.path.exists(os.path.join(sln_dir, ui)):
        die(f'すでに存在する: {ui} (何も書いていない)', 3)
    for v in (a.flaui_version, a.mstest_version or AP.MSTEST_VER, a.testsdk_version or AP.TESTSDK_VER):
        if not re.match(r'^[0-9][0-9A-Za-z.+-]{0,63}$', v):
            die(f'バージョンが不正: {v}')
    ns = a.namespace or AP.type_prefix(app)
    if not all(re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', x) for x in ns.split('.')):
        die(f'名前空間が不正: {ns}')
    tfm = AP.windows_tfm(a.tfm or (app_tfm.replace('-windows', '') if app_tfm else AP.DEFAULT_TFM))
    if not re.match(r'^net\d+\.\d+-windows$', tfm):
        die(f'TFM が不正: {tfm}')

    # ひな形の View (標準) かを、調べる (NameTextBox / GreetingText / ClearButton の AutomationId)
    standard = False
    fake_winforms = ''
    fake_wpf = ''
    if kind == 'wpf':
        xaml = os.path.join(sln_dir, app, 'Views', 'MainWindow.xaml')
        if os.path.isfile(xaml):
            t = open(xaml, encoding='utf-8-sig').read()
            standard = all(f'AutomationId="{i}"' in t for i in ('NameTextBox', 'GreetingText', 'ClearButton'))
            # ひな形のシナリオの切り替え (DebugScenarios.cs。旧名 ScenarioSelector.cs・ScreenModelSelector.cs も) と、誤りの表示 (NameErrorText) があるときだけ、シナリオの UI テストを足す
            if standard and 'AutomationId="NameErrorText"' in t and has_scenario_selector(os.path.join(sln_dir, app), '.cs'):
                fake_wpf = FAKE_TESTS_WPF
    elif kind == 'winforms':
        designer = os.path.join(sln_dir, app, 'Forms', 'MainForm.Designer.cs')
        if os.path.isfile(designer):
            t = open(designer, encoding='utf-8-sig').read()
            standard = all(f'{i}.Name = "{i}";' in t for i in ('NameTextBox', 'GreetingLabel', 'ClearButton'))
            # ひな形のシナリオの切り替え (DebugScenarios.cs。旧名 ScenarioSelector.cs・ScreenModelSelector.cs も) があるときだけ、シナリオの UI テストを足す
            if standard and has_scenario_selector(os.path.join(sln_dir, app), '.cs'):
                fake_winforms = FAKE_TESTS_WINFORMS
                if 'NameErrorLabel.Name = "NameErrorLabel";' in t:
                    fake_winforms += FAKE_TESTS_WINFORMS_ERROR

    mfc_ids = {}
    if kind == 'cpp':
        # ひな形のダイアログ (IDC_NAME_EDIT / IDC_GREETING_TEXT / IDC_CLEAR_BUTTON) かを、Resource.h の #define で調べる。
        # AutomationId は ID の数値なので、テストに埋め込む。
        proj_dir = os.path.dirname(os.path.join(sln_dir, *rel.split('/')))
        for fn in sorted(os.listdir(proj_dir)):
            if fn.lower() == 'resource.h':
                t = open(os.path.join(proj_dir, fn), encoding='utf-8-sig', errors='replace').read()
                for key, sym in (('NAME', 'IDC_NAME_EDIT'), ('GREETING', 'IDC_GREETING_TEXT'), ('CLEAR', 'IDC_CLEAR_BUTTON')):
                    m = re.search(r'^[ \t]*#[ \t]*define[ \t]+' + sym + r'[ \t]+(\d+)\b', t, re.M)
                    if m:
                        mfc_ids['ID_' + key] = m.group(1)
        standard = len(mfc_ids) == 3
        # シナリオの切り替え (DebugScenarios.h。旧名 ScenarioSelector.h・ScreenModelSelector.h も) と、誤りの表示 (IDC_ERROR_TEXT) が、ひな形にあるときだけ、シナリオの UI テストを足す
        fake_text = ''
        if standard and has_scenario_selector(proj_dir, '.h'):
            for fn in os.listdir(proj_dir):
                if fn.lower() == 'resource.h':
                    t = open(os.path.join(proj_dir, fn), encoding='utf-8-sig', errors='replace').read()
                    m = re.search(r'^[ \t]*#[ \t]*define[ \t]+IDC_ERROR_TEXT[ \t]+(\d+)\b', t, re.M)
                    if m:
                        fake_text = FAKE_TESTS_MFC.replace('__ID_ERROR__', m.group(1))
        mfc_ids['FAKE_TESTS'] = fake_text

    if kind == 'winforms':
        mfc_ids['FAKE_TESTS'] = fake_winforms
    elif kind == 'wpf':
        mfc_ids['FAKE_TESTS'] = fake_wpf
    kv = dict(NS=ns, APP=app, TFM=tfm, SDK=a.testsdk_version or AP.TESTSDK_VER, MSTEST=a.mstest_version or AP.MSTEST_VER, FLAUI=a.flaui_version)
    files = {
        f'{ui}/{ui}.csproj': fill(CSPROJ, **kv),
        f'{ui}/UiTestBase.cs': fill(BASE_CS, **kv),
        f'{ui}/AppLocator.cs': fill(LOCATOR_CS, **kv),
        f'{ui}/Screenshots.cs': fill(SHOTS_CS, **kv),
        f'{ui}/UiNative.cs': fill(NATIVE_CS, **kv),
        f'{ui}/UiDialogs.cs': fill(DIALOGS_CS, **kv),
        f'{ui}/uitest.settings': settings_text(kind),
        f'{ui}/PreviewUiTests.cs': fill(PREVIEW_CS, **kv),
        f'{ui}/MainWindowUiTests.cs': fill((TESTS_MFC_CS if kind == 'cpp' else TESTS_WINFORMS_CS if kind == 'winforms' else TESTS_WPF_CS) if standard else TESTS_GENERIC_CS, **kv, **mfc_ids),
    }
    print(f'ソリューション : {os.path.basename(sln)}')
    print(f'対象のアプリ   : {app} ({"WPF" if kind == "wpf" else "WinForms" if kind == "winforms" else "C++ (MFC など)"}。{rel})')
    print(f'UI テスト      : {ui} (MSTest {kv["MSTEST"]} + FlaUI {kv["FLAUI"]} (UIA3)、{tfm})')
    print(f'ひな形のテスト : {("WPF" if kind == "wpf" else "WinForms" if kind == "winforms" else "MFC") + (" の標準の View" if kind != "cpp" else " の標準のダイアログ") + " (入力 → 挨拶 → クリア)" if standard else "ウィンドウが開くことだけ (画面に合わせて、足す)"}')
    for r in files:
        print(f'  + {r}')
    print(f'  ~ {os.path.basename(sln)} (1 プロジェクトを追加)')
    if kind == 'cpp':
        print('NOTE: C++ のソリューションに、.NET のプロジェクトが加わる (混在)。ウォッチャーは、C++ と .NET の両方をビルドする (docs/DESIGN.md 4.24)。')
    if kind == 'wpf' and not standard:
        print('NOTE: View に AutomationProperties.AutomationId が、見つからない。操作したいコントロールに、付けること (wpf-check の UI002)。')
    if kind == 'winforms' and not standard:
        print('NOTE: 標準の MainForm (NameTextBox / GreetingLabel / ClearButton) ではない。操作したいコントロールに、Name を付けること (Name が AutomationId になる)。')
    if a.dry_run:
        print('NUGET: 初回のビルドで、MSTest と FlaUI を復元する (ホストが nuget.org に届くこと)')
        print('(dry-run: 何も書いていない)')
        return
    AP.write_files(sln_dir, files)
    AP.register(sln, [(ui, AP.new_guid())])
    print(update_claude_md(sln_dir, ui, app))
    print('完了。実行: uitest_once.sh (ウォッチャーの trigger_uitest.flag)。NuGet の復元は、ウォッチャーのビルドが行う。')


def claude_md_section(ui, app):
    # 毎セッション・毎ターン、文脈に入るので、短くしてある。詳しい使い方は、references/ui-tests.md を読ませる (v2.105.0)。
    return f'''## UI テスト (FlaUI)
- `{ui}` (MSTest + FlaUI.UIA3)。`{app}` の exe を、テストごとに起動して、UIA のパターンで操作する。**マウス・キーボードの入力は使わない。**
- **UI テストは、ビルド → テスト (`build_test_once.sh`) の流れには、含めない** (遅い)。**ユーザーが求めたとき**だけ、`uitest_once.sh "$PWD" 900` で、別に実行する (絞るには `--filter "FullyQualifiedName~クラス名"`、制限時間は `--ui-timeout 1800`)。画面を作りながら繰り返すときは、`/ui-test-first`。
- 要素は、**AutomationId** で探す (WPF: `AutomationProperties.AutomationId`。WinForms: コントロールの `Name`。MFC: コントロールの ID の数値)。失敗したときは、`.claude-logs/ui-screenshots/*.png` を、Read ツールで開く。期待値が古いなら、実際の画面を確認して直す (**アサーションを弱めない**)。
- **ダイアログ・メニュー・コンボ・リスト・タブなどは、`UiDialogs` (と、`UiTestBase.OpenModal`) を使う** (自分で `Invoke` / `Select` を、直接呼ばない)。画面の連動の規則は、純粋な関数の単体テストで確かめ、UI テストは、ダイアログごとに、**煙テスト 1 件**。
- 実行するデスクトップは、`{ui}/uitest.settings` の `desktop=visible` / `separate`。WPF のメニューは、別のデスクトップでは開かないので visible (`uitest_once.sh --visible`。古いウォッチャーは、`run_watcher_visible.cmd`)。
- **コントロール別の使い方・目視確認 (プレビュー)・View 側の注意は、`build-test-loop` の `references/ui-tests.md` を、読む。**
'''


def update_claude_md(sln_dir, ui, app, refresh=False):
    p = os.path.join(sln_dir, 'CLAUDE.md')
    if not os.path.isfile(p):
        return 'CLAUDE.md がない (何も更新していない)'
    text = open(p, encoding='utf-8').read()
    sec = claude_md_section(ui, app)
    if '## UI テスト (FlaUI)' in text:
        if not refresh:
            return 'CLAUDE.md は、すでに「UI テスト (FlaUI)」がある (更新するなら --refresh-claude-md)'
        i = text.index('## UI テスト (FlaUI)')
        m = re.search(r'^## ', text[i + 3:], re.M)
        j = i + 3 + m.start() if m else len(text)
        text = text[:i] + sec + ('\n' + text[j:] if m else '')
        note = 'CLAUDE.md の「UI テスト (FlaUI)」を更新した'
    else:
        text = text.rstrip('\n') + '\n\n' + sec
        note = 'CLAUDE.md に「UI テスト (FlaUI)」を追記した'
    with open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    return note


if __name__ == '__main__':
    main()
