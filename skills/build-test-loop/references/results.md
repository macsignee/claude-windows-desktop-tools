# 結果の読み方・失敗の扱い・テストの改変の検査 (`build-test-loop` の詳細)

`SKILL.md` から分けた文書。**`BUILD_FAILED` / `FAILED` / `TEST_TIMEOUT` のとき、警告の行を調べるとき、`test_guard.py` を使うとき、ウォッチャーのファイルを調べるときに、先に読む。** (1 回で `PASSED` になったときは、読まなくてよい。)

## エラー出力の読み方 (要約形式)
`BUILD_FAILED` の2行目以降は、`build_error.log` を集約した要約。
```
7 errors (4 unique) in 4 files; compile 5 / link 2
[1] C2065 'cnt': undeclared identifier  x4
    MyApp/Foo.cpp(49,5)  MyApp/Foo.cpp(50,9)  MyApp/Bar.cpp(12,3)  (+1 more)
```
- 見出し: 総数 / 種類数 / ファイル数 / コンパイルとリンクの内訳。
- `[n]` は同じ (コード, メッセージ) をまとめたもの。`xN` は件数、下の行は代表の場所 (最大3つ。`(+N more)` は省略分)。
- **最初に出たエラー順。上の `[n]` ほど原因の可能性が高い。** 下のほうは連鎖エラーのことが多いので、まず `[1]` から直し、再ビルドで確認する。
- `LNK` は定義・エクスポート・ライブラリ指定の問題。ソースの宣言だけ直しても消えない。
- `other:` は解釈できなかった行 (そのまま)。
- 同じ内容は `.claude-logs/build_summary.json` にもある。ログの再読ではなく、必要なら、これを読む。
- 要約が出ない (生ログのまま) 場合は、`python3` がないか、エラー行を解釈できなかった。生ログのとおりに読む。

## テスト失敗の要約の読み方
`FAILED` の2行目以降は、テストの結果を集約した要約 (GoogleTest も MSTest も、同じ形)。
```
6 failed tests in 4 suites: TestPointD 2, TestLineD 1, WpfApp.Tests.CalcTests 2, ...  [ran 10: passed 2 / failed 6 / skipped 2]
[1] x2  Expected equality of these values: | 25.0 | Which is: 28
    tests: TestPointD.DistX, TestPointD.DistY
    at: App/TestGeo.cpp(49)  App/TestGeo.cpp(60)
[2] x2  Assert.AreEqual failed. Expected:<3>. Actual:<4>.
    tests: WpfApp.Tests.CalcTests.AddsTwoNumbers, WpfApp.Tests.CalcTests.SubtractsTwoNumbers
    at: WpfApp.Tests/CalcTests.cs(21)  WpfApp.Tests/CalcTests.cs(30)
```
- 見出し: 失敗数と、スイート (C++ はスイート名、.NET は、クラスの完全名) ごとの件数。`[ran N: ...]` は、実行・成功・失敗・スキップの件数。
- `[n]` は**同じメッセージの失敗をまとめたもの** (`xN` は件数)。`tests:` はテスト名 (最大5)、`at:` は失敗の場所 (最大3)。`(+N more)` は省略分。
- **同じ組の失敗は、同じ原因であることが多い。** 組の数だけ原因を探し、1つ直したら再実行して、残りを確認する。
- `Expected` / `Which is` の値は、`|` で区切って1行に並べてある。期待値と実際の値の対応は、`test_error.log` のとおり (必要なときだけ読む)。
- `other:` は解釈できなかった行 (クラッシュの報告など。そのまま)。
- 全テスト名と、テストごとの場所・メッセージは、`.claude-logs/test_summary.json` にある (共通の形式。`sources` に、テスト exe / プロジェクトごとの件数と、`framework` (`gtest` / `mstest`))。
- 元の機械可読な結果 (GoogleTest の XML、MSTest の trx) は、`.claude-logs/test-results/` にある。通常は読まない。
- 要約が出ない (従来の「Failed tests」の一覧と詳細) 場合は、`python3` がないか、失敗したテスト名を解釈できなかった (クラッシュなど)。そのまま読む。

