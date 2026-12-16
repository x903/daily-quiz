#!/usr/bin/env bash
# ============================================================================
# 认证题库网 · 生产上线脚本（Docker Compose）
#
# 用法：
#   bash deploy.sh                 # 检查 → 备份 → 构建 → 启动 → 健康检查 → 迁移校验 → 冒烟
#   bash deploy.sh --skip-backup   # 已手工备份时跳过自动备份
#   bash deploy.sh --no-build      # 不重建镜像，仅重启并校验
#   bash deploy.sh --help          # 查看本说明
#
# 说明：
#   - 数据库迁移在 web 启动时自动执行（init_db 幂等建表/补列/播种），无需手工 SQL。
#   - 已有数据时先自动备份到 backups/；备份失败会中止，不覆盖现有服务。
#   - 任一步失败脚本都会以非 0 退出并打印定位信息。
#   - 详细说明见 docs/生产上线说明-2026-12-16.md
# ============================================================================
set -euo pipefail
cd "$(dirname "$0")"

SKIP_BACKUP=0
DO_BUILD=1
for arg in "$@"; do
  case "$arg" in
    --skip-backup) SKIP_BACKUP=1 ;;
    --no-build)    DO_BUILD=0 ;;
    -h|--help)     sed -n '2,16p' "$0"; exit 0 ;;
    *) echo "未知参数：$arg（可用：--skip-backup、--no-build、--help）" >&2; exit 2 ;;
  esac
done

log() { printf '\n\033[1;34m[deploy]\033[0m %s\n' "$*"; }
warn() { printf '  \033[1;33m[提示]\033[0m %s\n' "$*"; }
ok() { printf '  \033[1;32m[OK]\033[0m %s\n' "$*"; }
die() { printf '\n\033[1;31m[deploy] 失败：\033[0m%s\n' "$*" >&2; exit 1; }

# 读取 .env 中的简单键值（去掉 \r、首尾引号与空格）
env_get() {
  [ -f .env ] || return 0
  grep -E "^$1=" .env 2>/dev/null | tail -1 | cut -d= -f2- | tr -d '\r" ' || true
}

# 等待容器 healthcheck 通过；第一个参数为服务名（mysql / redis / web）
wait_healthy() {
  local svc="$1" timeout="${2:-180}" name="daily-quiz-$1" start status
  start="$(date +%s)"
  while true; do
    status="$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' "$name" 2>/dev/null || echo missing)"
    if [ "$status" = "healthy" ]; then
      ok "$name: healthy"
      return 0
    fi
    if [ $(( $(date +%s) - start )) -ge "$timeout" ]; then
      printf '  %s: 等待健康超时（当前状态：%s）\n' "$name" "$status" >&2
      return 1
    fi
    sleep 2
  done
}

# ----------------------------------------------------------------------------
# 1/7 环境检查
# ----------------------------------------------------------------------------
log "1/7 检查运行环境"
command -v docker >/dev/null 2>&1 || die "未安装 docker"
docker compose version >/dev/null 2>&1 || die "未安装 docker compose（需要 v2）"
[ -f docker-compose.yml ] || die "未找到 docker-compose.yml，请在项目根目录执行"
[ -f .env ] || die "缺少 .env：请先 cp .env.example .env，并设置 SECRET_KEY、SITE_BASE_URL 等"

SECRET_KEY="$(env_get SECRET_KEY)"
[ -n "$SECRET_KEY" ] || die ".env 未设置 SECRET_KEY（生成：openssl rand -hex 32）"
case "$SECRET_KEY" in
  *请替换*|*change-me*|*changeme*|*CHANGE_ME*) die ".env 的 SECRET_KEY 仍是示例值，请替换为随机串（openssl rand -hex 32）" ;;
esac
[ "${#SECRET_KEY}" -ge 16 ] || die "SECRET_KEY 太短（至少 16 位，建议 openssl rand -hex 32）"

DEV_MODE="$(env_get ACCOUNT_DEV_MODE)"
if [ -n "$DEV_MODE" ] && [ "$DEV_MODE" != "0" ]; then
  die "生产环境 ACCOUNT_DEV_MODE 必须为 0（当前：$DEV_MODE）"
fi

docker compose config -q || die "docker-compose.yml / .env 校验失败（见上）"

WEB_PORT="$(env_get WEB_PORT)"
WEB_PORT="${WEB_PORT:-5000}"
SITE_BASE_URL="$(env_get SITE_BASE_URL)"
case "$SITE_BASE_URL" in
  ""|*localhost*|*127.0.0.1*) warn "SITE_BASE_URL 当前为「${SITE_BASE_URL:-未设置}」，正式域名部署请改为 https://你的域名" ;;
