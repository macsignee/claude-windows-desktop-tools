# 層の規則の共有 (layer_rules.py) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 層の規則 (役割の語・順位・上の層への参照の判定) を `add-project/scripts/layer_rules.py` の 1 か所に集め、5 か所の複製をなくす。検査の挙動は変えない。

**Architecture:** `layer_rules.py` を新設し、`solution_state.py`・`add_ui_host.py`・`mfc_check.py`・`wpf_check.py`・`winforms_check.py` が `sys.path` で読む (`add_reference.py` と同じ形)。各スクリプトは、自分のローカルな役割名を共有の役割名に対応づけて `is_upward_ref` を呼ぶ。

**Tech Stack:** Python 3 標準ライブラリ、bash のテスト (`tests/*_test.sh`)。

**Spec:** `docs/superpowers/specs/2026-11-29-layer-rules-shared-design.md`

## Global Constraints

- 検査の出力 (ID・重大度・文言・行) を変えない。**既存のテストは書き換えない。** 書き換えが要るなら挙動が変わった印なので、止まって報告する。
- `skills/` の下に共有専用のフォルダを作らない。置き場所は `skills/add-project/scripts/layer_rules.py`。
- Python 標準ライブラリだけ。
- `solution_state.py` の公開名 (`ss.RANK`、`ss.role_of_name`、`ss.UI_WORDS`、`ss.split_words`) は、同じ名前で残す (`add_reference.py` と既存のテストが使う)。
- 版はパッチ版 (2.109.0 → 2.109.1)。

## Review Focus

- `ViewModels`・`MyViewModelHelper` のような名前は ui ではなく viewmodel (名前に `View` を含むが画面層でない)。→ Task 1 のテスト。
- 同じ役割どうしの参照 (logic → logic) と、`RANK` にない役割 (other / lib / test / None) は、上の層への参照と判定しない。→ Task 1 のテスト。
- MFC: `lib` が `main` を参照する違反は、行列のときと同じく検出する。全役割の組み合わせで、旧い行列と同じ結果。→ Task 4 のテスト。
- WPF の `ui` (View。実体はアプリ exe) は、共有の `main` に対応づける。順序が逆転しない。→ Task 5 のテスト。
- 配布先 (`install.sh` でコピーした場所) で、検査 3 本が `layer_rules` を見つけられる。→ Task 6 のテスト。

---

### Task 1: layer_rules.py の新設

**Files:**
- Create: `skills/add-project/scripts/layer_rules.py`
- Create: `tests/layer_rules_test.sh`

**Interfaces:**
- Produces:
  - `UI_WORDS: tuple[str, ...]` = `('ui', 'view', 'views', 'dialog', 'dialogs')`
  - `RANK: dict[str, int]` = `{'main': 0, 'ui': 1, 'viewmodel': 2, 'logic': 3, 'data': 4}` (小さいほど上の層)
  - `split_words(name: str) -> list[str]` (小文字の単語。`solution_state.py` の現在の実装と同じ正規表現)
  - `is_ui_name(name: str) -> bool` (`viewmodel` を含む名前は False。語に `UI_WORDS` があれば True)
  - `role_of_name(name: str) -> str` (`viewmodel` / `ui` / `logic` / `data` / `other`。判定の順序は、現在の `solution_state.role_of_name` と同じ)
  - `is_upward_ref(frm: str, to: str) -> bool` (両方が `RANK` にあり、`RANK[frm] > RANK[to]` のとき True。それ以外は False)

- [ ] **Step 1: ベースラインを取る**

Run: `for t in tests/*_test.sh; do echo "== $t"; bash "$t" 2>&1 | tail -1; done > $TMPDIR/baseline.txt; grep -c FAIL $TMPDIR/baseline.txt`
Expected: 失敗の数を記録する (以後、この数より増えないこと。0 が期待)。

