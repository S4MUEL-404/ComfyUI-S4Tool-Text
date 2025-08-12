import os
import io
import torch
import numpy as np
from PIL import Image, ImageDraw, ImageFont


NODE_NAME = '💀S4Tools Text'


def pil2tensor(image: Image) -> torch.Tensor:
    if image.mode == 'RGBA':
        return torch.from_numpy(np.array(image).astype(np.float32) / 255.0).unsqueeze(0)
    return torch.from_numpy(np.array(image.convert('RGB')).astype(np.float32) / 255.0).unsqueeze(0)


# No path-warp dependencies needed in Basic node

class TextRenderer:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "font": ("FONT_DATA",),
                "text": ("STRING", {"default": "", "multiline": True}),
                "font_size": ("INT", {"default": 32, "min": 1, "max": 512}),
                "color": ("STRING", {"default": "#000000"}),
                "text_direction": (["horizontal", "vertical"], {"default": "horizontal"}),
                "align": (["left", "center", "right"], {"default": "left"}),
                "char_spacing": ("INT", {"default": 0, "min": -50, "max": 200}),
                # line spacing as a multiple of font size; for vertical mode it controls column spacing
                "line_spacing": ("FLOAT", {"default": 1.0, "min": -10.0, "max": 10.0, "step": 0.1}),
            }
        }

    RETURN_TYPES = ("IMAGE", "STYLE_DATA", "MASK")
    RETURN_NAMES = ("image", "style", "mask")
    FUNCTION = "render_text"
    CATEGORY = "💀S4Tool"

    def hex_to_rgb(self, hex_color):
        hex_color = hex_color.lstrip('#')
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

    def _metrics(self, font_obj):
        try:
            a, d = font_obj.getmetrics()
            return max(1, a + d)
        except Exception:
            return font_obj.size

    def _calc_size(self, text, font_obj, font_size, direction, spacing, line_spacing_factor):
        draw = ImageDraw.Draw(Image.new('L', (1, 1)))
        lines = text.splitlines() if text else [""]
        # Extra gap = (line_height_multiple - 1) * font_size
        gap = int(round((line_spacing_factor - 1.0) * font_size))
        if direction == 'horizontal':
            max_w, total_h = 0, 0
            for li, line in enumerate(lines):
                w, h = 0, 0
                for ci, ch in enumerate(line):
                    b = draw.textbbox((0, 0), ch, font=font_obj)
                    w += (b[2] - b[0])
                    if ci < len(line) - 1:
                        w += spacing
                    h = max(h, b[3] - b[1])
                max_w = max(max_w, w)
                total_h += max(1, h)
                if li < len(lines) - 1:
                    total_h += gap
            return max_w, total_h
        # vertical: columns left-to-right
        step = self._metrics(font_obj)
        col_ws, col_hs = [], []
        for line in lines:
            mw, th = 0, 0
            for ci, ch in enumerate(line):
                b = draw.textbbox((0, 0), ch, font=font_obj)
                mw = max(mw, b[2] - b[0])
                th += step
                if ci < len(line) - 1:
                    th += spacing
            col_ws.append(mw)
            col_hs.append(th)
        # In vertical mode, line spacing controls column spacing (horizontal gap between columns)
        return sum(col_ws) + max(0, len(col_ws) - 1) * gap, (max(col_hs) if col_hs else 0)

    def _mask(self, size, text, font_bytes, font_size, direction, spacing, align, line_spacing_factor, scale=2, pad=(0, 0)):
        mask = Image.new('L', (size[0] * scale, size[1] * scale), 0)
        draw = ImageDraw.Draw(mask)
        font_hd = ImageFont.truetype(io.BytesIO(font_bytes), font_size * scale)
        metric = self._metrics(font_hd)
        scaled_spacing = spacing * scale
        lines = text.splitlines() if text else [""]
        # Extra gap in high-res space = (line_height_multiple - 1) * font_size * scale
        gap_hd = int(round((line_spacing_factor - 1.0) * font_size * scale))

        if direction == 'horizontal':
            content_w = size[0] * scale
            y = pad[1] * scale
            for li, line in enumerate(lines):
                # measure line
                w, h = 0, 0
                for ci, ch in enumerate(line):
                    b = draw.textbbox((0, 0), ch, font=font_hd)
                    w += (b[2] - b[0])
                    if ci < len(line) - 1:
                        w += scaled_spacing
                    h = max(h, b[3] - b[1])
                drawable_w = max(0, content_w - 2 * pad[0] * scale)
                if align == 'center':
                    x = pad[0] * scale + max(0, (drawable_w - w) // 2)
                elif align == 'right':
                    x = pad[0] * scale + max(0, (drawable_w - w))
                else:
                    x = pad[0] * scale
                baseline_y = y - draw.textbbox((0, 0), line, font=font_hd)[1]
                for ci, ch in enumerate(line):
                    b = draw.textbbox((0, 0), ch, font=font_hd)
                    cw = b[2] - b[0]
                    draw.text((x - b[0], baseline_y), ch, font=font_hd, fill=255)
                    x += cw
                    if ci < len(line) - 1:
                        x += scaled_spacing
                # Apply line gap between lines
                y += max(1, h) + gap_hd
        else:
            content_w = size[0] * scale
            drawable_w = max(0, content_w - 2 * pad[0] * scale)
            # measure columns
            col_ws, col_hs = [], []
            for line in lines:
                mw, th = 0, 0
                for ci, ch in enumerate(line):
                    b = draw.textbbox((0, 0), ch, font=font_hd)
                    mw = max(mw, b[2] - b[0])
                    th += metric
                    if ci < len(line) - 1:
                        th += scaled_spacing
                col_ws.append(mw)
                col_hs.append(th)
            # In vertical mode, use line gap as column spacing
            total_cols = sum(col_ws) + max(0, len(col_ws) - 1) * gap_hd
            if align == 'center':
                x = pad[0] * scale + max(0, (drawable_w - total_cols) // 2)
            elif align == 'right':
                x = pad[0] * scale + max(0, (drawable_w - total_cols))
            else:
                x = pad[0] * scale
            for idx, line in enumerate(lines):
                col_w = col_ws[idx]
                y = pad[1] * scale
                for ci, ch in enumerate(line):
                    b = draw.textbbox((0, 0), ch, font=font_hd)
                    cw = b[2] - b[0]
                    draw_x = x + (col_w - cw) // 2 - b[0]
                    draw_y = y - b[1]
                    draw.text((draw_x, draw_y), ch, font=font_hd, fill=255)
                    y += metric
                    if ci < len(line) - 1:
                        y += scaled_spacing
                x += col_w
                if idx < len(lines) - 1:
                    x += gap_hd
        return mask.resize(size, Image.Resampling.LANCZOS)

    def render_text(self, font, text, font_size, color, text_direction, align, char_spacing, line_spacing):
        # font can be bytes or bytearray
        if not isinstance(font, (bytes, bytearray)):
            raise Exception("Invalid FONT_DATA: expected bytes")
        font_bytes = bytes(font)
        font_obj = ImageFont.truetype(io.BytesIO(font_bytes), font_size)

        # Fallback: normal horizontal/vertical rendering
        text_w, text_h = self._calc_size(text, font_obj, font_size, text_direction, char_spacing, line_spacing)
        padding = max(8, int(font_size * 0.25))
        width = max(1, int(text_w)) + padding * 2
        height = max(1, int(text_h)) + padding * 2

        mask = self._mask((width, height), text, font_bytes, font_size, text_direction, char_spacing, align, line_spacing, pad=(padding, padding))
        color_canvas = Image.new('RGBA', (width, height), self.hex_to_rgb(color) + (255,))
        r, g, b, a = color_canvas.split()
        a = mask
        color_canvas = Image.merge('RGBA', (r, g, b, a))
        mask_tensor = torch.from_numpy(np.array(mask).astype(np.float32) / 255.0).unsqueeze(0)
        return (pil2tensor(color_canvas), color_canvas, mask_tensor)

    # removed path warp related helpers and code


NODE_CLASS_MAPPINGS = {
    "S4Tools Text Basic": TextRenderer
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "S4Tools Text Basic": "💀Text Basic"
}


