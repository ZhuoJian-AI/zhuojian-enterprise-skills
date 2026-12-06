# Repository Guide

## 新建系统双域规则

所有企业新建、复制或从模板生成的系统，首次交付就必须同时兼容两个员工工作台生产域名。对外统一展示正式域。逐企业验证并启用后，新签发的员工网页入口使用正式域，旧书签由公共工作台保留路径、参数和锚点并接续登录。未启用或无法隔离的企业不强制跳转。两个域名共用同一套生产服务，与蓝绿槽位无关。正式域 https://ai-platform.zhuojianai.com 和旧域 https://ai-platform.staging.zhuojianai.com 均须通过实际登录、嵌入和电脑及手机业务页面验收。保留各自登记的授权与分发来源。

## Read first

1. Read `SKILL.md` and `skill-version.json`.
2. For updater or release work, read `references/skill-updates.md`.
3. When editing inside the monorepo, also follow the repository-root `AGENTS.md`.

## Commands

```text
python -m pytest -q
python C:/Users/王鑫涛/.codex/skills/.system/skill-creator/scripts/quick_validate.py .
python scripts/build_release.py --output-dir <temporary-directory>
```

## Hard boundaries

- `skillVersion` versions this repository; `contractRevision` versions SaaS integration. Never copy one into the other.
- New subsystems default to contract `2.5`; ordinary maintenance preserves an existing supported revision.
- Stable updates come from the registered first-party HTTPS catalog and immutable versioned assets, never from `main`. GitHub is source only.
- Do not place credentials, local environment files, release archives, or generated caches in Git.
- Changes here do not authorize SaaS, ECS Runtime, or business-system deployments.

## Workflow

- Use a dedicated worktree and feature branch; never implement directly on `main`.
- Stage explicit files, run the relevant tests, and open a PR.
- Updater, release builder, version metadata, and contract migration logic are single-flight areas.
- Every completed change adds one file under `docs/handoff/` with commands and results.
- A stable release requires a clean merged `main`, a versioned changelog entry, full tests, package verification, and a public no-login install check.

## Layout

- `SKILL.md`: short user/agent entrypoint.
- `references/`: conditional operational and contract details.
- `scripts/`: deterministic validation, publishing, and update helpers.
- `schemas/`: supported subsystem contract schemas.
- `assets/`: generated subsystem and administrator Runtime templates.
- `tests/`: behavior and security regression tests.
