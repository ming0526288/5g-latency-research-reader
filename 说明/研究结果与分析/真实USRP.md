# 真实USRP

我在 A 机运行基站、B 机运行一个 UE，用 DPDKRF 驱动接入实际射频设备。n261、100 MHz、120 kHz、66 PRB、DDDSU，B 机中频为 3.1 GHz、发送增益为 2、接收增益为 28。以下是实际射频链路上的 56 B ping 往返时间，三次结果都来自 `oaitun_ue1`。

## 从原始源码恢复双机链路

`oi-wireless-ran` 的[实物基线](https://github.com/ming0526288/oi-wireless-ran/commit/76a089a934)通过 `executables/nr-uesoftmodem.c` 的 `set_options()` 打印实际中频，便于核对设备参数。[原始目录的命令提交](https://github.com/ming0526288/oi-wireless-ran/commit/545dd1fc5d)主要新增 `命令.md`。其父提交已存在外部 MCS 控制和 RFsim 试验代码，实物恢复以更早的已通空口版本为参照。

| 源码演进 | 文件与代码改动 | 现象与依据 |
|---|---|---|
| [恢复原版射频路径](https://github.com/ming0526288/oi-wireless-ran/commit/af45190857) | `radio/DPDKRF/dpdkrf_oai.c` 恢复 `test_dpdkrf_read()/test_dpdkrf_write()` 的原接口调用。还原 `nr-ue.c` 的 `RU_write()`、`common_lib.c` 中的发送队列与清零、`config_ue.c` 的 RRC 配置处理、`build_ssb_to_ro_map()`、`rrc_timers_and_constants.c` 的 RRC 计时，以及 gNB 的接收和调度路径。 | 回到已有原版空口证据的路径，排除诊断版本的多处实现差异。TS 38.211 V19.5.0 §6.3.3.2 和 TS 38.213 V19.5.0 §8.1–8.2 用于辨认 PRACH 与响应。驱动和内存操作属于工程实现。 |
| [同一构建接入 VRTSIM](https://github.com/ming0526288/oi-wireless-ran/commit/80ef917c7c) | `radio/CMakeLists.txt` 加入 `OAI_VRTSIM`，增加 `radio/vrtsim/` 和 `common/utils/shm_iq_channel/`。构建同时启用 VRTSIM 和 DPDKRF，真机两端由日志确认加载 DPDKRF。 | 验证同一源码的设备选择能继续连接实际射频设备。构建与动态库选择属于工程实现。 |
| [门限 0 与空闲探测后置](https://github.com/ming0526288/oi-wireless-ran/commit/56d0dab3e5) | `gNB_scheduler_ulsch.c` 的 `pf_ul()` 先处理重传、SR 和已知积压，再用剩余 CCE、连续 PRB 和调度名额安排纯空闲探测。独立 DPDK 配置设门限 0、上下行 MCS 上限 9。 | 把多 UE 中会抢占授权名额的空闲探测推迟。TS 38.321 V19.4.0 §5.4.1、§5.4.4–5.4.5 定义授权、SR 和 BSR，后置顺序由本实现选择。 |
| [缩小 PRACH 清零范围](https://github.com/ming0526288/oi-wireless-ran/commit/b5931dd779) | `nr_prach.c` 的 `generate_nr_prach()` 只清零 IDFT 输入及 CP、前导重复实际占用的区间。 | 缩短前导生成准备阶段。复用 220 组波形与能量逐项比对，序列和资源映射依据 TS 38.211 V19.5.0 §6.3.3.2。 |
| [校验上行目标槽](https://github.com/ming0526288/oi-wireless-ran/commit/ecc2241014) | `nr_ue_scheduler.c` 的 `nr_ue_pusch_scheduler()` 先用 `is_nr_UL_slot()` 检查计算出的目标槽，再提交 PUSCH。无效目标返回错误并记录来源帧槽、目标帧槽和 K2，队列的内部断言仍保留。 | 处理 TEST-714 首轮的槽 5 退出。TS 38.213 V19.5.0 §11.1 给出 TDD 方向规则，TS 38.214 V19.5.0 §6.1.2.1 给出时域授权字段和 K2。 |

## 单 UE 实测

| 轮次 | 发出／收到 | 最小／中位／平均／最大 RTT（ms） | 运行记录 |
|---|---:|---:|---|
| [TEST-712 实物基线复测](https://github.com/ming0526288/oiwireless-latency-analysis/blob/latency-standards-audit/research/latency-analysis/records/tests/TEST-712_base原版射频路径复测.md) | 200/200 | 1.261／1.830／2.648／47.869 | 首轮已收到 167 个回复，B 机随后卡在 ext4 日志事务，UE 后来触发槽断言。重启两端后完成 200 个包。写盘等待与失步的因果关系待查。 |
| [TEST-713 双编译后的 DPDKRF](https://github.com/ming0526288/oiwireless-latency-analysis/blob/latency-standards-audit/research/latency-analysis/records/tests/TEST-713_base接入VRTSIM后的单UE实物验证.md) | 200/200 | 1.316／1.840／1.791／4.357 | 跑完后 UE 报 `UL config_request called at wrong slot 75`，退出后 TUN 消失。 |
| [TEST-714 门限 0 后置与槽校验](https://github.com/ming0526288/oiwireless-latency-analysis/blob/latency-standards-audit/research/latency-analysis/records/tests/TEST-714_base门限0后置真实单UE.md) | 200/200 | 1.314／1.840／2.701／93.767 | 迁入调度和 PRACH 优化后，首轮收到 90 个回复时出现槽 5 断言，停止时 ping 计发 161 个。加校验后只重启 UE 的一轮停在 Msg4。重启两端后的最终轮通过，结束 23 s 后 TUN 仍在，3 个超过 10 ms 的回复保留在统计中。 |

本页验证范围是实物单 UE 短测。两次上行槽断言的触发链、只重启 UE 的重连问题、长时间稳定性以及真实双 UE、三 UE 均需单独验证。相同工程参数下的虚拟链路见 [VRTSIM仿真](VRTSIM仿真.md)。
