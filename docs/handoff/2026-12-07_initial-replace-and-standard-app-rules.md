# 2026-12-07 首次未登记候选多次修复与标准应用优先指引（1.1.76）

## 变更范围

- `skills/core/zhuojian-subsystem-builder/assets/admin-runtime/host/runtime_admin.py`：修复 `verify_unregistered_initial_replacement` 在首次未登记候选已替换过一次后因 `history` 非空而拒绝二次替换的死锁；当且仅当 `status == "awaiting_platform_registration"` 且 `history` 中全部条目均带 `registrationStatus == "never_registered"`、精确匹配 `expected_current_commit` 且 live SaaS `GET /api/v1/ecs-publisher/modules/{slug}` 返回 404 时放行替换。存在任何已登记历史、畸形历史或回退到 `never_registered` 条目时仍严格拒绝。
- `skills/core/zhuojian-subsystem-builder/tests/runtime_host/test_unregistered_initial_replacement.py`：补充连续多次未登记替换通过、混合历史/畸形历史在发网前即被拦截的回归单测。
- `skills/core/zhuojian-subsystem-builder/SKILL.md`、`references/plugin-development.md`、`references/guided-development.md`、`references/direct-ecs-deployment.md`：写入静态页面及「页面 + Python + SQLite」标准应用「先在开发者本机免 Docker 试跑验收 → 推入工作区后优先调用 `development_prepare_standard_app` 自动补齐协议 2.5 壳与预检 → 首次未登记候选可带当前精确提交 SHA 多次替换」规则。
- `skills/core/zhuojian-subsystem-builder/skill-version.json`、`CHANGELOG.md`、`tests/test_contract_versions.py`：版本号升至 `1.1.76`（契约 `2.5` 不变），补齐指引合约单测。

## 验证命令与结果

- Windows (`ai-platform-backend` venv):
  - `python -m pytest tests/test_contract_versions.py tests/runtime_host/ assets/admin-runtime/host/tests/ -q -ra` → `338 passed, 1 skipped (POSIX-only), 80 subtests passed`
- Linux POSIX (`COA-CI`, `TMPDIR=/mnt/coa-ci-native/tmp`):
  - `python -m pytest tests/test_contract_versions.py tests/runtime_host/ assets/admin-runtime/host/tests/ -q -ra` → `339 passed, 0 failed, 0 skipped, 80 subtests passed`
  - `python -m pytest skills/core/zhuojian-subsystem-builder/tests/ --ignore=skills/core/zhuojian-subsystem-builder/tests/test_native_template_responsive.py -q -ra` → `974 passed, 213 subtests passed`（仅 `test_runtime_storage_bootstrap.py` 1 项因该共用 venv 未装 `oss2` 未测）
- 发行构建干跑（提交后执行）：`scripts/build_release.py --source-dir . --tag bundle-v1.4.81-dryrun ...`
