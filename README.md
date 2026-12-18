# 认证题库网

面向阿里云 / 华为 / AWS / 思科 / Linux 基金会 / 红帽认证考生与运维求职者的题库与每日刷题站点：  
6 个认证厂商、**40 个认证**（含 CKA / CKS / CKAD、RHCSA / RHCE / RHCA），以及 6 个方向的运维面试题库。

- **用户端**：服务端渲染（Jinja2），每个认证页有独立 `title / keywords / description` 与 canonical，输出 `sitemap.xml` / `robots.txt`。
- **管理端**：独立 URL（`/admin/login` → `/admin/dashboard`）与独立 `admins` 表，纯静态 SPA + `/api/admin/*` JSON，不渲染任何用户端导航。
- **数据层**：生产用 MySQL 8.0，未配置时自动回退 SQLite，业务 SQL 共用一套（`?` 占位符由 `db.py` 适配为 `%s`）。

---

## 一、信息架构与 URL 地图

```
/                                    首页：左侧分类入口 + 右侧排行榜（日榜）
/cert/aliyun                         阿里云频道：ACA / ACP（云·大模型·大数据）/ ACE
/cert/aliyun/acp                     ACP 方向页：云计算 / 大模型 / 大数据 三个认证
/cert/aliyun/acp/cloud               认证详情：介绍 + 模拟题库卡片 + 开始每日答题
/cert/huawei/datacom/hcip            华为数通 HCIP（其余方向同理）
/cert/aws/solutions-architect/associate
/cert/cisco/ccna                     单级方向直接是认证页（无第三段）
/cert/linuxfoundation/kubernetes/cka Linux 基金会 CKA（CKS / CKAD 同理）
/cert/redhat/rhel/rhcsa              红帽 RHCSA（RHCE / RHCA 同理）
/cert/<path>/syllabus                认证大纲详情（含版本切换，历史版本不可练题）
/cert/<path>/practice                认证练习：可选知识域 / 知识点、题量与题型组卷
/interview                           运维面试题库：6 个方向 + 题量 / 掌握度
/interview/k8s                       方向题目列表：题干与考点公开，答案需登录
/interview/k8s/practice              面试刷题页（需登录）
/daily-quiz                          每日答题：选认证 → 随机 10 题 → 判分与解析
/practice/<slug>                     模拟答题：整卷计时、逐题保存、交卷判分与解析
/login /register                     登录（用户名密码 + 图形验证码）/ 注册
/profile                             个人中心（需登录）：资料 / 安全 / 学习数据 / 徽章 / 历史
/forgot-password                     找回密码：绑定邮箱 → 一次性重置链接
/reset-password?token=...            重置密码（30 分钟内有效）
/admin/login  /admin/dashboard       管理端独立入口
```

**旧地址兼容**：`/certification`、`/certification/<slug>` 301 到新地址；`/honors` 301 到 `/profile`；  
`/cert/interview/*` 301 到 `/interview/*`；独立题库目录页 `/practice` 已下线，301 回首页。

**认证目录**（`catalog.py`，全站唯一事实来源）：

| 厂商        | 方向                                                                                                                 | 认证数 |
| --------- | ------------------------------------------------------------------------------------------------------------------ | --- |
| 阿里云       | ACA、ACP（云计算 / 大模型 / 大数据）、ACE（云计算架构师）                                                                               | 5   |
| 华为        | 数通 / 云计算 / 安全 / 存储 × HCIA / HCIP / HCIE                                                                            | 12  |
| AWS       | Cloud Practitioner、Solutions Architect（Associate / Professional）、Developer、SysOps、DevOps、Security、Machine Learning | 8   |
| 思科        | CCNA、CCNP（Enterprise / Security / Data Center / Service Provider）、CCIE（同四项）                                        | 9   |
| Linux 基金会 | Kubernetes（CKA / CKS / CKAD）                                                                                       | 3   |
| 红帽        | RHEL（RHCSA / RHCE / RHCA）                                                                                          | 3   |

另有 **运维面试题库**（`catalog` 中 `kind: "quiz"`，不进认证库导航）：Linux 系统运维、Kubernetes 云原生、  
云平台、网络与排障、DevOps / CI-CD、数据库运维 6 个方向，URL 前缀 `/interview/`。

