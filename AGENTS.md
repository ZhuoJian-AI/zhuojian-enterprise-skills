# Repository Guide

## 新建系统双域规则

所有企业新建、复制或从模板生成的系统，首次交付就必须同时兼容两个员工工作台生产域名。用户从哪个域名打开，就在该域名继续使用。旧书签、手输地址和深链不强制跳转，不要求企业或员工另行开通。两个域名共用同一套生产服务，与蓝绿槽位无关。正式域 https://ai-platform.zhuojianai.com 和旧域 https://ai-platform.staging.zhuojianai.com 均须通过实际登录、嵌入和电脑及手机业务页面验收。保留各自登记的授权与分发来源。

## 功能改动必须同步更新说明书（强制，2026-12-07）

之后在本仓改动任何研发能力、模板、脚手架、发布契约、运行时脚本或排障口径，**同一 PR 必须同步更新对应说明书，不得只改代码不改文档**：

- **本仓 Skill 说明书**：同步更新受影响的 `SKILL.md`、`references/`、`CHANGELOG.md` 与 `skill-version.json`，并运行对应 Skill 测试和校验。
- **跨仓同步 `ai-platform` 动态与静态说明书**：若改动影响员工或开发者可见流程、MCP 工具用法或排障提示，必须在 `ai-platform` 同步更新服务端动态说明书（`saas_manual.json`、`enterprise_operation_cards.py`、`enterprise_development_contracts.py`、`deploy/enterprise-development/gateway.py` & `release_validator.py`、`DevelopmentGuide.tsx`）以及静态插件包（`plugins/bundled-skills`、`plugins/zhuojian-enterprise`、`plugins/workbuddy-zhuojian-enterprise`）。
- **现行研发默认路径共识（2026-12-07）**：静态页面与「页面 + Python + SQLite」标准应用默认先在用户本机免 Docker 试跑，确认后优先走 `development_prepare_standard_app` 标准脚手架再同步和部署；首次部署尚未完成工作台登记的候选版本，允许带当前精确提交哈希反复修复替换。
- **底座或 Runtime 脚本更新必须全量扫描在役 Runtime 同步升级（强制，2026-12-07）**：凡改动 `runtime_admin.py` 或企业开发网关契约，上线时必须按 SaaS 库 `ecs_runtimes` 全量盘点所有 `is_active = true` 的在役 Runtime（含同机多租户单元），逐台滚动升级并核验版本 SHA-256 与 `/health`；暂不可达主机逐台如实列明，严禁只升级单机即宣称全平台生效。

## 当前 CI 契约（2026-10-30）

GitHub 仅保存源码。CI、候选源码核权、日志、制品和镜像由公司服务器执行和保存，入口与结果位置见 `.ci/project.json`。现行工作流位于 `.ci/workflows/`，原 `.github/workflows/` 保留兼容和历史检查源文件；GitHub Actions 已关闭，不得启用 hosted 核权、Actions 调度/制品、GHCR、Release 资产或提高 GitHub 预算。本文下方旧 GitHub CI/核权/资源配额要求以本条为准，历史回执保留。Windows 安装验证在开发人员 Windows 电脑按需进行，不为此常驻公司 Windows CI。

AI 可使用已有 SSH 自主调试公司 CI，无须 runner 在线、重复联网核权或命令包装器。公司 CI 不设 CPU、内存、PID、线程、堆、I/O 配额和固定全局并发门禁；保留真实测试、任务数据归属、端口/数据库隔离及生产发布互斥。测试真实退出码和源码 SHA 写入公司回执；失败、取消或未运行不得报通过。日常日志和源码缓存留在公司 CI，生产主机仅按发布需要读取小型回执和指定制品/镜像。生产仍经原登记入口；CI 变更不代表业务已发布。

Latest verified stable delivery: **core1.1.62 / bundle-v1.4.68**, canonical `3b97f9eb`, first-party plugin0.1.59. Company exact-main core1043/65 skipped + maintenance24; Windows1022/86 skipped; original default updater fresh/60-upgrade/two-account CURRENT62, formal HTTPS36-file hashes, same-file library v3, SaaS baked211-file verification and Alphabet kit62 passed. Codex and WorkBuddy native59 were independently loaded and enabled with original account state preserved; WorkBuddy business login and paid-model use were not tested. Both Windows accounts retained nine existing local documentation customizations while synchronizing the eight scoped release paths. See the [release handoff](docs/handoff/2026-11-16_trusted-session-origin-alias.md). Candidate61/static58 were never activated. Older checkpoints below remain historical.

