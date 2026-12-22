#!/usr/bin/env bash
# 把本机生成的 dist/ 同步到服务器。在你自己的电脑上运行，不要把密码或密钥写进仓库。
#
# 用法:
#   bash deploy/publish.sh user@服务器IP
#   bash deploy/publish.sh user@服务器IP /var/www/blog
#
# 依赖: ssh、rsync。登录方式用你本机已有的 SSH 密钥或交互输入。
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "用法: bash deploy/publish.sh user@服务器IP [远程目录]" >&2
  exit 1
fi

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REMOTE="$1"
REMOTE_DIR="${2:-/var/www/blog}"

cd "$ROOT"
if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -q -r requirements.txt
python scripts/build.py

if [[ ! -f dist/index.html ]]; then
  echo "构建失败：找不到 dist/index.html" >&2
  exit 1
fi

rsync -avz --delete dist/ "${REMOTE}:${REMOTE_DIR}/"
echo
echo "已同步到 ${REMOTE}:${REMOTE_DIR}/"
echo "用浏览器打开服务器公网 IP 或域名检查首页、文章页和关于页。"
