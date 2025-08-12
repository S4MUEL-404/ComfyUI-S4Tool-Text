## ComfyUI-S4Tool-Text · v1.0.0

为 ComfyUI 提供文本渲染与样式处理的节点扩展。本扩展包含基础文本渲染、多种字体加载方式，以及样式节点（描边、阴影、渐变与透明度）。所有节点均位于 ComfyUI 分类 "💀S4Tool" 下。

### 亮点
- **排版控制**: 水平/垂直排版、对齐方式、字符间距、行间距
- **多字体来源**: 内置 `font/` 目录选择、Base64 字符串、远程 URL 下载
- **样式处理**: 可缩放描边（检测到 OpenCV 时提供更平滑的描边）、外发光阴影、渐变填充与整体透明度
- **标准输出**: 输出 ComfyUI 标准 `IMAGE` 与 `MASK` 张量，便于后续节点串联

## 环境与依赖
- 已安装并运行的 ComfyUI
- Python 3.10+（与 ComfyUI 环境一致）
- 依赖：

```powershell
# 必需
pip install pillow numpy requests

# 可选（建议安装，以获得更高质量的描边）
pip install opencv-python
```

说明：
- PyTorch 通常由 ComfyUI 提供，使用本扩展无需额外安装。

## 安装
1. 将本仓库放置于 `ComfyUI/custom_nodes/ComfyUI-S4Tool-Text`。
2. 启动或重启 ComfyUI。
3. 在 ComfyUI 中，节点位于 "💀S4Tool" 分类。

## 节点总览

### S4Tools Text Basic (`py/textBasic.py`)
将文本渲染为 RGBA 图像，同时输出 `style`（方便后续样式处理）与灰度 `mask`。

- **输入**：
  - **font** (`FONT_DATA`): 字体字节（来源于字体加载节点）
  - **text** (`STRING`，多行): 文本内容
  - **font_size** (`INT`, 1–512，默认 32)
  - **color** (`STRING`，十六进制，默认 `#000000`)
  - **text_direction** (`horizontal` | `vertical`，默认 `horizontal`)
  - **align** (`left` | `center` | `right`，默认 `left`)
  - **char_spacing** (`INT`, -50–200，默认 0)
  - **line_spacing** (`FLOAT`, -10.0–10.0，步长 0.1，默认 1.0)
- **输出**：
  - **image** (`IMAGE`): 带透明通道的 RGBA 文本图像张量
  - **style** (`STYLE_DATA`): 与 `image` 相同的 RGBA，用于样式节点输入
  - **mask** (`MASK`): 文本的灰度遮罩

行为说明：
- 水平模式：`line_spacing` 控制行距（以字号为基准的倍数）。
- 垂直模式：按列从左到右排列，`line_spacing` 控制列与列之间的水平间距。

### S4Tools Text Style (`py/textStyle.py`)
对输入的 `style` 图像应用描边、外部阴影、渐变填充与整体透明度。

- **输入**：
  - **style** (`STYLE_DATA`): RGBA 样式图（通常来自 Basic 节点的 `style` 输出）
  - **stroke_size** (`INT`, 0–100，默认 0)
  - **stroke_color** (`STRING`，十六进制，默认 `#000000`)
  - **outer_shadow_x** (`INT`, -100–100，默认 0)
  - **outer_shadow_y** (`INT`, -100–100，默认 0)
  - **outer_shadow_color** (`STRING`，十六进制，默认 `#000000`)
  - **outer_shadow_blur** (`FLOAT`, 0.0–20.0，步长 0.1，默认 2.0)
  - **gradient_start** (`STRING`，十六进制，默认 `#FFFFFF`)
  - **gradient_end** (`STRING`，十六进制，默认 `#00FF00`)
  - **gradient_angle** (`FLOAT`, 0.0–360.0，默认 0.0)
  - **alpha** (`FLOAT`, 0.0–1.0，步长 0.01，默认 1.0)
- **输出**：
  - **IMAGE**: 应用样式后的 RGBA 图像张量
  - **MASK**: 最终透明度遮罩

质量说明：
- 当检测到已安装 `opencv-python` 时，将启用接近 SDF 的描边方案，边缘更平滑；否则回退为 PIL 描边。

### S4Tools Text Font file (`py/textFontFile.py`)
从随包 `font/` 目录载入字体字节。

- **输入**：
  - **font_name** (枚举): 来自 `font/` 目录的文件名（不含扩展名）。支持 `.ttf` 与 `.otf`。
- **输出**：
  - **font** (`FONT_DATA`): 字体字节，供下游节点使用

说明：
- 如需扩展字体，向 `font/` 目录复制 `.ttf`/`.otf` 文件；列表会自动显示文件名（不含扩展名）。

### S4Tools Text Font Base64 (`py/textFontBase64.py`)
从 Base64 字符串解码字体数据（支持可选前缀 `data:*;base64,`）。

- **输入**：
  - **font_base64** (`STRING`，多行)
- **输出**：
  - **font** (`FONT_DATA`)

错误：
- 无效的 Base64 输入将抛出 "Invalid base64 font data"。

### S4Tools Text Font URL (`py/textFontURL.py`)
从远程 URL 下载字体文件。

- **输入**：
  - **font_url** (`STRING`)
- **输出**：
  - **font** (`FONT_DATA`)

依赖：
- 运行时需要 `requests`。

错误：
- 为空或下载失败将抛出类似 "Unable to download font: ..." 的错误信息。

## 典型工作流
1. 选择一种字体来源：
   - `S4Tools Text Font file`：使用 `font/` 目录中的字体
   - `S4Tools Text Font Base64`：粘贴 Base64 字体
   - `S4Tools Text Font URL`：通过 URL 下载字体
2. 将 `font` 输出连接到 `S4Tools Text Basic`，设置文本、字号、间距与方向。
3. 可选：将 `Basic` 的 `style` 输出连接到 `S4Tools Text Style`，添加描边/阴影/渐变。
4. 在 ComfyUI 中查看或保存最终 `IMAGE`。

## 内置字体
仓库在 `font/` 目录提供多种英文字体与简体中文字体。可自由增删 `.ttf`/`.otf` 文件；`S4Tools Text Font file` 节点将自动按文件名（不含扩展名）列出。

## 错误处理汇总
- Base64 加载：无效内容将抛出异常
- 文件加载：选定字体文件不存在会抛出异常
- URL 加载：网络/HTTP 错误会抛出异常

## 更新日志
- 1.0.0：发布基础文本渲染、样式处理、字体文件/Base64/URL 三种字体来源节点


