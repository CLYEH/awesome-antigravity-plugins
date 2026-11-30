#!/usr/bin/env python3
"""Zero-dependency bilingual SEO static site generator for Awesome Antigravity Plugins.

Compiles README.md (English) and README_CN.md (Simplified Chinese) into a fast,
pre-rendered static HTML directory with:
  - Semantic HTML5 (<main>, <section>, <article>, <h1>/<h2>/<h3>) for Googlebot
  - Bilingual routes (/ and /zh/) with reciprocal hreflang & canonical tags
  - Rich JSON-LD (@graph: WebSite + CollectionPage + ItemList + FAQPage)
  - sitemap.xml (with xhtml:link alternates), robots.txt, llms.txt, and .nojekyll
  - Optional Google Search Console verification tag via GOOGLE_SITE_VERIFICATION
  - Progressive-enhancement instant search (?q=), tier filters, and Catalog ID copy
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
    "🛡️": {"key": "official", "en": "Official / Verified", "zh": "官方 / 认证伙伴"},
    "🟢": {"key": "standard", "en": "Standard Sandboxed", "zh": "标准沙箱插件"},
    "🔵": {"key": "extended", "en": "Extended Scope / Bridge", "zh": "扩展边界 / 桥接"},
    "🟡": {"key": "patcher", "en": "Client Patcher / Binary", "zh": "客户端补丁 / 二进制"},
    "🔴": {"key": "alert", "en": "Audit / Link Alert", "zh": "链接异常 / 待巡检"},
}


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

    staged = INLINE_CODE_RE.sub(repl_code, text)
    staged = INLINE_LINK_RE.sub(repl_link, staged)
    escaped = html.escape(staged)
    for idx, tok in enumerate(tokens):
        escaped = escaped.replace(f"\x00TOK{idx}\x00", tok)
    return escaped


def strip_md(text: str) -> str:
    cleaned = INLINE_LINK_RE.sub(r"\1", text)
    cleaned = INLINE_CODE_RE.sub(r"\1", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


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
                    "title": title,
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
                    "title": title,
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
            icon, name, url, repo_override, raw_desc = (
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

            item = {
                "kind": "community",
                "icon": icon,
                "tier_key": TIER_META[icon]["key"],
                "name": name,
                "url": url,
                "repo_url": repo_override,
                "catalog_id": "",
                "extra_ids": "",
                "desc_html": render_inline_md(desc_body),
                "desc_plain": strip_md(desc_body),
                "tag": tag,
                "category": current_h2["title"],
                "subcategory": current_group["title"],
            }
            current_group["items"].append(item)
            flat_items.append(item)
            tier_counts[icon] += 1
            continue

        tm = TABLE_ROW_RE.match(line)
        if tm:
            name, catalog_id, extra_cell, highlights = (
                tm.group(1).strip(),
                tm.group(2).strip(),
                tm.group(3).strip(),
                tm.group(4).strip(),
            )
            repo_m = REPO_LINK_IN_CELL_RE.search(extra_cell)
            repo_url = repo_m.group(1) if repo_m else ""
            extra_clean = REPO_LINK_IN_CELL_RE.sub("", extra_cell).strip(" ()*（），,")

            item = {
                "kind": "marketplace",
                "icon": "🛡️",
                "tier_key": "official",
                "name": name,
                "url": repo_url or REPO_URL,
                "repo_url": repo_url,
                "catalog_id": catalog_id,
                "extra_ids": strip_md(extra_clean),
                "desc_html": render_inline_md(highlights),
                "desc_plain": strip_md(highlights),
                "tag": "Marketplace",
                "category": current_h2["title"],
                "subcategory": current_group["title"],
            }
            current_group["items"].append(item)
            flat_items.append(item)
            tier_counts["🛡️"] += 1

    # Prune empty default groups when H2 immediately opens with H3s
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
        eyebrow = "GOOGLE ANTIGRAVITY 开源生态索引"
        h1_html = 'Awesome <span>Antigravity</span> Plugins'
        subtitle = (
            f"面向 <strong>Google Antigravity（<code>agy</code> CLI &amp; Antigravity 2.0 Desktop / IDE）</strong> 的精选插件检索目录——"
            f"涵盖 {comm_count} 个开源社区扩展与 {mkt_count} 个官方认证 Marketplace 插件，支持每小时 PR 校验与每日安全扫描。"
        )
        search_placeholder = "搜索 190+ 插件名称、功能关键词、Catalog ID 或标签（按 / 聚焦）…"
        filter_all = f"全部 ({total})"
        star_cta = "在 GitHub 点亮 Star"
        submit_cta = "提交新插件"
        switch_label = "English"
        switch_href = en_url
        toc_heading = "分类导航"
        empty_msg = "未找到匹配的插件，请尝试其他关键词或切换安全等级筛选。"
        copy_label = "复制 ID"
        copied_label = "已复制"
        repo_badge_label = "源码仓库"
        install_title = "快速安装与常见问题"
        faq_cards = [
            (
                "什么是 Google Antigravity 插件（plugin.json）？",
                "在 Antigravity 2.0 与 <code>agy</code> CLI 中，<code>plugin.json</code> 将右侧辅助面板 <code>sidecars/</code>、交互式 <code>MCP App</code>（<code>ui://</code>）、<code>skills/</code>、<code>mcp_config.json</code>、<code>hooks.json</code>、<code>rules/AGENTS.md</code> 与 <code>agents/</code> 封装为可一键启停的独立命名空间单元。",
            ),
            (
                "如何安装社区插件与内置应用市场扩展？",
                "内置市场扩展可在桌面端 <strong>Customizations → Plugins</strong> 搜索 <code>Catalog ID</code> 一键安装；社区插件可放入 <code>~/.gemini/config/plugins/&lt;dir&gt;/</code> 或项目级 <code>.agents/plugins/&lt;dir&gt;/</code>（或执行仓库内的 <code>./install.sh</code>），再通过 <code>agy plugin enable</code> 即时启用。",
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
        eyebrow = "GOOGLE ANTIGRAVITY ECOSYSTEM DIRECTORY"
        h1_html = 'Awesome <span>Antigravity</span> Plugins'
        subtitle = (
            f"Searchable directory of <strong>{comm_count} open-source community plugins</strong> and "
            f"<strong>{mkt_count} official &amp; partner Marketplace extensions</strong> for "
            "<strong>Google Antigravity (<code>agy</code> CLI &amp; Antigravity 2.0 Desktop/IDE)</strong>, backed by hourly PR triage and daily security scans."
        )
        search_placeholder = "Search 190+ plugins, UI sidecars, HUDs, Catalog IDs, or tags (press / to focus)..."
        filter_all = f"All ({total})"
        star_cta = "Star on GitHub"
        submit_cta = "Submit a Plugin"
        switch_label = "简体中文"
        switch_href = zh_url
        toc_heading = "Categories"
        empty_msg = "No matching plugins found. Try another keyword or reset the security tier filter."
        copy_label = "Copy ID"
        copied_label = "Copied!"
        repo_badge_label = "Repo"
        install_title = "Quick Install & Ecosystem FAQ"
        faq_cards = [
            (
                "What is a Google Antigravity Plugin (plugin.json)?",
                "In Google Antigravity, a <code>plugin.json</code> bundle packages Auxiliary Pane <code>sidecars/</code>, interactive <code>MCP Apps</code> (<code>ui://</code>), <code>skills/&lt;name&gt;/SKILL.md</code>, <code>mcp_config.json</code>, <code>hooks.json</code>, <code>rules/AGENTS.md</code>, and <code>agents/</code> into one live-toggleable unit.",
            ),
            (
                "How do I install community plugins & Marketplace extensions?",
                "Open <strong>Customizations → Plugins</strong> in Antigravity 2.0 Desktop to install Marketplace extensions by <code>Catalog ID</code>, or clone community plugins into <code>~/.gemini/config/plugins/&lt;plugin-dir&gt;/</code> (or <code>.agents/plugins/</code>) and toggle with <code>agy plugin enable</code>.",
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

    # Filter buttons
    filter_btns = [
        f'<button type="button" class="chip active" data-tier="all">{html.escape(filter_all)}</button>'
    ]
    for icon in ("🛡️", "🟢", "🔵", "🟡"):
        cnt = tier_counts[icon]
        if cnt:
            meta = TIER_META[icon]
            lbl = meta["zh"] if is_zh else meta["en"]
            filter_btns.append(
                f'<button type="button" class="chip" data-tier="{meta["key"]}">{icon} {html.escape(lbl)} ({cnt})</button>'
            )

    # Sidebar TOC & Main Sections
    toc_links: list[str] = []
    section_blocks: list[str] = []
    item_seq = 0

    for cat in categories:
        cat_slug = html.escape(cat["slug"], quote=True)
        toc_links.append(
            f'<a href="#{cat_slug}" class="toc-link"><span>{html.escape(cat["title"])}</span><small>{cat["count"]}</small></a>'
        )

        group_html_parts: list[str] = []
        for grp in cat["groups"]:
            cards_html: list[str] = []
            for it in grp["items"]:
                item_seq += 1
                tier_label = TIER_META[it["icon"]]["zh" if is_zh else "en"]
                search_blob = " ".join(
                    [
                        it["name"],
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
                    repo_html = (
                        f'<a class="ext-link" href="{html.escape(it["repo_url"], quote=True)}" target="_blank" rel="noopener">{repo_badge_label} ↗</a>'
                        if it["repo_url"]
                        else ""
                    )
                    extra_html = (
                        f'<span class="extra-ids">{html.escape(it["extra_ids"])}</span>'
                        if it["extra_ids"]
                        else ""
                    )
                    title_inner = (
                        f'<a href="{html.escape(it["repo_url"], quote=True)}" target="_blank" rel="noopener">{html.escape(it["name"])}</a>'
                        if it["repo_url"]
                        else html.escape(it["name"])
                    )
                    cards_html.append(
                        f'<article id="item-{item_seq}" class="card marketplace" data-tier="{it["tier_key"]}" data-search="{html.escape(search_blob, quote=True)}">'
                        f'<div class="card-top">'
                        f'<span class="tier-icon" title="{html.escape(tier_label, quote=True)}">{it["icon"]}</span>'
                        f'<h4 class="card-title">{title_inner}</h4>'
                        f"{repo_html}"
                        f'<span class="tag-pill mkt">Marketplace</span>'
                        f"</div>"
                        f'<p class="card-desc">{it["desc_html"]}</p>'
                        f'<div class="catalog-bar">'
                        f'<code class="catalog-id">{cid_esc}</code>'
                        f"{extra_html}"
                        f'<button type="button" class="copy-btn" data-copy="{cid_esc}">{copy_label}</button>'
                        f"</div>"
                        f"</article>"
                    )
                else:
                    repo_html = (
                        f'<a class="ext-link" href="{html.escape(it["repo_url"], quote=True)}" target="_blank" rel="noopener">{repo_badge_label} ↗</a>'
                        if it["repo_url"]
                        else ""
                    )
                    tag_html = (
                        f'<span class="tag-pill">{html.escape(it["tag"])}</span>'
                        if it["tag"]
                        else ""
                    )
                    cards_html.append(
                        f'<article id="item-{item_seq}" class="card" data-tier="{it["tier_key"]}" data-search="{html.escape(search_blob, quote=True)}">'
                        f'<div class="card-top">'
                        f'<span class="tier-icon" title="{html.escape(tier_label, quote=True)}">{it["icon"]}</span>'
                        f'<h4 class="card-title"><a href="{html.escape(it["url"], quote=True)}" target="_blank" rel="noopener">{html.escape(it["name"])}</a></h4>'
                        f"{repo_html}"
                        f"{tag_html}"
                        f"</div>"
                        f'<p class="card-desc">{it["desc_html"]}</p>'
                        f"</article>"
                    )

            sub_header = (
                f'<h3 id="{html.escape(grp["slug"], quote=True)}" class="sub-heading">{html.escape(grp["title"])}</h3>'
                if grp["title"]
                else ""
            )
            group_html_parts.append(
                f'<div class="group-block">{sub_header}<div class="card-grid">{"".join(cards_html)}</div></div>'
            )

        intro_html = (
            f'<p class="cat-intro">{render_inline_md(cat["intro"])}</p>'
            if cat["intro"]
            else ""
        )
        section_blocks.append(
            f'<section id="{cat_slug}" class="cat-section">'
            f'<div class="cat-header"><h2>{html.escape(cat["title"])}</h2><span class="cat-count">{cat["count"]}</span></div>'
            f"{intro_html}"
            f'{"".join(group_html_parts)}'
            f"</section>"
        )

    faq_html = "".join(
        f'<div class="faq-card"><h3>{html.escape(q)}</h3><p>{a}</p></div>'
        for q, a in faq_cards
    )

    return f"""<!DOCTYPE html>
