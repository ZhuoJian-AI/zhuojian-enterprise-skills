# 网页与企业插件同权（1.1.81 本地候选）

模板的网页与签名 Action 共用业务授权。旧 Manifest 的 `aiEnabled` 可省略，true 和 false 均兼容。接入校验继续核对 Action 归属、签名、数据范围、确认、幂等及版本。登记的锚点校验当前页归属，覆盖部分操作即可。

本地验收从 `skills/core/zhuojian-subsystem-builder` 运行 `python -m pytest -q`，覆盖模板路由、Manifest、接入校验、提醒、专业 AI 和交付绑定。ai-platform 的候选交接记录同源文件、打包和实测回执。后续发布由维护者按独立 Skill 和 SaaS 的现有入口确定。

源绑定保留 SaaS 基线 `8d8a845e` 的多容器 Runtime 文件，取原有发布源码字节，SHA-256 为 `e73e20ad93f7470473b476d494912aeffdd64d6211a24d09f2e8bd241598dad4`。独立仓库的旧版快照少了该实现，直接覆盖会使 SaaS 内嵌分发退回旧行为。

## Antigravity 审查修正（1.1.82 本地候选）

无参 Action 使用空的封闭输入，写操作支持全可选字段。查询可省略分页参数，查询声明分页和导出均校验整数 limit 的上限 500。灼见运营工作台原 Manifest 语义校验 0 错误，18 个 Action 逐项通过端点契约校验。