- [ ] **Step 2: 失敗するテストを書く** (`tests/layer_rules_test.sh`。既存の `*_test.sh` と同じ `ok` / `PASS=` / `FAIL=` の形)

`python3 -B -I` で、`layer_rules` を `sys.path` に足して import し、次を検査する:
- `role_of_name`: `LogicLayer`→logic、`DataLayer`→data、`ViewModels`→viewmodel、`MyViewModelHelper`→viewmodel、`GreetingDialog`→ui、`UiLayer`→ui、`Core`→other、`ViewManager`→ui
- `is_ui_name`: `ViewModels`→False、`GreetingView`→True、`Core`→False
- `is_upward_ref`: `('data','logic')`→True、`('logic','data')`→False、`('logic','logic')`→False、`('data','main')`→True、`('main','data')`→False、`('ui','main')`→True、`('other','main')`→False、`('lib','main')`→False、`('test','logic')`→False
- `RANK` の値が、設計書のとおり

- [ ] **Step 3: 失敗を確認する**

Run: `bash tests/layer_rules_test.sh`
Expected: FAIL (`layer_rules` がない)

- [ ] **Step 4: `layer_rules.py` を実装する**

`solution_state.py` の `UI_WORDS`・`split_words`・`role_of_name`・`RANK` を、そのまま移す (`is_ui_name` と `is_upward_ref` を足す)。`role_of_name` は `is_ui_name` を使ってよいが、判定の順序 (viewmodel → ui → logic → data → other) を変えない。

- [ ] **Step 5: 通ることを確認する**

Run: `bash tests/layer_rules_test.sh`
Expected: `FAIL=0`

- [ ] **Step 6: Commit**

```bash
git add skills/add-project/scripts/layer_rules.py tests/layer_rules_test.sh
git commit -m "feat: layer_rules.py を新設 (層の規則の共有。まだ、誰も読まない)"
```

### Task 2: solution_state.py が layer_rules を読む

**Files:**
- Modify: `skills/add-project/scripts/solution_state.py` (`UI_WORDS`・`RANK`・`split_words`・`role_of_name` の定義、`ref_issues`)

**Interfaces:**
- Consumes: `layer_rules.UI_WORDS`、`RANK`、`split_words`、`role_of_name`、`is_upward_ref`
- Produces: `solution_state` の公開名は、同じ (`from layer_rules import UI_WORDS, RANK, split_words, role_of_name  # noqa: F401` で再公開)

- [ ] **Step 1: 現状のテストが通ることを確認する**

Run: `for t in tests/add_project_test.sh tests/add_reference_test.sh tests/add_project_skill_test.sh tests/project_scope_test.sh; do bash $t | tail -1; done`
Expected: すべて `FAIL=0` (ベースラインと同じ)

- [ ] **Step 2: 4 つの定義を消し、import に置き換える。** `ref_issues` の `RANK[p['role']] > RANK[q['role']]` は `is_upward_ref(p['role'], q['role'])` に。`layer_rules` は、同じフォルダなので `sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))` の後で import する。

- [ ] **Step 3: Step 1 のテストを再実行する**

Expected: すべて `FAIL=0`。

- [ ] **Step 4: Commit**

```bash
git add skills/add-project/scripts/solution_state.py
git commit -m "refactor: solution_state.py が layer_rules を読む (公開名は同じ)"
```

### Task 3: add_ui_host.py が layer_rules を読む

**Files:**
- Modify: `skills/cpp-test-first/scripts/add_ui_host.py:33` (`UI_WORDS`)、`:740` (画面層の名前の判定)

**Interfaces:**
- Consumes: `layer_rules.is_ui_name(name: str) -> bool`

- [ ] **Step 1: 現状のテストを確認する**

Run: `bash tests/add_ui_host_test.sh | tail -1`
Expected: `FAIL=0`

