#!/bin/bash
# 卸载 LaunchAgent
set -euo pipefail

LABEL="io.github.crypto-social-radar"
PLIST="${HOME}/Library/LaunchAgents/${LABEL}.plist"

if [[ -f "$PLIST" ]]; then
  launchctl unload "$PLIST" 2>/dev/null || true
  rm -f "$PLIST"
  echo "✅ 已卸载 $LABEL"
  echo "   日志和报告保留: ~/Library/Logs/crypto-social-radar/"
  echo "   env 配置保留:    ~/.crypto-social-radar.env"
else
  echo "⚠️  $PLIST 不存在，无需卸载"
fi
