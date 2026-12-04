# TEST-021 会议投稿导航搜索核验

2026-12-04。网页路径为 `#/doc/rc1cef00aa758fe95`。本次为阅读站维护，3GPP/数学推导不适用。

- 在隔离工作树运行 `python3 -B -c 'import sys; sys.path.insert(0, "tools"); from update_knowledge import build; build("reading-notes")'`。构建通过，检查变更后仅合入新投稿页及其目录和搜索数据。
- 使用 Node.js 24.22.3、JSDOM 和临时核验脚本 `/tmp/reader-conference.9jkv0B/check.cjs`，分别在隔离工作树和常用阅读站目录加载 `index.html`、`打开阅读站.html`。四次均通过侧栏打开与高亮、页内目录跳转、原稿下载链接、两表各 22 行、75 个外部来源链接和全文搜索。搜索样例为「会议投稿」「PIMRC 2027」「ChairingTool」。
- 从常驻阅读站 `127.0.0.1:8765` 读取首页、导航脚本、搜索索引和新页面数据，HTTP 均成功，返回内容用 `cmp` 与当前磁盘文件逐一比对一致。远程 VPN 客户端未参与本次核验。
