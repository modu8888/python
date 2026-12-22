# 个人博客

轻量静态博客：用 Markdown 写文章，本地生成 HTML，服务器上只用 nginx 提供页面。适合偶尔写作，也适合内存不大的云主机（例如 2 核 2 GB 的 Ubuntu 经济型 ECS）。

运行时不需要数据库、不需要 Node，也不需要常驻 Python 进程。

## 你平时要做的事

新增一篇文章 = 在 `posts/` 里写一个 Markdown 文件。详见 [docs/写作.md](docs/写作.md)。

## 本地预览

需要 Python 3.10 或更新版本。若在 Ubuntu 上提示缺少 `venv`，先执行：`sudo apt-get install -y python3-venv python3-pip`。

```bash
bash scripts/preview.sh
```

浏览器打开 <http://127.0.0.1:8000> 。首页是文章列表，点进一篇可看正文，导航里有「关于」和 RSS。

也可以分步执行：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/build.py
python -m http.server 8000 --directory dist --bind 127.0.0.1
```

生成结果在 `dist/`。改完文章或 `config.yaml` 后重新运行 `python scripts/build.py`。

仓库里自带三篇**示例文章**和一份占位「关于」页，方便先看效果。正式使用前请改 `config.yaml`、`pages/about.md`，并删掉示例文章。

## 部署

服务器操作说明见 [docs/部署.md](docs/部署.md)。概要：

正式域名是 `dexianglaike.cn`。

1. 在阿里云解析里把 `@` 和 `www` 的 A 记录指到 ECS 公网 IP
2. 在 Ubuntu 上安装 nginx：`sudo bash deploy/install.sh`
3. 在自己电脑上构建并同步：`bash deploy/publish.sh 用户名@服务器IP`
4. 解析生效后，在服务器上申请 HTTPS 证书（见部署说明）

证书和密钥不要写进本仓库。

本仓库不包含任何服务器密码或密钥。

## 目录

| 路径 | 作用 |
| --- | --- |
| `posts/` | 文章，一篇一个 `.md` |
| `pages/about.md` | 关于页 |
| `config.yaml` | 站点标题、作者、网址 |
| `templates/`、`static/` | 页面模板和样式 |
| `scripts/build.py` | 生成静态站点 |
| `deploy/` | nginx 配置与安装、发布脚本 |
