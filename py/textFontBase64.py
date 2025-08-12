import base64


class FontBase64Node:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "font_base64": ("STRING", {"default": "", "multiline": True}),
            }
        }

    RETURN_TYPES = ("FONT_DATA",)
    RETURN_NAMES = ("font",)
    FUNCTION = "load"
    CATEGORY = "💀S4Tool"

    def load(self, font_base64: str):
        cleaned = (font_base64 or '').strip()
        if cleaned.startswith('data:'):
            comma = cleaned.find(',')
            if comma != -1:
                cleaned = cleaned[comma + 1:]
        try:
            return (base64.b64decode(cleaned),)
        except Exception:
            raise Exception('Invalid base64 font data')


NODE_CLASS_MAPPINGS = {
    "S4Tools Text Font Base64": FontBase64Node,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "S4Tools Text Font Base64": "💀Text Font Base64",
}


