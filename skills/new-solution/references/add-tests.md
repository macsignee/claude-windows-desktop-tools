# B. テストの後付け (`/new-solution --tests gtest|mstest`、すでにソリューションがある)

`SKILL.md` から分けた文書。該当するときに、先に読む。

**.NET (WPF) のソリューションは、`--tests mstest`** (C++ の `gtest` は、エラー)。テストのない**クラスライブラリ**に、`<名前>.Tests` を足す (アプリ (View) には、足さない。名前空間と TFM は、既存の `.csproj` から読む)。dry-run で一覧を見せて、了承を得てから実行し、`build-test-loop` で `PASSED` を確認する。`CLAUDE.md` の `テスト:` は、`あり (MSTest)` に更新される。以下の 1.〜4. は、C++ の場合の説明 (GoogleTest の手順は、MSTest には、ない)。

1. **何が足されるかを、確認する:** dry-run で、テストのない DLL (層 / メイン DLL) の一覧と、作るファイル、GoogleTest の方式を、見せて、了承を得る。
   ```bash
   python3 <このSkillのフォルダ>/scripts/new_solution.py "$PWD" --tests gtest [--gtest <..>] --dry-run
   ```
   - テストを足せる DLL がない場合 (層がない、すべての DLL にテストがある) は、止まる。メインが exe で層がないなら、先に、層を作る (`/add-feature` の計画に含めるか、`cpp-test-first` の `add_layer.py`)。
2. **実行する** (`--dry-run` を外す)。既存の DLL の名前空間・参照は、スクリプトが、ファイルから読み取る。
3. **A の 5. と 6. と同じ** (GoogleTest の仕上げ、ベースラインの確認)。**`build-test-loop` で、`PASSED`。**
4. `CLAUDE.md` の `テスト:` の行が、`あり (GoogleTest)` に更新されたことを報告する。以降、`/add-feature` は、テスト先行で進む。
