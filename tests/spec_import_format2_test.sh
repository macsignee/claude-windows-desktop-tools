#!/usr/bin/env bash
# spec_import_format2_test.sh - spec_import.read_spec / cases_text (仕様書の形式 1・2) を検証する。Windows も .NET も不要。
# Usage: tests/spec_import_format2_test.sh      (最後に PASS/FAIL の件数。失敗があれば rc=1)
export LC_ALL=C
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SD="$ROOT/skills/new-solution/scripts"
T="${TMPDIR:-/tmp}/specfmt2_$$"
rm -rf "$T"; mkdir -p "$T"
trap 'rm -rf "$T"' EXIT
pass=0; fail=0
ok() { if [ "$2" = 1 ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $1"; fi; }

# py <式...>: spec_import を import して、標準入力のファイル $F を text として実行する
py() { F="$1" SD="$SD" python3 -I -c "
import os, sys
sys.path.insert(0, os.environ['SD'])
import spec_import as s
text = open(os.environ['F'], encoding='utf-8-sig').read().replace('\r\n', '\n')
$2
"; }

cat > "$T/v2.md" <<'MD'
# 税込み計算

- 状態: 確定
- 日付: 2026-11-20
- 形式: 2
- AC 採番: 4

## 目的
税込金額を計算する。

## 具体例
| ID | 入力 | 期待する出力 | 補足 |
|---|---|---|---|
| AC-1 | 100円 x 3, 8% | 324 | |
| AC-4 | 0円 | 0 | 境界 |

## 境界値と異常系
| ID | ケース | 振る舞い | 補足 |
|---|---|---|---|
| AC-3 | 数量 0 | 例外 | |

## 変更履歴
- 2026-11-20: 形式 2 へ移行 (E1→AC-1, E2→AC-2, B1→AC-3)
- 2026-11-25: AC-2 を削除、AC-4 を追加
MD

r=$(py "$T/v2.md" "d = s.read_spec(text); print(d['format'], d['counter'], [e['id'] for e in d['examples']], [b['id'] for b in d['bounds']])")
ok "v2: format=2 counter=4 ids ($r)" "$([ "$r" = "2 4 ['AC-1', 'AC-4'] ['AC-3']" ] && echo 1 || echo 0)"
r=$(py "$T/v2.md" "d = s.read_spec(text); print(d['examples'][0]['cells'][:2] == ['100円 x 3, 8%', '324'])")
ok "v2: cells は ID 列を除く" "$([ "$r" = True ] && echo 1 || echo 0)"

# v1
cat > "$T/v1.md" <<'MD'
# 税込み計算

- 状態: 確定

## 具体例
| 入力 | 期待する出力 | 補足 |
|---|---|---|
| 100円 x 3, 8% | 324 | |
| 0円 | 0 | 境界 |

## 境界値と異常系
| ケース | 振る舞い |
|---|---|
| 数量 0 | 例外 |
|  |  |
MD
r=$(py "$T/v1.md" "d = s.read_spec(text); print(d['format'], d['counter'], [e['id'] for e in d['examples']], [b['id'] for b in d['bounds']])")
ok "v1: format=1 id は E1 E2 / B1 ($r)" "$([ "$r" = "1 None ['E1', 'E2'] ['B1']" ] && echo 1 || echo 0)"

# CRLF + BOM
{ printf '\xef\xbb\xbf'; sed 's/$/\r/' "$T/v2.md"; } > "$T/v2crlf.md"
r=$(py "$T/v2crlf.md" "d = s.read_spec(text); print(d['format'], d['counter'], [e['id'] for e in d['examples']], [b['id'] for b in d['bounds']])")
ok "v2: CRLF + BOM でも同じ ($r)" "$([ "$r" = "2 4 ['AC-1', 'AC-4'] ['AC-3']" ] && echo 1 || echo 0)"
r=$(F="$T/v2crlf.md" SD="$SD" python3 -I -c "
import os, sys
sys.path.insert(0, os.environ['SD'])
import spec_import as s
print(s.read_spec(open(os.environ['F'], encoding='utf-8').read())['format'])")
ok "v2: BOM・CRLF のままの文字列でも読める ($r)" "$([ "$r" = 2 ] && echo 1 || echo 0)"

# cases_text
r=$(py "$T/v2.md" "d = s.read_spec(text); o = s.cases_text('docs/specs/tax.md', 't', d['examples'], d['bounds'], 'MSTest', fmt=2); print('- [ ] AC-1: 100円 x 3, 8% → 324' in o and '- [ ] AC-3: 数量 0 → 例外' in o and '(E)' not in o and '(B)' not in o and '## 具体例\n' in o and '## 境界値と異常系\n' in o)")
ok "v2: cases_text(fmt=2)" "$([ "$r" = True ] && echo 1 || echo 0)"
r=$(py "$T/v1.md" "d = s.read_spec(text); o = s.cases_text('x', 't', d['examples'], d['bounds'], 'k'); print('## 具体例 (E)' in o and '- [ ] E2: 0円 → 0 (境界)' in o and '- [ ] B1: 数量 0 → 例外' in o)")
ok "v1: cases_text(fmt=1)" "$([ "$r" = True ] && echo 1 || echo 0)"

# SpecError
bad() { # bad <名前> <期待するメッセージの一部> <python で text を作る式>
  printf '%s' "$3" > "$T/bad.md"
  r=$(py "$T/bad.md" "
try:
    s.read_spec(text); print('NOERR')
except s.SpecError as e:
    print('ERR', e)")
  ok "bad: $1 ($r)" "$(case "$r" in "ERR "*"$2"*) echo 1 ;; *) echo 0 ;; esac)"
}
H=$'# t\n\n- 形式: 2\n- AC 採番: 4\n\n'
EX=$'## 具体例\n| ID | 入力 | 期待する出力 | 補足 |\n|---|---|---|---|\n| AC-1 | a | b | |\n\n'
bad "形式 3" "未対応" $'# t\n\n- 形式: 3\n- AC 採番: 1\n\n'"$EX"
bad "ID の列なし" "ID の列" "$H"$'## 具体例\n| 入力 | 期待する出力 | 補足 |\n|---|---|---|\n| a | b | |\n'
bad "ID が先頭でない" "ID の列" "$H"$'## 具体例\n| 入力 | ID | 期待する出力 |\n|---|---|---|\n| a | AC-1 | b |\n'
bad "ID 重複" "重複" "$H$EX"$'## 境界値と異常系\n| ID | ケース | 振る舞い | 補足 |\n|---|---|---|---|\n| AC-1 | x | y | |\n'
bad "採番が最大の ID より小さい" "採番" $'# t\n\n- 形式: 2\n- AC 採番: 2\n\n'"$EX"$'## 境界値と異常系\n| ID | ケース | 振る舞い | 補足 |\n|---|---|---|---|\n| AC-4 | x | y | |\n'
bad "採番の行なし" "採番" $'# t\n\n- 形式: 2\n\n'"$EX"
bad "ID が AC-x" "ID の形" "$H"$'## 具体例\n| ID | 入力 | 期待する出力 | 補足 |\n|---|---|---|---|\n| AC-x | a | b | |\n'

# P1-P3: 形式の行の表記ゆれ・欠落・ID の形
r=$(printf '%s' "${H//形式: 2/形式：2}$EX" > "$T/fw.md"; py "$T/fw.md" "d = s.read_spec(text); print(d['format'], d['counter'], [e['id'] for e in d['examples']])")
ok "v2: 全角コロン「形式：2」を受け付ける ($r)" "$([ "$r" = "2 4 ['AC-1']" ] && echo 1 || echo 0)"
r=$(printf '%s' "${H//形式: 2/形式 : 2}${EX}" > "$T/sp.md"; py "$T/sp.md" "d = s.read_spec(text); print(d['format'], d['counter'], [e['id'] for e in d['examples']])")
ok "v2: 「形式 : 2」を受け付ける ($r)" "$([ "$r" = "2 4 ['AC-1']" ] && echo 1 || echo 0)"
bad "形式 1 に AC 採番の行" "形式: 2" $'# t\n\n- AC 採番: 1\n\n## 具体例\n| 入力 | 期待する出力 |\n|---|---|\n| a | b |\n'
bad "形式 1 に AC 採番の行 (全角コロン)" "形式: 2" $'# t\n\n- AC 採番：1\n\n## 具体例\n| 入力 | 期待する出力 |\n|---|---|\n| a | b |\n'
bad "形式の行がなく、表の先頭が ID" "形式: 2" $'# t\n\n'"$EX"
bad "形式の行がなく、境界値の表の先頭が ID" "形式: 2" $'# t\n\n## 境界値と異常系\n| ID | ケース | 振る舞い |\n|---|---|---|\n| AC-1 | a | b |\n'
bad "形式の値が空" "値が空" $'# t\n\n- 形式:\n- AC 採番: 1\n\n'"$EX"
bad "形式の値が数字でない" "未対応" $'# t\n\n- 形式: x\n\n'"$EX"
bad "AC-01 (先頭の 0)" "ID の形" "$H"$'## 具体例\n| ID | 入力 | 期待する出力 | 補足 |\n|---|---|---|---|\n| AC-01 | a | b | |\n'
bad "AC-0" "ID の形" "$H"$'## 具体例\n| ID | 入力 | 期待する出力 | 補足 |\n|---|---|---|---|\n| AC-0 | a | b | |\n'

# すべて空の行は、数えず、除く
printf '%s' "$H$EX" | sed 's/^| AC-1 | a | b | |$/| AC-1 | a | b | |\n| | | | |/' > "$T/empty.md"
r=$(py "$T/empty.md" "d = s.read_spec(text); print(len(d['examples']), [e['id'] for e in d['examples']])")
ok "v2: すべて空の行は除く ($r)" "$([ "$r" = "1 ['AC-1']" ] && echo 1 || echo 0)"

echo "PASS=$pass FAIL=$fail"
[ "$fail" = 0 ]
