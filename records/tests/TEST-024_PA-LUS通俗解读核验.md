# TEST-024 PA-LUS 通俗解读核验

2026-12-07。使用原稿、既有三轮配对实验和本地协议核对解读，使用系统 LibreOffice 和两个阅读站入口检查交付。

- 用 `unzip -t` 核对 `PA_LUS.zip`，用 Poppler 核对英文原稿图 1 到图 5、表 I 及 Algorithm 1 的页序。四份所需 3GPP 文件的 ZIP、Word 内容、封面版本及相关条款均可读。与 TEST-732 对照了两档 RTT 达标率、上行 P99、RTT P99 和无传输块次数。
- 使用 python-docx 和 documents 的 `render_docx.py` 生成 Word 及临时预览。配合 `pdftotext -layout` 和 `pdfimages -list`，逐页查看 10 页渲染图，核对 9 张表、8 条式及编号、红色工程配置和双版论文链接。预览位于本机 `/tmp/palus-guide-20261207/render/`。
- 知识点生成器返回 PASS。使用 Node 24 与 JSDOM 打开 `index.html` 和 `打开阅读站.html`，均通过侧栏标题及高亮、目录、双版论文链接、8 个公式、9 张表、源稿下载及 PA-LUS、实验查到的卡点、PA-LUS-Budget、Pareto 四个搜索词检查，脚本异常为 0。
- 执行 `tools/validate_reader.py` 的检查逻辑，输出至本机 `/tmp/palus-guide-20261207/reader-validation.json`，1,304 份文档及 47 份原版 PDF 等检查错误和警告均为 0。请求本机常驻站点 `127.0.0.1:8765` 的新正文数据，通过 `cmp` 确认响应与已生成文件一致。