## テスト失敗 (`FAILED`) の扱い
1. 失敗ごとに (または、組ごとに)、期待値 (`Expected`) と実際の値 (`Which is`)、ファイル・行を読む。
2. 該当テストと、テスト対象のソース (xxx 側) を、必要な範囲だけ読む。
3. **原則として、ソース (xxx) 側を直す。** テストは仕様の表明として扱う。
4. テストの期待値のほうが誤っている可能性がある場合 (仕様・他のテスト・コメントと矛盾するなど) は、
   **テストを変更する前にユーザーに確認する。** 理由 (どの仕様と矛盾するか) を添える。
5. **次のことは、ユーザーの明示的な許可なしにしない** (実装側の細工と、テストファイルの編集の扱いも含む: `SKILL.md` の「止めどき」の 5)。
   テストの削除、`DISABLED_` 化、`GTEST_SKIP()`、アサーションを弱める (`EXPECT_EQ` → `EXPECT_NE` など)、
   許容誤差を広げる、テスト側の期待値を実装の出力に合わせる。
   **MSTest では、次も同じ扱い:** `[Ignore]` の付与、`Assert.Inconclusive()` による飛ばし、`[TestCategory]` や `.runsettings` で実行から外す、
   `Assert.AreEqual` → `Assert.AreNotEqual` / `Assert.IsNotNull` への弱め、`[ExpectedException]` や `Assert.ThrowsException` の削除、タイムアウト (`[Timeout]`) の延長。
6. 複数のテストが失敗している場合は、共通の原因 (同じ関数の不具合) を先に探す。1つ直すと複数が通ることが多い。

## `TEST_TIMEOUT` の扱い
出力の `Hung test (was running when killed): Suite.Name` は、強制終了された時点で実行中だったテスト。
ただし、**制限時間 (ユーザーが `-TestTimeoutSec` で設定) が全体の実行時間より短いだけの場合も、
通常のテスト名が出る。** そのテストが壊れているとは限らない。

1. 直前にソースを変更した場合: 変更が無限ループ・デッドロック・待機のハングを作っていないかを、
   `Hung test` の対象コードと自分の変更箇所を中心に調べ、直して再実行する。
2. **直前にソースを変更していない場合、または2回続けて `TEST_TIMEOUT` になった場合は、
   ソースを触らずに停止して報告する。** 制限時間が短すぎる可能性があるため、
   ユーザーに制限時間 (`-TestTimeoutSec`、既定120秒) の確認を依頼する。
3. 制限時間の延長、テストの待ち時間の変更、テストの無効化は、ユーザーの許可なしにしない。

## 警告の件数 (成功時)
成功 (`SUCCESS` / `PASSED`) のとき、警告があれば、1行目の次に、**1行だけ**件数が出る。警告がなければ何も出ない。**`PASSED` のときは、さらに、1行目の次 (警告の行の前) に、テストの要約の 1 行 (`build: SUCCESS / tests: N passed (プロジェクト名 件数, ...)`) が出る** (構造化された結果 (trx / XML) があるときだけ。1 行目の `PASSED` は、変わらない)。
```
warnings: 12 (5 unique): C4244 x5, C4996 x3, C4101 x2, ... (+2 more)
```
- 警告は、ビルドの成否に影響しない。**この行が出ても、ループは終了してよい。** 報告に、そのまま1行添える。
- **警告を直すのは、ユーザーに頼まれたときだけ。** 無関係な警告の修正は、リファクタリングと同じ扱い (しない)。自分が今回編集した行に由来する警告 (未使用の変数、型の縮小など) は、報告に、そう書いて、直すかを尋ねる。
- 詳細 (コード別の件数・場所) が必要なときだけ、次を実行する (読み取りだけ。`<このSkillのフォルダ>` はスクリプトと同じ場所):
  ```bash
  python3 -I <このSkillのフォルダ>/scripts/summarize_build_log.py "$SLN_DIR/.claude-logs/warnings.log" --severity warning --root "$SLN_DIR"
  ```
  同じ内容は、`.claude-logs/warnings_summary.json` にもある。
