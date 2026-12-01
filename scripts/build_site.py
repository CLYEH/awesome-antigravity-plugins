#!/usr/bin/env python3
"""Google Stitch (#14 Retro Tactile Desktop OS) bilingual SEO static site generator.

Built from the cloud-synthesized Google Stitch `#14 Retro Tactile Desktop OS` design system:
  - Warm sage-putty dotted desktop wallpaper (--color-desktop-bg: #E6EAE5) with live 4-wallpaper OS switcher
    (Sage Putty, Warm Sand, Poolsuite Sky, and Colorful Plum Dusk — never pitch-black)
  - Fixed 40px workstation OS Menu Bar with live clock, EN/中文 switcher, and zero dead links
  - Left Desktop Shortcut Icons (All_Plugins, UI_Sidecars, MCP_Apps, HUD_Island, Marketplace, Terminal, Submit)
    with full responsive parity on mobile/tablet
  - Crisp warm-cream OS Windows (--color-surface: #FFFEF9) featuring classic 3-dot traffic-light titlebars
    (with working Minimize/Shade and Maximize/Wide-Mode micro-interactions!)
  - Four-color Retro-Pop palette: Workstation Teal (#00685F), Mustard Ochre (#805600 / #FEB63C),
    Crimson Berry (#BA0035), and Royal Cobalt (#1D4ED8)
  - Recessed monospace `git clone` / Catalog ID copy boxes and tactile 3D beveled buttons on all 197 plugin cards
  - Full Google SEO pre-rendering: all curated items in static HTML, JSON-LD (@graph), hreflang,
    sitemap.xml, robots.txt, llms.txt, and Google Search Console verification tag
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
DEFAULT_GSC_TOKEN = "plIzP1qcdC9gByMA6XJn_3CTPv7tRUS89Ame7vbInFQ"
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
    "Security & Trust Tiers",
    "安全机制与权限分级",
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
        "icon_name": "verified",
        "en": "Verified",
        "en_chip": "Official Verified",
        "en_full": "First-party Google & verified Marketplace partner extension",
        "zh": "官方认证",
        "zh_chip": "官方与伙伴认证",
        "zh_full": "Google 官方及内置市场认证合作伙伴扩展",
        "badge_cls": "bg-primary-tint text-primary-ink border-primary/30",
        "chip_cls": "bg-primary-tint text-primary-ink border-primary/35 hover:brightness-95",
        "icon_cls": "text-primary",
    },
    "🟢": {
        "key": "standard",
        "icon_name": "shield",
        "en": "Sandboxed",
        "en_chip": "Sandboxed Core",
        "en_full": "Source-auditable bundle using official sandboxed Antigravity surfaces",
        "zh": "标准沙箱",
        "zh_chip": "标准沙箱插件",
        "zh_full": "源码可审计且完全基于官方标准沙箱扩展接口构建",
        "badge_cls": "bg-royal-tint text-royal-ink border-royal/30",
        "chip_cls": "bg-royal-tint text-royal-ink border-royal/35 hover:brightness-95",
        "icon_cls": "text-royal",
    },
    "🔵": {
        "key": "extended",
        "icon_name": "bolt",
        "en": "Extended",
        "en_chip": "Extended Bridge",
        "en_full": "Runtime CDP UI enhancement, OS-level GUI, or cross-agent bridge",
        "zh": "扩展桥接",
        "zh_chip": "扩展桥接工具",
        "zh_full": "涉及跨进程桥接、系统级 GUI 控制或运行时 CDP 增强",
        "badge_cls": "bg-secondary-tint text-secondary-ink border-secondary/35",
        "chip_cls": "bg-secondary-tint text-secondary-ink border-secondary/40 hover:brightness-95",
        "icon_cls": "text-secondary",
    },
    "🟡": {
        "key": "patcher",
        "icon_name": "build",
        "en": "Patcher",
        "en_chip": "Client Patcher",
        "en_full": "Modifies local client bundle files or ships precompiled binaries",
        "zh": "客户端补丁",
        "zh_chip": "客户端补丁",
        "zh_full": "涉及本地客户端包体修改或含预编译二进制（升级前建议备份）",
        "badge_cls": "bg-tertiary-tint text-tertiary-ink border-tertiary/30",
        "chip_cls": "bg-tertiary-tint text-tertiary-ink border-tertiary/35 hover:brightness-95",
        "icon_cls": "text-tertiary",
    },
    "🔴": {
        "key": "alert",
        "icon_name": "warning",
        "en": "Audit",
        "en_chip": "Audit Alert",
        "en_full": "Repository temporarily unreachable or pending security review",
        "zh": "待巡检",
        "zh_chip": "待安全复核",
        "zh_full": "仓库暂时不可达或正在等待每日安全扫描复核",
        "badge_cls": "bg-tertiary-tint text-tertiary-ink border-tertiary/40",
        "chip_cls": "bg-tertiary-tint text-tertiary-ink border-tertiary/40",
        "icon_cls": "text-tertiary",
    },
}

CATEGORY_THEMES = [
    {"icon": "view_sidebar", "folder_cls": "bg-primary text-white", "icon_cls": "text-primary"},
    {"icon": "vital_signs", "folder_cls": "bg-secondary text-white", "icon_cls": "text-secondary"},
    {"icon": "bolt", "folder_cls": "bg-tertiary text-white", "icon_cls": "text-tertiary"},
    {"icon": "public", "folder_cls": "bg-royal text-white", "icon_cls": "text-royal"},
    {"icon": "hub", "folder_cls": "bg-primary-hover text-white", "icon_cls": "text-primary-hover"},
    {"icon": "verified", "folder_cls": "bg-primary text-white", "icon_cls": "text-primary"},
    {"icon": "deployed_code", "folder_cls": "bg-secondary text-white", "icon_cls": "text-secondary"},
    {"icon": "layers", "folder_cls": "bg-royal text-white", "icon_cls": "text-royal"},
    {"icon": "palette", "folder_cls": "bg-tertiary text-white", "icon_cls": "text-tertiary"},
    {"icon": "radar", "folder_cls": "bg-primary-hover text-white", "icon_cls": "text-primary-hover"},
]

RETRO_ICON_TILES = [
    ("bg-primary text-white", "widgets"),
    ("bg-secondary text-white", "bolt"),
    ("bg-tertiary text-white", "grid_goldenratio"),
    ("bg-royal text-white", "terminal"),
    ("bg-primary-hover text-white", "monitoring"),
    ("bg-accent-amber text-secondary-ink", "auto_awesome"),
    ("bg-ink text-surface", "hub"),
    ("bg-tertiary text-white", "extension"),
]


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
    """Safely escape HTML while rendering inline `code`, **bold**, and [links](https://...)."""
    tokens: list[str] = []

    def save_token(rendered: str) -> str:
        idx = len(tokens)
        tokens.append(rendered)
        return f"\x00TOK{idx}\x00"

    def repl_code(m: re.Match[str]) -> str:
        return save_token(
            '<code class="font-mono text-[11px] px-1.5 py-0.5 rounded bg-surface border border-border-os text-primary font-medium">'
            f"{html.escape(m.group(1))}</code>"
        )

    def repl_link(m: re.Match[str]) -> str:
        label = html.escape(m.group(1))
        url = html.escape(m.group(2), quote=True)
        return save_token(
            f'<a class="text-primary font-semibold underline decoration-primary/40 hover:decoration-primary" href="{url}" target="_blank" rel="noopener">{label}</a>'
        )

    def repl_bold(m: re.Match[str]) -> str:
        return save_token(f'<strong class="font-semibold text-ink">{html.escape(m.group(1))}</strong>')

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
    cleaned = INLINE_BOLD_RE.sub(r"\1", cleaned)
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


def split_micro_tags(tag_str: str) -> list[str]:
    if not tag_str:
        return []
    parts: list[str] = []
    for chunk in re.split(r"\s*[·+]\s*", tag_str):
        cleaned = chunk.strip()
        if cleaned:
            parts.append(cleaned)
    return parts[:4]


def tag_pill_classes(tag: str) -> str:
    low = tag.lower()
    if any(k in low for k in ("sidecar", "aux pane", "sidebar", "desktop ui", "ui", "workbench")):
        return "bg-primary-tint border-primary/30 text-primary-ink"
    if any(k in low for k in ("mcp", "acp", "bridge", "server", "harness", "↔")):
        return "bg-royal-tint border-royal/30 text-royal-ink"
    if any(k in low for k in ("hud", "statusline", "hook", "cli", "tui", "tray", "tracker")):
        return "bg-secondary-tint border-secondary/35 text-secondary-ink"
    if any(k in low for k in ("zh-", "pt-", "rtl", "theme", "companion", "pet", "partner")):
        return "bg-tertiary-tint border-tertiary/30 text-tertiary-ink"
    return "bg-surface border-border-os text-ink-muted"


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

            micro = ["Google Official" if is_official_ns else "Official Partner", "Marketplace"]
            if extra_clean:
                micro.append(strip_md(extra_clean))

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
                "micro_tags": micro[:3],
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
            {
                "@type": "Question",
                "name": "Awesome Antigravity Plugins 如何保障收录插件的安全性？",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "本目录实施五级权限边界标注（官方认证、标准沙箱、扩展桥接、客户端补丁、巡检告警），每小时对新提交 PR 执行 S000–S005 自动预审，并每天对全部入库仓库执行 A001–A008 增量代码静态安全扫描（覆盖 hooks.json、mcp_config.json、install.sh、rules 与 SKILL.md）。",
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
            {
                "@type": "Question",
                "name": "How are plugins in Awesome Antigravity Plugins security-audited?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "Every entry is labeled with a 5-tier permission scope (Official Verified, Standard Sandboxed, Extended Bridge, Client Patcher, or Audit Alert), triaged hourly on Pull Requests (S000-S005), and scanned daily (A001-A008) across hooks.json, mcp_config.json, install scripts, rules, and SKILL.md for RCE, obfuscation, credential reads, and prompt injection.",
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


def render_titlebar(
    *,
    win_id: str,
    icon_name: str,
    icon_cls: str,
    title_text: str,
    status_badge: str = "",
) -> str:
    badge_html = (
        f'<span class="hidden sm:inline-flex items-center gap-1.5 px-2.5 py-0.5 bg-surface rounded border border-border-os text-[11px] font-mono font-medium text-ink-muted shadow-2xs">'
        f'<span class="w-1.5 h-1.5 rounded-full bg-[#35C664]"></span>{html.escape(status_badge)}</span>'
        if status_badge
        else ""
    )
    return (
        f'<div class="os-titlebar h-11 bg-surface-high px-4 flex items-center justify-between border-b border-border-os select-none">'
        f'<div class="flex items-center gap-2.5 min-w-0">'
        f'<div class="flex items-center gap-2 shrink-0">'
        f'<span class="w-3.5 h-3.5 rounded-full bg-[#E15B64] border border-black/15 inline-flex items-center justify-center text-[9px] font-bold text-transparent hover:text-[#40000C] transition-colors" title="OS Window">×</span>'
        f'<button type="button" class="win-shade-btn w-3.5 h-3.5 rounded-full bg-[#F7CB46] border border-black/15 inline-flex items-center justify-center text-[9px] font-bold text-transparent hover:text-[#281800] cursor-pointer transition-colors" data-win="{win_id}" aria-label="Shade or unshade window" title="Shade / Collapse Window">–</button>'
        f'<button type="button" class="win-wide-btn w-3.5 h-3.5 rounded-full bg-[#35C664] border border-black/15 inline-flex items-center justify-center text-[9px] font-bold text-transparent hover:text-[#00201D] cursor-pointer transition-colors" aria-label="Toggle wide workstation mode" title="Toggle Full-Width Workstation">+</button>'
        f"</div>"
        f'<div class="h-4 w-px bg-border-os mx-0.5 shrink-0"></div>'
        f'<span class="material-symbols-outlined {icon_cls} text-[18px] shrink-0" style="font-variation-settings: \'FILL\' 1;">{icon_name}</span>'
        f'<span class="font-headline font-semibold text-sm text-ink truncate">{html.escape(title_text)}</span>'
        f"</div>"
        f'<div class="flex items-center gap-3 shrink-0">'
        f'<div class="hidden lg:block w-20 h-2.5 os-pinstripes opacity-45"></div>'
        f"{badge_html}"
        f'<button type="button" class="win-shade-btn text-ink-muted hover:text-ink transition-colors cursor-pointer flex items-center" data-win="{win_id}" aria-label="Minimize window" title="Shade / Expand">'
        f'<span class="material-symbols-outlined text-[17px]">minimize</span>'
        f"</button>"
        f'<button type="button" class="win-wide-btn text-ink-muted hover:text-ink transition-colors cursor-pointer hidden sm:flex items-center" aria-label="Zoom window" title="Toggle Wide Mode">'
        f'<span class="material-symbols-outlined text-[16px]">crop_square</span>'
        f"</button>"
        f"</div>"
        f"</div>"
    )


def render_app_icon(item: dict, seq: int) -> str:
    tile_cls, mat_icon = RETRO_ICON_TILES[seq % len(RETRO_ICON_TILES)]
    owner = item["owner"]
    fallback_div = (
        f'<div class="w-11 h-11 rounded-lg {tile_cls} border border-black/15 flex items-center justify-center shadow-sm shrink-0"'
        f'{" style=\"display:none\"" if owner else ""}>'
        f'<span class="material-symbols-outlined text-[22px]" style="font-variation-settings: \'FILL\' 1;">{mat_icon}</span>'
        f"</div>"
    )
    if owner:
        avatar_url = f"https://github.com/{html.escape(owner, quote=True)}.png?size=88"
        return (
            f'<div class="w-11 h-11 rounded-lg overflow-hidden border border-border-os bg-surface shadow-2xs shrink-0 flex items-center justify-center">'
            f'<img src="{avatar_url}" alt="" width="44" height="44" loading="lazy" decoding="async" class="w-full h-full object-cover" '
            f'onerror="this.parentElement.style.display=\'none\';this.parentElement.nextElementSibling.style.display=\'flex\'" />'
            f"</div>{fallback_div}"
        )
    return fallback_div


def render_spotlight_window(items: list[dict], is_zh: bool) -> str:
    targets = [
        "https://github.com/bitq-m/agy-floating-hud",
        "https://github.com/bitq-m/agy-pin-projects",
        "https://github.com/bitq-m/agy-postman",
    ]
    by_url = {i["url"].lower(): i for i in items}
    picked = [by_url[u] for u in targets if u in by_url]
    if len(picked) < 3:
        picked = items[:3]

    styles = [
        ("bg-primary text-white", "dock_to_bottom", "text-primary"),
        ("bg-secondary text-white", "splitscreen_left", "text-secondary"),
        ("bg-tertiary text-white", "api", "text-tertiary"),
    ]

    win_title = (
        "Featured_Workbenches.app — 原生桌面增强与灵动岛精选"
        if is_zh
        else "Featured_Workbenches.app — Native Desktop & Dynamic Island Picks"
    )
    badge_txt = "3 Native Apps" if not is_zh else "3 款原生工作台"
    open_lbl = "打开仓库" if is_zh else "Install / Repo"

    cards: list[str] = []
    for idx, it in enumerate(picked):
        tile_cls, mat_ic, sub_cls = styles[idx % 3]
        tmeta = TIER_META[it["icon"]]
        tlabel = tmeta["zh"] if is_zh else tmeta["en"]
        clone_cmd = f"git clone {it['url']}.git"
        short_cmd = f"git clone {it['repo_name'] or it['subtitle']}"

        cards.append(
            f'<div class="bg-surface-low rounded-xl p-4 border border-border-os hover:border-primary os-card flex flex-col justify-between group">'
            f'<div class="flex flex-col gap-3">'
            f'<div class="flex items-start justify-between gap-2">'
            f'<div class="flex items-center gap-3 min-w-0">'
            f'<div class="w-12 h-12 rounded-lg {tile_cls} border border-black/15 flex items-center justify-center shadow-sm shrink-0">'
            f'<span class="material-symbols-outlined text-[24px]" style="font-variation-settings: \'FILL\' 1;">{mat_ic}</span>'
            f"</div>"
            f'<div class="min-w-0">'
            f'<h3 class="font-headline font-bold text-base text-ink group-hover:text-primary transition-colors truncate">'
            f'<a href="{html.escape(it["url"], quote=True)}" target="_blank" rel="noopener">{html.escape(it["name"])}</a>'
            f"</h3>"
            f'<span class="text-[11px] font-mono font-semibold {sub_cls} block truncate">{html.escape(it["subtitle"])}</span>'
            f"</div></div>"
            f'<span class="px-2 py-0.5 rounded border text-[10px] font-semibold {tmeta["badge_cls"]} shrink-0">{html.escape(tlabel)}</span>'
            f"</div>"
            f'<p class="text-xs text-ink-muted leading-relaxed">{it["desc_html"]}</p>'
            f'<div class="bg-surface rounded-lg px-2.5 py-2 flex items-center justify-between text-xs font-mono text-ink border border-border-os os-recessed">'
            f'<span class="truncate pr-2">{html.escape(short_cmd)}</span>'
            f'<button type="button" class="copy-trigger text-primary hover:bg-surface-high p-1 rounded transition-colors cursor-pointer shrink-0 flex items-center" data-copy="{html.escape(clone_cmd, quote=True)}" title="Copy clone command">'
            f'<span class="material-symbols-outlined text-[15px]">content_copy</span>'
            f"</button>"
            f"</div>"
            f"</div>"
            f'<div class="mt-3.5 pt-3 border-t border-border-os/70 flex items-center justify-between gap-2">'
            f'<div class="flex items-center gap-1 text-accent-amber">'
            f'<span class="material-symbols-outlined text-[15px]" style="font-variation-settings: \'FILL\' 1;">star</span>'
            f'<span class="material-symbols-outlined text-[15px]" style="font-variation-settings: \'FILL\' 1;">star</span>'
            f'<span class="material-symbols-outlined text-[15px]" style="font-variation-settings: \'FILL\' 1;">star</span>'
            f'<span class="material-symbols-outlined text-[15px]" style="font-variation-settings: \'FILL\' 1;">star</span>'
            f'<span class="material-symbols-outlined text-[15px]" style="font-variation-settings: \'FILL\' 1;">star</span>'
            f'<span class="text-[11px] font-mono text-ink-muted ml-1">Antigravity 2.0</span>'
            f"</div>"
            f'<a href="{html.escape(it["url"], quote=True)}" target="_blank" rel="noopener" class="os-bevel-btn px-3 py-1.5 bg-primary hover:bg-primary-hover text-white rounded-lg text-xs font-semibold inline-flex items-center gap-1">'
            f'<span class="material-symbols-outlined text-[14px]">download</span>{html.escape(open_lbl)}'
            f"</a>"
            f"</div>"
            f"</div>"
        )

    titlebar = render_titlebar(
        win_id="win-spotlight",
        icon_name="stars",
        icon_cls="text-secondary",
        title_text=win_title,
        status_badge=badge_txt,
    )
    return (
        f'<section id="spotlight-window" class="os-window bg-surface rounded-xl border border-border-os overflow-hidden scroll-mt-14">'
        f"{titlebar}"
        f'<div id="win-spotlight" class="p-5 sm:p-6 bg-surface">'
        f'<div class="grid grid-cols-1 md:grid-cols-3 gap-5">{"".join(cards)}</div>'
        f"</div>"
        f"</section>"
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

    surf_counts = Counter()
    for it in items:
        for s in it["surfaces"]:
            surf_counts[s] += 1

    mkt_cat_slug = next(
        (c["slug"] for c in categories if "marketplace" in c["slug"] or "应用市场" in c["title"]),
        categories[0]["slug"],
    )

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
        menu_explore = "浏览目录"
        menu_security = "安全机制"
        menu_featured = "精选套件"
        menu_mkt = "官方市场"
        menu_term = "终端安装"
        menu_submit = "提交插件"
        wp_label = "壁纸:"
        hero_win_title = f"Awesome Antigravity Plugins — 插件注册表 OS v2026.11（已挂载 {total} 款）"
        hero_win_badge = "已连接注册表 · 每日安全巡检"
        hero_eyebrow = "GOOGLE ANTIGRAVITY 2.0 桌面与 CLI 插件生态 · 五级安全认证"
        hero_h1 = (
            f'Google Antigravity 开源插件与 <span class="text-primary underline decoration-accent-amber decoration-4 underline-offset-4">官方扩展总目录</span>'
        )
        hero_sub = (
            f'面向 <strong class="font-semibold text-ink">Antigravity 2.0 Desktop / IDE</strong> 与 '
            '<code class="font-mono text-xs px-1.5 py-0.5 rounded bg-surface-low border border-border-os text-primary font-semibold">plugin.json</code> '
            f'生态的双语检索工作站——一站式发现 {total} 款 UI Sidecar、MCP App、灵动岛 HUD、CLI 状态栏与智能体技能，全量标注 <strong class="font-semibold text-primary">五级权限边界</strong> 并执行 <strong class="font-semibold text-ink">每小时 PR 预审与每日代码安全巡检</strong>。'
        )
        sec_doc_url = f"{REPO_URL}/blob/main/SECURITY.md#安全策略与权限分级规范简体中文"
        sec_banner_title = "安全优先收录防线 · 每小时 PR 预审 (S000–S005) + 每日增量安全扫描 (A001–A008)"
        sec_banner_desc = (
            "每款插件均明确标注信任与权限边界，系统每日自动核验仓库可达性、开源协议并静态扫描 hooks.json / mcp_config.json / install.sh / rules / SKILL.md，"
            "零容忍远程管道执行、混淆载荷、凭据窃取与提示词注入（点击任一等级卡片可直接筛选）："
        )
        sec_banner_btn = "安全规范 (SECURITY.md)"
        search_ph = f"搜索 {total} 款 Antigravity 插件、Sidecar、作者或 Catalog ID（按 ⌘K 聚焦）…"
        surface_pills = [
            ("all", "grid_view", f"全部扩展 ({total})"),
            ("sidecar", "view_sidebar", f"UI Sidecar ({surf_counts['sidecar']})"),
            ("mcp", "bolt", f"MCP 应用 ({surf_counts['mcp']})"),
            ("hud", "vital_signs", f"灵动岛 HUD ({surf_counts['hud']})"),
            ("skills", "auto_awesome", f"Skills 技能 ({surf_counts['skills']})"),
            ("marketplace", "verified", f"官方市场 ({mkt_count})"),
            ("themes", "palette", f"主题与汉化 ({surf_counts['themes']})"),
        ]
        trust_label = "安全边界:"
        trust_all = "全部等级"
        stat_cards = [
            ("实时索引总量", str(total), "每小时 PR 校验 · 双语同步", "extension", "bg-primary text-white"),
            ("社区开源仓库", str(comm_count), "MIT / Apache-2.0 开放源码", "code", "bg-secondary text-white"),
            ("官方与伙伴市场", str(mkt_count), "支持 Catalog ID 一键安装", "verified_user", "bg-tertiary text-white"),
            ("生态技术分类", str(cat_total), "覆盖桌面 HUD 到多智能体编排", "folder_open", "bg-royal text-white"),
        ]
        finder_win_title = f"Finder.app — /Applications/Antigravity_Plugins（共 {cat_total} 个分类目录）"
        rail_heading = "分类文件夹 (Folders)"
        showing_tpl = "当前窗口显示 {n} 款扩展"
        cta_box_title = "发布你的插件"
        cta_box_desc = "开发了 Sidecar、MCP App、HUD 或技能包？提交 Issue 或 PR 即可纳入每日巡检索引。"
        cta_box_btn = "提交收录申请"
        empty_title = "当前窗口未找到匹配插件"
        empty_desc = "请尝试更换搜索词，或点击下方按钮重置分类与安全边界筛选。"
        reset_lbl = "重置全部筛选"
        copy_done = "已复制!"
        install_lbl = "打开仓库"
        mkt_install_lbl = "官方扩展"
        source_lbl = "源码仓库"
        qs_win_title = "Quickstart_Terminal.app — 30 秒安装与命令行热加载指南"
        qs_a_title = "Package_Manager · 内置应用市场一键安装"
        qs_a_desc = "在 Antigravity 2.0 桌面端打开 Customizations → Plugins，直接粘贴任意官方扩展的 Catalog ID："
        qs_b_title = "Terminal.app · 终端克隆与 CLI 实时启停"
        qs_b_desc = "克隆开源社区插件至 ~/.gemini/config/plugins/，无需重启客户端即可实时挂载："
        submit_spot_eyebrow = "COMMUNITY SPOTLIGHT · 社区共建"
        submit_spot_title = "打造并分享你的专属 Antigravity 插件"
        submit_spot_desc = "有契合极客工作站理念的自定义 UI 面板、MCP 服务或智能体技能？粘贴你的 GitHub 仓库地址，立即提交至全球精选目录。"
        submit_spot_btn = "提交插件收录"
        footer_tagline = "面向 Google Antigravity（agy CLI 与 Antigravity 2.0 Desktop/IDE）的双语开源插件、UI Sidecar、MCP App 与智能体技能精选索引。"
        shortcuts = [
            ("all", "#finder-window", "folder_open", "bg-primary text-white", "全部插件"),
            ("sidecar", "#finder-window", "splitscreen_right", "bg-secondary text-white", "Sidecar"),
            ("mcp", "#finder-window", "bolt", "bg-tertiary text-white", "MCP_应用"),
            ("hud", "#finder-window", "dock_to_bottom", "bg-royal text-white", "灵动岛_HUD"),
            ("jump", f"#{mkt_cat_slug}", "storefront", "bg-primary-hover text-white", "官方市场"),
            ("jump", "#quickstart-window", "terminal", "bg-ink text-surface", "CLI_终端"),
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
        menu_explore = "Explore"
        menu_security = "Security"
        menu_featured = "Featured"
        menu_mkt = "Marketplace"
        menu_term = "Terminal"
        menu_submit = "Submit"
        wp_label = "Desk:"
        hero_win_title = f"Awesome Antigravity Plugins — Directory OS v2026.11 ({total} Mounted)"
        hero_win_badge = "Connected to Registry · Daily Audit OK"
        hero_eyebrow = "GOOGLE ANTIGRAVITY 2.0 DESKTOP & AGY CLI · 5-TIER SECURITY AUDITED"
        hero_h1 = (
            f'Supercharge Google Antigravity with <span class="text-primary underline decoration-accent-amber decoration-4 underline-offset-4">{total} Curated Plugins</span>'
        )
        hero_sub = (
            'The security-audited workstation directory of <code class="font-mono text-xs px-1.5 py-0.5 rounded bg-surface-low border border-border-os text-primary font-semibold">plugin.json</code> '
            "bundles, Auxiliary Pane UI sidecars, interactive MCP apps, macOS Dynamic Island HUDs, CLI statuslines, and Agent skills—every entry labeled with a "
            '<strong class="font-semibold text-primary">5-tier permission boundary</strong> and continuously checked by <strong class="font-semibold text-ink">hourly PR triage &amp; daily commit-diff scans</strong>.'
        )
        sec_doc_url = f"{REPO_URL}/blob/main/SECURITY.md"
        sec_banner_title = "Security-First Curation · Hourly PR Triage (S000–S005) + Daily Commit-Diff Audit (A001–A008)"
        sec_banner_desc = (
            "Every plugin carries a transparent 5-tier permission scope and undergoes daily reachability, license, and static scans across hooks.json, mcp_config.json, install.sh, rules, and SKILL.md—"
            "zero tolerance for pipe-to-shell RCE, obfuscated payloads, credential reads, or prompt injection (click any tier to filter):"
        )
        sec_banner_btn = "Security Policy"
        search_ph = f"Search {total} antigravity plugins, sidecars, authors, or Catalog IDs (Press ⌘K)..."
        surface_pills = [
            ("all", "grid_view", f"All Plugins ({total})"),
            ("sidecar", "view_sidebar", f"UI Sidecars ({surf_counts['sidecar']})"),
            ("mcp", "bolt", f"MCP Apps ({surf_counts['mcp']})"),
            ("hud", "vital_signs", f"HUDs & Island ({surf_counts['hud']})"),
            ("skills", "auto_awesome", f"Skills & Swarm ({surf_counts['skills']})"),
            ("marketplace", "verified", f"Marketplace ({mkt_count})"),
            ("themes", "palette", f"Themes & i18n ({surf_counts['themes']})"),
        ]
        trust_label = "TRUST TIER:"
        trust_all = "All Tiers"
        stat_cards = [
            ("Total Plugins", str(total), "Hourly PR check & daily scan", "extension", "bg-primary text-white"),
            ("Open-Source", str(comm_count), "Permissive community repos", "code", "bg-secondary text-white"),
            ("Marketplace", str(mkt_count), "Official & partner Catalog IDs", "verified_user", "bg-tertiary text-white"),
            ("Categories", str(cat_total), "HUDs, Sidecars to Agent Swarms", "folder_open", "bg-royal text-white"),
        ]
        finder_win_title = f"Finder.app — /Applications/Antigravity_Plugins ({cat_total} Folders)"
        rail_heading = "Category Folders"
        showing_tpl = "Showing {n} plugins in window"
        cta_box_title = "Submit Your Plugin"
        cta_box_desc = "Built a Sidecar, MCP App, HUD, or Skill suite? Open a PR or issue to join the daily-verified index."
        cta_box_btn = "Publish Plugin"
        empty_title = "No matching plugins in this window"
        empty_desc = "Try broadening your search query or reset the active surface and trust tier filters."
        reset_lbl = "Reset All Filters"
        copy_done = "Copied!"
        install_lbl = "Open Repo"
        mkt_install_lbl = "Marketplace"
        source_lbl = "Source"
        qs_win_title = "Quickstart_Terminal.app — 30-Second Install & Manifest Guide"
        qs_a_title = "Package_Manager · 1-Click Antigravity Marketplace"
        qs_a_desc = "Open Antigravity 2.0 Desktop → Customizations → Plugins, and search or paste any official Catalog ID:"
        qs_b_title = "Terminal.app · Git Clone & Live agy CLI Enable"
        qs_b_desc = "Clone community plugins into ~/.gemini/config/plugins/ and enable live without restarting the IDE:"
        submit_spot_eyebrow = "COMMUNITY SPOTLIGHT"
        submit_spot_title = "Build your own Antigravity Plugin"
        submit_spot_desc = "Have a custom UI sidecar, MCP server, or HUD widget that fits the workstation philosophy? Paste your repository URL and publish it to the global directory."
        submit_spot_btn = "Submit Plugin"
        footer_tagline = "Community-curated bilingual directory of Google Antigravity plugins, Auxiliary Pane UI sidecars, MCP apps, HUDs, statuslines, and Marketplace extensions."
        shortcuts = [
            ("all", "#finder-window", "folder_open", "bg-primary text-white", "My_Plugins"),
            ("sidecar", "#finder-window", "splitscreen_right", "bg-secondary text-white", "UI_Sidecars"),
            ("mcp", "#finder-window", "bolt", "bg-tertiary text-white", "MCP_Apps"),
            ("hud", "#finder-window", "dock_to_bottom", "bg-royal text-white", "HUD_Island"),
            ("jump", f"#{mkt_cat_slug}", "storefront", "bg-primary-hover text-white", "Registry"),
            ("jump", "#quickstart-window", "terminal", "bg-ink text-surface", "CLI_Tools"),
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

    # Desktop Shortcuts (Left Desktop Icons + Mobile Strip)
    desktop_icons_html: list[str] = []
    for skey, shref, sic, scls, slbl in shortcuts:
        surf_attr = f' data-shortcut-surface="{skey}"' if skey != "jump" else ""
        desktop_icons_html.append(
            f'<a href="{html.escape(shref, quote=True)}"{surf_attr} class="desktop-shortcut flex flex-col items-center gap-1.5 group w-[76px] shrink-0 focus:outline-none">'
            f'<div class="w-12 h-12 rounded-xl bg-surface border border-border-os shadow-sm flex items-center justify-center group-hover:-translate-y-0.5 transition-all os-shortcut-box">'
            f'<div class="w-9 h-9 rounded-lg {scls} flex items-center justify-center shadow-2xs">'
            f'<span class="material-symbols-outlined text-[20px]" style="font-variation-settings: \'FILL\' 1;">{sic}</span>'
            f"</div></div>"
            f'<span class="px-1.5 py-0.5 rounded bg-surface/85 border border-border-os/60 text-[11px] font-mono font-semibold text-ink text-center leading-tight truncate max-w-[76px] shadow-2xs">{html.escape(slbl)}</span>'
            f"</a>"
        )

    # Surface Navigation Tabs (Stitch #14 style)
    surf_btns_html: list[str] = []
    for idx, (skey, sic, slbl) in enumerate(surface_pills):
        if idx == 0:
            cls = "surf-btn active px-3.5 py-2 rounded-lg bg-primary text-white font-semibold text-xs border border-black/15 os-bevel-btn flex items-center gap-1.5 whitespace-nowrap cursor-pointer"
        else:
            cls = "surf-btn px-3.5 py-2 rounded-lg bg-surface-low hover:bg-surface-high text-ink-muted hover:text-ink font-medium text-xs border border-border-os transition-all flex items-center gap-1.5 whitespace-nowrap cursor-pointer"
        surf_btns_html.append(
            f'<button type="button" class="{cls}" data-surface="{skey}">'
            f'<span class="material-symbols-outlined text-[15px]">{sic}</span>{html.escape(slbl)}'
            f"</button>"
        )

    # Trust Tier Filter Chips
    tier_btns_html = [
        f'<button type="button" class="tier-btn active inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-ink text-surface border border-ink font-semibold text-xs transition-all cursor-pointer" data-tier="all">{html.escape(trust_all)}</button>'
    ]
    for icon in ("🛡️", "🟢", "🔵", "🟡", "🔴"):
        if tier_counts[icon]:
            tm = TIER_META[icon]
            lbl = tm["zh_chip"] if is_zh else tm["en_chip"]
            tier_btns_html.append(
                f'<button type="button" class="tier-btn inline-flex items-center gap-1.5 px-3 py-1 rounded-full border {tm["chip_cls"]} font-semibold text-xs transition-all cursor-pointer" data-tier="{tm["key"]}">'
                f'<span class="material-symbols-outlined text-[14px] {tm["icon_cls"]}">{tm["icon_name"]}</span>'
                f'{html.escape(lbl)} <span class="font-mono text-[11px] opacity-80">({tier_counts[icon]})</span>'
                f"</button>"
            )

    # 5-Tier Security & Permission Matrix Cards (Hero Introduction Showcase)
    sec_tier_cards_html: list[str] = []
    for icon in ("🛡️", "🟢", "🔵", "🟡", "🔴"):
        tm = TIER_META[icon]
        lbl = tm["zh_chip"] if is_zh else tm["en_chip"]
        desc_txt = tm["zh_full"] if is_zh else tm["en_full"]
        cnt = tier_counts[icon]
        if cnt > 0:
            sec_tier_cards_html.append(
                f'<button type="button" data-tier-jump="{tm["key"]}" class="sec-tier-card text-left rounded-lg bg-surface p-3 border border-border-os hover:border-primary transition-all cursor-pointer flex flex-col justify-between gap-1.5 shadow-2xs group">'
                f'<div class="flex items-center justify-between gap-1.5 w-full">'
                f'<span class="inline-flex items-center gap-1 px-2 py-0.5 rounded border text-[11px] font-semibold {tm["badge_cls"]}">'
                f'<span class="material-symbols-outlined text-[13px] {tm["icon_cls"]}">{tm["icon_name"]}</span>{html.escape(lbl)}'
                f"</span>"
                f'<span class="font-mono text-[11px] font-bold text-ink-muted group-hover:text-primary">{cnt}</span>'
                f"</div>"
                f'<p class="text-[11px] text-ink-muted leading-snug">{html.escape(desc_txt)}</p>'
                f"</button>"
            )
        else:
            sec_tier_cards_html.append(
                f'<div class="rounded-lg bg-surface/80 p-3 border border-border-os flex flex-col justify-between gap-1.5 opacity-85">'
                f'<div class="flex items-center justify-between gap-1.5 w-full">'
                f'<span class="inline-flex items-center gap-1 px-2 py-0.5 rounded border text-[11px] font-semibold {tm["badge_cls"]}">'
                f'<span class="material-symbols-outlined text-[13px] {tm["icon_cls"]}">{tm["icon_name"]}</span>{html.escape(lbl)}'
                f"</span>"
                f'<span class="font-mono text-[11px] font-bold text-ink-muted">0</span>'
                f"</div>"
                f'<p class="text-[11px] text-ink-muted leading-snug">{html.escape(desc_txt)}</p>'
                f"</div>"
            )

    # 4 Tactile OS Stat Tiles
    stat_cards_html: list[str] = []
    for slbl, sval, ssub, sic, sicon_cls in stat_cards:
        stat_cards_html.append(
            f'<div class="bg-surface-low rounded-xl p-4 border border-border-os flex items-center justify-between gap-3 shadow-2xs">'
            f'<div class="min-w-0">'
            f'<div class="text-[11px] font-mono font-bold uppercase tracking-wider text-ink-muted">{html.escape(slbl)}</div>'
            f'<div class="text-2xl sm:text-3xl font-headline font-bold text-ink mt-0.5 leading-none">{html.escape(sval)}</div>'
            f'<div class="text-[11px] text-ink-muted mt-1.5 truncate">{html.escape(ssub)}</div>'
            f"</div>"
            f'<div class="w-11 h-11 rounded-lg {sicon_cls} border border-black/15 flex items-center justify-center shadow-sm shrink-0">'
            f'<span class="material-symbols-outlined text-[22px]" style="font-variation-settings: \'FILL\' 1;">{sic}</span>'
            f"</div>"
            f"</div>"
        )

    spotlight_window_html = render_spotlight_window(items, is_zh)

    # Finder Sidebar Folder Links & Category Plugin Sections
    rail_links_html: list[str] = []
    sections_html: list[str] = []
    item_seq = 0

    for cat_idx, cat in enumerate(categories):
        cat_slug = html.escape(cat["slug"], quote=True)
        ctheme = CATEGORY_THEMES[cat_idx % len(CATEGORY_THEMES)]
        is_first = cat_idx == 0
        rail_cls = (
            "nav-cat-link flex items-center justify-between gap-2 px-3 py-2 rounded-lg border transition-all "
            + (
                "bg-primary-tint border-primary/40 text-primary-ink font-semibold shadow-2xs"
                if is_first
                else "border-transparent text-ink-muted hover:text-ink hover:bg-surface font-medium"
            )
        )
        rail_links_html.append(
            f'<a class="{rail_cls}" href="#{cat_slug}" data-target="{cat_slug}">'
            f'<span class="flex items-center gap-2.5 min-w-0">'
            f'<span class="w-6 h-6 rounded-md {ctheme["folder_cls"]} flex items-center justify-center shrink-0 shadow-2xs">'
            f'<span class="material-symbols-outlined text-[14px]">{ctheme["icon"]}</span>'
            f"</span>"
            f'<span class="leading-snug truncate">{html.escape(cat["title"])}</span>'
            f"</span>"
            f'<span class="nav-cat-cnt px-2 py-0.5 rounded bg-surface border border-border-os text-[10px] font-mono font-semibold text-ink shrink-0" data-cat-count="{cat_slug}">{cat["count"]}</span>'
            f"</a>"
        )

        group_blocks_html: list[str] = []
        for grp in cat["groups"]:
            cards_html: list[str] = []
            for it in grp["items"]:
                item_seq += 1
                icon_html = render_app_icon(it, item_seq)
                tmeta = TIER_META[it["icon"]]
                tlabel = tmeta["zh"] if is_zh else tmeta["en"]
                ttooltip = tmeta["zh_full"] if is_zh else tmeta["en_full"]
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

                micro_pills = "".join(
                    f'<span class="px-2 py-0.5 rounded border text-[10px] font-mono font-medium {tag_pill_classes(t)}">{html.escape(t)}</span>'
                    for t in it["micro_tags"][:3]
                )

                if it["kind"] == "marketplace":
                    cid_esc = html.escape(it["catalog_id"])
                    cmd_display = it["catalog_id"]
                    cmd_copy = it["catalog_id"]
                    title_el = (
                        f'<a href="{html.escape(it["repo_url"], quote=True)}" target="_blank" rel="noopener" class="hover:text-primary transition-colors">'
                        f"{html.escape(it['name'])}</a>"
                        if it["repo_url"]
                        else html.escape(it["name"])
                    )
                    action_btn = (
                        f'<a href="{html.escape(it["repo_url"], quote=True)}" target="_blank" rel="noopener" class="os-bevel-btn px-3 py-1.5 bg-primary hover:bg-primary-hover text-white rounded-lg text-xs font-semibold inline-flex items-center gap-1 shrink-0">'
                        f'<span class="material-symbols-outlined text-[14px]">open_in_new</span>{html.escape(source_lbl)}'
                        f"</a>"
                        if it["repo_url"]
                        else f'<button type="button" class="copy-trigger os-bevel-btn px-3 py-1.5 bg-primary hover:bg-primary-hover text-white rounded-lg text-xs font-semibold inline-flex items-center gap-1 shrink-0 cursor-pointer" data-copy="{cid_esc}">'
                        f'<span class="material-symbols-outlined text-[14px]">download</span>{html.escape(mkt_install_lbl)}'
                        f"</button>"
                    )
                else:
                    cmd_copy = (
                        f"git clone {it['repo_url']}.git"
                        if it["repo_url"] and it["repo_url"].startswith("https://github.com/")
                        else it["url"]
                    )
                    cmd_display = (
                        f"git clone {it['repo_name']}"
                        if it["repo_name"] and it["repo_url"].startswith("https://github.com/")
                        else it["subtitle"]
                    )
                    title_el = (
                        f'<a href="{html.escape(it["url"], quote=True)}" target="_blank" rel="noopener" class="hover:text-primary transition-colors">'
                        f"{html.escape(it['name'])}</a>"
                    )
                    action_btn = (
                        f'<a href="{html.escape(it["url"], quote=True)}" target="_blank" rel="noopener" class="os-bevel-btn px-3 py-1.5 bg-primary hover:bg-primary-hover text-white rounded-lg text-xs font-semibold inline-flex items-center gap-1 shrink-0">'
                        f'<span class="material-symbols-outlined text-[14px]">download</span>{html.escape(install_lbl)}'
                        f"</a>"
                    )

                cards_html.append(
                    f'<article id="item-{item_seq}" class="plugin-card bg-surface-low rounded-xl p-4 border border-border-os hover:border-primary os-card flex flex-col justify-between group" '
                    f'data-tier="{it["tier_key"]}" data-surfaces="{html.escape(surfaces_attr, quote=True)}" data-search="{html.escape(search_blob, quote=True)}">'
                    f'<div class="flex flex-col gap-3">'
                    f'<div class="flex items-start justify-between gap-2.5">'
                    f'<div class="flex items-center gap-3 min-w-0">'
                    f"{icon_html}"
                    f'<div class="min-w-0">'
                    f'<h4 class="font-headline font-bold text-[15px] text-ink leading-snug">{title_el}</h4>'
                    f'<div class="font-mono text-[11px] text-ink-muted truncate" title="{html.escape(it["subtitle"], quote=True)}">{html.escape(it["subtitle"])}</div>'
                    f"</div></div>"
                    f'<span class="px-2 py-0.5 rounded border text-[10px] font-semibold {tmeta["badge_cls"]} shrink-0 inline-flex items-center gap-1" title="{html.escape(ttooltip, quote=True)}">'
                    f'<span class="material-symbols-outlined text-[12px] {tmeta["icon_cls"]}">{tmeta["icon_name"]}</span>{html.escape(tlabel)}'
                    f"</span>"
                    f"</div>"
                    f'<p class="text-xs text-ink-muted leading-relaxed">{it["desc_html"]}</p>'
                    f'<div class="bg-surface rounded-lg px-2.5 py-2 flex items-center justify-between text-xs font-mono text-ink border border-border-os os-recessed">'
                    f'<span class="truncate pr-2" title="{html.escape(cmd_copy, quote=True)}">{html.escape(cmd_display)}</span>'
                    f'<button type="button" class="copy-trigger text-primary hover:bg-surface-high p-1 rounded transition-colors cursor-pointer shrink-0 flex items-center" data-copy="{html.escape(cmd_copy, quote=True)}" aria-label="Copy command" title="{html.escape(cmd_copy, quote=True)}">'
                    f'<span class="material-symbols-outlined text-[15px]">content_copy</span>'
                    f"</button>"
                    f"</div>"
                    f"</div>"
                    f'<div class="mt-3.5 pt-3 border-t border-border-os/70 flex items-center justify-between gap-2">'
                    f'<div class="flex flex-wrap items-center gap-1.5 min-w-0">{micro_pills}</div>'
                    f"{action_btn}"
                    f"</div>"
                    f"</article>"
                )

            sub_header = (
                f'<div class="flex items-center gap-2.5 mt-6 mb-3">'
                f'<span class="material-symbols-outlined text-[16px] text-secondary">folder_special</span>'
                f'<h3 id="{html.escape(grp["slug"], quote=True)}" class="text-xs font-mono font-bold uppercase tracking-wider text-ink scroll-mt-16">{html.escape(grp["title"])}</h3>'
                f'<div class="h-px flex-1 bg-border-os"></div>'
                f"</div>"
                if grp["title"]
                else ""
            )
            group_blocks_html.append(
                f'<div class="group-block">{sub_header}<div class="plugin-grid grid grid-cols-1 md:grid-cols-2 gap-4">{"".join(cards_html)}</div></div>'
            )

        intro_html = (
            f'<p class="text-xs text-ink-muted mt-1">{render_inline_md(cat["intro"])}</p>'
            if cat["intro"]
            else ""
        )
        sections_html.append(
            f'<section id="{cat_slug}" class="cat-section scroll-mt-16" data-section="{cat_slug}">'
            f'<div class="mb-4 pb-2.5 border-b-2 border-border-os">'
            f'<div class="flex items-center gap-2.5 flex-wrap">'
            f'<div class="w-7 h-7 rounded-lg {ctheme["folder_cls"]} border border-black/15 flex items-center justify-center shadow-2xs shrink-0">'
            f'<span class="material-symbols-outlined text-[16px]">{ctheme["icon"]}</span>'
            f"</div>"
            f'<h2 class="text-lg sm:text-xl font-headline font-bold text-ink tracking-tight">{html.escape(cat["title"])}</h2>'
            f'<span class="px-2 py-0.5 rounded bg-surface-low border border-border-os text-[11px] font-mono font-bold text-primary" data-sec-pill="{cat_slug}">{cat["count"]}</span>'
            f"</div>"
            f"{intro_html}"
            f"</div>"
            f'<div class="space-y-6">{"".join(group_blocks_html)}</div>'
            f"</section>"
        )

    hero_titlebar = render_titlebar(
        win_id="win-hero",
        icon_name="extension",
        icon_cls="text-primary",
        title_text=hero_win_title,
        status_badge=hero_win_badge,
    )
    finder_titlebar = render_titlebar(
        win_id="win-finder",
        icon_name="folder_open",
        icon_cls="text-secondary",
        title_text=finder_win_title,
        status_badge=f"{total} Items",
    )
    qs_titlebar = render_titlebar(
        win_id="win-quickstart",
        icon_name="terminal",
        icon_cls="text-primary",
        title_text=qs_win_title,
        status_badge="zsh · agy v2.0",
    )

    en_btn_cls = (
        "px-2 py-0.5 rounded text-ink-muted hover:text-ink transition-colors"
        if is_zh
        else "px-2 py-0.5 rounded bg-primary text-white font-bold shadow-2xs"
    )
    zh_btn_cls = (
        "px-2 py-0.5 rounded bg-primary text-white font-bold shadow-2xs"
        if is_zh
        else "px-2 py-0.5 rounded text-ink-muted hover:text-ink transition-colors"
    )

    return f"""<!DOCTYPE html>
<html lang="{lang}" data-wallpaper="sage">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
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
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet" />

  <script>
    (() => {{
      try {{
        const wp = localStorage.getItem('agy-os-wallpaper');
        if (wp && ['sage', 'sand', 'pool', 'dusk'].includes(wp)) {{
          document.documentElement.setAttribute('data-wallpaper', wp);
        }}
      }} catch (_) {{}}
    }})();
  </script>

  <style>
    :root {{
      --color-desktop-bg: #E6EAE5;
      --color-desktop-dot: rgba(23, 29, 28, 0.10);
      --color-surface: #FFFEF9;
      --color-surface-low: #F0F5F2;
      --color-surface-high: #E4E9E7;
      --color-border: #BCC9C6;
      --color-text: #171D1C;
      --color-text-muted: #3D4947;
      --color-primary: #00685F;
      --color-primary-hover: #008378;
      --color-primary-tint: #D6F7F2;
      --color-primary-ink: #00201D;
      --color-secondary: #805600;
      --color-secondary-tint: #FFDDB0;
      --color-secondary-ink: #281800;
      --color-tertiary: #BA0035;
      --color-tertiary-tint: #FFDADA;
      --color-tertiary-ink: #40000C;
      --color-royal: #1D4ED8;
      --color-royal-tint: #DBEAFE;
      --color-royal-ink: #1E3A8A;
      --color-accent-amber: #E59A10;
    }}
    html[data-wallpaper="sand"] {{
      --color-desktop-bg: #EFE8DC;
      --color-surface-low: #F6F2EA;
      --color-surface-high: #EAE2D3;
      --color-border: #CFC4B0;
    }}
    html[data-wallpaper="pool"] {{
      --color-desktop-bg: #DCEAF2;
      --color-surface-low: #EEF5F9;
      --color-surface-high: #DFECF4;
      --color-border: #B6CDD9;
    }}
    html[data-wallpaper="dusk"] {{
      --color-desktop-bg: #2B2440;
      --color-desktop-dot: rgba(255, 255, 255, 0.11);
      --color-surface: #FAF7FF;
      --color-surface-low: #EFEBF9;
      --color-surface-high: #E3DCF2;
      --color-border: #BEB4D6;
    }}

    html {{
      scroll-behavior: smooth;
      font-family: "Inter", -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif;
      background-color: var(--color-desktop-bg);
      color: var(--color-text);
    }}
    body {{
      margin: 0;
      padding: 0;
      overflow-x: hidden;
      background-color: var(--color-desktop-bg);
      background-image: radial-gradient(var(--color-desktop-dot) 1px, transparent 1px);
      background-size: 18px 18px;
      transition: background-color 0.22s ease;
    }}
    .material-symbols-outlined {{
      font-variation-settings: 'FILL' 0, 'wght' 500, 'GRAD' 0, 'opsz' 20;
      user-select: none;
      line-height: 1;
    }}
    .os-window {{
      box-shadow: 0 20px 48px rgba(23, 29, 28, 0.13), 0 3px 0 rgba(23, 29, 28, 0.08);
    }}
    .os-titlebar {{
      box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.75);
    }}
    .os-pinstripes {{
      background-image: repeating-linear-gradient(
        to bottom,
        var(--color-border),
        var(--color-border) 1px,
        transparent 1px,
        transparent 3px
      );
    }}
    .os-card {{
      box-shadow: 0 2px 0 rgba(23, 29, 28, 0.05);
      transition: transform 0.16s ease, box-shadow 0.16s ease, border-color 0.16s ease, background-color 0.16s ease;
    }}
    .os-card:hover {{
      background-color: var(--color-surface);
      transform: translateY(-2px);
      box-shadow: 3px 3px 0 var(--color-primary);
    }}
    .os-bevel-btn {{
      box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.30), 0 2px 0 rgba(23, 29, 28, 0.22);
      transition: transform 0.1s ease, box-shadow 0.1s ease, background-color 0.15s ease;
    }}
    .os-bevel-btn:active {{
      transform: translateY(1px);
      box-shadow: inset 0 1px 2px rgba(0, 0, 0, 0.2);
    }}
    .os-recessed {{
      box-shadow: inset 0 2px 4px rgba(23, 29, 28, 0.05);
    }}
    .scrollbar-none::-webkit-scrollbar {{ display: none; }}
    .scrollbar-none {{ -ms-overflow-style: none; scrollbar-width: none; }}
    .wp-dot.active {{ outline: 2px solid var(--color-primary); outline-offset: 2px; }}
    body.wide-workstation .workstation-shell {{ max-width: 98vw !important; }}
  </style>

  <script src="https://cdn.tailwindcss.com"></script>
  <script>
    tailwind.config = {{
      theme: {{
        extend: {{
          colors: {{
            desktop: 'var(--color-desktop-bg)',
            surface: 'var(--color-surface)',
            'surface-low': 'var(--color-surface-low)',
            'surface-high': 'var(--color-surface-high)',
            'border-os': 'var(--color-border)',
            ink: 'var(--color-text)',
            'ink-muted': 'var(--color-text-muted)',
            primary: 'var(--color-primary)',
            'primary-hover': 'var(--color-primary-hover)',
            'primary-tint': 'var(--color-primary-tint)',
            'primary-ink': 'var(--color-primary-ink)',
            secondary: 'var(--color-secondary)',
            'secondary-tint': 'var(--color-secondary-tint)',
            'secondary-ink': 'var(--color-secondary-ink)',
            tertiary: 'var(--color-tertiary)',
            'tertiary-tint': 'var(--color-tertiary-tint)',
            'tertiary-ink': 'var(--color-tertiary-ink)',
            royal: 'var(--color-royal)',
            'royal-tint': 'var(--color-royal-tint)',
            'royal-ink': 'var(--color-royal-ink)',
            'accent-amber': 'var(--color-accent-amber)',
          }},
          fontFamily: {{
            headline: ['"Space Grotesk"', '"PingFang SC"', '"Microsoft YaHei"', 'sans-serif'],
            body: ['"Inter"', '-apple-system', '"PingFang SC"', '"Microsoft YaHei"', 'sans-serif'],
            mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
          }}
        }}
      }}
    }};
  </script>

  <script type="application/ld+json">{json_ld}</script>
</head>
<body class="font-body text-ink min-h-screen selection:bg-primary-tint selection:text-primary-ink">

  <!-- Top Sticky Retro Desktop OS Menu Bar (Stitch #14) -->
  <header class="fixed top-0 inset-x-0 z-50 h-10 bg-surface border-b border-border-os shadow-[0_1px_6px_rgba(23,29,28,0.06)]">
    <div class="h-full max-w-[1520px] mx-auto px-3 sm:px-5 flex items-center justify-between gap-3 text-xs">
      <nav class="flex items-center gap-1 sm:gap-3.5 overflow-x-auto scrollbar-none" aria-label="OS Menu Bar">
        <a href="./" class="flex items-center gap-1.5 font-headline font-bold text-primary px-2 py-1 rounded hover:bg-surface-low shrink-0">
          <span class="material-symbols-outlined text-[16px]" style="font-variation-settings: 'FILL' 1;">extension</span>
          <span>Antigravity OS</span>
        </a>
        <a href="#hero-window" class="hidden sm:inline-block px-2 py-1 rounded text-ink font-medium hover:bg-surface-low transition-colors shrink-0">{html.escape(menu_explore)}</a>
        <a href="#security-banner" class="inline-flex items-center gap-1 px-2 py-1 rounded text-primary font-semibold hover:bg-primary-tint/60 transition-colors shrink-0">
          <span class="material-symbols-outlined text-[14px]">verified_user</span>
          <span>{html.escape(menu_security)}</span>
        </a>
        <a href="#spotlight-window" class="hidden md:inline-block px-2 py-1 rounded text-ink-muted hover:text-ink hover:bg-surface-low transition-colors shrink-0">{html.escape(menu_featured)}</a>
        <a href="#{html.escape(mkt_cat_slug, quote=True)}" class="px-2 py-1 rounded text-ink-muted hover:text-ink hover:bg-surface-low transition-colors shrink-0">{html.escape(menu_mkt)}</a>
        <a href="#quickstart-window" class="hidden sm:inline-block px-2 py-1 rounded text-ink-muted hover:text-ink hover:bg-surface-low transition-colors shrink-0">{html.escape(menu_term)}</a>
        <a href="{REPO_URL}/issues/new?template=submit-plugin.yml" target="_blank" rel="noopener" class="hidden lg:inline-block px-2 py-1 rounded text-ink-muted hover:text-ink hover:bg-surface-low transition-colors shrink-0">{html.escape(menu_submit)}</a>
        <a href="{REPO_URL}" target="_blank" rel="noopener" class="hidden xl:inline-flex items-center gap-1 px-2 py-1 rounded text-ink-muted hover:text-ink hover:bg-surface-low transition-colors shrink-0">GitHub ↗</a>
      </nav>

      <div class="flex items-center gap-2 sm:gap-3 shrink-0">
        <!-- Live OS Desktop Wallpaper Switcher -->
        <div class="hidden md:flex items-center gap-1.5 px-2 py-0.5 rounded bg-surface-low border border-border-os" role="group" aria-label="Desktop Wallpaper">
          <span class="text-[10px] font-mono text-ink-muted">{html.escape(wp_label)}</span>
          <button type="button" class="wp-dot w-3.5 h-3.5 rounded-full border border-black/25 cursor-pointer" style="background:#E6EAE5" data-wp="sage" title="Sage Putty (#E6EAE5)"></button>
          <button type="button" class="wp-dot w-3.5 h-3.5 rounded-full border border-black/25 cursor-pointer" style="background:#EFE8DC" data-wp="sand" title="Warm Sand (#EFE8DC)"></button>
          <button type="button" class="wp-dot w-3.5 h-3.5 rounded-full border border-black/25 cursor-pointer" style="background:#DCEAF2" data-wp="pool" title="Poolsuite Sky (#DCEAF2)"></button>
          <button type="button" class="wp-dot w-3.5 h-3.5 rounded-full border border-black/25 cursor-pointer" style="background:#2B2440" data-wp="dusk" title="Plum Dusk (#2B2440)"></button>
        </div>

        <!-- Bilingual Switcher -->
        <div class="flex items-center bg-surface-low border border-border-os rounded p-0.5 text-[11px] font-mono">
          <a href="{"../" if is_zh else "./"}" class="{en_btn_cls}">EN</a>
          <a href="{"./" if is_zh else "./zh/"}" class="{zh_btn_cls}">中文</a>
        </div>

        <div class="hidden sm:flex items-center gap-1.5 text-ink-muted font-mono text-[11px]">
          <span class="material-symbols-outlined text-[15px] text-primary">wifi</span>
          <span id="osClock">9:41 AM</span>
        </div>

        <a href="{REPO_URL}" target="_blank" rel="noopener" class="os-bevel-btn inline-flex items-center gap-1 px-2.5 py-1 rounded bg-primary hover:bg-primary-hover text-white font-semibold text-[11px]">
          <span class="material-symbols-outlined text-[13px]" style="font-variation-settings: 'FILL' 1;">star</span>
          <span>Star</span>
        </a>
      </div>
    </div>
  </header>

  <main class="w-full pt-14 pb-16 px-3 sm:px-6">
    <div class="workstation-shell max-w-[1480px] mx-auto flex flex-col xl:flex-row items-start gap-5 transition-all">

      <!-- Left Desktop Background Shortcuts (Responsive Strip on <xl, Vertical Desktop Icons on xl+) -->
      <aside aria-label="Desktop Shortcuts" class="w-full xl:w-20 xl:sticky xl:top-14 flex xl:flex-col items-center gap-3 overflow-x-auto scrollbar-none py-1 shrink-0">
        {"".join(desktop_icons_html)}
      </aside>

      <!-- Main Workstation Windows Stack -->
      <div class="flex-1 min-w-0 w-full flex flex-col gap-7">

        <!-- WINDOW 1: Registry Hero, Telemetry & Command-K Search Bar -->
        <section id="hero-window" class="os-window bg-surface rounded-xl border border-border-os overflow-hidden scroll-mt-14">
          {hero_titlebar}
          <div id="win-hero" class="p-5 sm:p-7 bg-surface flex flex-col gap-6">
            <div class="flex flex-col lg:flex-row lg:items-end justify-between gap-4">
              <div class="max-w-3xl space-y-2.5">
                <div class="inline-flex items-center gap-2 px-2.5 py-1 rounded bg-secondary-tint border border-secondary/30 text-secondary-ink text-[11px] font-mono font-bold">
                  <span class="material-symbols-outlined text-[14px] text-secondary">terminal</span>
                  <span>{html.escape(hero_eyebrow)}</span>
                </div>
                <h1 class="text-2xl sm:text-4xl font-headline font-bold text-ink tracking-tight leading-[1.18]">
                  {hero_h1}
                </h1>
                <p class="text-sm sm:text-[15px] text-ink-muted leading-relaxed">
                  {hero_sub}
                </p>
              </div>
              <div class="flex items-center gap-2.5 shrink-0">
                <a href="{REPO_URL}/issues/new?template=submit-plugin.yml" target="_blank" rel="noopener" class="os-bevel-btn px-4 py-2.5 rounded-lg bg-secondary text-white font-semibold text-xs inline-flex items-center gap-1.5">
                  <span class="material-symbols-outlined text-[16px]">add_box</span>
                  <span>{html.escape(submit_spot_btn)}</span>
                </a>
                <a href="#quickstart-window" class="os-bevel-btn px-4 py-2.5 rounded-lg bg-surface-low hover:bg-surface-high text-ink border border-border-os font-semibold text-xs inline-flex items-center gap-1.5">
                  <span class="material-symbols-outlined text-[16px] text-primary">terminal</span>
                  <span>CLI Quickstart</span>
                </a>
              </div>
            </div>

            <!-- 4 Retro-Pop Telemetry Stat Boxes -->
            <div class="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
              {"".join(stat_cards_html)}
            </div>

            <!-- Prominent Security-First Architecture & 5-Tier Permission Showcase -->
            <div id="security-banner" class="rounded-xl bg-surface-low border-2 border-primary/35 p-4 sm:p-5 space-y-3.5 scroll-mt-14">
              <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
                <div class="flex items-start gap-3 min-w-0">
                  <div class="w-9 h-9 rounded-lg bg-primary text-white border border-black/15 flex items-center justify-center shadow-2xs shrink-0 mt-0.5">
                    <span class="material-symbols-outlined text-[20px]" style="font-variation-settings: 'FILL' 1;">verified_user</span>
                  </div>
                  <div class="space-y-1 min-w-0">
                    <h2 class="font-headline font-bold text-sm sm:text-[15px] text-ink leading-snug">{html.escape(sec_banner_title)}</h2>
                    <p class="text-xs text-ink-muted leading-relaxed">{html.escape(sec_banner_desc)}</p>
                  </div>
                </div>
                <a href="{html.escape(sec_doc_url, quote=True)}" target="_blank" rel="noopener" class="os-bevel-btn px-3.5 py-2 rounded-lg bg-primary hover:bg-primary-hover text-white font-semibold text-xs inline-flex items-center gap-1.5 shrink-0 self-start lg:self-center">
                  <span class="material-symbols-outlined text-[15px]">policy</span>
                  <span>{html.escape(sec_banner_btn)}</span>
                  <span class="material-symbols-outlined text-[13px]">open_in_new</span>
                </a>
              </div>
              <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-2.5">
                {"".join(sec_tier_cards_html)}
              </div>
            </div>

            <!-- Recessed OS Search Bar -->
            <div class="relative flex items-center w-full bg-surface-low rounded-xl border border-border-os focus-within:border-primary focus-within:ring-2 focus-within:ring-primary/20 os-recessed px-3.5 py-1.5 transition-all">
              <span class="material-symbols-outlined text-ink-muted text-[20px] mr-2.5">search</span>
              <input id="registrySearch" type="search" autocomplete="off" placeholder="{html.escape(search_ph, quote=True)}" aria-label="{html.escape(search_ph, quote=True)}" class="w-full bg-transparent py-2 text-sm text-ink placeholder:text-ink-muted/75 focus:outline-none font-body" />
              <button type="button" id="clearSearchBtn" aria-label="Clear search" class="hidden w-6 h-6 mr-2 rounded bg-surface border border-border-os text-ink-muted hover:text-ink items-center justify-center text-xs cursor-pointer">×</button>
              <kbd class="hidden sm:inline-block px-2 py-0.5 text-[11px] font-mono font-semibold bg-surface text-ink-muted border border-border-os rounded shadow-2xs">⌘K</kbd>
            </div>

            <!-- Surface Tabs + Trust Tier Chips + Layout Switcher -->
            <div class="flex flex-col gap-3 pt-1 border-t border-border-os/70">
              <div id="surfaceFilters" class="flex items-center gap-2 overflow-x-auto scrollbar-none pb-1">
                {"".join(surf_btns_html)}
              </div>

              <div class="flex flex-wrap items-center justify-between gap-3">
                <div id="tierFilters" class="flex flex-wrap items-center gap-1.5 text-xs">
                  <span class="text-[11px] font-mono font-bold text-ink-muted mr-1">{html.escape(trust_label)}</span>
                  {"".join(tier_btns_html)}
                </div>

                <div class="flex items-center bg-surface-low border border-border-os p-0.5 rounded-lg">
                  <button type="button" id="viewGridBtn" aria-label="Grid view" class="w-7 h-7 rounded bg-surface text-ink shadow-2xs flex items-center justify-center cursor-pointer">
                    <span class="material-symbols-outlined text-[17px]">grid_view</span>
                  </button>
                  <button type="button" id="viewListBtn" aria-label="List view" class="w-7 h-7 rounded text-ink-muted hover:text-ink flex items-center justify-center cursor-pointer">
                    <span class="material-symbols-outlined text-[17px]">view_agenda</span>
                  </button>
                </div>
              </div>
            </div>
          </div>
        </section>

        <!-- WINDOW 2: Featured Native Workbenches -->
        {spotlight_window_html}

        <!-- WINDOW 3: Main Split-Pane Finder Directory (All 197 Plugins) -->
        <section id="finder-window" class="os-window bg-surface rounded-xl border border-border-os overflow-visible scroll-mt-14">
          {finder_titlebar}
          <div id="win-finder" class="p-4 sm:p-6 bg-surface">
            <div class="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">

              <!-- Left Sticky Finder Folder Tree -->
              <aside class="lg:col-span-3 lg:sticky lg:top-14">
                <div class="bg-surface-low border border-border-os rounded-xl p-3 lg:max-h-[calc(100vh-5rem)] lg:overflow-y-auto scrollbar-none">
                  <div class="px-2.5 pt-1 pb-1.5 flex items-center justify-between">
                    <h3 class="text-[11px] font-mono font-bold uppercase tracking-wider text-ink-muted">{html.escape(rail_heading)}</h3>
                    <span class="material-symbols-outlined text-[15px] text-ink-muted">folder</span>
                  </div>
                  <p id="resultCounter" class="px-2.5 pb-2.5 text-[11px] font-mono text-primary font-semibold border-b border-border-os/70 mb-2">{html.escape(showing_tpl.replace("{n}", str(total)))}</p>
                  <nav class="space-y-1 text-xs" aria-label="Category Folders">
                    {"".join(rail_links_html)}
                  </nav>

                  <!-- Tactile Publish Plugin Mini-Dialog -->
                  <div class="mt-4 rounded-xl bg-surface border border-border-os p-3.5 shadow-2xs">
                    <div class="flex items-center gap-2 mb-1.5">
                      <span class="w-7 h-7 rounded-md bg-secondary text-white flex items-center justify-center shadow-2xs">
                        <span class="material-symbols-outlined text-[16px]">upload</span>
                      </span>
                      <h4 class="text-xs font-headline font-bold text-ink">{html.escape(cta_box_title)}</h4>
                    </div>
                    <p class="text-[11px] text-ink-muted leading-relaxed mb-3">{html.escape(cta_box_desc)}</p>
                    <a href="{REPO_URL}/issues/new?template=submit-plugin.yml" target="_blank" rel="noopener" class="os-bevel-btn w-full inline-flex items-center justify-center gap-1 px-3 py-2 rounded-lg bg-secondary text-white text-xs font-semibold">
                      <span>{html.escape(cta_box_btn)}</span>
                      <span class="material-symbols-outlined text-[14px]">arrow_forward</span>
                    </a>
                  </div>
                </div>
              </aside>

              <!-- Right Finder Plugin Cards Pane -->
              <div class="lg:col-span-9 space-y-12 min-w-0">
                <div id="emptyState" class="hidden rounded-xl bg-surface-low border-2 border-dashed border-border-os p-10 text-center">
                  <span class="material-symbols-outlined text-4xl text-ink-muted mb-2">folder_off</span>
                  <h3 class="text-base font-headline font-bold text-ink mb-1">{html.escape(empty_title)}</h3>
                  <p class="text-xs text-ink-muted mb-4">{html.escape(empty_desc)}</p>
                  <button type="button" id="resetFiltersBtn" class="os-bevel-btn px-4 py-2 rounded-lg bg-primary hover:bg-primary-hover text-white text-xs font-semibold cursor-pointer">{html.escape(reset_lbl)}</button>
                </div>
                {"".join(sections_html)}
              </div>
            </div>
          </div>
        </section>

        <!-- WINDOW 4: Quickstart Terminal & Community Submit Spotlight (Stitch #14 Signature Footer Window) -->
        <section id="quickstart-window" class="os-window bg-surface rounded-xl border border-border-os overflow-hidden scroll-mt-14">
          {qs_titlebar}
          <div id="win-quickstart" class="p-5 sm:p-7 bg-surface flex flex-col gap-6">
            <div class="grid grid-cols-1 lg:grid-cols-2 gap-5">

              <!-- Sub-box A: 1-Click Marketplace -->
              <div class="rounded-xl bg-surface-low border border-border-os p-5 flex flex-col justify-between">
                <div>
                  <div class="flex items-center gap-2.5 mb-2.5">
                    <span class="w-6 h-6 rounded bg-primary text-white flex items-center justify-center text-xs font-bold font-mono">A</span>
                    <h3 class="text-base font-headline font-bold text-ink">{html.escape(qs_a_title)}</h3>
                  </div>
                  <p class="text-xs text-ink-muted leading-relaxed mb-4">{html.escape(qs_a_desc)}</p>

                  <div class="rounded-lg bg-surface border border-border-os p-3.5 space-y-2.5 os-recessed">
                    <div class="flex items-center justify-between text-[11px] font-mono">
                      <span class="font-semibold text-ink">Customizations → Plugins</span>
                      <span class="text-primary font-semibold flex items-center gap-1">
                        <span class="w-1.5 h-1.5 rounded-full bg-[#35C664]"></span> Verified Catalog
                      </span>
                    </div>
                    <div class="flex items-center gap-2">
                      <input readonly type="text" value="antigravity-plugins-official/plugin/gemini-api" aria-label="Sample Marketplace Catalog ID" class="w-full bg-surface-low border border-border-os px-3 py-2 rounded text-xs font-mono text-ink select-all focus:outline-none" />
                      <button type="button" class="copy-trigger os-bevel-btn px-3.5 py-2 bg-primary hover:bg-primary-hover text-white text-xs font-semibold rounded cursor-pointer inline-flex items-center gap-1 shrink-0" data-copy="antigravity-plugins-official/plugin/gemini-api">
                        <span class="material-symbols-outlined text-[14px]">content_copy</span>
                        <span>Copy</span>
                      </button>
                    </div>
                  </div>
                </div>
                <div class="mt-4 pt-3 border-t border-border-os/70 flex items-center justify-between text-xs text-ink-muted">
                  <span>Antigravity 2.0 Desktop &amp; IDE</span>
                  <a class="text-primary font-semibold hover:underline" href="#{html.escape(mkt_cat_slug, quote=True)}">{html.escape(menu_mkt)} ({mkt_count}) →</a>
                </div>
              </div>

              <!-- Sub-box B: Retro Warm-Phosphor Terminal.app -->
              <div class="rounded-xl bg-surface-low border border-border-os p-5 flex flex-col justify-between">
                <div>
                  <div class="flex items-center gap-2.5 mb-2.5">
                    <span class="w-6 h-6 rounded bg-secondary text-white flex items-center justify-center text-xs font-bold font-mono">B</span>
                    <h3 class="text-base font-headline font-bold text-ink">{html.escape(qs_b_title)}</h3>
                  </div>
                  <p class="text-xs text-ink-muted leading-relaxed mb-4">{html.escape(qs_b_desc)}</p>

                  <div class="rounded-lg bg-[#1C2524] border border-black/30 p-3.5 font-mono text-xs text-[#ECF4F2] overflow-x-auto shadow-inner">
                    <div class="flex items-center justify-between pb-2.5 mb-2.5 border-b border-white/10">
                      <div class="flex items-center gap-1.5">
                        <span class="w-2.5 h-2.5 rounded-full bg-[#E15B64]"></span>
                        <span class="w-2.5 h-2.5 rounded-full bg-[#F7CB46]"></span>
                        <span class="w-2.5 h-2.5 rounded-full bg-[#35C664]"></span>
                      </div>
                      <span class="text-[10px] text-[#9BB0AC]">~/.gemini/config/plugins</span>
                      <button type="button" class="copy-trigger px-2 py-0.5 rounded bg-white/10 hover:bg-white/20 text-[#89F5E7] text-[11px] cursor-pointer inline-flex items-center gap-1" data-copy="git clone https://github.com/biTQ-m/agy-floating-hud.git&#10;cd agy-floating-hud && ./install.sh&#10;agy plugin enable agy-floating-hud">
                        <span class="material-symbols-outlined text-[12px]">content_copy</span>
                        <span>Copy</span>
                      </button>
                    </div>
                    <div class="text-[#8DA39F]"># Clone &amp; enable any open-source Antigravity plugin</div>
                    <div class="mt-1"><span class="text-[#FEB63C] font-bold">$ </span>git clone <span class="text-[#89F5E7]">https://github.com/biTQ-m/agy-floating-hud.git</span></div>
                    <div class="mt-1"><span class="text-[#FEB63C] font-bold">$ </span>cd agy-floating-hud &amp;&amp; <span class="text-[#FFDDB0]">./install.sh</span></div>
                    <div class="mt-1"><span class="text-[#FEB63C] font-bold">$ </span>agy plugin enable <span class="text-[#89F5E7]">agy-floating-hud</span></div>
                  </div>
                </div>
                <div class="mt-4 pt-3 border-t border-border-os/70 flex items-center justify-between text-xs text-ink-muted">
                  <span>Supports ~/.gemini/config/plugins/ &amp; .agents/plugins/</span>
                  <a class="text-primary font-semibold hover:underline" href="{REPO_URL}/blob/main/CONTRIBUTING.md" target="_blank" rel="noopener">CONTRIBUTING.md →</a>
                </div>
              </div>
            </div>

            <!-- Stitch #14 Community Spotlight & Submit Plugin Bar -->
            <div class="bg-surface-low rounded-xl p-5 sm:p-6 border border-border-os flex flex-col lg:flex-row items-start lg:items-center justify-between gap-5">
              <div class="space-y-1.5 max-w-xl">
                <div class="flex items-center gap-1.5 text-primary text-xs font-mono font-bold uppercase tracking-wider">
                  <span class="material-symbols-outlined text-[18px]" style="font-variation-settings: 'FILL' 1;">campaign</span>
                  <span>{html.escape(submit_spot_eyebrow)}</span>
                </div>
                <h2 class="text-xl font-headline font-bold text-ink">{html.escape(submit_spot_title)}</h2>
                <p class="text-xs sm:text-sm text-ink-muted leading-relaxed">{html.escape(submit_spot_desc)}</p>
              </div>
              <form id="submitPluginForm" class="flex flex-col sm:flex-row items-stretch sm:items-center gap-2.5 w-full lg:w-auto">
                <input id="submitRepoUrl" type="url" placeholder="https://github.com/username/agy-plugin" aria-label="GitHub plugin repository URL" class="w-full sm:w-72 px-3.5 py-2.5 bg-surface rounded-lg border border-border-os text-xs font-mono text-ink placeholder:text-ink-muted/70 focus:outline-none focus:border-primary os-recessed" />
                <button type="submit" class="os-bevel-btn px-5 py-2.5 bg-secondary hover:opacity-95 text-white rounded-lg font-semibold text-xs inline-flex items-center justify-center gap-1.5 whitespace-nowrap cursor-pointer">
                  <span class="material-symbols-outlined text-[16px]">upload</span>
                  <span>{html.escape(submit_spot_btn)}</span>
                </button>
              </form>
            </div>
          </div>
        </section>

      </div>
    </div>
  </main>

  <!-- Workstation Taskbar Footer -->
  <footer class="w-full bg-surface border-t border-border-os py-8">
    <div class="max-w-[1480px] mx-auto px-4 sm:px-6 flex flex-col md:flex-row items-start md:items-center justify-between gap-6 text-xs text-ink-muted">
      <div class="space-y-1.5 max-w-md">
        <div class="flex items-center gap-2 text-ink font-headline font-bold text-sm">
          <span class="material-symbols-outlined text-primary text-[18px]" style="font-variation-settings: 'FILL' 1;">extension</span>
          <span>Awesome Antigravity Plugins OS</span>
        </div>
        <p class="leading-relaxed">{html.escape(footer_tagline)}</p>
      </div>

      <div class="flex flex-wrap items-center gap-x-6 gap-y-2 font-mono text-[11px]">
        <a class="hover:text-primary transition-colors" href="{"../" if is_zh else "./zh/"}">{"English OS" if is_zh else "简体中文桌面"}</a>
        <a class="hover:text-primary transition-colors" href="{asset_prefix}sitemap.xml">sitemap.xml</a>
        <a class="hover:text-primary transition-colors" href="{asset_prefix}llms.txt">llms.txt</a>
        <a class="hover:text-primary transition-colors" href="{REPO_URL}" target="_blank" rel="noopener">GitHub</a>
        <a class="hover:text-primary transition-colors font-semibold text-primary" href="{html.escape(sec_doc_url, quote=True)}" target="_blank" rel="noopener">SECURITY.md</a>
        <a class="hover:text-primary transition-colors" href="{REPO_URL}/blob/main/CONTRIBUTING.md" target="_blank" rel="noopener">Contributing</a>
        <a class="hover:text-primary transition-colors" href="{REPO_URL}/blob/main/LICENSE" target="_blank" rel="noopener">CC0-1.0</a>
      </div>

      <div class="font-mono text-[11px] flex items-center gap-2">
        <span class="w-2 h-2 rounded-full bg-[#35C664]"></span>
        <span>Google Stitch #14 • {html.escape(iso_date[:10])} • <a href="https://github.com/biTQ-m" target="_blank" rel="noopener" class="text-primary font-semibold hover:underline">@biTQ-m</a></span>
      </div>
    </div>
  </footer>

  <script>
    (() => {{
      const rootEl = document.documentElement;
      const searchInput = document.getElementById('registrySearch');
      const clearBtn = document.getElementById('clearSearchBtn');
      const resetBtn = document.getElementById('resetFiltersBtn');
      const counterEl = document.getElementById('resultCounter');
      const spotlightWin = document.getElementById('spotlight-window');
      const emptyEl = document.getElementById('emptyState');
      const gridBtn = document.getElementById('viewGridBtn');
      const listBtn = document.getElementById('viewListBtn');
      const clockEl = document.getElementById('osClock');
      const submitForm = document.getElementById('submitPluginForm');
      const submitInput = document.getElementById('submitRepoUrl');

      const wpBtns = Array.from(document.querySelectorAll('.wp-dot'));
      const surfBtns = Array.from(document.querySelectorAll('#surfaceFilters .surf-btn'));
      const tierBtns = Array.from(document.querySelectorAll('#tierFilters .tier-btn'));
      const cards = Array.from(document.querySelectorAll('.plugin-card'));
      const groups = Array.from(document.querySelectorAll('.group-block'));
      const sections = Array.from(document.querySelectorAll('.cat-section'));
      const grids = Array.from(document.querySelectorAll('.plugin-grid'));
      const navLinks = Array.from(document.querySelectorAll('.nav-cat-link'));

      const tplShowing = {json.dumps(showing_tpl)};
      const copiedLabel = {json.dumps(copy_done)};

      let activeSurface = 'all';
      let activeTier = 'all';

      // Live OS Menu Bar Clock
      function updateClock() {{
        if (!clockEl) return;
        const now = new Date();
        clockEl.textContent = now.toLocaleTimeString([], {{ hour: 'numeric', minute: '2-digit' }});
      }}
      updateClock();
      setInterval(updateClock, 30000);

      // OS Desktop Wallpaper Switcher
      function syncWpDots() {{
        const cur = rootEl.getAttribute('data-wallpaper') || 'sage';
        wpBtns.forEach(b => b.classList.toggle('active', b.dataset.wp === cur));
      }}
      syncWpDots();
      wpBtns.forEach(btn => {{
        btn.addEventListener('click', () => {{
          const wp = btn.dataset.wp || 'sage';
          rootEl.setAttribute('data-wallpaper', wp);
          try {{ localStorage.setItem('agy-os-wallpaper', wp); }} catch (_) {{}}
          syncWpDots();
        }});
      }});

      // Window Shade (-) and Wide Workstation (+) Controls
      document.querySelectorAll('.win-shade-btn').forEach(btn => {{
        btn.addEventListener('click', () => {{
          const targetId = btn.dataset.win;
          const body = targetId ? document.getElementById(targetId) : null;
          if (body) body.classList.toggle('hidden');
        }});
      }});
      document.querySelectorAll('.win-wide-btn').forEach(btn => {{
        btn.addEventListener('click', () => {{
          document.body.classList.toggle('wide-workstation');
        }});
      }});

      const activeSurfCls = 'surf-btn active px-3.5 py-2 rounded-lg bg-primary text-white font-semibold text-xs border border-black/15 os-bevel-btn flex items-center gap-1.5 whitespace-nowrap cursor-pointer';
      const idleSurfCls = 'surf-btn px-3.5 py-2 rounded-lg bg-surface-low hover:bg-surface-high text-ink-muted hover:text-ink font-medium text-xs border border-border-os transition-all flex items-center gap-1.5 whitespace-nowrap cursor-pointer';

      function setSurface(skey) {{
        activeSurface = skey;
        surfBtns.forEach(b => {{
          b.className = (b.dataset.surface === skey) ? activeSurfCls : idleSurfCls;
        }});
        applyFilters();
      }}

      function applyFilters() {{
        const rawQ = (searchInput.value || '').trim().toLowerCase();
        clearBtn.style.display = rawQ ? 'inline-flex' : 'none';
        const terms = rawQ ? rawQ.split(/\\s+/) : [];
        const isFiltering = Boolean(rawQ) || activeSurface !== 'all' || activeTier !== 'all';
        if (spotlightWin) spotlightWin.style.display = isFiltering ? 'none' : '';

        let visibleTotal = 0;
        for (const card of cards) {{
          const tierOk = activeTier === 'all' || card.dataset.tier === activeTier;
          const surfs = (card.dataset.surfaces || '').split(' ');
          const surfOk = activeSurface === 'all' || surfs.includes(activeSurface);
          const hay = card.dataset.search || '';
          const searchOk = terms.every(t => hay.includes(t));
          const show = tierOk && surfOk && searchOk;
          card.style.display = show ? '' : 'none';
          if (show) visibleTotal++;
        }}

        for (const g of groups) {{
          const hasAny = Array.from(g.querySelectorAll('.plugin-card')).some(c => c.style.display !== 'none');
          g.style.display = hasAny ? '' : 'none';
        }}

        for (const sec of sections) {{
          const slug = sec.dataset.section;
          const cnt = Array.from(sec.querySelectorAll('.plugin-card')).filter(c => c.style.display !== 'none').length;
          sec.style.display = cnt > 0 ? '' : 'none';
          const pill = document.querySelector(`[data-sec-pill="${{slug}}"]`);
          if (pill) pill.textContent = String(cnt);
          const navCnt = document.querySelector(`[data-cat-count="${{slug}}"]`);
          if (navCnt) {{
            navCnt.textContent = String(cnt);
            const link = navCnt.closest('.nav-cat-link');
            if (link) link.style.display = cnt > 0 ? '' : 'none';
          }}
        }}

        if (counterEl) counterEl.textContent = tplShowing.replace('{{n}}', String(visibleTotal));
        emptyEl.classList.toggle('hidden', visibleTotal > 0);
      }}

      const params = new URLSearchParams(window.location.search);
      if (params.get('q')) {{
        searchInput.value = params.get('q');
        applyFilters();
      }}

      searchInput.addEventListener('input', () => {{
        applyFilters();
        const url = new URL(window.location.href);
        if (searchInput.value.trim()) url.searchParams.set('q', searchInput.value.trim());
        else url.searchParams.delete('q');
        window.history.replaceState(null, '', url);
      }});

      clearBtn?.addEventListener('click', () => {{
        searchInput.value = '';
        searchInput.dispatchEvent(new Event('input'));
        searchInput.focus();
      }});

      resetBtn?.addEventListener('click', () => {{
        searchInput.value = '';
        activeTier = 'all';
        tierBtns.forEach(b => b.classList.remove('ring-2', 'ring-primary', 'ring-offset-1'));
        setSurface('all');
        const url = new URL(window.location.href);
        url.searchParams.delete('q');
        window.history.replaceState(null, '', url);
      }});

      surfBtns.forEach(btn => {{
        btn.addEventListener('click', () => setSurface(btn.dataset.surface || 'all'));
      }});

      document.querySelectorAll('[data-shortcut-surface]').forEach(el => {{
        el.addEventListener('click', () => {{
          setSurface(el.getAttribute('data-shortcut-surface') || 'all');
        }});
      }});

      tierBtns.forEach(btn => {{
        btn.addEventListener('click', () => {{
          tierBtns.forEach(b => b.classList.remove('ring-2', 'ring-primary', 'ring-offset-1'));
          if ((btn.dataset.tier || 'all') !== 'all') {{
            btn.classList.add('ring-2', 'ring-primary', 'ring-offset-1');
          }}
          activeTier = btn.dataset.tier || 'all';
          applyFilters();
        }});
      }});

      document.querySelectorAll('[data-tier-jump]').forEach(card => {{
        card.addEventListener('click', () => {{
          const targetTier = card.getAttribute('data-tier-jump') || 'all';
          const nextTier = (activeTier === targetTier) ? 'all' : targetTier;
          const matchingBtn = tierBtns.find(b => (b.dataset.tier || 'all') === nextTier);
          if (matchingBtn) matchingBtn.click();
          const finderEl = document.getElementById('finder-window');
          if (finderEl && nextTier !== 'all') {{
            finderEl.scrollIntoView({{ behavior: 'smooth', block: 'start' }});
          }}
        }});
      }});

      const activeViewCls = 'w-7 h-7 rounded bg-surface text-ink shadow-2xs flex items-center justify-center cursor-pointer';
      const idleViewCls = 'w-7 h-7 rounded text-ink-muted hover:text-ink flex items-center justify-center cursor-pointer';

      gridBtn?.addEventListener('click', () => {{
        gridBtn.className = activeViewCls;
        listBtn.className = idleViewCls;
        grids.forEach(g => {{ g.className = 'plugin-grid grid grid-cols-1 md:grid-cols-2 gap-4'; }});
      }});

      listBtn?.addEventListener('click', () => {{
        listBtn.className = activeViewCls;
        gridBtn.className = idleViewCls;
        grids.forEach(g => {{ g.className = 'plugin-grid grid grid-cols-1 gap-3'; }});
      }});

      window.addEventListener('keydown', (e) => {{
        if (((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') || (e.key === '/' && !['INPUT', 'TEXTAREA'].includes(document.activeElement?.tagName || ''))) {{
          e.preventDefault();
          searchInput.focus();
          searchInput.select();
        }} else if (e.key === 'Escape' && document.activeElement === searchInput && searchInput.value) {{
          searchInput.value = '';
          searchInput.dispatchEvent(new Event('input'));
        }}
      }});

      document.addEventListener('click', (e) => {{
        const btn = e.target.closest('.copy-trigger');
        if (!btn) return;
        const text = btn.dataset.copy || '';
        if (!navigator.clipboard) return;
        navigator.clipboard.writeText(text).then(() => {{
          const prev = btn.innerHTML;
          btn.innerHTML = `<span class="material-symbols-outlined text-[14px]">check</span><span class="text-[11px] font-bold ml-0.5">${{copiedLabel}}</span>`;
          setTimeout(() => {{ btn.innerHTML = prev; }}, 1500);
        }});
      }});

      submitForm?.addEventListener('submit', (e) => {{
        e.preventDefault();
        const repoVal = (submitInput?.value || '').trim();
        const issueUrl = new URL('{REPO_URL}/issues/new');
        issueUrl.searchParams.set('template', 'submit-plugin.yml');
        if (repoVal) issueUrl.searchParams.set('title', `[Plugin]: ${{repoVal.replace(/^https?:\\/\\/github\\.com\\//, '')}}`);
        window.open(issueUrl.toString(), '_blank', 'noopener');
      }});

      const activeNavCls = 'nav-cat-link flex items-center justify-between gap-2 px-3 py-2 rounded-lg border bg-primary-tint border-primary/40 text-primary-ink font-semibold shadow-2xs transition-all';
      const idleNavCls = 'nav-cat-link flex items-center justify-between gap-2 px-3 py-2 rounded-lg border border-transparent text-ink-muted hover:text-ink hover:bg-surface font-medium transition-all';

      function syncRail() {{
        const vis = sections.filter(s => s.style.display !== 'none');
        if (!vis.length) return;
        let current = vis[0].dataset.section;
        for (const s of vis) {{
          if (s.getBoundingClientRect().top <= 130) current = s.dataset.section;
          else break;
        }}
        navLinks.forEach(a => {{
          a.className = (a.dataset.target === current) ? activeNavCls : idleNavCls;
        }});
      }}
      window.addEventListener('scroll', syncRail, {{ passive: true }});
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
        f"> Curated, security-audited bilingual directory of {len(items)}+ open-source plugins, UI Sidecars, interactive MCP Apps, macOS/Desktop HUDs, CLI statuslines, SKILL.md suites, and official Marketplace extensions for Google Antigravity (`agy` CLI & Antigravity 2.0 Desktop/IDE).",
        "",
        f"- Canonical Repository: {REPO_URL}",
        f"- Security Policy & 5-Tier Trust Spec (S000-S005 / A001-A008): {REPO_URL}/blob/main/SECURITY.md",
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
  <rect width="64" height="64" rx="14" fill="#00685F"/>
  <rect x="6" y="6" width="52" height="52" rx="10" fill="#FFFEF9" stroke="#171D1C" stroke-width="2.5"/>
  <rect x="6" y="6" width="52" height="14" rx="8" fill="#E4E9E7"/>
  <circle cx="15" cy="13" r="3" fill="#E15B64"/>
  <circle cx="24" cy="13" r="3" fill="#F7CB46"/>
  <circle cx="33" cy="13" r="3" fill="#35C664"/>
  <path d="M22 46 L32 26 L42 46 M25.5 41 L38.5 41" fill="none" stroke="#00685F" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Stitch #14 Retro Desktop OS static directory for GitHub Pages")
    parser.add_argument("--out", default=str(ROOT / "dist"), help="Output directory (default: dist)")
    parser.add_argument(
        "--site-url",
        default=os.environ.get("SITE_URL", DEFAULT_SITE_URL),
        help="Public base URL without trailing slash",
    )
    parser.add_argument(
        "--google-site-verification",
        default=os.environ.get("GOOGLE_SITE_VERIFICATION", DEFAULT_GSC_TOKEN).strip() or DEFAULT_GSC_TOKEN,
        help="Google Search Console verification token",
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
        f"Built Stitch #14 Retro Desktop OS static site in {out_dir}: EN={len(en_items)} entries, "
        f"ZH={len(zh_items)} entries, sitemap.xml + robots.txt + llms.txt ready ({site_url}/)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