每个认证在 `catalog.py` 中定义定位、适合人群、考试方向、难度、备考建议与 SEO 文案。  
`bank.sync_catalog()` 在 `init_db()` 里幂等写入 `cert_categories` + `cert_intros`：结构性字段以代码为准，  
管理员编辑过的介绍与 SEO 字段永不被覆盖。

---

## 二、目录结构

```
daily-quiz/
├── app.py                  # Flask 入口：用户端页面、双登录入口、Blueprint 注册
├── web_site.py             # 用户端 Blueprint：/ /cert/* /daily-quiz /ranking /profile + 用户端 JSON API
├── account.py / account_api.py   # 个人中心领域逻辑 + /api/user/* /api/auth/*
├── auth.py / auth_api.py         # 用户 / 管理员两套认证 + 注册登录 JSON 接口
├── captcha.py              # 图形验证码（SVG）+ Redis/内存双后端 + 限流锁定，双端作用域隔离
├── notify.py               # 邮件（SMTP）与短信（Webhook）通道，未配置时开发模式
├── catalog.py              # 目录配置：6 厂商 40 认证 + 6 面试方向，导航树 / 面包屑 / SEO
├── seo.py                  # SEO 中枢：绝对地址、OG/Twitter、JSON-LD、robots 策略
├── bank.py                 # 认证题库数据访问：分类 / 介绍 / 题目 / 抽题 / 答题记录 / 榜单
├── quiz_service.py         # 每日答题：抽题（不下发答案）、服务端判分、落库
├── practice_bank.py        # 模拟题库：规则快照、组卷、开考/续答、判分、进度与错题
├── practice_api.py         # /api/practice/*：题库数据、场次恢复、逐题保存、交卷与解析
├── syllabus.py             # 考试大纲：认证 → 大纲 → 知识域 → 知识点四层结构与按域组卷
├── home_banners.py         # 首页顶部栏位：广告投放 / 每日名言回退
├── interview.py / interview_api.py   # 运维面试题库服务层与 /api/interview/*
├── models.py               # 建表与迁移、旧库升级、默认账号播种
├── db.py                   # MySQL / SQLite 双后端适配：占位符、字典行、异常归一化、连接重试
├── security.py / csrf.py   # 两套 session 与守卫 + 全局 CSRF 防护
├── runtime.py              # 环境判定：生产 / 本地开发，安全默认值
├── admin_api.py / admin_service.py / admin_logic.py   # /api/admin/*、导入服务、遗留题库编辑
├── parser.py               # Markdown / JSON 题目解析与格式校验
├── seed_bank.py / seed_practice.py   # 示例题库与示例模拟卷（幂等）
├── schema_mysql.sql        # MySQL 权威 DDL
├── templates/              # 用户端模板：base / home / cert / interview / daily_quiz / bank_quiz / ranking / profile 等
├── static/
│   ├── site.css / site.js  # 用户端样式与交互（榜单、联动、答题复盘、趋势图）
│   ├── style.css / nav.js / auth.js  # 基础样式与表单、三级下拉、登录注册交互
│   ├── account.css / profile.js / recover.js  # 个人中心与找回密码
│   ├── practice.css / bank_quiz.js  # 题库卡片、答题页、答题卡、成绩与逐题解析
│   ├── interview.css / interview.js  # 面试题库交互
│   ├── favicon.svg / og-cover.png  # 站点图标与社交分享封面
│   └── admin/              # 独立管理端 SPA（index.html / login.html / admin.css / admin.js）
├── tools/                  # 浏览器核对脚本、MySQL 备份恢复、大纲题库生成与导入
├── test_*.py               # 回归脚本 + test_support.py 公共夹具
├── requirements.txt / Dockerfile / docker-compose.yml / .env.example / deploy.sh
└── data/                   # SQLite 回退库、题目样例与生成产物
```

---

## 三、架构设计

### 3.1 分层与请求链路

```
浏览器
  ├─ 用户端页面（Jinja2 SSR）── web_site.py / app.py ──┐
  ├─ 用户端 JSON API ──────── */api/* ─────────────────┤
  └─ 管理端 SPA + /api/admin/* ─── admin_api.py ───────┤
                                                      ▼
                                    业务层：quiz_service / practice_bank
                                            syllabus / interview / bank
                                                      ▼
                                    数据层：db.py → MySQL 8.0 或 SQLite
                                              ↕
                                    Redis（验证码 / 失败计数 / 锁定 / 统计缓存）
```

