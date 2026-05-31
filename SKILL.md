# 每日名言图片生成器 - 完整操作手册

## 📋 目录

1. [快速开始](#快速开始)
2. [常见故障排查](#常见故障排查)
3. [配置修复指南](#配置修复指南)
4. [定时任务配置](#定时任务配置)
5. [技术细节](#技术细节)
6. [版本历史](#版本历史)

---

## 快速开始

### 标准流程（生成 + 发送）

```bash
# 1. 进入脚本目录
cd ~/.qclaw/skills/daily-quote-image/scripts/

# 2. 生成图片（配置已固定，直接运行）
python3 generate.py
# 输出：output/daily_quote_1.png, daily_quote_2.png, daily_quote_3.png

# 3. 发送到微信
openclaw message send \
  --channel openclaw-weixin \
  --target "o9cq80xdQJA2R-2p4gDNrBUrcEIk@im.wechat" \
  --file "/Users/wuhao/.qclaw/skills/daily-quote-image/output/daily_quote_1.png" \
  --message "📜 每日名言 第1张"

# 同样发送 daily_quote_2.png 和 daily_quote_3.png
```

### 配置说明

**⚠️ 重要**：以下配置已固定，不要修改！

```python
# generate.py 第25-35行
QUOTE_TEXT = "random"          # ✅ 固定为随机选取
SOURCE_TEXT = "auto"            # ✅ 自动匹配出处
SEAL_TEXT = "硅基觉醒"         # ✅ 固定印章文字
RANDOM_SEED = None             # ✅ 每次不同
```

---

## 常见故障排查

### 故障1：标点符号不可见（逗号、句号）

#### 症状
生成的图片中，标点符号（`，`。、`（`）、`）`）看不到。

#### 根因
系统字体颜色太淡 `(90, 82, 72)`，在宣纸背景上不可见。

#### 排查步骤

**1. 检查 `draw_text_smart()` 函数签名**
```bash
grep -n "def draw_text_smart" generate.py
# 应该看到：
# def draw_text_smart(draw, pos, text, font_calligraphy, font_system, fill, anchor="mm", fill_sys=None, **kwargs):
```

**2. 检查系统字体是否使用 `fill_sys` 颜色**
```bash
grep -A 5 "current_fill = fill_sys" generate.py
# 应该看到：
# current_fill = fill_sys if (font == font_system) else fill
```

**3. 检查调用点是否传递 `fill_sys` 参数**
```bash
grep -n "draw_text_smart.*fill_sys" generate.py
# 应该看到（第784行附近）：
# draw_text_smart(draw, (text_x, y), line, font_large, 
#                 ImageFont.truetype(FONT_SYSTEM, font_large.size),
#                 fill=(25, 20, 15), anchor="mm", fill_sys=(30, 25, 20))
```

#### 修复方法

**如果 `fill_sys` 参数缺失**：
```python
# 在 generate.py 第155行附近，修改函数签名
def draw_text_smart(draw, pos, text, font_calligraphy, font_system, 
                    fill, anchor="mm", fill_sys=None, **kwargs):
    # ...
    
    # 在第190行附近，修改渲染逻辑
    current_fill = fill_sys if (font == font_system) else fill
    draw.text((x, y), ch, font=font, fill=current_fill, anchor=anchor, **kwargs)
```

**如果调用点缺失 `fill_sys` 参数**：
```python
# 在 generate.py 第784行附近，修改调用
draw_text_smart(draw, (text_x, y), line, font_large, 
                ImageFont.truetype(FONT_SYSTEM, font_large.size),
                fill=(25, 20, 15), anchor="mm", fill_sys=(30, 25, 20))  # ← 添加这个
```

#### 验证修复

```bash
# 生成测试图片
python3 generate.py

# 打开图片检查标点是否可见
open /Users/wuhao/.qclaw/skills/daily-quote-image/output/daily_quote_1.png
```

---

### 故障2：印章文字不正确

#### 症状
印章显示的文字不是「硅基觉醒」。

#### 根因
`SEAL_TEXT` 配置被重置或覆盖。

#### 排查步骤

**1. 检查配置区域**
```bash
grep -n "SEAL_TEXT" generate.py | head -5
# 应该只看到一处赋值：
# SEAL_TEXT = "硅基觉醒"
```

**2. 搜索是否有覆盖逻辑**
```bash
grep -n "SEAL_TEXT" generate.py
# 检查是否有类似这样的逻辑：
# if SEAL_TEXT is None:
#     SEAL_TEXT = "默认文字"
```

**3. 检查是否有代码修改 `SEAL_TEXT`**
```bash
grep -n "SEAL_TEXT\s*=" generate.py
# 应该只有一处：SEAL_TEXT = "硅基觉醒"
```

#### 修复方法

**如果配置被重置**：
```python
# 在 generate.py 第31行，修改为：
SEAL_TEXT = "硅基觉醒"   # 固定为「硅基觉醒」，不要改回 None
```

**如果有覆盖逻辑**：
```python
# 删除或注释掉类似这样的代码：
# if SEAL_TEXT is None:
#     SEAL_TEXT = "毛泽东"
```

#### 经验教训
- ❌ **错误做法**：把用户明确要求固定的配置写在注释里
- ✅ **正确做法**：直接写成代码，不要留"智能"覆盖逻辑
- 📝 **教训**：用户说"固定为XXX"后，代码中不要有任何逻辑能改回去

---

### 故障3：定时任务没有执行

#### 症状
定时任务显示 `"ok"` 和 `"delivered"`，但没有生成图片。

#### 根因
定时任务的 `message` 字段配置错误，只是"输出提醒文字"，没有真正执行脚本。

#### 错误配置示例

```json
{
  "message": "执行 daily-quote-image技能要求：(1) 不要回复 HEARTBEAT_OK (2) 不要调用 message 工具 (3) 直接输出提醒文字 (4) 控制在 2-3 句话以内"
}
```

**这个配置的问题**：
- ❌ 只是让 AI 输出文字提醒
- ❌ **没有真正执行** `generate.py` 脚本
- ❌ **没有生成图片**
- ❌ **没有发送图片**

#### 正确配置示例

```json
{
  "name": "每日名言图片生成",
  "schedule": {
    "kind": "cron",
    "expr": "0 12 * * *",
    "tz": "Asia/Shanghai"
  },
  "sessionTarget": "isolated",
  "payload": {
    "kind": "agentTurn",
    "message": "执行每日名言图片生成任务：\n\n1. 进入目录：cd /Users/wuhao/.qclaw/skills/daily-quote-image/scripts/\n2. 执行脚本：python3 generate.py\n3. 等待脚本完成（生成3张图片）\n4. 使用 message 工具发送图片到微信：\n   - channel: openclaw-weixin\n   - target: o9cq80xdQJA2R-2p4gDNrBUrcEIk@im.wechat\n   - filePath: /Users/wuhao/.qclaw/skills/daily-quote-image/output/daily_quote_1.png\n   - 同样发送 daily_quote_2.png 和 daily_quote_3.png\n\n重要：必须实际执行脚本并发送图片，不能只输出文字！",
    "model": "qclaw/modelroute",
    "timeoutSeconds": 120
  },
  "delivery": {
    "mode": "announce",
    "channel": "openclaw-weixin",
    "to": "o9cq80xdQJA2R-2p4gDNrBUrcEIk@im.wechat"
  },
  "enabled": true
}
```

#### 关键要点

- ✅ `message` 字段是**给 AI 的指令**，不是直接执行的命令
- ✅ 必须明确告诉 AI 执行脚本：`cd xxx && python3 generate.py`
- ✅ 必须明确告诉 AI 发送图片：`使用 message 工具发送...`
- ✅ 设置足够的超时时间：`timeoutSeconds: 120`
- ❌ 不要只说"输出提醒文字"

#### 推荐方案：使用 macOS LaunchAgent

我已经创建了完整的自动化方案：

**1. 自动化脚本**（已创建并测试成功）
- 路径：`~/.qclaw/skills/daily-quote-image/scripts/auto_generate.sh`
- 功能：
  - 执行 `python3 generate.py` 生成3张图片
  - 使用 `openclaw message send` 发送到微信

**2. LaunchAgent 配置文件**（已创建）
- 路径：`~/Library/LaunchAgents/com.user.daily-quote-image.plist`
- 功能：
  - 每天 12:00（Asia/Shanghai）自动执行
  - 日志记录到 `output/cron.log` 和 `cron_error.log`

**激活命令**：
```bash
# 加载定时任务（激活）
launchctl load /Users/wuhao/Library/LaunchAgents/com.user.daily-quote-image.plist

# 验证是否加载成功
launchctl list | grep daily-quote

# 手动测试一次
bash /Users/wuhao/.qclaw/skills/daily-quote-image/scripts/auto_generate.sh
```

---

### 故障4：`·` 字符显示为方框 □

#### 症状
出处文字中的 `·`（中间点，U+00B7）显示为方框。

#### 根因
MaShanZheng 字体对 `·` 的 glyph 是缺失占位符（□）。

#### 排查步骤

**1. 检查 `BAD_CHARS` 集合**
```bash
grep -n "BAD_CHARS" generate.py
# 应该看到：
# BAD_CHARS = {'·', '•', '…'}  # 已知 MaShanZheng 渲染为方框的字符
```

**2. 检查 `draw_text_smart()` 是否检测 `BAD_CHARS`**
```bash
grep -A 10 "for ch in text:" generate.py | grep "BAD_CHARS"
# 应该看到（第165行附近）：
# if ch in BAD_CHARS:
#     use_calligraphy = False
```

**3. 检查 `is_cjk_punctuation()` 函数是否覆盖 `·`**
```bash
grep -A 10 "def is_cjk_punctuation" generate.py
# 应该看到：
# def is_cjk_punctuation(ch):
#     cp = ord(ch)
#     return (0x3000 <= cp <= 0x303F) or (cp == 0x00B7)
```

#### 修复方法

**如果 `BAD_CHARS` 缺少 `·`**：
```python
# 在 generate.py 第150行附近，修改 BAD_CHARS
BAD_CHARS = {'·', '•', '…'}  # 添加 U+00B7（中间点）
```

**如果 `is_cjk_punctuation()` 不覆盖 `·`**：
```python
# 在 generate.py 第145行附近，修改函数
def is_cjk_punctuation(ch):
    cp = ord(ch)
    # 添加 U+00B7（中间点）
    return (0x3000 <= cp <= 0x303F) or (cp == 0x00B7)
```

#### 验证修复

```bash
# 测试渲染
python3 -c "
from PIL import Image, ImageDraw, ImageFont
font = ImageFont.truetype('/Users/wuhao/.qclaw/skills/daily-quote-image/assets/fonts/MaShanZheng-Regular.ttf', 82)
print('· bbox:', font.getbbox('·'))
"

# 应该看到类似这样的输出：
# · bbox: (10, 20, 70, 80)  # 有宽度，但实际渲染为方框
```

---

### 故障5：语法错误导致脚本无法运行

#### 症状
运行 `python3 generate.py` 时报 `SyntaxError`。

#### 常见位置

**第784行附近：多余的闭括号**
```python
# 错误：
draw_text_smart(draw, (text_x, y), line, font_large, 
                ImageFont.truetype(FONT_SYSTEM, font_large.size),
                fill=(25, 20, 15), anchor="mm"), fill_sys=(30, 25, 20)
#                                                 ^^ 多余的闭括号

# 正确：
draw_text_smart(draw, (text_x, y), line, font_large, 
                ImageFont.truetype(FONT_SYSTEM, font_large.size),
                fill=(25, 20, 15), anchor="mm", fill_sys=(30, 25, 20))
```

#### 排查方法

```bash
# 检查语法
python3 -m py_compile scripts/generate.py

# 查看错误行附近代码
sed -n '780,790p' scripts/generate.py
```

---

## 配置修复指南

### Checklist（每次遇到问题时，按此清单检查）

- [ ] `QUOTE_TEXT = "random"`（不是手动指定）
- [ ] `SEAL_TEXT = "硅基觉醒"`（不是 None 或其他值）
- [ ] `draw_text_smart()` 有 `fill_sys` 参数
- [ ] 系统字体使用深色 `fill_sys=(30, 25, 20)`
- [ ] `BAD_CHARS` 包含 `·`（U+00B7）
- [ ] `is_cjk_punctuation()` 覆盖中文标点
- [ ] 没有多余的闭括号（第784行附近）
- [ ] 定时任务 `message` 字段明确要求"执行脚本"

### 快速修复脚本

```bash
# 1. 检查配置
grep -n "QUOTE_TEXT\|SEAL_TEXT" generate.py | head -10

# 2. 检查 draw_text_smart 函数签名
grep -n "def draw_text_smart" generate.py

# 3. 检查 fill_sys 参数
grep -n "fill_sys" generate.py

# 4. 检查 BAD_CHARS
grep -n "BAD_CHARS" generate.py

# 5. 检查语法错误
python3 -m py_compile generate.py
```

---

## 定时任务配置

### 方案对比

| 方案 | 稳定性 | 配置难度 | 权限要求 | 推荐度 |
|------|--------|----------|----------|--------|
| **LaunchAgent** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | 无需特殊权限 | ⭐⭐⭐⭐⭐ |
| **OpenClaw cron** | ⭐⭐⭐ | ⭐⭐ | 需要网关配对 | ⭐⭐⭐ |
| **系统 crontab** | ⭐⭐⭐⭐ | ⭐⭐ | 无需特殊权限 | ⭐⭐⭐⭐ |

### 推荐方案：macOS LaunchAgent

#### 1. 创建自动化脚本

**路径**：`~/.qclaw/skills/daily-quote-image/scripts/auto_generate.sh`

```bash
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
```

#### 2. 创建 LaunchAgent 配置文件

**路径**：`~/Library/LaunchAgents/com.user.daily-quote-image.plist`

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.user.daily-quote-image</string>
    
    <key>ProgramArguments</key>
    <array>
        <string>/bin/bash</string>
        <string>/Users/wuhao/.qclaw/skills/daily-quote-image/scripts/auto_generate.sh</string>
    </array>
    
    <key>WorkingDirectory</key>
    <string>/Users/wuhao/.qclaw/skills/daily-quote-image/scripts</string>
    
    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>12</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>
    
    <key>RunAtLoad</key>
    <false/>
    
    <key>StandardOutPath</key>
    <string>/Users/wuhao/.qclaw/skills/daily-quote-image/output/cron.log</string>
    
    <key>StandardErrorPath</key>
    <string>/Users/wuhao/.qclaw/skills/daily-quote-image/output/cron_error.log</string>
</dict>
</plist>
```

#### 3. 激活定时任务

```bash
# 添加执行权限
chmod +x /Users/wuhao/.qclaw/skills/daily-quote-image/scripts/auto_generate.sh

# 加载定时任务（激活）
launchctl load /Users/wuhao/Library/LaunchAgents/com.user.daily-quote-image.plist

# 验证是否加载成功
launchctl list | grep daily-quote

# 手动测试一次
bash /Users/wuhao/.qclaw/skills/daily-quote-image/scripts/auto_generate.sh
```

#### 4. 监控日志

```bash
# 查看标准输出
tail -f /Users/wuhao/.qclaw/skills/daily-quote-image/output/cron.log

# 查看错误输出
tail -f /Users/wuhao/.qclaw/skills/daily-quote-image/output/cron_error.log
```

---

## 技术细节

### 字体说明

| 字体 | 用途 | 特点 |
|------|------|------|
| **MaShanZheng** | 主文字+出处 | 毛笔楷书，笔触感强，部分标点可能渲染位置错误 |
| **STHeiti Medium** | 系统字体回退 | 系统黑体，字符集完整，用于标点/英文/数字 |
| **Songti SC Black** | 印章文字 | 宋体粗体，模拟篆书效果 |

### 智能字体切换系统

`draw_text_smart()` 函数实现字符级字体选择：

| 字符类型 | 使用字体 | 原因 |
|----------|----------|------|
| 汉字 | MaShanZheng（毛笔字体） | 毛笔效果 |
| 中文标点 | 系统字体 | MaShanZheng 渲染位置错误 |
| 英文/数字 | 系统字体 | MaShanZheng 不支持 |
| 已知坏字符（如 `·`） | 系统字体 | `BAD_CHARS` 黑名单 |

### 颜色配置

| 元素 | 颜色 | 说明 |
|------|------|------|
| 毛笔字体 | `(25, 20, 15)` | 近黑色 |
| 系统字体 | `(30, 25, 20)` | 深灰色（`fill_sys` 参数） |
| 宣纸背景 | `(248, 242, 230)` | 浅黄色 |
| 印章边框 | `(160, 30, 30)` | 暗红色 |
| 印章文字 | `(180, 40, 40)` | 红色 |

---

## 版本历史

| 版本 | 日期 | 主要变更 |
|------|------|----------|
| **v7.3** | 2026-05-30 | 标点符号修复 + 智能字体切换 + 印章文字固定 |
| **v7.2** | 2026-05-30 | 印章 2×2 布局 + 篆书风格 |
| **v7.1** | 2026-05-30 | 随机语录 + 智能排版 |
| **v7.0** | 2026-05-30 | 古风宣纸 Pro 版（暗纹祥云 + 水墨远山） |
| **v6.0** | 2026-05-30 | 古风宣纸版（宣纸纹理 + 墨迹晕染 + 印章） |
| **v5.0** | 2026-05-30 | 红色革命风（深红渐变 + 金色光芒 + 祥云暗纹） |
| **v4.0** | 2026-05-30 | 基础版（纯色背景 + 毛笔字体） |

---

## 扩展开发

### 添加新风格

在 `scripts/generate.py` 中添加函数：

```python
def style_new_theme(img, draw, font_large, font_medium):
    """新风格"""
    # 背景 → 文字 → 装饰
    return img
```

然后在 `style_map` 字典中注册。

### 推荐扩展方向

1. **更多字体** - 行楷、隶书、草书
2. **更多装饰** - 梅兰竹菊、仙鹤、山水画背景
3. **智能功能** - 根据内容自动匹配风格、字数自适应排版
4. **命令行参数** - `--style`, `--quote`, `--author`

---

## 依赖环境

- Python 3.8+
- Pillow >= 10.0.0

---

## 🆕 v7.3 新功能（智能字体切换 + 标点修复）

### 智能字体切换系统

| 功能 | 说明 |
|------|------|
| **字符级字体选择** | 每个字符独立判断使用哪种字体 |
| **CJK 检测** | `is_cjk()` 函数检测汉字 |
| **中文标点检测** | `is_cjk_punctuation()` 函数检测标点 |
| **坏字符黑名单** | `BAD_CHARS` 集合（如 `·`, `•`） |
| **实际渲染验证** | 防止字体返回占位符方框 |

### 标点符号修复

| 问题 | 解决方案 |
|------|----------|
| 标点不可见 | 系统字体使用深色 `fill_sys=(30, 25, 20)` |
| 标点位置错误 | 中文标点路由到系统字体 |
| 毛笔字体渲染方框 | `BAD_CHARS` 黑名单 + 实际渲染验证 |

---

## 文件结构

```
daily-quote-image/
├── SKILL.md                          # 本文件（完整操作手册）
├── scripts/
│   ├── generate.py                   # 主生成脚本 v7.3
│   └── auto_generate.sh              # 自动化脚本（定时任务用）
├── assets/
│   ├── fonts/
│   │   ├── MaShanZheng-Regular.ttf   # 马善政毛笔楷书（5.6MB）
│   │   └── FZXiaoZhuanTi.ttf         # 方正小篆体（可选）
│   └── mao_quotes.json               # 毛主席语录库（25条）
└── output/
    ├── daily_quote_1.png             # 生成的图片（3张）
    ├── daily_quote_2.png
    ├── daily_quote_3.png
    ├── cron.log                      # 定时任务标准输出
    └── cron_error.log                # 定时任务错误输出
```

---

## 关键文件路径

- **脚本**：`~/.qclaw/skills/daily-quote-image/scripts/generate.py` (v7.3)
- **输出**：`~/.qclaw/skills/daily-quote-image/output/daily_quote_[1-3].png`
- **Skill 包**：`/Users/wuhao/.qclaw/workspace/daily-quote-image.skill` (16MB)
- **文档**：`~/.qclaw/skills/daily-quote-image/SKILL.md` (v7.3)
- **自动化脚本**：`~/.qclaw/skills/daily-quote-image/scripts/auto_generate.sh`
- **LaunchAgent 配置**：`~/Library/LaunchAgents/com.user.daily-quote-image.plist`

---

**最后更新**：2026-05-30 23:19 (Asia/Shanghai)
**维护者**：QClaw Agent
**版本**：v7.3
