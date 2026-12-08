---
name: new-solution
description: カレントのフォルダに、フォルダ名と同名の .slnx と、メインのプロジェクト (MFC (SDI / MDI / ダイアログベース) / Win32 / コンソール / DLL / 静的ライブラリ / WPF (MVVM)) を作る。層 (C++ はロジック・データの DLL または静的ライブラリ、WPF は ViewModel・ロジック・データのクラスライブラリ) を作るか、テスト (C++ は GoogleTest、WPF は MSTest) を導入するかを、それぞれ指定できる (引数、仕様書の構成案 --spec、または質問)。GoogleTest は、vcpkg (既定) か、ホスト側で取得したソースのビルド (source)。テストは、あとから後付けもできる (--tests gtest / --tests mstest の再実行)。「新しいプロジェクトを始めたい」「ソリューションを作りたい」「テストを導入したい」という依頼で使う。
argument-hint: "[--ui-tests none|flaui] [--type wpf|winforms|csharp-dll|mfc|mfc-mdi|mfc-dialog|win32|console|dll|lib] [--layers none|logic|data|logic,data|viewmodel を含む組み合わせ (wpf)] [--tests none|gtest|mstest] [--layer-kind dll|lib|mfc-lib|mfc-ext-dll|mfc-std-dll] [--gtest auto|vcpkg|source] [--tfm net10.0] [--spec <仕様書>]"
disable-model-invocation: true
---

# 新しいソリューションを作る (/new-solution)

**新規プロジェクトでは、仕様が先でもよい:** (別リポジトリ `claude-spec-workflow` の) `/brainstorm` → `/update-from-ideas` で、仕様書を固めると、`/update-from-ideas` が、**構成案** (メインの種類・層・テスト・名前空間) を、仕様書に書き、このコマンドの引数を、提案する。
**`--spec <仕様書>` で、その構成案を読み込める。** 器が先でも、よい。構成案のキーは、`メインの種類` / `層` / `層の種類` / `テスト` / `名前空間` / `UIテスト` (`none` | `flaui`) / `TFM` (.NET のみ)。
**新規作成のとき、`--spec` は、仕様書の内容も、ソリューションへ取り込む** (`scripts/spec_import.py`):
- 仕様書と、その `元:` のメモを、`docs/specs/`・`docs/ideas/` に置く (すでにそこにあれば、そのまま。既存のファイルは、上書きしない)。
- 仕様書の「具体例」「境界値と異常系」の表から、**テストケースの種 `docs/specs/<名前>.cases.md`** を作る (`- [ ] E1: 入力 → 期待` / `- [ ] B1: ケース → 振る舞い`。仕様書が形式 2 (`- 形式: 2`) なら、E / B ではなく `- [ ] AC-n: ...`。未対応の版・構造の誤りは、何も作らずに `BAD_SPEC:` で止まる)。**テストコードではない。** `/add-feature` の計画が、これを、テスト名・入力・期待値に確定する。
- `CLAUDE.md` に、「## 仕様書」の節 (仕様書とケースの種へのリンク) を足す。
`--dry-run` では、取り込む予定のファイルだけを示す。

カレントのフォルダを、ソリューションにする。**フォルダ名が、ソリューション名・メインのプロジェクト名**になる (例: `MFCTDDTest` → `MFCTDDTest.slnx`、`MFCTDDTest/MFCTDDTest.vcxproj`)。

**軸を、別々に決める。**

