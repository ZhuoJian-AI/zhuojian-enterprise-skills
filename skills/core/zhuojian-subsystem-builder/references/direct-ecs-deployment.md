# ECS 直接发布

本流程替代 GitHub 和 Coolify。业务 AI 在企业 ECS 的本地 Git 仓库中开发，通过 Docker、Nginx 和灼见 ECS 登记凭证完成发布与同步。小白只描述业务并确认结果。

## 不变量

- 项目真源默认是 `/srv/zhuojian/repositories/{companySlug}-{applicationSlug}` 的服务器本地 Git 仓库，不配置远程地址也能工作；业务负责人电脑或 GitHub 中的副本不能自动取代它。
- 一个 `applicationSlug` 永远复用同一项目目录、域名、回环端口、数据目录、原有契约凭证和容器名。新系统使用 `2.5` 四类分用凭证；维护现有 `2.4` 系统时保留单个历史凭证。
- 一个模块系统可包含多个 `moduleKey`；新增子模块不创建新域名、新项目目录或新数据库，除非确实需要独立故障/数据/发布边界。
- 发布可用性按 [子系统可用性与维护提示](subsystem-availability.md) 执行：测试和构建时继续服务旧健康版。当前单实例 Runtime 为一致数据备份和避免启动后台任务双写，在实际停机切换前进入受控维护，健康通过后才重开；明确有维护窗口，不宣称零停机。AI 可按已有具体业务发布授权完成，不另设负责人逐条批准或网页步骤。
- 生产容器只暴露一个 `127.0.0.1:<port>` 给 Nginx；数据库、Redis 和内部 API 不映射公网端口。
- 部署只能使用已提交的完整 Git SHA。默认发布要求规范目录工作树干净；多人任务可用独立 worktree 和 `--source-commit`，冻结该提交的归档构建，不读取共享目录的未提交文件。镜像使用 commit SHA 标识，成功版本写入发布记录，禁止使用裸 `latest` 作为回滚依据。
- 模块 Secret 保存于 `/etc/zhuojian/apps/{applicationSlug}.env`，权限 `0600`，不进入项目目录、Git、日志或回复。
- 需要持久文件时默认建立 `/srv/zhuojian/data/<applicationSlug>/files`，把 `FILE_STORAGE_DRIVER=local` 和 `FILE_STORAGE_ROOT=/data/files` 写入模块 Secret。模块必须通过统一存储适配层访问稳定 `storageKey`。环境明确为 OSS 模式时，部署入口才向文件网关创建或复用项目身份并注入 `FILE_STORAGE_GATEWAY_URL` 和 `FILE_STORAGE_TOKEN`；模块永远不能获得 OSS AccessKey。
- 迁入已经初始化的同企业服务器时，先执行[已有Runtime归并](region-migration.md#同企业归并到已有runtime)，不重跑首次发布/ensure-app，不覆盖目标profile或重生成原应用Secret。已获SaaS实际证明的旧入口经`adopt-origin`受管记录后，发布SDK用`--application-slug <原slug>`；仍核真实运行镜像/commit与平台原app UUID，不把目录复制当登记。无该记录的普通应用继续严格使用默认后缀。

### 迁移后保留补充内网

应用原主网用于 SaaS/SSO 出站，另有只读数据桥时，不把一次 `docker network connect` 当作持续部署配置。已获企业负责人授权的 AI 可用 root 在 `/etc/zhuojian/network-attachments/`（root700）创建对应 `<applicationSlug>.json`（root600），无需另找 SaaS 管理员；业务 HTTP 接口、Manifest、`release_metadata` 和发布 SDK 不修改宿主网络权限。记录严格形状如下，示例值必须取自目标真实 profile 和已存在网络的只读检查，不能直接照抄：

```json
{
  "schema": 1,
  "contract": "root-approved-network-attachments-v1",
  "application_slug": "orders",
  "runtime_alias": "target-runtime-alias",
  "organization_id": "actual-organization-uuid",
  "environment": "staging",
  "enterprise_key": "actual-enterprise-key",
  "networks": [{"name": "existing-readonly-network", "id": "actual-64-character-lowercase-docker-network-id"}]
}
```

记录最多批准两个不同的补充网络。Runtime 拒绝符号链接、非 root 所有、可被其他用户改写的路径、错误身份、重复/未知字段、同名重建后的不同 ID，以及非本机原生 `internal` bridge。原生 IPAM 的 `IPRange` 仅允许缺失或空值。网络需提前创建并验收；此记录不会创建网络、改平台权限、打开防火墙或注入业务凭据。

普通 `deploy` 和 `rollback` 在恢复/停止旧容器前及切换前检查记录和真实网络，`start_container` 再次验证。存在记录时保留原主网，使用 `docker create`，按批准 ID 连接补充网络，确认仍为 stopped 和准确网络集合后才 `start`，启动后再次核 ID；连接失败保留 stopped 容器用于诊断。上层发布失败仍执行既有版本恢复协议，不删除业务数据。没有记录的应用继续使用原 `docker run --detach` 路径。修改或撤回记录必须由维护方持 Runtime 锁并评估业务链路，不能由业务代码临时移除检查。安装 helper、创建真实审批记录、实际部署/回滚和业务读回分别验收，Skill 更新本身不等于已连接内网。

应用启动会立即执行同步或其他后台任务时，补充网络必须在第一次start前就位；用“启动后立刻connect”无法保证这一点。验收在真实最终容器中读回数据，不以宿主机或新建探针容器成功代替；无审批记录的既有应用及OSS原主网保持原行为。

## 已有项目的开发基线

修改或增加功能前，先只读记录服务器项目的 Git HEAD、工作树状态和最近提交，再与当前可用的业务负责人本地副本或远程 Git 比较。比较完成前不得执行拉取、重置、覆盖目录或部署。

多人共享 root 是本流程允许的维护方式，不新增个人账号或 SaaS 管理员审批。每个任务从受管仓库建立独立分支/worktree，并读取 `release.json.current.commit`；当前运行提交可能在任务分支上，不能只看规范目录 HEAD。任务集成必须包含运行提交，helper 在 Runtime 锁内执行祖先检查；迟到任务先合并较新的业务功能并重新验收。AI 把 preflight 返回的 `expectedCurrentCommit` 原样传给 deploy，期间其他任务已发布则拒绝本次过期发布。helper 为运行/候选提交保留 `refs/zhuojian/releases/<SHA>`，任务分支清理不能删除这些源码恢复引用。需要回到已记录旧版时使用显式 `rollback`，不是伪装成正常更新。

- 服务器提交领先、双方历史已经分叉，或服务器存在尚未同步的源码修改时，先从服务器拉取项目到独立工作区，并从服务器状态创建本次开发分支。本地已有的新功能只能合并到这个基线上，不能反向覆盖服务器。
- 服务器存在未提交修改时，先逐项区分源码与运行数据。经审查的源码用明确文件清单创建提交或补丁；`.env`、Secret、数据库、上传文件、日志、缓存、依赖目录和构建产物不得进入 Git，也不得随项目同步。
- 本地或远程提交只有在确认完整包含服务器 HEAD、且服务器没有额外源码修改时，才能作为更新后的基线。双方分叉时保留服务器行为，再合并本地新增功能；冲突不能靠覆盖目录解决。
- 只有负责人明确指定另一份权威源码，或服务器经核实只有镜像、编译产物、生成文件而没有可验证的源码仓库时，才不采用服务器基线。例外必须在交付回复中说明。

任何情况下都不得使用 `git reset --hard`、强制推送或删除服务器项目目录来完成同步。运行容器内的临时手改不是可信源码；发现这类改动时先报告差异，不能悄悄复制回项目。

## 首次发布

1. 读取 `/etc/zhuojian/runtime.json`，确认企业、组织 UUID、域名后缀、目录、端口范围、构建能力和登记凭证引用。
2. 用 `scripts/scaffold_subsystem.py` 在规范项目目录建立骨架，把 Runtime 档案中的 `enterpriseKey` 传给 `--company-slug`，把平台组织资料或已核对的公司名称传给 `--company-name`；开发AI按已确认业务显式传 `--record-access personal-created|enterprise-shared`，不让管理员选择技术范围，混合业务逐Action设计。若目录已存在，检查现有项目，禁止覆盖。
3. 在开发代码前先设计 Action 目录；页面按钮和 `/api/integration/actions/{actionKey}` 必须调用同一个业务服务函数。
4. 初始化本地 Git，提交可审查的初始版本。不得创建 GitHub 仓库、GitLab 仓库或 Coolify Application。
5. 运行源码、Schema 和业务测试。失败时修代码，不发布半成品。
6. 为 `applicationSlug` 分配并持久记录一个未占用回环端口，建立：

   ```text
   /srv/zhuojian/deployments/<applicationSlug>/release.json
   /srv/zhuojian/data/<applicationSlug>/
   /srv/zhuojian/data/<applicationSlug>/files/.tmp/
   /etc/zhuojian/apps/<applicationSlug>.env
   /etc/nginx/conf.d/zhuojian-<enterprise>-<applicationSlug>.conf
   ```

7. Runtime 为新系统生成 Manifest、SSO、Action、Event 四类 `2.5` 项目凭证和 `SESSION_SECRET`；维护已有 `2.4` 系统时复用 `ZHUOJIAN_INTEGRATION_SECRET`，不得自动升级。Secret 写入受控文件，普通更新不由业务 AI 手工轮换。含文件能力时按环境档案注入存储配置。后续更新复用原存储模式和稳定 `storageKey`；从硬盘迁移 OSS 必须单独执行。
8. 先按[发布与开放规则](#发布与开放规则)校验冻结提交的候选 Manifest。通过后，从冻结提交构建 `zhuojian/<enterprise>/<applicationSlug>:<commitSHA>`。首次发布没有旧服务；更新时构建期间继续服务旧版，实际切换前记录持久恢复事务、返回真实维护信号并停止原实例，完成代码/数据/配置备份及读回校验后才启动新实例。新容器回环 `/health` 通过后重开 Nginx；备份或候选健康失败时先恢复原容器并检查健康，再恢复入口及平台登记状态。后台同步/定时器可能写数据的系统不能直接双起；数据库迁移仍须兼容旧版本，代码回退不自动撤销业务数据或外部副作用。
9. 为 `https://<applicationSlug>.<domainSuffix>` 写入 Nginx Host 路由并签发/复用 HTTPS 证书。验证证书、`frame-ancestors`、Host 隔离、`/health` 和 Manifest。
10. 运行 `validate_endpoint.py` 和 `e2e_acceptance.py`。它们只算登记前技术预检，不得冒充真实员工 SSO 验收；任一项失败都不得登记版本。
    对实时会话或严格 Action 范围检查的系统，虚构身份不应获得业务数据。可显式使用 `e2e_acceptance.py --expect-query-denied` 验证 401/403 及不泄露数据；200、404、网络或服务错误仍失败。此模式不验证获权执行，发布后必须另做真实测试员工的成功查询、范围隔离和撤权检查，不得把拒绝探针当成业务验收，也不得放宽鉴权以满足旧脚本。无需导出时不传 `--export-action`。
11. 使用 `scripts/publish_subsystem.py --use-running-release` 登记已运行 commit、`baseUrl`、镜像引用和 Runtime 管理的当前契约凭证；脚本根据 Manifest 在 `2.4` 单凭证与 `2.5` 四凭证之间选择，从受控 Secret 文件读取且不打印。灼见检查域名、组织、健康与 Manifest 后自动激活合法候选并返回 `healthy`。先核对自动初始化授权会覆盖哪些人，再按该系统的验收名单与业务角色开放。
12. 按 [平台项目归属与入口验收](platform-project-registration.md) 由 AI 核对企业 Runtime 目录、应用 UUID、真实域名和平台实际登记状态，再用获权员工真实入口完成桌面和手机视口业务验收及原站兼容验证。企业应用不重复登记为外层独立项目；普通创建、更新和既有系统对接不要求平台管理员前端操作。平台 Console 公共能力的回归由 SaaS 维护方承担，不能变成每个企业任务的外部批准门槛；技术 healthy 本身仍不能代替员工业务验收。

## 发布与开放规则

发布及员工入口验收涉及导航时，按[员工工作台导航](module-navigation-migration.md#员工工作台导航)核对候选 Manifest 和上线后的实际菜单。

1. **先校验，再切换。** 在冻结提交的独立工作树运行 `python <skill>/scripts/validate_source.py --path <候选工作树>`，同时核对目标 Runtime 的能力和预期当前版本。使用动态 Manifest 时，还要从同一候选在隔离环境导出实际 Manifest，按相同的操作权限校验规则核对。已有多范围操作需要以最近成功登记且经核实的清单为基线，才传 `--permission-baseline <已核对基线>`。新增或改变边界的 Action 使用已实现的固定权限语义。校验失败时报告具体 Action 或页面，保持上一版服务，修正候选后重试。
2. **登记后先验收。** 容器健康及平台登记 `healthy` 都通过后，在原工作台确认该系统已获授权的管理员、开发者可以打开新页。模块上简短标明验收人员和按角色开放的方式。用该系统的实际页面与 Action 授权核对可见性，研发项目成员身份或企业共享的「系统研发者」身份单独不能作为验收范围依据。若平台的自动授权覆盖超出该系统验收名单，按目标实例支持的系统限定授权处理。对支持关闭默认自动授权的首次登记，先用 `--initial-access-policy disabled`，再由管理员确认该系统的验收权限。不得用该参数改写既有应用的持久授权。
3. **再开放业务角色。** 管理员为明确的业务角色勾选新增页面和对应操作，并核对数据边界。新版若继承原应用的授权，发布前先核对实际继承结果，不能把「可以看到原系统」当作有权使用新增页。保留已授权的原页面、操作和管理员明确停用；用测试账号验证验收成员可见、未开放的业务成员不可见，以及开放后只得到选定资源。
4. **登记卡住时恢复当前系统。** 回执未知先读 Runtime 状态和 SaaS 回执，确认当前版本及最后成功登记版本。确认候选登记被拒且普通更新门禁关闭时，用原 Runtime 的受控回退恢复上一成功登记镜像，重新登记并读回健康，再发布已过校验的修正版。保持备份、预期版本和发布锁；不手改发布状态、不扩大研发通道权限。对只有首次未登记候选的系统，走该 Runtime 已支持的首次候选修复流程。
5. **按入口验收。** 共用 SaaS、企业独立员工工作台和各自 Runtime 若各有登记记录，逐入口核对实际镜像、两种账号的可见性以及模块说明。Skill 更新、源码或镜像上传、登记成功和员工看到页面分别记录。

## 后续更新

```text
比较服务器 Git 与其他副本；服务器较新或有独有源码时先从服务器建立基线
→ 读取服务器现有 Git、subsystem.json 和 Manifest
→ 保留 applicationSlug、域名、端口、数据目录和 Secret
→ 以数据库迁移兼容旧数据
→ 页面与 Action 回归测试
→ 任务 worktree Git commit，合并当前运行版本
→ 校验冻结候选 Manifest、登记基线和验收名单
→ preflight 记录 expectedCurrentCommit
→ deploy --source-commit <完整SHA> --expected-current-commit <preflight结果>
→ 从冻结提交构建镜像，受控维护下完成一致备份及切换
→ 新容器健康后重开入口
→ 失败则回到上一健康镜像
→ publish_subsystem.py --use-running-release 同步同一个应用的 Manifest
```

登记脚本的 `--project-path` 可使用本任务的干净 worktree；不得为了满足旧版 SDK 的工作树检查，提交、stash 或清除其他负责人在规范目录中的未完成工作。

Manifest 同步负责让灼见看到新增、修改或停用的子模块、页面、Action 和事件。同步通过后候选自动成为生效版本；只在核对目标平台实际继承范围与本轮开放名单一致后验收；管理员明确拒绝的资源和停用状态保持不变。事件声明只更新目录，不创建系统间投递路由。

回滚同样必须经过发布闸门并重新登记，不能只换本地容器：

```text
zhuojian-runtime rollback <applicationSlug> [--commit <commitSHA>]
python <skill>/scripts/publish_subsystem.py \
  --project-path <项目目录> \
  --base-url https://<applicationSlug>.<domainSuffix> \
  --use-running-release
```

第一条成功后状态是 `awaiting_platform_registration`，第二条把实际运行的旧 commit、Manifest 和凭证重新交给 SaaS 核对。只有返回 `healthy` 才算平台登记完成；不得把本地健康误报成平台已经可用。

### 备份与历史保留

更新和回滚在启动候选前自动创建本机恢复点；每天的备份任务也生成同样的 v2 归档。归档包含 `data/`（受管本地数据库及文件）、`config/`（发布记录、应用环境、原 Nginx）和 `code/repository.bundle`（所有 Git refs、HEAD、当前运行提交）。Git bundle 经 verify 和独立克隆读回，压缩包完整读取及 SHA256/大小进入相邻 manifest；源码未提交修改不会被当成已保存代码，AI 应先提交自己的任务文件，保留其他任务工作树。独立数据库、NAS、道讯及 OSS 对象不包含在本机目录归档里，须按各自数据归属另行备份。

本机 manifest 明确 `offServer:false`。只有独立 OSS 备份上传器返回精确对象版本、完整读回校验和远端回执，才可称机外备份。不要以 Git 存在服务器、OSS 已配置或上传请求成功代替恢复证据。helper 不剪裁发布历史、不执行全局 prune、不自动删除旧备份或任务分支；清理须限于已核实对象，运行版/回滚版、未合并工作和未确认远端可恢复的备份均保留。

迁入既有应用时沿用其原持久授权策略和原健康Manifest。先以相同运行版本完成纯语义预检，再显式登记同一app；不要用`--initial-access-policy disabled`试图冻结既有授权。原策略、受管开发者grant、业务角色和Action在重登前后分别精确比对，新的部署Runtime归属不能带来新的员工权限。原声明与基线匹配时，重登不要求修改业务代码或重新构建镜像。

## 发布登记接口

业务 AI 的首次发布和后续更新使用同一个接口：

```text
POST /api/v1/ecs-publisher/modules/register
Authorization: Bearer <ECS Runtime 登记凭证>
```

请求字段：

- `application_slug`、`application_name`：从已验证的 Manifest 取得；
- `base_url`：普通应用严格等于 `https://{applicationSlug}.{runtime.domainSuffix}`；同企业迁入已有Runtime，仅在实际新能力、原平台受管release/app双origin、源inactive及逐应用采用记录都核验后保留原入口，不使用任意客户端alias；
- `2.5` 请求使用 `credentials`：包含 Runtime 管理的 `manifest_access_token`、`sso_exchange_token`、`action_signing_secret`、`event_signing_secret`，四值有固定类型前缀且互不相同；
- `2.4` 兼容请求使用 `integration_secret`：值来自已有 `ZHUOJIAN_INTEGRATION_SECRET`。两种字段必须且只能出现一种；
- `source_commit`：经 Runtime 核对的实际运行完整 commit SHA；多人任务不得误用规范目录仍停留的旧 HEAD；
- 镜像引用由 Runtime 从真实运行容器核对后自动登记，业务 AI 不填写；
- `release_metadata`：不超过 64 KiB 的非敏感部署摘要。

平台根据 Runtime 凭证自动锁定 `organizationId`、`enterpriseKey` 和域名后缀，业务 AI 不能改写这些身份。只有返回 `healthy` 才表示候选已验证并自动成为生效版本；返回 `failed` 时不接受候选，已有健康版本继续生效。重复提交同一 commit 必须幂等，较新的候选取代尚未完成的旧候选，迟到的旧登记不得覆盖新版本。

查询当前 Runtime 自己发布的模块使用：

```text
GET /api/v1/ecs-publisher/modules/{applicationSlug}
Authorization: Bearer <ECS Runtime 登记凭证>
```

## 自动登记的最小权限

管理员初始化 ECS 时安装的登记凭证必须绑定：

- 一个 `organizationId`；
- 一个企业 `enterpriseKey`；
- 一个允许的域名后缀；
- 可选的固定 ECS 公网地址；
- 具体能力以已部署的 Runtime API 和 `platform-capabilities` 结果为准；同企业登记、能力发现、对接计划与授权配置按已确认业务范围自助执行，不把凭证误当成只能登记单个模块。

登记服务必须拒绝 localhost、私网/元数据地址、非 HTTPS、跨企业组织 ID、后缀外域名、危险重定向和不合格 Manifest。Runtime 身份不赋予跨企业访问；员工业务执行仍遵守既有员工和数据权限。AI 的服务器维护权限来自企业已提供的 root 连接，不能把 SaaS 凭证当作 SSH 凭证。

如果目标灼见环境尚未部署 Alembic `0048_ecs_publisher_runtime` 和 `/api/v1/ecs-publisher` 路由，发布应停在“模块健康、等待平台升级”，不得退回 GitHub/Coolify或向业务用户索要平台管理员 Token。平台升级后直接重跑发布登记，无需重建模块。

## 故障边界

- `build`：依赖或 Dockerfile 失败，保留当前健康容器和数据，修代码后重新提交。
- `health`：容器未监听 `0.0.0.0:8000`、环境变量缺失或 `/health` 非 200，拒绝切换 Nginx。
- `routing`：DNS、80/443、证书或 Nginx 问题，修管理员底座，不修改业务数据。
- `contract`：Manifest、SSO、Bridge、Action 或 Event 不合格，修业务代码或 Skill。
- `registration`：登记凭证失效、域名超范围或平台接口缺失时，首次发布的 SaaS 入口保持关闭；已有应用继续使用旧健康版本并标记候选失败。两种情况都不能自动扩大凭证。
- `storage`：ECS、本地 Git、数据库或固定文件目录存在丢失风险时停止发布并完成同一恢复点的快照/备份；本地目录、磁盘阈值或权限未验证时不得把文件写入容器层或公开静态目录。
- `object-storage`：环境明确选择 OSS 时，Bucket、网关或企业/系统前缀授权未通过则停止发布或迁移；已获权 AI 可维护 root 私有配置，但不得把 OSS 根凭据放进业务应用、仓库、日志或回复，也不得静默切回本地模式。


## 首次候选未登记时的修复

首次发布已启动候选，但登记前契约验证失败时，不手工改 release 状态或登记一个未通过验证的版本。修复并测试新源码后，可在本机运行：

```text
zhuojian-runtime deploy <applicationSlug> --source-commit <修复提交> --expected-current-commit <首次候选精确SHA> --replace-unregistered-initial
```

该入口只接受尚未完成首次 SaaS 登记的候选（允许 `history` 中仅包含 `registrationStatus: "never_registered"` 的未登记旧候选，支持首次登记前多次修复替换；一旦存在任何已登记发布历史则拒绝），并通过已有 Runtime 身份实时验证 SaaS 模块不存在。平台已有记录、网络失败、身份不符或 SHA 变化都拒绝；源提交、Docker 身份、备份、受控维护和失败恢复继续使用原流程。从未登记的旧候选会保留历史标记，但不作为健康回退点。更新 Runtime helper 后才能使用此参数，不能只更新文档。
