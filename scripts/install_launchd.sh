#!/bin/bash
# 一键安装 LaunchAgent 到 ~/Library/LaunchAgents/，并 load 让它生效
# 用法: bash scripts/install_launchd.sh

set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TEMPLATE="${SKILL_DIR}/examples/launchd.plist.template"
LABEL="io.github.crypto-social-radar"
PLIST_DST="${HOME}/Library/LaunchAgents/${LABEL}.plist"
LOG_DIR="${HOME}/Library/Logs/crypto-social-radar"
ENV_FILE="${HOME}/.crypto-social-radar.env"

echo "===== install crypto-social-radar LaunchAgent ====="
echo "skill_dir: $SKILL_DIR"
echo "plist:     $PLIST_DST"

# === 1. 检查 env 文件 ===
if [[ ! -f "$ENV_FILE" ]]; then
  echo ""
  echo "未找到 $ENV_FILE"
  echo "正在创建模板（请编辑后再运行本脚本）..."
  cat > "$ENV_FILE" <<EOF
# crypto-social-radar 配置（chmod 600 已自动设置）
OPENNEWS_TOKEN=请填入你的_6551_token
FEISHU_WEBHOOK=https://open.feishu.cn/open-apis/bot/v2/hook/请填入你的_webhook
# 如果机器人开了签名校验，再填这个：
# FEISHU_SECRET=
EOF
  chmod 600 "$ENV_FILE"
  echo "已创建模板：$ENV_FILE"
  echo "请编辑后重新运行: bash $0"
  exit 1
fi

# 检查 token 是否还是占位
if grep -q "请填入" "$ENV_FILE"; then
  echo ""
  echo "ERROR: $ENV_FILE 里还有"请填入"占位文本，请先填好真实值"
  exit 1
fi
chmod 600 "$ENV_FILE"

# === 2. 检查 tickers.yaml ===
if [[ ! -f "${SKILL_DIR}/tickers.yaml" ]]; then
  echo ""
  echo "未找到 ${SKILL_DIR}/tickers.yaml"
  echo "请先复制示例: cp examples/tickers.example.yaml tickers.yaml"
  exit 1
fi

# === 3. 准备目录 ===
mkdir -p "${HOME}/Library/LaunchAgents"
mkdir -p "$LOG_DIR"

# === 4. 渲染 plist（替换占位符）===
sed -e "s|{{SKILL_DIR}}|${SKILL_DIR}|g" \
    -e "s|{{HOME}}|${HOME}|g" \
    "$TEMPLATE" > "$PLIST_DST"
echo "已写入: $PLIST_DST"

# === 5. 卸载旧版本（如果存在），再加载新版本 ===
launchctl unload "$PLIST_DST" 2>/dev/null || true
sleep 0.5
launchctl load -w "$PLIST_DST"
sleep 1   # 给 launchd 一点时间注册

# === 6. 确认加载成功（用 print 比 list 更可靠）===
echo ""
echo "===== verify ====="
if launchctl print "gui/$(id -u)/${LABEL}" >/dev/null 2>&1; then
  echo "✅ LaunchAgent 已加载: $LABEL"
  STATE=$(launchctl print "gui/$(id -u)/${LABEL}" 2>/dev/null | grep -E '^\s*state\s*=' | head -1 | awk -F= '{print $2}' | xargs)
  echo "   state: $STATE"
else
  echo "❌ 加载失败"
  echo "   尝试: launchctl load -w $PLIST_DST 看错误"
  exit 1
fi

# === 7. 提示后续 ===
NEXT_RUN=$(date -j -v+1d -v10H -v0M -v0S '+%Y-%m-%d 10:00' 2>/dev/null || echo "明天 10:00")
NOW_HOUR=$(date +%H)
if [[ "$NOW_HOUR" -lt 10 ]]; then
  NEXT_RUN=$(date -j -v10H -v0M -v0S '+%Y-%m-%d 10:00')
fi

cat <<EOF

===== 安装完成 =====
✅ 每天 ${NEXT_RUN} 自动跑（如果机器在睡眠/关机，醒来后会补跑）
   日志: $LOG_DIR/run_YYYYMMDD.log
   报告: $SKILL_DIR/reports/

常用命令：
  立即手动跑一次:    bash $SKILL_DIR/scripts/run_daily.sh
  查看下次触发时间:  launchctl list | grep $LABEL
  查看日志:         tail -f $LOG_DIR/run_\$(date +%Y%m%d).log
  暂停定时:         launchctl unload $PLIST_DST
  恢复定时:         launchctl load -w $PLIST_DST
  完全卸载:         bash $SKILL_DIR/scripts/uninstall_launchd.sh

EOF