用户端与管理端会话完全隔离：管理端接口只认 `admin_id`，用户端接口只认 `user_id`，互不越权；  
两套登录态可同时存在。`security.py` 提供 `login_required` / `admin_required` / `api_*_required` 与可信 IP 判定。

### 3.2 双后端数据适配

`db.py` 统一 MySQL / SQLite：SQL 用 `?` 占位符，运行时按后端替换为 `%s`；行对象统一为 dict-like；  
异常归一化，启动时按 `DB_CONNECT_RETRIES / DB_CONNECT_RETRY_DELAY` 等待 MySQL 就绪。  
`schema_mysql.sql` 为权威 DDL，`models.SCHEMA` 是等价 SQLite DDL，两套后端表名列名完全一致。  
`init_db()` 负责幂等建表、迁移补列、目录与介绍播种、默认账号创建。

### 3.3 Redis 的角色

Redis 只存短生命周期状态，不存任何业务数据：

| 用途     | 键示例                   | 说明                                  |
| ------ | --------------------- | ----------------------------------- |
| 登录验证码  | `login:captcha:*`     | TTL 300s，校验即删除；用户端 / 管理端作用域隔离       |
| 取码限流   | 按 IP 计数               | 同 IP 取码 5 次 / 5 分钟（管理端 20 张 / 5 分钟） |
| 登录失败锁定 | 按账号计数                 | 连续失败 5 次锁 15 分钟                     |
| 大纲统计缓存 | `syllabus:stats:v1:*` | 大纲缺口看板统计                            |

gunicorn 是多 worker 多进程，这些状态必须跨进程共享，否则会出现「A worker 生成、B worker 校验失败」。  
未配置 `REDIS_URL` 时降级为进程内缓存，仅适用于单实例开发；Redis 关闭了持久化。

### 3.4 安全机制

| 机制       | 实现                                                                                        |
| -------- | ----------------------------------------------------------------------------------------- |
| CSRF     | 全局校验 `Origin / Referer / Sec-Fetch-Site`，跨站写请求 403；`SameSite=Lax` 兜底（`csrf.py`）           |
| 会话       | `SECRET_KEY` 无内置值；管理员会话带「密码指纹」，改密后旧会话失效（`app.py`、`security.py`）                           |
| 默认口令     | 生产环境检测到演示密码时启动即替换为随机密码并打印一次（`auth.py`）                                                    |
| 账号找回     | 生产关闭验证码 / 重置链接回显；邮箱存在与否返回同样文案（`notify.py`、`account.py`）                                   |
| 暴力破解     | 登录验证码 + 失败锁定；默认不信任 `X-Forwarded-For`（`captcha.py`、`security.py`）                          |
| 注入 / XSS | 全查询参数化，动态列名仅来自白名单；Jinja 自动转义，解析文本先 `html.escape`（`models.py`、`seo.py`）                    |
| 越权       | 成绩 / 错题 / 练习场次按 `user_id` 回查，双端会话隔离（`security.py`、`practice_bank.py`）                     |
| 其它       | `X-Frame-Options: SAMEORIGIN` + CSP、`MAX_CONTENT_LENGTH` 8MB、`next` 仅站内相对路径、`debug` 需显式开启 |

部署侧要点：**HTTPS + 反向代理**时把 `SITE_BASE_URL` 改为 `https://域名`；单层 Nginx 设 `TRUST_PROXY_COUNT=1`  
并用 `proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for`； compose 默认不映射 MySQL 3306 端口。

### 3.5 SEO 与抓取

全站 SEO 由 `seo.py` 统一产出，模板只消费 `seo` 字典：

- **绝对地址**：canonical / `og:url` / `og:image` / sitemap 由 `SITE_BASE_URL` 拼接，上线必设。
- **独立文案**：首页、各厂商、方向、40 认证、6 面试方向、每日答题等各有独立 `title / description / keywords`，  
  认证页可被后台 SEO 字段覆盖。
- **结构化数据**（JSON-LD 单 `@graph`）：首页 `Organization + WebSite`；厂商 / 方向 `BreadcrumbList + CollectionPage`；  
  认证详情 `BreadcrumbList + LearningResource`。
