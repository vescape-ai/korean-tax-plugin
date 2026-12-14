#!/usr/bin/env bash
# 원본 references에 patches/references.patch를 덧댄 결과가 어댑터 references와 같은지 확인한다.
# 쓰임: bash scripts/check-references.sh  (주간 upstream-sync 검증 단계에서도 실행한다)
set -euo pipefail
cd "$(dirname "$0")/.."
root=$(pwd)
REF=plugins/korean-tax/skills/korean-tax/references
UP=upstream/korean-tax-agent/skills/tax/references
PATCH=patches/references.patch
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/$(dirname "$REF")"
cp -a "$UP" "$tmp/$REF"
(cd "$tmp" && git apply "$root/$PATCH")
diff -r "$tmp/$REF" "$REF"
echo "references = 원본 + $PATCH"
