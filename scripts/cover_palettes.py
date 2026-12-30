#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""七套封面色板（与 talking-head-edit 七套配色包同名）。

- 海盐蓝沿用原封面参考的实际颜色（奶白玻璃 / 浅薄荷）；
- 其余六套从 talking-head-edit/style_palettes.py 的基础色派生：
  纸面顶部 / 中段 / 底部、深色正文、强调色、玻璃胶囊色。
- 只定义颜色 token，不改变封面版式、字体与组件几何。
"""
from functools import lru_cache
import colorsys

STYLE_PACKS = (
    '海盐蓝', '雾玫粉', '杏桃香槟', '薰衣月砂', '森雾亚麻', '晴空柔黄', '竹月茶金',
)

# 来自 talking-head-edit 七套配色包的基础色（RGB）。
BASE_PALETTES = {
    '海盐蓝': {
        'top': (219, 233, 234), 'mid': (248, 249, 244), 'bottom': (243, 233, 221),
        'accent': (168, 195, 214), 'ink': (39, 58, 70), 'white': (251, 253, 248),
        'shadow': (29, 46, 57),
    },
    '雾玫粉': {
        'top': (239, 226, 220), 'mid': (247, 242, 238), 'bottom': (230, 208, 206),
        'accent': (216, 180, 182), 'ink': (74, 58, 53), 'white': (255, 252, 249),
        'shadow': (83, 58, 52),
    },
    '杏桃香槟': {
        'top': (243, 227, 211), 'mid': (246, 226, 219), 'bottom': (239, 201, 177),
        'accent': (240, 196, 168), 'ink': (75, 56, 45), 'white': (255, 250, 244),
        'shadow': (94, 62, 40),
    },
    '薰衣月砂': {
        'top': (237, 230, 245), 'mid': (242, 238, 234), 'bottom': (227, 219, 235),
        'accent': (185, 175, 216), 'ink': (65, 58, 80), 'white': (253, 250, 247),
        'shadow': (87, 75, 103),
    },
    '森雾亚麻': {
        'top': (223, 232, 223), 'mid': (230, 220, 200), 'bottom': (202, 214, 202),
        'accent': (127, 166, 154), 'ink': (48, 68, 58), 'white': (250, 248, 241),
        'shadow': (49, 74, 63),
    },
    '晴空柔黄': {
        'top': (231, 240, 250), 'mid': (248, 247, 241), 'bottom': (246, 235, 187),
        'accent': (168, 199, 232), 'ink': (44, 63, 88), 'white': (253, 252, 248),
        'shadow': (53, 78, 104),
    },
    '竹月茶金': {
        'top': (225, 235, 229), 'mid': (244, 241, 233), 'bottom': (232, 221, 197),
        'accent': (137, 168, 160), 'ink': (49, 67, 59), 'white': (250, 248, 241),
        'shadow': (56, 77, 68),
    },
}

# 强调色压深参数：保持配色包主强调的色相，HLS (saturation, lightness)。
DEEP_ACCENT_SPEC = {
    '海盐蓝': (0.32, 0.35),  # 仅作色相派生参考；实际海盐蓝使用下方原封面 token
    '雾玫粉': (0.35, 0.40),
    '杏桃香槟': (0.58, 0.42),
    '薰衣月砂': (0.36, 0.40),
    '森雾亚麻': (0.33, 0.36),
    '晴空柔黄': (0.48, 0.40),
    '竹月茶金': (0.35, 0.38),
}

# 原海盐蓝参考封面的实际 token：奶白外框、薄荷渐层、深松石墨绿字。
SEA_SALT_REFERENCE = {
    'cloud': (253, 253, 250),
    'top': (223, 238, 235),
    'mid': (247, 248, 241),
    'bottom': (242, 234, 223),
    'stops': (
        (223, 238, 235), (231, 241, 238), (240, 245, 240),
        (247, 248, 241), (248, 243, 233), (244, 239, 231), (242, 234, 223),
    ),
    'glass': (205, 228, 223),
    'rim': (198, 224, 219),
    'ink': (35, 66, 71),
    'accent': (47, 108, 114),
    'accent_base': (168, 195, 214),
    'shadow': (58, 92, 94),
    'outer_shadow': (60, 94, 96),
    'text_shadow': (32, 58, 63),
    'tint_photo': (249, 252, 247),
    'tint_info': (253, 253, 248),
}


def mix(a, b, t):
    """RGB a + (b-a)*t."""
    return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))


def _deep_accent(base, saturation, lightness):
    h, _, _ = colorsys.rgb_to_hls(*(v / 255 for v in base))
    r, g, b = colorsys.hls_to_rgb(h, lightness, saturation)
    return (int(round(r * 255)), int(round(g * 255)), int(round(b * 255)))


def _light_tint(base, lightness=0.84):
    """Keep hue/saturation, normalize glass lightness for legible cover text."""
    h, _, s = colorsys.rgb_to_hls(*(v / 255 for v in base))
    r, g, b = colorsys.hls_to_rgb(h, lightness, s)
    return (int(round(r * 255)), int(round(g * 255)), int(round(b * 255)))


@lru_cache(maxsize=None)
def get_theme(name):
    """Return the effective cover color tokens for a palette pack."""
    if name not in BASE_PALETTES:
        raise KeyError('未知配色包：' + str(name))
    if name == '海盐蓝':
        return dict(SEA_SALT_REFERENCE)

    p = BASE_PALETTES[name]
    top, mid, bottom = p['top'], p['mid'], p['bottom']
    cream = mix(mid, bottom, 0.42)
    s, l = DEEP_ACCENT_SPEC[name]
    return {
        'cloud': mix(p['white'], (255, 255, 255), 0.55),
        'top': top,
        'mid': mid,
        'bottom': bottom,
        'stops': (
            top,
            mix(top, mid, 0.36),
            mix(top, mid, 0.79),
            mid,
            cream,
            mix(cream, bottom, 0.55),
            bottom,
        ),
        'glass': _light_tint(p['accent'], 0.84),
        'rim': _light_tint(p['accent'], 0.84),
        'ink': p['ink'],
        'accent': _deep_accent(p['accent'], s, l),
        'accent_base': p['accent'],
        'shadow': p['shadow'],
        'outer_shadow': p['shadow'],
        'text_shadow': p['ink'],
        'tint_photo': mix((255, 255, 255), top, 0.25),
        'tint_info': mix((255, 255, 255), mid, 0.25),
    }


def hexstr(rgb):
    return '#%02X%02X%02X' % tuple(rgb)