- **差分ビルドでは、再コンパイルされたファイルの警告だけが出る** (「すべての出力が最新」なら、件数も出ない)。件数が出ないことは、警告がないことを意味しない。

## テストの改変の検査 (`test_guard.py`): 「止めどき」5 の、テスト側の禁止事項を、機械で確かめる
禁止事項は、文章だけでは、守られたかを、確かめられない。**Red を確認したテストを、基準として、コピーしておき、いまのテストと比べる** (読み取りだけ。Windows もウォッチャーも、要らない)。

```bash
python3 -I <Skill群>/build-test-loop/scripts/test_guard.py snapshot "$SLN_DIR"   # Red を確認した直後に、1 回 (ユーザーが、テストの変更を承認したときも、やり直す。基準があるとき、error があれば、`snapshot` は断られる (rc 4)。承認のあとに、`--approved` を付ける)
python3 -I <Skill群>/build-test-loop/scripts/test_guard.py check    "$SLN_DIR"   # 修正のあと (ビルド・テストの前でよい) と、報告の前に
```

- **対象:** `*Test/` `*.Tests/` `*.UITests/` の中のファイル、`Test*.cpp` / `*Tests.cs`、`*.runsettings`、テストの `.csproj` / `.vcxproj`。`UiDialogs.cs` / `UiTestBase.cs` (支援ファイル) は、除く。基準は `.claude-logs/test_guard_base/`。
- **error (ユーザーの許可なしにしてはいけない変更):** テストの削除 (TMG001)、`[Ignore]` / `Assert.Inconclusive` / `GTEST_SKIP` / `DISABLED_` / 既存のテストへの `[TestCategory]` (TMG002)、アサーションがゼロ (TMG003)、アサーションを弱める (TMG005)、テストを実行から外す設定 (TMG009)。**終了コード 1。元に戻すか、止まってユーザーに確認する。**
- **warning:** アサーションの数が減った (TMG004)、許容誤差を広げた (TMG006)、`[Timeout]` の延長・`Sleep` の追加・待ち時間の延長 (TMG007)、`catch` の追加・例外を期待するアサーションの削除 (TMG008)。**正当な場合もある。理由を、報告する。**
- **review (機械では、正誤を判定できない):** アサーションの行の書き換え (TMG010。変更前後が並ぶ。**期待値を、実装の出力に合わせていないか**を確かめる)、Fake・ヘルパー・`[TestInitialize]` / `SetUp`・設定の変更 (TMG011)。
- **出力の「変更されたテストファイル」の一覧は、報告の先頭に書く** (「止めどき」5 の、機械的な追従の報告と、同じ)。
- **テストの中身の点検:** Green のあと、報告の前に、`test_guard.py audit "$SLN_DIR"` (空洞なテスト = アサーションがない・常に成功する、などを探す。基準は不要)。中心の項目は、実装をわざと壊して、テストが落ちることを確かめる (変異の確認)。手順と規則 (必ず元に戻す) は、`references/mutation-check.md`。
- **限界:** 鍵ではなく、検知器。基準のコピーを書き換えれば、すり抜ける (**基準を、勝手に、作り直さない。作り直すのは、ユーザーが承認したとき**)。ヘルパーへ判定を移す細工や、実装側の細工 (テストの入力値に対する固定の答え、`#ifdef TEST`) は、検出できない (そちらは、「止めどき」5 の実装側)。
- 終了コード: 0 = error なし / 1 = error あり / 2 = 引数が不正 / 3 = 基準がない・テストファイルがない。
- **`TEST_GUARD:` の行 (自動):** 基準があるとき、`build_test_once.sh` / `uitest_once.sh` は、出力の**末尾**に、`check` の結果を 1 行 (error のときは、数行) 足す。`TEST_GUARD: OK (...)` = 改変なし。`TEST_GUARD: REVIEW (...)` = warning / review がある (全文を見て、変更前後をユーザーに見せる)。`TEST_GUARD: ERROR (...)` = **error: 元に戻すか、止まって確認する** (「止めどき」5。承認されたら、`snapshot` をやり直す)。`TEST_GUARD: NO_BASELINE -- ...` = **基準がなく、テストが失敗した (`FAILED`) 実行で、ソリューションごとに 1 回だけ出る知らせ** (v2.131.0。目印 `.claude-logs/test_guard_nobase_hint`。`snapshot` が基準を作ると、目印を消す)。いまの失敗が Red (スタブ起因のアサーション失敗) なら、確認したあとに `snapshot`。通常の失敗なら、無視してよい。**この行も出ない = 基準がない** (すでに知らせた、または失敗でない実行) (Red の確認後に `snapshot` を取っていない、またはテストファーストの流れではない)。**出ないからといって、Green のあとに `snapshot` を取らない** (改変を、基準に取り込んでしまう)。1 行目と終了コードは、変わらない (`PASSED` のまま、`TEST_GUARD: ERROR` が付くことがある)。
- **`RESULT_INFO:` と `NOTE: 版の不一致` / `NOTE: ウォッチャーが古い` の行 (自動。v2.29.0):** `build_once.sh` / `build_test_once.sh` / `uitest_once.sh` / `package_once.sh` / `gtest_once.sh` は、出力の**末尾**に、結果の自己記述 (`RESULT_INFO: kind=… input=<フォルダ名> finished=<時刻> watcher=<版>`) を足す。**結果が、今回の実行のものか、どのソリューションのものか、を、この行で確かめる** (古い結果の取り違えの防止)。Skill とウォッチャーの版が違うとき、ウォッチャーが古いとき (版の表示なし) は、`NOTE:` の行が出る。**NOTE は警告で、結果と終了コードは変わらない。出たら、報告に 1 行添え、ユーザーに「`install/install.sh` で再配置し、ウォッチャーを再起動」を案内する** (テスト・修正のループは、そのまま続けてよい。ただし、ウォッチャー側の変更を、確認する依頼では、先に揃える)。

