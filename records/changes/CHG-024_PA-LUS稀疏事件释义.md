# CHG-024 PA-LUS 稀疏事件释义

2026-12-09。在 PA-LUS 通俗解读的三种业务表下解释「稀疏事件」，用温度越过阈值触发告警举例，区分 UE 3 的约 20 ms 发包间隔和 64 B 应用负载。试验设置沿用 `PA_LUS.zip` 的 II 节，告警是对业务含义的举例。3GPP 和数学推导不适用。

用 `python3 -B tools/update_knowledge.py` 在隔离目录生成网页，合入本篇正文和搜索索引。沿用「我的论文 → PA-LUS 通俗解读」入口。见 [TEST-025](../tests/TEST-025_PA-LUS稀疏事件释义核验.md)。

本地交付的 PA-LUS Word 在第 1 页三种业务表下补入同一段释义。改前备份存于工作区 `analysis-source-audit/pa-lus-sparse-event-20261209/`。
