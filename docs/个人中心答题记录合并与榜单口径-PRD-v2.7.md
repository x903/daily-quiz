# 个人中心答题记录合并与榜单口径统一 PRD（v2.7）

| 项 | 内容 |
|---|---|
| 文档版本 | v2.7 |
| 日期 | 2026-12-16 |
| 作者 | 司南（产品） |
| 状态 | 待评审 → 实施 |
| 关联问题 | 按大纲练习 10/10 完成后，个人中心学习数据仍为 0（累计次数 0、最高分 0、平均正确率 0%、最近答题空、历史记录空），仅排行积分正确入账 |
| 关联文档 | `docs/榜单下拉与答题区优化-PRD-v2.5.md`、`docs/构建日报` 等 |

## 一、背景与问题

用户 `user01` 完成一场「按大纲练习-阿里云 ACP 云计算高级工程师」（`bank_practice_sessions.id=57`，10/10 题，得分 10，正确率 100%，2026-12-16 21:27:35 完成）。结果页显示「本场获得 10 积分，已计入日 / 周 / 月榜」。但个人中心 `/profile` 的「学习数据」显示：

- 累计答题次数 `0 次`（小字「另有模拟考 4 场」）
- 最高分 `0 分`（小字「模拟考最佳 18 分」）
- 平均正确率 `0%`
- 最近答题：空
- 历史答题记录：`共 0 次`

**根因（已核对代码与数据）**：

| # | 根因 | 代码位置 |
|---|---|---|
| 1 | 个人中心统计 `user_stats()` 的主指标（次数/最高分/正确率/答对数）只查 `quiz_records`（每日答题），模拟考与按大纲练习写在 `bank_practice_sessions`，未合并 | `bank.py::user_stats` |
| 2 | 最近答题 / 历史答题记录 `list_user_records()` 只查 `quiz_records` | `bank.py::list_user_records` |
| 3 | 徽章 `badges_for()` 也只查 `quiz_records`，「满分王者」只认每日答题并且按固定分数判断 | `bank.py::badges_for` |
| 4 | `exam_times` 取 `bank_exam_awards` 条数（同题库同日只计一次积分），不是实际练习场次数，导致「另有模拟考 4 场」不准（实际 9 场） | `bank.py::user_stats` |
| 5 | 总榜 `_totals_cte()` 只要 `points_ledger` 有任意一行，就改走流水口径；而现行流程（每日答题、模拟考、按大纲练习）只写 `rankings`，一旦旧链路产生 1 条流水，总榜将漏掉所有非旧链路的积分 | `bank.py::_totals_cte` |

**积分链路本身正常**：每日答题与模拟考/按大纲练习均调用 `bump_ranking('day'|'week'|'month')`，日/周榜已合并；总榜当前因 `points_ledger` 为空走 `rankings(month)` 聚合（63 分 = 10+18+18+17）所以显示正确，但口径存在上述隐患。

## 二、用户确认口径（单一事实源）

> 用户原话：「满分王者 只统计单次答题分数，如果选了10道题，满分就是10分，选了100道题，满分就是100分。榜单中的分数合并计算。日榜就是单日答题的所有种类总分。周榜就是自然周内答题的所有种类总分。总榜就是历史累积分数。」

据此定义全站统一口径：

