# __APPLICATION_NAME__ 开发规则

## 员工工作台双域接入

所有企业新建、复制或从模板生成的系统，首次交付就必须同时兼容两个员工工作台生产域名。对外统一展示正式域。逐企业验证并启用后，新签发的员工网页入口使用正式域，旧书签由公共工作台保留路径、参数和锚点并接续登录。未启用或无法隔离的企业不强制跳转。两个域名共用同一套生产服务，与蓝绿槽位无关。员工工作台正式入口为 `https://ai-platform.zhuojianai.com`，旧入口 `https://ai-platform.staging.zhuojianai.com` 继续提供生产服务。现有 API、登录交换、插件市场、回调和更新地址保持各自登记的来源。其他自定义平台按原配置隔离。

- 同时检查 Runtime 生成的 Nginx、应用中间件与实际业务页面的每一条 CSP `frame-ancestors`，以及 SSO 的 Referer 来源校验。仅信任准确登记的 HTTPS 来源，禁止通配符和后缀匹配。
- 校验本次 SSO 来源及交换结果后，把实际父页来源保存在本次服务端会话中。bootstrap、ready、刷新及导航消息沿用这个来源，接收时核对来源、窗口和启动随机数。旧会话缺少来源时重新从工作台进入。
- 升级工具不会自动重发存量项目。逐项目核对运行镜像、Git 提交、已登记版本和额外别名。按原发布入口备份、测试、更新、登记和回读，保留业务数据与权限。已有额外别名时按原登记合并，不可覆盖。
- 电脑和手机分别从两个已登录的员工入口打开实际业务页面，复测老书签、已有缓存及新会话。确认 SSO 跳转与落地页全部策略、可信 ready 和业务正文，另测未登记来源被拒绝。静态首页、健康检查或 HTTP 200 均不足以判定接入成功。未通过时保留原入口。


