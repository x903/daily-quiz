#!/usr/bin/env bash
# 把 tools/export_banks.sh 导出的题库 SQL 导入当前环境（生产 / 新环境）。
# 导入前自动整库备份（可用 --skip-backup 跳过）；导入后按 cert_path 重映射分类 ID，
# 再校验题量与分类、大纲、知识点关联。
# 用法：
#   bash tools/import_banks.sh backups/banks-20261216-170000.sql
#   bash tools/import_banks.sh backups/banks-20261216-170000.sql --skip-backup
#   bash tools/import_banks.sh backups/banks-20261216-170000.sql --reset  # 先清空三张表再导入
set -euo pipefail
cd "$(dirname "$0")/.."

FILE=""
SKIP_BACKUP=0
RESET=0
for arg in "$@"; do
  case "$arg" in
    --skip-backup) SKIP_BACKUP=1 ;;
    --reset) RESET=1 ;;
    -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
    -*) echo "未知参数：$arg（可用：--skip-backup、--reset、--help）" >&2; exit 2 ;;
    *) FILE="$arg" ;;
  esac
done
if [ -z "$FILE" ]; then
  echo "用法：bash tools/import_banks.sh <题库SQL文件> [--skip-backup] [--reset]" >&2
  exit 2
fi
[ -f "$FILE" ] || { echo "题库导出文件不存在：$FILE" >&2; exit 2; }
FILE="$(cd "$(dirname "$FILE")" && pwd)/$(basename "$FILE")"
if ! grep -Eq "REPLACE INTO|INSERT INTO" "$FILE"; then
  echo "文件里没有题库数据语句，请确认它由 tools/export_banks.sh 导出：$FILE" >&2
  exit 2
fi

# 开发验证时可设 BANK_TARGET_DB 指向临时库；生产不设置，默认使用 db 容器的 MYSQL_DATABASE
DB_ENV_ARGS=()
if [ -n "${BANK_TARGET_DB:-}" ]; then
  DB_ENV_ARGS=(-e "MYSQL_DATABASE=${BANK_TARGET_DB}")
fi

exec_db() {
  docker compose exec -T "${DB_ENV_ARGS[@]}" db "$@"
}

# 在 db 容器内查询，密码从容器环境变量读取
db_query() {
  exec_db sh -c \
    'exec mysql --default-character-set=utf8mb4 -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE" -N' \
    <<<"$1" 2>/dev/null
}

echo "[import] 等待 MySQL 就绪..."
for i in $(seq 1 30); do
  if exec_db sh -c \
       'mysqladmin ping -h 127.0.0.1 -uroot -p"$MYSQL_ROOT_PASSWORD" --silent' >/dev/null 2>&1; then
    break
  fi
  if [ "$i" -eq 30 ]; then
    echo "[import] MySQL 未就绪，请先确认 docker compose ps 中 db 为 healthy" >&2
    exit 1
  fi
  sleep 2
done

CURRENT="$(db_query 'SELECT COUNT(*) FROM question_banks;' || true)"
if [ "$SKIP_BACKUP" != "1" ] && [ -n "$CURRENT" ] && [ "$CURRENT" -gt 0 ] && [ -z "${BANK_TARGET_DB:-}" ]; then
  echo "[import] 当前已有题库 ${CURRENT} 套，导入前自动备份整库..."
  bash tools/backup_mysql.sh
fi

echo "[import] 导入题库数据：$FILE"
{
  printf 'SET FOREIGN_KEY_CHECKS=0;\n'
  if [ "$RESET" = "1" ]; then
    printf 'TRUNCATE TABLE bank_questions;\nTRUNCATE TABLE question_banks;\nTRUNCATE TABLE questions;\n'
  fi
  cat "$FILE"
  printf '\nSET FOREIGN_KEY_CHECKS=1;\n'
} | exec_db sh -c \
    'exec mysql --default-character-set=utf8mb4 -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"'

