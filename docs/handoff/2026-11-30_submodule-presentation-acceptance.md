# 子模块呈现验收

适用于子系统新上线、迁移或子模块调整。用需求和原入口建立本次应呈现的业务区清单，逐项核对线上有效登记、员工授权、工作台与应用内入口，以及约定给企业插件使用的操作。发布入口和插件研发入口均指向同一验收说明。

对于从原系统侧栏迁入嵌入式工作台的业务区，登记逐项前后映射。桌面左栏和手机抽屉呈现获权业务区与管理入口，内嵌区显示业务内容和页内操作。用真实角色从同一入口实点并留整页截图，独立备用入口另验。

## 验证

- 在 Core Skill 目录运行 `python -X utf8 -B -m pytest -q -p no:cacheprovider tests/test_register_subsystem.py tests/test_publish_subsystem.py tests/test_manifest_schema_versions.py tests/test_navigation_adapter.py tests/test_acceptance_identity_report.py`，93 项通过。
- 用 Skill Creator 的 `quick_validate.py` 检查 Skill 入口，用 `git diff --check` 检查补丁。比对本机实际安装，核对三份说明与候选内容一致，入口链接可解析。

本次修改仅更新发布验收说明。正式分发仍走 Skill 的版本、合并、构建与稳定目录流程。
