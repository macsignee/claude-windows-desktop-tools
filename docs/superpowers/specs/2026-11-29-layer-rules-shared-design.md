# 層の規則の共有 (layer_rules.py) 設計

2026-11-29。小さな変更 (挙動を変えない整理) なので、短い設計書。

## 目的 (なぜ)
「どの層が、どの層を参照してよいか」の定義が、5 か所に散らばっている。

- `add-project/scripts/solution_state.py`: `UI_WORDS`、`split_words`、`role_of_name`、`RANK` (main 0 → data 4)、`ref_issues` の判定
- `mfc-check/scripts/mfc_check.py`: `UI_WORDS`、`is_ui_name`、`check_layering` の向きの行列
- `wpf-check/scripts/wpf_check.py`: `RANK` (data 0 → ui 3。`vm` を持つ)
- `winforms-check/scripts/winforms_check.py`: `RANK` (data 0 → ui 2)
- `cpp-test-first/scripts/add_ui_host.py`: `UI_WORDS` の複製 (コメントで「同じ」と手で同期)

規則を変えると 5 か所を直す必要があり、食い違いは、テストが拾わない限り残る。作成時に向きを検査する案 (別の作業) も、この構造のままでは、複製か Skill をまたぐ依存を増やしてしまう。1 か所にまとめて、そこを読む形にする。

## ゴール / 非ゴール / 反ゴール
- ゴール: 役割の語、順位、「上の層への参照か」の判定を、`layer_rules.py` に 1 つだけ持つ。5 か所は、それを読む。
- 非ゴール: 作成時の向きの検査 (`add_layer.py` / `add_project.py` の `--uses`)、役割を `CLAUDE.md` に書くこと、プロジェクトに役割を持たせること。いずれも別の作業。
- 反ゴール: 検査の結果が変わること。出力 (ID・重大度・文言・行) は、すべて、いまのまま。

## 制約
- 共有専用の新しい Skill フォルダは作らない (`SKILL.md` を前提にするテストが壊れる)。
- 配布は、いまのまま (`install.sh` は `skills/*/` を全部コピー)。
- Python 標準ライブラリだけ。

## 案 (検討した 3 つ)
1. **`add-project/scripts/layer_rules.py` を新設** ← 採用 (ユーザーが選んだ)。規則の今の持ち主と同じ場所。欠点: 検査 3 本と作成側が `add-project` に依存する。
2. `new-solution/scripts/` に置く。検査 3 本から遠く、規則の持ち主として不自然。
3. 各スキルに複製し、一致をテストで固定する。複製が残るので不採用。

## 設計 (私の決め。builder が細部を決める)
`layer_rules.py` が持つもの:
- `UI_WORDS`、`split_words(name)`、`is_ui_name(name)` (`viewmodel` を含む名前は False)、`role_of_name(name)`
- `RANK = {'main': 0, 'ui': 1, 'viewmodel': 2, 'logic': 3, 'data': 4}`
- `is_upward_ref(frm, to)`: 両方が `RANK` にあり、`RANK[frm] > RANK[to]` なら True

読む側:
- `solution_state.py`: 自分の定義を消し、`layer_rules` から import。公開名 (`ss.RANK`、`ss.role_of_name`) は、`add_reference.py` と既存のテストが使うので、**同じ名前で残す** (import で再公開)。
- `wpf_check.py`: `vm` を `viewmodel` に対応づけて `is_upward_ref` を呼ぶ。ローカルの `RANK` は消す。
- `winforms_check.py`: `ui` / `logic` / `data` で `is_upward_ref` を呼ぶ。
- `mfc_check.py`: `is_ui_name` を共有に。向きの行列は `is_upward_ref` に置き換える。**`lib` が `main` を参照する違反は、`mfc_check.py` に残す** (`lib` は `RANK` にない役割。行列の結果と同じになることを、テストで確かめる)。
- `add_ui_host.py`: `UI_WORDS` の複製と、手で書いた画面層の判定を、共有の `is_ui_name` に。

読み込み: 各スクリプトが、`<skills>/add-project/scripts` を `sys.path` に足して import (`add_reference.py` と同じ形)。パスは、`__file__` から求める (ホームでも、プロジェクトの `.claude/skills` でも動く)。

## 確認 (挙動を変えない証拠)
- 先に `tests/layer_rules_test.sh` を書く (Red を確認)。`role_of_name`・`is_upward_ref` の表、`viewmodel` と `View` の区別、`mfc_check` の行列と同じ結果になる全組み合わせ。
- 既存のテストを、すべて通す: `mfc_check_test`、`wpf_check_test`、`winforms_check_test`、`add_reference_test`、`add_project_test`、`add_layer_test`、`add_ui_host_test`、`add_project_skill_test`、`skill_paths_test` ほか。**既存のテストは、書き換えない** (書き換えが要るなら、挙動が変わった印。止まって報告する)。
- `grep` で、`UI_WORDS =` と `RANK =` の定義が、`layer_rules.py` の 1 か所だけになったことを確かめるテストを足す。

## builder に任せること
- `layer_rules.py` の細かい構成、関数の名前の細部。
- テストの書き方。
- 版 (`VERSION`)・`CHANGELOG.md`・`docs/DESIGN.md` の記述 (慣例どおり。挙動は変えないので、パッチ版)。

## 未確認 (実装中に確かめる)
- `winforms_check.py` に ViewModel がないのは、意図した設計か。この作業では、現状のまま (ViewModel の語は、WinForms の検査では使わない)。
- `wpf_check.py` / `winforms_check.py` が、`add-project` のフォルダを見つけられない配り方 (スキルを個別に配る) があるか。あれば、止まって報告する。
