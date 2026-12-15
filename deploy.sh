#!/usr/bin/env bash
# 콘텐츠 인박스 배포 — main · gh-pages 푸시 + GitHub Pages 확인
# 사용: bash projects/content-inbox/deploy.sh
set -euo pipefail

cd "$(dirname "$0")"
REPO="achiever2520/content-inbox"
URL="https://achiever2520.github.io/content-inbox/"

git config user.name >/dev/null 2>&1 || git config user.name "achiever2520"
git config user.email >/dev/null 2>&1 || git config user.email "achiever2520@users.noreply.github.com"

if [ ! -d .git ]; then
  git init -b main
fi
git add -A
git diff --cached --quiet || git commit -m "feat: 콘텐츠 인박스 — 아이디어 인박스·5단 디벨롭·키워드/유튜브 벤치마크 ($(date +%Y-%m-%d))"

git remote get-url origin >/dev/null 2>&1 || git remote add origin "https://github.com/${REPO}.git"

git push -u origin main
# gh-pages = main과 같은 트리(같은 커밋)로 푸시 → Pages가 루트에서 서비스
git push -f origin main:gh-pages

echo "→ Pages 활성화 시도"
gh api -X POST "repos/${REPO}/pages" \
  -f "source[branch]=gh-pages" -f "source[path]=/" >/dev/null 2>&1 \
  || gh api -X PUT "repos/${REPO}/pages" \
       -f "source[branch]=gh-pages" -f "source[path]=/" >/dev/null 2>&1 \
  || echo "  (Pages API 권한 없음 — GitHub Settings → Pages 에서 gh-pages 선택 필요)"

echo "→ 라이브 확인 (최대 3분 대기)"
for i in $(seq 1 36); do
  code=$(curl -s -o /dev/null -w "%{http_code}" "$URL" || true)
  echo "  [$i] HTTP $code"
  [ "$code" = "200" ] && { echo "LIVE: $URL"; exit 0; }
  sleep 5
done
echo "아직 200이 아닙니다. Pages 빌드 상태를 확인하세요: gh api repos/${REPO}/pages/builds/latest"
exit 1
