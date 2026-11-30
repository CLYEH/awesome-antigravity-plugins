#!/usr/bin/env python3
"""Zero-dependency bilingual SEO & App-Store-grade static site generator for Awesome Antigravity Plugins.

Compiles README.md (English) and README_CN.md (Simplified Chinese) into a fast,
pre-rendered static HTML directory featuring:
  - Precision Carbon Dark & Alabaster Light dual theme (zero AI purple-gradient slop)
  - 3-zone Bento cards with GitHub org/author avatars, monogram fallbacks, decomposed micro-tags,
    clean disambiguated titles, one-click Catalog ID & git clone copy, and Grid/List view toggle
  - Command-K (⌘K / /) instant search + capability surface pills + trust-tier filters + live scroll-spy
  - Full static HTML5 pre-rendering for Googlebot + reciprocal hreflang + Canonical + OpenGraph
  - Rich JSON-LD (@graph: WebSite + CollectionPage + ItemList + FAQPage), sitemap.xml, robots.txt, llms.txt
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import html
import json
import os
from pathlib import Path
import re
import shutil
import unicodedata
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SITE_URL = "https://bitq-m.github.io/awesome-antigravity-plugins"
REPO_URL = "https://github.com/biTQ-m/awesome-antigravity-plugins"
OG_IMAGE_URL = "https://opengraph.githubassets.com/1/biTQ-m/awesome-antigravity-plugins"

HEADING_RE = re.compile(r"^(#{2,3})\s+(.+?)\s*$")
BULLET_RE = re.compile(
    r"^- (🛡️|🟢|🔵|🟡|🔴) \*\*\[([^\]]+)\]\((https://[^)]+)\)\*\*"
    r"(?:\s*(?:\(|（)\[(?:Repo|源码仓库|源码)\]\((https://[^)]+)\)(?:\)|）))?"
    r"\s+—\s+(.+)$"
)
TRAILING_TAG_RE = re.compile(r"^(.*?)\s*`([^`]+)`\s*$")
TABLE_ROW_RE = re.compile(
    r"^\|\s*🛡️\s+\*\*([^*]+)\*\*\s*\|\s*`((?:antigravity-plugins-(?:official|partners))/plugin/[a-z0-9_-]+)`([^|]*)\|\s*(.+?)\s*\|$"
)
REPO_LINK_IN_CELL_RE = re.compile(r"\[(?:Repo|源码)\]\((https://[^)]+)\)")
INLINE_CODE_RE = re.compile(r"`([^`]+)`")
INLINE_LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^)]+)\)")
INLINE_BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")
PAREN_DISAMBIG_RE = re.compile(r"^(.*?)\s*\(`([^`]+)`\)\s*$")

SKIP_SECTIONS = {
    "Contents",
    "目录导航",
    "Quick Install & Plugin Anatomy",
    "快速安装指南与标准插件结构",
    "Installing Plugins",
    "安装与管理插件",
    "Standard Plugin Directory Layout",
    "标准插件目录解剖",
    "Contributing",
    "贡献与收录规范",
    "Listed Badge",
    "收录徽章",
    "License",
    "开源协议",
}

TIER_META = {
    "🛡️": {
        "key": "official",
        "en": "Verified",
        "en_full": "Official / Verified Partner",
        "zh": "官方认证",
        "zh_full": "官方及认证合作伙伴扩展",
    },
    "🟢": {
        "key": "standard",
        "en": "Sandboxed",
        "en_full": "Standard Sandboxed Surface",
        "zh": "标准沙箱",
        "zh_full": "基于官方插件标准沙箱构建",
    },
    "🔵": {
        "key": "extended",
        "en": "Extended",
        "en_full": "Extended Runtime / Bridge",
        "zh": "扩展桥接",
        "zh_full": "跨进程桥接 / 系统 GUI / CDP 增强",
    },
    "🟡": {
        "key": "patcher",
        "en": "Patcher",
        "en_full": "Client Bundle Patcher / Binary",
        "zh": "客户端补丁",
        "zh_full": "涉及客户端包体修改或含预编译二进制",
    },
    "🔴": {
        "key": "alert",
        "en": "Audit",
        "en_full": "Link / Security Audit Pending",
        "zh": "待巡检",
        "zh_full": "仓库暂时不可达或待安全复核",
    },
}

MONOCHROME_HUES = [
    ("#0EA5E9", "#2563EB"),
    ("#10B981", "#059669"),
    ("#F59E0B", "#EA580C"),
    ("#6366F1", "#7C3AED"),
    ("#EC4899", "#E11D48"),
    ("#14B8A6", "#0891B2"),
    ("#8B5CF6", "#C026D3"),
    ("#F97316", "#DC2626"),
]

CATEGORY_PALETTES = [
    {
        "color": "#38BDF8",
        "soft": "rgba(56, 189, 248, 0.14)",
        "border": "rgba(56, 189, 248, 0.30)",
        "svg": '<svg width="16" height="16" viewBox="0 0 16 16" fill="none"><rect x="1.8" y="2.5" width="12.4" height="11" rx="2.2" stroke="currentColor" stroke-width="1.4"/><path d="M10.2 2.5v11M1.8 6h8.4" stroke="currentColor" stroke-width="1.4"/></svg>',
    },
    {
        "color": "#34D399",
        "soft": "rgba(52, 211, 153, 0.14)",
        "border": "rgba(52, 211, 153, 0.30)",
        "svg": '<svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M1.5 8.5h2.8l1.9-4.2 3.1 7.4 2.1-3.2h3.1" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    },
    {
        "color": "#A78BFA",
        "soft": "rgba(167, 139, 250, 0.15)",
        "border": "rgba(167, 139, 250, 0.32)",
        "svg": '<svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M8.8 1.6L3.4 9h4.1l-.9 5.4L12.6 7H8.5l.3-5.4z" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></svg>',
    },
    {
        "color": "#F472B6",
        "soft": "rgba(244, 114, 182, 0.14)",
        "border": "rgba(244, 114, 182, 0.30)",
        "svg": '<svg width="16" height="16" viewBox="0 0 16 16" fill="none"><circle cx="8" cy="8" r="6" stroke="currentColor" stroke-width="1.4"/><path d="M2.2 8h11.6M8 2c1.9 1.8 1.9 10.2 0 12M8 2c-1.9 1.8-1.9 10.2 0 12" stroke="currentColor" stroke-width="1.3"/></svg>',
    },
    {
        "color": "#FB923C",
        "soft": "rgba(251, 146, 60, 0.14)",
        "border": "rgba(251, 146, 60, 0.30)",
        "svg": '<svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M6.4 9.6l3.2-3.2M5.2 11.5l-1.3 1.3a2.4 2.4 0 01-3.4-3.4l1.3-1.3m9-2.2l1.3-1.3a2.4 2.4 0 00-3.4-3.4L7.4 2.5" stroke="currentColor" stroke-width="1.45" stroke-linecap="round"/></svg>',
    },
    {
        "color": "#2DD4BF",
        "soft": "rgba(45, 212, 191, 0.14)",
        "border": "rgba(45, 212, 191, 0.30)",
        "svg": '<svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M8 1.5l5.2 2.1v4c0 3.3-2.2 6.3-5.2 7.1-3-.8-5.2-3.8-5.2-7.1v-4L8 1.5z" stroke="currentColor" stroke-width="1.4"/><path d="M5.7 8l1.6 1.6 3.1-3.2" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    },
    {
        "color": "#818CF8",
        "soft": "rgba(129, 140, 248, 0.15)",
        "border": "rgba(129, 140, 248, 0.32)",
        "svg": '<svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M8 1.8l5.5 3.1v6.2L8 14.2 2.5 11.1V4.9L8 1.8z" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/><path d="M2.5 4.9L8 8l5.5-3.1M8 8v6.2" stroke="currentColor" stroke-width="1.4"/></svg>',
    },
    {
        "color": "#FBBF24",
        "soft": "rgba(251, 191, 36, 0.14)",
        "border": "rgba(251, 191, 36, 0.30)",
        "svg": '<svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M8 2L2 5.3 8 8.6l6-3.3L8 2zM2 8.2l6 3.3 6-3.3M2 11.1l6 3.3 6-3.3" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    },
    {
        "color": "#E879F9",
        "soft": "rgba(232, 121, 249, 0.14)",
        "border": "rgba(232, 121, 249, 0.30)",
        "svg": '<svg width="16" height="16" viewBox="0 0 16 16" fill="none"><circle cx="8" cy="8" r="6" stroke="currentColor" stroke-width="1.4"/><circle cx="6" cy="6.2" r="1" fill="currentColor"/><circle cx="10" cy="6.2" r="1" fill="currentColor"/><circle cx="5.6" cy="9.8" r="1" fill="currentColor"/></svg>',
    },
    {
        "color": "#4ADE80",
        "soft": "rgba(74, 222, 128, 0.14)",
        "border": "rgba(74, 222, 128, 0.30)",
        "svg": '<svg width="16" height="16" viewBox="0 0 16 16" fill="none"><circle cx="8" cy="8" r="6" stroke="currentColor" stroke-width="1.4"/><circle cx="8" cy="8" r="2.2" stroke="currentColor" stroke-width="1.4"/><path d="M8 8l4.2-4.2" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>',
    },
]


def tag_tone_class(tag: str) -> str:
    low = tag.lower()
    if any(k in low for k in ("sidecar", "aux pane", "sidebar", "desktop ui", "ui", "workbench")):
        return "tone-sky"
    if any(k in low for k in ("mcp", "acp", "bridge", "server", "harness", "↔")):
        return "tone-violet"
    if any(k in low for k in ("skill", "subagent", "rules", "swarm", "sdd", "agent", "精选")):
        return "tone-emerald"
    if any(k in low for k in ("hud", "statusline", "hook", "cli", "tui", "tray", "tracker")):
        return "tone-amber"
    if any(k in low for k in ("zh-", "pt-", "rtl", "theme", "companion", "pet")):
        return "tone-rose"
    return "tone-cyan"


def slugify(heading: str) -> str:
    text = re.sub(r"`([^`]*)`", r"\1", heading.strip()).lower()
    out: list[str] = []
    for ch in text:
        if ch == " ":
            out.append("-")
        elif ch in "-_":
            out.append(ch)
        elif unicodedata.category(ch).startswith(("L", "N")):
            out.append(ch)
    return "".join(out) or "section"


def render_inline_md(text: str) -> str:
    """Safely escape HTML while rendering inline `code` and [links](https://...)."""
    tokens: list[str] = []

    def save_token(rendered: str) -> str:
        idx = len(tokens)
        tokens.append(rendered)
        return f"\x00TOK{idx}\x00"

    def repl_code(m: re.Match[str]) -> str:
        return save_token(f"<code>{html.escape(m.group(1))}</code>")

    def repl_link(m: re.Match[str]) -> str:
        label = html.escape(m.group(1))
        url = html.escape(m.group(2), quote=True)
        return save_token(f'<a href="{url}" target="_blank" rel="noopener">{label}</a>')

    def repl_bold(m: re.Match[str]) -> str:
        return save_token(f"<strong>{html.escape(m.group(1))}</strong>")

    staged = INLINE_CODE_RE.sub(repl_code, text)
    staged = INLINE_LINK_RE.sub(repl_link, staged)
    staged = INLINE_BOLD_RE.sub(repl_bold, staged)
    escaped = html.escape(staged)
    for idx, tok in enumerate(tokens):
        escaped = escaped.replace(f"\x00TOK{idx}\x00", tok)
    return escaped


def strip_md(text: str) -> str:
    cleaned = INLINE_LINK_RE.sub(r"\1", text)
    cleaned = INLINE_CODE_RE.sub(r"\1", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def split_display_name(raw_name: str) -> tuple[str, str]:
    r"""Extract clean display title and optional disambiguation slug from `Name (\`slug\`)`."""
    m = PAREN_DISAMBIG_RE.match(raw_name.strip())
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return raw_name.replace("`", "").strip(), ""


def parse_github_owner_repo(url: str) -> tuple[str, str]:
    if not url:
        return "", ""
    parsed = urlparse(url)
    if parsed.netloc.lower() != "github.com":
        return "", ""
    parts = [p for p in parsed.path.strip("/").split("/") if p]
    if len(parts) >= 2:
        return parts[0], parts[1]
    return "", ""


def compute_monogram(title: str) -> str:
    words = re.findall(r"[A-Za-z0-9]+", title)
    if len(words) >= 2:
        if words[0].upper() in {"AGY", "ANTIGRAVITY", "GOOGLE"} and len(words) >= 3:
            return (words[1][0] + words[2][0]).upper()
        return (words[0][0] + words[1][0]).upper()
    if words:
        return words[0][:2].upper()
    for ch in title:
        if ch.strip():
            return ch
    return "AG"


def split_micro_tags(tag_str: str) -> list[str]:
    if not tag_str:
        return []
    parts: list[str] = []
    for chunk in re.split(r"\s*[·+]\s*", tag_str):
        cleaned = chunk.strip()
        if cleaned:
            parts.append(cleaned)
    return parts[:4]


def detect_surfaces(item: dict) -> list[str]:
    blob = f"{item['tag']} {item['category']} {item['subcategory']} {item['desc_plain']}".lower()
    surfaces: list[str] = []
    if item["kind"] == "marketplace":
        surfaces.append("marketplace")
    if "sidecar" in blob or "aux pane" in blob or "aux_pane" in blob or "辅助面板" in blob or "辅助栏" in blob:
        surfaces.append("sidecar")
    if "mcp app" in blob or "ui://" in blob or "mcp server" in blob or "mcp" in blob:
        surfaces.append("mcp")
    if "hud" in blob or "statusline" in blob or "status line" in blob or "灵动岛" in blob or "状态栏" in blob or "悬浮窗" in blob:
        surfaces.append("hud")
    if "skill" in blob or "subagent" in blob or "swarm" in blob or "技能" in blob or "智能体" in blob:
        surfaces.append("skills")
    if "theme" in blob or "zh-" in blob or "rtl" in blob or "汉化" in blob or "主题" in blob or "localization" in blob:
        surfaces.append("themes")
    return surfaces


def parse_catalog(readme_path: Path) -> tuple[list[dict], list[dict], Counter[str]]:
    lines = readme_path.read_text(encoding="utf-8").splitlines()
    categories: list[dict] = []
    flat_items: list[dict] = []
    tier_counts: Counter[str] = Counter()
    slug_counts: Counter[str] = Counter()

    current_h2: dict | None = None
    current_group: dict | None = None
    in_skip_h2 = False

    for line in lines:
        hm = HEADING_RE.match(line)
        if hm:
            level, title = hm.group(1), hm.group(2).strip()
            if title in SKIP_SECTIONS:
                if level == "##":
                    in_skip_h2 = True
                    current_h2 = None
                    current_group = None
                continue

            base_slug = slugify(title)
            seen = slug_counts[base_slug]
            slug_counts[base_slug] += 1
            slug = base_slug if seen == 0 else f"{base_slug}-{seen}"

            if level == "##":
                in_skip_h2 = False
                current_h2 = {
                    "title": title.replace("`", ""),
                    "slug": slug,
                    "intro": "",
                    "groups": [],
                }
                categories.append(current_h2)
                current_group = {
                    "title": "",
                    "slug": slug,
                    "items": [],
                }
                current_h2["groups"].append(current_group)
            elif level == "###" and not in_skip_h2 and current_h2 is not None:
                current_group = {
                    "title": title.replace("`", ""),
                    "slug": slug,
                    "items": [],
                }
                current_h2["groups"].append(current_group)
            continue

        if in_skip_h2 or current_h2 is None or current_group is None:
            continue

        stripped = line.strip()
        if (
            stripped.startswith("*")
            and stripped.endswith("*")
            and not stripped.startswith("**")
            and not current_h2["intro"]
            and len(current_h2["groups"]) == 1
            and not current_group["items"]
        ):
            current_h2["intro"] = stripped.strip("*").strip()
            continue

        bm = BULLET_RE.match(line)
        if bm:
            icon, raw_name, url, repo_override, raw_desc = (
                bm.group(1),
                bm.group(2).strip(),
                bm.group(3).strip(),
                (bm.group(4) or "").strip(),
                bm.group(5).strip(),
            )
            tag_match = TRAILING_TAG_RE.match(raw_desc)
            if tag_match:
                desc_body, tag = tag_match.group(1).strip(), tag_match.group(2).strip()
            else:
                desc_body, tag = raw_desc, ""

            clean_title, disambig = split_display_name(raw_name)
            gh_source = repo_override or url
            owner, repo_name = parse_github_owner_repo(gh_source)
            subtitle_slug = f"{owner}/{repo_name}" if owner and repo_name else urlparse(url).netloc

            item = {
                "kind": "community",
                "icon": icon,
                "tier_key": TIER_META[icon]["key"],
                "name": clean_title,
                "raw_name": raw_name,
                "disambig": disambig,
                "subtitle": subtitle_slug,
                "owner": owner,
                "repo_name": repo_name,
                "url": url,
                "repo_url": repo_override or (url if owner else ""),
                "catalog_id": "",
                "extra_ids": "",
                "desc_html": render_inline_md(desc_body),
                "desc_plain": strip_md(desc_body),
                "tag": tag,
                "micro_tags": split_micro_tags(tag),
                "category": current_h2["title"],
                "subcategory": current_group["title"],
            }
            item["surfaces"] = detect_surfaces(item)
            current_group["items"].append(item)
            flat_items.append(item)
            tier_counts[icon] += 1
            continue

        tm = TABLE_ROW_RE.match(line)
        if tm:
            raw_name, catalog_id, extra_cell, highlights = (
                tm.group(1).strip(),
                tm.group(2).strip(),
                tm.group(3).strip(),
                tm.group(4).strip(),
            )
            repo_m = REPO_LINK_IN_CELL_RE.search(extra_cell)
            repo_url = repo_m.group(1) if repo_m else ""
            extra_clean = REPO_LINK_IN_CELL_RE.sub("", extra_cell).strip(" ()*（），,")
            clean_title, disambig = split_display_name(raw_name)
            owner, repo_name = parse_github_owner_repo(repo_url)
            is_official_ns = catalog_id.startswith("antigravity-plugins-official/")
            vendor_label = "Google Official" if is_official_ns else "Verified Partner"

            item = {
                "kind": "marketplace",
                "icon": "🛡️",
                "tier_key": "official",
                "name": clean_title,
                "raw_name": raw_name,
                "disambig": disambig,
                "subtitle": f"{owner}/{repo_name}" if owner else vendor_label,
                "owner": owner or ("google" if is_official_ns else ""),
                "repo_name": repo_name,
                "url": repo_url or REPO_URL,
                "repo_url": repo_url,
                "catalog_id": catalog_id,
                "extra_ids": strip_md(extra_clean),
                "desc_html": render_inline_md(highlights),
                "desc_plain": strip_md(highlights),
                "tag": "Marketplace",
                "micro_tags": ["Official" if is_official_ns else "Partner", "Marketplace"],
                "category": current_h2["title"],
                "subcategory": current_group["title"],
            }
            item["surfaces"] = detect_surfaces(item)
            current_group["items"].append(item)
            flat_items.append(item)
            tier_counts["🛡️"] += 1

    for cat in categories:
        cat["groups"] = [g for g in cat["groups"] if g["items"]]
        cat["count"] = sum(len(g["items"]) for g in cat["groups"])

    return categories, flat_items, tier_counts


def build_json_ld(
    *,
    lang: str,
    page_url: str,
    site_url: str,
    title: str,
    description: str,
    items: list[dict],
    iso_date: str,
) -> str:
    is_zh = lang == "zh-CN"
    faq_entities = (
        [
            {
                "@type": "Question",
                "name": "什么是 Google Antigravity 插件（plugin.json）？",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "Google Antigravity 插件是基于 plugin.json 的模块化扩展包，可组合右侧辅助栏 UI Sidecar、交互式 MCP App（ui://）、Skills 技能（SKILL.md）、MCP 服务、Hooks 钩子、Rules 规则与 Subagents 子代理，支持在 Antigravity 2.0 桌面端与 agy CLI 一键启停。",
                },
            },
            {
                "@type": "Question",
                "name": "如何安装社区开源的 Antigravity 插件与 UI Sidecar？",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "官方与伙伴插件可在 Antigravity 2.0 的 Customizations -> Plugins 搜索 Catalog ID 一键安装；社区开源插件可克隆至 ~/.gemini/config/plugins/<插件目录>/ 或项目级 .agents/plugins/<插件目录>/，或执行仓库自带的 ./install.sh 并通过 agy plugin enable 启用。",
                },
            },
        ]
        if is_zh
        else [
            {
                "@type": "Question",
                "name": "What is a Google Antigravity Plugin (plugin.json)?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "In Google Antigravity (agy CLI and Antigravity 2.0 Desktop/IDE), a plugin is a namespaced bundle defined by plugin.json that combines Auxiliary Pane UI Sidecars, interactive MCP Apps (ui://), Skills (SKILL.md), MCP Servers, Lifecycle Hooks, Rules (AGENTS.md), and Subagents.",
                },
            },
            {
                "@type": "Question",
                "name": "How do I install Google Antigravity community plugins and Marketplace extensions?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "Marketplace plugins install in one click via Customizations -> Plugins using their Catalog ID. Community open-source plugins can be cloned or symlinked into ~/.gemini/config/plugins/<plugin-dir>/ or .agents/plugins/<plugin-dir>/ (or installed via ./install.sh) and toggled live with agy plugin enable.",
                },
            },
        ]
    )

    list_elements = []
    for pos, it in enumerate(items, start=1):
        entry_url = it["url"] if it["kind"] == "community" else (it["repo_url"] or f"{page_url}#item-{pos}")
        list_elements.append(
            {
                "@type": "ListItem",
                "position": pos,
                "item": {
                    "@type": "SoftwareApplication",
                    "name": it["name"],
                    "applicationCategory": "DeveloperApplication",
                    "operatingSystem": "macOS, Windows, Linux",
                    "url": entry_url,
                    "description": it["desc_plain"],
                },
            }
        )

    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "@id": f"{site_url}/#website",
                "name": "Awesome Antigravity Plugins",
                "alternateName": ["Google Antigravity Plugins Directory", "Antigravity 插件精选目录"],
                "url": f"{site_url}/",
                "inLanguage": ["en", "zh-CN"],
                "potentialAction": {
                    "@type": "SearchAction",
                    "target": f"{page_url}?q={{search_term_string}}",
                    "query-input": "required name=search_term_string",
                },
            },
            {
                "@type": "CollectionPage",
                "@id": f"{page_url}#collection",
                "name": title,
                "description": description,
                "url": page_url,
                "inLanguage": lang,
                "dateModified": iso_date,
                "isPartOf": {"@id": f"{site_url}/#website"},
                "sameAs": [REPO_URL],
                "about": {
                    "@type": "SoftwareApplication",
                    "name": "Google Antigravity",
                    "applicationCategory": "DeveloperApplication",
                },
                "mainEntity": {
                    "@type": "ItemList",
                    "name": title,
                    "numberOfItems": len(items),
                    "itemListOrder": "https://schema.org/ItemListUnordered",
                    "itemListElement": list_elements,
                },
            },
            {
                "@type": "FAQPage",
                "@id": f"{page_url}#faq",
                "mainEntity": faq_entities,
            },
        ],
    }
    return json.dumps(graph, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


SHIELD_SVG = (
    '<svg width="13" height="13" viewBox="0 0 16 16" fill="none" aria-hidden="true">'
    '<path d="M8 1.3L2.6 3.5v4.1c0 3.45 2.3 6.58 5.4 7.4 3.1-.82 5.4-3.95 5.4-7.4V3.5L8 1.3z" '
    'stroke="currentColor" stroke-width="1.45" stroke-linejoin="round"/>'
    '<path d="M5.7 8.1l1.55 1.55L10.5 6.4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
    "</svg>"
)

COPY_SVG = (
    '<svg width="13" height="13" viewBox="0 0 16 16" fill="none" aria-hidden="true">'
    '<rect x="5.2" y="5.2" width="8.3" height="8.3" rx="1.8" stroke="currentColor" stroke-width="1.4"/>'
    '<path d="M3.5 10.8H3A1.5 1.5 0 011.5 9.3V3A1.5 1.5 0 013 1.5h6.3A1.5 1.5 0 0110.8 3v.5" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>'
    "</svg>"
)

CHECK_SVG = (
    '<svg width="13" height="13" viewBox="0 0 16 16" fill="none" aria-hidden="true">'
    '<path d="M3.2 8.4l3.1 3.1 6.5-6.6" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/>'
    "</svg>"
)

ARROW_UP_RIGHT_SVG = (
    '<svg class="ext-arrow" width="13" height="13" viewBox="0 0 16 16" fill="none" aria-hidden="true">'
    '<path d="M4.5 11.5L11.5 4.5M5.8 4.5h5.7v5.7" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
    "</svg>"
)


def title_with_arrow(name: str) -> str:
    """Bind the external-link arrow to the final word so it never orphans on a new line."""
    parts = name.rsplit(" ", 1)
    if len(parts) == 2:
        return f'{html.escape(parts[0])} <span class="tail-nw">{html.escape(parts[1])}{ARROW_UP_RIGHT_SVG}</span>'
    return f'<span class="tail-nw">{html.escape(name)}{ARROW_UP_RIGHT_SVG}</span>'


def render_avatar_html(item: dict, seq: int) -> str:
    mono = html.escape(compute_monogram(item["name"]))
    c1, c2 = MONOCHROME_HUES[seq % len(MONOCHROME_HUES)]
    owner = item["owner"]
    if owner:
        avatar_url = f"https://github.com/{html.escape(owner, quote=True)}.png?size=80"
        return (
            f'<div class="card-icon" style="--mono-a:{c1};--mono-b:{c2}">'
            f'<img src="{avatar_url}" alt="" width="38" height="38" loading="lazy" decoding="async" '
            f'onerror="this.style.display=\'none\';this.nextElementSibling.style.display=\'flex\'" />'
            f'<span class="mono-fallback" style="display:none">{mono}</span>'
            f"</div>"
        )
    return (
        f'<div class="card-icon" style="--mono-a:{c1};--mono-b:{c2}">'
        f'<span class="mono-fallback">{mono}</span>'
        f"</div>"
    )


def render_tier_badge(icon: str, is_zh: bool) -> str:
    meta = TIER_META[icon]
    label = meta["zh"] if is_zh else meta["en"]
    tooltip = meta["zh_full"] if is_zh else meta["en_full"]
    key = meta["key"]
    if key == "official":
        return (
            f'<span class="trust-pill tier-{key}" title="{html.escape(tooltip, quote=True)}">'
            f"{SHIELD_SVG}<span>{html.escape(label)}</span></span>"
        )
    return (
        f'<span class="trust-pill tier-{key}" title="{html.escape(tooltip, quote=True)}">'
        f'<i class="status-dot"></i><span>{html.escape(label)}</span></span>'
    )


def render_page(
    *,
    lang: str,
    site_url: str,
    categories: list[dict],
    items: list[dict],
    tier_counts: Counter[str],
    gsc_token: str,
    iso_date: str,
) -> str:
    is_zh = lang == "zh-CN"
    en_url = f"{site_url}/"
    zh_url = f"{site_url}/zh/"
    page_url = zh_url if is_zh else en_url
    asset_prefix = "../" if is_zh else "./"

    total = len(items)
    comm_count = sum(1 for i in items if i["kind"] == "community")
    mkt_count = sum(1 for i in items if i["kind"] == "marketplace")
    cat_total = len(categories)

    if is_zh:
        title = f"Awesome Antigravity Plugins — {total}+ Google Antigravity 插件、Sidecar、HUD 与技能目录"
        description = (
            f"精选收录 {total}+ 个 Google Antigravity（agy CLI 与 Antigravity 2.0 Desktop/IDE）开源插件、"
            "右侧辅助栏 UI Sidecar、交互式 MCP App、macOS 灵动岛 HUD、CLI 状态栏、Skills 技能与官方应用市场扩展，每日自动安全巡检。"
        )
        keywords = (
            "Google Antigravity, Antigravity 插件, Antigravity Plugins, agy CLI, Antigravity 2.0, "
            "UI Sidecar, MCP App, Antigravity HUD, Antigravity 汉化, Antigravity Skills, Awesome Antigravity"
        )
        status_banner = f"已收录 {total} 款扩展 · 每小时 PR 自动巡检 · 每日安全扫描"
        hero_h1_html = 'Google <span class="grad-word">Antigravity</span> 精选插件目录'
        hero_sub = (
            "面向 <strong>Antigravity 2.0 Desktop / IDE</strong> 与 <strong><code>agy</code> CLI</strong> 的开源扩展生态索引。"
            "一站检索右侧辅助栏 Sidecar、交互式 MCP App、macOS 灵动岛 HUD、CLI 状态栏、智能体技能与官方认证插件。"
        )
        metrics = [
            (str(total), "总计收录扩展"),
            (str(comm_count), "开源社区仓库"),
            (str(mkt_count), "官方与伙伴插件"),
            (str(cat_total), "核心技术领域"),
        ]
        search_placeholder = "搜索插件名称、能力描述、作者、Catalog ID… "
        surface_pills = [
            ("all", "全部扩展"),
            ("sidecar", "辅助栏 Sidecar"),
            ("mcp", "MCP 应用与服务"),
            ("hud", "HUD 与状态栏"),
            ("skills", "Skills 与智能体"),
            ("marketplace", "官方应用市场"),
            ("themes", "主题与多语言"),
        ]
        scope_all = "全部等级"
        nav_install = "快速安装"
        star_cta = "GitHub Star"
        submit_cta = "提交插件"
        toc_heading = "分类索引"
        showing_tpl = "共展示 {n} 款扩展"
        empty_title = "没有找到匹配的插件"
        empty_msg = "请尝试更换搜索词，或点击下方按钮重置筛选条件。"
        reset_btn = "重置所有筛选"
        copy_id_label = "复制 ID"
        clone_label = "复制安装"
        copied_label = "已复制"
        source_label = "源码"
        install_heading = "30 秒快速上手与常见问题"
        install_sub = "支持从 Antigravity 2.0 内置应用市场一键安装，或直接克隆至本地插件目录实时热加载。"
        mkt_box_title = "方式一 · 内置应用市场（官方与认证伙伴）"
        mkt_box_desc = "打开 Antigravity 2.0 桌面端 <strong>Customizations → Plugins</strong>，粘贴卡片底部的 <code>Catalog ID</code> 即可一键启用。"
        cli_box_title = "方式二 · 开源社区插件（本地热加载）"
        faq_cards = [
            (
                "什么是 Google Antigravity 插件（plugin.json）？",
                "在 Antigravity 2.0 与 <code>agy</code> CLI 中，<code>plugin.json</code> 将右侧辅助栏 <code>sidecars/</code>、交互式 <code>MCP App</code>（<code>ui://</code>）、<code>skills/</code>、<code>mcp_config.json</code>、<code>hooks.json</code>、<code>rules/AGENTS.md</code> 与 <code>agents/</code> 封装为可整体启停的独立命名空间单元。",
            ),
            (
                "四个安全与权限等级标签分别代表什么？",
                "<strong>官方认证</strong>代表 Google 第一方及官方市场认证伙伴；<strong>标准沙箱</strong>代表纯源码可审计且仅使用标准扩展接口；<strong>扩展桥接</strong>涉及运行时 CDP 增强、系统级 GUI 或外部网关；<strong>客户端补丁</strong>涉及修改本地安装包体（升级前建议备份）。",
            ),
        ]
    else:
        title = f"Awesome Antigravity Plugins — {total}+ Google Antigravity Sidecars, MCP Apps, HUDs & Skills"
        description = (
            f"Curated directory of {total}+ open-source Google Antigravity plugins, Auxiliary Pane UI Sidecars, "
            "interactive MCP Apps, macOS Dynamic Island HUDs, agy CLI statuslines, SKILL.md suites, and official Marketplace extensions."
        )
        keywords = (
            "Google Antigravity, Antigravity plugins, Awesome Antigravity Plugins, agy CLI, Antigravity 2.0, "
            "Antigravity IDE, UI Sidecar, MCP Apps, Antigravity HUD, Antigravity statusline, Antigravity skills, MCP server"
        )
        status_banner = f"{total} Curated Extensions · Hourly PR Triage · Daily Security Audit"
        hero_h1_html = 'Awesome <span class="grad-word">Antigravity</span> Plugins'
        hero_sub = (
            "The open-source ecosystem directory for <strong>Google Antigravity 2.0 Desktop/IDE</strong> and "
            "<strong><code>agy</code> CLI</strong>—indexing Auxiliary Pane UI sidecars, interactive MCP Apps, "
            "Dynamic Island HUDs, statuslines, skills, and verified Marketplace bundles."
        )
        metrics = [
            (str(total), "Indexed Extensions"),
            (str(comm_count), "Open-Source Repos"),
            (str(mkt_count), "Marketplace Bundles"),
            (str(cat_total), "Ecosystem Categories"),
        ]
        search_placeholder = "Search plugins, UI sidecars, HUDs, authors, or Catalog IDs..."
        surface_pills = [
            ("all", "All Extensions"),
            ("sidecar", "UI Sidecars"),
            ("mcp", "MCP Apps & Servers"),
            ("hud", "HUDs & Statuslines"),
            ("skills", "Skills & Agents"),
            ("marketplace", "Marketplace"),
            ("themes", "Themes & i18n"),
        ]
        scope_all = "All Scopes"
        nav_install = "Quickstart"
        star_cta = "Star on GitHub"
        submit_cta = "Submit Plugin"
        toc_heading = "Categories"
        showing_tpl = "Showing {n} extensions"
        empty_title = "No matching extensions"
        empty_msg = "Try broadening your search query or resetting the active filters."
        reset_btn = "Reset all filters"
        copy_id_label = "Copy ID"
        clone_label = "Clone"
        copied_label = "Copied"
        source_label = "Source"
        install_heading = "Quick Install & Ecosystem Guide"
        install_sub = "Install verified bundles in one click inside Antigravity 2.0 Desktop, or drop open-source plugins into your local config directory."
        mkt_box_title = "01 · Official Marketplace Extensions"
        mkt_box_desc = "Open <strong>Customizations → Plugins</strong> in Antigravity 2.0 Desktop and paste any card's <code>Catalog ID</code> for instant one-click installation."
        cli_box_title = "02 · Open-Source Community Plugins"
        faq_cards = [
            (
                "What is a Google Antigravity Plugin (plugin.json)?",
                "A <code>plugin.json</code> bundle packages Auxiliary Pane <code>sidecars/</code>, interactive <code>MCP Apps</code> (<code>ui://</code>), <code>skills/&lt;name&gt;/SKILL.md</code>, <code>mcp_config.json</code>, <code>hooks.json</code>, <code>rules/AGENTS.md</code>, and <code>agents/</code> into one live-toggleable unit.",
            ),
            (
                "How are extensions security-triaged?",
                "Every listed repository undergoes automated daily reachability, license, and commit-diff checks. Cards clearly distinguish <strong>Verified</strong> vendor bundles, <strong>Sandboxed</strong> official-surface plugins, <strong>Extended</strong> runtime bridges, and <strong>Patcher</strong> utilities.",
            ),
        ]

    gsc_meta = (
        f'\n  <meta name="google-site-verification" content="{html.escape(gsc_token, quote=True)}" />'
        if gsc_token
        else ""
    )

    json_ld = build_json_ld(
        lang=lang,
        page_url=page_url,
        site_url=site_url,
        title=title,
        description=description,
        items=items,
        iso_date=iso_date,
    )

    metric_tones = ["m-sky", "m-emerald", "m-violet", "m-amber"]
    metrics_html = "".join(
        f'<div class="metric-item {metric_tones[idx % 4]}"><span class="metric-val">{html.escape(v)}</span><span class="metric-lbl">{html.escape(lbl)}</span></div>'
        for idx, (v, lbl) in enumerate(metrics)
    )

    surface_btns = "".join(
        f'<button type="button" class="surface-pill{" active" if idx == 0 else ""}" data-surface="{key}">{html.escape(lbl)}</button>'
        for idx, (key, lbl) in enumerate(surface_pills)
    )

    scope_btns = [
        f'<button type="button" class="scope-btn active" data-tier="all">{html.escape(scope_all)}</button>'
    ]
    for icon in ("🛡️", "🟢", "🔵", "🟡"):
        if tier_counts[icon]:
            meta = TIER_META[icon]
            lbl = meta["zh"] if is_zh else meta["en"]
            scope_btns.append(
                f'<button type="button" class="scope-btn" data-tier="{meta["key"]}">'
                f'<i class="dot dot-{meta["key"]}"></i>{html.escape(lbl)} <span class="cnt">{tier_counts[icon]}</span>'
                f"</button>"
            )

    toc_links: list[str] = []
    section_blocks: list[str] = []
    item_seq = 0

    for cat_idx, cat in enumerate(categories):
        cat_slug = html.escape(cat["slug"], quote=True)
        pal = CATEGORY_PALETTES[cat_idx % len(CATEGORY_PALETTES)]
        cat_style = f"--cat-color:{pal['color']};--cat-soft:{pal['soft']};--cat-border:{pal['border']}"
        nav_active_cls = " active" if cat_idx == 0 else ""
        toc_links.append(
            f'<a href="#{cat_slug}" class="nav-item{nav_active_cls}" data-target="{cat_slug}" style="{cat_style}">'
            f'<i class="nav-dot"></i>'
            f'<span class="nav-label">{html.escape(cat["title"])}</span>'
            f'<span class="nav-count" data-cat-count="{cat_slug}">{cat["count"]}</span>'
            f"</a>"
        )

        group_blocks: list[str] = []
        for grp in cat["groups"]:
            cards_html: list[str] = []
            for it in grp["items"]:
                item_seq += 1
                avatar_html = render_avatar_html(it, item_seq)
                tier_html = render_tier_badge(it["icon"], is_zh)
                surfaces_attr = " ".join(it["surfaces"])
                search_blob = " ".join(
                    [
                        it["name"],
                        it["raw_name"],
                        it["subtitle"],
                        it["desc_plain"],
                        it["tag"],
                        it["catalog_id"],
                        it["extra_ids"],
                        it["category"],
                        it["subcategory"],
                    ]
                ).lower()

                if it["kind"] == "marketplace":
                    cid_esc = html.escape(it["catalog_id"])
                    cid_parts = it["catalog_id"].split("/")
                    if len(cid_parts) == 3:
                        ns_short = "official" if "official" in cid_parts[0] else "partners"
                        cid_display_html = f'<span class="cid-ns">{ns_short}/</span>{html.escape(cid_parts[2])}'
                    else:
                        cid_display_html = cid_esc
                    primary_href = it["repo_url"] or ""
                    title_inner = (
                        f'<a class="card-link" href="{html.escape(primary_href, quote=True)}" target="_blank" rel="noopener">'
                        f"{title_with_arrow(it['name'])}</a>"
                        if primary_href
                        else f'<span class="card-link-static">{html.escape(it["name"])}</span>'
                    )
                    source_link_html = (
                        f'<a class="subtle-action" href="{html.escape(it["repo_url"], quote=True)}" target="_blank" rel="noopener">{source_label} ↗</a>'
                        if it["repo_url"]
                        else ""
                    )
                    extra_badge = (
                        f'<span class="extra-count" title="{html.escape(it["extra_ids"], quote=True)}">{html.escape(it["extra_ids"])}</span>'
                        if it["extra_ids"]
                        else ""
                    )
                    cards_html.append(
                        f'<article id="item-{item_seq}" class="plugin-card is-marketplace" '
                        f'data-tier="{it["tier_key"]}" data-surfaces="{html.escape(surfaces_attr, quote=True)}" '
                        f'data-search="{html.escape(search_blob, quote=True)}">'
                        f'<div class="card-head">'
                        f"{avatar_html}"
                        f'<div class="card-title-group">'
                        f'<h4 class="card-title">{title_inner}</h4>'
                        f'<div class="card-sub" title="{html.escape(it["subtitle"], quote=True)}">{html.escape(it["subtitle"])}</div>'
                        f"</div>"
                        f"{tier_html}"
                        f"</div>"
                        f'<p class="card-body">{it["desc_html"]}</p>'
                        f'<div class="card-foot mkt-foot">'
                        f'<div class="cid-box" title="{cid_esc}">'
                        f'<code class="cid-code">{cid_display_html}</code>'
                        f"{extra_badge}"
                        f"</div>"
                        f'<div class="foot-actions">'
                        f"{source_link_html}"
                        f'<button type="button" class="action-copy" data-copy="{cid_esc}" title="{cid_esc}">'
                        f'{COPY_SVG}<span class="btn-txt">{copy_id_label}</span></button>'
                        f"</div>"
                        f"</div>"
                        f"</article>"
                    )
                else:
                    micro_html = "".join(
                        f'<span class="micro-tag {tag_tone_class(t)}">{html.escape(t)}</span>'
                        for t in it["micro_tags"][:3]
                    )
                    clone_cmd = (
                        f"git clone {it['repo_url']}.git"
                        if it["repo_url"] and it["repo_url"].startswith("https://github.com/")
                        else ""
                    )
                    clone_btn_html = (
                        f'<button type="button" class="action-copy ghost" data-copy="{html.escape(clone_cmd, quote=True)}" '
                        f'title="{html.escape(clone_cmd, quote=True)}">'
                        f'{COPY_SVG}<span class="btn-txt">{clone_label}</span></button>'
                        if clone_cmd
                        else ""
                    )
                    cards_html.append(
                        f'<article id="item-{item_seq}" class="plugin-card" '
                        f'data-tier="{it["tier_key"]}" data-surfaces="{html.escape(surfaces_attr, quote=True)}" '
                        f'data-search="{html.escape(search_blob, quote=True)}">'
                        f'<div class="card-head">'
                        f"{avatar_html}"
                        f'<div class="card-title-group">'
                        f'<h4 class="card-title">'
                        f'<a class="card-link" href="{html.escape(it["url"], quote=True)}" target="_blank" rel="noopener">'
                        f"{title_with_arrow(it['name'])}</a></h4>"
                        f'<div class="card-sub" title="{html.escape(it["subtitle"], quote=True)}">{html.escape(it["subtitle"])}</div>'
                        f"</div>"
                        f"{tier_html}"
                        f"</div>"
                        f'<p class="card-body">{it["desc_html"]}</p>'
                        f'<div class="card-foot">'
                        f'<div class="tag-cluster">{micro_html}</div>'
                        f'<div class="foot-actions">{clone_btn_html}</div>'
                        f"</div>"
                        f"</article>"
                    )

            sub_h3 = (
                f'<div class="subcat-bar"><h3 id="{html.escape(grp["slug"], quote=True)}">{html.escape(grp["title"])}</h3>'
                f'<span class="subcat-line"></span></div>'
                if grp["title"]
                else ""
            )
            group_blocks.append(
                f'<div class="group-wrap">{sub_h3}<div class="bento-grid">{"".join(cards_html)}</div></div>'
            )

        intro_p = (
            f'<p class="section-desc">{render_inline_md(cat["intro"])}</p>'
            if cat["intro"]
            else ""
        )
        section_blocks.append(
            f'<section id="{cat_slug}" class="dir-section" data-section="{cat_slug}" style="{cat_style}">'
            f'<div class="section-head">'
            f'<div class="section-title-row">'
            f'<span class="cat-emblem" aria-hidden="true">{pal["svg"]}</span>'
            f"<h2>{html.escape(cat['title'])}</h2>"
            f'<span class="section-pill" data-sec-pill="{cat_slug}">{cat["count"]}</span>'
            f"</div>"
            f"{intro_p}"
            f"</div>"
            f'{"".join(group_blocks)}'
            f"</section>"
        )

    faq_html = "".join(
        f'<div class="guide-card"><h3>{html.escape(q)}</h3><p>{a}</p></div>'
        for q, a in faq_cards
    )

    en_active = "" if is_zh else " active"
    zh_active = " active" if is_zh else ""

    return f"""<!DOCTYPE html>
<html lang="{lang}" data-theme="dark">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description, quote=True)}" />
  <meta name="keywords" content="{html.escape(keywords, quote=True)}" />
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1" />{gsc_meta}
  <link rel="canonical" href="{html.escape(page_url, quote=True)}" />
  <link rel="alternate" hreflang="en" href="{html.escape(en_url, quote=True)}" />
  <link rel="alternate" hreflang="zh-CN" href="{html.escape(zh_url, quote=True)}" />
  <link rel="alternate" hreflang="x-default" href="{html.escape(en_url, quote=True)}" />
  <link rel="icon" type="image/svg+xml" href="{asset_prefix}favicon.svg" />

  <meta property="og:type" content="website" />
  <meta property="og:site_name" content="Awesome Antigravity Plugins" />
  <meta property="og:title" content="{html.escape(title, quote=True)}" />
  <meta property="og:description" content="{html.escape(description, quote=True)}" />
  <meta property="og:url" content="{html.escape(page_url, quote=True)}" />
  <meta property="og:image" content="{OG_IMAGE_URL}" />
  <meta property="og:locale" content="{"zh_CN" if is_zh else "en_US"}" />

  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{html.escape(title, quote=True)}" />
  <meta name="twitter:description" content="{html.escape(description, quote=True)}" />
  <meta name="twitter:image" content="{OG_IMAGE_URL}" />

  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" rel="stylesheet" />

  <script>
    (() => {{
      try {{
        const saved = localStorage.getItem('agy-dir-theme');
        if (saved === 'light' || saved === 'dark') {{
          document.documentElement.setAttribute('data-theme', saved);
        }}
      }} catch (_) {{}}
    }})();
  </script>

  <script type="application/ld+json">{json_ld}</script>

  <style>
    :root, [data-theme="dark"] {{
      --bg: #0D1322;
      --bg-elevated: #11192C;
      --surface: #162036;
      --surface-hover: #1C2844;
      --surface-subtle: #1E2B48;
      --code-bg: rgba(56, 189, 248, 0.08);
      --border: rgba(148, 163, 184, 0.16);
      --border-strong: rgba(148, 163, 184, 0.34);
      --card-bevel: inset 0 1px 0 0 rgba(255, 255, 255, 0.08);
      --card-shadow-hover: 0 16px 36px -10px rgba(4, 9, 20, 0.62);
      --text-primary: #F8FAFC;
      --text-secondary: #CBD5E1;
      --text-tertiary: #94A3B8;
      --cta-bg: linear-gradient(135deg, #0EA5E9 0%, #6366F1 55%, #8B5CF6 100%);
      --cta-fg: #FFFFFF;
      --pill-active-bg: linear-gradient(135deg, #0EA5E9 0%, #6366F1 100%);
      --pill-active-fg: #FFFFFF;
      --accent-sky: #38BDF8;
      --grid-line: rgba(148, 163, 184, 0.065);
      --aurora-1: rgba(56, 189, 248, 0.24);
      --aurora-2: rgba(129, 140, 248, 0.22);
      --aurora-3: rgba(244, 114, 182, 0.16);
      --body-mesh: radial-gradient(circle at 12% 18%, rgba(56, 189, 248, 0.07), transparent 36%), radial-gradient(circle at 88% 42%, rgba(139, 92, 246, 0.07), transparent 38%), radial-gradient(circle at 20% 78%, rgba(45, 212, 191, 0.055), transparent 36%);
      --header-bg: rgba(13, 19, 34, 0.78);
      --dock-bg: rgba(22, 32, 54, 0.86);
    }}

    [data-theme="light"] {{
      --bg: #F4F7FC;
      --bg-elevated: #EDF2FA;
      --surface: #FFFFFF;
      --surface-hover: #FFFFFF;
      --surface-subtle: #EEF3FB;
      --code-bg: rgba(14, 165, 233, 0.075);
      --border: rgba(51, 65, 85, 0.11);
      --border-strong: rgba(51, 65, 85, 0.25);
      --card-bevel: inset 0 1px 0 0 rgba(255, 255, 255, 0.9);
      --card-shadow-hover: 0 14px 30px -8px rgba(30, 41, 59, 0.10);
      --text-primary: #0F172A;
      --text-secondary: #475569;
      --text-tertiary: #64748B;
      --cta-bg: linear-gradient(135deg, #0284C7 0%, #4F46E5 60%, #7C3AED 100%);
      --cta-fg: #FFFFFF;
      --pill-active-bg: linear-gradient(135deg, #0284C7 0%, #4F46E5 100%);
      --pill-active-fg: #FFFFFF;
      --accent-sky: #0284C7;
      --grid-line: rgba(51, 65, 85, 0.055);
      --aurora-1: rgba(56, 189, 248, 0.20);
      --aurora-2: rgba(129, 140, 248, 0.18);
      --aurora-3: rgba(244, 114, 182, 0.14);
      --body-mesh: radial-gradient(circle at 12% 18%, rgba(56, 189, 248, 0.08), transparent 36%), radial-gradient(circle at 88% 42%, rgba(139, 92, 246, 0.07), transparent 38%);
      --header-bg: rgba(244, 247, 252, 0.84);
      --dock-bg: rgba(255, 255, 255, 0.92);
    }}

    * {{ box-sizing: border-box; }}
    html {{
      scroll-behavior: smooth;
      background: var(--bg);
      color: var(--text-primary);
      font-family: "Inter", -apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
      line-height: 1.55;
      -webkit-font-smoothing: antialiased;
      text-rendering: optimizeLegibility;
    }}
    body {{ margin: 0; background-color: var(--bg); background-image: var(--body-mesh); background-attachment: fixed; color: var(--text-primary); overflow-x: hidden; }}
    a {{ color: inherit; text-decoration: none; }}
    code {{
      font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.82em;
      background: var(--code-bg);
      border: 1px solid var(--border);
      padding: 0.1em 0.4em;
      border-radius: 5px;
      color: var(--text-primary);
    }}

    /* Top Header */
    .site-header {{
      position: sticky;
      top: 0;
      z-index: 60;
      height: 58px;
      backdrop-filter: saturate(180%) blur(16px);
      -webkit-backdrop-filter: saturate(180%) blur(16px);
      background: var(--header-bg);
      border-bottom: 1px solid var(--border);
    }}
    .header-inner {{
      max-width: 1360px;
      height: 100%;
      margin: 0 auto;
      padding: 0 1.5rem;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
    }}
    .brand {{
      display: inline-flex;
      align-items: center;
      gap: 0.65rem;
      font-family: "Plus Jakarta Sans", "Inter", sans-serif;
      font-weight: 700;
      font-size: 0.96rem;
      letter-spacing: -0.02em;
    }}
    .brand-mark {{
      width: 28px;
      height: 28px;
      border-radius: 8px;
      background: linear-gradient(135deg, #38BDF8 0%, #6366F1 55%, #EC4899 100%);
      color: #FFFFFF;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      box-shadow: 0 4px 14px rgba(99, 102, 241, 0.35);
    }}
    .brand-tag {{
      font-family: "JetBrains Mono", monospace;
      font-size: 0.7rem;
      font-weight: 600;
      color: var(--accent-sky);
      border: 1px solid rgba(56, 189, 248, 0.28);
      background: rgba(56, 189, 248, 0.10);
      padding: 0.1rem 0.48rem;
      border-radius: 999px;
    }}
    .header-right {{
      display: flex;
      align-items: center;
      gap: 0.55rem;
    }}
    .nav-text-link {{
      font-size: 0.84rem;
      font-weight: 500;
      color: var(--text-secondary);
      padding: 0.35rem 0.6rem;
      border-radius: 7px;
      transition: color 0.15s, background 0.15s;
    }}
    .nav-text-link:hover {{ color: var(--text-primary); background: var(--code-bg); }}

    .lang-seg {{
      display: inline-flex;
      align-items: center;
      padding: 2px;
      border-radius: 8px;
      background: var(--surface-subtle);
      border: 1px solid var(--border);
    }}
    .lang-seg a {{
      font-size: 0.76rem;
      font-weight: 600;
      padding: 0.22rem 0.52rem;
      border-radius: 6px;
      color: var(--text-secondary);
      transition: all 0.15s;
    }}
    .lang-seg a.active {{
      background: var(--surface);
      color: var(--text-primary);
      box-shadow: 0 1px 2px rgba(0, 0, 0, 0.12);
    }}

    .icon-btn {{
      width: 34px;
      height: 34px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text-secondary);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      transition: border-color 0.15s, color 0.15s;
    }}
    .icon-btn:hover {{ border-color: var(--border-strong); color: var(--text-primary); }}
    [data-theme="dark"] .sun-icon {{ display: block; }}
    [data-theme="dark"] .moon-icon {{ display: none; }}
    [data-theme="light"] .sun-icon {{ display: none; }}
    [data-theme="light"] .moon-icon {{ display: block; }}

    .btn-ghost, .btn-primary {{
      display: inline-flex;
      align-items: center;
      gap: 0.42rem;
      height: 34px;
      padding: 0 0.85rem;
      border-radius: 8px;
      font-size: 0.82rem;
      font-weight: 600;
      transition: all 0.15s;
      white-space: nowrap;
    }}
    .btn-ghost {{
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text-primary);
    }}
    .btn-ghost:hover {{ border-color: var(--border-strong); }}
    .btn-primary {{
      background: var(--cta-bg);
      color: var(--cta-fg);
      border: 1px solid rgba(255, 255, 255, 0.18);
      box-shadow: 0 4px 14px rgba(99, 102, 241, 0.28), inset 0 1px 0 rgba(255, 255, 255, 0.25);
    }}
    .btn-primary:hover {{ filter: brightness(1.08); transform: translateY(-1px); }}

    /* Architectural Hero */
    .hero-wrap {{
      position: relative;
      border-bottom: 1px solid var(--border);
      overflow: hidden;
    }}
    .hero-grid-bg {{
      position: absolute;
      inset: 0;
      background-image:
        linear-gradient(to right, var(--grid-line) 1px, transparent 1px),
        linear-gradient(to bottom, var(--grid-line) 1px, transparent 1px);
      background-size: 36px 36px;
      mask-image: radial-gradient(ellipse 75% 85% at 50% 0%, #000 35%, transparent 100%);
      -webkit-mask-image: radial-gradient(ellipse 75% 85% at 50% 0%, #000 35%, transparent 100%);
      pointer-events: none;
    }}
    .hero-spotlight {{
      position: absolute;
      inset: -120px 0 0 0;
      background:
        radial-gradient(ellipse 46% 68% at 18% 8%, var(--aurora-1), transparent 70%),
        radial-gradient(ellipse 44% 62% at 54% 0%, var(--aurora-2), transparent 72%),
        radial-gradient(ellipse 40% 58% at 86% 14%, var(--aurora-3), transparent 70%);
      pointer-events: none;
    }}
    .hero-inner {{
      position: relative;
      max-width: 1360px;
      margin: 0 auto;
      padding: 3.2rem 1.5rem 2.3rem;
      display: flex;
      flex-direction: column;
      align-items: flex-start;
    }}
    .status-chip {{
      display: inline-flex;
      align-items: center;
      gap: 0.5rem;
      padding: 0.28rem 0.72rem;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface);
      font-size: 0.76rem;
      font-weight: 500;
      color: var(--text-secondary);
      box-shadow: var(--card-bevel);
    }}
    .pulse-dot {{
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: #10B981;
      box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.18);
    }}
    .hero-title {{
      margin: 1rem 0 0.7rem;
      font-family: "Plus Jakarta Sans", "Inter", sans-serif;
      font-size: clamp(2rem, 4.2vw, 3.15rem);
      font-weight: 800;
      letter-spacing: -0.035em;
      line-height: 1.14;
      color: var(--text-primary);
    }}
    .grad-word {{
      background: linear-gradient(95deg, #38BDF8 0%, #818CF8 52%, #F472B6 100%);
      -webkit-background-clip: text;
      background-clip: text;
      -webkit-text-fill-color: transparent;
    }}
    .hero-desc {{
      margin: 0;
      max-width: 780px;
      font-size: 1rem;
      line-height: 1.65;
      color: var(--text-secondary);
    }}
    .hero-desc strong {{ color: var(--text-primary); font-weight: 600; }}

    .metrics-strip {{
      width: 100%;
      margin-top: 1.75rem;
      display: grid;
      grid-template-columns: repeat(4, minmax(150px, 240px));
      gap: 0.9rem;
    }}
    .metric-item {{
      position: relative;
      display: flex;
      flex-direction: column;
      gap: 0.16rem;
      padding: 0.85rem 1.05rem;
      border-radius: 12px;
      background: var(--surface);
      border: 1px solid var(--border);
      box-shadow: var(--card-bevel);
      overflow: hidden;
    }}
    .metric-item::before {{
      content: "";
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      height: 2px;
      background: var(--m-color, #38BDF8);
      opacity: 0.85;
    }}
    .m-sky {{ --m-color: #38BDF8; }}
    .m-emerald {{ --m-color: #34D399; }}
    .m-violet {{ --m-color: #A78BFA; }}
    .m-amber {{ --m-color: #FBBF24; }}
    [data-theme="light"] .m-sky {{ --m-color: #0284C7; }}
    [data-theme="light"] .m-emerald {{ --m-color: #059669; }}
    [data-theme="light"] .m-violet {{ --m-color: #7C3AED; }}
    [data-theme="light"] .m-amber {{ --m-color: #D97706; }}
    .metric-val {{
      font-family: "Plus Jakarta Sans", "Inter", sans-serif;
      font-size: 1.5rem;
      font-weight: 800;
      letter-spacing: -0.03em;
      font-variant-numeric: tabular-nums;
      color: var(--m-color, var(--text-primary));
    }}
    .metric-lbl {{ font-size: 0.78rem; color: var(--text-secondary); font-weight: 500; }}

    /* Command & Filter Bar */
    .command-dock {{
      max-width: 1360px;
      margin: 1.5rem auto 0;
      padding: 0 1.5rem;
    }}
    .dock-panel {{
      background: var(--dock-bg);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 0.85rem 1rem;
      box-shadow: var(--card-bevel);
      display: flex;
      flex-direction: column;
      gap: 0.75rem;
    }}
    .search-row {{
      display: flex;
      align-items: center;
      gap: 0.65rem;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 0 0.85rem;
      height: 44px;
      transition: border-color 0.15s, box-shadow 0.15s;
    }}
    .search-row:focus-within {{
      border-color: var(--border-strong);
      box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.12);
    }}
    .search-icon {{ color: var(--text-tertiary); flex-shrink: 0; }}
    .search-input {{
      flex: 1;
      height: 100%;
      border: none;
      background: transparent;
      color: var(--text-primary);
      font-size: 0.92rem;
      font-family: inherit;
      outline: none;
    }}
    .search-input::placeholder {{ color: var(--text-tertiary); }}
    .clear-btn {{
      display: none;
      border: none;
      background: var(--surface-subtle);
      color: var(--text-secondary);
      width: 22px;
      height: 22px;
      border-radius: 50%;
      font-size: 0.8rem;
      cursor: pointer;
      align-items: center;
      justify-content: center;
    }}
    .clear-btn:hover {{ color: var(--text-primary); }}
    .kbd-hint {{
      font-family: "JetBrains Mono", monospace;
      font-size: 0.72rem;
      color: var(--text-tertiary);
      border: 1px solid var(--border);
      background: var(--surface);
      padding: 0.14rem 0.45rem;
      border-radius: 6px;
      flex-shrink: 0;
    }}

    .filter-bar {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 0.75rem;
      flex-wrap: wrap;
    }}
    .surface-scroll {{
      display: flex;
      align-items: center;
      gap: 0.38rem;
      flex-wrap: wrap;
    }}
    .surface-pill {{
      cursor: pointer;
      height: 30px;
      padding: 0 0.72rem;
      border-radius: 7px;
      border: 1px solid transparent;
      background: transparent;
      color: var(--text-secondary);
      font-family: inherit;
      font-size: 0.8rem;
      font-weight: 500;
      transition: all 0.15s;
    }}
    .surface-pill:hover {{ color: var(--text-primary); background: var(--surface-subtle); }}
    .surface-pill.active {{
      background: var(--pill-active-bg);
      color: var(--pill-active-fg);
      font-weight: 600;
    }}

    .right-controls {{
      display: flex;
      align-items: center;
      gap: 0.5rem;
      flex-wrap: wrap;
    }}
    .scope-group {{
      display: inline-flex;
      align-items: center;
      gap: 0.2rem;
      padding: 3px;
      border-radius: 8px;
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      flex-wrap: wrap;
    }}
    .scope-btn {{
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 0.35rem;
      height: 25px;
      padding: 0 0.55rem;
      border-radius: 6px;
      border: none;
      background: transparent;
      color: var(--text-secondary);
      font-family: inherit;
      font-size: 0.75rem;
      font-weight: 500;
      transition: all 0.15s;
    }}
    .scope-btn:hover {{ color: var(--text-primary); }}
    .scope-btn.active {{
      background: var(--surface);
      color: var(--text-primary);
      font-weight: 600;
      box-shadow: 0 1px 2px rgba(0, 0, 0, 0.14);
    }}
    .scope-btn .cnt {{
      font-family: "JetBrains Mono", monospace;
      font-size: 0.68rem;
      color: var(--text-tertiary);
    }}
    .dot {{ width: 6px; height: 6px; border-radius: 50%; display: inline-block; }}
    .dot-official {{ background: #10B981; }}
    .dot-standard {{ background: #22C55E; }}
    .dot-extended {{ background: #0EA5E9; }}
    .dot-patcher {{ background: #F59E0B; }}

    .view-toggle {{
      display: inline-flex;
      padding: 2px;
      border-radius: 8px;
      background: var(--surface-subtle);
      border: 1px solid var(--border);
    }}
    .view-btn {{
      cursor: pointer;
      width: 28px;
      height: 26px;
      border: none;
      border-radius: 6px;
      background: transparent;
      color: var(--text-tertiary);
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }}
    .view-btn.active {{
      background: var(--surface);
      color: var(--text-primary);
      box-shadow: 0 1px 2px rgba(0, 0, 0, 0.12);
    }}

    /* Workspace Grid */
    .workspace {{
      max-width: 1360px;
      margin: 0 auto;
      padding: 1.65rem 1.5rem 4rem;
      display: grid;
      grid-template-columns: 268px minmax(0, 1fr);
      gap: 2.25rem;
      align-items: start;
    }}

    /* Left Sticky Navigation Rail */
    .nav-rail {{
      position: sticky;
      top: 76px;
      max-height: calc(100vh - 96px);
      overflow-y: auto;
      padding-right: 0.35rem;
      scrollbar-width: thin;
    }}
    .rail-header {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin: 0 0 0.6rem 0.6rem;
      font-size: 0.7rem;
      font-weight: 700;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--text-tertiary);
    }}
    .result-counter {{
      margin: 0 0 0.85rem 0.6rem;
      font-size: 0.76rem;
      color: var(--text-tertiary);
      font-variant-numeric: tabular-nums;
    }}
    .nav-item {{
      position: relative;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 0.6rem;
      padding: 0.48rem 0.68rem;
      margin-bottom: 2px;
      border-radius: 8px;
      font-size: 0.81rem;
      line-height: 1.32;
      font-weight: 500;
      color: var(--text-secondary);
      transition: color 0.15s, background 0.15s;
    }}
    .nav-dot {{
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: var(--cat-color, var(--accent-sky));
      opacity: 0.65;
      flex-shrink: 0;
      transition: transform 0.15s, opacity 0.15s;
    }}
    .nav-item:hover .nav-dot, .nav-item.active .nav-dot {{
      opacity: 1;
      transform: scale(1.2);
      box-shadow: 0 0 8px var(--cat-color, var(--accent-sky));
    }}
    .nav-item:hover {{ color: var(--text-primary); background: var(--surface-subtle); }}
    .nav-item.active {{
      color: var(--text-primary);
      background: var(--cat-soft, var(--surface-subtle));
      border-color: var(--cat-border, transparent);
      font-weight: 600;
    }}
    .nav-item.active::before {{
      content: "";
      position: absolute;
      left: 0;
      top: 6px;
      bottom: 6px;
      width: 3px;
      border-radius: 2px;
      background: var(--cat-color, var(--accent-sky));
    }}
    .nav-label {{
      flex: 1;
      min-width: 0;
    }}
    .nav-count {{
      font-family: "JetBrains Mono", monospace;
      font-size: 0.7rem;
      color: var(--text-tertiary);
      font-variant-numeric: tabular-nums;
      flex-shrink: 0;
    }}

    /* Directory Sections */
    .dir-section {{
      margin-bottom: 3rem;
      scroll-margin-top: 76px;
    }}
    .section-head {{
      margin-bottom: 1.15rem;
      padding-bottom: 0.75rem;
      border-bottom: 1px solid var(--border);
    }}
    .section-title-row {{
      display: flex;
      align-items: center;
      gap: 0.65rem;
    }}
    .cat-emblem {{
      width: 32px;
      height: 32px;
      border-radius: 9px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      color: var(--cat-color, var(--accent-sky));
      background: var(--cat-soft, var(--surface));
      border: 1px solid var(--cat-border, var(--border));
      flex-shrink: 0;
    }}
    .section-title-row h2 {{
      margin: 0;
      font-family: "Plus Jakarta Sans", "Inter", sans-serif;
      font-size: 1.32rem;
      font-weight: 700;
      letter-spacing: -0.025em;
    }}
    .section-pill {{
      font-family: "JetBrains Mono", monospace;
      font-size: 0.72rem;
      font-weight: 700;
      padding: 0.14rem 0.55rem;
      border-radius: 999px;
      border: 1px solid var(--cat-border, var(--border));
      background: var(--cat-soft, var(--surface));
      color: var(--cat-color, var(--text-secondary));
    }}
    .section-desc {{
      margin: 0.38rem 0 0;
      font-size: 0.88rem;
      color: var(--text-secondary);
    }}

    .group-wrap {{ margin-bottom: 1.65rem; }}
    .subcat-bar {{
      display: flex;
      align-items: center;
      gap: 0.75rem;
      margin: 1.25rem 0 0.8rem;
    }}
    .subcat-bar h3 {{
      margin: 0;
      font-size: 0.84rem;
      font-weight: 600;
      letter-spacing: 0.01em;
      color: var(--text-secondary);
      white-space: nowrap;
      scroll-margin-top: 76px;
    }}
    .subcat-line {{
      height: 1px;
      flex: 1;
      background: var(--border);
    }}

    /* Bento Cards */
    .bento-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
      gap: 0.9rem;
    }}
    .plugin-card {{
      position: relative;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 13px;
      padding: 1.05rem 1.1rem 0.9rem;
      box-shadow: var(--card-bevel);
      display: flex;
      flex-direction: column;
      gap: 0.72rem;
      overflow: hidden;
      transition: border-color 0.18s ease, background 0.18s ease, transform 0.18s ease, box-shadow 0.18s ease;
    }}
    .plugin-card::before {{
      content: "";
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      height: 2px;
      background: linear-gradient(90deg, transparent, var(--cat-color, var(--accent-sky)), transparent);
      opacity: 0.32;
      transition: opacity 0.2s ease;
    }}
    .plugin-card:hover {{
      border-color: var(--cat-border, var(--border-strong));
      background: var(--surface-hover);
      transform: translateY(-2px);
      box-shadow: var(--card-shadow-hover), var(--card-bevel);
    }}
    .plugin-card:hover::before {{ opacity: 0.95; }}

    .card-head {{
      display: flex;
      align-items: flex-start;
      gap: 0.75rem;
    }}
    .card-icon {{
      width: 38px;
      height: 38px;
      border-radius: 10px;
      overflow: hidden;
      border: 1px solid var(--border);
      background: var(--surface-subtle);
      flex-shrink: 0;
      display: flex;
      align-items: center;
      justify-content: center;
    }}
    .card-icon img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }}
    .mono-fallback {{
      width: 100%;
      height: 100%;
      display: flex;
      align-items: center;
      justify-content: center;
      font-family: "Plus Jakarta Sans", sans-serif;
      font-size: 0.78rem;
      font-weight: 800;
      letter-spacing: -0.02em;
      color: #fff;
      background: linear-gradient(135deg, var(--mono-a), var(--mono-b));
    }}

    .card-title-group {{
      min-width: 0;
      flex: 1;
    }}
    .card-title {{
      margin: 0;
      font-size: 0.95rem;
      font-weight: 600;
      line-height: 1.3;
      letter-spacing: -0.01em;
    }}
    .card-link {{
      display: inline;
      color: var(--text-primary);
    }}
    .tail-nw {{ white-space: nowrap; }}
    .ext-arrow {{
      display: inline-block;
      vertical-align: -1px;
      margin-left: 0.24rem;
      color: var(--text-tertiary);
      transition: transform 0.16s ease, color 0.16s ease;
    }}
    .plugin-card:hover .ext-arrow {{
      color: var(--text-primary);
      transform: translate(2px, -2px);
    }}
    .card-sub {{
      margin-top: 0.16rem;
      font-family: "JetBrains Mono", monospace;
      font-size: 0.72rem;
      color: var(--text-tertiary);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }}

    /* Trust Pills */
    .trust-pill {{
      display: inline-flex;
      align-items: center;
      gap: 0.32rem;
      height: 22px;
      padding: 0 0.5rem;
      border-radius: 999px;
      font-size: 0.69rem;
      font-weight: 600;
      flex-shrink: 0;
      border: 1px solid var(--border);
      background: var(--surface-subtle);
      color: var(--text-secondary);
    }}
    .trust-pill .status-dot {{ width: 6px; height: 6px; border-radius: 50%; }}
    .tier-official {{
      color: #2DD4BF;
      border-color: rgba(45, 212, 191, 0.30);
      background: rgba(45, 212, 191, 0.11);
    }}
    .tier-standard {{
      color: #4ADE80;
      border-color: rgba(74, 222, 128, 0.26);
      background: rgba(74, 222, 128, 0.09);
    }}
    .tier-standard .status-dot {{ background: #22C55E; }}
    .tier-extended {{
      color: #38BDF8;
      border-color: rgba(56, 189, 248, 0.28);
      background: rgba(56, 189, 248, 0.10);
    }}
    .tier-extended .status-dot {{ background: #0EA5E9; }}
    .tier-patcher {{
      color: #FBBF24;
      border-color: rgba(251, 191, 36, 0.30);
      background: rgba(251, 191, 36, 0.10);
    }}
    .tier-patcher .status-dot {{ background: #F59E0B; }}
    .tier-alert {{
      color: #FB7185;
      border-color: rgba(251, 113, 133, 0.30);
      background: rgba(251, 113, 133, 0.10);
    }}
    .tier-alert .status-dot {{ background: #F43F5E; }}
    [data-theme="light"] .tier-official {{ color: #0F766E; }}
    [data-theme="light"] .tier-standard {{ color: #15803D; }}
    [data-theme="light"] .tier-extended {{ color: #0369A1; }}
    [data-theme="light"] .tier-patcher {{ color: #B45309; }}

    .card-body {{
      margin: 0;
      font-size: 0.855rem;
      line-height: 1.6;
      color: var(--text-secondary);
      flex: 1;
    }}
    .card-body a {{
      color: var(--accent-sky);
      text-decoration: underline;
      text-underline-offset: 2px;
    }}

    /* Card Footer */
    .card-foot {{
      margin-top: auto;
      padding-top: 0.68rem;
      border-top: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 0.5rem;
    }}
    .tag-cluster {{
      display: flex;
      align-items: center;
      gap: 0.32rem;
      flex-wrap: wrap;
      min-width: 0;
    }}
    .micro-tag {{
      font-family: "JetBrains Mono", monospace;
      font-size: 0.69rem;
      font-weight: 500;
      color: var(--text-secondary);
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      padding: 0.13rem 0.46rem;
      border-radius: 6px;
      white-space: nowrap;
    }}
    .micro-tag.tone-sky {{ color: #7DD3FC; background: rgba(56, 189, 248, 0.11); border-color: rgba(56, 189, 248, 0.24); }}
    .micro-tag.tone-violet {{ color: #C4B5FD; background: rgba(167, 139, 250, 0.12); border-color: rgba(167, 139, 250, 0.26); }}
    .micro-tag.tone-emerald {{ color: #6EE7B7; background: rgba(52, 211, 153, 0.11); border-color: rgba(52, 211, 153, 0.24); }}
    .micro-tag.tone-amber {{ color: #FCD34D; background: rgba(251, 191, 36, 0.11); border-color: rgba(251, 191, 36, 0.24); }}
    .micro-tag.tone-rose {{ color: #F9A8D4; background: rgba(244, 114, 182, 0.11); border-color: rgba(244, 114, 182, 0.24); }}
    .micro-tag.tone-cyan {{ color: #A5F3FC; background: rgba(34, 211, 238, 0.09); border-color: rgba(34, 211, 238, 0.20); }}
    [data-theme="light"] .micro-tag.tone-sky {{ color: #0369A1; }}
    [data-theme="light"] .micro-tag.tone-violet {{ color: #5B21B6; }}
    [data-theme="light"] .micro-tag.tone-emerald {{ color: #047857; }}
    [data-theme="light"] .micro-tag.tone-amber {{ color: #B45309; }}
    [data-theme="light"] .micro-tag.tone-rose {{ color: #BE185D; }}
    [data-theme="light"] .micro-tag.tone-cyan {{ color: #0E7490; }}

    .mkt-foot {{ gap: 0.55rem; }}
    .cid-box {{
      min-width: 0;
      flex: 1;
      display: flex;
      align-items: center;
      gap: 0.35rem;
      overflow: hidden;
    }}
    .cid-code {{
      font-size: 0.72rem;
      color: var(--text-primary);
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      padding: 0.2rem 0.5rem;
      border-radius: 6px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }}
    .cid-ns {{
      color: var(--text-tertiary);
      font-weight: 400;
    }}
    .extra-count {{
      font-size: 0.69rem;
      color: var(--text-tertiary);
      white-space: nowrap;
      flex-shrink: 0;
    }}

    .foot-actions {{
      display: inline-flex;
      align-items: center;
      gap: 0.42rem;
      flex-shrink: 0;
    }}
    .subtle-action {{
      font-size: 0.73rem;
      font-weight: 500;
      color: var(--text-tertiary);
      padding: 0.2rem 0.35rem;
    }}
    .subtle-action:hover {{ color: var(--text-primary); }}

    .action-copy {{
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 0.32rem;
      height: 26px;
      padding: 0 0.56rem;
      border-radius: 6px;
      border: 1px solid var(--border);
      background: var(--surface-subtle);
      color: var(--text-secondary);
      font-family: inherit;
      font-size: 0.72rem;
      font-weight: 600;
      transition: all 0.14s;
    }}
    .action-copy.ghost {{
      background: transparent;
      border-color: transparent;
      color: var(--text-tertiary);
    }}
    .plugin-card:hover .action-copy.ghost {{
      border-color: var(--border);
      background: var(--surface-subtle);
      color: var(--text-secondary);
    }}
    .action-copy:hover {{
      border-color: var(--border-strong) !important;
      color: var(--text-primary) !important;
    }}
    .action-copy.copied {{
      color: #10B981 !important;
      border-color: rgba(16, 185, 129, 0.35) !important;
      background: rgba(16, 185, 129, 0.1) !important;
    }}

    /* Compact List View Mode */
    [data-view="list"] .bento-grid {{
      grid-template-columns: 1fr;
      gap: 0.45rem;
    }}
    [data-view="list"] .plugin-card {{
      display: grid;
      grid-template-columns: 280px minmax(0, 1fr) auto;
      align-items: center;
      padding: 0.72rem 1rem;
      gap: 1.1rem;
    }}
    [data-view="list"] .plugin-card:hover {{ transform: none; }}
    [data-view="list"] .card-head {{
      align-items: center;
      min-width: 0;
    }}
    [data-view="list"] .card-body {{
      font-size: 0.83rem;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }}
    [data-view="list"] .card-foot {{
      margin-top: 0;
      padding-top: 0;
      border-top: none;
      justify-content: flex-end;
    }}

    /* Empty State */
    .empty-box {{
      display: none;
      padding: 3.5rem 1.5rem;
      text-align: center;
      border: 1px dashed var(--border-strong);
      border-radius: 14px;
      background: var(--surface);
    }}
    .empty-box h3 {{ margin: 0 0 0.4rem; font-size: 1.05rem; }}
    .empty-box p {{ margin: 0 0 1.1rem; font-size: 0.88rem; color: var(--text-secondary); }}

    /* Quickstart & FAQ Section */
    .guide-wrap {{
      border-top: 1px solid var(--border);
      background: var(--bg-elevated);
      padding: 3.5rem 1.5rem;
    }}
    .guide-inner {{
      max-width: 1360px;
      margin: 0 auto;
    }}
    .guide-head {{ margin-bottom: 1.6rem; }}
    .guide-head h2 {{
      margin: 0 0 0.35rem;
      font-family: "Plus Jakarta Sans", sans-serif;
      font-size: 1.45rem;
      letter-spacing: -0.025em;
    }}
    .guide-head p {{ margin: 0; color: var(--text-secondary); font-size: 0.92rem; }}

    .quickstart-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
      gap: 1rem;
      margin-bottom: 1rem;
    }}
    .guide-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 13px;
      padding: 1.25rem 1.35rem;
      box-shadow: var(--card-bevel);
    }}
    .guide-card h3 {{
      margin: 0 0 0.5rem;
      font-size: 0.96rem;
      font-weight: 600;
    }}
    .guide-card p {{
      margin: 0;
      font-size: 0.86rem;
      line-height: 1.62;
      color: var(--text-secondary);
    }}
    .pre-cmd {{
      margin: 0.7rem 0 0;
      padding: 0.75rem 0.9rem;
      border-radius: 9px;
      background: var(--bg);
      border: 1px solid var(--border);
      font-family: "JetBrains Mono", monospace;
      font-size: 0.76rem;
      line-height: 1.65;
      color: var(--text-secondary);
      overflow-x: auto;
    }}

    /* Footer */
    .site-footer {{
      border-top: 1px solid var(--border);
      padding: 1.8rem 1.5rem;
      font-size: 0.8rem;
      color: var(--text-tertiary);
    }}
    .footer-inner {{
      max-width: 1360px;
      margin: 0 auto;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
      flex-wrap: wrap;
    }}
    .footer-links {{ display: flex; gap: 1.1rem; flex-wrap: wrap; }}
    .footer-links a:hover {{ color: var(--text-primary); }}

    /* Responsive */
    @media (max-width: 1024px) {{
      .workspace {{ grid-template-columns: 1fr; gap: 1.25rem; }}
      .nav-rail {{
        position: static;
        max-height: none;
        display: flex;
        align-items: center;
        gap: 0.35rem;
        overflow-x: auto;
        padding-bottom: 0.35rem;
      }}
      .rail-header, .result-counter {{ display: none; }}
      .nav-item {{ white-space: nowrap; flex-shrink: 0; border: 1px solid var(--border); background: var(--surface); }}
      .nav-item.active::before {{ display: none; }}
      [data-view="list"] .plugin-card {{ flex-direction: column; align-items: stretch; }}
      [data-view="list"] .card-head {{ width: auto; }}
    }}
    @media (max-width: 680px) {{
      .metrics-strip {{ grid-template-columns: repeat(2, 1fr); gap: 1.1rem; }}
      .nav-text-link, .brand-tag, .view-toggle {{ display: none; }}
      .header-inner, .hero-inner, .command-dock, .workspace {{ padding-left: 1rem; padding-right: 1rem; }}
    }}
  </style>
</head>
<body>
  <header class="site-header">
    <div class="header-inner">
      <a class="brand" href="./">
        <span class="brand-mark" aria-hidden="true">
          <svg width="15" height="15" viewBox="0 0 16 16" fill="none">
            <path d="M3.2 10.5L8 2.6l4.8 7.9M5 13.2h6" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
        </span>
        <span>Antigravity Plugins</span>
        <span class="brand-tag">v2026.11</span>
      </a>

      <div class="header-right">
        <a class="nav-text-link" href="#quickstart">{html.escape(nav_install)}</a>
        <div class="lang-seg" role="navigation" aria-label="Language">
          <a href="{"../" if is_zh else "./"}" class="{en_active.strip()}">EN</a>
          <a href="{"./" if is_zh else "./zh/"}" class="{zh_active.strip()}">中文</a>
        </div>
        <button type="button" id="theme-toggle" class="icon-btn" aria-label="Toggle color theme">
          <svg class="sun-icon" width="15" height="15" viewBox="0 0 16 16" fill="none"><circle cx="8" cy="8" r="3.2" stroke="currentColor" stroke-width="1.4"/><path d="M8 1.5v1.6M8 12.9v1.6M1.5 8h1.6M12.9 8h1.6M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M12.6 3.4l-1.1 1.1M4.5 11.5l-1.1 1.1" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>
          <svg class="moon-icon" width="15" height="15" viewBox="0 0 16 16" fill="none"><path d="M13.2 9.8A5.6 5.6 0 016.2 2.8a5.6 5.6 0 107 7z" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></svg>
        </button>
        <a class="btn-ghost" href="{REPO_URL}/issues/new?template=submit-plugin.yml" target="_blank" rel="noopener">{html.escape(submit_cta)}</a>
        <a class="btn-primary" href="{REPO_URL}" target="_blank" rel="noopener">
          <svg width="14" height="14" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M8 .25a.75.75 0 01.673.418l1.882 3.815 4.21.612a.75.75 0 01.416 1.279l-3.046 2.97.719 4.192a.75.75 0 01-1.088.791L8 12.347l-3.766 1.98a.75.75 0 01-1.088-.79l.72-4.194L.818 6.374a.75.75 0 01.416-1.28l4.21-.611L7.327.668A.75.75 0 018 .25z"/></svg>
          <span>{html.escape(star_cta)}</span>
        </a>
      </div>
    </div>
  </header>

  <section class="hero-wrap">
    <div class="hero-grid-bg"></div>
    <div class="hero-spotlight"></div>
    <div class="hero-inner">
      <div class="status-chip">
        <span class="pulse-dot"></span>
        <span>{html.escape(status_banner)}</span>
      </div>
      <h1 class="hero-title">{hero_h1_html}</h1>
      <p class="hero-desc">{hero_sub}</p>
      <div class="metrics-strip">
        {metrics_html}
      </div>
    </div>
  </section>

  <div class="command-dock" role="search">
    <div class="dock-panel">
      <div class="search-row">
        <svg class="search-icon" width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
          <circle cx="7.2" cy="7.2" r="4.8" stroke="currentColor" stroke-width="1.5"/>
          <path d="M10.8 10.8L14 14" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
        </svg>
        <input id="search-input" class="search-input" type="search" placeholder="{html.escape(search_placeholder, quote=True)}" autocomplete="off" aria-label="{html.escape(search_placeholder, quote=True)}" />
        <button type="button" id="clear-search" class="clear-btn" aria-label="Clear search">×</button>
        <kbd class="kbd-hint">⌘K</kbd>
      </div>

      <div class="filter-bar">
        <div class="surface-scroll" id="surface-filters">
          {surface_btns}
        </div>
        <div class="right-controls">
          <div class="scope-group" id="tier-filters">
            {"".join(scope_btns)}
          </div>
          <div class="view-toggle" role="group" aria-label="Layout view">
            <button type="button" class="view-btn active" data-view-btn="grid" title="Grid view">
              <svg width="14" height="14" viewBox="0 0 16 16" fill="none"><rect x="2" y="2" width="5" height="5" rx="1" stroke="currentColor" stroke-width="1.4"/><rect x="9" y="2" width="5" height="5" rx="1" stroke="currentColor" stroke-width="1.4"/><rect x="2" y="9" width="5" height="5" rx="1" stroke="currentColor" stroke-width="1.4"/><rect x="9" y="9" width="5" height="5" rx="1" stroke="currentColor" stroke-width="1.4"/></svg>
            </button>
            <button type="button" class="view-btn" data-view-btn="list" title="Compact list view">
              <svg width="14" height="14" viewBox="0 0 16 16" fill="none"><path d="M2.5 4h11M2.5 8h11M2.5 12h11" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>

  <div class="workspace" id="workspace-root" data-view="grid">
    <aside class="nav-rail" aria-label="{html.escape(toc_heading, quote=True)}">
      <div class="rail-header">{html.escape(toc_heading)}</div>
      <div class="result-counter" id="result-counter">{html.escape(showing_tpl.replace("{n}", str(total)))}</div>
      {"".join(toc_links)}
    </aside>

    <main id="directory-main">
      <div id="empty-state" class="empty-box">
        <h3>{html.escape(empty_title)}</h3>
        <p>{html.escape(empty_msg)}</p>
        <button type="button" id="reset-filters" class="btn-primary">{html.escape(reset_btn)}</button>
      </div>
      {"".join(section_blocks)}
    </main>
  </div>

  <section id="quickstart" class="guide-wrap" aria-labelledby="guide-heading">
    <div class="guide-inner">
      <div class="guide-head">
        <h2 id="guide-heading">{html.escape(install_heading)}</h2>
        <p>{html.escape(install_sub)}</p>
      </div>
      <div class="quickstart-grid">
        <div class="guide-card">
          <h3>{html.escape(mkt_box_title)}</h3>
          <p>{mkt_box_desc}</p>
          <pre class="pre-cmd">Antigravity 2.0 → Customizations → Plugins → Paste Catalog ID</pre>
        </div>
        <div class="guide-card">
          <h3>{html.escape(cli_box_title)}</h3>
          <pre class="pre-cmd">git clone https://github.com/&lt;owner&gt;/&lt;plugin-repo&gt;.git
cd &lt;plugin-repo&gt; &amp;&amp; ./install.sh
agy plugin enable &lt;plugin-dir&gt;</pre>
        </div>
      </div>
      <div class="quickstart-grid">
        {faq_html}
      </div>
    </div>
  </section>

  <footer class="site-footer">
    <div class="footer-inner">
      <span>CC0-1.0 Public Domain · Maintained by <a href="https://github.com/biTQ-m" target="_blank" rel="noopener">@biTQ-m</a> · Updated {html.escape(iso_date[:10])}</span>
      <div class="footer-links">
        <a href="{REPO_URL}" target="_blank" rel="noopener">GitHub Repository</a>
        <a href="{REPO_URL}/blob/main/CONTRIBUTING.md" target="_blank" rel="noopener">Contributing</a>
        <a href="{asset_prefix}sitemap.xml">Sitemap</a>
        <a href="{asset_prefix}llms.txt">llms.txt</a>
      </div>
    </div>
  </footer>

  <script>
    (() => {{
      const rootHtml = document.documentElement;
      const workspace = document.getElementById('workspace-root');
      const themeBtn = document.getElementById('theme-toggle');
      const input = document.getElementById('search-input');
      const clearBtn = document.getElementById('clear-search');
      const resetBtn = document.getElementById('reset-filters');
      const counterEl = document.getElementById('result-counter');
      const surfaceBtns = Array.from(document.querySelectorAll('#surface-filters .surface-pill'));
      const tierBtns = Array.from(document.querySelectorAll('#tier-filters .scope-btn'));
      const viewBtns = Array.from(document.querySelectorAll('[data-view-btn]'));
      const cards = Array.from(document.querySelectorAll('.plugin-card'));
      const groups = Array.from(document.querySelectorAll('.group-wrap'));
      const sections = Array.from(document.querySelectorAll('.dir-section'));
      const navItems = Array.from(document.querySelectorAll('.nav-item'));
      const emptyBox = document.getElementById('empty-state');

      const tplShowing = {json.dumps(showing_tpl)};
      const checkSvg = {json.dumps(CHECK_SVG)};
      const copySvg = {json.dumps(COPY_SVG)};
      const copiedText = {json.dumps(copied_label)};

      let activeSurface = 'all';
      let activeTier = 'all';

      themeBtn?.addEventListener('click', () => {{
        const next = rootHtml.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
        rootHtml.setAttribute('data-theme', next);
        try {{ localStorage.setItem('agy-dir-theme', next); }} catch (_) {{}}
      }});

      viewBtns.forEach(btn => {{
        btn.addEventListener('click', () => {{
          viewBtns.forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          workspace.setAttribute('data-view', btn.dataset.viewBtn || 'grid');
        }});
      }});

      function applyFilters() {{
        const rawQ = (input.value || '').trim().toLowerCase();
        clearBtn.style.display = rawQ ? 'inline-flex' : 'none';
        const terms = rawQ ? rawQ.split(/\\s+/) : [];
        let totalVisible = 0;

        for (const card of cards) {{
          const tierOk = activeTier === 'all' || card.dataset.tier === activeTier;
          const surfList = (card.dataset.surfaces || '').split(' ');
          const surfOk = activeSurface === 'all' || surfList.includes(activeSurface);
          const hay = card.dataset.search || '';
          const searchOk = terms.every(t => hay.includes(t));
          const show = tierOk && surfOk && searchOk;
          card.style.display = show ? '' : 'none';
          if (show) totalVisible++;
        }}

        for (const grp of groups) {{
          const hasAny = Array.from(grp.querySelectorAll('.plugin-card')).some(c => c.style.display !== 'none');
          grp.style.display = hasAny ? '' : 'none';
        }}

        for (const sec of sections) {{
          const slug = sec.dataset.section;
          const visibleInSec = Array.from(sec.querySelectorAll('.plugin-card')).filter(c => c.style.display !== 'none').length;
          sec.style.display = visibleInSec > 0 ? '' : 'none';
          const pill = document.querySelector(`[data-sec-pill="${{slug}}"]`);
          if (pill) pill.textContent = String(visibleInSec);
          const navCnt = document.querySelector(`[data-cat-count="${{slug}}"]`);
          if (navCnt) {{
            navCnt.textContent = String(visibleInSec);
            const navLink = navCnt.closest('.nav-item');
            if (navLink) navLink.style.display = visibleInSec > 0 ? '' : 'none';
          }}
        }}

        if (counterEl) counterEl.textContent = tplShowing.replace('{{n}}', String(totalVisible));
        emptyBox.style.display = totalVisible === 0 ? 'block' : 'none';
      }}

      const params = new URLSearchParams(window.location.search);
      if (params.get('q')) {{
        input.value = params.get('q');
        applyFilters();
      }}

      input.addEventListener('input', () => {{
        applyFilters();
        const url = new URL(window.location.href);
        if (input.value.trim()) url.searchParams.set('q', input.value.trim());
        else url.searchParams.delete('q');
        window.history.replaceState(null, '', url);
      }});

      clearBtn.addEventListener('click', () => {{
        input.value = '';
        input.dispatchEvent(new Event('input'));
        input.focus();
      }});

      resetBtn?.addEventListener('click', () => {{
        input.value = '';
        activeSurface = 'all';
        activeTier = 'all';
        surfaceBtns.forEach((b, i) => b.classList.toggle('active', i === 0));
        tierBtns.forEach((b, i) => b.classList.toggle('active', i === 0));
        input.dispatchEvent(new Event('input'));
      }});

      window.addEventListener('keydown', (e) => {{
        if (((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') || (e.key === '/' && document.activeElement !== input)) {{
          e.preventDefault();
          input.focus();
          input.select();
        }} else if (e.key === 'Escape' && document.activeElement === input && input.value) {{
          input.value = '';
          input.dispatchEvent(new Event('input'));
        }}
      }});

      surfaceBtns.forEach(btn => {{
        btn.addEventListener('click', () => {{
          surfaceBtns.forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          activeSurface = btn.dataset.surface || 'all';
          applyFilters();
        }});
      }});

      tierBtns.forEach(btn => {{
        btn.addEventListener('click', () => {{
          tierBtns.forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          activeTier = btn.dataset.tier || 'all';
          applyFilters();
        }});
      }});

      document.addEventListener('click', (e) => {{
        const btn = e.target.closest('.action-copy');
        if (!btn) return;
        const text = btn.dataset.copy || '';
        const labelSpan = btn.querySelector('.btn-txt');
        const origLabel = labelSpan ? labelSpan.textContent : '';
        navigator.clipboard?.writeText(text).then(() => {{
          btn.classList.add('copied');
          btn.innerHTML = `${{checkSvg}}<span class="btn-txt">${{copiedText}}</span>`;
          setTimeout(() => {{
            btn.classList.remove('copied');
            btn.innerHTML = `${{copySvg}}<span class="btn-txt">${{origLabel}}</span>`;
          }}, 1400);
        }});
      }});

      function syncActiveNav() {{
        const visibleSecs = sections.filter(s => s.style.display !== 'none');
        if (!visibleSecs.length) return;
        let currentId = visibleSecs[0].dataset.section;
        for (const sec of visibleSecs) {{
          if (sec.getBoundingClientRect().top <= 130) {{
            currentId = sec.dataset.section;
          }} else {{
            break;
          }}
        }}
        navItems.forEach(a => a.classList.toggle('active', a.dataset.target === currentId));
      }}
      window.addEventListener('scroll', syncActiveNav, {{ passive: true }});
      syncActiveNav();
    }})();
  </script>
</body>
</html>
"""


def build_sitemap(site_url: str, iso_date: str) -> str:
    en_url = f"{site_url}/"
    zh_url = f"{site_url}/zh/"
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
        xmlns:xhtml="http://www.w3.org/1999/xhtml">
  <url>
    <loc>{html.escape(en_url)}</loc>
    <lastmod>{iso_date}</lastmod>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
    <xhtml:link rel="alternate" hreflang="en" href="{html.escape(en_url)}" />
    <xhtml:link rel="alternate" hreflang="zh-CN" href="{html.escape(zh_url)}" />
    <xhtml:link rel="alternate" hreflang="x-default" href="{html.escape(en_url)}" />
  </url>
  <url>
    <loc>{html.escape(zh_url)}</loc>
    <lastmod>{iso_date}</lastmod>
    <changefreq>daily</changefreq>
    <priority>0.9</priority>
    <xhtml:link rel="alternate" hreflang="en" href="{html.escape(en_url)}" />
    <xhtml:link rel="alternate" hreflang="zh-CN" href="{html.escape(zh_url)}" />
    <xhtml:link rel="alternate" hreflang="x-default" href="{html.escape(en_url)}" />
  </url>
</urlset>
"""


def build_llms_txt(site_url: str, items: list[dict]) -> str:
    lines = [
        "# Awesome Antigravity Plugins",
        "",
        f"> Curated bilingual directory of {len(items)}+ open-source plugins, UI Sidecars, interactive MCP Apps, macOS/Desktop HUDs, CLI statuslines, SKILL.md suites, and official Marketplace extensions for Google Antigravity (`agy` CLI & Antigravity 2.0 Desktop/IDE).",
        "",
        f"- Canonical Repository: {REPO_URL}",
        f"- Web Directory (English): {site_url}/",
        f"- Web Directory (简体中文): {site_url}/zh/",
        f"- English Markdown Source: {REPO_URL}/blob/main/README.md",
        f"- Chinese Markdown Source: {REPO_URL}/blob/main/README_CN.md",
        "",
        "## Featured Highlights",
    ]
    for it in items[:25]:
        target = it["url"] if it["kind"] == "community" else (it["repo_url"] or REPO_URL)
        lines.append(f"- [{it['name']}]({target}): {it['desc_plain']}")
    return "\n".join(lines) + "\n"


FAVICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <defs>
    <linearGradient id="ag" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#38BDF8"/>
      <stop offset="55%" stop-color="#6366F1"/>
      <stop offset="100%" stop-color="#EC4899"/>
    </linearGradient>
  </defs>
  <rect width="64" height="64" rx="16" fill="url(#ag)"/>
  <path d="M19 41 L32 18 L45 41 M24 47 L40 47" fill="none" stroke="#FFFFFF" stroke-width="4.8" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Build SEO static directory for GitHub Pages")
    parser.add_argument("--out", default=str(ROOT / "dist"), help="Output directory (default: dist)")
    parser.add_argument(
        "--site-url",
        default=os.environ.get("SITE_URL", DEFAULT_SITE_URL),
        help="Public base URL without trailing slash",
    )
    parser.add_argument(
        "--google-site-verification",
        default=os.environ.get("GOOGLE_SITE_VERIFICATION", "").strip(),
        help="Optional Google Search Console verification token",
    )
    args = parser.parse_args()

    site_url = args.site_url.rstrip("/")
    out_dir = Path(args.out).resolve()
    if out_dir.exists():
        shutil.rmtree(out_dir)
    (out_dir / "zh").mkdir(parents=True, exist_ok=True)
    (out_dir / "assets").mkdir(parents=True, exist_ok=True)

    iso_date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    en_cats, en_items, en_tiers = parse_catalog(ROOT / "README.md")
    zh_cats, zh_items, zh_tiers = parse_catalog(ROOT / "README_CN.md")

    en_html = render_page(
        lang="en",
        site_url=site_url,
        categories=en_cats,
        items=en_items,
        tier_counts=en_tiers,
        gsc_token=args.google_site_verification,
        iso_date=iso_date,
    )
    zh_html = render_page(
        lang="zh-CN",
        site_url=site_url,
        categories=zh_cats,
        items=zh_items,
        tier_counts=zh_tiers,
        gsc_token=args.google_site_verification,
        iso_date=iso_date,
    )

    (out_dir / "index.html").write_text(en_html, encoding="utf-8")
    (out_dir / "zh" / "index.html").write_text(zh_html, encoding="utf-8")
    (out_dir / "sitemap.xml").write_text(build_sitemap(site_url, iso_date), encoding="utf-8")
    (out_dir / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {site_url}/sitemap.xml\n",
        encoding="utf-8",
    )
    (out_dir / "llms.txt").write_text(build_llms_txt(site_url, en_items), encoding="utf-8")
    (out_dir / "favicon.svg").write_text(FAVICON_SVG, encoding="utf-8")
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")

    shutil.copy2(ROOT / "assets" / "banner.svg", out_dir / "assets" / "banner.svg")
    for gfile in (ROOT / "assets").glob("google*.html"):
        shutil.copy2(gfile, out_dir / gfile.name)

    print(
        f"Built static SEO site in {out_dir}: EN={len(en_items)} entries, ZH={len(zh_items)} entries, "
        f"sitemap.xml + robots.txt + llms.txt ready ({site_url}/)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