- **抓取范围**：`robots.txt` 只放行内容页；`/admin`、`/api/`、`/profile`、各答题 / 结果页、`/practice/<slug>`、  
  `/interview/<slug>/practice` 一律 `noindex`（页面 meta 与 `X-Robots-Tag` 双保险）。`/interview` 与题干列表公开收录。
- **性能**：HTML / JSON / XML 走 gzip；CSS / JS 带 `?v=` 指纹并缓存 7 天；首屏头像固定尺寸避免抖动。

---

## 四、数据模型

权威 DDL 为 `schema_mysql.sql`（MySQL 8.0 / InnoDB / utf8mb4），`models.SCHEMA` 为等价 SQLite DDL。

| 表                                                                               | 关键字段                                           | 说明                           |
| ------------------------------------------------------------------------------- | ---------------------------------------------- | ---------------------------- |
| `users`                                                                         | `last_login_at`、`phone / email`（唯一且脱敏展示）       | 普通用户                         |
| `admins`                                                                        | 独立表                                            | 管理员，与用户分表                    |
| `cert_categories` / `cert_intros`                                               | `path`、`kind`、`seo_*`                          | 认证目录（40 认证 + 6 面试方向）与五段式介绍   |
| `questions` / `daily_sets` / `daily_records`                                    | `cert_category_id`、`syllabus_node_id`          | 认证题库与每日答题记录                  |
| `quiz_records` / `user_honors`                                                  | `user_id`                                      | 每日答题明细与荣誉流水                  |
| `exam_rules` / `practice_banks` / `bank_practice_sessions` / `bank_exam_awards` | `rule_snapshot`、`status`、`earned_date`         | 模拟题库规则、组卷快照、场次与积分流水（同题库每日一次） |
| `syllabi` / `syllabus_versions` / `syllabus_domains` / `syllabus_nodes`         | `version`、`weight`、`node_code`                 | 大纲四层结构，按知识域权重组卷              |
| `interview_ratings`                                                             | `rating`、`next_review_at`                      | 面试题自评（1 / 3 / 30 天复习间隔）      |
| `home_banners`                                                                  | `slot_type`、`priority`、`valid_from / valid_to` | 首页顶部栏位广告与每日名言                |
| `points_ledger` / `wrong_questions`                                             | `user_id`                                      | 旧版积分流水与错题本，兼容保留              |

全站榜单口径：日榜 = 单日所有种类（每日答题 + 模拟考 + 按大纲练习）积分之和；周榜 = 自然周积分之和；  
总榜 = 历史累积（取 `rankings` 月榜跨月聚合）。个人中心学习数据合并 `quiz_records` 与已交卷的  
`bank_practice_sessions`：答题次数、答对 / 总题数、平均正确率按题加权；最高分取单次原始得分；  
答题历史按完成时间倒序合并并标注来源类型（每日答题 / 模拟考 / 按大纲练习）。

`init_db()` 在启动时对存量库自动迁移补列，兼容旧版结构；验证码与重置 Token 只存 SHA-256。

---

## 五、题目格式与导入

导入统一由 `parser.parse_auto()` 解析校验：缺题干 / 缺选项 / 答案不在选项中 / 单选多答案 /  
多选不足两项都会被标记失败，同批其余题目正常入库。

### 5.1 Markdown（最常用）

```markdown
**1.** 阿里云中用于隔离云上网络的逻辑边界是？

- A. 安全组
- B. 专有网络 VPC
- C. 负载均衡 SLB
- D. 云监控

**答案：B**

**解析：**
- **考点**：VPC 提供逻辑隔离的私有网络，可自定义网段、交换机与路由。
```

也支持「第N套 / 单选题 / 多选题 / 判断题」分套格式与 `- A.` 项目符号；题型缺省为单选。  
解析支持 `**解析**`、`**解析：**`、`解析：` 三种写法，只放行 `**加粗**` 与项目符号。

### 5.2 JSON

```json
{
  "questions": [
    {
      "type": "single",
      "question": "OSPF 使用什么算法计算最短路径？",
      "options": {"A": "Dijkstra", "B": "RIP", "C": "BGP", "D": "STP"},
      "answer": "A",
      "explanation": "**考点**：SPF / Dijkstra"
    }
  ]
}
```