| 名词 | 定义 | 数据来源 |
|---|---|---|
| 每日答题 | `/daily-quiz` 每日 10 题正式答题 | `quiz_records` + `rankings(day/week/month)` |
| 模拟考 | 认证下已发布模拟卷场次（非大纲 scope） | `bank_practice_sessions(scope_json 非 syllabus)` |
| 按大纲练习 | 按大纲组卷场次（`scope_json.type='syllabus'`） | `bank_practice_sessions(scope_json.type='syllabus')` |
| 单次得分 | 该场答对题数（答对 1 题 = 1 分） | `score` / `correct` |
| 单次满分 | **该场实际题量**：选 10 题满分 10 分，选 100 题满分 100 分 | 该场 `total` |
| 满分王者 | 存在任意一场（每日答题 / 模拟考 / 按大纲练习）`correct == total` 且 `total > 0` | 两表合并 |
| 最高分 | 所有已交卷场次中单次得分最大值（不按满分归一化，直接取单次分数） | 两表合并 MAX |
| 平均正确率 | 合并后 总答对题数 ÷ 总题数（按题加权，非按场平权） | 两表合并 |
| 日榜 | 自然日内所有种类（每日答题 + 模拟考 + 按大纲练习）积分之和 | `rankings(period_type='day')` |
| 周榜 | 自然周（周一至周日）内所有种类积分之和 | `rankings(period_type='week')` |
| 总榜 | 历史累积所有种类积分之和（跨月累计） | `rankings(period_type='month')` 跨月 SUM（无月榜数据时回退 `points_ledger`） |

**积分是否重复的既有规则不变**：同一用户 × 同一题库 × 同一自然日只计一次模拟考积分（`bank_exam_awards` 唯一键与 `finalize` 条件更新保证幂等）；每日答题每场计分；榜单分数全部由 `bump_ranking` 累加，不重复统计。

## 三、需求范围

### 本期包含

1. 个人中心统计合并两套答题记录（每日答题 + 模拟考/按大纲练习）
2. 最近答题（5 条）与历史答题记录（最多 50 条）合并、按完成时间倒序、标注类型
3. 满分王者徽章按「单次答题全部答对（题量即满分）」判定，三类答题均纳入
4. 初次登场 / 坚持三天徽章纳入模拟考与按大纲练习
5. 总榜口径固定为历史累积（`rankings` 月榜跨月累加为准），修复 `points_ledger` 存在时漏分隐患
6. 修正「场次数」展示（不再用积分计分条数当次数）

### 本期不包含

1. 「按大纲练习」「模拟考」与每日答题的分数不做满分归一化换算（按用户口径取单次原始分数）
2. 不修改积分规则、同库同日只计一次规则、榜单排序/展开交互
3. 不修改旧 `/quiz/<date>` 与 `/leaderboard` 旧链路（已 noindex、无全站入口）
4. 不改动每日答题结果页/模拟卷结果页
5. 不新增历史记录筛选、分页 UI

## 四、功能需求

### FR-01 个人中心学习数据合并统计

- 页面：`/profile`「学习数据」卡片与顶部「累计答对 N 题」。
- `user_stats(user_id)` 统计口径：

| 字段 | 口径 |
|---|---|
| `times` | `quiz_records` 行数 + `bank_practice_sessions(status='submitted')` 行数 |
| `correct` | 两表 `SUM(correct)` |
| `total` | 两表 `SUM(total)` |
| `avg_accuracy` | `correct / total`（`total=0` 返回 0） |
| `best` | `MAX(quiz_records.score, bank_practice_sessions.score)`（单次得分最大值） |
| `daily_times` | `quiz_records` 行数 |
| `exam_times` | `bank_practice_sessions(status='submitted')` 行数（真实场次，含按大纲练习） |
| `exam_best` | 模拟考/按大纲练习中的单次最高分（保留字段兼容） |
| `points` | `SUM(quiz_records.score) + SUM(bank_exam_awards.points)`（不变） |
| `categories` | 两表涉及的去重认证/题库数（去重：`quiz_records.cert_name` ∪ 模拟卷所属认证路径） |
| `active_days` | 两表已交卷记录的完成日期去重天数 |

- 模板展示：`累计答题次数` 主数字 = `times`；小字 = `每日答题 {{ daily_times }} 次 · 模拟考/按大纲 {{ exam_times }} 场`（有任一类大于 0 时显示）。`最高分` 主数字 = `best`，小字「单次答题最高」。删除「另有模拟考 X 场」「模拟考最佳 X 分」旧小字。

### FR-02 最近答题与历史记录合并

