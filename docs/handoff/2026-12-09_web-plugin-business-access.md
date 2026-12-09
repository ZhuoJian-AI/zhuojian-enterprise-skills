# 网页与企业插件同权（1.1.81 本地候选）

模板的网页与签名 Action 共用业务授权。旧 Manifest 的 `aiEnabled` 可省略，true 和 false 均兼容。接入校验继续核对 Action 归属、签名、数据范围、确认、幂等及版本。登记的锚点校验当前页归属，覆盖部分操作即可。

本地验收从 `skills/core/zhuojian-subsystem-builder` 运行 `python -m pytest -q`，覆盖模板路由、Manifest、接入校验、提醒、专业 AI 和交付绑定。ai-platform 的候选交接记录同源文件、打包和实测回执。后续发布由维护者按独立 Skill 和 SaaS 的现有入口确定。