- 本系统属于 __COMPANY_NAME__ 企业，企业标识 `__COMPANY_SLUG__`，应用标识 `__APPLICATION_SLUG__`，当前子模块 `__MODULE_KEY__`。
- 界面默认使用原生光标和静态入口卡片，不加 TargetCursor、四角鼠标跟随或翻转后二次进入。电脑单击、手机单次轻触、键盘激活直接走原授权入口；保留焦点、选中反馈和触摸滚动/取消保护。已确认背景及 AI 语义锚点提示保留，新增装饰动效须用户明确指定；两端分别验收。
- 页面按钮和 AI Action 必须调用同一个业务服务函数，禁止两套业务规则。
- 业务页面“让助手处理”入口复用 `static/zhuojian-assistant.js`，仅在可信 host-ready 声明 assistant-open.v1 后交接目标草稿；先发送当前页面 context，保留人工功能，不自动发送或把 draft_ready 当业务成功。SaaS 与本系统不共享数据库、会话存储或模型密钥。
- 有真实业务检查依据时，可用同一适配器的 suggest 协商 assistant-suggestions.v1 后提交当前员工当前来源的建议快照；相同 ID/证据版本不因渲染更新，解决后用空数组撤回。accepted 仅是提示接收；用户选择才进入助手草稿，不自动发送、不录屏或采集所有点击，不给无价值页面硬加 AI。确定性检查、权限与写入保护仍在业务服务端。
- 助手需要理解办理流程时，从真实代码与已确认业务事实提取可选 aiSemantics.workflowGuides，绑定真实页面/Action、前提、完成证据和异常；不是把 docs/ai-delivery.json 上线执行，也不凭说明断言当前阶段。当前页提醒仅在平台真实支持、员工开启、页面可见且登记合法 proactiveCheck 时调用只读 query；参数固定 context，返回显式 assistantCheck，不调用模型、不创建 Run/不写业务；保留旧版本与人工入口。完整边界按 builder 的 assistant-workflow-guidance.md。
- 页面可打开、Action 获权与记录归属分开校验。公共读取仅返回当前企业已发布内容，本人操作绑定可信用户 ID，管理查询按同名 actionDataScopes；不按姓名认领历史记录，不以非全企业范围为由拒绝整页。permissionPolicy 必须与真实实现一致，既有未声明操作保留旧范围。
- 显示名可空，不能阻断获权本人表单。业务名单只存参与/分组等状态；需要选人的 create/update 才声明 employeeDirectory，后端用 platform_employee_directory 搜索并在保存时精确 resolve，不接受手输任意平台 ID 或姓名认领。历史身份修复须核查全部业务引用、条件事务及积分/快照不变，按 builder 的 employee-identity.md 验收。
- 业务对象由明确的权威服务保存；企业内同步服务、文件原件交付和结果回读可由已获权root开发AI自行实现及配置，按builder的intra-enterprise-service-integration.md选择专用服务/API、获权Action或事件，不要求SaaS为企业业务新增接口，也不直写另一应用数据库。员工入口检查当前权限，机器调用使用独立受限身份；已被当前业务授权纠正的旧“跨模块只能事件”约束须同步修订并提交Git。配置与整链验收按builder的cross-system-integration.md及multi-system-integration.md完成，不要求负责人操作平台管理员前端。
- 同企业可信开发AI可使用root，先登记任务并创建独立Git worktree，发布固定提交且核对当前线上基线，避免混入另一负责人的未提交改动。Git和业务数据/私有配置分开管理，变更前生成可验证恢复点，并按Runtime实际能力备份到共享OSS本企业前缀；root不改变员工业务角色。
- 修改、审批和删除要求 `expectedVersion`；Action 的 `requestId` 必须满足模板 schema，并绑定用户、参数和版本，业务提交、Outbox、确认消费与幂等结果必须同事务完成。
- 页面高风险按钮与平台 Action 共用服务端确认校验；必须检查一次性 `confirmationId`、确认人、五分钟时效和规范 JSON 参数哈希。文件删除也不得提供绕过该流程的裸路由。
- 所有持久文件只通过 `storage.py` 的 `StorageAdapter` 读写并在数据库保存稳定 `storageKey`；不得直接拼接本地路径、调用 OSS SDK，或读取 Bucket、AccessKey 和服务端对象前缀。
- `FILE_STORAGE_DRIVER=local` 与 `oss-gateway` 的业务行为必须一致；OSS 网关地址和项目令牌仅由 Runtime 注入，故障时明确失败，禁止静默回退到另一后端。
- 文件上传必须保留模板的准确 `Content-Length`、全主机共享 flock、实时使用率加双副本容量门禁、紧邻后端提交的 `uploading` 元数据、专用 staging 和带退避的后台校验恢复；不得改回无长度流式请求、先写对象后写数据库、扫描业务键清理临时文件，或让坏记录堵死恢复队列。文件删除必须保留 pending lease 和后台幂等恢复。
- 不提交 `.env`、密码、Token、私钥、生产数据或数据库文件。
- 平台接入固定使用 v2.5 四类凭证：Manifest/事件拉取只用 `zjmf_`，SSO 换码只用 `zjss_`，Action JWT 只用 `zjac_`，事件投递 JWT 只用 `zjev_`；禁止兼容回单一共享 Secret。
- SSO 入口只接收 `code`、`redirect`、`launch_nonce`，由后端向固定 `ZHUOJIAN_SAAS_ORIGIN` 换取声明并严格复验绑定关系和 120 秒时效；浏览器不得直接持有项目凭证。
- iframe 首屏隐藏系统与模块导航和外壳，使用灼见统一横向模块导航；独立打开时保留自身导航。业务内容默认 16px 边距，保留页面筛选和详情页签，不复制装饰性大留白。不得删除模板的首屏嵌入模式标记。
- 发布前必须在 Manifest 登记受控 `presentation.moduleNavigationTheme`，并与本系统页面配色一致；换色时同步更新四个令牌。不得注入 CSS 或读取父页面 DOM。缺失或无效主题阻断本 Skill 的发布校验，但旧运行版本的业务入口不能因此中断。
- 页面按钮跨模块/页面使用 `static/zhuojian-navigation.js`，先协商 `navigation.v1`；接入真实表单的 `isDirty`，不得把受理当作加载完成。不拼接平台内部路由或读取父页面 DOM；独立模式使用可信换码返回的受控入口重新鉴权，不复用旧模块会话。业务维护不需要 SaaS 服务器账号。
- 每个 AI 页面必须在 Manifest 登记非空 `interactionAnchors`、默认锚点，并让本页所有 AI Action 唯一映射；业务 DOM 用同名 `data-zhuojian-anchor` 标记真实区域。使用 `static/zhuojian-assistant-presence.js` 协商 `assistant-presence.v1` 并在本 iframe 内绘制只读光标；只接受已登记锚点键，不接受父页面传入选择器、坐标、DOM、CSS 或业务参数，完整文字说明始终保留。
- 企业管理员只勾选业务能力，不配置通用范围。Action名称／说明讲清对象；新增/改边界必须实现固定策略，configurable新能力仅一项supportedScope。真实稳定部门业务可显式management/workspaces（无范围选项），SaaS逐Action计算D0+同角色追加部门，子系统不私算角色并集；新增默认D0且显式目标须获权，更新不转历史归属，无部门不回退all。共享库/个人owner/NAS敏感目录/通知边界不得假部门化。旧操作凭精确部署基线兼容，模块拆分不复制授权扩权。
- 业务专用REST路由固定服务端app/module/page/action，require_file_action传expected_context；另一模块同operation的合法授权仍须拒绝。批量导入按实际新增/更新分别重核create/update范围，任一权限/版本冲突全批回滚，预览token不替代提交鉴权。
- 前端必须做电脑端、手机端两套界面方案，分别设计、实现、预览和验收，不能只缩小电脑页面；两端共享导航数据、权限、业务逻辑和草稿状态，可复用组件或按需拆分视图，不强制同一 DOM。电脑端照顾鼠标/键盘和信息密度，手机端照顾触摸与单列；平板及连续宽度保持可用。
- 两端均按实际容器宽高连续自适应，不能做成两张固定画布；背景铺满与正文限宽分离，长内容可收缩/换行，卡片不裁切操作。验收连续采样窄窗口至超宽屏、断点两侧、横竖屏和缩放后空间，并验证内部裁切、按钮可达及草稿保持；固定尺寸截图只是样本，模拟与真机证据分开记录。
- 根页面不得非预期横向滚动，宽表格/画布只能在自身容器滚动；不能用整页 overflow:hidden 掩盖裁切。触摸端不能依赖 hover，主要操作至少 44px；保留连续响应式、安全区、软键盘、旋转和嵌入模式适配，尺寸变化不得丢草稿或重复写入。
- 本地预览和真实页面验收分别覆盖电脑端、手机端的关键流程及独立/嵌入模式，保存截图、浏览器/视口、结果和未测项；按 builder 的 platform-contract.md 双端矩阵执行。浏览器模拟不等于真机，任一端关键操作失败不得报告交付完成。
- 处理 `zhuojian:refresh` 时只重新读取当前模块数据并返回同请求号的 `zhuojian:refresh-result`；必须校验父窗口、Origin、应用、模块、页面和 `launch_nonce`，合并并发刷新，存在未保存编辑时返回 `deferred`，禁止整页刷新。
- 完整 SSO claims 只存服务端 `browser_sessions`；浏览器业务读取和页面 Action 逐次调用 SaaS session-check。平台机器 Action 使用 SaaS 当前授权后签发的短期 JWT，子系统复验签名、期限、资源和范围；两条链分别验收撤权，不把静态 HTML 加载或本地签名测试算作实时授权通过。
- 新增或保留员工 REST、直链、下载等业务入口时也执行同一员工授权；SaaS 通道不能用本地账号/角色再否决已授能力，也不能在鉴权失败时回退旧凭据。获准保留的原账号、角色及独立 C 端入口按原边界继续使用；三方身份以稳定标识关联，保留历史数据归属，见 employee-authority.md。员工操作者从可信 sub 写入，不接受客户端 createdBy 或被选负责人替换。企业服务专用路由另校验已实现的机器委托和业务范围，机器主体与来源员工分开留痕，不伪装成员工会话。按 builder 的 identity-acceptance.md 盘点并实测各类入口，模板与技术预检通过不能代替本系统验收；遗留失败/未测项写入任务及交接。
- 通用 create/update 禁止直接写 `status` 等受控状态；审批、删除和其他状态迁移只能走对应 Action，其中审批和删除不得取消确认。
- 不删除已有数据卷；变更前后运行单元测试、协议验证和浏览器冒烟。
- 不把业务值拼入 `innerHTML`；使用 DOM 节点和 `textContent`。运行 Uvicorn 时关闭 access log，避免一次性 SSO ticket 进入查询字符串日志。
- 所有会改变状态的 `/api/ui/*` 请求必须校验浏览器 `Origin` 与 Runtime 注入的本系统公网 origin 完全一致；SaaS 父页面或其他业务子域都不能作为 API origin。
