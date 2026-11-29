#!/usr/bin/env python3
"""layer_rules.py - 層の規則 (役割の語・順位・上の層への参照の判定) を、1 か所に持つ。

読む側: solution_state.py / add_ui_host.py / mfc_check.py / wpf_check.py / winforms_check.py。
役割の名前: main / ui / viewmodel / logic / data。それ以外 (other / lib / test / None) は、順位を持たない。
順位 (RANK): 小さいほど上の層 (メイン → 画面 → ViewModel → ロジック → データ)。下の層は、上の層を参照しない。
"""
import re

UI_WORDS = ('ui', 'view', 'views', 'dialog', 'dialogs')
RANK = {'main': 0, 'ui': 1, 'viewmodel': 2, 'logic': 3, 'data': 4}


def split_words(name):
    return [w.lower() for w in re.findall(r'[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+', name)]


def is_ui_name(name):
    """名前に画面の語 (UI_WORDS) を含むか。ViewModel は 'View' を含むが、画面の層ではない。"""
    if 'viewmodel' in name.lower():
        return False
    return any(w in UI_WORDS for w in split_words(name))


def role_of_name(name):
    low = name.lower()
    if 'viewmodel' in low:          # ViewModels は 'View' を含むが、画面の層ではない (先に判定する)
        return 'viewmodel'
    if is_ui_name(name):
        return 'ui'
    if 'logic' in low:
        return 'logic'
    if 'data' in low:
        return 'data'
    return 'other'


def is_upward_ref(frm, to):
    """frm が to を参照すると、上の層への参照 (向きの違反) か。両方が RANK にあるときだけ判定する。"""
    return frm in RANK and to in RANK and RANK[frm] > RANK[to]
