#!/usr/bin/env bash
# 一键创建 GitHub 仓库并推送（需要本机已登录的 GITHUB_TOKEN）
# 用法：GITHUB_TOKEN=ghp_xxx ./scripts/push_github.sh [repo-name]
set -euo pipefail

REPO_NAME="${1:-douququ-gomoku}"
: "${GITHUB_TOKEN:?请先设置 GITHUB_TOKEN 环境变量}"

OWNER=$(curl -s -H "Authorization: Bearer ${GITHUB_TOKEN}" https://api.github.com/user \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['login'])")

echo "→ 创建仓库 ${OWNER}/${REPO_NAME}"
curl -s -X POST -H "Authorization: Bearer ${GITHUB_TOKEN}" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/user/repos \
  -d "{\"name\":\"${REPO_NAME}\",\"private\":false,\"description\":\"电子斗蛐蛐 · 五子棋 AI 竞技场：人机对战 / AI 互搏 / 智能复盘 / 棋谱导出\"}" \
  | python3 -c "import json,sys; d=json.load(sys.stdin); print('  ', d.get('html_url') or d.get('message'))"

git remote remove origin 2>/dev/null || true
git remote add origin "https://oauth2:${GITHUB_TOKEN}@github.com/${OWNER}/${REPO_NAME}.git"
git push -u origin main --tags
echo "✓ 已推送 ${OWNER}/${REPO_NAME}（含全部迭代提交与标签）"