答案可写 `"B"`、`"A,B"` 或 `["A","B"]`；题型 `single / multiple / judge` 或中文。


### 5.3 面试题 Markdown

后台「题库导入」选择 **面试题库** 与方向，或调 `/api/admin/bank/import` 传 `bank_mode=interview` + `slug`。

````markdown
## Kubernetes 云原生

### Q1 Pod 一直 CrashLoopBackOff 怎么排查？

- 考点：排障 / Pod 生命周期
- 难度：进阶
- 频次：高频

**参考答案**
先分层定位，再看事件与上一次容器日志：

```
kubectl describe pod web-0 -n prod | tail -20
kubectl logs web-0 -n prod --previous --tail=50
```

**关键点**
- exit code 137 = OOMKilled，不是业务报错

**追问**
- 如果 logs 看不到任何输出呢
````

方向标题须匹配 catalog 方向；参考答案到下一个 `**` 标题或 `###` 之间，三反引号代码块原样保留；  
导入后生成 `bank_mode='interview'` 的已发布题库，题目类型 `open`，写入 `answer_md / key_points / follow_ups`。

### 5.4 按大纲题库生成

为本地测试提供按认证大纲知识域分类的题库：40 个认证 / 249 个知识域 / 每域 50 题，共 12450 题，  
只含单选题与多选题（无判断题）。事实库在 `tools/facts/themes.py`，题目挂到对应大纲知识点 `syllabus_node_id`，  
大纲练习会自动选用它作为主题库。

```bash
# 生成数据到 data/syllabus_banks.json
python tools/generate_syllabus_banks.py

# 写入网站实际使用的 MySQL（幂等，重复执行会清空旧题再重建）
docker compose cp tools/load_syllabus_banks.py web:/app/tools/load_syllabus_banks.py
docker compose cp data/syllabus_banks.json    web:/app/data/syllabus_banks.json
docker compose exec -T web python tools/load_syllabus_banks.py
```

大纲组卷先按权重抽题，再对题目顺序做随机打乱（`random.SystemRandom().shuffle`），每次的题目集合与顺序都不同。  
答题页 URL 带 `?session=<token>`，刷新或重进会**续答同一场次**（题目相同，属预期行为）；  
要换一批题点答题卡下方的「换一批题」，按当前范围 / 题型 / 题量重新组卷并放弃本场进度。

题目可用 `知识点编码：D3-02`（或 `node_code: D3-02` / 题干内 `[D3-02]`）标注归属；  
`tools/import_generated_banks.py` 导入后自动挂到现行大纲知识点，存量可用  
`python tools/backfill_syllabus_nodes.py` 先看建议报告，确认后加 `--apply` 写库。

---

## 六、运行与部署

### 6.1 Docker（推荐，MySQL）

```bash
cp .env.example .env           # 必填 SECRET_KEY（openssl rand -hex 32），建议同时设 ADMIN_PASSWORD
docker compose up -d --build
docker compose ps              # db / redis 需 healthy
docker compose logs -f web
```

一键上线脚本：

```bash
bash deploy.sh                 # 检查 → 备份 → 构建 → 启动 → 健康检查 → 迁移校验 → 冒烟
bash deploy.sh --skip-backup   # 已手工备份时跳过自动备份
bash deploy.sh --no-build      # 不重建镜像，仅重启并校验
```

访问 \*\*<http://localhost:5000\*\*：>

| 入口  | 地址                                  | 默认账号                                                |
| --- | ----------------------------------- | --------------------------------------------------- |
| 用户端 | `http://localhost:5000/`            | 本地 SQLite 调试为 `user / user123`；Docker（生产）随机生成，见启动日志 |
| 管理端 | `http://localhost:5000/admin/login` | 账号 `admin`；密码由 `ADMIN_PASSWORD` 指定，未配置时随机生成         |

首次启动请执行 `docker compose logs web` 获取随机生成的初始密码；也可用  
`docker compose exec web python tools/set_admin_password.py -u admin` 重置。  
`SECRET_KEY` 未配置时 compose 会直接拒绝启动。

首次启动自动建表、播种 46 个分类（40 认证 + 6 面试方向）与介绍、创建默认账号。示例题库需手动灌一次：