- `list_user_records(user_id, limit)` 返回两表合并结果，按 `finished_at` 倒序（同时间按来源 id 倒序），截取 `limit`：
  - 每日答题：`kind='daily'`，`kind_label='每日答题'`，`cert_name` 为 `quiz_records.cert_name`
  - 模拟考：`kind='practice'`，`kind_label='模拟考'`，`cert_name` 为题库名（`question_banks.name`）
  - 按大纲练习：`kind='syllabus'`，`kind_label='按大纲练习'`，`cert_name` 为题库名
- 字段：`id, kind, kind_label, cert_name, score, correct, total, duration, finished_at`。
- 模板：
  - 「最近答题」每条：`得分` + 标题行 `{{ kind_label }} · {{ cert_name }}`，副行 `{{ correct }}/{{ total }} 题 · {{ finished_at[5:16] }}`
  - 「历史答题记录」表头：`时间 / 类型·题库 / 得分 / 正确题数 / 用时`；「共 {{ stats.times }} 次」随合并总数更新。
  - 类型用小标签样式（复用现有配色，新增 `.kind-tag`）。

### FR-03 满分王者徽章

- 判定：`EXISTS` 任意一条已交卷记录 `total > 0 AND correct >= total`（每日答题 `quiz_records` 或模拟考/大纲练习 `bank_practice_sessions status='submitted'`）。
- 不按固定满分（不要求等于 10）判断；10 题全对（10 分）与 100 题全对（100 分）均点亮。
- 描述文案：「单次答题全部答对（满分按该次题量计算）」。

### FR-04 其他徽章口径

| 徽章 | 规则 |
|---|---|
| 初次登场 | `stats.times >= 1`（合并后，任意类型一次即可） |
| 满分王者 | 见 FR-03 |
| 积分新星 / 千分达人 | `stats.points`（不变） |
| 坚持三天 | `stats.active_days >= 3`（两表完成日期去重） |

### FR-05 总榜口径固定（修复隐患）

- `top_ranking('total')` 与 `user_rank('total')` 的聚合统一为 `rankings(period_type='month')` 跨月 SUM（`points` SUM、`quiz_count` SUM、`best_score` MAX、`updated_at` MAX），**不再因 `points_ledger` 存在而切换**。
- 仅当 `rankings` 表完全没有 `month` 数据时，回退 `points_ledger` 聚合（兼容极旧库）；两者均空则总榜为空。
- 总榜=历史累积分数（每日答题 + 模拟考 + 按大纲练习全部计入）。

### FR-06 日榜 / 周榜合并校验

- 日榜 = `rankings.day` 当日全部种类积分；周榜 = 自然周（ISO 周）内全部种类积分。
- 既有实现已合并（`bump_ranking` 被三类来源调用），本期补自动化断言防止回归。

## 五、原型线框（修改后）

```
┌─ 学习数据 ───────────────────────────────────────┐
│ 累计答题次数        最高分                        │
│ 10 次               18 分                         │
│ 每日答题 1 次 · 模拟考/按大纲 9 场   单次答题最高  │
│                                                    │
│ 排行榜积分          平均正确率                     │
│ 63 分               56%                            │
│ 累计                                               │
└────────────────────────────────────────────────────┘

最近答题
  10 分  按大纲练习 · 阿里云 ACP 云计算高级工程师 · 全真模拟卷
         10/10 题 · 12-16 21:27
  18 分  模拟考 · AWS Certified Cloud Practitioner（CLF-C02）模拟卷（20 题）
         18/20 题 · 12-15 16:42

历史答题记录（共 10 次）
  时间                  类型·题库                      得分   正确题数   用时
  2026-12-16 21:27:35   [按大纲练习] 阿里云 ACP…        10    10 / 10    01:42
  2026-12-16 21:25:53   [模拟考] CKS 模拟卷（20 题）      0     0 / 20    00:10
```

## 六、影响范围

