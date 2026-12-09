# TEST-025 PA-LUS 稀疏事件释义核验

2026-12-09。用 `unzip -p PA_LUS.zip main.tex` 核对 UE 3 的每包 64 B、约 20 ± 5 ms 和 UE 2 的约 4 ± 0.2 ms。用知识点生成器更新网页，返回 PASS。

使用 Node 24 与 JSDOM 打开 `index.html` 和 `打开阅读站.html`，两入口均验证侧栏跳转、温度传感器示例、8 条公式、9 张表及全文搜索。搜索「稀疏事件」「温度传感器」「发包频率低」均可打开同一页面，脚本异常为 0。验证范围为既有实验说明和页面功能。

用 python-docx 在第 1 页表格下插入释义，核对 DOCX 包只有正文 XML 增加这段文字。用 documents 技能的 `render_docx.py` 和系统 LibreOffice 渲染 10 页，目视核对第 1 页，用 `pdftoppm -r 115` 对比第 2 至 10 页与原版，逐像素相同。Word 备份与渲染预览均留在本机。