```bash
docker compose exec web python seed_bank.py      # 4 个旗舰认证各 10 题
docker compose exec web python seed_practice.py  # ACP 全真 100 题 + ECS 30 题 + VPC 25 题
```

- 数据卷固定命名为 `daily-quiz_mysql_data`：`docker compose down` 保留数据，  
  只有 `docker compose down -v` 或 `docker volume rm` 才会删库。
- `web` 以非 root 运行 gunicorn（1 worker × 4 线程 + `--preload`），健康检查打到 `/login`。
- 备份 / 恢复：
  ```bash
  bash tools/backup_mysql.sh                            # 导出到 backups/，默认保留 7 天
  bash tools/restore_mysql.sh backups/xxx.sql.gz --yes  # 覆盖恢复，务必先确认
  ```
  建议定时任务：`0 3 * * * cd /srv/daily-quiz && bash tools/backup_mysql.sh`

### 6.2 本机运行

```bash
pip install -r requirements.txt
cp .env.example .env      # 填 MYSQL_*；不填则回退 SQLite
python app.py             # 默认 127.0.0.1:5000
```

### 6.3 环境变量

| 变量                                                           | 默认值                             | 说明                                             |
| ------------------------------------------------------------ | ------------------------------- | ---------------------------------------------- |
| `DB_BACKEND`                                                 | 配置了 MySQL 时 `mysql`，否则 `sqlite` | 后端选择                                           |
| `DATABASE_URL`                                               | 空                               | `mysql://user:pass@host:port/db`，优先于 `MYSQL_*` |
| `MYSQL_HOST` / `MYSQL_PORT`                                  | `127.0.0.1` / `3306`            | Compose 内为 `db`                                |
| `MYSQL_USER` / `MYSQL_PASSWORD` / `MYSQL_DATABASE`           | `quiz` / 空 / `daily_quiz`       | 库与账号                                           |
| `DB_CONNECT_RETRIES` / `DB_CONNECT_RETRY_DELAY`              | `15` / `2`                      | 启动等待 MySQL                                     |
| `SECRET_KEY`                                                 | 无（compose 强制要求）                 | 会话签名密钥，必须 ≥16 位随机值                             |
| `ADMIN_PASSWORD`                                             | 空                               | 管理员初始密码；为空时生产随机生成并打印一次                         |
| `WEB_PORT`                                                   | `5000`                          | Compose 宿主机端口                                  |
| `SITE_BASE_URL`                                              | `http://localhost:5000`         | 站点根地址：canonical / og:url / sitemap / 邮件链接      |
| `ACCOUNT_DEV_MODE`                                           | 生产 `0` / 本地 SQLite 为开           | 为 `1` 时接口回显验证码 / 重置链接；生产必须为 0                  |
| `COOKIE_SECURE`                                              | `auto`                          | 会话 Cookie 是否只走 HTTPS                           |
| `TRUST_PROXY_COUNT`                                          | `0`                             | 受信反向代理层数；`0` 时忽略 `X-Forwarded-For`             |
| `CSRF_TRUSTED_ORIGINS`                                       | 空                               | 额外可信来源（逗号分隔），反代改写 Host 时需要                     |
| `MAX_UPLOAD_MB`                                              | `8`                             | 单次请求体上限，超出返回 413                               |
| `MAIL_HOST` / `MAIL_PORT` / `MAIL_FROM`                      | 空 / `465` / 空                   | SMTP 服务器；三项齐备才真实发信                             |
| `MAIL_USER` / `MAIL_PASSWORD` / `MAIL_SSL` / `MAIL_STARTTLS` | 空 / 空 / `1` / `0`               | SMTP 认证与加密                                     |
| `SMS_WEBHOOK_URL` / `SMS_WEBHOOK_TOKEN`                      | 空                               | 短信网关（POST JSON `{phone, content}`）             |
| `REDIS_URL`                                                  | `redis://redis:6379/0`          | 验证码 / 失败计数 / 锁定缓存                              |
| `CAPTCHA_TTL_SECONDS`                                        | `300`                           | 验证码有效期                                         |
| `CAPTCHA_RATE_LIMIT` / `CAPTCHA_RATE_WINDOW`                 | `5` / `300`                     | 同 IP 取码阈值与窗口                                   |
| `LOGIN_MAX_FAILURES` / `LOGIN_LOCK_SECONDS`                  | `5` / `900`                     | 失败锁定阈值与时长                                      |

