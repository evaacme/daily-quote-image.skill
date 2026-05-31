#!/bin/bash

# 每日名言图片定时任务脚本
# 每天中午12点执行：生成图片并发送到微信

# 设置工作目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$SCRIPT_DIR")"
OUTPUT_DIR="$SKILL_DIR/output"

# 进入脚本目录
cd "$SCRIPT_DIR" || exit 1

# 生成图片
echo "🎨 开始生成每日名言图片..."
python3 generate.py

# 检查图片是否生成成功
if [ ! -f "$OUTPUT_DIR/daily_quote_1.png" ]; then
    echo "❌ 图片生成失败"
    exit 1
fi

echo "✅ 图片生成成功"

# 发送图片到微信（不发送额外文字信息）
echo "📤 正在发送图片到微信..."

# openclaw 完整路径
OPENCLAW="/Users/wuhao/Library/Application Support/QClaw/openclaw/config/bin/openclaw"

# 发送第1张图片
"$OPENCLAW" message send \
  --channel openclaw-weixin \
  --target "o9cq80xdQJA2R-2p4gDNrBUrcEIk@im.wechat" \
  --media "$OUTPUT_DIR/daily_quote_1.png"

# 发送第2张图片
"$OPENCLAW" message send \
  --channel openclaw-weixin \
  --target "o9cq80xdQJA2R-2p4gDNrBUrcEIk@im.wechat" \
  --media "$OUTPUT_DIR/daily_quote_2.png"

# 发送第3张图片
"$OPENCLAW" message send \
  --channel openclaw-weixin \
  --target "o9cq80xdQJA2R-2p4gDNrBUrcEIk@im.wechat" \
  --media "$OUTPUT_DIR/daily_quote_3.png"

echo "✅ 所有图片已发送完成"
