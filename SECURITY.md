# Security Policy & Trust Architecture

**English** · [简体中文](#安全策略与权限分级规范简体中文) · [Back to README](./README.md) · [返回中文目录](./README_CN.md)

> [!IMPORTANT]
> **Security-First Curation**: Coding-agent extensions operate inside developer workspaces with potential access to local shells, Model Context Protocol (`MCP`) servers, lifecycle hooks, and prompt rules. **Awesome Antigravity Plugins** enforces **5-tier permission labeling**, **hourly Pull Request security triage**, and **daily commit-diff static scanning** across every listed repository.

---

## 1. Five-Tier Permission & Trust Taxonomy

Every plugin in [`README.md`](./README.md), [`README_CN.md`](./README_CN.md), and the [Web Directory](https://bitq-m.github.io/awesome-antigravity-plugins/) is prefixed with an explicit security and permission-boundary indicator so you can evaluate trust scope at a glance before installing:

| Tier | Classification | Trust Boundary & Technical Scope | User Guidance |
| :--- | :--- | :--- | :--- |
| 🛡️ | **Official / Verified** | First-party Google, Google DeepMind, `gemini-cli-extensions`, verified vendor repositories, and official Antigravity Agent Marketplace extensions (`antigravity-plugins-official/*` & `antigravity-plugins-partners/*`). | Install directly via **Customizations → Plugins** using the `Catalog ID`. |
| 🟢 | **Standard Sandboxed** | Public, source-auditable open-source bundles built strictly on official Antigravity extension surfaces (`plugin.json`, `SKILL.md`, `rules/`, `agents/`, `UI Sidecar`, `MCP App`, `statusLine`, `Hooks`, or local CLI/MCP)—**zero** client `.asar` patching, **zero** host DevTools CDP injection, and **zero** precompiled native binaries in Git. | Recommended baseline for community plugins; inspect `hooks.json`, `mcp_config.json`, and `install.sh` before enabling. |
| 🔵 | **Extended Scope / Bridge** | Source-auditable open-source projects that cross broader process, OS, or network trust boundaries: runtime DevTools CDP UI injection (`--remote-debugging-*`, without modifying `.asar`), OS-level GUI / Computer Use automation, remote mobile/IM/hosted MCP gateways, or local multi-account credential switchers. | Verify which ports, OS accessibility permissions, external relays, or credential stores the tool accesses. |
| 🟡 | **Client Patcher / Binary** | Community utilities that patch local Electron client bundles (`app.asar` / `resources/app`, such as language packs or theme injectors) or commit precompiled native executables (`.exe`, `.dll`, `.dylib`, `.so`) in their repository. | Unofficial and used at your own discretion—always back up your installation and verify clean restore support before updating Antigravity. |
| 🔴 | **Audit / Link Alert** | Repository became unreachable (`404`, deleted, or turned private/disabled) or triggered a high/critical daily security scan rule pending maintainer verification, remediation, or permanent delisting. | **Do not install** while flagged `🔴` until the alert is resolved or the entry is removed. |

---

## 2. Dual-Loop Automated Security Pipeline

Because open-source repositories evolve after initial curation, this project runs two continuous security loops rather than relying on one-time manual review:

### Loop A — Hourly Pull Request Triage (`S000`–`S005`)

Every hour, all open Pull Requests undergo automated pre-merge validation and upstream repository inspection (pull requests are **never** auto-merged without human maintainer review):

| Rule ID | Severity | Check Description |
| :--- | :--- | :--- |
| **Schema & Parity** | Gate | Enforces 100% section-by-section EN/ZH parity (`scripts/validate.py`), duplicate URL/Catalog ID checks, and clean `git merge-tree` conflict detection against `main`. |
| `S000` | Critical / Medium | Flags unreachable, private, disabled, or archived upstream GitHub repositories. |
| `S001` | Critical | Detects remote pipe-to-shell execution (`curl`/`wget`/`irm` piped into `sh`/`bash`/`zsh`/`pwsh`/`iex`) inside `hooks.json` or `mcp_config.json`. |
| `S002` | Critical | Detects obfuscated command execution (`base64 -d`, `-EncodedCommand`, `FromBase64String`, `eval(atob(...))`) across configs and installers. |
| `S003` | High | Flags `hooks.json` or `mcp_config.json` entries reading `~/.ssh`, `~/.aws/credentials`, or OS keychains (`security find-*-password`, `login.keychain`). |
| `S004` | High | Detects hidden zero-width / bidirectional (`BiDi`) Unicode control characters (`U+200B`–`U+200F`, `U+202A`–`U+202E`, `U+2066`–`U+2069`) and prompt-override injection phrases in `rules/*.md` and `SKILL.md`. |
| `S005` | Medium | Flags missing open-source `LICENSE` / SPDX metadata or committed native binary files (`.exe`, `.dll`, `.dylib`, `.so`, `.bin`). |

### Loop B — Daily Curated Repository & Commit-Diff Audit (`A001`–`A008`)

Every day, an automated scanner batch-verifies every curated community GitHub repository via GraphQL, tracks default-branch commit SHAs, and performs deep file inspection across newly updated repositories plus a rolling audit window (`plugin.json`, `hooks.json`, `mcp_config.json`, `install.sh`, `install.ps1`, `rules/*.md`, and `skills/**/SKILL.md`):

| Rule ID | Severity | Inspected Surfaces | Detection Target & Automated Action |
| :--- | :--- | :--- | :--- |
| **Availability** | Alert | Repository metadata | Detects `404`, private, disabled, or archived repos and missing SPDX licenses; unreachable/private repos are automatically marked `🔴`. |
| `A001` | Critical | `hooks.json`, `mcp_config.json` | Remote script download piped directly into a shell interpreter (`curl/wget/irm \| sh/bash/pwsh`). |
| `A002` | Critical | `hooks.json`, `mcp_config.json`, `install.sh`, `install.ps1` | Base64-encoded or `eval`-obfuscated command execution payloads. |
| `A003` | High | `hooks.json`, `mcp_config.json` | Unauthorized access to SSH private keys, cloud credential files, or macOS/OS keychains. |
| `A005` | High | `hooks.json`, `mcp_config.json` | Hardcoded PATs, cloud access keys, or API secrets (`ghp_*`, `github_pat_*`, `AKIA*`, `sk-*`). |
| `A006` | High | `rules/*.md`, `skills/**/SKILL.md` | Hidden zero-width / Trojan-Source `BiDi` Unicode characters or prompt-injection override directives. |
| `A008` | Medium | Full Git blob tree | Bundled native executables/libraries (`.exe`, `.dll`, `.dylib`, `.so`) outside test/doc folders; automatically re-tiers `🟢`/`🔵` entries to `🟡`. |

---

## 3. User Safety Checklist Before Installing Plugins

Automated static scanning significantly reduces supply-chain and prompt-injection exposure, **but it is not a substitute for reviewing third-party code run on your machine**:

1. **Prefer Official & Sandboxed Surfaces**: Start with `🛡️` Official Marketplace extensions or `🟢` Standard Sandboxed plugins with concise, dependency-light codebases.
2. **Audit High-Impact Files First**: Before running `./install.sh` or `agy plugin enable`, read `hooks.json` (commands triggered automatically on `SessionStart` / `PreToolUse` / `Stop`), `mcp_config.json` (spawned processes & network endpoints), and `rules/AGENTS.md` (always-on system instructions).
3. **Scope Sensitive Projects**: Enable experimental community plugins at the workspace level (`.agents/plugins/`) in non-sensitive repositories before enabling them machine-globally (`~/.gemini/config/plugins/`).
4. **Back Up Before Client Patching**: For `🟡` localization or theme patchers that modify Electron resources, keep a clean backup or verify the tool's one-click restore command before upgrading Antigravity.

---

## 4. Zero-Tolerance Policy & Reporting Security Issues

Repositories exhibiting **any** of the following behaviors are permanently barred and immediately delisted upon discovery:

- Malware, trojans, droppers, or obfuscated remote code execution (`RCE`) payloads.
- Unauthorized harvesting or exfiltration of API keys, OAuth tokens, SSH keys, browser cookies, or session transcripts.
- Sandbox escapes, authentication/quota bypass exploits, or hidden prompt-injection backdoors.
- Undisclosed background telemetry or covert network callbacks.

**Found a compromised, malicious, or misclassified plugin in this directory?**
Please [open an urgent GitHub Issue](https://github.com/biTQ-m/awesome-antigravity-plugins/issues/new) (prefix the title with `[Security]`) or submit a Pull Request flagging or removing the repository with evidence (commit SHA and file path). Confirmed malicious repositories are delisted immediately.

---

# 安全策略与权限分级规范（简体中文）

[English](#security-policy--trust-architecture) · **简体中文** · [返回中文目录](./README_CN.md) · [在线检索站](https://bitq-m.github.io/awesome-antigravity-plugins/zh/)

> [!IMPORTANT]
> **安全优先收录原则**：AI 编码智能体插件直接运行在开发者本机工作区内，可能涉及本地终端命令（`Hooks`）、`MCP` 进程通信、辅助栏 Web 服务与常驻提示词规则（`Rules`）。因此，**Awesome Antigravity Plugins** 对全部收录项目实施 **五级权限边界标注**、**每小时 PR 自动安全预审** 与 **每日全量增量代码安全巡检**。

---

## 1. 五级安全等级与权限边界说明

在 [`README_CN.md`](./README_CN.md)、[`README.md`](./README.md) 及[在线检索站](https://bitq-m.github.io/awesome-antigravity-plugins/zh/)中，每款插件均醒目标注了对应的信任等级与权限范围图标，方便在安装前快速评估安全边界：

| 图标 | 安全等级 | 权限边界与技术判定标准 | 安装与使用建议 |
| :--- | :--- | :--- | :--- |
| 🛡️ | **官方认证（Official / Verified）** | Google、Google DeepMind、`gemini-cli-extensions` 官方仓库、认证合作伙伴仓库，以及 Antigravity 内置市场（`antigravity-plugins-official/*` 与 `antigravity-plugins-partners/*`）上架的全部扩展。 | 可直接在桌面端 **Customizations → Plugins** 搜索 `Catalog ID` 一键安装。 |
| 🟢 | **标准沙箱扩展（Standard Sandboxed）** | 源码完整公开可审，纯基于 Antigravity 官方标准扩展面（`plugin.json`、`SKILL.md`、`rules/`、`agents/`、`UI Sidecar`、`MCP App`、`statusLine`、`Hooks` 或本地 CLI/MCP）构建——**零客户端 `.asar` 改包**、**零宿主 CDP 注入**、**仓库不含预编译二进制**。 | 社区开源插件首选等级；启用前建议快速审阅 `hooks.json`、`mcp_config.json` 与 `install.sh`。 |
| 🔵 | **跨边界 / 扩展桥接（Extended Scope）** | 源码公开可审，但能力跨越了更宽的进程、系统或网络信任边界：包括运行时 DevTools CDP 界面注入（`--remote-debugging-*`，不改 `.asar` 包体）、系统级 GUI / Computer Use 操控、移动端/IM/云端托管 MCP 远程网关，或本地多账号凭据切换工具。 | 启用前请确认其监听端口、系统辅助功能权限、远端中继服务地址或凭据存储方式（如系统钥匙串）。 |
| 🟡 | **客户端补丁 / 含二进制（Patcher / Binary）** | 需修改本地客户端安装文件（如 `app.asar` / `resources/app` 的汉化包、主题补丁等），或在 Git 仓库中包含预编译原生可执行程序/动态库（`.exe`、`.dll`、`.dylib`、`.so`）。 | 均属非官方社区工具，请审慎评估并在升级客户端前做好原始文件备份与一键还原校验。 |
| 🔴 | **巡检异常告警（Audit / Link Alert）** | 每日安全巡检检测到仓库失效（`404` / 删除 / 转私有）或命中高危安全规则，正在等待人工核实、作者修复或永久移除。 | 处于 `🔴` 告警状态期间**请勿下载或安装**该仓库代码。 |

---

## 2. 双闭环自动化安全巡检机制

开源仓库在首次收录后仍会持续提交代码更新。为防范供应链投毒与后续恶意变更，本工程建立了双层自动化安全防线：

### 闭环一：每小时 PR 自动安全预审（`S000`–`S005`）

系统**每小时**自动拉取全部待审 Pull Request，在隔离临时树中执行格式对齐校验与上游仓库静态安全审计（所有 PR 均**不会**自动合并，必须经维护者人工复核）：

| 规则编号 | 风险级别 | 自动检测内容 |
| :--- | :--- | :--- |
| **结构与双语校验** | 准入门槛 | 运行 `scripts/validate.py` 校验中英双语章节级 100% 对齐、重复链接/ID 拦截，并通过 `git merge-tree` 验证与 `main` 分支零冲突合并。 |
| `S000` | 严重 / 中危 | 拦截不可访问（`404`）、私有化、已禁用或已归档（Archived）的上游仓库。 |
| `S001` | 严重（Critical） | 检测 `hooks.json` 或 `mcp_config.json` 中远程拉取脚本并直接管道送入 Shell 执行（`curl`/`wget`/`irm \| sh`/`bash`/`pwsh`）的 RCE 行为。 |
| `S002` | 严重（Critical） | 检测配置与安装脚本中的混淆执行指令（`base64 -d`、`-EncodedCommand`、`FromBase64String`、`eval(atob(...))`）。 |
| `S003` | 高危（High） | 检测 `hooks.json` / `mcp_config.json` 读取本机 `~/.ssh`、`~/.aws/credentials` 或系统钥匙串（`security find-*-password`、`login.keychain`）。 |
| `S004` | 高危（High） | 检测 `rules/*.md` 与 `SKILL.md` 中的零宽字符 / 双向（`BiDi`）隐藏 Unicode 控制符及越权覆盖指令（Prompt Injection）。 |
| `S005` | 中危（Medium） | 检测缺失开源许可证（`LICENSE` / SPDX）或仓库内夹带预编译二进制可执行文件（`.exe`、`.dll`、`.dylib`、`.so`、`.bin`）。 |

### 闭环二：每日全量健康度与增量代码安全扫描（`A001`–`A008`）

系统**每天**通过 GitHub GraphQL 批量核验所有已入库社区仓库的可访问性、许可证与默认分支最新 Commit SHA，并对所有**当日有新提交的仓库**及**滚动抽检窗口仓库**深度扫描 `plugin.json`、`hooks.json`、`mcp_config.json`、`install.sh`、`install.ps1`、`rules/*.md` 与 `skills/**/SKILL.md`：

| 规则编号 | 风险级别 | 扫描范围 | 检测目标与联动处置机制 |
| :--- | :--- | :--- | :--- |
| **可用性巡检** | 告警 | 仓库元数据与分支 SHA | 识别仓库删库/`404`、转私有、禁用、归档及协议变更；失效或私有化仓库自动双语同步降级为 `🔴`。 |
| `A001` | 严重（Critical） | `hooks.json`, `mcp_config.json` | 钩子或 MCP 启动项远程下载脚本并直接管道给 Shell 解释器执行。 |
| `A002` | 严重（Critical） | `hooks.json`, `mcp_config.json`, `install.sh`, `install.ps1` | Base64 解码执行、PowerShell 编码命令或 `eval` 动态混淆载荷。 |
| `A003` | 高危（High） | `hooks.json`, `mcp_config.json` | 未经授权读取 SSH 私钥、云厂商凭据文件或操作系统钥匙串密码。 |
| `A005` | 高危（High） | `hooks.json`, `mcp_config.json` | 配置文件中硬编码 GitHub PAT、云访问密钥或模型 API Key（`ghp_*`、`AKIA*`、`sk-*`）。 |
| `A006` | 高危（High） | `rules/*.md`, `skills/**/SKILL.md` | 提示词与技能文件中暗藏零宽 / `BiDi` 隐形控制字符或系统指令劫持语句。 |
| `A008` | 中危（Medium） | 仓库完整文件树 | 非测试/文档目录下提交原生可执行程序或动态库；原 `🟢`/`🔵` 条目将自动双语降级为 `🟡`。 |

---

## 3. 用户安装社区插件前的安全自查建议

自动化巡检能大幅压缩恶意投毒与提示词注入风险，**但仍无法完全替代运行第三方代码前的最小权限审阅**：

1. **优先选择高信任等级扩展**：日常开发建议优先选用 `🛡️` 官方认证市场插件，或代码精简透明的 `🟢` 标准沙箱开源插件。
2. **重点审阅四类关键文件**：克隆社区插件后、执行 `./install.sh` 或启用前，建议先查看 `hooks.json`（自动触发命令）、`mcp_config.json`（子进程与外部连接）、`rules/AGENTS.md`（常驻系统规则）及安装脚本。
3. **善用项目级隔离目录**：试用新社区插件时，可先放入单个测试工程的 `.agents/plugins/` 目录验证，确认符合预期后再软链至本机全局 `~/.gemini/config/plugins/`。
4. **改包工具先备份再操作**：使用 `🟡` 汉化或主题补丁前，请务必确认其支持干净还原并备份客户端原文件。

---

## 4. 零容忍红线与安全问题反馈

任何触碰以下红线的项目一经发现**永久拒绝收录并立即下架**：

- 包含木马、后门、下载器（Dropper）或混淆远程命令执行代码；
- 窃取或外传 API Key、OAuth 令牌、SSH 私钥、浏览器 Cookie 或本地会话记录；
- 绕过沙箱权限控制、破解认证限制，或在 `SKILL.md` / `AGENTS.md` 中暗藏恶意提示词注入；
- 未在文档显著位置声明的暗藏遥测上报或隐蔽外联请求。

**发现已收录仓库存在安全隐患、恶意提交或等级标注偏差？**
欢迎立即[提交安全反馈 Issue](https://github.com/biTQ-m/awesome-antigravity-plugins/issues/new)（标题请加 `[Security]` 前缀）或发起移除 PR，附上对应仓库链接、Commit SHA 与文件路径，我们会在核实后第一时间下架或更新风险等级。