### 6.4 低配服务器（1 核 1G）

compose 已内置低配参数，三容器合计常态约 180MB：

| 容器      | 常态内存   | 上限     | 关键参数                                                      |
| ------- | ------ | ------ | --------------------------------------------------------- |
| `db`    | ~113MB | `420m` | 关闭 `performance_schema` / `binlog`；buffer pool 64M；连接数 30 |
| `web`   | ~62MB  | `256m` | gunicorn 1 worker × 4 线程；`MALLOC_ARENA_MAX=2`             |
| `redis` | ~5MB   | `96m`  | `maxmemory 64mb`，不落盘                                      |

三个容器均设 `mem_limit` / `cpus` 与 json-file 日志轮转（10MB × 3）。建议补 1–2G swap：

```bash
sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile \
  && sudo mkswap /swapfile && sudo swapon /swapfile \
  && echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

---

## 七、API 概览

### 7.1 用户端（`web_site.py`）

| 方法与路径                                     | 说明                               | 登录 |
| ----------------------------------------- | -------------------------------- | -- |
| `GET /api/home`                           | 首页数据：分类树（含题量）、平台统计、日榜            | 否  |
| `GET /api/home-top-slot`                  | 首页顶部栏位：广告或每日名言                   | 否  |
| `GET /api/cert/tree`                      | 厂商 → 方向 → 认证三级树 + 每级题量           | 否  |
| `GET /api/cert/<path>/intro`              | 某认证的介绍与题量                        | 否  |
| `GET /api/certs/<path>/syllabus`          | 认证大纲（知识域 / 知识点）                  | 否  |
| `GET /api/certs/<path>/syllabus/versions` | 大纲版本列表                           | 否  |
| `GET /api/certs/<path>/practice/options`  | 组卷选项（范围 / 题量 / 题型）               | 否  |
| `POST /api/quiz/start`                    | 每日答题抽 10 题（无答案）                  | 是  |
| `POST /api/quiz/submit`                   | 判分与逐题复盘                          | 是  |
| `POST /api/practice/sessions`             | 按 scope 创建场次（含 `type: syllabus`） | 是  |
| `GET /api/ranking?period=day&limit=20`    | 榜单行、我的排名、趋势                      | 否  |
| `GET /api/profile/me`                     | 我的统计、徽章、排名、历史记录                  | 是  |
| `GET /sitemap.xml`、`/robots.txt`          | 全站 URL 与抓取规则                     | 否  |

### 7.2 注册与登录（`auth_api.py`）

| 方法与路径                          | 说明                            | 登录 |
| ------------------------------ | ----------------------------- | -- |
| `GET /api/auth/check-username` | 用户名实时校验（同 IP 60 次/分钟）         | 否  |
| `POST /api/auth/register`      | 注册，重名 409 `USERNAME_TAKEN`    | 否  |
| `GET /api/auth/captcha`        | SVG 验证码（同 IP 5 次/5 分钟）        | 否  |
| `POST /api/auth/login`         | 先验验证码再验密码；错误 400 / 401，锁定 423 | 否  |

验证码有效期 5 分钟、校验即删除；页面表单与 JSON 接口共用同一套校验。

### 7.3 个人中心（`account_api.py`）

| 方法与路径                                               | 说明                       | 登录 |
| --------------------------------------------------- | ------------------------ | -- |
| `GET /api/user/profile`                             | 资料 + 脱敏手机 / 邮箱 + 统计 + 排名 | 是  |
| `PUT /api/user/profile`                             | 改昵称 / 性别 / 简介            | 是  |
| `PUT /api/user/password`                            | 改密并清 session             | 是  |
| `POST /api/user/bind-phone` / `verify-phone`        | 发送 / 校验短信验证码             | 是  |
| `POST /api/user/bind-email` / `verify-email`        | 发送 / 校验邮箱验证码             | 是  |
| `POST /api/auth/forgot-password` / `reset-password` | 一次性重置链接（30 分钟）           | 否  |

失败统一 `{ok: false, error, code}`。

### 7.4 模拟题库（`practice_api.py`，前缀 `/api/practice`）

| 方法与路径                                        | 说明                           | 登录 |
| -------------------------------------------- | ---------------------------- | -- |
| `GET /api/practice/banks`                    | 题库列表 + 我的进度 + 未交卷场次          | 否  |
| `POST /api/practice/banks/<slug>/start`      | 开始 / 续答，`restart=true` 强制新场次 | 是  |
| `GET /api/practice/sessions/<token>`         | 恢复场次（题目、答案、剩余秒数）             | 是  |
| `POST /api/practice/sessions/<token>/answer` | 保存单题，不回对错、不下发答案              | 是  |
| `POST /api/practice/sessions/<token>/submit` | 判分并返回成绩与解析                   | 是  |
| `GET /api/practice/sessions/<token>/result`  | 已交卷场次的解析                     | 是  |

### 7.5 运维面试题库（`interview_api.py`，前缀 `/api/interview`）

| 方法与路径                         | 说明                    | 登录 |
| ----------------------------- | --------------------- | -- |
| `GET /directions`             | 6 方向 + 题量 + 我的掌握度     | 否  |
| `GET /questions`              | 题目列表，不含任何答案字段         | 否  |
| `GET /questions/<id>`         | 单题（含同方向 related），不含答案 | 否  |
| `POST /questions/<id>/reveal` | 唯一答案出口（同用户 60 次/分钟）   | 是  |
| `POST /ratings`               | 幂等自评，返回下次复习时间与掌握度     | 是  |
| `GET /progress`               | 方向进度统计                | 是  |

组卷顺序：到期复习 → 未自评 → 按 rating 升序，同优先级内先洗牌再稳定排序分页。

### 7.6 管理端（`admin_api.py`，统一 `{ok, message, data}`）

| 分组   | 主要接口                                                                                       |
| ---- | ------------------------------------------------------------------------------------------ |
| 会话   | `/api/admin/captcha`、`login`、`logout`、`session`、`password`、`admins/<id>/password`          |
| 概览   | `GET /api/admin/meta`、`/overview`                                                          |
| 目录   | `/api/admin/cert-categories*`、`/api/admin/intros*`                                         |
| 题库   | `/api/admin/questions*`、`/api/admin/bank/import`                                           |
| 模拟题库 | `/api/admin/practice-banks*`、`/api/admin/practice-questions/<id>`、`/api/admin/exam-rules*` |
| 大纲   | `/api/admin/syllabi*`：缺口看板 / 编辑 / 发布校验 / 挂题 / 克隆换版                                         |
| 首页栏位 | `/api/admin/banners*`：广告增删改与启停                                                             |
| 运营   | `/api/admin/rankings`、`/users`、`/records`、`/admins`                                        |

管理端接口只认管理端 session；用户端接口反之。

---

## 八、测试

```bash
# 全部 SQLite 回归（各自使用独立临时库，可与运行中的服务并存）
for f in test_*.py; do python "$f" || break; done

# MySQL 专项（容器内或 compose 网络内执行）
docker compose exec web python test_mysql_backend.py
```

前端交互（下拉菜单、验证码、头像、模拟答题全链路）用 CDP 驱动真实 Chrome 核对：

```bash
python tools/nav_hover_check.py     # 三级下拉菜单可选中
python tools/shot_auth.py           # 登录验证码 / 注册提示 / 头像
python tools/shot_admin_auth.py     # 管理端验证码与改密入口
python tools/shot_practice.py       # 题库卡片 → 答题 → 交卷 → 错题筛选 → 组卷
```

浏览器脚本首次需 `python -m pip install websocket-client`。

---

## 九、相关文档

- `docs/认证题库网-总体设计方案.md` —— 系统总体设计
- `docs/个人中心-设计方案.md` —— 原型 / DDL / 接口 / 安全设计
- `docs/自由练习与模拟题库-设计方案.md` —— 页面结构 / DDL / 接口 / 判分规则
- `docs/登录验证码与用户名唯一性-设计方案.md` —— 流程 / 接口 / Redis 结构 / 锁定策略
- `docs/SEO-全站优化说明.md` —— 逐路由审计与抓取规则
- `docs/生产上线说明-2026-12-16.md` —— 上线验证项与回滚方案