<html lang="{lang}">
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

  <script type="application/ld+json">{json_ld}</script>

  <style>
    :root {{
      --bg: #090d1a;
      --bg-elev: #11182d;
      --bg-card: #131c34;
      --bg-card-hover: #182443;
      --border: rgba(148, 163, 184, 0.16);
      --border-strong: rgba(99, 102, 241, 0.45);
      --text: #f8fafc;
      --text-muted: #94a3b8;
      --accent: #818cf8;
      --accent-pink: #f472b6;
      --accent-cyan: #38bdf8;
      --chip-bg: #1e293b;
    }}
    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; background: var(--bg); color: var(--text); font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif; line-height: 1.6; }}
    body {{ margin: 0; background: radial-gradient(circle at 18% 0%, rgba(79, 70, 229, 0.22), transparent 38%), radial-gradient(circle at 85% 8%, rgba(236, 72, 153, 0.16), transparent 34%), var(--bg); }}
    a {{ color: #93c5fd; text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    code {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 0.86em; background: rgba(15, 23, 42, 0.72); border: 1px solid rgba(148, 163, 184, 0.18); padding: 0.12em 0.42em; border-radius: 5px; color: #e2e8f0; }}

    .topbar {{ position: sticky; top: 0; z-index: 40; backdrop-filter: blur(14px); background: rgba(9, 13, 26, 0.82); border-bottom: 1px solid var(--border); }}
    .topbar-inner {{ max-width: 1280px; margin: 0 auto; padding: 0.7rem 1.25rem; display: flex; align-items: center; justify-content: space-between; gap: 1rem; flex-wrap: wrap; }}
    .brand {{ display: flex; align-items: center; gap: 0.65rem; font-weight: 700; color: var(--text); text-decoration: none !important; }}
    .brand-orb {{ width: 28px; height: 28px; border-radius: 50%; background: linear-gradient(135deg, #6366f1, #ec4899); display: inline-flex; align-items: center; justify-content: center; font-size: 14px; color: #fff; box-shadow: 0 0 16px rgba(99, 102, 241, 0.55); }}
    .top-actions {{ display: flex; align-items: center; gap: 0.6rem; flex-wrap: wrap; }}
    .btn {{ display: inline-flex; align-items: center; gap: 0.4rem; padding: 0.42rem 0.85rem; border-radius: 8px; font-size: 0.86rem; font-weight: 600; border: 1px solid var(--border); background: var(--bg-elev); color: var(--text); text-decoration: none !important; transition: border-color 0.15s, transform 0.15s; }}
    .btn:hover {{ border-color: var(--border-strong); transform: translateY(-1px); }}
    .btn.primary {{ background: linear-gradient(135deg, #4f46e5, #7c3aed); border-color: rgba(167, 139, 250, 0.5); color: #fff; }}

    .hero {{ max-width: 1280px; margin: 0 auto; padding: 2.6rem 1.25rem 1.5rem; }}
    .eyebrow {{ display: inline-flex; align-items: center; gap: 0.45rem; font-size: 0.75rem; font-weight: 700; letter-spacing: 0.08em; padding: 0.28rem 0.75rem; border-radius: 999px; background: rgba(30, 41, 59, 0.85); border: 1px solid rgba(99, 102, 241, 0.4); color: #cbd5e1; }}
    .eyebrow::before {{ content: ""; width: 7px; height: 7px; border-radius: 50%; background: #34d399; }}
    h1 {{ margin: 0.9rem 0 0.65rem; font-size: clamp(1.9rem, 4vw, 2.85rem); line-height: 1.15; letter-spacing: -0.02em; }}
    h1 span {{ background: linear-gradient(90deg, #60a5fa, #a78bfa, #f472b6); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
    .hero-sub {{ margin: 0; max-width: 880px; color: var(--text-muted); font-size: 1.02rem; }}

    .controls {{ margin-top: 1.5rem; display: flex; flex-direction: column; gap: 0.85rem; background: rgba(17, 24, 45, 0.78); border: 1px solid var(--border); border-radius: 14px; padding: 1rem; }}
    .search-wrap {{ position: relative; display: flex; align-items: center; }}
    .search-input {{ width: 100%; padding: 0.78rem 1rem; border-radius: 10px; border: 1px solid rgba(148, 163, 184, 0.25); background: #0b1020; color: var(--text); font-size: 0.96rem; outline: none; }}
    .search-input:focus {{ border-color: #818cf8; box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.22); }}
    .filter-row {{ display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; }}
    .chip {{ cursor: pointer; border: 1px solid var(--border); background: var(--chip-bg); color: #cbd5e1; border-radius: 999px; padding: 0.34rem 0.78rem; font-size: 0.82rem; font-weight: 600; transition: all 0.15s; }}
    .chip:hover {{ border-color: var(--border-strong); color: #fff; }}
    .chip.active {{ background: #4f46e5; border-color: #818cf8; color: #fff; }}

    .layout {{ max-width: 1280px; margin: 0 auto; padding: 0.75rem 1.25rem 3.5rem; display: grid; grid-template-columns: 260px minmax(0, 1fr); gap: 1.75rem; align-items: start; }}
    @media (max-width: 960px) {{ .layout {{ grid-template-columns: 1fr; }} .sidebar {{ position: static !important; max-height: none !important; }} }}

    .sidebar {{ position: sticky; top: 4.3rem; max-height: calc(100vh - 5.2rem); overflow-y: auto; background: rgba(17, 24, 45, 0.65); border: 1px solid var(--border); border-radius: 14px; padding: 0.9rem; }}
    .sidebar-title {{ font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--text-muted); margin: 0 0 0.55rem 0.4rem; font-weight: 700; }}
    .toc-link {{ display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; padding: 0.42rem 0.55rem; border-radius: 8px; color: #cbd5e1; font-size: 0.85rem; text-decoration: none !important; }}
    .toc-link:hover {{ background: rgba(99, 102, 241, 0.16); color: #fff; }}
    .toc-link small {{ color: var(--text-muted); font-size: 0.75rem; background: rgba(15, 23, 42, 0.7); padding: 0.08rem 0.42rem; border-radius: 999px; }}

    .cat-section {{ margin-bottom: 2.4rem; scroll-margin-top: 4.8rem; }}
    .cat-header {{ display: flex; align-items: center; gap: 0.65rem; border-bottom: 1px solid var(--border); padding-bottom: 0.55rem; margin-bottom: 0.75rem; }}
    .cat-header h2 {{ margin: 0; font-size: 1.38rem; letter-spacing: -0.01em; }}
    .cat-count {{ font-size: 0.78rem; font-weight: 700; padding: 0.14rem 0.55rem; border-radius: 999px; background: rgba(99, 102, 241, 0.2); color: #c7d2fe; }}
    .cat-intro {{ margin: 0 0 1rem; color: var(--text-muted); font-size: 0.92rem; }}
    .sub-heading {{ margin: 1.25rem 0 0.7rem; font-size: 1.02rem; color: #cbd5e1; scroll-margin-top: 4.8rem; }}

    .card-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(330px, 1fr)); gap: 0.85rem; }}
    .card {{ background: var(--bg-card); border: 1px solid var(--border); border-radius: 12px; padding: 0.95rem 1.05rem; display: flex; flex-direction: column; gap: 0.5rem; transition: border-color 0.15s, background 0.15s; }}
    .card:hover {{ border-color: var(--border-strong); background: var(--bg-card-hover); }}
    .card-top {{ display: flex; align-items: baseline; gap: 0.45rem; flex-wrap: wrap; }}
    .tier-icon {{ font-size: 0.95rem; flex-shrink: 0; }}
    .card-title {{ margin: 0; font-size: 0.98rem; font-weight: 700; flex: 1 1 auto; }}
    .card-title a {{ color: #f8fafc; }}
    .card-title a:hover {{ color: #93c5fd; }}
    .ext-link {{ font-size: 0.76rem; color: var(--accent-cyan); font-weight: 600; }}
    .tag-pill {{ font-size: 0.72rem; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; padding: 0.14rem 0.48rem; border-radius: 6px; background: rgba(30, 41, 59, 0.9); border: 1px solid rgba(148, 163, 184, 0.2); color: #a5b4fc; }}
    .tag-pill.mkt {{ color: #6ee7b7; border-color: rgba(52, 211, 153, 0.3); }}
    .card-desc {{ margin: 0; font-size: 0.88rem; color: #cbd5e1; flex: 1 1 auto; }}
    .catalog-bar {{ margin-top: 0.25rem; display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; flex-wrap: wrap; padding-top: 0.45rem; border-top: 1px dashed rgba(148, 163, 184, 0.16); }}
    .catalog-id {{ font-size: 0.76rem; color: #93c5fd; word-break: break-all; }}
    .extra-ids {{ font-size: 0.74rem; color: var(--text-muted); }}
    .copy-btn {{ cursor: pointer; border: 1px solid rgba(99, 102, 241, 0.4); background: rgba(79, 70, 229, 0.18); color: #e0e7ff; border-radius: 6px; padding: 0.18rem 0.52rem; font-size: 0.74rem; font-weight: 600; }}
    .copy-btn:hover {{ background: rgba(79, 70, 229, 0.38); }}

    .empty-state {{ display: none; padding: 2.2rem; text-align: center; background: var(--bg-elev); border: 1px dashed var(--border); border-radius: 12px; color: var(--text-muted); }}

    .faq-section {{ max-width: 1280px; margin: 0 auto 3rem; padding: 0 1.25rem; }}
    .faq-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 1rem; margin-top: 0.85rem; }}
    .faq-card {{ background: rgba(17, 24, 45, 0.72); border: 1px solid var(--border); border-radius: 12px; padding: 1.1rem 1.25rem; }}
    .faq-card h3 {{ margin: 0 0 0.45rem; font-size: 1rem; color: #f1f5f9; }}
    .faq-card p {{ margin: 0; font-size: 0.9rem; color: var(--text-muted); }}

    footer {{ border-top: 1px solid var(--border); padding: 1.8rem 1.25rem; text-align: center; color: var(--text-muted); font-size: 0.85rem; }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <a class="brand" href="{html.escape(page_url, quote=True)}">
        <span class="brand-orb">▲</span>
        <span>Awesome Antigravity Plugins</span>
      </a>
      <nav class="top-actions" aria-label="Primary">
        <a class="btn" href="{html.escape(switch_href, quote=True)}">🌐 {html.escape(switch_label)}</a>
        <a class="btn" href="{REPO_URL}/issues/new?template=submit-plugin.yml" target="_blank" rel="noopener">＋ {html.escape(submit_cta)}</a>
        <a class="btn primary" href="{REPO_URL}" target="_blank" rel="noopener">★ {html.escape(star_cta)}</a>
      </nav>
    </div>
  </header>

  <section class="hero">
    <span class="eyebrow">{html.escape(eyebrow)}</span>
    <h1>{h1_html}</h1>
    <p class="hero-sub">{subtitle}</p>

    <div class="controls" role="search">
      <div class="search-wrap">
        <input id="search-input" class="search-input" type="search" placeholder="{html.escape(search_placeholder, quote=True)}" autocomplete="off" aria-label="{html.escape(search_placeholder, quote=True)}" />
      </div>
      <div class="filter-row" id="tier-filters">
        {"".join(filter_btns)}
      </div>
    </div>
  </section>

  <div class="layout">
    <aside class="sidebar" aria-label="{html.escape(toc_heading, quote=True)}">
      <p class="sidebar-title">{html.escape(toc_heading)}</p>
      {"".join(toc_links)}
    </aside>

    <main id="directory-main">
      <div id="empty-state" class="empty-state">{html.escape(empty_msg)}</div>
      {"".join(section_blocks)}
    </main>
  </div>

  <section class="faq-section" aria-labelledby="faq-heading">
    <h2 id="faq-heading">{html.escape(install_title)}</h2>
    <div class="faq-grid">
      {faq_html}
    </div>
  </section>

  <footer>
    <p>
      Curated under <a href="{REPO_URL}/blob/main/LICENSE" target="_blank" rel="noopener">CC0-1.0</a> ·
      Source repository: <a href="{REPO_URL}" target="_blank" rel="noopener">github.com/biTQ-m/awesome-antigravity-plugins</a> ·
      Updated {html.escape(iso_date[:10])}
    </p>
  </footer>

  <script>
    (() => {{
      const input = document.getElementById('search-input');
      const chips = Array.from(document.querySelectorAll('#tier-filters .chip'));
      const cards = Array.from(document.querySelectorAll('.card'));
      const groups = Array.from(document.querySelectorAll('.group-block'));
      const sections = Array.from(document.querySelectorAll('.cat-section'));
      const empty = document.getElementById('empty-state');
      let activeTier = 'all';

      function applyFilter() {{
        const q = (input.value || '').trim().toLowerCase();
        const terms = q ? q.split(/\\s+/) : [];
        let visibleTotal = 0;

        for (const card of cards) {{
          const tierOk = activeTier === 'all' || card.dataset.tier === activeTier;
          const hay = card.dataset.search || '';
          const searchOk = terms.every(t => hay.includes(t));
          const show = tierOk && searchOk;
          card.style.display = show ? '' : 'none';
          if (show) visibleTotal++;
        }}

        for (const g of groups) {{
          const anyVisible = Array.from(g.querySelectorAll('.card')).some(c => c.style.display !== 'none');
          g.style.display = anyVisible ? '' : 'none';
        }}

        for (const s of sections) {{
          const anyVisible = Array.from(s.querySelectorAll('.card')).some(c => c.style.display !== 'none');
          s.style.display = anyVisible ? '' : 'none';
        }}

        empty.style.display = visibleTotal === 0 ? 'block' : 'none';
      }}

      const params = new URLSearchParams(window.location.search);
      if (params.get('q')) {{
        input.value = params.get('q');
        applyFilter();
      }}

      input.addEventListener('input', () => {{
        applyFilter();
        const url = new URL(window.location.href);
        if (input.value.trim()) url.searchParams.set('q', input.value.trim());
        else url.searchParams.delete('q');
        window.history.replaceState(null, '', url);
      }});

      window.addEventListener('keydown', (e) => {{
        if (e.key === '/' && document.activeElement !== input) {{
          e.preventDefault();
          input.focus();
        }}
      }});

      for (const chip of chips) {{
        chip.addEventListener('click', () => {{
          chips.forEach(c => c.classList.remove('active'));
          chip.classList.add('active');
          activeTier = chip.dataset.tier || 'all';
          applyFilter();
        }});
      }}

      document.addEventListener('click', (e) => {{
        const btn = e.target.closest('.copy-btn');
        if (!btn) return;
        const text = btn.dataset.copy || '';
        navigator.clipboard?.writeText(text).then(() => {{
          const prev = btn.textContent;
          btn.textContent = {json.dumps(copied_label)};
          setTimeout(() => {{ btn.textContent = prev; }}, 1400);
        }});
      }});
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
    <linearGradient id="g" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#6366f1"/>
      <stop offset="100%" stop-color="#ec4899"/>
    </linearGradient>
  </defs>
  <rect width="64" height="64" rx="16" fill="#0b1020"/>
  <circle cx="32" cy="32" r="22" fill="url(#g)"/>
  <path d="M21 37 L32 19 L43 37 M25 43 L39 43" fill="none" stroke="#ffffff" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>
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