# 两环境分类是各自幂等播种的，自增 ID 可能不同（测试库可能有历史空号）。
# 题库带 cert_path，可按 path_slug 对齐分类；大纲再按分类对齐。
echo "[import] 对齐分类与大纲关联（按 cert_path / 分类映射）..."
db_query "
SET FOREIGN_KEY_CHECKS=0;
UPDATE question_banks qb
  JOIN cert_categories c ON c.path_slug = qb.cert_path
  SET qb.category_id = c.id
  WHERE qb.cert_path <> '' AND (qb.category_id IS NULL OR qb.category_id <> c.id);
UPDATE question_banks qb
  JOIN (SELECT category_id, MIN(id) AS sid FROM cert_syllabi GROUP BY category_id) s
    ON s.category_id = qb.category_id
  SET qb.syllabus_id = s.sid
  WHERE qb.syllabus_id IS NOT NULL;
SET FOREIGN_KEY_CHECKS=1;
SELECT COUNT(*) FROM question_banks;
" >/dev/null

BANKS="$(db_query 'SELECT COUNT(*) FROM question_banks;' || echo 0)"
BANK_Q="$(db_query 'SELECT COUNT(*) FROM bank_questions;' || echo 0)"
LEGACY_Q="$(db_query 'SELECT COUNT(*) FROM questions;' || echo 0)"
BAD_CAT="$(db_query 'SELECT COUNT(*) FROM question_banks qb LEFT JOIN cert_categories c ON c.id=qb.category_id WHERE qb.category_id IS NOT NULL AND c.id IS NULL;' || echo 0)"
CAT_MISMATCH="$(db_query 'SELECT COUNT(*) FROM question_banks qb JOIN cert_categories c ON c.id=qb.category_id WHERE qb.cert_path <> c.path_slug;' || echo 0)"
BAD_SYL="$(db_query 'SELECT COUNT(*) FROM question_banks qb LEFT JOIN cert_syllabi s ON s.id=qb.syllabus_id WHERE qb.syllabus_id IS NOT NULL AND s.id IS NULL;' || echo 0)"
BAD_NODE="$(db_query 'SELECT COUNT(*) FROM bank_questions bq LEFT JOIN syllabus_nodes n ON n.id=bq.syllabus_node_id WHERE bq.syllabus_node_id IS NOT NULL AND n.id IS NULL;' || echo 0)"
ORPHAN_Q="$(db_query 'SELECT COUNT(*) FROM bank_questions bq LEFT JOIN question_banks qb ON qb.id=bq.bank_id WHERE qb.id IS NULL;' || echo 0)"
BAD_LEGACY="$(db_query 'SELECT COUNT(*) FROM questions q LEFT JOIN cert_categories c ON c.id=q.cert_category_id WHERE q.cert_category_id IS NOT NULL AND c.id IS NULL;' || echo 0)"

echo "[import] 导入结果："
echo "  question_banks  : ${BANKS} 套"
echo "  bank_questions  : ${BANK_Q} 题"
echo "  questions(旧库) : ${LEGACY_Q} 题"
echo "  关联校验：分类缺失 ${BAD_CAT}，分类不匹配 ${CAT_MISMATCH}，大纲缺失 ${BAD_SYL}，知识点缺失 ${BAD_NODE}，孤儿题目 ${ORPHAN_Q}，旧题库分类缺失 ${BAD_LEGACY}"

if [ "${BANKS:-0}" -le 0 ] || [ "${BANK_Q:-0}" -le 0 ]; then
  echo "[import] 导入后题库为空，请检查导出文件是否完整" >&2
  exit 1
fi
if [ "${BAD_CAT:-0}" -ne 0 ] || [ "${CAT_MISMATCH:-0}" -ne 0 ] || [ "${BAD_SYL:-0}" -ne 0 ] \
   || [ "${BAD_NODE:-0}" -ne 0 ] || [ "${ORPHAN_Q:-0}" -ne 0 ] || [ "${BAD_LEGACY:-0}" -ne 0 ]; then
  echo "[import] 题库已写入，但存在找不到对应分类 / 大纲 / 知识点的关联。" >&2
  echo "[import] 常见原因：生产库与导出环境的分类或大纲版本不一致；请先确认生产已按当前代码启动过 init_db（大纲 40 套）。" >&2
  exit 1
fi

echo "[import] 完成。前台题库、模拟卷、面试题与每日答题已可用（刷新页面即可，无需重启）。"