| 軸 | 引数 | 値 |
|---|---|---|
| メインの種類 | `--type` | **`wpf` (WPF、MVVM。.NET)** / **`winforms` (WinForms、画面モデル。.NET)** / **`csharp-dll` (C# のクラスライブラリ。.NET。画面なし)** / `mfc` (MFC SDI) / `mfc-mdi` (MFC MDI) / `mfc-dialog` (MFC ダイアログベース) / `win32` (Win32 デスクトップ) / `console` / `dll` / `lib` (静的ライブラリ) |
| 層 | `--layers` | `none` / `logic` / `data` / `logic,data` (既定の名前: `LogicLayer` / `DataLayer`)。**`wpf` のときは、`viewmodel` (既定の名前 `ViewModels`) も、組み合わせられる** (例: `data,logic,viewmodel`)。名前は、`logic:OrderLogic,data:OrderData` のように指定できる。**`wpf` は、`SampleApp.Domain` のように、`.` を含む名前もよい** (規約 3.2 の `Presentation` / `Application` / `Domain` / `Infrastructure`。`wpf-check` が、標準の依存で検査する) |
| 層の種類 | `--layer-kind` | **既定は、メインが MFC (`mfc`・`mfc-mdi`・`mfc-dialog`。MFC 三層) のとき `mfc-ext-dll` (MFC 拡張 DLL)、MFC でないメインのとき `dll` (通常の DLL)** (v2.116.0。`cpp-test-first` の `DLL-LAYOUT.md` の MFC 三層の設計)。標準 DLL (`mfc-std-dll`) や通常の DLL (`dll`) にしたいときは、**明示して指定する**。`dll` (通常の DLL) / `lib` (静的ライブラリ。公開マクロなし) / `mfc-lib` (**MFC の静的ライブラリ**。`StaticLibrary`、共有 MFC (`UseOfMfc=Dynamic`)、`pch.h`。公開マクロ・`dllmain` なし。**メインが MFC のときだけ**。使う側の MFC の exe・MFC 標準 DLL・テスト exe も `UseOfMfc=Dynamic`) / `mfc-ext-dll` (MFC 拡張 DLL。MFC の型・シリアライズを持ち込む層。**メインが MFC のときだけ**) / `mfc-std-dll` (MFC 標準 DLL。共有 MFC。`CWinApp` 派生の `theApp`、エクスポート関数の先頭に `AFX_MANAGE_STATE`。**メインは何でもよい**。どちらも `cpp-test-first` の `DLL-LAYOUT.md`)。全部の層に、同じ種類 |
| テスト | `--tests` | `none` / `gtest` (C++: 作った各 DLL / ライブラリに、`<名前>Test` と GoogleTest) / **`mstest` (WPF: 作った各クラスライブラリに、`<名前>.Tests` と MSTest)** |
| GoogleTest の入れ方 | `--gtest` | `auto` (既定。**vcpkg**) / `vcpkg` / `source` (旧 NuGet 方式 (`nuget`) は、v2.31.0 で廃止) (下の「GoogleTest」の節 → `references/gtest.md`) |
| UI テスト | `--ui-tests` | `none` (既定) / **`flaui` (WPF / WinForms と、MFC などの C++ の GUI アプリ: `<アプリ名>.UITests` (MSTest + FlaUI) を足す)**。画面を、自動で操作して確かめたいときだけ。**ビルド → テストの流れには、含めず、ユーザーが求めたときだけ、別に実行する** (ウォッチャーの `trigger_uitest.flag`、`build-test-loop` の `uitest_once.sh`。画面をプロンプトで作りながら、UI テストを先に書いて繰り返すときは、`/ui-test-first`)。通常のテストには、含まれない。作成と同時に指定でき、**すでにあるソリューションに、後付けもできる** (`--ui-tests flaui` だけを指定)。書き方は、`build-test-loop` の `references/ui-tests.md` |
| プラットフォーム | `--platforms` | **C++ のときだけ。** `x64` (**既定。質問しない**) / `x64,Win32` (ウィザードと同じ 4 構成。`.slnx` は x64 と x86) / `Win32` (x86 は別名)。**.NET に指定すると、エラー。** Win32 でビルドするには、ウォッチャーを `run_watcher.cmd <フォルダ> "" Win32` で起動する (引数なしは x64)。**あとから足すのは、`/add-project platform Win32`** (すでにあるソリューション用)。層・テストを、あとから足すときは、そのソリューションのプラットフォームに、そろう |

- **`winforms` (WinForms、画面モデル):** WPF と同じ経路 (SDK 形式の `.csproj`、`.slnx`、MSTest)。メインは WinForms アプリ (`net10.0-windows`、`UseWindowsForms`、`.slnx` の `DefaultStartup`)。**層は `data` / `logic` だけ** (`viewmodel` はエラー)。**画面モデル:** `Form` (`MainForm`) は、`IMainScreenModel` の状態を表示し、操作を呼ぶだけ (`Bind` で結ぶ。コンストラクターは引数なしで、デザイナーが開ける)。**状態と規則は `MainScreenModel`** が持つ (WinForms の型を使わない。検査は `Validate()` (.NET 標準の `ValidationResult`) と `IsValid`、文章は `MainMessages` に 1 か所)。`IMainScreenModel` / `MainScreenModel` は、**ロジック層があればそこの `ScreenModels/`** (`--tests mstest` で `MainScreenModelTests` の 7 件が付く)、なければ**アプリの `ScreenModels/` フォルダ** (テストできる。下)。**データ層には `RepositoryException` (ユーザー向けの文章を持つ例外。WPF のソリューションにも付く) と、そのテストが付く。**`Program.cs` が composition root (`Form` と画面モデルを作って結ぶ)。`MainForm.Designer.cs` は、VS のデザイナーの形 (コントロールに `Name` を付ける = UI Automation の `AutomationId`)。**`Form` (View) は、テストしない。** **ロジック層がないとき (`--layers none` / `data`) は、`--tests mstest` で、`<アプリ名>.Tests` が作られ、アプリの `ScreenModels/` をテストする** (アプリを参照するので、TFM はアプリと同じ `net10.0-windows`。名前空間は `<ルート>.ScreenModels.Tests`。`Info` クラスがないので、ベースラインは `MainScreenModelTests` の 7 件)。**後付けの `--tests mstest` も、同じ** (WPF のアプリは、対象外のまま)。**`--ui-tests flaui` が使える** (`<アプリ名>.UITests`。UIA3。`AutomationId` は、コントロールの `Name`。標準の `MainForm` なら、入力 → 挨拶 → クリアのテストが付く。操作したいコントロールには、`Name` を付ける)。層の有無に関係なく使える (FlaUI は、アプリを参照せず、exe を起動して操作するため)。`CLAUDE.md` は、`winforms-check` と、規約 `winforms-csharp.md` を指す。**生成物は、`winforms-check` で、指摘 0 件** (出たら、生成の誤り)。
- **`csharp-dll` (C# のクラスライブラリ):** WPF と同じ経路 (SDK 形式の `.csproj`、`.slnx`、MSTest、NuGet の復元はビルドが行う)。**メイン自身がクラスライブラリで、テスト (`<メイン>.Tests`) の対象**になる (層がなくても、`--tests mstest` が使える)。`--layers` は `data` / `logic` だけ (`viewmodel` はエラー)。メインは、すべての層を参照する。`DefaultStartup` はない (exe がない)。`--ui-tests` は、エラー。`CLAUDE.md` は、`wpf-check` を挙げず、C# の規約 (`csharp-common.md`) を指す。
- 層とテストは、独立。`--layers logic,data --tests none` (層だけ、テストなし)、`--layers none --tests none` (メインだけ)、などができる。
- **`--tests gtest` は、テスト対象 (DLL / 静的ライブラリ) が必要。** メインが exe で `--layers none` の組み合わせは、エラー (層を作るか、`--tests none` にする)。メインが dll / lib なら、メイン自身がテスト対象になる。
- **層の名前は、既定のままでよい** (変更は、作成後にもできる。`DLL-LAYOUT.md` の「層の名前を、あとから変えるとき」)。作成時に指定するのは、ユーザーが望んだときだけ。

引数 (`$ARGUMENTS`) で指定された項目は、質問しない。**省略した項目は、質問する。特に `--tests` は、省略されたら、必ず質問する (黙って既定にしない)。**

## .NET (`--type wpf` / `winforms` / `csharp-dll` のとき)
**C++ とは別の経路** (GoogleTest・DLL・`.vcxproj` を使わない)。**案を示す前に (手順 3 より前に)、`references/dotnet.md` を読む** (生成物の構成・名前空間・MVVM の基底・作るファイル・規約・追加の引数。了承の質問で、案を正確に示すため。**`--dry-run` の出力だけで進めない**)。
- **守ること (読んでも読まなくても):** `msbuild-common` の場所 (`MSBUILD_COMMON_DIR`) は**質問しない**。NuGet の復元は**ウォッチャーのビルドが行う** (ホストが nuget.org に届くこと)。作成後のベースライン確認は **`build-test-loop` で `PASSED`** (テストなしなら `auto-build` で `SUCCESS`。GoogleTest の仕上げは**ない**)。**C++ 用の引数 (`--layer-kind` / `--gtest` / `--gtest-from` / `--toolset`、`--tests gtest`) は、エラー。**

## GoogleTest (`--tests gtest` のとき)
**先に `references/gtest.md` を読む** (方式 `auto` / source / vcpkg の違い、要るもの、vcpkg の `builtin-baseline` は生成時に固定済み、迷ったら `auto`)。

## 前提
- **カレントが、対象のフォルダ。** このコマンドは、カレントにしか書き込まない (サンドボックスの制限。フォルダを作るのは、Claude Code を起動する前に、ユーザーが行う)。
  書き込みに失敗したら、回避せず、「作成先のフォルダで、Claude Code を、起動し直してください」と依頼して止まる。
- フォルダ名は、英数字と `_` のみ、先頭は英字か `_`。使えない名前なら、止まって、フォルダ名の変更を依頼する。**.NET (`wpf` / `winforms` / `csharp-dll`) は、末尾が `Test` / `Tests` (大文字小文字を問わない。例: `uitest`) の名前も、使えない** (ウォッチャーが、テストのプロジェクトと見なし、アプリに `dotnet test` を走らせて `ENV_ERROR` になる)。止まって、別の名前 (例: `uitestApp`) を依頼する。C++ は、`MFCTDDTest` のような名前でも作れる。
- 配布された `cpp-test-first` Skill の `scripts/add_layer.py` を、このコマンドのスクリプトが使う (両方とも、配布されていること)。

## モードの判定
カレントに `.sln` / `.slnx` が、あるか。(複数の候補を作る作業フォルダは、別のコマンド `/new-solutions`)

| 状態 | モード |
|---|---|
| ない (`solutions.md` もない) | **A. 新規作成** (この `/new-solution` は、**1 つのソリューション**を作る。種類違いの複数の候補を比べたいときは、`/new-solutions`) |
| ない + `solutions.md` がある | 作業フォルダ。「ここは、複数の候補の作業フォルダです。作成は `/new-solutions` で行います」と伝えて、止まる (**`.slnx` を作らない**) |
| 1 つある + `--tests gtest` (C++) / `--tests mstest` (.NET) | **B. テストの後付け** |
| 1 つある + それ以外 | 「すでにソリューションがあります。できるのは、テストの後付け (`--tests gtest` (C++) / `--tests mstest` (.NET)) だけです。層やプロジェクトを足すときは `/add-project` です」と伝えて、止まる |
| 複数ある | 止まって、ユーザーに確認する |

## A. 新規作成

0. **まず、引数を、スクリプトに検査させる** (引数が 1 つでも、指定されているとき。質問の前に行う)。`--dry-run` で、下の手順 3 と同じコマンドを、指定された引数のまま実行する (省略した項目は、付けない)。**終了コード 2 (組み合わせや入力の誤り) なら、出力の文を、そのまま伝えて止まる。質問で直さない。** 特に、**言語が混ざる指定** (WPF・WinForms に `--tests gtest` / `--layer-kind`、C++ に `--tests mstest`) は、「混在は `/new-solution` では作らない。片方で作り、`/add-project` で、もう片方の層を足す」の文が出るので、それを伝えて、止める (`mstest` に変えるか聞くと、C++ の層が、黙って消える)。**「mstest に変えますか」「テストなしにしますか」のような選択肢も、出さない。出力の最初の 1 文を、そのまま伝えて、終わる** (ユーザーが、指定を直して、もう一度打つ)。終了コードが 0 か、「省略した項目が必要」という文のときだけ、手順 1 に進む。

1. **引数を読み、省略した項目を質問する** (AskUserQuestion が使えるなら、選択肢で)。
   - **`--spec <仕様書>` があれば、まず、構成案を読む** (`--dry-run` の出力の先頭に、「構成案から読み取った: ...」が出る)。**読み取れなかった項目 (未定) と、明示されていない項目だけ、質問する。** 引数で明示した項目は、構成案より優先される。
   - **`--tfm` (.NET のみ):** `--tfm` も構成案の `TFM:` もなければ、**質問せずに、最新の LTS** (`add_project.py` の `DEFAULT_TFM`、いま `net10.0`)。STS (例: .NET 11) は、`--tfm net11.0` か `TFM:` で**明示したときだけ**。STS を明示されたら、ホストに、その SDK が入っているか確かめてもらう (`dotnet --list-sdks`)。`DEFAULT_TFM` が最新の LTS より古くなっていたら、案を示すときに、一行で伝える (質問はしない)。
   - **`--type` の質問は、2 段階にする** (質問の画面は、選択肢が 4 つまで。種類は 10 個あるので、先頭の 4 つだけを出さない): 先に系統 (.NET の画面つき (`wpf` / `winforms`) / MFC / C++ の画面なし・ライブラリ (`win32` / `console` / `dll` / `lib`) / `csharp-dll`)、次に系統の中の種類。
   - `--type`: MFC (SDI、推奨) / MFC MDI / MFC ダイアログベース / Win32 / コンソール / DLL / 静的ライブラリ。MFC は、**ドキュメントを扱うか**で選ぶ (1 つ: SDI、複数を同時に開く: MDI、ドキュメントなしの、設定・ツール型: ダイアログベース)。
   - `--layers`: `logic,data` (推奨) / `logic` / `data` / `none`。**WPF でも、推奨は `data,logic` (データ層 = Model を含める)。選択肢に、`viewmodel` を出さない。** ViewModel を**テストしたい**と言われたら、`viewmodel` を足した `data,logic,viewmodel` を提案する (`viewmodel` がないと、ViewModel は、アプリの `ViewModels/` に入り、テストできない。あとから足すこともできる: `csharp-test-first` の `references/setup.md`)。**`--layers` の指定がある場合は、そのまま使う** (層を、勝手に足さない)。
   - `--tests`: `gtest` / `none`。**必ず、質問する** (構成案が「未定」のときも)。(`gtest`: TDD の練習向き。`none`: ビルド確認だけの 3 層分離。)
   - `--ui-tests`: **質問しない。引数にも構成案 (`UIテスト`) にも指定がなければ、どの種類でも、既定の `none`** (UI テストは、あとから `/add-project ui-tests` か `--ui-tests flaui` で足せる)。**`flaui` と明示されたときだけ、作る。** UI テストは、ビルド → テストの流れに含めない (上の表のとおり)。
   - **矛盾する組み合わせ** (exe + `--layers none` + `--tests gtest`。**言語が混ざる指定は、含まない。手順 0 で止める**) は、その場で指摘して、どちらかを変えてもらう。
   - **言語が混ざる指定は、質問で直さず、** (WPF・WinForms に `--tests gtest` / `--layer-kind`、C++ に `--tests mstest`)、「混在は `/new-solution` では作らない。片方で作り、`/add-project` で、もう片方の層を足す」と伝えて、止める (`mstest` に変えるか聞くと、C++ の層が、黙って消える。ただし、C++ のメインに .NET の UI テスト (`--ui-tests flaui`) は、作れる)。
2. **名前空間を決める** (層・DLL があるときだけ)。**既定は、フォルダ名の PascalCase** (規約 `cpp-common.md`: 名前空間は PascalCase。例: `MFCTDDTest` → `MFCTDDTest`、`my_app` → `MyApp`。C# のルート名前空間と、そろう)。長くて読みにくいときは、**短い名前を提案してよいが、それも PascalCase にする (例: `Tdd`)。すべて小文字の名前空間 (頭文字だけを並べたもの (例: `smta`) を含む) は、既定にも、提案にも、使わない。** 提案を示して、変えるか、確認する。変える場合は、`--namespace` で渡す。
3. **案を示して、了承を得る (必ず止まる)。** **`--type` が `wpf` / `winforms` / `csharp-dll` なら、先に `references/dotnet.md` を読む。`--tests gtest` なら、先に `references/gtest.md`。** 次の dry-run の出力を、要約して見せる。
   ```bash
   python3 <このSkillのフォルダ>/scripts/new_solution.py "$PWD" --type <..> --layers <..> --tests <..> [--layer-kind <..>] [--gtest <..>] [--namespace <..>] [--spec <..>] --dry-run
   ```
   ソリューション名、メイン、作る層 (名前・種類)、テスト、作るファイル、**GoogleTest の方式と状態** (`GTEST_MODE` / `GTEST_VCPKG` / `GTEST_SOURCE`。旧 NuGet 方式のテストが残るときは `NOTE`)、`MAIN_EXE_TARGETNAME` の予定 (あれば) を示す。**UI テストは、`flaui` と明示されたときだけ案に書く。`none` のときは、「なし」の 1 行だけにして、了承の質問の選択肢に、UI テストを足さない** (「FlaUI も一緒に作る」のような選択肢を、作らない。足したいときは、ユーザーが、「その他」で書く、またはあとから `/add-project ui-tests`)。
4. **作成する** (`--dry-run` を外して、同じ引数で実行)。**自分で、`.vcxproj` や `.slnx` を手書きしない。**
   - 終了コード 3 (すでにある) は、何も書かれていない。**既存のものを、上書きしない。**
   - 終了コード 2 は、組み合わせや入力の問題。内容をユーザーに伝える。
   - 出力の `MAIN_EXE_TARGETNAME: <名前> -> <名前>_Main` は、メインが exe で、名前が `Test` で終わるため、出力名を変えたという意味 (ウォッチャーが、アプリを、テストとして起動しないように)。**報告に明記する。**
5. **GoogleTest の仕上げ (`--tests gtest` のとき)。** 出力の `GTEST_MODE` で分かれる。
   - **`GTEST_MODE: vcpkg`**
     - `GTEST_VCPKG: present`: `vcpkg.json` に gtest と `builtin-baseline` がある (**v2.123.0 以降は、生成時に baseline を固定するので、ふつうは、これ**)。次へ (取得は、ビルドが行う。キャッシュがあれば、すぐ終わる)。
     - `GTEST_VCPKG: no-baseline` (古い `vcpkg.json` だけ): **ウォッチャー経由で、baseline の固定と、取得を行う** (自分でフラグを置かない。長いので、`run_in_background: true`、完了通知が来るまで、ほかのコマンドを実行しない)。
       ```bash
       bash <add-package Skill のフォルダ>/scripts/package_once.sh "$PWD" --timeout 1800 "vcpkg baseline" "vcpkg install"
       ```
       初回は、gtest のビルドで、数十秒から数分 (実機の計測では、約 35 秒)。結果の表は、`add-package` Skill の「手順 2: vcpkg」と同じ (`TIMEOUT` は、報告して止まる。`ENV_ERROR` はネットワーク)。
   - **`GTEST_MODE: source`**
     - `GTEST_SOURCE: present`: 次へ。
     - `GTEST_SOURCE: to-fetch`: **ソースを、ウォッチャー経由で取得する。**
       1. **ウォッチャーは、起動済みとして進める。**起動しているかは、質問しない。実行して、`WATCHER_NOT_RUNNING` (rc 3) が返ったときだけ、起動を依頼する。ウォッチャーは、ソリューション (`.slnx`) がなくても起動できる。トリガーが来たときに探す。作成の前に起動してあってよい)。
       2. 同梱のスクリプトで、取得する (**自分でフラグを置かない**)。`run_in_background: true` で実行し、完了通知が来るまで、ほかのコマンドを実行しない。
          ```bash
          bash <このSkillのフォルダ>/scripts/gtest_once.sh "$PWD" [タグ] 180
          ```
          | 1行目 | rc | 次の行動 |
          |---|---|---|
          | `OK` | 0 | 次へ |
          | `FAILED` | 1 | **環境の問題** (ネットワーク、プロキシ、タグ名、git)。ログの要点を報告して、止まる。選択肢を示す: (a) ネットワークを直して、もう一度 (b) `ThirdParty/googletest/{include,src}` に、ソースを手でコピー (c) vcpkg 方式に切り替える (**`gtest/` と `*Test/` を消して、`--gtest vcpkg` で作り直すので、ユーザーの了承を得てから**) |
          | `WATCHER_NOT_RUNNING` | 3 | 起動を依頼して、止まる |
          | `TIMEOUT` | 5 | 報告して止まる (長いネットワークなら、制限時間を延ばして、1 回だけ再試行してよい) |
          | `BAD_ARGS` | 2 | タグの形などを直す |
6. **ベースラインを確認する (質問せずに、そのまま実行する。ウォッチャーも `MSBUILD_COMMON_DIR` も、確認しない。問題は `WATCHER_NOT_RUNNING`・`ENV_ERROR` で分かる):**
   - テストなし → `auto-build` の手順で、ビルドが成功すること (`SUCCESS`)。
   - テストあり → `build-test-loop` の手順で、ビルドとテストが、`PASSED` になること (各 DLL のベースライン用の 1 件のテスト)。**vcpkg 方式の `vcpkg install` と、source 方式の初回は、`gtest` のコンパイルで、少し長い。**
   - 失敗したら、それぞれの Skill の規則で直す。**手書きのプロジェクトの、最初のビルド**なので、設定の不備が出る可能性がある。環境の問題 (`ENV_ERROR`、ウォッチャー未起動) は、直さずに、報告する。
7. **報告して、終わる。** **種類 (WPF・WinForms・MFC・C# DLL など) によらず、次の様式で書く。項目の順序を変えない。様式にない行を、足さない** (補足は、該当する項目の中に書く)。`.slnx` の名前を、必ず書く。自動で、次に進まない。
   ```
   作成しました: <名前>.slnx (<フォルダのパス>)
   - メイン: <名前> (<種類。MFC ダイアログ / MFC SDI / WinForms / WPF など>)
   - 層: <名前 (種類)> を列挙。なければ「なし」。種類は、.NET は役割 (data / logic / viewmodel)、C++ は `--layer-kind` の値 (dll / lib など)。ビルド形式の dll は、.NET では書かない
   - テスト: <フレームワーク> — <テストのプロジェクト名>。なければ「なし」
   - UI テスト: <プロジェクト名> (ビルド → テストには含めない。別に実行する) / なし
   - GoogleTest の方式: <auto / vcpkg / source>    ← C++ のときだけ書く。C++ 以外は、この行ごと書かない
   - ベースライン確認: <PASSED の 2 行目をそのまま。例: build: SUCCESS / tests: 13 passed (...)>
   - 設定: CLAUDE.md に記録済み
   次の行動: 仕様書があれば /add-feature。なければ /brainstorm (メモ) → /update-from-ideas (正式な仕様書)。テストを先に書く (Red から) なら「先にテストを書いて」と頼む
   注意 (該当するものだけ。文面は、そのまま使う):
   - Visual Studio で <名前>.slnx を開いて、問題がないか確認する
   - (メインが exe のとき) 実行 (F5) で「有効な Win32 アプリケーションではありません」と出たら、メインを右クリックして「スタートアッププロジェクトに設定」で選び直す (.vs/ の個人の設定が、DefaultStartup より優先されるため)
   - (CLAUDE.md に「- MSBuild 共通:」の行があるとき。.NET も C++ も) MSBUILD_COMMON_DIR を、Windows 側の環境変数に設定し (値は、その行のパスの Windows 表記)、Visual Studio を再起動する
   ```
   - 補足 (報告には書かない): `.slnx` の `DefaultStartup="true"` を、メインに付けてある (最初に開くとき、メインがスタートアッププロジェクトになる)。`.vs/` の個人の設定 (`.suo`) が優先されるので、上の注意が要る。
## B. テストの後付け (`--tests gtest` (C++) / `--tests mstest` (.NET)、すでにソリューションがある)
モードの判定で B になったら、**先に `references/add-tests.md` を読んで**、その手順で進める。

## C. 改行コードの規則 (`.gitattributes`) の確認と追加 (すでにあるプロジェクト)
**提案だけ。作るのは、ユーザーの了承を得てから。** 既存のリポジトリの改行コードを確かめるときは、**先に `references/gitattributes.md` を読む**。

## 設定の記録
作成時に、`CLAUDE.md` に、次の 3 行が書かれる。**`claude-spec-workflow` の `/brainstorm` / `/add-feature` / `/update-from-ideas` が、これを読んで、動きを切り替える。**
```
- メイン: <名前> (<種類>)
- 層: data,logic | なし      (既定でない名前は、data:OrderData,logic:OrderLogic のように記録)
- テスト: あり (GoogleTest) | あり (MSTest) | なし
```
`CLAUDE.md` が、すでにあれば、上書きしない (後付けのときは、`テスト:` の行だけを更新する)。

## 新規作成で、一緒に作るファイル
`CLAUDE.md` / `.gitignore` / **`.gitattributes`**。どれも、**すでにあれば、上書きしない。** 後付け (すでにソリューションがある) では、作らない。
- **`.gitattributes` (改行コードの規則):** `* text=auto eol=crlf` を中心にした、**最小版** (拡張子を列挙しない)。保存 (リポジトリ内) は LF に正規化、作業フォルダは CRLF (Visual Studio の既定)。`*.sh` だけ LF の例外。
  WSL の git と Windows の Git の、どちらで操作しても、同じ結果になる。変換したくないファイルは、末尾に 1 行足す (`*.xyz -text`)。
- **すでにあるソリューション (リポジトリ) に、`.gitattributes` がない場合は、自動では、作らない。** 追加すると、既存の CRLF のファイルが、一斉に「変更あり」に見えるため (`git add --renormalize .` と、1 回のコミットが要る)。
  必要なら、ユーザーに、提案する (内容と、導入の手順を示す。作るのは、了承を得てから)。

## しないこと
- カレントの外への書き込み。既存のソリューション・プロジェクトの上書き。
- ユーザーの了承なしの作成。`--tests` の、黙った既定値の採用。
- 自分で、フラグファイルを置く (取得は、`gtest_once.sh`)。
- 機能のコード、仕様書の作成 (別リポジトリ `claude-spec-workflow` の `/brainstorm` / `/update-from-ideas` / `/add-feature` の仕事)。
- `git commit` / `git push` / `git init`。