- [ ] **Step 2: `UI_WORDS` の複製と、手書きの判定を、`is_ui_name` に置き換える。** 条件は `if not is_ui_name(ui):` (`'viewmodel' in ui.lower() or not any(...)` と同値)。NOTE の文言は変えない。`layer_rules` は `<このファイル>/../../add-project/scripts` を `sys.path` に足して import する。

- [ ] **Step 3: テストを再実行する**

Expected: `FAIL=0`。

- [ ] **Step 4: Commit**

```bash
git add skills/cpp-test-first/scripts/add_ui_host.py
git commit -m "refactor: add_ui_host.py の UI_WORDS の複製をやめ、layer_rules を読む"
```

### Task 4: mfc_check.py が layer_rules を読む

**Files:**
- Modify: `skills/mfc-check/scripts/mfc_check.py:895-901` (`UI_WORDS`・`is_ui_name`)、`check_layering` の向きの行列
- Test: `tests/layer_rules_test.sh` (旧い行列と同じ結果になることを足す)

**Interfaces:**
- Consumes: `layer_rules.is_ui_name`、`layer_rules.is_upward_ref`
- Produces: `mfc_check.is_ui_name` は、同じ名前で残す (import で再公開)

- [ ] **Step 1: 失敗するテストを足す** (`tests/layer_rules_test.sh`)

旧い行列を、テストの中に、そのままの形で書き (`bad = (L == "data" and Q in ("logic", "main", "ui")) or (L == "logic" and Q in ("main", "ui")) or (L in ("lib", "logic", "data", "ui") and Q == "main")`)、役割 `main / ui / logic / data / lib / test` のすべての組み合わせ (6×6) で、新しい式 `(L == "lib" and Q == "main") or is_upward_ref(L, Q)` と一致することを確かめる。ただし `test` は、`check_layering` が検査から外すので、`test` を含む組み合わせは、旧・新とも False であることだけを確かめる。

- [ ] **Step 2: 通ることを確認する** (新しい式は、`layer_rules` だけで決まるので、このテストは Task 1 の実装で、すでに通る。ここで、行列の同値性を固定する)

Run: `bash tests/layer_rules_test.sh`
Expected: `FAIL=0`

- [ ] **Step 3: `mfc_check.py` を直す。** `UI_WORDS` と `is_ui_name` の定義を消し、`layer_rules` から import。`check_layering` の `bad = ...` を `bad = (L == "lib" and Q == "main") or is_upward_ref(L, Q)` に置き換える (`lib` の規則は、ここに残す)。`layer_rules` は、`<このファイル>/../../add-project/scripts` を `sys.path` に足して import する。

- [ ] **Step 4: 既存のテストを実行する**

Run: `for t in tests/mfc_*_test.sh tests/add_layer_test.sh; do bash $t | tail -1; done`
Expected: すべて `FAIL=0`

- [ ] **Step 5: Commit**

```bash
git add skills/mfc-check/scripts/mfc_check.py tests/layer_rules_test.sh
git commit -m "refactor: mfc_check.py が layer_rules を読む (lib の規則だけ、ここに残す)"
```

### Task 5: wpf_check.py と winforms_check.py が layer_rules を読む

**Files:**
- Modify: `skills/wpf-check/scripts/wpf_check.py:1188` (`RANK`)、`:1277` (LAY003 の判定)
- Modify: `skills/winforms-check/scripts/winforms_check.py:192` (`RANK`)、`:380` (WFL003 の判定)
- Test: `tests/layer_rules_test.sh`

**Interfaces:**
- Consumes: `layer_rules.is_upward_ref`
- 対応づけ (各ファイルに、小さな辞書で持つ): WPF は `{"ui": "main", "vm": "viewmodel", "logic": "logic", "data": "data"}`、WinForms は `{"ui": "main", "logic": "logic", "data": "data"}` (どちらも `ui` は、実体がアプリの exe なので `main`)。

- [ ] **Step 1: 失敗するテストを足す** (`tests/layer_rules_test.sh`)

