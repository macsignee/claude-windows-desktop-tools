# セットアップ (層やテストを、あとから足すとき)

`SKILL.md` から分けた文書。該当するときに、先に読む。

**最初のソリューション・メインのプロジェクト・層・テストは、`/new-solution` が作る** (層 `--layers` と、テスト `--tests` を、別々に指定できる)。
この Skill が、セットアップに関わるのは、**作ったあとで、足りないものが分かったとき**だけ。

1. **設定を読む:** `$SLN_DIR` の `CLAUDE.md` の `- 層:` と `- テスト:` の行 (なければ、構造から判定: `*Test` プロジェクトと GoogleTest の有無)。
   - **`テスト: なし` の場合、この Skill (テスト先行) は、使えない。** 「テストが、導入されていません。`/new-solution --tests gtest` で、後付けできます」と案内して止まる (ユーザーが望めば、そのコマンドへ)。
2. **足りないものを確認する (読み取りだけ):** 対象の層の DLL と、`<DLL名>Test` が、あるか。
   - **DLL はあるが、テスト exe がない:** `/new-solution --tests gtest` (後付け) の対象。案内する。
   - **対象の層の DLL がない** (例: `層: logic` で、データ層が必要になった): 次の 3. で、層を足す。
3. **案を示して、了承を得て、同梱のスクリプトで足す。** 自分で `.vcxproj` や `.sln` を手書きしない。
   ```bash
   python3 <このSkillのフォルダ>/scripts/add_layer.py "$SLN_DIR" DataLayer --tests gtest
   python3 <このSkillのフォルダ>/scripts/add_layer.py "$SLN_DIR" LogicLayer --tests gtest --uses DataLayer
   ```
   - `--tests gtest` (既定): DLL と、`<Name>Test` を足す。`--kind` の既定は、**ソリューションのメインが MFC なら `mfc-ext-dll`**、そうでなければ `dll` (v2.116.0。標準 DLL は `--kind mfc-std-dll`、通常の DLL は `--kind dll` で、明示する)。`--kind lib`: 静的ライブラリ。`--tests-only`: すでにある DLL に、テストだけを足す。
   - GoogleTest は、**すでにあるソリューションと、同じ方式**で足される (`--gtest auto`。`gtest` プロジェクトがあれば source、それ以外は **vcpkg**。旧 NuGet 方式 (nuget) は、v2.31.0 で廃止。`packages\` に旧方式のテストがあっても、新しいテストは vcpkg で、出力に `NOTE: … 旧 NuGet 方式 …` が出る)。vcpkg 方式では、`vcpkg.json` に gtest が入り、テスト exe に `main.cpp` が置かれる。
   - 名前の既定は `DataLayer` / `LogicLayer`。終了コード 3 (すでに存在) は、何も書かれていない。**既存のプロジェクトを、上書きしない。**
   - 層を足したら、`CLAUDE.md` の `- 層:` の行も、実際の構成に合わせる。
   - 出力の `GTEST_VCPKG: no-baseline` (vcpkg 方式): ウォッチャー経由で、`package_once.sh "$SLN_DIR" --timeout 1800 "vcpkg baseline" "vcpkg install"` を実行する (`add-package` Skill。初回のみ。2 回目以降は、キャッシュで速い)。
   - 出力の `GTEST_SOURCE: to-fetch` (source 方式): ウォッチャー経由で、取得する (`new-solution` Skill の `scripts/gtest_once.sh`。手順は、`/new-solution` の「GoogleTest の仕上げ」と同じ)。
4. **ベースラインを確認する (`SKILL.md` の「手順」の 4. と同じ実行方法で、`build-test-loop` のスクリプトを使う):** ビルドが通り、**`PASSED`** になること。
   - `BUILD_FAILED`: エラーを読んで直す。ベースのアプリ自体の、もともとのエラーなら、直さずに、報告する。
   - `ENV_ERROR`: 出力先 (`x64\Debug\`)、GoogleTest の復元を確認して、ユーザーに報告する。
   - **ベースラインが緑になる前に、本物のテストを書かない。**
5. **メインから DLL を使う配線 (ProjectReference、インクルード) は、ここでは、しない。** 必要になったときに、ユーザーの了承を得て行う。
