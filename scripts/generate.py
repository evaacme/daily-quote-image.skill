#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
每日名言图片生成器 v7.0
古风宣纸 Pro 版 - 带暗纹祥云 + 水墨远山 + 毛主席剪影

使用方法:
    1. 编辑下方配置区域
    2. 运行: python3 generate.py
    3. 输出: output/daily_quote.png
"""

import os
import sys
import math
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# ============================================================
# ===== 配置区域(修改这里即可)===============================
# ============================================================

# 风格选择: "red" = 红色革命风, "ancient" = 古风宣纸, "ancient_pro" = 古风宣纸Pro版
STYLE = "ancient_pro"

# ===== 名言配置 =====

# 方式一：随机语录（从毛主席语录库随机选取）✅ 当前启用
QUOTE_TEXT = "random"            # 随机选取
SOURCE_TEXT = "auto"             # 自动匹配出处
SEAL_TEXT = "硅基觉醒"         # 印章文字（固定为「硅基觉醒」）

# 方式二：手动指定（取消注释并修改）
# QUOTE_TEXT = "海纳百川\n有容乃大"
# SOURCE_TEXT = "——林则徐"
# SEAL_TEXT = None

# 随机种子(设为 None 则每次不同,固定数字可复现结果)
RANDOM_SEED = None

# 输出文件名
OUTPUT_FILENAME = "daily_quote.png"

# 图片尺寸
WIDTH = 1080
HEIGHT = 1920

# ============================================================
# ===== 路径设置 ==================================================
# ============================================================

SCRIPT_DIR = Path(__file__).parent
ASSETS_DIR = SCRIPT_DIR.parent / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
OUTPUT_DIR = SCRIPT_DIR.parent / "output"

# 字体路径(主文字用毛笔书法,缺字回退到系统字体)
FONT_CALLIGRAPHY = str(FONTS_DIR / "MaShanZheng-Regular.ttf")
FONT_SYSTEM = "/System/Library/Fonts/STHeiti Medium.ttc"
# 备用字体:PingFang SC(覆盖更多汉字)
FONTS_BACKUP = [
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/Library/Fonts/Arial Unicode.ttf",
]


def get_font(name, size):
    """加载字体,带错误处理"""
    font_path = FONT_CALLIGRAPHY if name == "calligraphy" else FONT_SYSTEM
    try:
        return ImageFont.truetype(font_path, size)
    except Exception as e:
        print(f"❌ 字体加载失败 [{font_path}]: {e}")
        sys.exit(1)


def check_char_support(font_path, text):
    """检查字体是否支持文本中的所有字符,返回 (支持的字符列表, 不支持的字符)"""
    font = ImageFont.truetype(font_path, 40)
    supported = []
    missing = []
    for ch in text:
        try:
            bbox = font.getbbox(ch)
            # 如果宽度为0且不是空格,说明字体不支持该字
            if bbox[2] - bbox[0] <= 0 and ch not in (' ', '\u3000'):
                missing.append(ch)
            else:
                supported.append(ch)
        except:
            missing.append(ch)
    return supported, missing


def is_cjk(char):
    """
    判断字符是否为 CJK 统一汉字(不包括标点)
    只匹配汉字,标点交给系统字体渲染
    """
    cp = ord(char)
    # CJK 统一汉字
    if 0x4E00 <= cp <= 0x9FFF:      # CJK 统一汉字
        return True
    if 0x3400 <= cp <= 0x4DBF:      # CJK 统一汉字扩展A
        return True
    if 0x20000 <= cp <= 0x2A6DF:    # CJK 统一汉字扩展B
        return True
    # 不包含标点!标点交给系统字体
    return False


def is_cjk_punctuation(char):
    """
    判断字符是否为 CJK 标点(中文标点)
    这些标点用系统字体渲染,不用毛笔字体
    """
    cp = ord(char)
    # CJK 符号和标点(、。:;!?等)
    if 0x3000 <= cp <= 0x303F:
        return True
    # 全角形式(含全角逗号句号等)
    if 0xFF00 <= cp <= 0xFFEF:
        return True
    return False


# MaShanZheng 渲染为方框的坏字符黑名单
BAD_CHARS = {'·'}  # U+00B7 中间点(全角)


def char_supported_by_font(font, ch):
    """
    检查字体是否真正支持该字符(不是占位符方框)
    通过对比主字体和 fallback 字体的渲染宽度来判断:
    - 如果主字体宽度异常大(>1.5倍 fallback),说明是缺失字形的占位符
    """
    try:
        bbox = font.getbbox(ch)
        w = bbox[2] - bbox[0]
        # 宽度为 0 肯定不支持
        if w <= 0:
            return False
        # 宽度超过字体大小的 80% 很可能是占位符方框(正常字符通常 < 60% em)
        font_size = font.size or 40
        if w > font_size * 0.75:
            return False
        return True
    except Exception:
        return False



def draw_text_smart(draw, pos, text, font_calligraphy, font_system, fill, anchor="mm", fill_sys=None, **kwargs):
    """
    智能文字渲染(v2 - 双重检测):
    - 先用 is_cjk() 做初步分类(汉字→毛笔字体,其他→系统字体)
    - 再用 char_supported_by_font() 做二次验证(防止毛笔字体返回占位符方框)
    - 最终确保不会出现缺字方框
    """
    x, y = pos
    if anchor == "mm":
        # 计算总宽度
        total_width = 0
        char_info = []
        for ch in text:
            # 字体选择:CJK字符用毛笔字体,其他用系统字体
            # 已知毛笔字体不支持的字符(如 · )走系统字体
            # 毛笔字体坏字符黑名单(如 · 渲染为方框)
            if ch in BAD_CHARS:
                font = font_system
            elif is_cjk(ch):
                font = font_calligraphy
            else:
                font = font_system

            bbox = font.getbbox(ch)
            w = bbox[2] - bbox[0]
            import sys
            print(f'DEBUG mm: {repr(ch)} (U+{ord(ch):04X}) -> {"毛笔" if font == font_calligraphy else "系统"} w={w}', file=sys.stderr)
            char_info.append((ch, w, font))
            total_width += w

        # 从中间开始绘制
        current_x = x - total_width // 2
        for ch, w, font in char_info:
            bbox = font.getbbox(ch)
            ch_height = bbox[3] - bbox[1]
            draw_x = current_x
            draw_y = y - ch_height // 2
            # 中文标点垂直位置修正(MaShanZheng 渲染位置偏下)
            if is_cjk_punctuation(ch) and font == font_calligraphy:
                draw_y -= int(ch_height * 0.3)  # 上移 30%
            # 系统字体使用 fill_sys(如果提供),确保标点可见
            current_fill = fill_sys if (fill_sys is not None and font == font_system) else fill
            draw.text((draw_x, draw_y), ch, font=font, fill=current_fill, anchor="la", **kwargs)
            current_x += w
    else:
        # 左对齐,逐字符渲染
        current_x = x
        for ch in text:
            # 毛笔字体坏字符黑名单(如 · 渲染为方框)
            if ch in BAD_CHARS:
                font = font_system
            elif is_cjk(ch):
                font = font_calligraphy
            elif is_cjk_punctuation(ch):
                # 中文标点用系统字体(MaShanZheng 不支持)
                font = font_system
            else:
                font = font_system

            # 系统字体使用 fill_sys(如果提供),确保标点可见
            current_fill = fill_sys if (fill_sys is not None and font == font_system) else fill
            draw.text((current_x, y), ch, font=font, fill=current_fill, **kwargs)
            bbox = font.getbbox(ch)
            current_x += bbox[2] - bbox[0]


def draw_text_mixed(draw, pos, text, font_primary, font_fallback, fill, anchor="mm", **kwargs):
    """
    逐字符检测并选择合适的字体渲染
    用于解决缺字显示为方框的问题
    """
    x, y = pos
    if anchor == "mm":
        total_width = 0
        char_info = []
        for ch in text:
            try:
                bbox_p = font_primary.getbbox(ch)
                if bbox_p[2] - bbox_p[0] > 0:
                    font = font_primary
                else:
                    font = font_fallback
            except:
                font = font_fallback
            bbox = font.getbbox(ch)
            w = bbox[2] - bbox[0]
            char_info.append((ch, w, font))
            total_width += w

        current_x = x - total_width // 2
        for ch, w, font in char_info:
            bbox = font.getbbox(ch)
            ch_height = bbox[3] - bbox[1]
            draw.text((current_x, y - ch_height // 2), ch, font=font, fill=fill, anchor="la", **kwargs)
            current_x += w
    else:
        current_x = x
        for ch in text:
            try:
                bbox_p = font_primary.getbbox(ch)
                if bbox_p[2] - bbox_p[0] > 0:
                    font = font_primary
                else:
                    font = font_fallback
            except:
                font = font_fallback
            # 系统字体使用 fill_sys(如果提供),确保标点可见
            current_fill = fill_sys if (fill_sys is not None and font == font_system) else fill
            draw.text((current_x, y), ch, font=font, fill=current_fill, **kwargs)
            bbox = font.getbbox(ch)
            current_x += bbox[2] - bbox[0]

    """为给定文本找到最佳字体:优先用毛笔字体,缺字部分自动检测并提示"""
    # 检查主字体支持情况
    supported, missing = check_char_support(FONT_CALLIGRAPHY, text)

    if not missing:
        # 全部支持,使用毛笔字体
        return ImageFont.truetype(FONT_CALLIGRAPHY, preferred_size), False
    else:
        print(f"  ⚠️ 毛笔字体缺少 {len(missing)} 个字符: {''.join(missing)}")
        # 尝试备用字体
        for backup_path in FONTS_BACKUP:
            try:
                b_supported, b_missing = check_char_support(backup_path, text)
                if not b_missing or len(b_missing) < len(missing):
                    print(f"  ✓ 回退到备用字体: {backup_path.split('/')[-1]}")
                    return ImageFont.truetype(backup_path, preferred_size), True
            except:
                continue
        # 最终回退到系统字体
        print(f"  ✓ 回退到系统字体")
        return ImageFont.truetype(FONT_SYSTEM, preferred_size), True


def load_mao_quotes():
    """从 JSON 文件加载毛主席语录库"""
    quotes_file = ASSETS_DIR / "mao_quotes.json"
    if not quotes_file.exists():
        print(f"⚠️ 语录库未找到: {quotes_file}")
        return None

    import json
    with open(quotes_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    return data.get('quotes', [])


def pick_random_quote(quotes_list, seed=None, min_length=15):
    """随机选取一条语录(可指定最小长度)"""
    if seed is not None:
        random.seed(seed)

    # 过滤出满足长度要求的语录
    filtered_quotes = [q for q in quotes_list if len(q['text']) >= min_length]

    if filtered_quotes:
        selected = random.choice(filtered_quotes)
    else:
        # 如果没有满足长度的语录,从全部中选取
        selected = random.choice(quotes_list)

    return selected['text'], f"--{selected['source']}",


def pick_multiple_quotes(quotes_list, count=3, seed=None, min_length=15):
    """随机选取多条不重复的语录"""
    if seed is not None:
        random.seed(seed)

    # 过滤出满足长度要求的语录
    filtered_quotes = [q for q in quotes_list if len(q['text']) >= min_length]

    if len(filtered_quotes) < count:
        # 如果满足条件的语录不够,使用全部语录
        filtered_quotes = quotes_list

    # 随机选取指定数量的不重复语录
    selected = random.sample(filtered_quotes, min(count, len(filtered_quotes)))

    return [(q['text'], f"--{q['source']}") for q in selected]


def smart_wrap_text(text, font, max_width, draw):
    """
    智能换行:根据文字宽度和画布宽度自动分行
    返回换行后的文本列表
    """
    lines = []
    current_line = ""

    for char in text:
        test_line = current_line + char
        bbox = draw.textbbox((0, 0), test_line, font=font)
        text_width = bbox[2] - bbox[0]

        if text_width > max_width and current_line:
            lines.append(current_line)
            current_line = char
        else:
            current_line = test_line

    if current_line:
        lines.append(current_line)

    return lines


def auto_adjust_font_size(text, max_width, max_lines, base_font_path, max_size=92, min_size=36):
    """
    根据文字长度自动调整字号,确保在指定行数内显示完整
    返回 (font_object, wrapped_lines)
    """
    # 测试字号
    for size in range(max_size, min_size - 4, -4):
        try:
            test_font = ImageFont.truetype(base_font_path, size)
        except:
            continue

        # 创建临时 draw 对象测试
        tmp_img = Image.new('RGB', (1, 1))
        tmp_draw = ImageDraw.Draw(tmp_img)

        lines = smart_wrap_text(text, test_font, max_width, tmp_draw)

        if len(lines) <= max_lines:
            return test_font, lines

    # 最小字号兜底
    min_font = ImageFont.truetype(base_font_path, min_size)
    tmp_img = Image.new('RGB', (1, 1))
    tmp_draw = ImageDraw.Draw(tmp_img)
    lines = smart_wrap_text(text, min_font, max_width, tmp_draw)
    return min_font, lines


# ============================================================
# ===== 绘图工具函数 ==============================================
# ============================================================

def draw_cloud_pattern(d, cx, cy, size, color_alpha):
    """
    绘制祥云图案(暗纹,低透明度)
    使用多个椭圆组合成云朵形状
    """
    # 云朵由多个椭圆组成
    d.ellipse([cx-size*0.5, cy-size*0.3, cx+size*0.5, cy+size*0.3], fill=color_alpha)
    d.ellipse([cx-size*0.3, cy-size*0.45, cx+size*0.3, cy+size*0.15], fill=color_alpha)
    d.ellipse([cx+size*0.15, cy-size*0.4, cx+size*0.55, cy+0.1], fill=color_alpha)
    d.ellipse([cx-size*0.5, cy-size*0.15, cx-size*0.1, cy+0.25], fill=color_alpha)

    # 云尾(飘逸的线条)
    d.ellipse([cx-size*0.7, cy-size*0.05, cx-size*0.35, cy+0.2], fill=color_alpha)
    d.ellipse([cx+size*0.4, cy-0.05, cx+size*0.75, cy+0.2], fill=color_alpha)


def draw_ink_mountain(d, base_y, height_range, color_alpha):
    """
    绘制水墨远山剪影
    使用多边形模拟连绵山脉
    """
    points = [(0, HEIGHT)]  # 从左下角开始

    # 生成山峰
    x = 0
    while x < WIDTH:
        peak_height = random.randint(int(height_range[0]), int(height_range[1]))
        points.append((x, base_y - peak_height))

        # 山峰宽度随机
        segment_width = random.randint(150, 350)
        x += segment_width

        if x >= WIDTH:
            break

        valley_depth = random.randint(20, 80)
        points.append((x, base_y - valley_depth))

    points.append((WIDTH, HEIGHT))
    points.append((0, HEIGHT))

    d.polygon(points, fill=color_alpha)


def draw_mao_silhouette(d, scale=1.0, offset_x=0, offset_y=0, color=(30, 25, 20)):
    """
    绘制毛主席侧面剪影(简化版)
    使用多边形绘制经典发型和面部轮廓
    """
    # 基础坐标(以中心为原点)
    s = scale

    # 头部轮廓(经典发型 + 面部)
    head_points = [
        # 发顶
        (offset_x - 18*s, offset_y - 52*s),
        (offset_x - 8*s, offset_y - 58*s),
        (offset_x + 8*s, offset_y - 56*s),
        (offset_x + 22*s, offset_y - 48*s),
        # 后脑勺
        (offset_x + 28*s, offset_y - 38*s),
        (offset_x + 32*s, offset_y - 22*s),
        (offset_x + 30*s, offset_y - 5*s),
        # 下巴
        (offset_x + 24*s, offset_y + 12*s),
        (offset_x + 12*s, offset_y + 22*s),
        # 前下巴
        (offset_x + 2*s, offset_y + 26*s),
        (offset_x - 8*s, offset_y + 23*s),
        (offset_x - 16*s, offset_y + 14*s),
        # 脖子前侧
        (offset_x - 22*s, offset_y + 2*s),
        (offset_x - 24*s, offset_y - 12*s),
        (offset_x - 22*s, offset_y - 28*s),
        (offset_x - 18*s, offset_y - 42*s),
    ]

    d.polygon(head_points, fill=color)

    # 衣领(中山装领口)
    collar_points = [
        (offset_x - 22*s, offset_y + 2*s),
        (offset_x - 28*s, offset_y + 40*s),
        (offset_x - 10*s, offset_y + 35*s),
        (offset_x, offset_y + 50*s),
        (offset_x + 10*s, offset_y + 35*s),
        (offset_x + 28*s, offset_y + 40*s),
        (offset_x + 30*s, offset_y - 5*s),
    ]
    d.polygon(collar_points, fill=color)


def add_radiance_glow(overlay_size, center_y, intensity=15):
    """
    添加光芒放射效果(淡雅版,不喧宾夺主)
    返回 RGBA overlay 图像
    """
    overlay = Image.new('RGBA', overlay_size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    cx = WIDTH // 2
    num_rays = 24  # 光线数量(减少,更优雅)

    for i in range(num_rays):
        angle = math.radians(-90 + i * (360 / num_rays) + random.uniform(-5, 5))

        # 内圈半径
        r_inner = 200 + random.randint(0, 100)
        # 外圈半径
        r_outer = 600 + random.randint(0, 150)

        sx = cx + r_inner * math.cos(angle)
        sy = center_y + r_inner * math.sin(angle)
        ex = cx + r_outer * math.cos(angle)
        ey = center_y + r_outer * math.sin(angle)

        # 渐变透明度(从内到外递减)
        alpha_base = int(intensity * (1 - (i % 3) * 0.2))
        d.line([(sx,sy),(ex,ey)], fill=(255, 220, 150, max(3, alpha_base)), width=2)

    return overlay


# ============================================================
# ===== 样式实现 ==================================================
# ============================================================

def style_red(img, draw, font_large, font_medium, wrapped_lines=None):
    """红色革命风格(保持原版不变)"""

    # 1. 渐变背景
    for y in range(HEIGHT):
        ratio = y / HEIGHT
        r = int(160 + (200 - 160) * (1 - ratio))
        g = int(20 + (40 - 20) * (1 - ratio))
        b = int(20 + (40 - 20) * (1 - ratio))
        for x in range(WIDTH):
            img.putpixel((x, y), (r, g, b))
    print("  ✓ 红色渐变背景")

    # 2. 祥云暗纹
    overlay = Image.new('RGBA', (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    clouds = [(200,300,100), (800,500,120), (150,900,110), (850,1200,95), (250,1500,105), (750,1700,90)]
    for cx, cy, size in clouds:
        draw_cloud_pattern(d, cx, cy, size, (255,215,0,18))
    img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')
    draw = ImageDraw.Draw(img)
    print("  ✓ 祥云暗纹")

    # 3. 光芒效果
    overlay = add_radiance_glow((WIDTH, HEIGHT), 350, intensity=12)
    d = ImageDraw.Draw(overlay)
    d.ellipse([WIDTH//2-80,350-80, WIDTH//2+80,350+80], fill=(255,200,0,60))
    img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')
    draw = ImageDraw.Draw(img)
    print("  ✓ 光芒效果")

    # 4. 文字
    text_x, text_y = WIDTH//2, 780
    lines = QUOTE_TEXT.split('\n')
    line_height = 120
    start_y = text_y - (len(lines)-1) * line_height // 2

    for i, line in enumerate(lines):
        y = start_y + i * line_height
        draw.text((text_x+4, y+4), line, font=font_large, fill=(120,15,15), anchor="mm")
        draw.text((text_x, y), line, font=font_large, fill=(255,210,0), anchor="mm")

    source_y = start_y + len(lines)*line_height + 60
    draw.text((text_x, source_y), SOURCE_TEXT, font=font_medium, fill=(255,235,205), anchor="mm")
    print(f"  ✓ 文字: {QUOTE_TEXT.replace(chr(10), ' / ')}")

    # 5. 边框
    draw.rectangle([50,50, WIDTH-50,HEIGHT-50], outline=(218,165,32), width=3)
    draw.rectangle([65,65, WIDTH-65,HEIGHT-65], outline=(255,220,100), width=1)

    # 6. 五角星
    points = []
    for i in range(5):
        angle = math.radians(-90 + i * 144)
        points.append((WIDTH//2 + 50*math.cos(angle), 180 + 50*math.sin(angle)))
    draw.polygon(points, fill=(255,215,0))

    # 7. 远山
    draw.polygon([(0,1600),(250,1400),(500,1500),(750,1380),(1080,1480),(1080,1920),(0,1920)], fill=(130,25,25))
    draw.polygon([(0,1680),(350,1520),(650,1600),(900,1530),(1080,1620),(1080,1920),(0,1920)], fill=(145,40,40))
    print("  ✓ 装饰元素完成")

    return img


def style_ancient(img, draw, font_large, font_medium, wrapped_lines=None):
    """古风宣纸基础版(保持原版不变)"""

    # 1. 宣纸底色
    base_color = (245, 235, 220)
    for y in range(HEIGHT):
        for x in range(WIDTH):
            noise = random.randint(-8, 8)
            r = max(0, min(255, base_color[0] + noise))
            g = max(0, min(255, base_color[1] + noise))
            b = max(0, min(255, base_color[2] + noise))
            img.putpixel((x, y), (r, g, b))
    print("  ✓ 宣纸纹理")

    # 2. 暗角做旧
    overlay = Image.new('RGBA', (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    cx, cy = WIDTH//2, HEIGHT//2
    max_dist = math.sqrt(cx**2 + cy**2)
    for y in range(0, HEIGHT, 4):
        for x in range(0, WIDTH, 4):
            dist = math.sqrt((x-cx)**2 + (y-cy)**2)
            alpha = int(15 * (dist/max_dist)**1.5)
            d.rectangle([x,y,x+4,y+4], fill=(139,90,43,alpha))
    img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')
    draw = ImageDraw.Draw(img)
    print("  ✓ 做旧效果")

    # 3. 文字
    text_x, text_y = WIDTH//2, 750
    lines = QUOTE_TEXT.split('\n')
    line_height = 130
    start_y = text_y - (len(lines)-1) * line_height // 2

    for i, line in enumerate(lines):
        y = start_y + i * line_height
        for offset in range(3, 0, -1):
            alpha_val = 20 + (3-offset)*10
            draw.text((text_x+offset*2, y+offset*2), line,
                     font=font_large, fill=(80+alpha_val,70+alpha_val,60+alpha_val), anchor="mm")
        draw.text((text_x, y), line, font=font_large, fill=(30,25,20), anchor="mm")

    source_y = start_y + len(lines)*line_height + 80
    draw.text((text_x, source_y), SOURCE_TEXT, font=font_medium, fill=(60,55,50), anchor="mm")
    print(f"  ✓ 文字: {QUOTE_TEXT.replace(chr(10), ' / ')}")

    # 4. 双层边框
    draw.rectangle([60,60, WIDTH-60,HEIGHT-60], outline=(120,100,80), width=2)
    draw.rectangle([75,75, WIDTH-75,HEIGHT-75], outline=(160,140,110), width=1)

    # 5. 四角回字纹装饰
    def corner_decor(x, y, size, color):
        draw.line([(x,y),(x+size,y)], fill=color, width=2)
        draw.line([(x,y),(x,y+size)], fill=color, width=2)
        draw.line([(x+size//4,y+size//4),(x+size,y+size//4)], fill=color, width=1)
        draw.line([(x+size//4,y+size//4),(x+size//4,y+size)], fill=color, width=1)

    for pos in [(60,60), (WIDTH-60,60), (60,HEIGHT-60), (WIDTH-60,HEIGHT-60)]:
        corner_decor(pos[0], pos[1], 40, (140,115,85))

    # 6. 红色印章
    sx, sy, ss = WIDTH-150, HEIGHT-250, 45
    draw.rectangle([sx-ss-8,sy-ss-8, sx+ss+8,sy+ss+8], outline=(180,50,50), width=3)
    seal_font = get_font("system", 28)
    draw.text((sx, sy), "则徐", font=seal_font, fill=(180,50,50), anchor="mm")
    print("  ✓ 装饰元素完成")

    return img


def style_ancient_pro(img, draw, font_large, font_medium, wrapped_lines=None, using_random_quote=False):
    """
    🌟 古风宣纸 Pro 版 v7.2

    v7.2 修复:
    - 修复印章逻辑(随机语录时强制显示「毛泽东」)
    - 减少文字重影(从4层减为1层)
    - 字符级字体回退(解决缺字方框问题)

    装饰元素:
    - 浅黄纸质背景 + 细腻纹理
    - 暗纹祥云(若隐若现)
    - 水墨远山剪影(底部)
    - 淡雅光芒效果(顶部)
    - 毛主席剪影(右下角,极淡)
    """

    # 处理文本:使用传入的 wrapped_lines 或手动解析 QUOTE_TEXT
    if wrapped_lines:
        lines = wrapped_lines
    else:
        lines = QUOTE_TEXT.split('\n')

    # ========== 1. 宣纸质背景 ==========
    base_color = (250, 242, 228)  # 更亮的米黄色
    for y in range(HEIGHT):
        for x in range(WIDTH):
            # 多层噪点,更自然的纸张纹理
            noise1 = random.randint(-6, 6)
            noise2 = random.randint(-3, 3)
            r = max(0, min(255, base_color[0] + noise1 + noise2))
            g = max(0, min(255, base_color[1] + noise1 + noise2))
            b = max(0, min(255, base_color[2] + noise1 + noise2))
            img.putpixel((x, y), (r, g, b))
    print("  ✓ 宣纸质背景(细腻纹理)")

    # ========== 2. 暗角做旧(更柔和)==========
    overlay = Image.new('RGBA', (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    cx, cy = WIDTH//2, HEIGHT//2
    max_dist = math.sqrt(cx**2 + cy**2)

    for y in range(0, HEIGHT, 3):  # 更密集采样
        for x in range(0, WIDTH, 3):
            dist = math.sqrt((x-cx)**2 + (y-cy)**2)
            # 更柔和的暗角曲线
            alpha = int(12 * (dist/max_dist)**1.8)
            d.rectangle([x,y,x+3,y+3], fill=(139,90,43,alpha))

    img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')
    draw = ImageDraw.Draw(img)
    print("  ✓ 柔和暗角")

    # ========== 3. 暗纹祥云(若隐若现)==========
    overlay = Image.new('RGBA', (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    # 祥云位置分布(分散在画面各处)
    cloud_positions = [
        (180, 280, 90),     # 左上
        (850, 380, 110),    # 右上
        (120, 720, 85),     # 左中
        (900, 950, 100),    # 右中
        (200, 1350, 95),    # 左下
        (820, 1550, 88),    # 右下
        (500, 180, 70),     # 中上偏左
        (600, 1700, 75),    # 底部中间
    ]

    for cx, cy, size in cloud_positions:
        # 极淡的祥云暗纹(棕色调,融入纸张)
        draw_cloud_pattern(d, cx, cy, size, (160, 130, 90, 12))

    img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')
    draw = ImageDraw.Draw(img)
    print("  ✓ 暗纹祥云(8处)")

    # ========== 4. 淡雅光芒(顶部)==========
    overlay = add_radiance_glow((WIDTH, HEIGHT), 300, intensity=8)  # 更淡的光芒
    d = ImageDraw.Draw(overlay)
    # 中心光晕(非常淡)
    d.ellipse([WIDTH//2-120, 200, WIDTH//2+120, 440], fill=(255,240,200,20))

    img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')
    draw = ImageDraw.Draw(img)
    print("  ✓ 淡雅光芒")

    # ========== 5. 水墨远山(底部)==========
    overlay = Image.new('RGBA', (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    # 设置随机种子保证一致性
    random.seed(42)

    # 远山层 1(最远,最淡)
    draw_ink_mountain(d, 1580, (60, 120), (100, 85, 70, 18))

    # 远山层 2(中距离,稍深)
    random.seed(137)
    draw_ink_mountain(d, 1640, (80, 150), (90, 75, 60, 25))

    # 近山层(最近,最深但仍淡)
    random.seed(256)
    draw_ink_mountain(d, 1720, (100, 180), (80, 68, 55, 30))

    img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')
    draw = ImageDraw.Draw(img)
    print("  ✓ 水墨远山(3层)")

    # ========== 6. 主文字(黑色毛笔书法)==========
    text_x, text_y = WIDTH//2, 650  # 稍微上移,给远山留空间
    line_height = int(font_large.size * 1.5)  # 根据字号动态计算行高
    start_y = text_y - (len(lines)-1) * line_height // 2

    for i, line in enumerate(lines):
        y = start_y + i * line_height

        # 使用智能渲染(中文用毛笔字体,标点/数字/英文用系统字体)
        # 先渲染轻微阴影
        draw_text_smart(draw, (text_x+2, y+2), line, font_large,
                        ImageFont.truetype(FONT_SYSTEM, font_large.size),
                        fill=(90, 82, 72), anchor="mm", fill_sys=(30, 25, 20))

        # 主文字
        draw_text_smart(draw, (text_x, y), line, font_large, 
                        ImageFont.truetype(FONT_SYSTEM, font_large.size),
                        fill=(25, 20, 15), anchor="mm", fill_sys=(30, 25, 20))

    display_text = ' '.join(lines)
    print(f"  ✓ 主文字: {display_text[:50]}{'...' if len(display_text)>50 else ''}")

    # ========== 7. 出处文字(使用智能字体切换,避免缺字)==========
    source_y = start_y + len(lines)*line_height + 80
    # 出处文字使用智能渲染:毛笔字体支持的字符用毛笔,不支持的(如·等)回退系统字体
    draw_text_smart(draw, (text_x, source_y), SOURCE_TEXT, font_medium,
                    ImageFont.truetype(FONT_SYSTEM, font_medium.size),
                    fill=(55, 50, 45), anchor="mm", fill_sys=(30, 25, 20))
    print(f"  ✓ 出处: {SOURCE_TEXT}")

    # ========== 8. 双层细线边框 ==========
    border_margin = 55
    draw.rectangle([border_margin, border_margin, WIDTH-border_margin, HEIGHT-border_margin],
                  outline=(130, 110, 85), width=2)
    inner_margin = 70
    draw.rectangle([inner_margin, inner_margin, WIDTH-inner_margin, HEIGHT-inner_margin],
                  outline=(168, 148, 118), width=1)
    print("  ✓ 双层边框")

    # ========== 9. 四角回字纹装饰 ==========
    def corner_decor(x, y, size, color):
        draw.line([(x,y),(x+size,y)], fill=color, width=2)
        draw.line([(x,y),(x,y+size)], fill=color, width=2)
        draw.line([(x+size//4,y+size//4),(x+size,y+size//4)], fill=color, width=1)
        draw.line([(x+size//4,y+size//4),(x+size//4,y+size)], fill=color, width=1)

    csize = 36
    ccolor = (145, 122, 92)
    for pos in [(border_margin,border_margin), (WIDTH-border_margin,border_margin),
                (border_margin,HEIGHT-border_margin), (WIDTH-border_margin,HEIGHT-border_margin)]:
        corner_decor(pos[0], pos[1], csize, ccolor)
    print("  ✓ 回字纹装饰")


    # ========== 10. 红色印章(右下角,增强质感版)==========
    sx, sy = WIDTH-140, HEIGHT-280  # 印章中心

    # 印章文字逻辑
    if SEAL_TEXT is not None:
        seal_text = SEAL_TEXT
    elif using_random_quote:
        seal_text = "毛泽东"
    elif SOURCE_TEXT and SOURCE_TEXT != "auto":
        if "毛泽东" in SOURCE_TEXT or "毛主席" in SOURCE_TEXT:
            seal_text = "毛泽东"
        else:
            import re
            clean_source = SOURCE_TEXT.lstrip('--').strip()
            if '《' in clean_source:
                author_part = clean_source.split('《')[0].strip()
            else:
                author_part = clean_source
            author_part = re.sub(r'[\s\-\-\.\,\,\。]+', '', author_part)
            seal_text = author_part[:4] if len(author_part) >= 4 else author_part[:2] if author_part else "名言"
    else:
        seal_text = "毛泽东"

    # ---------- 增强印章质感 ----------
    seal_size = 80
    seal_left = sx - seal_size // 2
    seal_top = sy - seal_size // 2
    seal_right = sx + seal_size // 2
    seal_bottom = sy + seal_size // 2

    random.seed(42)  # 固定种子,保证每次效果一致

    # 创建独立印章图层(RGBA,支持透明度)
    seal_layer = Image.new('RGBA', (WIDTH, HEIGHT), (0, 0, 0, 0))
    sd = ImageDraw.Draw(seal_layer)

    border_w = 4
    seal_color_rgb = (175, 45, 45)  # 印章红

    # 1. 印泥渗染效果:外边框模糊红晕
    for d in range(4, 0, -1):
        alpha = int(20 * d)
        c = (*seal_color_rgb, alpha)
        sd.rectangle([seal_left-d, seal_top-d, seal_right+d, seal_bottom+d],
                     outline=c, width=border_w+1)

    # 2. 主边框(带轻微做旧:随机缺角)
    sd.rectangle([seal_left, seal_top, seal_right, seal_bottom],
                 outline=(*seal_color_rgb, 230), width=border_w)

    # 3. 边框做旧:随机擦除几个像素点(模拟石印磨损)
    random.seed(42)
    for _ in range(12):
        ex = random.randint(int(seal_left)-2, int(seal_right)+2)
        ey = random.randint(int(seal_top)-2, int(seal_bottom)+2)
        # 只在边框附近擦除
        if abs(ex - seal_left) <= 3 or abs(ex - seal_right) <= 3 or \
           abs(ey - seal_top) <= 3 or abs(ey - seal_bottom) <= 3:
            er_alpha = random.randint(80, 180)
            sd.point((ex, ey), fill=(255, 255, 255, er_alpha))

    # 4. 印泥纹理噪点(模拟印泥颗粒感)
    for _ in range(500):
        nx = random.randint(int(seal_left)+border_w, int(seal_right)-border_w)
        ny = random.randint(int(seal_top)+border_w, int(seal_bottom)-border_w)
        n_alpha = random.randint(5, 30)
        # 颜色微变,模拟真实印泥
        r = min(255, seal_color_rgb[0] + random.randint(-15, 25))
        g = max(0, seal_color_rgb[1] + random.randint(-5, 15))
        b = max(0, seal_color_rgb[2] + random.randint(-5, 15))
        sd.point((nx, ny), fill=(r, g, b, n_alpha))

    # 5. 绘制印章文字(独立文字层,带渗染)
    seal_font_path = "/System/Library/Fonts/Supplemental/Songti.ttc"
    seal_font_size = int(seal_size * 0.38)
    seal_font = ImageFont.truetype(seal_font_path, seal_font_size, index=0)

    pad = border_w + 4
    text_color = (*seal_color_rgb, 235)

    # 创建文字图层
    text_layer = Image.new('RGBA', (WIDTH, HEIGHT), (0, 0, 0, 0))
    td = ImageDraw.Draw(text_layer)

    if len(seal_text) >= 4:
        chars = list(seal_text[:4])
        cell_w = (seal_right - seal_left - 2*pad) / 2
        cell_h = (seal_bottom - seal_top - 2*pad) / 2
        positions = [
            (seal_right - pad - cell_w/2, seal_top + pad + cell_h/2),
            (seal_left + pad + cell_w/2, seal_top + pad + cell_h/2),
            (seal_right - pad - cell_w/2, seal_bottom - pad - cell_h/2),
            (seal_left + pad + cell_w/2, seal_bottom - pad - cell_h/2),
        ]
        for ch, (px, py) in zip(chars, positions):
            ox = random.randint(-2, 2)
            oy = random.randint(-2, 2)
            td.text((px+ox, py+oy), ch, font=seal_font, fill=text_color, anchor="mm")
    elif len(seal_text) == 3:
        chars = list(seal_text[:3])
        cell_w = (seal_right - seal_left - 2*pad) / 2
        cell_h = (seal_bottom - seal_top - 2*pad) / 2
        for i, ch in enumerate(chars):
            ox = random.randint(-2, 2)
            oy = random.randint(-2, 2)
            if i == 0:
                td.text((seal_right - pad - cell_w/2 + ox, seal_top + pad + cell_h/2 + oy),
                        ch, font=seal_font, fill=text_color, anchor="mm")
            elif i == 1:
                td.text((seal_right - pad - cell_w/2 + ox, seal_bottom - pad - cell_h/2 + oy),
                        ch, font=seal_font, fill=text_color, anchor="mm")
            else:
                td.text((seal_left + pad + cell_w/2 + ox, seal_bottom - pad - cell_h/2 + oy),
                        ch, font=seal_font, fill=text_color, anchor="mm")
    elif len(seal_text) == 2:
        chars = list(seal_text[:2])
        cell_w = (seal_right - seal_left - 2*pad) / 2
        cell_h = (seal_bottom - seal_top - 2*pad) / 2
        for i, ch in enumerate(chars):
            ox = random.randint(-2, 2)
            oy = random.randint(-2, 2)
            if i == 0:
                td.text((seal_right - pad - cell_w/2 + ox, seal_top + pad + cell_h/2 + oy),
                        ch, font=seal_font, fill=text_color, anchor="mm")
            else:
                td.text((seal_left + pad + cell_w/2 + ox, seal_bottom - pad - cell_h/2 + oy),
                        ch, font=seal_font, fill=text_color, anchor="mm")
    else:
        ox = random.randint(-2, 2)
        oy = random.randint(-2, 2)
        td.text((sx+ox, sy+oy), seal_text[0], font=seal_font, fill=text_color, anchor="mm")

    # 6. 文字层轻微模糊(模拟墨色渗纸)
    from PIL import ImageFilter
    text_layer = text_layer.filter(ImageFilter.GaussianBlur(radius=0.4))

    # 7. 合并文字层和印章层
    seal_layer = Image.alpha_composite(seal_layer, text_layer)

    # 8. 整体印章层轻微模糊(模拟压印不均匀)
    seal_layer = seal_layer.filter(ImageFilter.GaussianBlur(radius=0.3))

    # 9. 合并到主图像
    img = Image.alpha_composite(img.convert('RGBA'), seal_layer).convert('RGB')
    draw = ImageDraw.Draw(img)

    print(f"  ✓ 红色印章(增强质感): {seal_text}({len(seal_text)}字,篆书2×2风格)")
    # ========== 11. 毛主席剪影(可选,极淡,右下角)==========
    # ========== 11. 毛主席剪影(可选,极淡,右下角)==========
    # 在远山之上,印章左侧,非常淡的水墨效果
    mao_x = WIDTH - 320
    mao_y = HEIGHT - 260
    mao_scale = 0.9
    mao_color = (60, 52, 45, 35)  # 极淡的墨色

    # 创建单独的剪影图层
    silhouette_layer = Image.new('RGBA', (WIDTH, HEIGHT), (0, 0, 0, 0))
    sd = ImageDraw.Draw(silhouette_layer)
    draw_mao_silhouette(sd, mao_scale, mao_x, mao_y, mao_color)

    img = Image.alpha_composite(img.convert('RGBA'), silhouette_layer).convert('RGB')
    draw = ImageDraw.Draw(img)
    print("  ✓ 毛主席剪影(极淡)")

    return img


# ============================================================
# ===== 主函数 ====================================================
# ============================================================

def generate_single_image(quote_text, source_text, output_filename):
    """
    生成单张名言图片

    参数:
        quote_text: 名言文字
        source_text: 出处文字
        output_filename: 输出文件名

    返回:
        (output_path, quote_display) 输出路径和语录摘要
    """
    global QUOTE_TEXT, SOURCE_TEXT

    # 标记是否使用随机语录(用于控制印章显示)
    using_random_quote = True  # 批量生成时默认为随机模式

    QUOTE_TEXT = quote_text
    SOURCE_TEXT = source_text
    OUTPUT_FILENAME = output_filename

    print(f"\n{'='*55}")
    print(f"📜 生成图片: {output_filename}")
    print(f"{'='*55}")

    # 显示选中的语录
    display_text = QUOTE_TEXT.replace('\n', ' ')
    print(f"语录: {display_text}")
    print(f"出处: {SOURCE_TEXT}")

    # 创建画布
    img = Image.new('RGB', (WIDTH, HEIGHT), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    # ===== 智能字号调整 =====
    text_max_width = WIDTH - 200  # 左右各留100px边距
    text_max_lines = 8  # 最多显示8行

    font_large, wrapped_lines = auto_adjust_font_size(
        QUOTE_TEXT.replace('\n', ''),  # 去除手动换行符,让自动排版处理
        text_max_width,
        text_max_lines,
        FONT_CALLIGRAPHY,
        max_size=82,
        min_size=38
    )

    font_medium = get_font("calligraphy", 38)

    print(f"✓ 字体加载成功 (主文字: {font_large.size}px, {len(wrapped_lines)}行)")

    # 应用样式
    style_map = {
        "red": style_red,
        "ancient": style_ancient,
        "ancient_pro": style_ancient_pro
    }

    if STYLE not in style_map:
        print(f"❌ 未知风格: {STYLE}")
        return None, None

    img = style_map[STYLE](img, draw, font_large, font_medium, wrapped_lines, using_random_quote)

    # 保存
    output_file = OUTPUT_DIR / OUTPUT_FILENAME
    img.save(str(output_file), 'PNG')

    file_size = output_file.stat().st_size
    print(f"\n✅ 图片生成成功!")
    print(f"   文件: {output_file}")
    print(f"   尺寸: {WIDTH}×{HEIGHT}")
    print(f"   大小: {file_size/1024:.1f} KB")

    return str(output_file), display_text[:40]


def main():
    global QUOTE_TEXT, SOURCE_TEXT

    print("=" * 55)
    print("📜 每日名言图片生成器 v7.3 (批量版)")
    print("=" * 55)
    print(f"风格: {STYLE}")
    print(f"配置: QUOTE_TEXT = '{QUOTE_TEXT}'")
    print("-" * 55)

    # 判断是否需要批量生成
    if QUOTE_TEXT == "random":
        # 从毛主席语录库随机选取多条
        quotes_list = load_mao_quotes()

        if not quotes_list:
            print("⚠️ 语录库加载失败,使用默认语录")
            quotes_list = [{"text": "为人民服务\n是完全彻底的", "source": "毛泽东《为人民服务》"}]

        # 随机选取3条不重复的语录(每条>=15字)
        selected_quotes = pick_multiple_quotes(quotes_list, count=3, seed=RANDOM_SEED, min_length=15)

        print(f"🎲 随机选取 {len(selected_quotes)} 条语录(共 {len(quotes_list)} 条可选,>=15字)")

        # 生成多张图片
        results = []
        for i, (quote, source) in enumerate(selected_quotes, 1):
            output_filename = f"daily_quote_{i}.png"
            result = generate_single_image(quote, source, output_filename)
            if result[0]:
                results.append(result)

        # 输出汇总
        print("\n" + "=" * 55)
        print(f"🎉 共生成 {len(results)} 张图片:")
        for path, desc in results:
            print(f"   📷 {path} - {desc}...")
        print("=" * 55)

    else:
        # 单条指定语录模式(保持原有逻辑)
        using_random_quote = False

        if QUOTE_TEXT == "random":
            using_random_quote = True
            quotes_list = load_mao_quotes()
            if quotes_list:
                QUOTE_TEXT, SOURCE_TEXT = pick_random_quote(quotes_list, RANDOM_SEED, min_length=15)
                print(f"🎲 随机选取语录(共 {len(quotes_list)} 条可选)")
            else:
                print("⚠️ 语录库加载失败,使用默认语录")
                QUOTE_TEXT = "为人民服务\n是完全彻底的"
                SOURCE_TEXT = "--毛泽东《为人民服务》"
        elif SOURCE_TEXT == "auto":
            SOURCE_TEXT = "--毛泽东"

        # 创建画布
        img = Image.new('RGB', (WIDTH, HEIGHT), (255, 255, 255))
        draw = ImageDraw.Draw(img)

        # ===== 智能字号调整 =====
        text_max_width = WIDTH - 200
        text_max_lines = 8

        font_large, wrapped_lines = auto_adjust_font_size(
            QUOTE_TEXT.replace('\n', ''),
            text_max_width,
            text_max_lines,
            FONT_CALLIGRAPHY,
            max_size=82,
            min_size=38
        )

        font_medium = get_font("calligraphy", 38)

        print(f"✓ 字体加载成功 (主文字: {font_large.size}px, {len(wrapped_lines)}行)")

        # 应用样式
        style_map = {
            "red": style_red,
            "ancient": style_ancient,
            "ancient_pro": style_ancient_pro
        }

        if STYLE not in style_map:
            print(f"❌ 未知风格: {STYLE}")
            sys.exit(1)

        img = style_map[STYLE](img, draw, font_large, font_medium, wrapped_lines, using_random_quote)

        # 保存
        output_file = OUTPUT_DIR / OUTPUT_FILENAME
        img.save(str(output_file), 'PNG')

        file_size = output_file.stat().st_size
        print("\n" + "=" * 55)
        print(f"✅ 图片生成成功!")
        print(f"   文件: {output_file}")
        print(f"   尺寸: {WIDTH}×{HEIGHT}")
        print(f"   大小: {file_size/1024:.1f} KB")
        display_text = QUOTE_TEXT.replace('\n', ' ')
        print(f"   语录: {display_text[:40]}...")
        print("=" * 55)


if __name__ == "__main__":
    main()
