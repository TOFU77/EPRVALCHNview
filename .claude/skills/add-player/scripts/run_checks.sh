#!/bin/sh
# 画面の検査をまとめて流す。リポジトリの根から: sh .claude/skills/add-player/scripts/run_checks.sh [出力先]
# 出力先には各検査の結果 r_<名前>.txt と画像が入る。same は直前のコミット（HEAD）の画面と比べる。
set -u
S=$(cd "$(dirname "$0")" && pwd); OUT=${1:-${TMPDIR:-/tmp}/vccheck}; mkdir -p "$OUT"
rm -rf "$OUT/base"; mkdir "$OUT/base"; git archive HEAD docs | tar -x -C "$OUT/base" --strip-components=1
printf '%s\n' same hide anchor3 dom fjump anchor rel more launch kind order mem own srv mat over nov pan |
  xargs -P 5 -I{} sh -c "python '$S/{}.py' '$OUT' > '$OUT/r_{}.txt' 2>&1 || echo '{} が失敗（$OUT/r_{}.txt）'"
echo "--- 要約（bad・fails・errors が空、BAD と nb が 0、はみ出し 0 なら合格）"
grep -H "bad\|fails\|errors\|'nb'\|はみ出し\|辿った\|BAD" "$OUT"/r_*.txt | grep -v ":('" | sed "s|$OUT/r_||" | cut -c1-160
echo "order：BAD の行 $(grep -c BAD "$OUT/r_order.txt")　$(tail -n 1 "$OUT/r_hide.txt")　pan：$(tail -n 1 "$OUT/r_pan.txt")"
echo "--- same：HEAD から候補が変わったブロック（行の数と中身を見る）"; grep -vc "^ブロック" "$OUT/r_same.txt"
