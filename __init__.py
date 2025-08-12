import os
import importlib.util


def _load_nodes(py_file_name):
    base_dir = os.path.dirname(__file__)
    file_path = os.path.join(base_dir, "py", py_file_name)
    if not os.path.exists(file_path):
        return {}, {}
    module_name = f"s4text_{os.path.splitext(py_file_name)[0]}"
    try:
        spec = importlib.util.spec_from_file_location(module_name, file_path)
        if spec is None or spec.loader is None:
            print(f"[S4Tools Text] Failed to load spec for {file_path}")
            return {}, {}
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return getattr(module, "NODE_CLASS_MAPPINGS", {}), getattr(module, "NODE_DISPLAY_NAME_MAPPINGS", {})
    except Exception as e:
        print(f"[S4Tools Text] Error importing {py_file_name}: {e}")
        return {}, {}


NODE_CLASS_MAPPINGS = {}
NODE_DISPLAY_NAME_MAPPINGS = {}

for _fname in [
    "textBasic.py",
    "textStyle.py",
    "textFontFile.py",
    "textFontBase64.py",
    "textFontURL.py",
]:
    _cls, _disp = _load_nodes(_fname)
    NODE_CLASS_MAPPINGS.update(_cls)
    NODE_DISPLAY_NAME_MAPPINGS.update(_disp)


def get_ext_dir(subpath=None, mkdir=False):
    dir = os.path.dirname(__file__)
    if subpath is not None:
        dir = os.path.join(dir, subpath)

    dir = os.path.abspath(dir)

    if mkdir and not os.path.exists(dir):
        os.makedirs(dir)
    return dir


__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
