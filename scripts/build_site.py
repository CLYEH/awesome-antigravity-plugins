#!/usr/bin/env python3
"""Google Stitch (Chromatic Daylight + Deep Space Dark) bilingual SEO static site generator.

Built from the cloud-synthesized Google Stitch `Chromatic Daylight` design system & HTML layout:
  - Luminous pearl-alabaster (#F8FAFC) default canvas with pastel multi-bloom aurora mesh
    (plus instant 1-click toggle to Stitch Deep Space Dark mode via Tailwind `dark:` classes)
  - Sticky frosted-glass header, Command-K (⌘K / /) search bar, capability pills & Trust Tier chips
  - 4 colorful Bento registry stat cards + 3 Featured Native Workbenches spotlight cards
  - 12-column workspace: 3-col sticky category rail (with colored Material Symbols & Submit CTA card)
    + spacious 9-col 2-column Bento plugin cards with GitHub avatars / gradient squircle icons,
    semantic pastel capability micro-tags, and one-click Catalog ID / git clone copy actions
  - Dual-card Developer Quickstart featuring a contrasted #0F172A macOS traffic-light terminal
  - Full Google SEO pre-rendering: 194 items in static HTML, JSON-LD (@graph), hreflang, sitemap.xml,
    robots.txt, llms.txt, and Google Search Console verification tag support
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
        "icon_name": "verified",
        "en": "Verified",
        "en_chip": "Official Verified",
        "en_full": "First-party Google & verified Marketplace partner extension",
        "zh": "官方认证",
        "zh_chip": "官方与伙伴认证",
        "zh_full": "Google 官方及内置市场认证合作伙伴扩展",
        "badge_cls": "bg-emerald-50 text-emerald-700 border-emerald-200/80 dark:bg-emerald-500/10 dark:text-emerald-300 dark:border-emerald-500/25",
        "chip_cls": "bg-emerald-50 text-emerald-700 border-emerald-200/80 hover:bg-emerald-100/70 dark:bg-emerald-500/10 dark:text-emerald-300 dark:border-emerald-500/25",
        "icon_cls": "text-emerald-600 dark:text-emerald-400",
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
        "badge_cls": "bg-sky-50 text-sky-700 border-sky-200/80 dark:bg-sky-500/10 dark:text-sky-300 dark:border-sky-500/25",
        "chip_cls": "bg-sky-50 text-sky-700 border-sky-200/80 hover:bg-sky-100/70 dark:bg-sky-500/10 dark:text-sky-300 dark:border-sky-500/25",
        "icon_cls": "text-sky-600 dark:text-sky-400",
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
        "badge_cls": "bg-amber-50 text-amber-800 border-amber-200/80 dark:bg-amber-500/10 dark:text-amber-300 dark:border-amber-500/25",
        "chip_cls": "bg-amber-50 text-amber-800 border-amber-200/80 hover:bg-amber-100/70 dark:bg-amber-500/10 dark:text-amber-300 dark:border-amber-500/25",
        "icon_cls": "text-amber-600 dark:text-amber-400",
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
        "badge_cls": "bg-rose-50 text-rose-700 border-rose-200/80 dark:bg-rose-500/10 dark:text-rose-300 dark:border-rose-500/25",
        "chip_cls": "bg-rose-50 text-rose-700 border-rose-200/80 hover:bg-rose-100/70 dark:bg-rose-500/10 dark:text-rose-300 dark:border-rose-500/25",
        "icon_cls": "text-rose-600 dark:text-rose-400",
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
        "badge_cls": "bg-red-50 text-red-700 border-red-200/80 dark:bg-red-500/10 dark:text-red-300 dark:border-red-500/25",
        "chip_cls": "bg-red-50 text-red-700 border-red-200/80 dark:bg-red-500/10 dark:text-red-300",
        "icon_cls": "text-red-600 dark:text-red-400",
    },
}

CATEGORY_THEMES = [
    {
        "icon": "view_sidebar",
        "dot": "bg-indigo-600 dark:bg-indigo-400",
        "icon_cls": "text-indigo-600 dark:text-indigo-400",
        "emblem_cls": "bg-indigo-50 text-indigo-600 border-indigo-200/70 dark:bg-indigo-500/15 dark:text-indigo-300 dark:border-indigo-500/30",
        "active_cls": "bg-indigo-50/90 border-indigo-200/80 text-indigo-950 dark:bg-indigo-500/15 dark:border-indigo-500/30 dark:text-white",
    },
    {
        "icon": "vital_signs",
        "dot": "bg-emerald-600 dark:bg-emerald-400",
        "icon_cls": "text-emerald-600 dark:text-emerald-400",
        "emblem_cls": "bg-emerald-50 text-emerald-600 border-emerald-200/70 dark:bg-emerald-500/15 dark:text-emerald-300 dark:border-emerald-500/30",
        "active_cls": "bg-emerald-50/90 border-emerald-200/80 text-emerald-950 dark:bg-emerald-500/15 dark:border-emerald-500/30 dark:text-white",
    },
    {
        "icon": "bolt",
        "dot": "bg-violet-600 dark:bg-violet-400",
        "icon_cls": "text-violet-600 dark:text-violet-400",
        "emblem_cls": "bg-violet-50 text-violet-600 border-violet-200/70 dark:bg-violet-500/15 dark:text-violet-300 dark:border-violet-500/30",
        "active_cls": "bg-violet-50/90 border-violet-200/80 text-violet-950 dark:bg-violet-500/15 dark:border-violet-500/30 dark:text-white",
    },
    {
        "icon": "public",
        "dot": "bg-rose-600 dark:bg-rose-400",
        "icon_cls": "text-rose-600 dark:text-rose-400",
        "emblem_cls": "bg-rose-50 text-rose-600 border-rose-200/70 dark:bg-rose-500/15 dark:text-rose-300 dark:border-rose-500/30",
        "active_cls": "bg-rose-50/90 border-rose-200/80 text-rose-950 dark:bg-rose-500/15 dark:border-rose-500/30 dark:text-white",
    },
    {
        "icon": "hub",
        "dot": "bg-sky-600 dark:bg-sky-400",
        "icon_cls": "text-sky-600 dark:text-sky-400",
        "emblem_cls": "bg-sky-50 text-sky-600 border-sky-200/70 dark:bg-sky-500/15 dark:text-sky-300 dark:border-sky-500/30",
        "active_cls": "bg-sky-50/90 border-sky-200/80 text-sky-950 dark:bg-sky-500/15 dark:border-sky-500/30 dark:text-white",
    },
    {
        "icon": "verified",
        "dot": "bg-teal-600 dark:bg-teal-400",
        "icon_cls": "text-teal-600 dark:text-teal-400",
        "emblem_cls": "bg-teal-50 text-teal-600 border-teal-200/70 dark:bg-teal-500/15 dark:text-teal-300 dark:border-teal-500/30",
        "active_cls": "bg-teal-50/90 border-teal-200/80 text-teal-950 dark:bg-teal-500/15 dark:border-teal-500/30 dark:text-white",
    },
    {
        "icon": "deployed_code",
        "dot": "bg-blue-600 dark:bg-blue-400",
        "icon_cls": "text-blue-600 dark:text-blue-400",
        "emblem_cls": "bg-blue-50 text-blue-600 border-blue-200/70 dark:bg-blue-500/15 dark:text-blue-300 dark:border-blue-500/30",
        "active_cls": "bg-blue-50/90 border-blue-200/80 text-blue-950 dark:bg-blue-500/15 dark:border-blue-500/30 dark:text-white",
    },
    {
        "icon": "layers",
        "dot": "bg-amber-600 dark:bg-amber-400",
        "icon_cls": "text-amber-600 dark:text-amber-400",
        "emblem_cls": "bg-amber-50 text-amber-700 border-amber-200/70 dark:bg-amber-500/15 dark:text-amber-300 dark:border-amber-500/30",
        "active_cls": "bg-amber-50/90 border-amber-200/80 text-amber-950 dark:bg-amber-500/15 dark:border-amber-500/30 dark:text-white",
    },
    {
        "icon": "palette",
        "dot": "bg-fuchsia-600 dark:bg-fuchsia-400",
        "icon_cls": "text-fuchsia-600 dark:text-fuchsia-400",
        "emblem_cls": "bg-fuchsia-50 text-fuchsia-600 border-fuchsia-200/70 dark:bg-fuchsia-500/15 dark:text-fuchsia-300 dark:border-fuchsia-500/30",
        "active_cls": "bg-fuchsia-50/90 border-fuchsia-200/80 text-fuchsia-950 dark:bg-fuchsia-500/15 dark:border-fuchsia-500/30 dark:text-white",
    },
    {
        "icon": "radar",
        "dot": "bg-cyan-600 dark:bg-cyan-400",
        "icon_cls": "text-cyan-600 dark:text-cyan-400",
        "emblem_cls": "bg-cyan-50 text-cyan-700 border-cyan-200/70 dark:bg-cyan-500/15 dark:text-cyan-300 dark:border-cyan-500/30",
        "active_cls": "bg-cyan-50/90 border-cyan-200/80 text-cyan-950 dark:bg-cyan-500/15 dark:border-cyan-500/30 dark:text-white",
    },
]

SQUIRCLE_GRADIENTS = [
    ("from-indigo-500 to-blue-600", "shadow-indigo-500/20", "widgets"),
    ("from-emerald-500 to-teal-500", "shadow-emerald-500/20", "monitoring"),
    ("from-violet-500 to-purple-600", "shadow-violet-500/20", "auto_awesome"),
    ("from-sky-500 to-cyan-600", "shadow-sky-500/20", "terminal"),
    ("from-rose-500 to-pink-600", "shadow-rose-500/20", "extension"),
    ("from-amber-500 to-orange-600", "shadow-amber-500/20", "bolt"),
    ("from-blue-500 to-indigo-600", "shadow-blue-500/20", "hub"),
    ("from-fuchsia-500 to-purple-600", "shadow-fuchsia-500/20", "layers"),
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
            '<code class="font-mono text-[11px] px-1.5 py-0.5 rounded bg-indigo-50/80 text-indigo-700 border border-indigo-200/60 '
            'dark:bg-slate-800 dark:text-indigo-300 dark:border-slate-700">'
            f"{html.escape(m.group(1))}</code>"
        )

    def repl_link(m: re.Match[str]) -> str:
        label = html.escape(m.group(1))
        url = html.escape(m.group(2), quote=True)
        return save_token(
            f'<a class="text-indigo-600 dark:text-indigo-400 font-medium hover:underline" href="{url}" target="_blank" rel="noopener">{label}</a>'
        )

    def repl_bold(m: re.Match[str]) -> str:
        return save_token(f'<strong class="font-semibold text-slate-900 dark:text-white">{html.escape(m.group(1))}</strong>')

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
        return "bg-indigo-50 border-indigo-200/70 text-indigo-700 dark:bg-indigo-500/12 dark:border-indigo-500/25 dark:text-indigo-300"
    if any(k in low for k in ("mcp", "acp", "bridge", "server", "harness", "↔")):
        return "bg-purple-50 border-purple-200/70 text-purple-700 dark:bg-purple-500/12 dark:border-purple-500/25 dark:text-purple-300"
    if any(k in low for k in ("skill", "subagent", "rules", "swarm", "sdd", "agent", "精选", "official")):
        return "bg-emerald-50 border-emerald-200/70 text-emerald-700 dark:bg-emerald-500/12 dark:border-emerald-500/25 dark:text-emerald-300"
    if any(k in low for k in ("hud", "statusline", "hook", "cli", "tui", "tray", "tracker")):
        return "bg-amber-50 border-amber-200/70 text-amber-800 dark:bg-amber-500/12 dark:border-amber-500/25 dark:text-amber-300"
    if any(k in low for k in ("zh-", "pt-", "rtl", "theme", "companion", "pet", "partner")):
        return "bg-rose-50 border-rose-200/70 text-rose-700 dark:bg-rose-500/12 dark:border-rose-500/25 dark:text-rose-300"
    return "bg-sky-50 border-sky-200/70 text-sky-700 dark:bg-sky-500/12 dark:border-sky-500/25 dark:text-sky-300"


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


def render_app_icon(item: dict, seq: int) -> str:
    grad, shadow, mat_icon = SQUIRCLE_GRADIENTS[seq % len(SQUIRCLE_GRADIENTS)]
    owner = item["owner"]
    fallback_div = (
        f'<div class="w-11 h-11 rounded-xl bg-gradient-to-tr {grad} flex items-center justify-center shadow-md {shadow} shrink-0"'
        f'{" style=\"display:none\"" if owner else ""}>'
        f'<span class="material-symbols-outlined text-white text-[22px]">{mat_icon}</span>'
        f"</div>"
    )
    if owner:
        avatar_url = f"https://github.com/{html.escape(owner, quote=True)}.png?size=88"
        return (
            f'<div class="w-11 h-11 rounded-xl overflow-hidden border border-slate-200/80 dark:border-slate-700/80 bg-white dark:bg-slate-800 shadow-xs shrink-0 flex items-center justify-center">'
            f'<img src="{avatar_url}" alt="" width="44" height="44" loading="lazy" decoding="async" class="w-full h-full object-cover" '
            f'onerror="this.parentElement.style.display=\'none\';this.parentElement.nextElementSibling.style.display=\'flex\'" />'
            f"</div>{fallback_div}"
        )
    return fallback_div


def render_spotlight_section(items: list[dict], is_zh: bool, copy_done: str) -> str:
    # Pick 3 iconic native workbenches from our real catalog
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
        (
            "from-indigo-50/90 via-blue-50/40 to-transparent dark:from-indigo-500/15 dark:via-blue-500/5",
            "from-indigo-600 to-blue-500 shadow-indigo-500/25",
            "dock_to_bottom",
            "text-indigo-600 dark:text-indigo-400",
        ),
        (
            "from-sky-50/90 via-teal-50/40 to-transparent dark:from-sky-500/15 dark:via-teal-500/5",
            "from-sky-500 to-teal-500 shadow-sky-500/25",
            "splitscreen_left",
            "text-sky-600 dark:text-sky-400",
        ),
        (
            "from-rose-50/90 via-purple-50/40 to-transparent dark:from-rose-500/15 dark:via-purple-500/5",
            "from-rose-500 to-violet-600 shadow-rose-500/25",
            "api",
            "text-rose-600 dark:text-rose-400",
        ),
    ]

    heading = "精选原生工作台与灵动岛套件" if is_zh else "Featured Native Workbenches"
    eyebrow = "BUILT FOR ANTIGRAVITY 2.0" if not is_zh else "ANTIGRAVITY 2.0 原生桌面增强"
    open_lbl = "打开仓库" if is_zh else "Open Repo"

    cards: list[str] = []
    for idx, it in enumerate(picked):
        wash, sq_grad, mat_ic, sub_color = styles[idx % 3]
        tmeta = TIER_META[it["icon"]]
        tlabel = tmeta["zh"] if is_zh else tmeta["en"]
        clone_cmd = f"git clone {it['url']}.git"
        short_cmd = f"git clone {it['repo_name'] or it['subtitle']}"

        cards.append(
            f'<div class="relative rounded-2xl p-6 bg-white dark:bg-[#11192D] border border-slate-200/90 dark:border-slate-800 shadow-md hover:shadow-xl hover:-translate-y-1 transition-all duration-300 flex flex-col justify-between overflow-hidden">'
            f'<div class="absolute top-0 left-0 right-0 h-32 bg-gradient-to-b {wash} pointer-events-none"></div>'
            f'<div class="relative z-10">'
            f'<div class="flex items-center justify-between mb-4">'
            f'<div class="w-12 h-12 rounded-xl bg-gradient-to-tr {sq_grad} flex items-center justify-center shadow-md">'
            f'<span class="material-symbols-outlined text-white text-2xl">{mat_ic}</span>'
            f"</div>"
            f'<span class="px-2.5 py-1 rounded-full text-[11px] font-semibold border {tmeta["badge_cls"]} flex items-center gap-1">'
            f'<span class="material-symbols-outlined text-[13px] {tmeta["icon_cls"]}">{tmeta["icon_name"]}</span> {html.escape(tlabel)}'
            f"</span>"
            f"</div>"
            f'<h3 class="text-lg font-headline font-bold text-slate-900 dark:text-white mb-1">'
            f'<a href="{html.escape(it["url"], quote=True)}" target="_blank" rel="noopener" class="inline-flex items-center gap-1.5 hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors">'
            f'{html.escape(it["name"])}'
            f'<span class="material-symbols-outlined text-slate-400 text-[16px]">open_in_new</span>'
            f"</a></h3>"
            f'<p class="text-xs font-mono font-semibold {sub_color} mb-3">{html.escape(it["subtitle"])}</p>'
            f'<p class="text-xs text-slate-600 dark:text-slate-300 leading-relaxed mb-4">{it["desc_html"]}</p>'
            f"</div>"
            f'<div class="pt-4 border-t border-slate-100 dark:border-slate-800/80 flex items-center justify-between gap-2 relative z-10">'
            f'<button type="button" class="copy-trigger inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200/80 dark:bg-slate-800/90 dark:hover:bg-slate-700 text-xs font-mono text-slate-800 dark:text-slate-200 transition-all border border-slate-200/60 dark:border-slate-700 min-w-0" data-copy="{html.escape(clone_cmd, quote=True)}">'
            f'<span class="material-symbols-outlined text-[14px] text-slate-500 dark:text-slate-400 shrink-0">content_copy</span>'
            f'<span class="truncate max-w-[185px]">{html.escape(short_cmd)}</span>'
            f"</button>"
            f'<a href="{html.escape(it["url"], quote=True)}" target="_blank" rel="noopener" class="text-xs font-semibold text-indigo-600 dark:text-indigo-400 hover:underline shrink-0">{open_lbl} →</a>'
            f"</div>"
            f"</div>"
        )

    return (
        f'<section id="spotlight-section" class="mt-14">'
        f'<div class="flex items-center justify-between mb-5 flex-wrap gap-2">'
        f'<div class="flex items-center gap-2.5">'
        f'<span class="material-symbols-outlined text-amber-500 text-[24px]" style="font-variation-settings: \'FILL\' 1;">stars</span>'
        f'<h2 class="text-xl font-headline font-bold text-slate-900 dark:text-white tracking-tight">{html.escape(heading)}</h2>'
        f"</div>"
        f'<span class="text-xs font-mono font-semibold text-slate-400 dark:text-slate-500">{html.escape(eyebrow)}</span>'
        f"</div>"
        f'<div class="grid grid-cols-1 md:grid-cols-3 gap-6">{"".join(cards)}</div>'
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
        nav_explore = "浏览全部"
        nav_mkt = "官方市场"
        nav_cats = "分类导航"
        nav_quick = "快速安装"
        submit_cta = "提交插件"
        star_cta = "Star"
        status_pill = f"已收录 {total} 款扩展 · 每小时 PR 自动巡检 · 每日安全扫描"
        hero_h1 = (
            '用社区与官方精选插件全面强化 '
            '<span class="text-transparent bg-clip-text bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 '
            'dark:from-indigo-400 dark:via-purple-400 dark:to-pink-400">Google Antigravity</span>'
        )
        hero_sub = (
            '面向 <strong class="font-semibold text-slate-900 dark:text-white">Antigravity 2.0 Desktop / IDE</strong> 与 '
            '<code class="font-mono text-xs px-2 py-0.5 rounded-md bg-indigo-50 border border-indigo-200/60 text-indigo-700 font-semibold '
            'dark:bg-indigo-500/15 dark:border-indigo-500/30 dark:text-indigo-300">plugin.json</code> 生态的双语检索站——'
            "一站发现右侧辅助栏 Sidecar、交互式 MCP App、macOS 灵动岛 HUD、CLI 状态栏与智能体技能。"
        )
        search_ph = f"搜索 {total} 款插件名称、功能关键词、作者或 Catalog ID（按 ⌘K 聚焦）…"
        surface_pills = [
            ("all", f"全部扩展 ({total})"),
            ("sidecar", f"辅助栏 Sidecar ({surf_counts['sidecar']})"),
            ("mcp", f"MCP 应用与服务 ({surf_counts['mcp']})"),
            ("hud", f"灵动岛 HUD 与状态栏 ({surf_counts['hud']})"),
            ("skills", f"Skills 与智能体 ({surf_counts['skills']})"),
            ("marketplace", f"官方应用市场 ({mkt_count})"),
            ("themes", f"主题与多语言 ({surf_counts['themes']})"),
        ]
        trust_label = "安全边界:"
        trust_all = "全部等级"
        stat_cards = [
            ("实时索引库", str(total), "每小时自动校验双语条目同步", "database", "from-indigo-500 to-indigo-600", "bg-indigo-50 text-indigo-600 border-indigo-100 dark:bg-indigo-500/15 dark:text-indigo-300 dark:border-indigo-500/30", True),
            ("开源社区仓库", str(comm_count), "MIT / Apache-2.0 等开放源码审计", "code", "from-emerald-500 to-teal-500", "bg-emerald-50 text-emerald-600 border-emerald-100 dark:bg-emerald-500/15 dark:text-emerald-300 dark:border-emerald-500/30", False),
            ("官方与伙伴扩展", str(mkt_count), "内置应用市场一键搜索 Catalog ID 安装", "verified_user", "from-sky-500 to-blue-600", "bg-sky-50 text-sky-600 border-sky-100 dark:bg-sky-500/15 dark:text-sky-300 dark:border-sky-500/30", False),
            ("生态技术分类", str(cat_total), "覆盖桌面 HUD、MCP App 到多智能体编排", "category", "from-rose-500 to-pink-500", "bg-rose-50 text-rose-600 border-rose-100 dark:bg-rose-500/15 dark:text-rose-300 dark:border-rose-500/30", False),
        ]
        rail_heading = "生态分类导航"
        showing_tpl = "当前匹配 {n} 款扩展"
        cta_box_title = "提交你的开源插件"
        cta_box_desc = "开发了 Antigravity Sidecar、MCP App、HUD 或技能包？提交 Issue 或 PR 即可纳入每日自动巡检索引。"
        cta_box_btn = "立即提交收录"
        empty_title = "未找到匹配的扩展"
        empty_desc = "请尝试更换关键词，或点击下方按钮重置当前的分类与安全等级筛选。"
        reset_lbl = "重置所有筛选"
        copy_done = "已复制!"
        source_lbl = "源码 ↗"
        repo_lbl = "仓库 ↗"
        qs_title = "30 秒快速安装与 Manifest 指南"
        qs_sub = "通过 Antigravity 2.0 桌面端应用市场一键安装，或使用终端克隆热加载本地开源插件。"
        qs_schema_btn = "查看插件目录规范 →"
        qs_a_title = "方式一：内置应用市场一键安装"
        qs_a_desc = "打开 Antigravity 2.0 桌面端，进入 Customizations → Plugins，直接粘贴任意官方扩展的 Catalog ID："
        qs_b_title = "方式二：终端克隆与 CLI 实时启停"
        qs_b_desc = "将开源社区插件克隆至本机全局目录并一键启用（无需重启客户端）："
        footer_tagline = "面向 Google Antigravity（agy CLI 与 Antigravity 2.0 Desktop/IDE）的双语开源插件、UI Sidecar、MCP App 与智能体技能精选索引。"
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
        nav_explore = "Explore"
        nav_mkt = "Marketplace"
        nav_cats = "Categories"
        nav_quick = "Quickstart Guide"
        submit_cta = "Submit Plugin"
        star_cta = "Star"
        status_pill = f"{total} Curated Extensions · Hourly PR Triage · Daily Security Scan"
        hero_h1 = (
            'Supercharge <span class="text-transparent bg-clip-text bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 '
            'dark:from-indigo-400 dark:via-purple-400 dark:to-pink-400">Google Antigravity</span> with Community &amp; Official Plugins'
        )
        hero_sub = (
            'The curated directory of <code class="font-mono text-xs px-2 py-0.5 rounded-md bg-indigo-50 border border-indigo-200/60 text-indigo-700 font-semibold '
            'dark:bg-indigo-500/15 dark:border-indigo-500/30 dark:text-indigo-300">plugin.json</code> bundles, Aux Pane UI sidecars, '
            "interactive Model Context Protocol (MCP) apps, macOS Dynamic Island HUDs, and verified AI Agent skills."
        )
        search_ph = f"Search {total} plugins by name, tag, author, or Catalog ID (Press ⌘K)..."
        surface_pills = [
            ("all", f"All Extensions ({total})"),
            ("sidecar", f"UI Sidecars ({surf_counts['sidecar']})"),
            ("mcp", f"MCP Apps ({surf_counts['mcp']})"),
            ("hud", f"Dynamic Island & HUDs ({surf_counts['hud']})"),
            ("skills", f"Skills & Swarm ({surf_counts['skills']})"),
            ("marketplace", f"Official Marketplace ({mkt_count})"),
            ("themes", f"Themes & i18n ({surf_counts['themes']})"),
        ]
        trust_label = "TRUST TIER:"
        trust_all = "All Tiers"
        stat_cards = [
            ("Live Registry", str(total), "Hourly PR parity check & daily audit", "database", "from-indigo-500 to-indigo-600", "bg-indigo-50 text-indigo-600 border-indigo-100 dark:bg-indigo-500/15 dark:text-indigo-300 dark:border-indigo-500/30", True),
            ("Permissive Code", str(comm_count), "Open-source community repositories", "code", "from-emerald-500 to-teal-500", "bg-emerald-50 text-emerald-600 border-emerald-100 dark:bg-emerald-500/15 dark:text-emerald-300 dark:border-emerald-500/30", False),
            ("Marketplace Catalog", str(mkt_count), "Official Google & verified partner bundles", "verified_user", "from-sky-500 to-blue-600", "bg-sky-50 text-sky-600 border-sky-100 dark:bg-sky-500/15 dark:text-sky-300 dark:border-sky-500/30", False),
            ("Ecosystem Scope", str(cat_total), "Categories · CLI statuslines to swarms", "category", "from-rose-500 to-pink-500", "bg-rose-50 text-rose-600 border-rose-100 dark:bg-rose-500/15 dark:text-rose-300 dark:border-rose-500/30", False),
        ]
        rail_heading = "Ecosystem Categories"
        showing_tpl = "Showing {n} extensions"
        cta_box_title = "Submit Your Plugin"
        cta_box_desc = "Built an MCP App, Sidecar, HUD, or Skill suite? Submit a PR or issue to get indexed with daily security checks."
        cta_box_btn = "Publish to Directory"
        empty_title = "No matching extensions found"
        empty_desc = "Try broadening your search terms or reset the active category and trust tier filters."
        reset_lbl = "Reset Filters"
        copy_done = "Copied!"
        source_lbl = "Source ↗"
        repo_lbl = "GitHub ↗"
        qs_title = "Developer Installation & Manifest Quickstart"
        qs_sub = "Get extensions running in under 30 seconds via Antigravity 2.0 Desktop UI or the agy CLI."
        qs_schema_btn = "Plugin Anatomy Guide →"
        qs_a_title = "1-Click Antigravity Marketplace"
        qs_a_desc = "Open Antigravity 2.0 Desktop → Customizations → Plugins, and search by name or paste any Catalog ID:"
        qs_b_title = "Terminal CLI & Git Clone"
        qs_b_desc = "Clone open-source community plugins into ~/.gemini/config/plugins/ and enable live without restarting:"
        footer_tagline = "Community-curated bilingual directory of Google Antigravity plugins, Auxiliary Pane UI sidecars, MCP apps, HUDs, statuslines, and Marketplace extensions."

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

    # Surface Quick-Filter Buttons
    surf_btns_html: list[str] = []
    for idx, (skey, slbl) in enumerate(surface_pills):
        if idx == 0:
            cls = "surf-btn active px-4 py-2 rounded-xl bg-indigo-600 text-white font-semibold whitespace-nowrap shadow-md shadow-indigo-500/20 hover:bg-indigo-700 transition-all"
        else:
            cls = "surf-btn px-4 py-2 rounded-xl bg-white dark:bg-[#11192D] hover:bg-slate-50 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-300 border border-slate-200/80 dark:border-slate-800 font-medium whitespace-nowrap shadow-xs transition-all"
        surf_btns_html.append(
            f'<button type="button" class="{cls}" data-surface="{skey}">{html.escape(slbl)}</button>'
        )

    # Trust Tier Filter Chips
    tier_btns_html = [
        f'<button type="button" class="tier-btn active inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-slate-900 text-white dark:bg-white dark:text-slate-900 border border-slate-900 dark:border-white font-semibold transition-all" data-tier="all">{html.escape(trust_all)}</button>'
    ]
    for icon in ("🛡️", "🟢", "🔵", "🟡"):
        if tier_counts[icon]:
            tm = TIER_META[icon]
            lbl = tm["zh_chip"] if is_zh else tm["en_chip"]
            tier_btns_html.append(
                f'<button type="button" class="tier-btn inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border {tm["chip_cls"]} font-semibold transition-all" data-tier="{tm["key"]}">'
                f'<span class="material-symbols-outlined text-[15px] {tm["icon_cls"]}">{tm["icon_name"]}</span>'
                f"{html.escape(lbl)} <span class=\"font-mono text-[11px] opacity-75\">({tier_counts[icon]})</span>"
                f"</button>"
            )

    # 4 Bento Stat Cards
    stat_cards_html: list[str] = []
    for slbl, sval, ssub, sic, sbar, sbox, is_green in stat_cards:
        sub_html = (
            f'<p class="text-xs text-emerald-600 dark:text-emerald-400 font-semibold mt-1 flex items-center gap-1">'
            f'<span class="material-symbols-outlined text-[14px]">trending_up</span> {html.escape(ssub)}</p>'
            if is_green
            else f'<p class="text-xs text-slate-500 dark:text-slate-400 mt-1 font-medium">{html.escape(ssub)}</p>'
        )
        stat_cards_html.append(
            f'<div class="relative overflow-hidden rounded-2xl bg-white dark:bg-[#11192D] border border-slate-200/90 dark:border-slate-800 p-5 flex flex-col justify-between shadow-sm hover:shadow-md transition-all">'
            f'<div class="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r {sbar}"></div>'
            f'<div class="flex items-center justify-between">'
            f'<span class="text-xs font-mono font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">{html.escape(slbl)}</span>'
            f'<div class="w-8 h-8 rounded-xl border {sbox} flex items-center justify-center">'
            f'<span class="material-symbols-outlined text-[18px]">{sic}</span>'
            f"</div></div>"
            f'<div class="mt-4">'
            f'<div class="text-3xl font-headline font-extrabold text-slate-900 dark:text-white">{html.escape(sval)}</div>'
            f"{sub_html}"
            f"</div></div>"
        )

    spotlight_html = render_spotlight_section(items, is_zh, copy_done)

    # Left Category Rail & Right Plugin Bento Sections
    rail_links_html: list[str] = []
    sections_html: list[str] = []
    item_seq = 0

    for cat_idx, cat in enumerate(categories):
        cat_slug = html.escape(cat["slug"], quote=True)
        ctheme = CATEGORY_THEMES[cat_idx % len(CATEGORY_THEMES)]
        is_first = cat_idx == 0
        rail_base = (
            f"nav-cat-link flex items-center justify-between gap-2 px-3 py-2 rounded-xl border transition-all "
            + (
                f"{ctheme['active_cls']} font-semibold shadow-xs"
                if is_first
                else "border-transparent text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100/80 dark:hover:bg-slate-800/60 font-medium"
            )
        )
        rail_links_html.append(
            f'<a class="{rail_base}" href="#{cat_slug}" data-target="{cat_slug}" data-active-cls="{ctheme["active_cls"]}">'
            f'<span class="flex items-center gap-2.5 min-w-0">'
            f'<span class="material-symbols-outlined text-[18px] {ctheme["icon_cls"]} shrink-0">{ctheme["icon"]}</span>'
            f'<span class="leading-snug">{html.escape(cat["title"])}</span>'
            f"</span>"
            f'<span class="nav-cat-cnt px-2 py-0.5 rounded-full text-[10px] font-mono font-semibold bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 shrink-0" data-cat-count="{cat_slug}">{cat["count"]}</span>'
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
                    f'<span class="px-2 py-0.5 rounded-md border text-[10px] font-mono font-medium {tag_pill_classes(t)}">{html.escape(t)}</span>'
                    for t in it["micro_tags"][:3]
                )

                if it["kind"] == "marketplace":
                    cid_esc = html.escape(it["catalog_id"])
                    title_el = (
                        f'<a href="{html.escape(it["repo_url"], quote=True)}" target="_blank" rel="noopener" class="inline-flex items-center gap-1 hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors">'
                        f'{html.escape(it["name"])}'
                        f'<span class="material-symbols-outlined text-slate-400 text-[14px]">open_in_new</span></a>'
                        if it["repo_url"]
                        else html.escape(it["name"])
                    )
                    right_link = (
                        f'<a href="{html.escape(it["repo_url"], quote=True)}" target="_blank" rel="noopener" class="text-xs font-mono font-semibold text-indigo-600 dark:text-indigo-400 hover:underline shrink-0">{source_lbl}</a>'
                        if it["repo_url"]
                        else '<span class="text-[11px] font-mono text-slate-400 dark:text-slate-500 shrink-0">Marketplace</span>'
                    )
                    foot_cmd_btn = (
                        f'<button type="button" class="copy-trigger inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200/80 dark:bg-slate-800/90 dark:hover:bg-slate-700 text-xs font-mono text-slate-800 dark:text-slate-200 border border-slate-200/60 dark:border-slate-700 transition-all min-w-0" data-copy="{cid_esc}" title="{cid_esc}">'
                        f'<span class="material-symbols-outlined text-[13px] text-indigo-600 dark:text-indigo-400 shrink-0">content_copy</span>'
                        f'<span class="truncate max-w-[250px]">{cid_esc}</span>'
                        f"</button>"
                    )
                else:
                    title_el = (
                        f'<a href="{html.escape(it["url"], quote=True)}" target="_blank" rel="noopener" class="inline-flex items-center gap-1 hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors">'
                        f'{html.escape(it["name"])}'
                        f'<span class="material-symbols-outlined text-slate-400 text-[14px]">open_in_new</span></a>'
                    )
                    clone_cmd = (
                        f"git clone {it['repo_url']}.git"
                        if it["repo_url"] and it["repo_url"].startswith("https://github.com/")
                        else it["url"]
                    )
                    btn_label = (
                        f"git clone {it['repo_name']}"
                        if it["repo_name"] and it["repo_url"].startswith("https://github.com/")
                        else it["subtitle"]
                    )
                    foot_cmd_btn = (
                        f'<button type="button" class="copy-trigger inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200/80 dark:bg-slate-800/90 dark:hover:bg-slate-700 text-xs font-mono text-slate-800 dark:text-slate-200 border border-slate-200/60 dark:border-slate-700 transition-all min-w-0" data-copy="{html.escape(clone_cmd, quote=True)}" title="{html.escape(clone_cmd, quote=True)}">'
                        f'<span class="material-symbols-outlined text-[13px] text-slate-500 dark:text-slate-400 shrink-0">terminal</span>'
                        f'<span class="truncate max-w-[235px]">{html.escape(btn_label)}</span>'
                        f"</button>"
                    )
                    right_link = (
                        f'<a href="{html.escape(it["url"], quote=True)}" target="_blank" rel="noopener" class="text-xs font-mono font-semibold text-slate-500 dark:text-slate-400 hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors shrink-0">{repo_lbl}</a>'
                    )

                cards_html.append(
                    f'<article id="item-{item_seq}" class="plugin-card rounded-2xl bg-white dark:bg-[#11192D] border border-slate-200/90 dark:border-slate-800 p-5 shadow-xs hover:shadow-lg hover:border-slate-300 dark:hover:border-slate-700 hover:-translate-y-0.5 transition-all flex flex-col justify-between group" '
                    f'data-tier="{it["tier_key"]}" data-surfaces="{html.escape(surfaces_attr, quote=True)}" data-search="{html.escape(search_blob, quote=True)}">'
                    f"<div>"
                    f'<div class="flex items-start justify-between gap-3 mb-3">'
                    f'<div class="flex items-center gap-3 min-w-0">'
                    f"{icon_html}"
                    f'<div class="min-w-0">'
                    f'<h4 class="text-sm font-headline font-bold text-slate-900 dark:text-white leading-snug">{title_el}</h4>'
                    f'<div class="font-mono text-[11px] text-slate-500 dark:text-slate-400 truncate" title="{html.escape(it["subtitle"], quote=True)}">{html.escape(it["subtitle"])}</div>'
                    f"</div></div>"
                    f'<span class="px-2 py-0.5 rounded-md text-[10px] font-semibold border {tmeta["badge_cls"]} shrink-0 flex items-center gap-1" title="{html.escape(ttooltip, quote=True)}">'
                    f'<span class="material-symbols-outlined text-[12px] {tmeta["icon_cls"]}">{tmeta["icon_name"]}</span>{html.escape(tlabel)}'
                    f"</span>"
                    f"</div>"
                    f'<p class="text-xs text-slate-600 dark:text-slate-300 leading-relaxed mb-3.5">{it["desc_html"]}</p>'
                    f'<div class="flex flex-wrap gap-1.5 mb-4">{micro_pills}</div>'
                    f"</div>"
                    f'<div class="pt-3 border-t border-slate-100 dark:border-slate-800/80 flex items-center justify-between gap-2">'
                    f"{foot_cmd_btn}"
                    f"{right_link}"
                    f"</div>"
                    f"</article>"
                )

            sub_header = (
                f'<div class="flex items-center gap-3 mt-6 mb-3.5">'
                f'<h3 id="{html.escape(grp["slug"], quote=True)}" class="text-xs font-mono font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400 scroll-mt-24">{html.escape(grp["title"])}</h3>'
                f'<div class="h-px flex-1 bg-slate-200/80 dark:bg-slate-800"></div>'
                f"</div>"
                if grp["title"]
                else ""
            )
            group_blocks_html.append(
                f'<div class="group-block">{sub_header}<div class="plugin-grid grid grid-cols-1 md:grid-cols-2 gap-4">{"".join(cards_html)}</div></div>'
            )

        intro_html = (
            f'<p class="text-xs sm:text-sm text-slate-600 dark:text-slate-400 mt-1.5">{render_inline_md(cat["intro"])}</p>'
            if cat["intro"]
            else ""
        )
        sections_html.append(
            f'<section id="{cat_slug}" class="cat-section scroll-mt-24" data-section="{cat_slug}">'
            f'<div class="mb-5 pb-3 border-b border-slate-200/80 dark:border-slate-800">'
            f'<div class="flex items-center gap-3 flex-wrap">'
            f'<div class="w-8 h-8 rounded-xl border {ctheme["emblem_cls"]} flex items-center justify-center shrink-0">'
            f'<span class="material-symbols-outlined text-[18px]">{ctheme["icon"]}</span>'
            f"</div>"
            f'<h2 class="text-xl font-headline font-bold text-slate-900 dark:text-white tracking-tight">{html.escape(cat["title"])}</h2>'
            f'<span class="px-2.5 py-0.5 rounded-full text-[11px] font-mono font-semibold bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300" data-sec-pill="{cat_slug}">{cat["count"]}</span>'
            f"</div>"
            f"{intro_html}"
            f"</div>"
            f'<div class="space-y-6">{"".join(group_blocks_html)}</div>'
            f"</section>"
        )

    en_btn_cls = (
        "px-2.5 py-1 rounded-md text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white transition-colors"
        if is_zh
        else "px-2.5 py-1 rounded-md bg-white dark:bg-slate-800 text-slate-900 dark:text-white shadow-xs"
    )
    zh_btn_cls = (
        "px-2.5 py-1 rounded-md bg-white dark:bg-slate-800 text-slate-900 dark:text-white shadow-xs"
        if is_zh
        else "px-2.5 py-1 rounded-md text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white transition-colors"
    )

    return f"""<!DOCTYPE html>
