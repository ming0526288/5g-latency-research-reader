# TEST-023 PA-LUS 说明核验

2026-12-06。本次核验范围为 Word 内容和显示、阅读站页面与导航。试验数据沿用 TEST-732 的 3 轮配对结果。

- 核验 4 个协议原包的 CRC、Word 文件与压缩成员的一致性、封面版本及对应条款。将稿件式（1）至（8）原式编译成公式图，核对表格示例、对照表数值与指标边界。
- 在本机用 python-docx 生成 Word。运行 documents 技能的 `render_docx.py`，指定系统 LibreOffice 7.3，使用 `pdfinfo`、`pdftotext -layout` 与 `pdfimages -list` 核对，逐页查看 5 页渲染图。核对 8 条原编号公式、5 张完整表格、两档 RTT 达标率、上行 P99 和 RTT P99 的表头，以及红色工程取值。预览存于本机 `/tmp/palus-word-20261205/render/`。首轮渲染多出一页，调整段落行距与公式段落后复核为 5 页。
- 隔离目录的知识点生成器生成 `#/doc/k936ddf11fa355876`。使用 Node 24 与 JSDOM 检查两个 HTML 入口，均通过侧栏与高亮、P46 原稿链接、8 条公式、5 张表、源稿下载和 3 个检索词（PA-LUS、探测宽度、PA-LUS-Budget）检查。两个入口均无脚本异常。
- 运行 `tools/validate_reader.py` 的检查逻辑，报告输出至本机 `/tmp/palus-word-20261205/reader-validation.json`。通过 1,304 份文档、47 份 PDF 及资源和路由检查，错误与警告均为 0。JSDOM 检查交互，Word 版式以系统 LibreOffice 的逐页渲染为准。