| 文件 | 改动 |
|---|---|
| `bank.py` | `user_stats` 合并统计；`list_user_records` 合并两表并返回类型；`badges_for` 合并满分/天数；`_totals_cte` 改为优先 `rankings(month)` 否则 `points_ledger` |
| `templates/profile.html` | 学习数据小字文案；最近答题/历史记录的标题与表头加类型标签；空状态文案微调（提示含模拟考/按大纲） |
| `static/account.css` 或 `static/site.css`（记录列表样式所在文件） | 新增 `.kind-tag` 标签样式 |
| 测试 | 新增 `test_profile_records_v27.py`；更新受影响的旧断言（如有） |
| 文档 | 本 PRD |

## 七、边界与异常

| 场景 | 预期 |
|---|---|
| 用户只有模拟考/按大纲练习、没有每日答题 | 学习数据全部按合并统计展示；最近/历史记录非空 |
| 用户只有每日答题 | 行为与旧版一致 |
| 两者都无 | 全 0；最近答题/历史记录为空态 |
| 同一场次未交卷（ongoing） | 不进入统计与列表（只统计 `status='submitted'`） |
| `scope_json` 为空或非法 JSON | 按 `模拟考` 归类，不影响展示 |
| 关联题库被删除（LEFT JOIN 为空） | 名称回退「模拟答题」，不抛异常 |
| `finished_at` 为空（异常脏数据） | 排在最后；不参与天数统计 |
| 100 题卷全对 vs 10 题卷全对 | 均点亮满分王者；最高分取较大原始分数 |
| 同一题库同日重复练习 | 场次统计各算一次；积分仍只入账一次（既有规则不变） |
| 总榜在 `points_ledger` 有旧数据时 | 仍以 `rankings(month)` 跨月累计为总榜，不丢模拟考分数 |

## 八、验收标准（TC）

| 编号 | 场景 | 预期 |
|---|---|---|
| TC-01 | 只有模拟考/大纲练习的用户访问 `/profile` | 累计答题次数 = 已交卷场次数非 0；最高分 = 单次最高得分；平均正确率 = 总答对/总题 |
| TC-02 | 上例「最近答题」 | 展示该场次，带「按大纲练习/模拟考」标签与题库名 |
| TC-03 | 上例「历史答题记录」 | 行数为合并场次数，「共 N 次」与 `stats.times` 一致 |
| TC-04 | 每日答题 + 模拟考混合用户 | 两类均出现在最近/历史记录，按完成时间倒序 |
| TC-05 | 10 题满分（10 分）场次 | 点亮「满分王者」 |
| TC-06 | 100 题满分（100 分）场次 | 点亮「满分王者」 |
| TC-07 | 未全部答对场次 | 不点亮「满分王者」 |
| TC-08 | 日榜 | 当日模拟考 + 每日答题积分之和 |
| TC-09 | 周榜 | 自然周（周一至周日）内全部种类积分之和 |
| TC-10 | 总榜 | 历史累计全部种类积分之和；`points_ledger` 有数据时仍不受影响 |
| TC-11 | 按大纲练习结果页完成 → `/profile` | 学习数据、记录列表立即出现该场 |

## 九、需求追踪矩阵（RTM）

| 需求 | PRD 章节 | 代码落点 | 测试用例 |
|---|---|---|---|
| FR-01 学习数据合并 | 四、FR-01 | `bank.py::user_stats`、`templates/profile.html` | TC-01、TC-11 |
| FR-02 记录合并 | 四、FR-02 | `bank.py::list_user_records`、`templates/profile.html` | TC-02、TC-03、TC-04 |
| FR-03 满分王者 | 四、FR-03 | `bank.py::badges_for` | TC-05、TC-06、TC-07 |
| FR-04 其他徽章 | 四、FR-04 | `bank.py::badges_for` | TC-05～TC-07 |
| FR-05 总榜口径 | 四、FR-05 | `bank.py::_totals_cte` | TC-10 |
| FR-06 日/周榜合并 | 四、FR-06 | `bank.py::bump_ranking`（校验） | TC-08、TC-09 |
