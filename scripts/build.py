#!/usr/bin/env python3
"""把 Markdown 文章和页面生成静态站点到 dist/。"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from datetime import date, datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

import markdown
import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parent.parent
POSTS_DIR = ROOT / "posts"
PAGES_DIR = ROOT / "pages"
TEMPLATES_DIR = ROOT / "templates"
STATIC_DIR = ROOT / "static"
CONFIG_PATH = ROOT / "config.yaml"
DEFAULT_OUT = ROOT / "dist"

CN_TZ = timezone(timedelta(hours=8))
SLUG_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$")
DATE_PREFIX_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-")


def load_config() -> dict:
    data = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8")) or {}
    defaults = {
        "title": "个人博客",
        "subtitle": "",
        "author": "博主",
        "description": "",
        "url": "https://example.com",
        "language": "zh-CN",
        "posts_on_index": 50,
    }
    defaults.update({k: v for k, v in data.items() if v is not None})
    defaults["url"] = str(defaults["url"]).rstrip("/")
    return defaults


def parse_front_matter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text
    meta = yaml.safe_load(parts[1]) or {}
    if not isinstance(meta, dict):
        raise ValueError("front matter 必须是 YAML 对象")
    return meta, parts[2].lstrip("\n")


def parse_date(value) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        return date.fromisoformat(value.strip())
    raise ValueError(f"无法解析日期: {value!r}")


def slug_from_path(path: Path, meta: dict) -> str:
    if meta.get("slug"):
        slug = str(meta["slug"]).strip()
    else:
        slug = DATE_PREFIX_RE.sub("", path.stem)
    if not SLUG_RE.match(slug):
        raise ValueError(f"{path.name}: slug 只能包含字母、数字、点、下划线和连字符，当前为 {slug!r}")
    return slug


def render_markdown(body: str) -> str:
    return markdown.markdown(
        body,
        extensions=["extra", "sane_lists", "smarty", "codehilite"],
        extension_configs={"codehilite": {"guess_lang": False, "css_class": "highlight"}},
        output_format="html",
    )


def first_paragraph(body: str) -> str:
    for block in re.split(r"\n\s*\n", body.strip()):
        line = re.sub(r"[#>*`\[\]\(\)_-]", "", block).strip()
        line = re.sub(r"\s+", " ", line)
        if line:
            return line[:120]
    return ""


def load_posts() -> list[dict]:
    posts = []
    seen = {}
    if not POSTS_DIR.exists():
        return posts
    for path in sorted(POSTS_DIR.glob("*.md")):
        meta, body = parse_front_matter(path.read_text(encoding="utf-8"))
        if meta.get("draft"):
            continue
        if "title" not in meta or "date" not in meta:
            raise ValueError(f"{path.name}: 需要 title 和 date")
        slug = slug_from_path(path, meta)
        if slug in seen:
            raise ValueError(f"重复的 slug {slug!r}: {seen[slug]} 与 {path.name}")
        seen[slug] = path.name
        post_date = parse_date(meta["date"])
        summary = str(meta.get("summary") or first_paragraph(body))
        posts.append(
            {
                "title": str(meta["title"]),
                "slug": slug,
                "date": post_date,
                "date_iso": post_date.isoformat(),
                "date_display": f"{post_date.year}年{post_date.month}月{post_date.day}日",
                "sample": bool(meta.get("sample")),
                "summary": summary,
                "html": render_markdown(body),
                "source": path.name,
            }
        )
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    return posts


def load_page(name: str) -> dict:
    path = PAGES_DIR / f"{name}.md"
    if not path.exists():
        raise FileNotFoundError(f"缺少页面文件: {path}")
    meta, body = parse_front_matter(path.read_text(encoding="utf-8"))
    return {
        "title": str(meta.get("title") or name),
        "html": render_markdown(body),
    }


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def rfc822(d: date) -> str:
    dt = datetime(d.year, d.month, d.day, 8, 0, tzinfo=CN_TZ)
    return format_datetime(dt)


def build_rss(site: dict, posts: list[dict]) -> str:
    items = []
    for post in posts:
        link = f"{site['url']}/posts/{post['slug']}/"
        desc = post["summary"] or post["title"]
        items.append(
            "\n".join(
                [
                    "    <item>",
                    f"      <title>{xml_escape(post['title'])}</title>",
                    f"      <link>{xml_escape(link)}</link>",
                    f"      <guid isPermaLink=\"true\">{xml_escape(link)}</guid>",
                    f"      <pubDate>{rfc822(post['date'])}</pubDate>",
                    f"      <description>{xml_escape(desc)}</description>",
                    "    </item>",
                ]
            )
        )
    last = rfc822(posts[0]["date"]) if posts else rfc822(date.today())
    channel_items = "\n".join(items)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n'
        "  <channel>\n"
        f"    <title>{xml_escape(site['title'])}</title>\n"
        f"    <link>{xml_escape(site['url'] + '/')}</link>\n"
        f"    <description>{xml_escape(site['description'])}</description>\n"
        f"    <language>{xml_escape(site['language'])}</language>\n"
        f"    <lastBuildDate>{last}</lastBuildDate>\n"
        f"{channel_items}\n"
        "  </channel>\n"
        "</rss>\n"
    )


def build_sitemap(site: dict, posts: list[dict]) -> str:
    urls = [f"{site['url']}/", f"{site['url']}/about/"]
    urls.extend(f"{site['url']}/posts/{p['slug']}/" for p in posts)
    body = "\n".join(f"  <url><loc>{xml_escape(u)}</loc></url>" for u in urls)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{body}\n"
        "</urlset>\n"
    )


def build(out_dir: Path) -> None:
    site = load_config()
    posts = load_posts()
    about = load_page("about")

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html"]),
    )

    index_posts = posts[: int(site["posts_on_index"])]
    write(
        out_dir / "index.html",
        env.get_template("index.html").render(site=site, posts=index_posts, nav="home", root="./"),
    )
    write(
        out_dir / "about" / "index.html",
        env.get_template("page.html").render(site=site, page=about, nav="about", root="../"),
    )
    write(
        out_dir / "404.html",
        env.get_template("404.html").render(site=site, nav="", root="./"),
    )

    for post in posts:
        write(
            out_dir / "posts" / post["slug"] / "index.html",
            env.get_template("post.html").render(site=site, post=post, nav="", root="../../"),
        )

    if STATIC_DIR.exists():
        shutil.copytree(STATIC_DIR, out_dir / "static")

    write(out_dir / "rss.xml", build_rss(site, posts))
    write(out_dir / "sitemap.xml", build_sitemap(site, posts))
    write(out_dir / "robots.txt", f"User-agent: *\nAllow: /\nSitemap: {site['url']}/sitemap.xml\n")

    print(f"已生成 {len(posts)} 篇文章 -> {out_dir}")


def main() -> int:
    parser = argparse.ArgumentParser(description="生成静态博客")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT, help="输出目录，默认 dist/")
    args = parser.parse_args()
    try:
        build(args.output.resolve())
    except Exception as exc:  # noqa: BLE001 — 给写作者看的简短错误
        print(f"构建失败: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
