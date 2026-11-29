# 層を足すときの --uses の向きの検査 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `add_layer.py` (C++) と `add_project.py` (.NET) が、新しい層の `--uses` の向きの違反を、何も書く前に止める。

**Architecture:** `solution_state.py` に `uses_violations` を足し (既存の `scan` / `claude_settings` / `assign_roles` で役割を求め、`layer_rules.is_upward_ref` で比べる)、2 つの作成スクリプトの `main()` が、`--uses` の存在確認の直後に呼ぶ。

**Tech Stack:** Python 3 標準ライブラリ、bash のテスト (`tests/*_test.sh`)。

**Spec:** `docs/superpowers/specs/2026-11-29-uses-direction-check-design.md`

## Global Constraints

- 規則は `layer_rules.is_upward_ref` を使う。新しい複製を作らない。
- **既存のテストは書き換えない。** 書き換えが要るなら止まって報告する。
- 違反は、終了コード 2 で止める (`die(msg)` の既定)。`--dry-run` でも止める。何も書かない。
- 検査しない: `--tests-only`、`presenter` / `screenmodel`、役割が `other` の新しい層、`RANK` にない役割の `--uses` 先、ソリューションにない名前、既存の違反。
- 標準ライブラリだけ。版は **2.110.0** (契約の変更)。
- レビュアーのサブエージェントは `model: opus` を明示する (fable は、先にユーザーに確認)。

## Review Focus

- 正しい向き (ロジック → データ) の `--uses` は、止めない。→ Task 2・3 のテスト。
- 既存の違反があるソリューションに、無関係な層を足しても、止めない。→ Task 1・2 のテスト。
- 役割が `other` の既存の層への `--uses`、`--role other` の新しい層は、止めない。→ Task 1・3 のテスト。
- `--uses` が複数あるとき、違反のあるものを、すべて 1 回で報告する (最初の 1 件で終わらない)。→ Task 1 のテスト。
- 違反のとき、`--dry-run` でも、何も作らず、終了コード 2。→ Task 2・3 のテスト。

---

### Task 1: solution_state.uses_violations

**Files:**
- Modify: `skills/add-project/scripts/solution_state.py` (`ref_issues` の近くに関数を足す)
- Create: `tests/uses_violations_test.sh`

**Interfaces:**
- Consumes: `scan(sln_dir)`、`claude_settings(sln_dir)`、`main_of(projects, settings)`、`assign_roles(projects, main_name, settings)`、`layer_rules.is_upward_ref`
- Produces: `uses_violations(sln_dir: str, new_name: str, new_role: str, uses: list[str]) -> list[str]`。違反ごとに 1 件。メッセージは `層の向きの違反: <new_name> (<new_role>) は、上の層 <u> (<役割>) を --uses できない (メイン → 画面 → ViewModel → ロジック → データ。下の層は、上の層を参照しない)`。`uses` の名前が `scan` の結果にない、または役割が `RANK` にない (other・test ほか) ときは、その名前を検査しない。

- [ ] **Step 1: ベースラインを取る**

Run: `for t in tests/*_test.sh; do echo "== $t"; bash "$t" 2>&1 | tail -1; done > $TMPDIR/baseline2.txt; grep -c "FAIL=[1-9]\|FAIL: [1-9]" $TMPDIR/baseline2.txt`
Expected: 0

- [ ] **Step 2: 失敗するテストを書く** (`tests/uses_violations_test.sh`。既存のテストと同じ `ok` / `PASS=` / `FAIL=` の形)

`new_solution.py "$D" --type wpf --layers data,logic --tests none` で作ったソリューションに対し、`solution_state` を `python3 -B -I` (`sys.path` にスクリプトのフォルダを足す) で import して検査する:
- `uses_violations(D, 'X', 'data', ['LogicLayer'])` が 1 件で、文言に `層の向きの違反` と `X (data)` と `LogicLayer (logic)` を含む
- `uses_violations(D, 'X', 'logic', ['DataLayer'])` が `[]`
- `uses_violations(D, 'X', 'logic', ['LogicLayer'])` が `[]` (同じ役割)
- `uses_violations(D, 'X', 'data', ['NoSuch'])` が `[]` (ソリューションにない名前)
- `uses_violations(D, 'X', 'other', ['LogicLayer'])` が `[]` (新しい層が `other`)
- 複数: `uses_violations(D, 'X', 'data', ['DataLayer', 'LogicLayer', 'WpfApp 相当のメイン名'])` で、違反が `LogicLayer` とメインの 2 件 (メインの名前は、`scan` で `role == 'main'` のもの)
- 明示した役割: `add_project.py "$D" ExtLayer --kind lib` で足し、`CLAUDE.md` の `- 層:` の行に `logic:ExtLayer` を含めたとき、`uses_violations(D, 'X', 'data', ['ExtLayer'])` が 1 件 (名前だけなら `other` で 0 件。`CLAUDE.md` に書かないときは 0 件であることも確かめる)
- 既存の違反は無視: `DataLayer.csproj` に `LogicLayer` への `ProjectReference` を手で足した状態でも、`uses_violations(D, 'Y', 'logic', ['DataLayer'])` は `[]`

