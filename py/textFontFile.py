import os


class FontFileNode:
    @classmethod
    def INPUT_TYPES(s):
        base_dir = os.path.dirname(os.path.dirname(__file__))
        font_dir = os.path.join(base_dir, 'font')
        options = []
        if os.path.isdir(font_dir):
            for f in os.listdir(font_dir):
                if f.lower().endswith(('.ttf', '.otf')):
                    options.append(os.path.splitext(f)[0])
        options = sorted(options)
        return {
            "required": {
                "font_name": (options,),
            }
        }

    RETURN_TYPES = ("FONT_DATA",)
    RETURN_NAMES = ("font",)
    FUNCTION = "load"
    CATEGORY = "💀S4Tool"

    def load(self, font_name: str):
        base_dir = os.path.dirname(os.path.dirname(__file__))
        font_dir = os.path.join(base_dir, 'font')
        # Try ttf then otf
        for ext in ('.ttf', '.otf'):
            path = os.path.join(font_dir, font_name + ext)
            if os.path.exists(path):
                with open(path, 'rb') as f:
                    return (f.read(),)
        raise Exception(f"Font file not found: {font_name}")


NODE_CLASS_MAPPINGS = {
    "S4Tools Text Font file": FontFileNode,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "S4Tools Text Font file": "💀Text Font file",
}


