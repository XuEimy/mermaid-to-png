---
name: mermaid-to-png
description: Render Mermaid diagram source or `.mmd` files into clean PNG images, optionally copy the PNG to the macOS clipboard, and return a preview or download link. Use when a user asks to convert Mermaid to PNG, export a Mermaid flowchart as an image, save a Mermaid diagram, or copy a rendered Mermaid diagram to the clipboard.
---

# Mermaid to PNG

Render Mermaid source deterministically with `scripts/render_mermaid.py`.

## Workflow

1. Preserve the user's Mermaid source exactly unless they request diagram edits.
2. Remove surrounding Markdown fences before rendering.
3. Save the source as a temporary `.mmd` file with `apply_patch`.
4. Choose a user-facing `.png` output path. In projectless Codex chats, place deliverables in the configured `outputs/` directory.
5. Run:

```bash
python3 scripts/render_mermaid.py INPUT.mmd OUTPUT.png
```

6. Add `--clipboard` when the user asks to copy the PNG to the macOS clipboard:

```bash
python3 scripts/render_mermaid.py INPUT.mmd OUTPUT.png --clipboard
```

7. Inspect the PNG visually before delivery. If text is clipped, rerun with larger `--width` and `--height` values.
8. Return the PNG with an absolute-path Markdown preview and a clickable link.

## Rendering behavior

- Prefer a locally installed `mmdc` command when available.
- Otherwise use a local Chrome/Chromium installation and Mermaid 11 from jsDelivr. This fallback requires network access.
- Use a white background by default for documents and clipboard use.
- Keep diagram text readable; start with the default viewport and increase it for dense graphs.
- Never send confidential Mermaid source to an external rendering API.

## Options

```text
--clipboard          Copy the PNG to the macOS clipboard
--theme THEME        Mermaid theme: default, neutral, dark, forest, base
--background COLOR   CSS background color; default #ffffff
--width PIXELS       Screenshot viewport width; default 2400
--height PIXELS      Screenshot viewport height; default 3600
--scale NUMBER       mmdc scale when mmdc is available; default 2
```

The script also accepts `-` as input to read Mermaid source from stdin, but prefer a temporary `.mmd` file so the source remains auditable.

## Failure handling

- If Mermaid syntax is invalid, report the renderer error and fix only syntax required for rendering; do not silently change diagram meaning.
- If the CDN fallback cannot load, ask for network access or install/use `mmdc` if the user authorizes it.
- If clipboard copying fails, still deliver the PNG and report that the file was created but not copied.
- If zero-stock or sensitive business diagrams are involved, keep all intermediate files local.
