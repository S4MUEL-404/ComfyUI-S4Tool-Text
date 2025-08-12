import torch
from PIL import Image, ImageFilter, ImageChops
import numpy as np
import math

try:
    import cv2
    _CV = getattr(cv2, "__version__", "unknown")
except Exception:
    cv2 = None
    _CV = None

# no cross-module imports from py/ to avoid package import issues


def _make_gradient(start_color_inhex: str, end_color_inhex: str, width: int, height: int, angle: float) -> Image.Image:
    start_color = tuple(int(start_color_inhex.lstrip('#')[i:i+2], 16) for i in (0, 2, 4))
    end_color = tuple(int(end_color_inhex.lstrip('#')[i:i+2], 16) for i in (0, 2, 4))
    x_coords, y_coords = np.meshgrid(np.arange(width), np.arange(height))
    angle_rad = math.radians(angle)
    if angle == 0:
        t = y_coords / (height - 1) if height > 1 else 0
    elif angle == 90:
        t = x_coords / (width - 1) if width > 1 else 0
    elif angle == 180:
        t = 1 - (y_coords / (height - 1) if height > 1 else 0)
    elif angle == 270:
        t = 1 - (x_coords / (width - 1) if width > 1 else 0)
    else:
        dx = math.cos(angle_rad)
        dy = math.sin(angle_rad)
        nx = (x_coords / width) - 0.5
        ny = (y_coords / height) - 0.5
        t = (nx * dx + ny * dy) + 0.5
        t = np.clip(t, 0, 1)
    r = np.clip(start_color[0] * (1 - t) + end_color[0] * t, 0, 255).astype(np.uint8)
    g = np.clip(start_color[1] * (1 - t) + end_color[1] * t, 0, 255).astype(np.uint8)
    b = np.clip(start_color[2] * (1 - t) + end_color[2] * t, 0, 255).astype(np.uint8)
    a = np.full_like(r, 255, dtype=np.uint8)
    rgba_array = np.stack([r, g, b, a], axis=-1)
    return Image.fromarray(rgba_array, mode='RGBA')