## ホスト側の構成 (参考)
- `trigger_test.flag`: Claude が作る。ウォッチャーが検知して削除し、ビルド → テスト (GoogleTest の exe と、`dotnet test`) を行う。
- `build_result.txt`: ビルド終了時に `SUCCESS` / `FAILED`。`build_error.log`: ビルド失敗時のみ。
- `test_result.txt`: 完了マーカー (最後に書かれる)。`PASSED` / `FAILED` / `TIMEOUT` / `BUILD_FAILED` / `ENV_ERROR`。
- `test_error.log`: テスト失敗・タイムアウト・環境エラー時のみ。環境エラーは先頭が `[ENVIRONMENT ERROR - not a source code problem]`。
- `.claude-logs/`: `build.log` / `errors.log` / `warnings.log` / `test.log` (フルパスのまま)、`test-results/` (GoogleTest の XML と MSTest の trx)。
- `ENV_ERROR` には、「テストが 1 件も実行されなかった」(.NET: trx がない / `executed=0`、GoogleTest: 要約行がない) も含まれる。**ソースもテストも直さずに、報告して止まる** (`Microsoft.NET.Test.Sdk` や、テストアダプタ (MSTest) の参照の確認を、ユーザーに依頼する)。
- **`MSB4126` (無効な構成 `Debug|x64` など):** `auto-build` の同名の項と同じ。ウォッチャーの Platform 引数と、ソリューションの Platform の食い違いを疑い、ソースを直さず、ユーザーに、その Platform でウォッチャーを起動し直すよう依頼する (`run_watcher.cmd <フォルダ> "" Win32`)。