旧い比較 (WPF: `RANK = {"data": 0, "logic": 1, "vm": 2, "ui": 3}` で `RANK[L] < RANK[Q]`。WinForms: `{"data": 0, "logic": 1, "ui": 2}`) を、テストの中に書き、上の対応づけを通した `is_upward_ref` と、WPF は 4×4、WinForms は 3×3 のすべての組み合わせで一致することを確かめる。

- [ ] **Step 2: 通ることを確認する**

Run: `bash tests/layer_rules_test.sh`
Expected: `FAIL=0` (対応づけが正しければ、すでに通る。落ちたら対応づけを直す)

- [ ] **Step 3: 2 つのスクリプトを直す。** ローカルの `RANK` を消し、`layer_rules.is_upward_ref(MAP[L], MAP[Q])` で判定する。`L`・`Q` が対応づけにない (`None` など) ときは、従来どおり検査しない (`L in MAP and Q in MAP` を条件に)。

- [ ] **Step 4: 既存のテストを実行する**

Run: `for t in tests/wpf_check_test.sh tests/winforms_check_test.sh tests/new_solution_wpf_test.sh tests/new_solution_winforms_test.sh; do bash $t | tail -1; done`
Expected: すべて `FAIL=0`

- [ ] **Step 5: Commit**

```bash
git add skills/wpf-check/scripts/wpf_check.py skills/winforms-check/scripts/winforms_check.py tests/layer_rules_test.sh
git commit -m "refactor: wpf_check.py・winforms_check.py が layer_rules を読む"
```

### Task 6: 定義が 1 か所だけであることの検査・配布先の動作・版と記録

**Files:**
- Test: `tests/layer_rules_test.sh`
- Modify: `VERSION` (2.109.1)、`CHANGELOG.md`、`docs/DESIGN.md` (層の規則の記述がある節。なければ足さない)

- [ ] **Step 1: 失敗するテストを足す** (`tests/layer_rules_test.sh`)
- `grep -rn "^UI_WORDS *=\|^RANK *=" skills --include=*.py` の結果が、`layer_rules.py` の 2 行だけ (完全一致)
- 配布先: `install/install.sh --skills-dir "$T/skills" --skills-only` で `$T` にコピーし、`$T/skills/mfc-check/scripts/mfc_check.py`・`wpf-check`・`winforms-check` を、別の cwd (`cd /`) から、固定の小さな入力 (テスト用の最小の `.vcxproj` / `.csproj` のフォルダ) で実行して、`ModuleNotFoundError` なしで終了すること

Run: `bash tests/layer_rules_test.sh`
Expected: Task 1〜5 が済んでいれば PASS。(定義が残っていれば、ここで落ちる)

- [ ] **Step 2: 版と記録を更新する。** `VERSION` を 2.109.1 に。`grep -rn "2\.109\.0" tests` で、版を固定しているテストがあれば、そのテストを、新しい版に合わせる (版の確認だけの変更は許す。これは挙動の変更ではない)。`CHANGELOG.md` に `## [2.109.1] 2026-11-29 (層の規則を layer_rules.py に集めた。挙動は変えない)` を足す: きっかけ (5 か所の複製)、変えたこと (5 つのスクリプトが読む。公開名は同じ)、確認 (既存のテストを書き換えずに通した、`layer_rules_test.sh`)、配布 (`install.sh --skills-only`。5 つのスキルが `add-project` に依存する)。

- [ ] **Step 3: 全テストを実行して、ベースラインと比べる**

Run: `for t in tests/*_test.sh; do echo "== $t"; bash "$t" 2>&1 | tail -1; done > $TMPDIR/after.txt; diff $TMPDIR/baseline.txt $TMPDIR/after.txt`
Expected: 差は、`layer_rules_test.sh` の行が増えるだけ。

- [ ] **Step 4: Commit**

```bash
git add tests/layer_rules_test.sh VERSION CHANGELOG.md docs
git commit -m "chore: v2.109.1 (層の規則の共有。挙動は変えない)"
```