esac
SELINUX_HINT=""; command -v getenforce >/dev/null 2>&1 && [ "$(getenforce 2>/dev/null || true)" = "Enforcing" ] && SELINUX_HINT="（检测到 SELinux Enforcing，如卷挂载异常请检查安全上下文）"
ok "环境检查通过（WEB_PORT=${WEB_PORT}）${SELINUX_HINT}"

# ----------------------------------------------------------------------------
# 2/7 基础服务与数据备份
# ----------------------------------------------------------------------------
log "2/7 准备数据库并备份"
VOLUME_EXISTED=0
if docker volume inspect daily-quiz_mysql_data >/dev/null 2>&1; then
  VOLUME_EXISTED=1
fi

docker compose up -d db redis || die "启动 db / redis 失败"
wait_healthy mysql 240 || { docker compose logs --tail=60 db >&2 || true; die "MySQL 未就绪"; }
wait_healthy redis 60 || { docker compose logs --tail=30 redis >&2 || true; die "Redis 未就绪"; }

BACKUP_FILE=""
if [ "$VOLUME_EXISTED" -eq 0 ]; then
  ok "首次部署（无 daily-quiz_mysql_data 卷），跳过备份"
elif [ "$SKIP_BACKUP" -eq 1 ]; then
  warn "已指定 --skip-backup，跳过数据库备份"
else
  mkdir -p backups
  bash tools/backup_mysql.sh || die "数据库备份失败，已中止上线（请检查 db 状态后重试）"
  BACKUP_FILE="$(ls -1t backups/daily_quiz-*.sql.gz 2>/dev/null | head -1 || true)"
  [ -n "$BACKUP_FILE" ] || die "未找到新生成的备份文件，已中止上线"
  ok "数据库已备份：$BACKUP_FILE"
fi

# ----------------------------------------------------------------------------
# 3/7 构建镜像
# ----------------------------------------------------------------------------
log "3/7 构建 web 镜像"
if [ "$DO_BUILD" -eq 1 ]; then
  docker compose build web || die "镜像构建失败（旧容器仍在运行，未受影响）"
  ok "镜像构建完成"
else
  warn "已指定 --no-build，跳过构建"
fi

# ----------------------------------------------------------------------------
# 4/7 启动 / 更新服务
# ----------------------------------------------------------------------------
log "4/7 启动 / 更新服务（web 启动时自动执行数据库迁移与大纲播种）"
docker compose up -d || die "docker compose up 失败"

# ----------------------------------------------------------------------------
# 5/7 等待健康
# ----------------------------------------------------------------------------
log "5/7 等待服务健康"
wait_healthy redis 60 || die "Redis 不健康"
wait_healthy mysql 120 || { docker compose logs --tail=60 db >&2 || true; die "MySQL 不健康"; }
if ! wait_healthy web 240; then
  echo "----- web 最近日志 -----" >&2
  docker compose logs --tail=120 web >&2 || true
  die "web 未在预期时间内 healthy（可能迁移或启动失败，日志见上）"
fi

# ----------------------------------------------------------------------------
# 6/7 数据库迁移结果校验
# ----------------------------------------------------------------------------
log "6/7 校验数据库迁移结果"
if ! docker compose exec -T web python - <<'PY'
import sys
import db

try:
    conn = db.get_conn()
except Exception as exc:  # noqa: BLE001
    print("  无法连接数据库:", exc)
    sys.exit(1)

ok = True
for table in ("cert_syllabi", "syllabus_domains", "syllabus_nodes", "home_banners", "interview_ratings"):
    try:
        n = conn.execute("SELECT COUNT(*) AS c FROM " + table).fetchone()["c"]
        print("  %-20s %s 行" % (table, n))
    except Exception as exc:  # noqa: BLE001
        ok = False
        print("  [FAIL] 表 %s 不存在或不可读：%s" % (table, exc))

def cols(table):
    return {row["name"] for row in conn.execute("PRAGMA table_info(%s)" % table).fetchall()}

for table, col in (
    ("question_banks", "syllabus_id"),
    ("bank_questions", "syllabus_node_id"),
    ("bank_questions", "answer_md"),
    ("bank_questions", "key_points"),
    ("bank_questions", "follow_ups"),
    ("bank_practice_sessions", "scope_json"),
):
    if col not in cols(table):
        ok = False
        print("  [FAIL] 缺少字段 %s.%s" % (table, col))

if not ok:
    conn.close()
    sys.exit(1)