Latest verified stable delivery: **core1.1.56 / bundle-v1.4.62**, canonical `2a916a26`, first-party plugin0.1.50 publication on2026-11-13CST. Company core1039/60 skipped + maintenance24; default updater fresh/55-upgrade/two-account CURRENT56 and independent protected download passed. Native upgrade and Alphabet server-kit evidence, preserved Skill/SSH, and explicit native-login/hardware gaps are in [release handoff](docs/handoff/2026-11-12_independent-development-skill.md). Older checkpoints below remain historical.

Latest verified delivery is core **1.1.54 / bundle-v1.4.59**, merged source `2d7abcb5` (PR #115), distributed through the first-party HTTPS channel on 2026-11-09. Company Linux core1039 passed/60 skipped; real default-updater fresh installation and both accounts' CURRENT passed. Alphabet's server development kit also carries1.1.54 with its existing configuration preserved. This Skill release does not prove physical-phone acceptance or deploy other enterprises. See the [release handoff](docs/handoff/2026-11-09_first-party-stable54.md). Entries below preserve historical checkpoints.

Latest verified delivery is core **1.1.49 / bundle-v1.4.52**, source `120a2254` (PR #98), published 2026-10-26 15:02:05 CST. PR/main CI passed (940/77 skipped), anonymous assets/original updater and both accounts' 18-path scoped sync/CURRENT passed. The Runtime projection helper was installed and verified on the authorized enterprise host; 12 active worktrees had legacy integration rules repaired with Git/backups. Business integration remains a separate implementation and acceptance task. See the [final handoff](docs/handoff/2026-10-26_enterprise-local-integration.md#正式发布与安装结果). Entries below preserve historical checkpoints.

Latest verified Skill delivery: core **1.1.47 / bundle-v1.4.50**, source `e0d048b8` (PR #95), published 2026-10-25. PR/main CI, anonymous assets, original-updater installation/upgrade and both accounts' five-path scoped sync passed. These changes are not deployed to enterprise Runtime or SaaS. Use the [current release handoff](docs/handoff/2026-10-25_shared-oss-validator.md#正式发布与同步结果); older entries below are historical.

Core 1.1.30 / bundle-v1.4.31 was published on 2026-10-08 from clean merged source `9a1fe96` (PR #62). Native cursor and direct static entry defaults preserve backgrounds, focus, touch cancellation, AI semantic hints and contracts 2.4/2.5. PR CI, 522 passed / 53 skipped, all nine anonymous asset hashes, original-updater fresh installation/CURRENT and both account upgrades/CURRENT passed; each installation matches all 156 public-ZIP files with zero extras. Network EOF retries remain documented rather than counted as success. Other four Skill ZIPs are unchanged; SaaS and subsystem runtime deployments have separate evidence. See `docs/handoff/2026-10-08_simple-entry-interactions.md`.

Core 1.1.29 / bundle-v1.4.30 was published at 2026-10-01 22:32:29 CST from clean merged source `a7caac9b` (PR #60). Conditional business-AI acceptance covers true completion, persistence/streaming, source context, actual file/version receipts and visual limits, business relations, historical-source/DLP boundaries, and cold/warm first-screen timing with revocation. PR/main CI, 522 passed / 53 skipped, all nine anonymous asset hashes, original-updater fresh/local update and CURRENT, and both 156-file comparisons passed. Contracts 2.4/2.5, templates, Schema and the other four Skill ZIPs remain unchanged. This does not deploy SaaS/Runtime/subsystems or close untested runtime/image-understanding work. See `docs/handoff/2026-10-01_business-ai-acceptance-release.md`.

Core 1.1.28 / bundle-v1.4.29 was published at 2026-09-30 21:09:34 CST from clean merged source `f95ce12e` (PR #58). Complete business-entry identity acceptance, actor/target/eligibility boundaries, native-template HTTP regressions and explicit pending pre-registration results preserve 2.4/2.5. PR/main CI, 520 passed / 53 skipped, nine anonymous asset hashes, original-updater fresh/local install and CURRENT, and 156-file comparisons passed. This does not deploy or certify existing systems. See `docs/handoff/2026-09-30_2110_identity-acceptance-release.md`.

Core 1.1.27 / bundle-v1.4.28 was published on 2026-09-30 at 20:06:12 CST from clean merged source `d9c09aac` (PR #56), after the separate SaaS release. Optional employee-directory Action declarations, Runtime capability projection and native-template search/resolve helpers preserve 2.4/2.5 and ordinary no-directory SSO/Actions. Merged-source 501 passed / 46 skipped, all nine anonymous asset hashes, original-updater fresh install/CURRENT and local upgrade/CURRENT passed; the other four Skill ZIPs are unchanged. Five downstream owners were notified without a forced deployment or protocol migration. Historical repair guidance covers all references and preserves scores/snapshots. See `docs/handoff/2026-09-30_2010_trusted-directory-release.md`; Skill publication does not install Runtime helpers or repair business data.

Core 1.1.26 / bundle-v1.4.27 was published on 2026-09-30 from clean merged source `032a7d1` (PR #54). Optional display names cannot gate authorized personal operations; verified roster repairs require explicit identity evidence, backups and guarded transactions. All nine anonymous assets, original-updater fresh install/CURRENT and local upgrade/CURRENT passed. The other four Skill ZIPs are unchanged from 1.4.26. This contract publication is separate from runtime deployment; see `docs/handoff/2026-09-30_optional-display-identity.md`.

Current company handoffs SQL 1.1.2 / goods 1.0.2 / NAS 1.0.3 were published in bundle-v1.4.26 from clean merged source `6bfab6d8c355aa27aaccc34fd813b71a636cf125` (PR #52) at 2026-09-29 14:32:15 CST. All nine anonymous assets, original updater fresh install/CURRENT, local managed upgrades/CURRENT, exact Runtime resolution and all installed-file comparisons passed. Core 1.1.25 and legacy 1.2.0 ZIPs are byte-identical to bundle-v1.4.25. The deployment stub fetched current rules `fa8415f` with STUB_OK=1. See the final closure handoff for evidence; the next paragraph preserves the prior release and preparation checkpoint.

Core 1.1.25 / bundle-v1.4.25 was published from clean merged source `af6f004` (PR #50) on 2026-09-29 at 01:38:21 CST. It adds guarded regional migration and refreshes company handoffs for the active Hangzhou hosts while retaining stable Runtime identities. All nine anonymous assets, original-updater fresh install/CURRENT, this workstation's core and three managed-company updates, precise new-host resolution and installed-file comparisons passed. The legacy compatibility ZIP is unchanged. Runtime, DNS and employee SSO have separate deployment evidence. On 2026-09-29 the company LAN clients changed to direct Hangzhou tunnels with real HTTP/SQL/SMB reads; restricted Hong Kong relay units and dedicated grants were removed at 13:32:21 CST. The existing mobile overflow and public reminder 429 remain separate issues. Main-host OSS backup credentials and the full daily service with exact-version readback passed at 12:19:51 CST. These facts supersede earlier pending checkpoints. Company patch versions SQL 1.1.2 / goods 1.0.2 / NAS 1.0.3 prepare bundle-v1.4.26; core 1.1.25 and legacy 1.2.0 remain byte-identical. See `docs/handoff/2026-09-29_mainland-final-closure.md` for publication and remaining boundaries; do not infer a Release from a source merge.

Core 1.1.24 / bundle-v1.4.24 was published from clean merged source `1ec53d1` (PR #45) on 2026-09-27. Desktop and mobile retain distinct interactions but each must continuously adapt within the available container; background coverage, content width, long content, clipping, operation reachability and state preservation have separate acceptance checks. PR/main CI, 458 local tests (41 skipped), all nine public asset hashes, anonymous fresh install/CURRENT and this workstation's 1.1.23 upgrade passed. The four unchanged Skill ZIPs retain their hashes. This is a Skill contract release; it does not rebuild or deploy SaaS or existing subsystems. See `docs/handoff/2026-09-27_continuous-responsive-contract.md` for scope and untested real-device limits.

Core 1.1.20 / bundle-v1.4.20 was published from merged source `f429ee1` (PR #37), after SaaS source `9f104d5` / manifest `3cbe964` completed protected deployment at 2026-09-22 21:39:17 CST. The four validated navigation-theme colors may coordinate the current application's SaaS navigation rail, common controls and unified-assistant entry without styling other applications, assistant content or the business iframe; switching and leaving must replace or clear the scoped variables. All nine Release asset hashes match, public fresh install/CURRENT/1.1.19 upgrade passed through the original updater with a temporary curl transport, and this workstation is on 1.1.20. Existing correctly registered subsystems were not rebuilt or deployed. Evidence is in `docs/handoff/2026-09-22_adaptive-shell-theme-contract.md`.

Mobile navigation preference is a mandatory SaaS-owned interaction: first visit expanded, module selection preserves state, explicit user toggles persist by tenant/user and synchronize same-browser windows. Subsystems provide stable module registration and must not reset platform preferences. Core 1.1.16 records this requirement; publication and deployment evidence belongs in the mobile navigation handoff.

Controlled module-navigation theming was introduced as optional in core 1.1.10 / bundle-v1.4.10. Core 1.1.11 makes the four validated colors mandatory for every subsequent Skill-managed subsystem release; existing SaaS registrations retain a safe default-color fallback. Neither Skill release rewrites or deploys downstream systems. Release evidence is in `docs/handoff/2026-09-17_navigation-theme.md` and the 2026-09-18 required-theme handoff.

Mobile module grid / truthful leave-state requirements released in core 1.1.9 / bundle-v1.4.9. Public install and local upgrade verified; no business ECS deployment. See `docs/handoff/2026-09-17_mobile-grid-guard.md`.

Mobile acceptance release: core 1.1.7 / bundle-v1.4.7; evidence and remaining device-test limits in `docs/mobile-acceptance-20260917.md`.

Standard navigation released: core 1.1.8 / bundle-v1.4.8; additive 2.4/2.5 bridge contract, matching SaaS deployed, no downstream deployment. Public install/update verified; status/evidence in `docs/handoff/2026-09-17_standard-navigation.md`.

## Scope

This is the canonical public monorepo for ZhuoJian enterprise Codex Skills. One Skill remains one self-contained folder with its own `SKILL.md`, `skill-version.json`, and `CHANGELOG.md`. Company-specific behavior must not be copied into the core Skill.

The `assistant-open.v1` contract hands a business goal to the same SaaS assistant as a source-bound draft, never an automatic Run or approval. Runtime capability discovery describes backend implementation only; browser negotiation and current employee authorization remain separate. Business data and Actions stay on subsystem servers. Early candidate evidence: `docs/handoff/2026-09-22_assistant-entry-bridge.md`; current release status is recorded in the workflow handoff below.

The optional `assistant-suggestions.v1` contract reports bounded snapshots of genuine checks on the currently authorized page. SaaS owns non-modal presentation and employee preflight; choosing a suggestion still only imports a draft into the same assistant. No employee surveillance, automatic send, background Run, or additional model identity is introduced. Deduplication is scoped to a continuous source session, not permanent cross-session memory. Templates and acceptance rules are in `references/assistant-page-suggestions.md` inside the core Skill; earlier local evidence is in `docs/handoff/2026-09-22_1519_page-suggestions-skill.md`.

## Workflow

The optional workflow-guidance contract supplies bounded business descriptions and explicitly enabled foreground read checks, not a second agent or background delegation. Active SaaS must advertise `assistantWorkflowGuidance` before downstream declaration. `workflowGuides` is permission-filtered reference material; `proactiveCheck` names a genuine side-effect-free employee Action with fixed context input and an explicit result contract. Legacy 2.4/2.5 stays compatible.

Core 1.1.19 / bundle-v1.4.19 was published from merged source `6eba784` (PR #35), after SaaS source `8983e5b` / manifest `aa5a9a7` finished protected deployment at 2026-09-22 19:22:59 CST. All nine public asset hashes match; the four unchanged Skill ZIPs retain their previous hashes. Public fresh install passed with the default updater; old upgrade, legacy migration and this workstation's installation passed through a temporary curl transport retaining original updater integrity/atomic-install checks after intermittent urllib failures. This is not proof of business subsystem or Runtime helper deployment. Current evidence and remaining real-flow/device acceptance are in `docs/handoff/2026-09-22_1657_assistant-workflow-guidance-skill.md`.

- Milestone merges must update `zhuojian-llm-wiki/cards/zhuojian-enterprise-skills.md`; Skill publication is separate from SaaS or subsystem deployment.
- Work on a `codex/<description>` branch and merge through a reviewed pull request.
- Never put passwords, SSH private keys, database credentials, tokens, customer data, or local access profiles in Git or Release assets.
- Stable updates use the first-party HTTPS catalog with immutable versioned ZIPs and SHA256 verification. GitHub is source only; do not upload Release assets. `main` is not an update channel.
- Keep `catalog.json` selectors narrow. Server-specific Skills need a `runtimeIds` or `hosts` selector; an enterprise-only selector is reserved for rules that truly apply to every server of that company.
- Run the affected Skill tests and quick validation before merging.
- Build a Release only from a clean merged `main` commit.

## Commands

```text
cd skills/core/zhuojian-subsystem-builder && python -m pytest -q
cd skills/core/aifabei-subsystem-builder && python -m pytest -q
python C:/Users/王鑫涛/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/core/zhuojian-subsystem-builder
python C:/Users/王鑫涛/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/core/aifabei-subsystem-builder
python scripts/build_release.py --tag <bundle-tag> --output-dir <temporary-directory>
```

Run canonical core tests from `skills/core/zhuojian-subsystem-builder`. When compatibility behavior changes, also run the focused updater tests in `skills/core/aifabei-subsystem-builder`. Validate every changed Skill directory separately.
