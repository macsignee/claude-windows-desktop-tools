# GoogleTest (`--tests gtest`) の方式 (`/new-solution` の詳細)

`SKILL.md` から分けた文書。該当するときに、先に読む。

| 方式 | 内容 | 要るもの |
|---|---|---|
| **vcpkg (既定)** | `vcpkg.json` (ソリューション直下) に `gtest` を入れ、テスト exe に **`main.cpp`** (自前の `main()`) を置く。トリプレット `x64-windows-static-md`。`builtin-baseline` で版を固定。2 回目以降は、vcpkg のバイナリキャッシュで、ビルドなしで入る | **ウォッチャー (Windows 側) が、GitHub に届くこと** (初回のみ。取得は `package_once.sh`) |
| **source** | **ソース** (`ThirdParty\googletest\`) を、ソリューション内の静的ライブラリ `gtest` としてビルド。vcpkg が使えないとき用 | **ウォッチャーが、GitHub に届くこと** |
| ~~nuget (旧方式)~~ | **廃止 (v2.31.0)**。`--gtest nuget` / `--gtest-from` は、エラー (終了コード 2)。`packages\` に旧方式のテストがあるソリューションは、そのまま使える | — |

- **`auto` (既定):** 既存の `gtest` プロジェクトがある → source / **それ以外 → vcpkg**。`packages\` に旧 NuGet 方式のテストがあっても、**新しいテストは vcpkg** (出力に、`NOTE: … 旧 NuGet 方式 …` が出る。既存のテストは、そのまま動く)。
- **vcpkg 方式の違い (source との):** 出力の「Running main() from ...」の行が出ない (自前の `main()`)。`gtestd.lib` ではなく、構成ごとのフォルダの `gtest.lib`。GoogleTest は C++17 以上が必要 (生成するプロジェクトは C++20)。要約 (`PASSED` / `FAILED` の形) は、変わらない。
- 方式は、ユーザーが指定してもよい。迷っていたら、`auto` で進める (案の提示で、どちらになるかを、見せる)。