<html lang="{lang}">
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
  <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet" />

  <script>
    (() => {{
      try {{
        const saved = localStorage.getItem('agy-stitch-theme');
        if (saved === 'dark') document.documentElement.classList.add('dark');
      }} catch (_) {{}}
    }})();
  </script>

  <style>
    html {{ scroll-behavior: smooth; font-family: "Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif; background: #F8FAFC; color: #0F172A; }}
    html.dark {{ background: #090D16; color: #F8FAFC; }}
    body {{ margin: 0; padding: 0; overflow-x: hidden; }}
    .material-symbols-outlined {{ font-variation-settings: 'FILL' 0, 'wght' 500, 'GRAD' 0, 'opsz' 20; user-select: none; line-height: 1; }}
    .scrollbar-none::-webkit-scrollbar {{ display: none; }}
    .scrollbar-none {{ -ms-overflow-style: none; scrollbar-width: none; }}
    html.dark .sun-ic {{ display: inline-block; }}
    html.dark .moon-ic {{ display: none; }}
    html:not(.dark) .sun-ic {{ display: none; }}
    html:not(.dark) .moon-ic {{ display: inline-block; }}
  </style>

  <script src="https://cdn.tailwindcss.com"></script>
  <script>
    tailwind.config = {{
      darkMode: 'class',
      theme: {{
        extend: {{
          colors: {{
            primary: '#4f46e5',
            'primary-focus': '#4338ca',
            secondary: '#8b5cf6',
          }},
          fontFamily: {{
            headline: ['"Plus Jakarta Sans"', '-apple-system', '"PingFang SC"', 'sans-serif'],
            body: ['"Plus Jakarta Sans"', '-apple-system', '"PingFang SC"', 'sans-serif'],
            mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
          }},
          maxWidth: {{
            '8xl': '90rem',
          }}
        }}
      }}
    }};
  </script>

  <script type="application/ld+json">{json_ld}</script>
</head>
<body class="bg-[#F8FAFC] dark:bg-[#090D16] font-body text-slate-900 dark:text-slate-100 min-h-screen selection:bg-indigo-500/20 selection:text-indigo-900 dark:selection:text-white transition-colors duration-200">

  <!-- Sticky Frosted Glass Header (Google Stitch Chromatic Daylight) -->
  <header class="fixed top-0 w-full z-50 bg-white/80 dark:bg-[#090D16]/80 backdrop-blur-xl border-b border-slate-200/80 dark:border-slate-800/80 shadow-[0_1px_8px_rgba(15,23,42,0.03)]">
    <div class="h-16 max-w-8xl mx-auto px-4 sm:px-6 lg:px-10 flex items-center justify-between gap-4">
      <div class="flex items-center gap-6">
        <a class="flex items-center gap-3 group" href="./">
          <div class="w-9 h-9 rounded-xl bg-gradient-to-tr from-indigo-600 via-indigo-500 to-purple-600 p-[1px] flex items-center justify-center shadow-md shadow-indigo-500/20">
            <div class="w-full h-full bg-white dark:bg-[#090D16] rounded-[11px] flex items-center justify-center">
              <span class="material-symbols-outlined text-indigo-600 dark:text-indigo-400 text-[20px] group-hover:rotate-45 transition-transform duration-300">all_inclusive</span>
            </div>
          </div>
          <div class="flex items-center gap-2">
            <span class="text-base font-headline font-extrabold tracking-tight text-slate-900 dark:text-white">
              Antigravity<span class="text-transparent bg-clip-text bg-gradient-to-r from-indigo-600 to-violet-600 dark:from-indigo-400 dark:to-violet-400 font-bold ml-1">Plugins</span>
            </span>
            <span class="hidden sm:inline-block px-2 py-0.5 rounded-full text-[10px] font-mono font-semibold bg-indigo-50 dark:bg-indigo-500/15 text-indigo-700 dark:text-indigo-300 border border-indigo-200/60 dark:border-indigo-500/30 tracking-wide">v2026.11</span>
          </div>
        </a>

        <nav class="hidden xl:flex items-center gap-1 bg-slate-100/90 dark:bg-slate-900/90 border border-slate-200/60 dark:border-slate-800 p-1 rounded-xl">
          <a class="px-3.5 py-1.5 rounded-lg text-xs font-semibold tracking-wide transition-all text-slate-900 dark:text-white bg-white dark:bg-slate-800 shadow-xs" href="#directory-workspace">{html.escape(nav_explore)}</a>
          <a class="px-3.5 py-1.5 rounded-lg text-xs tracking-wide text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-white/70 dark:hover:bg-slate-800/70 transition-all font-medium" href="#{html.escape(mkt_cat_slug, quote=True)}">{html.escape(nav_mkt)}</a>
          <a class="px-3.5 py-1.5 rounded-lg text-xs tracking-wide text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-white/70 dark:hover:bg-slate-800/70 transition-all font-medium" href="#spotlight-section">{html.escape(nav_cats)}</a>
          <a class="px-3.5 py-1.5 rounded-lg text-xs tracking-wide text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-white/70 dark:hover:bg-slate-800/70 transition-all font-medium" href="#quickstart">{html.escape(nav_quick)}</a>
        </nav>
      </div>

      <div class="flex items-center gap-2.5 sm:gap-3">
        <div class="flex items-center bg-slate-100 dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-lg p-0.5 text-[11px] font-mono font-semibold">
          <a href="{"../" if is_zh else "./"}" class="{en_btn_cls}">EN</a>
          <a href="{"./" if is_zh else "./zh/"}" class="{zh_btn_cls}">中文</a>
        </div>

        <button type="button" id="theme-toggle" aria-label="Toggle theme" class="w-8 h-8 rounded-lg bg-slate-100 dark:bg-slate-900 hover:bg-slate-200/70 dark:hover:bg-slate-800 border border-slate-200/60 dark:border-slate-800 flex items-center justify-center text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white transition-all cursor-pointer">
          <span class="material-symbols-outlined text-[18px] moon-ic">dark_mode</span>
          <span class="material-symbols-outlined text-[18px] sun-ic">light_mode</span>
        </button>

        <a class="hidden md:inline-flex items-center justify-center px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800 text-slate-800 dark:text-slate-200 transition-all shadow-xs" href="{REPO_URL}/issues/new?template=submit-plugin.yml" target="_blank" rel="noopener">{html.escape(submit_cta)}</a>

        <a class="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-indigo-600 hover:bg-indigo-700 text-white transition-all shadow-sm shadow-indigo-500/25" href="{REPO_URL}" target="_blank" rel="noopener">
          <span class="material-symbols-outlined text-[16px]" style="font-variation-settings: 'FILL' 1;">star</span>
          <span class="font-headline">{html.escape(star_cta)}</span>
        </a>
      </div>
    </div>
  </header>

  <main class="w-full pt-16 relative min-h-screen">
    <div class="relative w-full overflow-hidden">
      <!-- Pastel Chromatic Daylight Aurora Mesh -->
      <div class="absolute -top-32 left-1/4 w-[750px] h-[480px] bg-gradient-to-br from-sky-200/55 via-indigo-100/55 to-purple-100/45 dark:from-indigo-600/15 dark:via-sky-500/10 dark:to-purple-600/10 rounded-full blur-[110px] pointer-events-none"></div>
      <div class="absolute top-10 right-10 w-[550px] h-[380px] bg-gradient-to-bl from-rose-100/65 via-pink-100/45 to-teal-100/45 dark:from-pink-600/12 dark:via-violet-600/10 dark:to-teal-500/10 rounded-full blur-[100px] pointer-events-none"></div>
      <div class="absolute top-64 left-10 w-[450px] h-[350px] bg-emerald-100/45 dark:bg-emerald-500/8 rounded-full blur-[90px] pointer-events-none"></div>

      <div class="max-w-8xl mx-auto px-4 sm:px-6 lg:px-10 pt-10 pb-12 relative z-10">
        <!-- 1. Editorial Hero & Search Command Bar -->
        <section class="flex flex-col items-start gap-6 max-w-5xl">
          <div class="inline-flex items-center gap-2.5 px-3.5 py-1.5 rounded-full bg-white/90 dark:bg-[#11192D]/90 border border-slate-200/90 dark:border-slate-800 shadow-xs backdrop-blur-md">
            <span class="relative flex h-2 w-2">
              <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
              <span class="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
            </span>
            <span class="text-xs font-mono font-semibold tracking-tight text-slate-700 dark:text-slate-200">{html.escape(status_pill)}</span>
          </div>

          <div class="space-y-4">
            <h1 class="text-4xl sm:text-5xl lg:text-[3.5rem] font-headline font-extrabold tracking-tight text-slate-900 dark:text-white leading-[1.12]">
              {hero_h1}
            </h1>
            <p class="text-base sm:text-lg text-slate-600 dark:text-slate-300 font-normal leading-relaxed max-w-3xl">
              {hero_sub}
            </p>
          </div>

          <!-- Command-K Search Bar -->
          <div class="w-full mt-1 relative">
            <div class="relative flex items-center w-full bg-white dark:bg-[#11192D] rounded-2xl border border-slate-200/90 dark:border-slate-700/90 shadow-lg shadow-slate-200/50 dark:shadow-black/30 focus-within:ring-2 focus-within:ring-indigo-500/30 focus-within:border-indigo-400 transition-all p-2">
              <span class="material-symbols-outlined text-slate-400 ml-3 text-2xl">search</span>
              <input id="registrySearch" type="search" autocomplete="off" placeholder="{html.escape(search_ph, quote=True)}" aria-label="{html.escape(search_ph, quote=True)}" class="w-full bg-transparent px-3.5 py-2.5 text-sm sm:text-base text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none font-body" />
              <button type="button" id="clearSearchBtn" aria-label="Clear search" class="hidden w-7 h-7 mr-1.5 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-500 hover:text-slate-900 dark:hover:text-white items-center justify-center text-sm cursor-pointer">×</button>
              <div class="hidden sm:flex items-center gap-1 mr-2">
                <kbd class="px-2.5 py-1 text-[11px] font-mono font-semibold text-slate-500 dark:text-slate-400 bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-md">⌘</kbd>
                <kbd class="px-2 py-1 text-[11px] font-mono font-semibold text-slate-500 dark:text-slate-400 bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-md">K</kbd>
              </div>
            </div>
          </div>

          <!-- Surface Pills + Trust Tier Chips + Grid/List Switcher -->
          <div class="w-full flex flex-col gap-3.5 mt-1">
            <div id="surfaceFilters" class="flex flex-wrap items-center gap-2 w-full text-xs">
              {"".join(surf_btns_html)}
            </div>

            <div class="flex flex-wrap items-center justify-between gap-3 pt-1">
              <div id="tierFilters" class="flex flex-wrap items-center gap-2 text-xs">
                <span class="text-[11px] font-mono font-semibold text-slate-400 dark:text-slate-500 mr-1">{html.escape(trust_label)}</span>
                {"".join(tier_btns_html)}
              </div>

              <div class="flex items-center bg-slate-100/90 dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 p-1 rounded-xl shadow-xs">
                <button type="button" id="viewGridBtn" aria-label="Grid layout" class="w-8 h-8 rounded-lg bg-white dark:bg-slate-800 text-slate-900 dark:text-white shadow-xs flex items-center justify-center transition-all cursor-pointer">
                  <span class="material-symbols-outlined text-[18px]">grid_view</span>
                </button>
                <button type="button" id="viewListBtn" aria-label="List layout" class="w-8 h-8 rounded-lg text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white flex items-center justify-center transition-all cursor-pointer">
                  <span class="material-symbols-outlined text-[18px]">format_list_bulleted</span>
                </button>
              </div>
            </div>
          </div>
        </section>

        <!-- Bento Stat Cards -->
        <section id="stats-section" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mt-10">
          {"".join(stat_cards_html)}
        </section>

        <!-- 2. Featured Spotlight Row -->
        {spotlight_html}

        <!-- 3. Two-Column Main Directory Workspace -->
        <div id="directory-workspace" class="grid grid-cols-1 lg:grid-cols-12 gap-8 mt-16 items-start scroll-mt-20">
          <!-- Left Sticky Category Rail -->
          <aside class="lg:col-span-3 lg:sticky lg:top-20">
            <div class="bg-white dark:bg-[#11192D] border border-slate-200/90 dark:border-slate-800 rounded-2xl p-3.5 shadow-sm lg:max-h-[calc(100vh-6rem)] lg:overflow-y-auto scrollbar-none">
              <div class="flex items-center justify-between px-3 py-1.5">
                <h3 class="text-xs font-mono font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500">{html.escape(rail_heading)}</h3>
              </div>
              <p id="resultCounter" class="px-3 pb-2 text-[11px] font-mono text-slate-500 dark:text-slate-400">{html.escape(showing_tpl.replace("{n}", str(total)))}</p>
              <nav class="space-y-1 text-xs">
                {"".join(rail_links_html)}
              </nav>

              <!-- Submit Plugin CTA Card -->
              <div class="mt-5 relative overflow-hidden rounded-2xl bg-gradient-to-br from-indigo-50 via-purple-50 to-pink-50 dark:from-indigo-950/60 dark:via-purple-950/40 dark:to-slate-900 border border-indigo-200/80 dark:border-indigo-500/30 p-4">
                <div class="w-9 h-9 rounded-xl bg-indigo-600 flex items-center justify-center text-white mb-2.5 shadow-md shadow-indigo-500/25">
                  <span class="material-symbols-outlined text-[19px]">add_box</span>
                </div>
                <h4 class="text-sm font-headline font-bold text-slate-900 dark:text-white mb-1">{html.escape(cta_box_title)}</h4>
                <p class="text-xs text-slate-600 dark:text-slate-300 mb-3.5 leading-relaxed">{html.escape(cta_box_desc)}</p>
                <a class="w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold bg-indigo-600 hover:bg-indigo-700 text-white shadow-sm shadow-indigo-500/20 transition-all" href="{REPO_URL}/issues/new?template=submit-plugin.yml" target="_blank" rel="noopener">
                  <span>{html.escape(cta_box_btn)}</span>
                  <span class="material-symbols-outlined text-[14px]">arrow_forward</span>
                </a>
              </div>
            </div>
          </aside>

          <!-- Right Plugin Bento Grid -->
          <div class="lg:col-span-9 space-y-14">
            <div id="emptyState" class="hidden rounded-2xl bg-white dark:bg-[#11192D] border border-dashed border-slate-300 dark:border-slate-700 p-12 text-center">
              <span class="material-symbols-outlined text-4xl text-slate-400 mb-2">search_off</span>
              <h3 class="text-base font-headline font-bold text-slate-900 dark:text-white mb-1">{html.escape(empty_title)}</h3>
              <p class="text-xs text-slate-500 dark:text-slate-400 mb-5">{html.escape(empty_desc)}</p>
              <button type="button" id="resetFiltersBtn" class="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold shadow-sm cursor-pointer">{html.escape(reset_lbl)}</button>
            </div>
            {"".join(sections_html)}
          </div>
        </div>

        <!-- 4. Developer Installation & Manifest Quickstart -->
        <section id="quickstart" class="mt-20 pt-12 border-t border-slate-200/80 dark:border-slate-800 scroll-mt-20">
          <div class="flex items-center justify-between mb-8 flex-wrap gap-3">
            <div>
              <h2 class="text-2xl font-headline font-bold text-slate-900 dark:text-white tracking-tight">{html.escape(qs_title)}</h2>
              <p class="text-sm text-slate-600 dark:text-slate-400 mt-1">{html.escape(qs_sub)}</p>
            </div>
            <a class="px-3.5 py-1.5 rounded-lg bg-white dark:bg-[#11192D] border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800 text-xs font-mono font-semibold text-slate-700 dark:text-slate-200 transition-all shadow-xs" href="{REPO_URL}#quick-install--plugin-anatomy" target="_blank" rel="noopener">
              {html.escape(qs_schema_btn)}
            </a>
          </div>

          <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <!-- Card A: 1-Click Marketplace -->
            <div class="rounded-2xl bg-white dark:bg-[#11192D] border border-slate-200/90 dark:border-slate-800 p-6 shadow-sm flex flex-col justify-between">
              <div>
                <div class="flex items-center gap-2.5 mb-3">
                  <span class="w-6 h-6 rounded-md bg-indigo-50 dark:bg-indigo-500/20 border border-indigo-200 dark:border-indigo-500/30 text-indigo-700 dark:text-indigo-300 flex items-center justify-center text-xs font-bold font-mono">A</span>
                  <h3 class="text-base font-headline font-bold text-slate-900 dark:text-white">{html.escape(qs_a_title)}</h3>
                </div>
                <p class="text-xs text-slate-600 dark:text-slate-300 leading-relaxed mb-5">{html.escape(qs_a_desc)}</p>

                <div class="rounded-xl bg-slate-50 dark:bg-slate-900/90 border border-slate-200/80 dark:border-slate-800 p-4 space-y-3 shadow-inner">
                  <div class="flex items-center justify-between text-xs pb-1">
                    <span class="font-mono text-[11px] font-semibold text-slate-900 dark:text-white">Customizations → Plugins</span>
                    <span class="text-[10px] text-emerald-600 dark:text-emerald-400 flex items-center gap-1 font-mono font-semibold">
                      <span class="w-1.5 h-1.5 rounded-full bg-emerald-500"></span> Verified Catalog
                    </span>
                  </div>
                  <div class="flex items-center gap-2">
                    <input readonly type="text" value="antigravity-plugins-official/plugin/gemini-api" class="w-full bg-white dark:bg-[#11192D] border border-slate-200 dark:border-slate-700 px-3 py-2 rounded-lg text-xs font-mono text-slate-800 dark:text-slate-200 select-all focus:outline-none" />
                    <button type="button" class="copy-trigger px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold rounded-lg shadow-sm transition-all shrink-0 cursor-pointer flex items-center gap-1" data-copy="antigravity-plugins-official/plugin/gemini-api">
                      <span class="material-symbols-outlined text-[14px]">content_copy</span>
                      <span>Copy</span>
                    </button>
                  </div>
                  <div class="flex items-center justify-between text-[11px] text-slate-500 dark:text-slate-400 pt-1">
                    <span>Target: Antigravity 2.0 Desktop &amp; IDE</span>
                    <span class="font-mono text-indigo-600 dark:text-indigo-400 font-medium">62 Official &amp; Partner IDs</span>
                  </div>
                </div>
              </div>
              <div class="mt-6 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                <span>Live toggle with zero client restart</span>
                <a class="text-indigo-600 dark:text-indigo-400 font-semibold hover:underline" href="#{html.escape(mkt_cat_slug, quote=True)}">{html.escape(nav_mkt)} →</a>
              </div>
            </div>

            <!-- Card B: Sleek Contrasted macOS Terminal -->
            <div class="rounded-2xl bg-white dark:bg-[#11192D] border border-slate-200/90 dark:border-slate-800 p-6 shadow-sm flex flex-col justify-between">
              <div>
                <div class="flex items-center gap-2.5 mb-3">
                  <span class="w-6 h-6 rounded-md bg-purple-50 dark:bg-purple-500/20 border border-purple-200 dark:border-purple-500/30 text-purple-700 dark:text-purple-300 flex items-center justify-center text-xs font-bold font-mono">B</span>
                  <h3 class="text-base font-headline font-bold text-slate-900 dark:text-white">{html.escape(qs_b_title)}</h3>
                </div>
                <p class="text-xs text-slate-600 dark:text-slate-300 leading-relaxed mb-4">{html.escape(qs_b_desc)}</p>

                <div class="rounded-xl bg-[#0F172A] border border-slate-800 p-4 font-mono text-xs text-slate-100 overflow-x-auto shadow-xl">
                  <div class="flex items-center justify-between pb-3 mb-3 border-b border-slate-800">
                    <div class="flex items-center gap-1.5">
                      <div class="w-2.5 h-2.5 rounded-full bg-rose-500/85"></div>
                      <div class="w-2.5 h-2.5 rounded-full bg-amber-500/85"></div>
                      <div class="w-2.5 h-2.5 rounded-full bg-emerald-500/85"></div>
                    </div>
                    <span class="text-[10px] text-slate-400 select-none">zsh — ~/.gemini/config/plugins</span>
                    <button type="button" class="copy-trigger p-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 transition-colors cursor-pointer flex items-center gap-1 px-2 text-[11px]" data-copy="git clone https://github.com/biTQ-m/agy-floating-hud.git&#10;cd agy-floating-hud && ./install.sh&#10;agy plugin enable agy-floating-hud">
                      <span class="material-symbols-outlined text-[13px]">content_copy</span>
                      <span>Copy</span>
                    </button>
                  </div>
                  <div class="text-slate-400 select-none"># Clone &amp; install any open-source Antigravity plugin</div>
                  <div class="text-emerald-400 mt-1"><span class="text-indigo-400 select-none font-bold">$ </span>git clone <span class="text-cyan-300">https://github.com/biTQ-m/agy-floating-hud.git</span></div>
                  <div class="text-emerald-400 mt-1"><span class="text-indigo-400 select-none font-bold">$ </span>cd agy-floating-hud &amp;&amp; <span class="text-amber-300">./install.sh</span></div>
                  <div class="text-slate-400 mt-2.5 select-none"># Enable or disable live via agy CLI</div>
                  <div class="text-emerald-400 mt-1"><span class="text-indigo-400 select-none font-bold">$ </span>agy plugin enable <span class="text-indigo-300">agy-floating-hud</span></div>
                </div>
              </div>
              <div class="mt-6 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                <span>Supports ~/.gemini/config/plugins/ &amp; .agents/plugins/</span>
                <a class="text-indigo-600 dark:text-indigo-400 font-semibold hover:underline" href="{REPO_URL}/blob/main/CONTRIBUTING.md" target="_blank" rel="noopener">CONTRIBUTING.md →</a>
              </div>
            </div>
          </div>
        </section>
      </div>
    </div>
  </main>

  <!-- 5-Column Ecosystem Footer -->
  <footer class="w-full bg-white dark:bg-[#060911] border-t border-slate-200 dark:border-slate-800/80 mt-16 pt-14 pb-12">
    <div class="max-w-8xl mx-auto px-4 sm:px-6 lg:px-10">
      <div class="grid grid-cols-2 md:grid-cols-5 gap-8 pb-10">
        <div class="col-span-2">
          <div class="flex items-center gap-2.5 mb-3.5">
            <div class="w-7 h-7 rounded-lg bg-indigo-600 flex items-center justify-center shadow-xs">
              <span class="material-symbols-outlined text-white text-[16px]">all_inclusive</span>
            </div>
            <span class="text-sm font-headline font-bold uppercase tracking-wider text-slate-900 dark:text-white">Awesome Antigravity Plugins</span>
          </div>
          <p class="text-xs text-slate-600 dark:text-slate-400 leading-relaxed max-w-sm mb-5">{html.escape(footer_tagline)}</p>
        </div>

        <div>
          <h4 class="text-xs font-mono font-bold uppercase tracking-wider text-slate-900 dark:text-white mb-3">Directory</h4>
          <ul class="space-y-2 text-xs text-slate-600 dark:text-slate-400 font-medium">
            <li><a class="hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors" href="./">{html.escape(nav_explore)}</a></li>
            <li><a class="hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors" href="#{html.escape(mkt_cat_slug, quote=True)}">{html.escape(nav_mkt)}</a></li>
            <li><a class="hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors" href="{"../" if is_zh else "./zh/"}">{"English Directory" if is_zh else "简体中文检索站"}</a></li>
          </ul>
        </div>

        <div>
          <h4 class="text-xs font-mono font-bold uppercase tracking-wider text-slate-900 dark:text-white mb-3">Resources</h4>
          <ul class="space-y-2 text-xs text-slate-600 dark:text-slate-400 font-medium">
            <li><a class="hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors" href="{asset_prefix}sitemap.xml">sitemap.xml</a></li>
            <li><a class="hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors" href="{asset_prefix}llms.txt">llms.txt Context</a></li>
            <li><a class="hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors" href="{REPO_URL}/releases" target="_blank" rel="noopener">Release v2026.11</a></li>
          </ul>
        </div>

        <div>
          <h4 class="text-xs font-mono font-bold uppercase tracking-wider text-slate-900 dark:text-white mb-3">Community</h4>
          <ul class="space-y-2 text-xs text-slate-600 dark:text-slate-400 font-medium">
            <li><a class="hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors" href="{REPO_URL}" target="_blank" rel="noopener">GitHub Repository</a></li>
            <li><a class="hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors" href="{REPO_URL}/blob/main/CONTRIBUTING.md" target="_blank" rel="noopener">Contributing Guide</a></li>
            <li><a class="hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors" href="{REPO_URL}/blob/main/LICENSE" target="_blank" rel="noopener">CC0-1.0 License</a></li>
          </ul>
        </div>
      </div>

      <div class="pt-7 border-t border-slate-100 dark:border-slate-800/80 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-slate-500 dark:text-slate-400">
        <div class="flex items-center gap-2">
          <span class="w-2 h-2 rounded-full bg-emerald-500"></span>
          <span class="font-medium text-slate-700 dark:text-slate-300">Designed with Google Stitch • Updated {html.escape(iso_date[:10])}</span>
        </div>
        <div>Dedicated to the Public Domain under CC0-1.0 · Curated by <a href="https://github.com/biTQ-m" target="_blank" rel="noopener" class="text-indigo-600 dark:text-indigo-400 hover:underline">@biTQ-m</a></div>
      </div>
    </div>
  </footer>

  <script>
    (() => {{
      const htmlEl = document.documentElement;
      const themeBtn = document.getElementById('theme-toggle');
      const searchInput = document.getElementById('registrySearch');
      const clearBtn = document.getElementById('clearSearchBtn');
      const resetBtn = document.getElementById('resetFiltersBtn');
      const counterEl = document.getElementById('resultCounter');
      const spotlightEl = document.getElementById('spotlight-section');
      const emptyEl = document.getElementById('emptyState');
      const gridBtn = document.getElementById('viewGridBtn');
      const listBtn = document.getElementById('viewListBtn');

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

      themeBtn?.addEventListener('click', () => {{
        const isDark = htmlEl.classList.toggle('dark');
        try {{ localStorage.setItem('agy-stitch-theme', isDark ? 'dark' : 'light'); }} catch (_) {{}}
      }});

      const activeSurfCls = 'surf-btn active px-4 py-2 rounded-xl bg-indigo-600 text-white font-semibold whitespace-nowrap shadow-md shadow-indigo-500/20 hover:bg-indigo-700 transition-all';
      const idleSurfCls = 'surf-btn px-4 py-2 rounded-xl bg-white dark:bg-[#11192D] hover:bg-slate-50 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-300 border border-slate-200/80 dark:border-slate-800 font-medium whitespace-nowrap shadow-xs transition-all';

      function applyFilters() {{
        const rawQ = (searchInput.value || '').trim().toLowerCase();
        clearBtn.style.display = rawQ ? 'inline-flex' : 'none';
        const terms = rawQ ? rawQ.split(/\\s+/) : [];
        const isFiltering = Boolean(rawQ) || activeSurface !== 'all' || activeTier !== 'all';
        if (spotlightEl) spotlightEl.style.display = isFiltering ? 'none' : '';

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
        activeSurface = 'all';
        activeTier = 'all';
        surfBtns.forEach((b, i) => {{ b.className = i === 0 ? activeSurfCls : idleSurfCls; }});
        tierBtns.forEach((b, i) => b.classList.toggle('ring-2', false));
        searchInput.dispatchEvent(new Event('input'));
      }});

      surfBtns.forEach(btn => {{
        btn.addEventListener('click', () => {{
          surfBtns.forEach(b => {{ b.className = idleSurfCls; }});
          btn.className = activeSurfCls;
          activeSurface = btn.dataset.surface || 'all';
          applyFilters();
        }});
      }});

      tierBtns.forEach(btn => {{
        btn.addEventListener('click', () => {{
          tierBtns.forEach(b => b.classList.remove('ring-2', 'ring-indigo-500', 'ring-offset-1'));
          if ((btn.dataset.tier || 'all') !== 'all') {{
            btn.classList.add('ring-2', 'ring-indigo-500', 'ring-offset-1');
          }}
          activeTier = btn.dataset.tier || 'all';
          applyFilters();
        }});
      }});

      const activeViewCls = 'w-8 h-8 rounded-lg bg-white dark:bg-slate-800 text-slate-900 dark:text-white shadow-xs flex items-center justify-center transition-all cursor-pointer';
      const idleViewCls = 'w-8 h-8 rounded-lg text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white flex items-center justify-center transition-all cursor-pointer';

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
        if (((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') || (e.key === '/' && document.activeElement !== searchInput)) {{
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
          btn.innerHTML = `<span class="material-symbols-outlined text-[13px] text-emerald-600 dark:text-emerald-400">check</span><span class="text-emerald-600 dark:text-emerald-400 font-semibold">${{copiedLabel}}</span>`;
          setTimeout(() => {{ btn.innerHTML = prev; }}, 1600);
        }});
      }});

      const idleNavBase = 'nav-cat-link flex items-center justify-between gap-2 px-3 py-2 rounded-xl border border-transparent text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100/80 dark:hover:bg-slate-800/60 font-medium transition-all';
      function syncRail() {{
        const vis = sections.filter(s => s.style.display !== 'none');
        if (!vis.length) return;
        let current = vis[0].dataset.section;
        for (const s of vis) {{
          if (s.getBoundingClientRect().top <= 140) current = s.dataset.section;
          else break;
        }}
        navLinks.forEach(a => {{
          if (a.dataset.target === current) {{
            a.className = `nav-cat-link flex items-center justify-between gap-2 px-3 py-2 rounded-xl border ${{a.dataset.activeCls}} font-semibold shadow-xs transition-all`;
          }} else {{
            a.className = idleNavBase;
          }}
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
      <stop offset="0%" stop-color="#4F46E5"/>
      <stop offset="55%" stop-color="#8B5CF6"/>
      <stop offset="100%" stop-color="#EC4899"/>
    </linearGradient>
  </defs>
  <rect width="64" height="64" rx="16" fill="url(#ag)"/>
  <path d="M19 41 L32 18 L45 41 M24 47 L40 47" fill="none" stroke="#FFFFFF" stroke-width="4.8" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Stitch SEO static directory for GitHub Pages")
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
        f"Built Stitch static SEO site in {out_dir}: EN={len(en_items)} entries, ZH={len(zh_items)} entries, "
        f"sitemap.xml + robots.txt + llms.txt ready ({site_url}/)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