- [ ] **Step 3: 失敗を確認する**

Run: `bash tests/uses_violations_test.sh`
Expected: FAIL (`uses_violations` がない)

- [ ] **Step 4: `uses_violations` を実装する**

`scan` / `claude_settings` / `main_of` / `assign_roles` で、`add_reference.py` の `main()` と同じ手順で役割つきの `projects` を作り、`uses` の各名前について、`projects` にあり、`is_upward_ref(new_role, projects[u]['role'])` なら、メッセージを足す。

- [ ] **Step 5: 通ることを確認する**

Run: `bash tests/uses_violations_test.sh`
Expected: `FAIL=0`

- [ ] **Step 6: Commit**

```bash
git add skills/add-project/scripts/solution_state.py tests/uses_violations_test.sh
git commit -m "feat: solution_state.uses_violations (層を足すときの --uses の向きの検査の本体)"
```

### Task 2: add_project.py (.NET) が検査する

**Files:**
- Modify: `skills/csharp-test-first/scripts/add_project.py` (`main()` の、`--uses` の存在確認の直後。`:1524` 付近)
- Test: `tests/add_project_test.sh` (末尾に追記。既存の行は書き換えない)

**Interfaces:**
- Consumes: `solution_state.uses_violations(sln_dir, new_name, new_role, uses)`
- 新しい層の役割: `a.kind` が `data` / `logic` / `viewmodel` ならそのまま。`lib` は `layer_rules.role_of_name(a.name)`。`presenter` / `screenmodel` は検査しない。`--tests-only` のときは、呼ばない。
- 読み込み: `<このファイル>/../../add-project/scripts` を `sys.path` に足して import する (`add_ui_host.py` と同じ形)。

- [ ] **Step 1: 失敗するテストを書く** (`tests/add_project_test.sh`)

`new_solution.py "$D" --type wpf --layers data,logic --tests none` で作ったソリューションに対し:
- `add_project.py "$D" Bad --kind data --uses LogicLayer` → 終了コード 2、出力に `層の向きの違反`、`$D/Bad` が作られない
- 同じ引数に `--dry-run` → 終了コード 2、何も作られない
- `add_project.py "$D" Ok --kind logic --uses DataLayer` → 終了コード 0 (正しい向き)
- `add_project.py "$D" Multi --kind data --uses LogicLayer --uses DataLayer` → 終了コード 2。出力に `LogicLayer` の違反 (`DataLayer` は同じ役割なので違反でない)
- `add_project.py "$D" Lib1 --kind lib --uses LogicLayer` → 名前 `Lib1` は `other` なので終了コード 0
- `--tests-only` は検査しない: 違反の組み合わせを `--tests-only` で呼んでも、`uses_violations` の理由では止まらない (止まる場合は、別の理由であることを、出力で確かめる)

- [ ] **Step 2: 失敗を確認する**

Run: `bash tests/add_project_test.sh | tail -5`
Expected: 追記した違反のテストが FAIL (いまは作られてしまう)

- [ ] **Step 3: `main()` に、検査を足す。** 違反があれば、すべてのメッセージを `die` で出す (1 件ずつ複数行にまとめて、1 回の `die`。終了コード 2)。

- [ ] **Step 4: テストを再実行する**

Run: `bash tests/add_project_test.sh | tail -2`
Expected: `FAIL=0` (既存の行も含めて)

- [ ] **Step 5: Commit**

```bash
git add skills/csharp-test-first/scripts/add_project.py tests/add_project_test.sh
git commit -m "feat: add_project.py が --uses の向きの違反を止める"
```

### Task 3: add_layer.py (C++) が検査する

**Files:**
- Modify: `skills/cpp-test-first/scripts/add_layer.py` (`--role` の引数、`main()` の `--uses` の存在確認の直後。`:1243-1246` 付近)
- Test: `tests/add_layer_test.sh` (末尾に追記)

**Interfaces:**
- Consumes: `solution_state.uses_violations`、`layer_rules.role_of_name`
- 引数: `--role data|logic|other` (既定: `layer_rules.role_of_name(a.name)`。`ui` / `viewmodel` / `main` を返したときは `other` として扱い、検査しない。`add_ui_host.py` が画面の層を作る)
- 検査の場所: `--tests-only` でないとき (`else:` の側、`uses = a.uses or []` の後)。

