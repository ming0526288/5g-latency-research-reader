# 真实USRP

本页记录 **`oi-wireless-ran-base` 接入真实射频硬件（DPDKRF 驱动＋USRP）后的单 UE 实测结果与源码演进**。与纯软件仿真不同，这里由 A 机运行核心网与 gNB、B 机运行 1 台 UE，经由 `DPDKRF` 射频接口走真实无线空口完成接入和业务收发。

受限于当前两机实物硬件套数，**真实 USRP 目前主要承担单 UE 硬件可部署性与驱动稳定性核验**；多 UE 竞争与 P99 统计则在同一代码底座的 [VRTSIM仿真](VRTSIM仿真.md) 上开展。三次真实测试均采用 `n261 / 100 MHz / 120 kHz / 66 PRB / DDDSU`，B 机中频 `3.1 GHz`、发射增益 `2`、接收增益 `28`，对 `oaitun_ue1` 发送 56 B ping 测试往返时延（RTT）。

## 从原始源码恢复双机真实射频链路

研究前期为了排查多 UE 与调度问题，分支间改动较多，一度导致真机在解出 SIB1 后无法匹配随机接入响应。为此，我以两端实测可稳定打通真实空口的 `oi-wireless-ran` [实物基线](https://github.com/ming0526288/oi-wireless-ran/commit/76a089a934)（通过 `executables/nr-uesoftmodem.c` 的 `set_options()` 打印实际中频便于核对硬件参数；[原始命令提交](https://github.com/ming0526288/oi-wireless-ran/commit/545dd1fc5d)新增操作命令文档）为参照，按以下步骤把代码干净地收敛回 `oi-wireless-ran-base`：

| 源码演进步骤 | 改了哪些文件与代码 | 为什么这样改（现象与依据） |
|---|---|---|
| [恢复原版射频路径](https://github.com/ming0526288/oi-wireless-ran/commit/af45190857) | `radio/DPDKRF/dpdkrf_oai.c` 恢复 `test_dpdkrf_read()/test_dpdkrf_write()` 原接口调用；还原 `nr-ue.c` 的 `RU_write()`、`common_lib.c` 发送队列与清零位置、`config_ue.c` RRC 配置处理、`build_ssb_to_ro_map()`、`rrc_timers_and_constants.c` 及 gNB 接收调度路径。 | 退回到有真实空口成功记录的基线，彻底排除前期诊断分支引入的随机接入响应不匹配问题。依据 TS 38.211 V19.5.0 §6.3.3.2 与 TS 38.213 V19.5.0 §8.1–8.2 核对 PRACH 与响应流程。 |
| [同一构建接入 VRTSIM](https://github.com/ming0526288/oi-wireless-ran/commit/80ef917c7c) | `radio/CMakeLists.txt` 加入 `OAI_VRTSIM` 编译开关，并引入 `radio/vrtsim/` 与 `common/utils/shm_iq_channel/`。同时启用 VRTSIM 与 DPDKRF 编译后，真机启动日志仍确认实际加载 DPDKRF。 | 验证“仿真路径”和“真实硬件路径”可以共存在同一套 `oi-wireless-ran-base` 源码树中，互不破坏。 |
| [迁入空闲探测后置与门限 0](https://github.com/ming0526288/oi-wireless-ran/commit/56d0dab3e5) | 在 `gNB_scheduler_ulsch.c` 的 `pf_ul()` 中优先处理重传、SR 与已知积压，再用剩余 CCE、连续 PRB 和名额安排纯空闲探测；新增 `100MHz.gate0.dpdk.conf`（门限 0、上下行 MCS 上限 9）。 | 避免纯空闲探测抢占多 UE 有效调度名额，先把该调度器迁入真实射频分支验证单 UE 下是否仍能正常通业务。依据 TS 38.321 V19.4.0 §5.4.1、§5.4.4–5.4.5。 |
| [缩小 PRACH 清零范围](https://github.com/ming0526288/oi-wireless-ran/commit/b5931dd779) | `nr_prach.c` 的 `generate_nr_prach()` 只清零 IDFT 输入以及 CP、前导重复实际使用的内存区间。 | 缩短随机接入前导准备阶段耗时；复用 220 组波形逐点比对确认输出一致（依据 TS 38.211 V19.5.0 §6.3.3.2）。 |
| [校验 PUSCH 目标上行槽](https://github.com/ming0526288/oi-wireless-ran/commit/ecc2241014) | 在 `nr_ue_scheduler.c` 的 `nr_ue_pusch_scheduler()` 提交下层发送前增加 `is_nr_UL_slot()` 检查：若目标时隙并非上行槽，拒绝提交并打印来源帧槽、目标帧槽与 K2 偏移，保留下游内部断言。 | 针对 TEST-714 首轮真机运行中 UE 在非上行槽（槽 5）触发 `lockGet_ul_config` 断言退出的故障做前级拦护。依据 TS 38.213 V19.5.0 §11.1（TDD 方向规则）与 TS 38.214 V19.5.0 §6.1.2.1（K2 时域授权）。 |

### 关键保护代码改动（GitHub Diff 视图）

```diff
diff --git a/openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_ulsch.c b/openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_ulsch.c
index 8d711b2c3e..0036aef469 100644
--- a/openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_ulsch.c
+++ b/openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_ulsch.c
@@ -1727,7 +1727,7 @@ static bool allocate_ul_retransmission(gNB_MAC_INST *nrmac,
   /* no need to recompute the TBS, it will be the same */
 
   /* Mark the corresponding RBs as used */
-  n_rb_sched -= sched_pusch->rbSize;
+  *n_rb_sched -= sched_pusch->rbSize;
   for (int rb = 0; rb < sched_ctrl->sched_pusch.rbSize; rb++)
     rballoc_mask[rb + sched_ctrl->sched_pusch.rbStart] ^= SL_to_bitmap(sched_pusch->tda_info.startSymbolIndex, sched_pusch->tda_info.nrOfSymbols);
   return true;
diff --git a/openair2/LAYER2/NR_MAC_UE/nr_ue_scheduler.c b/openair2/LAYER2/NR_MAC_UE/nr_ue_scheduler.c
index 315f1ef522..f5bd75a5ce 100644
--- a/openair2/LAYER2/NR_MAC_UE/nr_ue_scheduler.c
+++ b/openair2/LAYER2/NR_MAC_UE/nr_ue_scheduler.c
@@ -1595,6 +1595,13 @@ int nr_ue_pusch_scheduler(const NR_UE_MAC_INST_t *mac,
 
   }
 
+  if (!is_nr_UL_slot(mac->tdd_UL_DL_ConfigurationCommon, *slot_tx, mac->frame_type)) {
+    LOG_W(NR_MAC,
+          "[%04d.%02d] Discarding PUSCH grant for non-UL slot %04d.%02d (k2 %ld, delta %d)\n",
+          current_frame, current_slot, *frame_tx, *slot_tx, k2, delta);
+    return -1;
+  }
+
   LOG_D(NR_MAC, "[%04d.%02d] UL transmission in [%04d.%02d] (k2 %ld delta %d)\n", current_frame, current_slot, *frame_tx, *slot_tx, k2, delta);
 
   return 0;
```

## 真实单 UE 实测结果

| 轮次 | 发出／收到 | 最小／中位／平均／最大 RTT（ms） | 实测过程与异常现象说明 |
|---|---:|---:|---|
| [TEST-712 实物基线复测](https://github.com/ming0526288/oiwireless-latency-analysis/blob/latency-standards-audit/research/latency-analysis/records/tests/TEST-712_base原版射频路径复测.md) | 200/200 | 1.261／1.830／2.648／47.869 | 首轮收到 167 个回包后 B 机卡在 ext4 日志写盘等待，随后 UE 触发槽断言退出；重跑并将 ping 输出经 SSH 写回 A 机后完整收齐 200/200（195 包 ≤ 2 ms）。 |
| [TEST-713 双编译后的 DPDKRF](https://github.com/ming0526288/oiwireless-latency-analysis/blob/latency-standards-audit/research/latency-analysis/records/tests/TEST-713_base接入VRTSIM后的单UE实物验证.md) | 200/200 | 1.316／1.840／1.791／4.357 | 接入 VRTSIM 代码并双编译后，真机 200/200 零丢包（196 包 ≤ 2 ms）；但业务结束之后 UE 出现 `UL config_request called at wrong slot 75` 断言退出，TUN 消失。 |
| [TEST-714 门限 0 后置与槽校验](https://github.com/ming0526288/oiwireless-latency-analysis/blob/latency-standards-audit/research/latency-analysis/records/tests/TEST-714_base门限0后置真实单UE.md) | 200/200 | 1.314／1.840／2.701／93.767 | 迁入多 UE 调度后首轮收 90 包时触发槽 5 断言；加入上行槽校验后，若只重启 UE 会停在 Msg4；两端重启后的最终轮完整通过 200/200（195 包 ≤ 2 ms，结束 23 s 后仍在线，3 个超 10 ms 慢包已保留）。 |

## 当前边界与后续用途

- **物理层可连通性已证实**：真机 56 B ping 中位 RTT 稳定在 **1.830–1.840 ms**，证明当前 `oi-wireless-ran-base` 调度优化代码能够在真实 DPDKRF/USRP 硬件链路上跑通。
- **尚未解决的实物局限**：连续运行后的非上行槽断言根因、只重启 UE 时的 Msg4 重建停滞、长稳运行可靠性以及多台物理 USRP 同时接入，目前均未关闭；后续多 UE 调度算法对比主线先在 [VRTSIM仿真](VRTSIM仿真.md) 开展，真机只作单 UE 兼容性复核。
