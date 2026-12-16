# Mermaid to PNG

一个把 Mermaid 源码稳定渲染为 PNG 的 Codex Skill，支持在 macOS 上将生成图片直接复制到剪贴板。

## 能力

- 接收 Mermaid 源码或 `.mmd` 文件
- 输出白底、自动裁剪空白的 PNG
- 支持 `default`、`neutral`、`dark`、`forest`、`base` 主题
- 支持自定义画布、背景色和缩放比例
- 支持把 PNG 复制到 macOS 剪贴板
- 优先使用本地 `mmdc`；缺失时通过本机 Chrome 和 Mermaid 11 渲染

## 安装

```bash
git clone https://github.com/XuEimy/mermaid-to-png.git \
  ~/.codex/skills/mermaid-to-png
```

重启 Codex，让客户端重新发现 Skill。

## 使用

在 Codex 中直接调用：

```text
$mermaid-to-png 把下面的 Mermaid 转成 PNG，并复制到剪贴板：

flowchart TD
    A[输入 Mermaid] --> B[渲染 PNG]
    B --> C[复制到剪贴板]
```

也可以在终端里直接运行脚本。按上面的步骤安装后，在 `diagram.mmd` 所在目录执行以下命令，生成 `diagram.png` 并复制到 macOS 剪贴板。

```bash
python3 ~/.codex/skills/mermaid-to-png/scripts/render_mermaid.py diagram.mmd diagram.png --clipboard
```

如果手头只有一段 Mermaid 源码，可以用 `-` 从标准输入读取，省去创建 `.mmd` 文件的步骤。下面的命令会在当前目录生成 `review.png`。

```bash
python3 ~/.codex/skills/mermaid-to-png/scripts/render_mermaid.py - review.png --theme neutral <<'MMD'
flowchart LR
    A[提交修改] --> B{评审通过?}
    B -->|是| C[合并]
    B -->|否| A
MMD
```

常用选项：

```text
--clipboard          复制到 macOS 剪贴板
--theme THEME        Mermaid 主题
--background COLOR   PNG 背景色
--width PIXELS       截图画布宽度
--height PIXELS      截图画布高度
--scale NUMBER       mmdc 渲染倍率
```

## 渲染方式

如果环境中存在 Mermaid CLI（`mmdc`），脚本会优先使用它。否则使用本机 Chrome/Chromium，并从 jsDelivr 加载 Mermaid 11；这一回退方式需要网络连接。源码不会发送到第三方渲染 API。

## 项目结构

```text
mermaid-to-png/
├── SKILL.md
├── agents/openai.yaml
└── scripts/render_mermaid.py
```

## License

[MIT](LICENSE)