class TextStyle:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "style": ("STYLE_DATA",),
                "stroke_size": ("INT", {"default": 0, "min": 0, "max": 100}),
                "stroke_color": ("STRING", {"default": "#000000"}),
                "outer_shadow_x": ("INT", {"default": 0, "min": -100, "max": 100}),
                "outer_shadow_y": ("INT", {"default": 0, "min": -100, "max": 100}),
                "outer_shadow_color": ("STRING", {"default": "#000000"}),
                "outer_shadow_blur": ("FLOAT", {"default": 2.0, "min": 0.0, "max": 20.0, "step": 0.1}),
                "gradient_start": ("STRING", {"default": "#FFFFFF"}),
                "gradient_end": ("STRING", {"default": "#00FF00"}),
                "gradient_angle": ("FLOAT", {"default": 0.0, "min": 0.0, "max": 360.0}),
                "alpha": ("FLOAT", {"default": 1.0, "min": 0.0, "max": 1.0, "step": 0.01}),
            }
        }

    RETURN_TYPES = ("IMAGE", "MASK")
    FUNCTION = "render_styled_text"
    CATEGORY = "💀S4Tool"

    def render_styled_text(self, style, stroke_size, stroke_color,
                           outer_shadow_x, outer_shadow_y, outer_shadow_color, outer_shadow_blur,
                           gradient_start, gradient_end, gradient_angle, alpha):
        if cv2 is not None:
            print(f"\033[92m[S4Tools Text Style] OpenCV detected at runtime: v{_CV}. SDF stroke enabled.\033[0m")
        else:
            print("[S4Tools Text Style] OpenCV not available at runtime. Using PIL fallback stroke. Install 'opencv-python' for best quality.")

        margin = int(max(stroke_size, abs(outer_shadow_x), abs(outer_shadow_y), outer_shadow_blur) * 2)
        orig_w, orig_h = style.size
        new_w = orig_w + margin * 2
        new_h = orig_h + margin * 2

        base_pil = Image.new('RGBA', (new_w, new_h), (0, 0, 0, 0))
        base_pil.paste(style, (margin, margin), style)
        base_w, base_h = base_pil.size
        final_image = Image.new('RGBA', (base_w, base_h), (0, 0, 0, 0))

        if outer_shadow_x != 0 or outer_shadow_y != 0:
            alpha_ch = base_pil.split()[3]
            shadow_mask = Image.new('L', base_pil.size, 0)
            shadow_mask.paste(alpha_ch, (0, 0))
            outer_rgb = tuple(int(outer_shadow_color.lstrip('#')[i:i+2], 16) for i in (0, 2, 4))
            shadow_layer = Image.new('RGBA', base_pil.size, outer_rgb + (0,))
            shadow_layer.putalpha(shadow_mask)
            shadow_offset = Image.new('RGBA', base_pil.size, (0, 0, 0, 0))
            shadow_offset.paste(shadow_layer, (outer_shadow_x, outer_shadow_y))
            if outer_shadow_blur > 0:
                try:
                    shadow_offset = shadow_offset.filter(ImageFilter.GaussianBlur(radius=outer_shadow_blur))
                except Exception:
                    shadow_offset = shadow_offset.filter(ImageFilter.GaussianBlur(radius=min(outer_shadow_blur, 10)))
            final_image = Image.alpha_composite(final_image, shadow_offset)

        if stroke_size > 0:
            alpha_channel = base_pil.split()[3]
            try:
                if cv2 is not None:
                    ss = min(8, max(4, int(2 + 0.8 * stroke_size)))
                    alpha_np = np.array(alpha_channel, dtype=np.uint8)
                    h, w = alpha_np.shape
                    alpha_ss = cv2.resize(alpha_np, (w * ss, h * ss), interpolation=cv2.INTER_LINEAR)
                    inside_ss = (alpha_ss > 0).astype(np.uint8)
                    k = int(stroke_size * ss)
                    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k * 2 + 1, k * 2 + 1))
                    dilated_ss = cv2.dilate(inside_ss, kernel, iterations=1)
                    ring_ss = (dilated_ss - inside_ss).astype(np.uint8)
                    outside_mask = (1 - dilated_ss).astype(np.uint8)
                    dist_out = cv2.distanceTransform(outside_mask, cv2.DIST_L2, 3)
                    aa_w = max(1.5 * ss, 2.0)
                    aa_band = np.clip(1.0 - (dist_out / aa_w), 0.0, 1.0)
                    stroke_ss = ring_ss.astype(np.float32)
                    stroke_ss = np.clip(stroke_ss + aa_band * (1.0 - (stroke_ss > 0).astype(np.float32)), 0.0, 1.0)
                    stroke_np = (cv2.resize(stroke_ss, (w, h), interpolation=cv2.INTER_AREA) * 255.0).astype(np.uint8)
                    stroke_mask = Image.fromarray(stroke_np, mode='L')
                else:
                    binary_alpha = alpha_channel.point(lambda p: 255 if p > 0 else 0)
                    kernel_size = max(3, stroke_size * 2 + 1)
                    dilated = binary_alpha.filter(ImageFilter.MaxFilter(kernel_size))
                    ring = ImageChops.subtract(dilated, binary_alpha)
                    stroke_mask = ring.filter(ImageFilter.GaussianBlur(radius=0.6))
            except Exception as e:
                print(f"[S4Tools Text Style] Stroke generation error, using PIL fallback: {e}")
                binary_alpha = alpha_channel.point(lambda p: 255 if p > 0 else 0)
                kernel_size = max(3, stroke_size * 2 + 1)
                dilated = binary_alpha.filter(ImageFilter.MaxFilter(kernel_size))
                ring = ImageChops.subtract(dilated, binary_alpha)
                stroke_mask = ring.filter(ImageFilter.GaussianBlur(radius=0.6))

            stroke_rgb = tuple(int(stroke_color.lstrip('#')[i:i+2], 16) for i in (0, 2, 4))
            stroke_layer = Image.new('RGBA', base_pil.size, stroke_rgb + (0,))
            stroke_layer.putalpha(stroke_mask)
            final_image = Image.alpha_composite(final_image, stroke_layer)

        base_alpha = base_pil.split()[3]
        fill_layer = _make_gradient(gradient_start, gradient_end, base_w, base_h, gradient_angle)
        r, g, b, a = fill_layer.split()
        a = base_alpha.point(lambda x: int(x * alpha))
        fill_layer = Image.merge('RGBA', (r, g, b, a))
        final_image = Image.alpha_composite(final_image, fill_layer)

        mask = final_image.split()[3]
        mask_tensor = torch.from_numpy(np.array(mask).astype(np.float32) / 255.0).unsqueeze(0)
        return (torch.from_numpy(np.array(final_image).astype(np.float32) / 255.0).unsqueeze(0), mask_tensor)



NODE_CLASS_MAPPINGS = {
    "S4Tools Text Style": TextStyle
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "S4Tools Text Style": "💀Text Style"
}


