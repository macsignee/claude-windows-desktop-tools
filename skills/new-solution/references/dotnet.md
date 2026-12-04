# .NET (WPF / WinForms / C# のクラスライブラリ) の作成 (`/new-solution` の詳細)

`SKILL.md` から分けた文書。該当するときに、先に読む。

**C++ とは別の経路** (GoogleTest も、DLL も、`.vcxproj` も、使わない)。生成は、`csharp-test-first` Skill の `add_project.py` を、読み込んで行う (両方とも、配布されていること)。

| 項目 | 内容 |
|---|---|
| 構成 | **View (WPF アプリ) → ViewModel → ロジック → データ。** メインが WPF アプリ (`<フォルダ名>`、`net10.0-windows`)、層が **WPF 非依存のクラスライブラリ** (`net10.0`)。`--layers` の組み合わせで、足す層を決める (`data` / `logic` / `viewmodel`)。`viewmodel` を作らないと、ViewModel は、**アプリの `ViewModels/` フォルダ**に入る (テストできない。テストしたいなら、`viewmodel` を作る) |
| 層の依存 | データ ← ロジック ← ViewModel ← View。上の層は、すぐ下の層を参照する (アプリは、すべての層を参照する) |
| テスト | `--tests mstest`: **層のライブラリごとに** `<名前>.Tests` (MSTest v3)。**View (アプリ) には、作らない。** 層がないと、テスト対象がないので、エラー (層を作るか、`--tests none`) |
| 名前空間 | ルート = フォルダ名 (`--namespace` で変更)。層は `<ルート>.Data` / `.Logic` / `.ViewModels`、テストは `<名前空間>.Tests` |
| MVVM の基底 | **自前の最小実装** (`ObservableObject` / `RelayCommand`。NuGet 不要)。**`ViewModelBase`** (検査の誤りを、`ErrorTexts[欄名]` と `ScreenErrorTexts` にする。XAML は `{Binding ErrorTexts[Name]}`) と `MainMessages` (文章を 1 か所) も付く。**推奨は、CommunityToolkit.Mvvm** (`add-package` で足して、置き換える。規約 `wpf-csharp.md` の 8)。Prism は、使うのは自由だが、推奨しない (`add-package` で入っても、`wpf-check` は、誤検出しない)。**案を示すときに、この行 (`--dry-run` の「MVVM の基底」) も、利用者に見せる** |
| アプリの構成 | **WPF プログラミング規約 3.1 に合わせる:** `App.xaml(.cs)` / `Views/` / `ViewModels/` (`viewmodel` 層がないとき) / `Resources/Styles.xaml` (共通の余白・スタイル。`App.xaml` で結合)。**`DataContext` は、`App.xaml.cs` の `OnStartup` (composition root) で設定する** (`MainWindow` のコードビハインドには、書かない)。画面は `Grid` レイアウト (`Auto` / `*`、`MinWidth` / `MinHeight`)、バインディングは `Mode` を明示 |
| サンプル | `MainWindow` (入力欄・表示・ボタン) と `MainViewModel` (`Name` / `Greeting` / `ClearCommand`)。`viewmodel` と `mstest` を作ると、`MainViewModelTests` (5 件) も付く。**サンプルは、消してよい** |
| 作るファイル | `<名前>.slnx` (構成は書かない。アプリに `DefaultStartup="true"`)、各 `.csproj` (SDK 形式)、薄い `Directory.Build.props` / `Directory.Build.targets` (共通の設定は、外の正本 `msbuild-common` を読む。**質問はしない。** 場所は、環境変数 `MSBUILD_COMMON_DIR` (WSL 側のパス)。あれば**参照型** (薄いファイルだけ。コピーしない。`CLAUDE.md` に「- MSBuild 共通: <パス>」を書き、Windows 側の環境変数の設定を NOTE で示す)、なければ**コピー型** (`build\common\` に、配布用のコピーを置く)。`--common copy|reference`、`--common-dir <パス>` で指定もできる。`Nullable` などは、共通ファイルの `Dotnet.props`。C++ も同じ。すでに `Directory.Build.props` があれば、上書きしない)、`.editorconfig` (C# / XAML の書式。`.claude/rules/csharp-common.md` の「5 C# コーディング規約」と同じ)、`CLAUDE.md` / `.gitignore` / `.gitattributes` |
| 規約 | ユーザー共通の `.claude/rules/csharp-common.md` (C# の共通部分。`.cs` を扱うときに、自動で読み込まれる) と、`wpf-csharp.md` (WPF 固有。`.xaml`、`ViewModels/` `Views/` の下、`*ViewModel*.cs`) / `winforms-csharp.md` (WinForms 固有。`*.Designer.cs`、`Forms/` の下) と `winforms-view-model.md` (画面モデル。`ScreenModels/`、`*ScreenModel*.cs`)。`install.sh` が配る (`install.sh --rules-only`) |
| 追加の引数 | `--tfm` (既定は最新の LTS の `net10.0`。質問しない。STS (`net11.0` など) や古い版は、ここで明示する。例: `net8.0`)、`--mstest-version` / `--testsdk-version` (既定は、実在を確認した版。新しい版は、`add-package` の `nuget versions` で確認して指定) |
| 使えない引数 | `--layer-kind` / `--gtest` / `--gtest-from` / `--toolset` (C++ 用。指定するとエラー)。`--tests gtest` もエラー |

- **NuGet の復元は、ウォッチャーのビルド (`/restore`) が行う。** ホストが nuget.org に届く必要がある。MSTest の参照が、初回のビルドで、取得される。
- 作成のあとの **ベースライン確認は、`build-test-loop` で `PASSED`** (テストなしなら、`auto-build` で `SUCCESS`)。GoogleTest の仕上げ (下の 5.) は、**ない**。
- **`wpf-check` (WinForms は `winforms-check`) を実行して、指摘がないこと**を、確認してよい (生成物は、指摘が出ないように作ってある。出たら、生成の誤り)。
- 最初に、Visual Studio で `.slnx` を開いて、問題がないか確認してもらうとよい (`DefaultStartup` で、アプリが、スタートアッププロジェクトになる。`.vs/` の個人の設定が、あれば、そちらが優先される)。