n_syl = conn.execute("SELECT COUNT(*) AS c FROM cert_syllabi").fetchone()["c"]
print("  大纲套数：%s（预期 >= 40，首次启动自动播种）" % n_syl)
if n_syl < 40:
    print("  [WARN] 大纲少于 40 套，请检查 seed_syllabi 是否执行")

n_banks = conn.execute("SELECT COUNT(*) AS c FROM question_banks").fetchone()["c"]
n_bank_q = conn.execute("SELECT COUNT(*) AS c FROM bank_questions").fetchone()["c"]
print("  题库：%s 套 / %s 题" % (n_banks, n_bank_q))
if n_banks == 0:
    print("  [WARN] 当前题库为空：题库存在 MySQL 数据卷里，不会随代码自动导入。")
    print("         从测试环境迁移：测试环境执行 bash tools/export_banks.sh，")
    print("         把 backups/banks-*.sql 传到生产后执行 bash tools/import_banks.sh <文件>")
conn.close()
print("  迁移校验通过")
PY
then
  die "数据库迁移校验失败（见上），请查看 docker compose logs web 或按上线说明回滚"
fi

# ----------------------------------------------------------------------------
# 7/7 容器内 HTTP 冒烟
# ----------------------------------------------------------------------------
log "7/7 冒烟验证（容器内 HTTP 自检）"
if ! docker compose exec -T web python - <<'PY'
import json
import sys
import urllib.request

BASE = "http://127.0.0.1:5000"


def get(path):
    req = urllib.request.Request(BASE + path)
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.status, resp.read().decode("utf-8", "replace")


checks = []


def check(name, cond, detail=""):
    checks.append((name, bool(cond), detail))


try:
    s, home = get("/")
    check("首页 200", s == 200)
    check("首页含榜单卡片", 'id="home-ranking"' in home)
    check("首页不出现「顶部广告位」字样", "顶部广告位" not in home)

    s, dq = get("/daily-quiz")
    check("每日答题 200", s == 200)
    check("每日答题含答题卡结构", "quiz-play-layout" in dq)
    check("每日答题无「三级联动」文字", "三级联动" not in dq)

    s, login = get("/login")
    check("登录页 200", s == 200)

    s, slot_raw = get("/api/home-top-slot")
    slot = json.loads(slot_raw)
    slot_type = (slot.get("data") or {}).get("slot_type")
    check("顶部栏位接口正常", s == 200 and slot.get("ok") is True and slot_type in ("ad", "quote"),
          "slot_type=%s" % slot_type)

    s, cert = get("/cert/aliyun/acp/cloud")
    check("认证详情页 200", s == 200)

    s, syl = get("/cert/aliyun/acp/cloud/syllabus")
    check("大纲详情页 200", s == 200)

    s, iv = get("/interview")
    check("面试题库页 200", s == 200)

    s, sm = get("/sitemap.xml")
    check("sitemap 200", s == 200)
except Exception as exc:  # noqa: BLE001
    check("HTTP 自检执行", False, str(exc))

failed = 0
for name, passed, detail in checks:
    if passed:
        print("  [PASS] " + name)
    else:
        failed += 1
        print("  [FAIL] %s %s" % (name, detail))

if failed:
    print("  冒烟失败 %s 项" % failed)
    sys.exit(1)
print("  冒烟通过 %s 项" % len(checks))
PY
then
  die "冒烟验证失败（服务已启动，可查看 docker compose logs web，或按上线说明回滚）"
fi

# ----------------------------------------------------------------------------
# 完成
# ----------------------------------------------------------------------------
cat <<EOF

============================================================
 上线完成
============================================================
  访问地址 ：http://127.0.0.1:${WEB_PORT}/
  管理后台 ：http://127.0.0.1:${WEB_PORT}/admin/login
  数据备份 ：${BACKUP_FILE:-（首次部署，无历史数据）}
  容器状态 ：docker compose ps
  查看日志 ：docker compose logs -f --tail=100 web

 上线后建议手工确认：
  1) 后台登录 → 考试大纲 #syllabus（40 套大纲）/ 广告位管理 #banners
  2) 广告位上传测试图 → 首页看到 Banner → 停用后回退「每日一句」
  3) 每日答题 /daily-quiz：初始只显示「1. 选择认证」，点开始后才出现题目与答题卡

 回滚参考（详见 docs/生产上线说明-2026-12-16.md）：
  - 仅回退代码：git checkout <上线前提交> && docker compose up -d --build web
  - 恢复数据库：bash tools/restore_mysql.sh ${BACKUP_FILE:-backups/xxx.sql.gz} --yes && docker compose restart web
============================================================
EOF
