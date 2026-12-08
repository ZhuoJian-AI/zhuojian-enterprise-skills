# 独立 Skill 与研发通道

开发说明与普通员工业务插件分别安装。研发者从企业网页“系统研发”获取独立 `zhuojian-subsystem-builder`；已有独立安装继续通过原更新器更新，不要求重新接入业务账号。通用 Skill 不按公司复制；企业服务器、项目与数据通道按 Runtime 的 `enterpriseKey`/`runtimeId` 解析独立交接 Skill，见[企业交接自动同步](managed-handoff-skills.md)。

先读取本人真实身份、有效角色及获权工具目录。既有企业插件研发工具继续使用，具体执行能力由服务端核权；只有业务查询工具时不得报告服务器部署可用。企业管理员身份、Skill文件或插件名称本身都不授予研发权限。已有独立 SSH 开发授权时可继续使用原访问档案，不把服务器凭据写入插件或交给员工业务调用。

旧完整插件曾携带开发 Skill。升级为业务包前，研发者先补齐独立 Skill；宿主更新只替换该插件自身文件，不能清理用户其他独立 Skill、SSH 档案、企业登录、项目或业务数据。原配对、授权、安装及更新接口保持兼容；已缓存旧版本或未热刷新会话按真实宿主状态报告，不把说明修改当作客户端已完成迁移。

选择插件服务器开发时仍按[可选插件研发执行端](plugin-runtime-bootstrap.md)逐机核验；SSH直接部署与插件研发分别记录。 使用研发插件发布后，同样按[子模块呈现验收](platform-project-registration.md#子模块呈现验收)核对员工入口和本次承诺的业务插件能力。Skill发布不改造其他服务器、不重发业务子系统、不修改人员授权。

## 存量项目基线核对

- 开发开始前用当前连接调用 `get_identity`、`discover_development`。按本人企业和目标项目编号使用返回的 `projectId`、`runtimeId`、`workspaceId`，保留这组参数贯穿本轮调用。同名项目按编号定位。已经登记正式项目工作区时，不拿旧聊天、本机副本或 Runtime 的通用工作区代替。项目尚无工作区且具备相应权限时，通过登记的项目入口打开源码后再核对。同一项目有多个 Runtime 时，按本轮目标发布入口的登记选择，保持工作区与线上查询同一目标。已经获权的独立 SSH 研发沿用登记的实际仓库、主机和发布入口，从该入口的运行回执、已验证部署记录或运行镜像来源取得线上提交。
- 用 `development_read` 核对该工作区的 Git 分支、完整 HEAD、未提交改动和仓库 `AGENTS.md`（如存在）。对同一项目用本次核对的新 `requestId` 调用 `development_runtime(operation="status")`，用这次返回的 `jobId` 调用 `development_job`，读到实际运行的完整提交。草稿也可能已有试运行版本。只有项目状态与运行回执都支持从未发布，且没有在途发布时，才按无线上版本处理。404、403、超时或找不到 `release.json` 本身不证明从未发布。
- 已有运行版本时，在正式工作区验证这个完整提交存在，并且是计划改动分支 HEAD 的祖先。用获权研发执行入口运行 `git cat-file -e "<SHA>^{commit}"` 和 `git merge-base --is-ancestor <SHA> HEAD`，分别检查退出码。HEAD 可以包含计划内的额外提交。用 `git log <SHA>..HEAD` 核对未上线提交的归属和本轮范围，尤其留意线上回滚后仍在分支里的旧改动。线上提交缺失、分支落后或分叉时，在相应权限内从该项目的登记 Git、受保护备份或当前工具提供的项目恢复入口找回实际提交和历史，在保留未提交改动及未发布提交的前提下接续。可以从实际运行提交切出独立分支并移植必要改动。恢复后再核对对象、祖先和 Git 状态。避免强制重置、复制线上文件冒充 Git 历史或另建同名项目。只具备只读权限或仍无法确认版本时，记录实际工作区、线上 SHA 或查询结果、Git 状态和具体障碍，继续能做的只读排查。
- 交接和发布记录中留实际项目、工作区、线上 SHA、开发分支和候选 SHA。发布前重新读取当前运行提交，确认它仍被候选提交包含。若已变化，按新基线接续并重跑受影响的测试和预检。用核对后的候选 `sourceCommit` 预检，用当前运行提交作 `expectedCurrentCommit`。只有确认首次发布且无运行版本才用 `none`。

## 项目级首次发布

1. 用 `get_identity` 核对本人和企业。以 `discover_development` 返回的 `projectId`、`workspaceId`、`runtimeId` 和发布能力为准。用 `development_read` 查看项目目录和 Git 状态。有源码时先核对现有分支、提交及本地改动。
2. 静态页面或「页面 + Python + SQLite」标准应用在开发修改期**先在开发者本机直接试跑验收**（如 `python -m http.server`、`python app.py` 或 `uvicorn`，无需本机安装 Docker，不直连生产库），确认页面与业务逻辑无误后再导入项目工作区。工作区为空或没有提交时，从原制作会话的交付文件、本人获权的本地目录、源码压缩包或 Git 仓库找回已有版本；确认归属、文件清单和导入范围后导入同一工作区，保留已有文件。若找不到原源码，记录已核对的位置并请负责人提供具体来源，样例、空提交和新生成项目不能代替已制作的源码。
3. 当工具目录提供 `development_prepare_standard_app` 且当前项目属于静态页面或「页面 + Python + SQLite」标准应用时，**优先调用 `development_prepare_standard_app`** 自动补齐协议 2.5 `subsystem.json`、双域 SSO 网关壳、`Dockerfile`（复用预构建基础镜像，免容器内 `pip install`）和 `compose.yaml`，生成可审阅差异、自动提交并触发首发预检（缺少 `accessScope` 时先向负责人确认使用范围：仅本人可用 / 企业内共享 / 按部门）。不要手写 `Dockerfile`、手动拼接 `/api/integration/manifest` 或在只读容器里硬装依赖。非标准应用则按项目要求验证、暂存并用 `development_commit` 提交完整 40 位 Git SHA，再以同一组项目参数和 `sourceCommit` 调用 `development_runtime` 的 `preflight` 并通过 `development_job` 跟踪 `jobId`。缺完整提交时可能返回 `exact_source_commit_required`，从上一步补齐原源码和提交。机器级 `doctor` 对项目授权返回 403 属于预期，直接继续项目预检。确认是从未发布的草稿且没有在途发布时，`status` 缺 `release.json` 属于预期。
4. 预检通过后用同一 `sourceCommit` 调用 `deploy`。确认从未发布且无运行版本才传 `expectedCurrentCommit: "none"`；若首次候选已部署但尚未完成首次 SaaS 登记、需要修复重发，传当前运行中的精确 40 位提交 SHA 作为 `expectedCurrentCommit`（插件通道会自动附加 `--replace-unregistered-initial`，在完成首次登记前支持多次修复替换，无需另建新项目）。已有已登记运行版本同样传已观察的完整提交。按原 `jobId` 核对失败或成功以及运行版本，再依实际发布回执校验和完成登记。发布、登记及获权用户实际访问分别验收。