- [ ] **Step 1: 失敗するテストを書く** (`tests/add_layer_test.sh`。`make_sln` と `run_al` を使う)

`make_sln` のソリューションに `run_al "$D" DataLayer --tests none` と `run_al "$D" LogicLayer --tests none --uses DataLayer` を足した状態で:
- `run_al "$D" BadData --tests none --uses LogicLayer --role data` → 終了コード 2、`層の向きの違反`、`$D/BadData` が作られない
- 名前から: `run_al "$D" MoreData --tests none --uses LogicLayer` (名前に `Data` → data) → 終了コード 2
- `--dry-run` でも終了コード 2、何も作られない
- `run_al "$D" OkLogic --tests none --uses DataLayer --role logic` → 終了コード 0
- `run_al "$D" Free --tests none --uses LogicLayer --role other` → 終了コード 0 (止めない)
- `run_al "$D" Core --tests none --uses LogicLayer` (名前に語がない → other) → 終了コード 0
- 複数: `--uses DataLayer LogicLayer` の `--role data` → 出力に `LogicLayer` の違反 (`DataLayer` は同じ役割)
- `--tests-only` は検査しない

- [ ] **Step 2: 失敗を確認する**

Run: `bash tests/add_layer_test.sh | tail -5`
Expected: 追記した違反のテストが FAIL

- [ ] **Step 3: 実装する。** `--role` を `ap.add_argument('--role', choices=['data', 'logic', 'other'])` で足し、`main()` で、役割を決めて (`a.role or role_of_name(a.name)`、`data` / `logic` 以外は検査しない)、`uses_violations` の結果が空でなければ `die` (終了コード 2)。`add-project/scripts` は `sys.path` に足して import する。docstring の Usage にも `--role` を書く。

- [ ] **Step 4: テストを再実行する**

Run: `bash tests/add_layer_test.sh | tail -2`
Expected: `すべて OK` (既存の行も含めて)

- [ ] **Step 5: Commit**

```bash
git add skills/cpp-test-first/scripts/add_layer.py tests/add_layer_test.sh
git commit -m "feat: add_layer.py が --uses の向きの違反を止める (--role を足す)"
```

### Task 4: 記述・版・配布先・全体の確認

**Files:**
- Modify: `skills/add-project/SKILL.md` (層の向きの行: 「`--uses` に、上の層を指定する依頼は、その場で指摘する」の末尾に「(スクリプトも、止める)」。C++ の `--role` を、層の質問の節に 1 行)、`VERSION` (2.110.0)、`CHANGELOG.md`
- Test: `tests/uses_violations_test.sh` (配布先の動作を足す)

- [ ] **Step 1: 失敗するテストを足す** (`tests/uses_violations_test.sh`)

`install.sh --skills-dir "$T/skills" --skills-only` で配った場所の `add_layer.py` / `add_project.py` を、`cd /` から `python3 -B -I ... --help` で実行して、rc=0 であること。

Run: `bash tests/uses_violations_test.sh`
Expected: Task 2・3 が済んでいれば PASS。

- [ ] **Step 2: 記述と版を更新する。** `SKILL.md` は、大きさをほとんど増やさない (テストが大きさを固定していれば、その上限を守る)。`VERSION` を 2.110.0 に。`grep -rn "2\.109\.1" tests` で、版を固定するテストがあれば、新しい版に合わせる。`CHANGELOG.md` に `## [2.110.0] 2026-11-29 (層を足すときの --uses の向きを、スクリプトが止める。**契約の変更**)` を足す: きっかけ (作成時だけ検査が抜けていた)、変えたこと、契約の変更 (終了コード 2 になる入力が増える。`add_layer.py` に `--role`)、確認、配布 (`install.sh --skills-only`。`cpp-test-first` と `csharp-test-first` が `add-project` に依存する)。

- [ ] **Step 3: 全テストを実行して、ベースラインと比べる**

Run: `for t in tests/*_test.sh; do echo "== $t"; bash "$t" 2>&1 | tail -1; done > $TMPDIR/after2.txt; diff $TMPDIR/baseline2.txt $TMPDIR/after2.txt`
Expected: 差は、新規の `uses_violations_test.sh` の行と、追記で件数が増えた行だけ (FAIL なし)。

- [ ] **Step 4: Commit**

```bash
git add skills/add-project/SKILL.md tests VERSION CHANGELOG.md
git commit -m "chore: v2.110.0 (層を足すときの --uses の向きの検査)"
```
