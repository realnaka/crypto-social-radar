#!/bin/bash
# crypto-social-radar 每日定时运行 wrapper
# 由 LaunchAgent 调用。负责：加载 env、跑 radar、推飞书、写日志、轮转旧日志。

set -euo pipefail

# === 路径 ===
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${HOME}/.crypto-social-radar.env"
LOG_DIR="${HOME}/Library/Logs/crypto-social-radar"
REPORT_DIR="${SKILL_DIR}/reports"
TICKERS="${SKILL_DIR}/tickers.yaml"

mkdir -p "$LOG_DIR" "$REPORT_DIR"

DATE_TAG="$(date +%Y%m%d)"
LOG_FILE="${LOG_DIR}/run_${DATE_TAG}.log"

# 重定向所有输出到日志（同时回显到 stdout，方便手动跑时看到）
exec > >(tee -a "$LOG_FILE") 2>&1

echo "===== crypto-social-radar daily run ====="
echo "started_at: $(date '+%Y-%m-%d %H:%M:%S %z')"
echo "skill_dir:  $SKILL_DIR"
echo "log_file:   $LOG_FILE"

# === 加载环境变量 ===
if [[ ! -f "$ENV_FILE" ]]; then
  echo "ERROR: env 文件不存在: $ENV_FILE"
  echo "请创建该文件并写入："
  echo "  OPENNEWS_TOKEN=xxx"
  echo "  FEISHU_WEBHOOK=https://open.feishu.cn/open-apis/bot/v2/hook/xxx"
  exit 1
fi

# 安全 source（确保权限是 600）
chmod 600 "$ENV_FILE" || true
set -a
# shellcheck source=/dev/null
source "$ENV_FILE"
set +a

if [[ -z "${OPENNEWS_TOKEN:-}" ]]; then
  echo "ERROR: OPENNEWS_TOKEN 未设置（检查 $ENV_FILE）"
  exit 1
fi

# === 找 python3 (LaunchAgent 默认 PATH 很短) ===
PYTHON_BIN="${PYTHON_BIN:-/usr/bin/python3}"
for cand in /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
  if [[ -x "$cand" ]]; then PYTHON_BIN="$cand"; break; fi
done
echo "python:     $PYTHON_BIN ($("$PYTHON_BIN" --version 2>&1))"

# 检查 pyyaml
if ! "$PYTHON_BIN" -c "import yaml" 2>/dev/null; then
  echo "WARN: pyyaml 未安装，尝试安装..."
  "$PYTHON_BIN" -m pip install --user pyyaml || {
    echo "ERROR: 无法安装 pyyaml，请手动 pip install pyyaml"
    exit 1
  }
fi

# === 跑 radar ===
echo ""
echo "===== running radar ====="
cd "$SKILL_DIR"
"$PYTHON_BIN" scripts/radar.py \
  --config "$TICKERS" \
  --output "$REPORT_DIR/" \
  --days 14 \
  ${FEISHU_WEBHOOK:+--feishu-webhook "$FEISHU_WEBHOOK"} \
  ${FEISHU_SECRET:+--feishu-secret "$FEISHU_SECRET"}

echo ""
echo "ended_at: $(date '+%Y-%m-%d %H:%M:%S %z')"

# === 日志轮转：保留最近 30 天 ===
find "$LOG_DIR" -name 'run_*.log' -mtime +30 -delete 2>/dev/null || true
# 报告也保留 30 天（按需调整）
find "$REPORT_DIR" -name '*.md' -mtime +30 -delete 2>/dev/null || true

echo "===== done ====="
