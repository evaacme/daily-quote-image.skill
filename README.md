# 📜 Daily Quote Image Generator

一个强大的每日名言图片生成器，专为 OpenClaw Agent 设计。支持多种艺术风格，智能字体切换，自动化定时任务。

![Version](https://img.shields.io/badge/version-7.4-blue)
![Python](https://img.shields.io/badge/python-3.8+-green)
![License](https://img.shields.io/badge/license-MIT-yellow)

## ✨ 特性

- 🎨 **三种艺术风格**：红色经典、古风宣纸、古风宣纸Pro
- 📝 **智能字体切换**：字符级字体选择（毛笔/系统字体）
- 🔧 **自动标点修复**：中文标点自动使用系统字体，避免渲染问题
- 🎯 **灵活配置**：支持随机语录或手动指定
- 🖼️ **印章支持**：可自定义印章文字（默认「硅基觉醒」）
- ⏰ **定时任务**：支持 macOS LaunchAgent 自动生成
- 📦 **开箱即用**：包含完整字体和语录库

## 📸 效果预览

### 古风宣纸 Pro 风格（ancient_pro）

![古风宣纸Pro示例](assets/screenshots/example_ancient_pro.png)

*特点：宣纸纹理、暗纹祥云、水墨远山、毛主席剪影、2×2篆书印章*

## 🚀 快速开始

### 1. 安装依赖

```bash
pip3 install Pillow
```

### 2. 配置脚本

编辑 `scripts/generate.py` 的配置区域（第25-45行）：

```python
# 方式一：随机语录（推荐）
QUOTE_TEXT = "random"            # 从毛主席语录库随机选取
SOURCE_TEXT = "auto"             # 自动匹配出处
SEAL_TEXT = "硅基觉醒"         # 印章文字

# 方式二：手动指定
# QUOTE_TEXT = "海纳百川\n有容乃大"
# SOURCE_TEXT = "——林则徐"
# SEAL_TEXT = None
```

### 3. 运行脚本

```bash
cd scripts/
python3 generate.py
```

生成的图片将保存到 `output/` 目录。

## 🎨 支持的艺术风格

### 1. 红色经典（red）

![红色经典](assets/screenshots/style_red.png)

- 红色渐变背景
- 金色毛笔字体
- 金色印章
- 适合：革命主题、励志名言

### 2. 古风宣纸（ancient）

![古风宣纸](assets/screenshots/style_ancient.png)

- 宣纸纹理背景
- 暗纹祥云装饰
- 水墨远山
- 适合：古典名言、诗词

### 3. 古风宣纸 Pro（ancient_pro）⭐ 推荐

![古风宣纸Pro](assets/screenshots/style_ancient_pro.png)

- 宣纸纹理 + 淡雅光芒
- 毛主席剪影
- 2×2 篆书印章（「硅基觉醒」）
- 智能排版（长文本自动换行）
- 适合：高端定制、完整展示

## ⚙️ 配置详解

### 基本配置（第25-45行）

```python
# 风格选择："red" | "ancient" | "ancient_pro"
STYLE = "ancient_pro"

# 语录配置
QUOTE_TEXT = "random"      # "random" 或手动指定
SOURCE_TEXT = "auto"       # "auto" 或手动指定
SEAL_TEXT = "硅基觉醒"   # 印章文字（None 则自动提取）

# 随机种子（None 则每次不同）
RANDOM_SEED = None

# 输出文件名
OUTPUT_FILENAME = "daily_quote.png"
```

### 高级配置（第47-60行）

```python
# 图片尺寸
IMAGE_WIDTH = 1080
IMAGE_HEIGHT = 1920

# 字体大小（自动调整）
FONT_SIZE_CALLIGRAPHY = 82  # 毛笔字体大小
FONT_SIZE_SYSTEM = 38        # 系统字体大小

# 颜色配置（宣纸风格）
COLOR_TEXT = (30, 25, 20)           # 毛笔字体颜色（深褐色）
COLOR_TEXT_SYSTEM = (30, 25, 20)    # 系统字体颜色（深色，确保标点可见）
COLOR_SEAL = (180, 50, 50)          # 印章颜色（暗红色）
```

## 🔧 常见故障排查

### 故障1：标点符号不可见

**症状**：标点符号（`，`。、`（`）、`）`）看不到

**根因**：系统字体颜色太淡 `(90, 82, 72)`

**修复**：
1. 检查 `draw_text_smart()` 函数签名（第155行）：
   ```python
   def draw_text_smart(draw, pos, text, font_calligraphy, font_system, 
                       fill, anchor="mm", fill_sys=None, **kwargs):
   ```

2. 修改渲染逻辑（第190行）：
   ```python
   current_fill = fill_sys if (font == font_system) else fill
   ```

3. 修改调用点（第784行）：
   ```python
   draw_text_smart(..., fill_sys=(30, 25, 20))  # 使用深色
   ```

### 故障2：印章文字不正确

**症状**：印章显示的文字不是「硅基觉醒」

**根因**：`SEAL_TEXT` 配置被重置

**修复**：
```python
SEAL_TEXT = "硅基觉醒"  # 直接写成固定值，不要留逻辑覆盖
```

### 故障3：定时任务没有执行

**症状**：定时任务显示 "ok" 和 "delivered"，但没有生成图片

**根因**：LaunchAgent 配置错误或未加载

**修复**：
```bash
# 检查 LaunchAgent 状态
launchctl list | grep daily-quote

# 重新加载
launchctl unload ~/Library/LaunchAgents/com.user.daily-quote-image.plist
launchctl load ~/Library/LaunchAgents/com.user.daily-quote-image.plist

# 查看日志
tail -f ~/.qclaw/skills/daily-quote-image/output/cron.log
```

### 故障4：`·` 字符显示为方框 □

**症状**：出处文字中的 `·`（中间点，U+00B7）显示为方框

**根因**：MaShanZheng 字体对 `·` 的 glyph 是缺失占位符

**修复**：
1. 添加 `·` 到 `BAD_CHARS`（第89行）：
   ```python
   BAD_CHARS = {'·'}
   ```

2. 修改 `is_cjk_punctuation()` 函数（第120行）：
   ```python
   def is_cjk_punctuation(ch):
       """判断是否为中文标点符号"""
       if ch in BAD_CHARS:
           return True
       cp = ord(ch)
       return (0x3000 <= cp <= 0x303F or  # CJK 符号和标点
               0xFF00 <= cp <= 0xFFEF or  # 全角 ASCII
               ch == '·')                 # 覆盖中间点
   ```

### 故障5：语法错误导致脚本无法运行

**症状**：运行 `python3 generate.py` 时报 `SyntaxError`

**常见位置**：第784行附近多余的闭括号

**修复**：
```bash
# 使用 Python 检查语法
python3 -m py_compile scripts/generate.py
```

## 📂 文件结构

```
daily-quote-image/
├── README.md                          # 本文件
├── SKILL.md                           # 完整操作手册（含故障排查）
├── .gitignore                         # Git 忽略规则
├── scripts/
│   ├── generate.py                    # 主生成脚本（v7.4）
│   ├── auto_generate.sh               # 自动化脚本（定时任务用）
│   └── scheduled_task.sh             # 备用定时任务脚本
├── assets/
│   ├── fonts/
│   │   ├── MaShanZheng-Regular.ttf   # 马善政毛笔楷书（5.6MB）
│   │   └── FZXiaoZhuanTi.ttf         # 方正小篆体（300KB，可选）
│   └── mao_quotes.json               # 毛主席语录库（25条）
├── output/                            # 生成的图片（不提交到 Git）
│   ├── daily_quote_1.png
│   ├── daily_quote_2.png
│   ├── daily_quote_3.png
│   ├── cron.log                      # 定时任务标准输出
│   └── cron_error.log                # 定时任务错误输出
└── logs/                             # 日志文件（不提交到 Git）
```

## 🤖 定时任务配置

### 方案1：macOS LaunchAgent（推荐）⭐

#### 1. 创建自动化脚本

`scripts/auto_generate.sh`：
```bash
#!/bin/bash
cd /Users/wuhao/.qclaw/skills/daily-quote-image/scripts/
python3 generate.py
/openclaw/bin/openclaw message send --channel openclaw-weixin --target "o9cq80xdQJA2R-2p4gDNrBUrcEIk@im.wechat" --file output/daily_quote_1.png
/openclaw/bin/openclaw message send --channel openclaw-weixin --target "o9cq80xdQJA2R-2p4gDNrBUrcEIk@im.wechat" --file output/daily_quote_2.png
/openclaw/bin/openclaw message send --channel openclaw-weixin --target "o9cq80xdQJA2R-2p4gDNrBUrcEIk@im.wechat" --file output/daily_quote_3.png
```

#### 2. 创建 LaunchAgent 配置

`~/Library/LaunchAgents/com.user.daily-quote-image.plist`：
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
    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>12</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>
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

# 加载定时任务
launchctl load ~/Library/LaunchAgents/com.user.daily-quote-image.plist

# 验证是否加载成功
launchctl list | grep daily-quote
# 输出：-   0   com.user.daily-quote-image
```

#### 4. 测试定时任务

```bash
# 手动执行一次
bash /Users/wuhao/.qclaw/skills/daily-quote-image/scripts/auto_generate.sh

# 查看日志
tail -f /Users/wuhao/.qclaw/skills/daily-quote-image/output/cron.log
```

### 方案2：OpenClaw Cron（跨平台）

```bash
/openclaw/bin/openclaw cron add \
  --name "每日名言图片" \
  --schedule "0 12 * * *" \
  --timezone "Asia/Shanghai" \
  --message "执行每日名言图片生成任务：\n\n1. 进入目录\n2. 执行脚本 python3 generate.py\n3. 发送图片到微信" \
  --channel "openclaw-weixin"
```

**注意**：需要网关配对权限 `scopes=[cron:write, cron:execute]`

### 方案3：系统 Crontab（通用）

```bash
# 编辑 crontab
crontab -e

# 添加以下行（每天 12:00 执行）
0 12 * * * /bin/bash /Users/wuhao/.qclaw/skills/daily-quote-image/scripts/auto_generate.sh
```

## 📝 技术细节

### 智能字体切换系统

脚本使用字符级的字体选择逻辑（`draw_text_smart()` 函数）：

```python
def draw_text_smart(draw, pos, text, font_calligraphy, font_system, 
                    fill, anchor="mm", fill_sys=None, **kwargs):
    """智能绘制文本：字符级字体选择（毛笔 vs 系统）"""
    for ch in text:
        # 1. 已知坏字符（如 ·）→ 系统字体
        if ch in BAD_CHARS:
            use_calligraphy = False
        # 2. 英文/数字 → 系统字体
        elif is_english_or_digit(ch):
            use_calligraphy = False
        # 3. 中文标点 → 系统字体
        elif is_cjk_punctuation(ch):
            use_calligraphy = False
        # 4. CJK 汉字 → 优先毛笔字体（双重验证）
        elif is_cjk(ch):
            if char_supported_by_font(ch, font_calligraphy):
                use_calligraphy = True
            else:
                use_calligraphy = False
        else:
            use_calligraphy = False
        
        # 渲染字符
        font = font_calligraphy if use_calligraphy else font_system
        current_fill = fill_sys if (font == font_system) else fill
        draw.text((x, y), ch, font=font, fill=current_fill, ...)
```

### 字体说明

| 字体 | 用途 | 路径 | 大小 |
|------|------|------|------|
| **MaShanZheng-Regular** | 毛笔楷书（主要） | `assets/fonts/MaShanZheng-Regular.ttf` | 5.6 MB |
| **STHeiti-System** | 系统字体（标点/英文） | 系统内置 | - |
| **Songti SC Black** | 印章文字（模拟篆书） | 系统内置 | - |
| **FZXiaoZhuanTi** | 篆书（可选） | `assets/fonts/FZXiaoZhuanTi.ttf` | 300 KB |

### 颜色配置

| 元素 | 颜色值 | 说明 |
|------|--------|------|
| 毛笔字体 | `(30, 25, 20)` | 深褐色（近黑色） |
| 系统字体 | `(30, 25, 20)` | 深色（确保标点可见） |
| 印章 | `(180, 50, 50)` | 暗红色（印泥效果） |
| 宣纸背景 | `(245, 235, 220)` | 米白色 |

## 📚 语录库

语录库位于 `assets/mao_quotes.json`，包含 25 条毛主席经典语录：

```json
[
  {
    "quote": "领导我们事业的核心力量是中国共产党，指导我们思想的理论基础是马克思列宁主义。",
    "source": "——为中华人民共和国第一届全国人民代表大会第一次会议致开幕词（1954年9月15日）"
  },
  {
    "quote": "战略上要藐视敌人，战术上要重视敌人。",
    "source": "——《毛泽东选集》"
  },
  ...
]
```

**筛选规则**：
- 默认只选取 ≥15 字的语录
- 可手动修改 `generate.py` 第420行的阈值

## 🎯 高级用法

### 1. 批量生成多张图片

修改 `generate.py` 第850-870 行：
```python
# 批量生成 3 张图片
for i in range(1, 4):
    QUOTE_TEXT = "random"
    ...
    output_path = f"output/daily_quote_{i}.png"
    ...
```

### 2. 自定义印章布局

修改 `generate.py` 第680-750 行（印章绘制函数）：
```python
# 印章尺寸
seal_size = (80, 80)  # 修改为你想要的尺寸

# 印章文字
seal_chars = list(SEAL_TEXT)  # 自动分割成 2×2 布局
```

### 3. 添加新的艺术风格

在 `generate.py` 第500-800 行添加新函数：
```python
def style_my_custom(draw, width, height, text_lines, source, seal_text):
    """我的自定义风格"""
    # 绘制背景
    ...
    # 绘制文字
    ...
    # 绘制装饰
    ...
```

然后在第900行附近调用：
```python
if STYLE == "my_custom":
    style_my_custom(draw, width, height, text_lines, source, seal_text)
```

## 🐛 调试技巧

### 1. 启用 DEBUG 输出

在 `generate.py` 第10行添加：
```python
DEBUG = True
```

运行时会输出详细的字符渲染信息：
```
[DEBUG] text='战略上要藐视敌人' | is_cjk_punctuation=False | ch='战' | use_calligraphy=True | font=MaShanZheng
[DEBUG] text='，' | is_cjk_punctuation=True | ch='，' | use_calligraphy=False | font=STHeiti-System
```

### 2. 检查字体支持

```python
from PIL import ImageFont

font = ImageFont.truetype("assets/fonts/MaShanZheng-Regular.ttf", 82)
print(font.getbbox("·"))  # 如果返回 (0, 0, 0, 0) 或负值，说明不支持
```

### 3. 验证配置

```bash
# 检查配置区域
grep -n "QUOTE_TEXT\|SEAL_TEXT\|fill_sys" scripts/generate.py

# 检查语法
python3 -m py_compile scripts/generate.py

# 运行并查看输出
python3 scripts/generate.py 2>&1 | tee output/debug.log
```

## 📄 许可证

MIT License

## 🙏 致谢

- 字体：**Ma Shan Zheng**（马善政毛笔楷书）
- 语录：毛主席经典语录（25条）
- 灵感：OpenClaw Agent 社区

## 📧 联系方式

- 作者：Eva Acme
- GitHub：[evaacme/daily-quote-image.skill](https://github.com/evaacme/daily-quote-image.skill)
- Issue Tracker：[GitHub Issues](https://github.com/evaacme/daily-quote-image.skill/issues)

---

**⭐ 如果这个项目对你有帮助，请给它一个星标！**
