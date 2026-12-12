#!/bin/zsh
# 构建并检查 16 个文件（2 个字族 × 2 种字重 × U+3000 两种版本 × 有无连字）
# argon → 源气等宽（Yuanqi Mono），neon → 源灯等宽（Yuandeng Mono）
set -e
HERE="${0:A:h:h}"
PY="${PY:-$HERE/../tools/fpython}"   # 使用其他 Python 时用 PY=... 指定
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
