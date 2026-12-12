#!/bin/zsh
# 16ファイル（2ファミリー × 2つの太さ × U+3000 の2版 × 合字の有無）をビルドして検証する
# argon → 源气等宽（Yuanqi Mono）、neon → 源灯等宽（Yuandeng Mono）
set -e
HERE="${0:A:h:h}"
PY="${PY:-$HERE/../tools/fpython}"   # 別の Python を使うときは PY=... で指定する
OUT="${OUT:-$HERE/build/out}"
LOGS="$HERE/build/logs"
mkdir -p "$OUT" "$LOGS"
jobs_list=()
for fam in argon neon; do for w in Regular Bold; do for nl in "" "--nl"; do for hs in "" "--hs"; do
  jobs_list+=("$fam $w $nl $hs")
done; done; done; done
printf '%s\n' "${jobs_list[@]}" | xargs -P ${JOBS:-4} -I{} zsh -c '
  set -- ${=1}
  fam=$1; w=$2; shift 2
  tag="$fam-$w${1:+-$1}${2:+-$2}"
  "'"$PY"'" "'"$HERE"'/scripts/build.py" --family $fam --weight $w "$@" --out "'"$OUT"'" > "'"$LOGS"'/$tag.log" 2>&1 && echo "built $tag" || echo "FAILED $tag"
' _ {}
"$PY" "$HERE/scripts/verify.py" "$OUT"/*.otf > "$LOGS/verify.txt" 2>&1 && echo "verify: all passed" || echo "verify: some failed"
