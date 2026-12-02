# winforms-check の検査の一覧と、直し方

`SKILL.md` から分けた表。出力に出たコードの行だけ読む: `grep "^| WFD001 " <このSkillのフォルダ>/references/checks.md`。

| コード | 重大度 | 内容 | 直し方 |
|---|---|---|---|
| WFD001 | error | Form のコンストラクターが、`InitializeComponent()` を呼んでいない (コンストラクターがない場合も) | コンストラクターの先頭で、呼ぶ。**画面が空になる (例外も出ない)。** |
| WFD002 | error | `Designer.cs` に、同じ `Name` の文字列が、複数のコントロールにある | `Name` を、役割が分かる別の名前にする (変数名とそろえる)。**FindControl / AutomationId が、曖昧になる。** |
| WFD003 | warning | コントロールの `Name` の文字列が、変数名と違う | `Name` を変数名にそろえる (**UI テストの AutomationId は Name**)。 |
| WFD004 | warning | `Designer.cs` で作ったコントロールが、どの `Controls.Add` / `AddRange` にも入っていない | 親の `Controls.Add` に入れる。**画面に出ない。** (デザイナーで、配置し直すのが確実) |
| WFD005 | warning | UI テストのプロジェクト (`*.UITests`) があるとき、操作するコントロールに `Name` がない | `x.Name = "x";` を足す。**AutomationId が空になり、FlaUI が探せない。** |
| WFD006 | warning | `InitializeComponent()` を、`Designer.cs` 以外に書いている | `*.Designer.cs` に移す (デザイナーが開けなくなる・書き換える)。 |
| WFD007 | warning | `InitializeComponent()` の中に、`if` / `for` / `while` / `switch` / `try` がある | 宣言 (代入と `Add`) だけにする。処理は、コンストラクターの、`InitializeComponent()` のあとに書く。 |
| WFD008 | warning | `Designer.cs` で `CheckBoxes = true` の `ListView` を、`View.Tile` (並べて表示) にしている (そのコントロールの `CheckBoxes` を、コード側で切り替えていない) | **タイルは `CheckBoxes` と両立しない (`NotSupportedException`。未処理だと、例外のダイアログで UI スレッドが止まり、UI テストが固まる)。** タイルのときは、`CheckBoxes = false` にして、戻すときに、元に戻す。 |
| WFT001 | warning | `Application.DoEvents()` を使っている | `async` / `await` に分ける (再入で、状態が壊れる)。 |
| WFT002 | warning | Form / UserControl のコードで、`Thread.Sleep()` を呼んでいる | `await Task.Delay` にする (UI が固まる)。 |
| WFT003 | error | `Control.CheckForIllegalCrossThreadCalls = false` | 外す。別スレッドからは、`Invoke` / `BeginInvoke`、または `async` / `await`。 |
| WFL001 | error | ロジック層・データ層が、WinForms に依存している (`UseWindowsForms` / `-windows` / `System.Windows.Forms` / `System.Drawing` / `MessageBox` など) | UI の処理を、Form / `IView` の実装に移す。ロジックは、`net8.0` などの、Windows 非依存にする。 |
| WFL002 | warning | Presenter / 画面モデル (`Presenters/`・`ScreenModels/` フォルダ、または名前が `Presenter` / `ScreenModel` で終わる型) が、WinForms の型を使っている (`MessageBox` / `Form` / `Control` / `Application` など) | `IDialogService` などの、インターフェースに分ける (テストしにくい)。 |
| WFL003 | error | プロジェクト参照の向きが、層 (アプリ → ロジック → データ) に反する | 参照を逆にするか、共通部分を下の層に移す。 |
| WFL004 | warning | Form のコードで、`new XxxService()` / `Repository` / `Client` / `Provider` / `Gateway` を生成している | コンストラクターで、インターフェースを受け取る (組み立ては、`Program.cs`)。 |
| WFL005 | warning | **Form / Presenter** が、リポジトリ (型名が `Repository` で終わる) を、直接参照している (`new` は WFL004。`Program.cs` は、対象外) | 画面モデルを通す (Form・Presenter は、データ層を直接使わない)。`rules/winforms-view-model.md` の 4 章。 |
| ASY001 | warning | `.Result` / `.Wait()` / `GetAwaiter().GetResult()` で、非同期処理を同期的に待っている | `await` にする (UI スレッドのデッドロック)。 |
| ASY002 | warning | イベントハンドラー (引数に `sender` または `EventArgs`) 以外の `async void` | `Task` を返す。 |
| EXC001 | warning | 空の `catch` | ログを書くか、再スローする。 |
| EXC002 | warning | `catch (Exception ex) { throw ex; }` | `throw;` にする。 |
| NAM001 | warning | `bool` に、`Flag` / `Status` / `Check` という名前を付けている | `IsXxx` / `HasXxx` / `CanXxx` にする。 |
