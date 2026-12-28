# 我的深度旅行手册

用于多日自由行的 Codex 技能。包括行程模板、票务和预算核对规则、18 枚透明贴纸、打印样式及 PDF 检查工具。

## 使用

将本仓库克隆或解压至 `~/.codex/skills/plan-travel-journal`，确保该目录直接包含 SKILL.md。在新对话里输入：

> 用 $plan-travel-journal 做一份关西七日自由行计划。先核对已订交通，按街区安排餐食和拍摄机位，只改 MD。

> 用 $plan-travel-journal 将已确认的行程制作成贴纸封面的 PDF，保留正文和导航链接。

[规划方法](SKILL.md) · [行程模板](assets/itinerary.md) · [排版规范](references/print.md)

## PDF 检查

安装 Python 依赖 `pypdfium2` 和 `Pillow`，运行 `python scripts/check_pdf.py guide.pdf previews` 生成逐页预览。仅修改排版时可加 `--baseline original.pdf` 对比封面之外的文字和网址。输出目录需为新目录。请在本地保存含个人信息的行程与预览。
