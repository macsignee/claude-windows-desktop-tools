# 層を足すときの --uses の向きの検査 設計

2026-11-29。小さな変更 (作成時に、層の向きの違反を止める) なので、短い設計書。前提は `docs/superpowers/specs/2026-11-29-layer-rules-shared-design.md` (v2.109.1 で完了。層の規則は `layer_rules.py` に 1 か所)。

## 目的 (なぜ)
`add_layer.py` (C++) と `add_project.py` (.NET) は、`--uses` に上の層を指定しても (例: データ層に `--uses LogicLayer`)、フォルダの存在しか確かめず、そのまま作る。違反は、あとで `solution_state.py` の `REF_ISSUES` で見つかり、直す手間が出る。`add_reference.py` は、参照を足すときに止めるので、**作るときだけ、検査が抜けている。**

`/add-project` の `SKILL.md` は「`--uses` に上の層を指定する依頼は、その場で指摘する」と書くが、これは Claude への手順で、スクリプトは検査しない。手順に頼る設計は、破れる (実機の確認で、何度も経験した)。スクリプトで止める。

## ゴール / 非ゴール / 反ゴール
- ゴール: `add_layer.py` と `add_project.py` が、新しい層の `--uses` の向きの違反を、**何も書く前に**止める (終了コード 2、`ERROR:` の行)。`--dry-run` でも止める。
- 非ゴール: 既存の違反の修正・報告 (`REF_ISSUES` の仕事)、役割の `CLAUDE.md` への記録 (`/add-project` の手順 6 が、すでに書く)、`new_solution.py` が作る層、テストの後付け (`--tests-only`)、`add_reference.py` の変更。
- 反ゴール: 正しい向きの `--uses` を止めること。役割が不明な層を、止めること。既存の違反があるソリューションで、無関係な層の作成まで止めること。

## 制約
- 検査の規則は `layer_rules.is_upward_ref` を使う (新しい複製を作らない)。
- 標準ライブラリだけ。配布は、いまのまま (`install.sh` は全部を配る)。

## 案
(a) 作成するスクリプトの中で検査する ← 採用 (ユーザーが選んだ)。直接呼ばれても、`new_solution.py` 経由でも効く。
(b) `solution_state.py` に検査のサブコマンドを足し、`/add-project` の手順 3 で呼ぶ。Claude が飛ばすと効かないので、不採用。

## 設計 (私の決め。builder が細部を決める)
1. `solution_state.py` に `uses_violations(sln_dir, new_name, new_role, uses) -> list[str]` を足す。`scan` と `claude_settings` と `assign_roles` で、既存の層の役割を求め (明示した役割 (`- 層:` の `logic:ExtLayer`) を、名前より優先。いまの `assign_roles` のとおり)、`new_role` と、`uses` の各役割を `is_upward_ref` で比べる。違反ごとに 1 件のメッセージを返す。`uses` に、ソリューションにない名前、役割が `RANK` にないもの (other・test) は、検査しない。
   - メッセージの形: `層の向きの違反: <新しい層> (<役割>) は、上の層 <uses 先> (<役割>) を --uses できない (メイン → 画面 → ViewModel → ロジック → データ。下の層は、上の層を参照しない)`
2. 新しい層の役割:
   - `add_project.py` (.NET): `--kind` が `data` / `logic` / `viewmodel` ならそのまま。`lib` は `layer_rules.role_of_name(名前)`。`presenter` / `screenmodel` は、検査しない (`RANK` にない)。
   - `add_layer.py` (C++): 新しい引数 `--role data|logic|other` (既定は `role_of_name(名前)`)。`other` は検査しない。
3. 呼ぶ場所: 引数の検査 (`--uses` のフォルダの存在) の直後、ファイルを作る前。`--tests-only` のときは呼ばない。違反があれば、すべてを `ERROR:` で出して、終了コード 2。
4. `add-project/SKILL.md`: 「`--uses` に上の層を指定する依頼は、その場で指摘する」に、「(スクリプトも止める)」を足す程度。大きさを増やさない。
5. 版: **2.110.0** (契約の変更: 終了コード 2 になる入力が増える。`add_layer.py` に `--role` が増える)。`CHANGELOG.md` に、契約の変更を明記する。

## 確認
- 先にテスト (Red を確認)。`tests/add_layer_test.sh`・`tests/add_project_test.sh` に追記:
  - データ層に `--uses LogicLayer` → 終了コード 2、何も作らない (`--dry-run` も)。
  - ロジック層に `--uses DataLayer` → 従来どおり成功。
  - `--role other` と、役割が `other` の既存の層への `--uses` → 成功 (止めない)。
  - `CLAUDE.md` の `logic:ExtLayer` を、明示した役割として使う (名前に語がない既存の層)。
  - 既存の違反があるソリューションに、無関係な層を足す → 成功。
  - `--tests-only` は検査しない。
- `solution_state.uses_violations` の単体のテスト。
- 既存のテストは、書き換えず、すべて通す (書き換えが要るなら、止まって報告する)。
- 配布先から (別の cwd、`python3 -I`)、両スクリプトが動くこと。

## builder に任せること
- `uses_violations` の細かい作り (既存の `scan` の結果の使い方)。メッセージの細かい文言。
- `new_solution.py` が、これらのスクリプトの `main` を通らないことの確認 (通るなら、止まって報告)。

## 未確認 (実装中に確かめる)
- C++ の `--uses` の名前が、プロジェクト名と同じか (フォルダ名で渡される。`scan` の結果の名前と一致しない場合の扱い。一致しないものは、検査しない)。
- `cpp-test-first` と `csharp-test-first` が、`add-project` に依存することになる (v2.109.1 の `add_ui_host.py` と同じ。`CHANGELOG.md` に書く)。
