# DESIGN.md — Awesome Antigravity Plugins (`#14` Retro Tactile Desktop OS)

Synthesized with **Google Stitch 2.0** (`projects/12385559112261752094`, Style `#14` — *Retro Tactile Desktop OS*).

## 1. Visual Philosophy & Aesthetic Direction
A tactile, colorful modern-retro workstation desktop inspired by classic desktop windowing environments, Poolsuite, and PostHog:
- **Zero Pitch-Black Surfaces**: Warm sage-putty dotted desktop wallpaper paired with sunlit cream OS application windows, brushed sage-ash titlebars, 3-dot traffic-light window controls, recessed monospace command inputs, and 3D beveled action buttons.
- **Four-Color Retro-Pop Signal System**: Deep Workstation Teal (`primary`), Warm Mustard Ochre (`secondary`), Crimson Berry (`tertiary`), and Royal Cobalt (`royal`) provide immediate visual hierarchy across 200+ plugins and 5 security trust tiers (`🛡️` `🟢` `🔵` `🟡` `🔴`).

## 2. Semantic Color Tokens (WCAG AA Calibrated)

| Semantic CSS Variable | Tailwind Token | Hex / Value | Role & Contrast Notes |
| :--- | :--- | :--- | :--- |
| `--color-desktop-bg` | `desktop` | `#E6EAE5` | Tactile sage-putty OS desktop wallpaper canvas (switchable to Sand `#EFE8DC`, Pool `#DCEAF2`, or Plum Dusk `#26213A`) |
| `--color-surface` | `surface` | `#FFFEF9` | Primary OS window body canvas (warm ivory cream; contrast `14.8:1` vs `--color-text`) |
| `--color-surface-low` | `surface-low` | `#F0F5F2` | Nested plugin card & recessed input surface |
| `--color-surface-high` | `surface-high` | `#E4E9E7` | Window titlebar & Finder chrome header |
| `--color-border` | `border-os` | `#BCC9C6` | Crisp `1.5px` structural window & bevel border |
| `--color-border-strong` | `border-strong` | `#171D1C` | High-contrast tactile active/bevel edge |
| `--color-text` | `ink` | `#171D1C` | Primary espresso-pine ink (`14.8:1` on `--color-surface`) |
| `--color-text-muted` | `ink-muted` | `#3D4947` | Secondary metadata & body copy (`8.6:1` on `--color-surface`) |
| `--color-primary` | `primary` | `#00685F` | Retro Workstation Teal primary CTA & active tab (`6.6:1` with `#FFFFFF`) |
| `--color-primary-hover` | `primary-hover` | `#008378` | Hover state for primary beveled buttons |
| `--color-primary-tint` | `primary-tint` | `#D6F7F2` | Verified / Official badge wash (`#00201D` text) |
| `--color-secondary` | `secondary` | `#805600` | Warm Mustard Ochre CTA & telemetry accent (`6.4:1` with `#FFFFFF`) |
| `--color-secondary-tint` | `secondary-tint` | `#FFDDB0` | Extended Bridge badge & highlight chip (`#281800` text) |
| `--color-tertiary` | `tertiary` | `#BA0035` | Retro Crimson Berry accent & spotlight icon (`6.5:1` with `#FFFFFF`) |
| `--color-tertiary-tint` | `tertiary-tint` | `#FFDADA` | Client Patcher badge & alert chip (`#40000C` text) |
| `--color-royal` | `royal` | `#1D4ED8` | Royal Cobalt link & Sandboxed Core badge accent (`#DBEAFE` wash) |

## 3. Typography System
- **Display & Window Chrome (`font-headline`)**: `"Space Grotesk"`, `"PingFang SC"`, `"Hiragino Sans GB"`, `"Microsoft YaHei"`, `sans-serif` (`600`–`700`, tight `-0.02em` tracking).
- **Body Copy & Controls (`font-body`)**: `"Inter"`, `-apple-system`, `"PingFang SC"`, `"Microsoft YaHei"`, `sans-serif` (`400`–`600`).
- **Registry IDs, CLI & System Clock (`font-mono`)**: `"JetBrains Mono"`, `ui-monospace`, `SFMono-Regular`, `monospace`.

## 4. Component Architecture
1. **`TopMenuBar`**: Fixed `40px` workstation menu bar with brand launcher, section jump menus, interactive 4-preset OS Desktop Wallpaper switcher, `EN / 中文` toggle, system status indicators, and live clock.
2. **`DesktopShortcuts`**: Left vertical desktop icon rail (`All_Plugins`, `UI_Sidecars`, `MCP_Apps`, `HUD_Island`, `Marketplace`, `Terminal.app`, `Submit.app`) mirrored as a horizontal launch strip on tablet/mobile.
3. **`RegistryHeroWindow`**: Primary OS window with 3-dot traffic lights (interactive shade `-` and wide-screen `+` controls), 4 retro-pop telemetry counters, recessed `⌘K` search bar, capability pills, and Trust Tier filters.
4. **`SpotlightWindow`**: 3-card native workbench showcase (`AGY Floating HUD`, `AGY Pin Projects`, `AGY Postman Studio`).
5. **`FinderDirectoryWindow`**: 12-column split-pane Explorer with sticky 10-category folder tree on the left and 2-column nested plugin cards (with recessed copyable `git clone` / Catalog ID boxes and beveled `Install / Open` buttons) on the right.
6. **`QuickstartWindow` & `SubmitDialogWindow`**: Dual-pane installation guide (`Package_Manager.app` + dark-phosphor `Terminal.app`) and interactive GitHub plugin submission launcher.
