#!/usr/bin/env bash
# 在 Ubuntu 云主机上首次安装 nginx 并准备站点目录。
# 用法（在服务器上、仓库根目录执行）:
#   sudo bash deploy/install.sh
# 可选环境变量:
#   BLOG_ROOT=/var/www/blog
#   SERVER_NAME="dexianglaike.cn www.dexianglaike.cn"
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "请用 root 或 sudo 运行: sudo bash deploy/install.sh" >&2
  exit 1
fi

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BLOG_ROOT="${BLOG_ROOT:-/var/www/blog}"
SERVER_NAME="${SERVER_NAME:-dexianglaike.cn www.dexianglaike.cn}"
NGINX_SITE="/etc/nginx/sites-available/blog"

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y nginx rsync

mkdir -p "$BLOG_ROOT"
if [[ ! -f "$BLOG_ROOT/index.html" ]]; then
  cat > "$BLOG_ROOT/index.html" <<'EOF'
<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>博客尚未发布</title></head>
<body><p>nginx 已就绪。请在本机构建后，把 dist/ 同步到本目录。</p></body></html>
EOF
fi

sed "s/server_name .*;/server_name ${SERVER_NAME};/" "$ROOT/deploy/nginx.conf" > "$NGINX_SITE"
# 若自定义了站点目录，同步改 root
if [[ "$BLOG_ROOT" != "/var/www/blog" ]]; then
  sed -i "s#root /var/www/blog;#root ${BLOG_ROOT};#" "$NGINX_SITE"
fi

ln -sfn "$NGINX_SITE" /etc/nginx/sites-enabled/blog
if [[ -L /etc/nginx/sites-enabled/default ]]; then
  rm -f /etc/nginx/sites-enabled/default
fi

nginx -t
systemctl enable nginx
systemctl reload nginx

echo
echo "nginx 已安装并启动。"
echo "站点目录: $BLOG_ROOT"
echo "配置文件: $NGINX_SITE"
echo "请确认阿里云安全组已放行 TCP 80（若要用 HTTPS 再放行 443）。"
echo "然后把构建好的 dist/ 同步到 $BLOG_ROOT ，参见 docs/部署.md"
