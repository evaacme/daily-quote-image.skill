#!/bin/bash
# 每日名言图片自动生成脚本

cd /Users/wuhao/.qclaw/skills/daily-quote-image/scripts/
source ~/.zshrc  # 加载环境变量

# 生成图片
python3 generate.py

# 发送图片到微信（使用 openclaw CLI）
openclaw message send \
  --channel openclaw-weixin \
  --target "o9cq80xdQJA2R-2p4gDNrBUrcEIk@im.wechat" \
  --file "/Users/wuhao/.qclaw/skills/daily-quote-image/output/daily_quote_1.png" \
  --message "📜 每日名言 第1张"

openclaw message send \
  --channel openclaw-weixin \
  --target "o9cq80xdQJA2R-2p4gDNrBUrcEIk@im.wechat" \
  --file "/Users/wuhao/.qclaw/skills/daily-quote-image/output/daily_quote_2.png" \
  --message "📜 每日名言 第2张"

openclaw message send \
  --channel openclaw-weixin \
  --target "o9cq80xdQJA2R-2p4gDNrBUrcEIk@im.wechat" \
  --file "/Users/wuhao/.qclaw/skills/daily-quote-image/output/daily_quote_3.png" \
  --message "📜 每日名言 第3张"

echo "✅ 每日名言图片已生成并发送"
