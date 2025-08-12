import os
import tempfile
from urllib.parse import urlparse
import requests


class FontURLNode:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "font_url": ("STRING", {"default": ""}),
            }
        }

    RETURN_TYPES = ("FONT_DATA",)
    RETURN_NAMES = ("font",)
    FUNCTION = "load"
    CATEGORY = "💀S4Tool"

    def load(self, font_url: str):
        if not font_url:
            raise Exception('Empty font url')
        try:
            resp = requests.get(font_url, stream=True, timeout=20)
            resp.raise_for_status()
            data = resp.content
            return (data,)
        except Exception as e:
            raise Exception(f'Unable to download font: {e}')


NODE_CLASS_MAPPINGS = {
    "S4Tools Text Font URL": FontURLNode,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "S4Tools Text Font URL": "💀Text Font URL",
}


