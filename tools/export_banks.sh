#!/usr/bin/env bash
# 导出题库数据（question_banks / bank_questions / questions 三张表）。
# 只含题库与题目，不含用户、成绩、积分、广告、验证码等测试环境数据。
# 用法：
#   bash tools/export_banks.sh                    # 输出 backups/banks-<时间戳>.sql
#   bash tools/export_banks.sh /tmp/banks.sql     # 指定输出文件
# 导出文件带回生产后执行：
#   bash tools/import_banks.sh backups/banks-<时间戳>.sql
set -euo pipefail
cd "$(dirname "$0")/.."

OUT="${1:-backups/banks-$(date +%Y%m%d-%H%M%S).sql}"
mkdir -p "$(dirname "$OUT")"

echo "[export] 导出题库相关三张表 -> $OUT"
# 密码从容器环境变量读取，不出现在宿主机命令行与历史记录里
# --no-create-info：只导数据不带 DDL（生产 schema 由 web 启动时 init_db 建好）
# --complete-insert：每行带列名，避免两环境因历史迁移导致列顺序不同而错位
# --replace：生成 REPLACE INTO，生产可重复导入且按主键幂等
docker compose exec -T db sh -c 'exec mysqldump -uroot -p"$MYSQL_ROOT_PASSWORD" \
  --single-transaction --quick --skip-lock-tables --no-tablespaces \
  --set-gtid-purged=OFF --default-character-set=utf8mb4 \
  --no-create-info --complete-insert --replace \
  "$MYSQL_DATABASE" question_banks bank_questions questions' > "$OUT"

if [ ! -s "$OUT" ] || ! grep -Eq "REPLACE INTO|INSERT INTO" "$OUT"; then
  echo "[export] 导出失败：文件为空或缺少数据语句，请检查 db 容器状态" >&2
  exit 1
fi

SIZE="$(wc -c < "$OUT" | tr -d ' ')"
echo "[export] 完成：$OUT（${SIZE} 字节）"
echo "[export] 下一步：把文件传到生产，执行 bash tools/import_banks.sh $(basename "$OUT")"
