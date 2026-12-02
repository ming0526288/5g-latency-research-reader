# VRTSIM仿真

**VRTSIM 是挂载在 OAI 设备接口层的共享内存 I/Q 实时仿真器**。相比不保证墙钟速度的普通 RFsim（依赖 TCP 收发样本），VRTSIM 直接以主机墙钟按 `1.0` 倍速推进采样，并通过共享内存让基站同时服务多台运行在独立 Linux 网络命名空间中的完整协议栈 UE；同时它又不需要像 [真实USRP](真实USRP.md) 那样为每个终端准备一套物理射频板卡，因此成为本研究进行**多 UE 调度算法对比与逐包授权追踪**的主实验床。

---

## 演变过程

整个分支从 `oi-wireless-ran` 的[实物基线](https://github.com/ming0526288/oi-wireless-ran/commit/76a089a934)与[原始目录源码](https://github.com/ming0526288/oi-wireless-ran/commit/545dd1fc5d)出发，先在独立参考支线 `oi-wireless-ran-vrtsim-base` 上打通门限 0 调度与 VRTSIM 多 UE 实时接入，再把经过验证的改动选择性迁入统一主干 `oi-wireless-ran-base`（`9cb691eb4d`）。

### 第一阶段：先期门限 0 试验与 VRTSIM 独立链路

| Git 提交 | 改了哪些文件与函数 | 为什么要这样改（问题、作用与依据） |
|---|---|---|
| [先期外部控制与 RFsim 扩展](https://github.com/ming0526288/oi-wireless-ran/commit/383aa52a31) | `nr-softmodem.c` 接入 `external_ul_mcs_control.c/.h`，`gNB_scheduler_ulsch.c` 读取外部 MCS 上限；同步扩展 `radio/rfsimulator/simulator.c` 与 DPDK 配置。 | 为早期调度与链路时延测试提供外部 MCS 调节入口与仿真调试参数；MCS 依据 TS 38.214 V19.5.0 §6.1.4。 |
| [串行化 UE 配置](https://github.com/ming0526288/oi-wireless-ran/commit/b46b09c03d) | `config_ue.c` 的 `configure_ss_coreset()` 先完整构建 CORESET 与 SearchSpace 再发布；SIB1 与 CellGroup 更新共用 `mac_IF_mutex`（在 `NR_IF_Module.h` 声明）。 | 避免 UE 调度线程在配置线程写到一半时读入残缺控制资源集导致崩溃。字段结构依据 TS 38.331 V19.4.0 §6.3.2。 |
| [修正 FR2 SSB 索引](https://github.com/ming0526288/oi-wireless-ran/commit/f70913920e) | `nr_ue_procedures.c` 的 `nr_ue_decode_mib()` 保留 DM-RS 低 3 位，再与 PBCH 高 3 位按位拼合。 | 修复 FR2 高频下多次解码 MIB 时把高位重复累加导致的波束/同步索引错位。依据 TS 38.213 V19.5.0 §4.1、TS 38.212 V19.4.0 §7.1.1。 |
| [修正 UL MAC 子头](https://github.com/ming0526288/oi-wireless-ran/commit/48451e0161) | `nr_mac_sdu.h` 按实际载荷长度选取 2 或 3 字节 MAC 子头并重算剩余容量，`nr_ue_scheduler.c` 的 `fill_mac_sdu()` 与 `nr_ue_get_sdu()` 接入该逻辑。 | 解决跨 `255 / 256` 字节边界时子头长度与打包余量记账不一致造成的组包异常。依据 TS 38.321 V19.4.0 §6.1.2、§6.2.1。 |
| [按配置设置 N3 QFI](https://github.com/ming0526288/oi-wireless-ran/commit/b28aec139f) | `cucp_cuup_handler.c` 的 `e1_bearer_context_setup()` 按 DRB 实际配置的 QoS Flow QFI 建立 N3 隧道并校验单流限制。 | 原路径上行固定写 `0`，参考版改为使用实际分配的 QFI（如 QFI 9），便于后续做逐包 QoS 与抓包核验。依据 TS 38.415 V19.1.0 §5.4.2.1、§5.5.2.2、§5.5.3.3。 |
| [统一探测资格与 MCS 上限](https://github.com/ming0526288/oi-wireless-ran/commit/a3be3ed8aa) → [去首 UE 特例](https://github.com/ming0526288/oi-wireless-ran/commit/2454ac6fea) | `gNB_scheduler_ulsch.c` 的 `pf_ul()` 取消列表首位 UE 无条件拿探测与固定 MCS 9 的特例。 | 消除第一个接入 UE 的代码隐性偏置，让多 UE 在同一门限和同一 MCS 上限下公平对比。 |
| [RFsim 启动同步](https://github.com/ming0526288/oi-wireless-ran/commit/673e2767f5) | `radio/rfsimulator/simulator.c` 用 `pending_sync` 隔离待同步连接，`synchronize_pending_clients()` 等发送突发末尾再激活。 | 解决 TCP 仿真刚连接时 gNB 与 UE 互相等待第一帧采样造成的启动卡死。 |
| [修复重传 RB 记账](https://github.com/ming0526288/oi-wireless-ran/commit/8eab4c7d7c) | `gNB_scheduler_ulsch.c` 的 `allocate_ul_retransmission()` 直接更新 `*n_rb_sched` 的值而非误改指针本身。 | 修复重传占用 RB 未正确从本槽总预算扣除的缺陷，避免后续调度超额或预算错乱（频域分配依据 TS 38.214 V19.5.0 §6.1.2.2）。 |
| [固化 100 MHz 配置与基线](https://github.com/ming0526288/oi-wireless-ran/commit/f101a4841f) / [命令](https://github.com/ming0526288/oi-wireless-ran/commit/e38538b86b) / [记录](https://github.com/ming0526288/oi-wireless-ran/commit/cd33aedfdf) | 新增 `100MHz.gate0.dpdk.conf`（门限 0、UL/DL MCS 上限 9）及配套命令与基础测试记录。 | 固定多 UE 对照试验的公共无线配置。TDD/RACH 字段依据 TS 38.331 V19.4.0 §6.3.2。 |
| [让空闲探测后置](https://github.com/ming0526288/oi-wireless-ran/commit/3de9ad6130) → [命令对齐](https://github.com/ming0526288/oi-wireless-ran/commit/4973fcedf7) | 在 `pf_ul()`、`allocate_minimum_ul_grant()` 与 `find_residual_probe_rbs()` 实现 `residual` 模式：先分配重传、SR 与已知积压，再用剩余 CCE/连续 PRB/名额做空闲探测。 | 原顺序下前两台 UE 的空闲探测把每槽名额占光，导致第三台 UE 在随机接入 Msg4 阶段重传断言退出。后置后三台 UE 顺利并发接入。依据 TS 38.321 V19.4.0 §5.4.1/5.4.4/5.4.5 与 TS 38.214 V19.5.0 §6.1.2。 |
| [独立接入 VRTSIM](https://github.com/ming0526288/oi-wireless-ran/commit/74f1ac38e7) | 新增 `radio/vrtsim/`（`device_init()`、`vrtsim_connect()`、墙钟推进）与共享内存通道及 CMake 开关。 | 建立基于共享内存、按真实墙钟推进的多 UE I/Q 仿真路径，摆脱 TCP 仿真速度波动。 |
| [合并门限 0 与 VRTSIM 支线](https://github.com/ming0526288/oi-wireless-ran/commit/f6221b20ac) | 合并上述调度改动与 VRTSIM 设备，新增 `100MHz.gate0.vrtsim.conf`。 | 让 `100 MHz / 门限 0 / 空闲探测后置` 跑通在 VRTSIM 上。 |
| [修复 I/Q 环与发送队列生命周期](https://github.com/ming0526288/oi-wireless-ran/commit/66ee364d7e) | `shm_td_iq_channel.c` 补全鲁棒互斥与回卷溢出保护；`vrtsim.c` 下行改用单一共享流、上行分流合成；`nr-ue.c` 和 `common_lib.c` 把发射缓冲清零移到乱序队列实际消费之后并处理重同步。 | 解决两项致命仿真 bug：① 共享内存环回卷后读出陈旧采样；② UE 排队的上行样本在被读取前就被提前清零导致基站收到全零（DTX）。 |
| [缩小 PRACH 清零范围](https://github.com/ming0526288/oi-wireless-ran/commit/9a5da56bca) | `nr_prach.c` 的 `generate_nr_prach()` 按 IDFT 与 CP 实际长度局部清零。 | 解决每次清空 2.36 MiB 缓冲耗掉约 317–354 µs、导致实时 1.0 倍速下多 UE 随机接入写入迟到被拒的问题（220 组波形逐字节一致）。该提交即迁移前 `TEST-707/710/711` 所用版本。 |

### 第二阶段：选择性迁入统一主干 `oi-wireless-ran-base`

为了避免“真机用一套源码、仿真用另一套源码”造成实验口径分裂，我将上述参考分支中经过验证的核心修复按提交链依次合入当前 `oi-wireless-ran-base`：

| Git 提交 | 迁入内容与代码改动 | 解决的问题与依据 |
|---|---|---|
| [恢复实物基线](https://github.com/ming0526288/oi-wireless-ran/commit/af45190857) | 还原真实射频读写、UE `RU_write()` 与 RRC/调度原版基线。 | 为选择性迁移立稳已知可通真机的参照（见 [真实USRP](真实USRP.md)）。 |
| [迁入重传 RB 计数](https://github.com/ming0526288/oi-wireless-ran/commit/8e970f2cec) | `allocate_ul_retransmission()` 正确扣减 `*n_rb_sched`。 | 确保发生重传时剩余资源预算准确。 |
| [接入 VRTSIM 模块](https://github.com/ming0526288/oi-wireless-ran/commit/80ef917c7c) | 合入 `radio/vrtsim/`、`common/utils/shm_iq_channel/` 与 CMake 开关。 | 使同一份源码既可编 DPDKRF 跑真机，也可编 VRTSIM 跑多 UE 实时仿真。 |
| [迁入空闲探测后置](https://github.com/ming0526288/oi-wireless-ran/commit/56d0dab3e5) | 合入 `pf_ul()` 的 `residual` 模式（通过 `OAI_RESEARCH_PROBE_POLICY=residual` 开启）与连续 PRB 检查，保留原 `legacy` 为默认。 | 让 `oi-wireless-ran-base` 在开启后置策略后具备三 UE 同时接入能力，同时不破坏原有默认单 UE 行为。 |
| [迁入 PRACH 清零优化](https://github.com/ming0526288/oi-wireless-ran/commit/b5931dd779) | 合入 `nr_prach.c` 局部清零优化。 | 保证 `1.0` 倍速多 UE 实时发起随机接入时不超发送期限。 |
| [校验 PUSCH 目标槽](https://github.com/ming0526288/oi-wireless-ran/commit/ecc2241014) | `nr_ue_pusch_scheduler()` 提交前用 `is_nr_UL_slot()` 校验目标槽方向。 | 拦护真机上出现的非上行槽断言退出（TS 38.213 V19.5.0 §11.1、TS 38.214 V19.5.0 §6.1.2.1）。 |
| [限定发送队列修复在 VRTSIM 客户端启用](https://github.com/ming0526288/oi-wireless-ran/commit/cc5a9b1091) | `vrtsim.c` 的 `device_init()` 启用消费后清零责任，与 `RU_write()`、`writer_write_slot()`、`openair0_write_reorder_clear_context()` 协同并在重同步时重建时间基准。 | 只在 VRTSIM 客户端启用延后清零，避免影响真实 DPDKRF 等其他物理设备队列路径。 |
| [收录验收配置](https://github.com/ming0526288/oi-wireless-ran/commit/9cb691eb4d) | 复制逐字节一致的 `gnb1.sa.band261.fr2.66PRB.5slot.100MHz.gate0.vrtsim.conf`。 | 至此 `oi-wireless-ran-base` 形成可直接复现的统一代码与配置版本（`9cb691eb4d`）。 |

### 关键代码改动对比（GitHub Diff 视图）

下面直接给出 `oi-wireless-ran-base` 四项关键改动的真实源码差异（点击每块右上角可折叠或复制补丁）：

#### （1）修复重传 RB 扣除漏写指针（`8e970f2cec`）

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
```

#### （2）门限 0 空闲探测后置策略 `residual`（`56d0dab3e5` 核心片段）

未收到 SR 且无积压（`B == 0`）的纯空闲探测不再在主循环里直接占满每槽 2 个名额，而是先暂存到 `deferred_probes[]`，等重传、SR 与有数据 UE 调度完毕后再用残余 CCE/连续 PRB 分配：

```diff
diff --git a/openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_ulsch.c b/openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_ulsch.c
--- a/openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_ulsch.c
+++ b/openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_ulsch.c
@@ -1743,6 +1747,36 @@ static int comparator(const void *p, const void *q) {
   return ((UEsched_t*)p)->coef < ((UEsched_t*)q)->coef;
 }
 
+static pthread_once_t ul_probe_policy_once = PTHREAD_ONCE_INIT;
+static bool defer_idle_ul_probes;
+
+static void init_ul_probe_policy(void)
+{
+  const char *policy = getenv("OAI_RESEARCH_PROBE_POLICY");
+  if (policy == NULL)
+    policy = "legacy";
+  AssertFatal(strcmp(policy, "legacy") == 0 || strcmp(policy, "residual") == 0,
+              "OAI_RESEARCH_PROBE_POLICY must be legacy or residual\n");
+  defer_idle_ul_probes = strcmp(policy, "residual") == 0;
+  LOG_I(NR_MAC, "[UL probe] policy=%s\n", policy);
+}
+
+static int find_residual_probe_rbs(const uint16_t *mask, int bwp_size, int min_rb, uint16_t symbols)
+{
+  if (min_rb <= 0 || symbols == 0)
+    return -1;
+
+  // Keep the same end boundary as the original minimum-grant allocator.
+  int consecutive = 0;
+  for (int rb = 0; rb + 1 < bwp_size; rb++) {
+    if ((mask[rb] & symbols) != symbols) {
+      consecutive = 0;
+      continue;
+    }
+    if (++consecutive == min_rb)
+      return rb - min_rb + 1;
+  }
+  return -1;
+}
@@ -1852,103 +1987,13 @@ static void pf_ul(module_id_t module_id,
-    /* Schedule UE on SR or UL inactivity and no data (otherwise, will be scheduled
-     * based on data to transmit) */
+    /* Give an SR its minimum grant immediately. Pure idle probes can wait. */
     if (B == 0 && do_sched) {
-      /* 原本在此直接消耗 CCE、最小 RB 与 remainUEs-- */
+      if (defer_idle_ul_probes && !sched_ctrl->SR) {
+        deferred_probes[deferred_count++] = UE;
+      } else if (allocate_minimum_ul_grant(nrmac, scc, frame, slot, UE, rballoc_mask, &n_rb_sched, false)) {
+        remainUEs--;
+      }
       continue;
     }
@@ -2096,6 +2141,11 @@ static void pf_ul(module_id_t module_id,
     remainUEs--;
     iterator++;
   }
+
+  for (int i = 0; i < deferred_count && remainUEs > 0 && n_rb_sched >= min_rb; ++i) {
+    if (allocate_minimum_ul_grant(nrmac, scc, frame, slot, deferred_probes[i], rballoc_mask, &n_rb_sched, true))
+      remainUEs--;
+  }
 }
```

#### （3）缩小 PRACH 大缓冲清零范围（`b5931dd779`）

```diff
diff --git a/openair1/PHY/NR_UE_TRANSPORT/nr_prach.c b/openair1/PHY/NR_UE_TRANSPORT/nr_prach.c
index 471b2aee38..f902c65f49 100644
--- a/openair1/PHY/NR_UE_TRANSPORT/nr_prach.c
+++ b/openair1/PHY/NR_UE_TRANSPORT/nr_prach.c
@@ -62,8 +62,8 @@ int32_t generate_nr_prach(PHY_VARS_NR_UE *ue, uint8_t gNB_id, int frame, uint8_t
   uint16_t rootSequenceIndex, prach_fmt_id, NCS, preamble_offset = 0;
   const uint16_t *prach_root_sequence_map;
   uint16_t preamble_shift = 0, preamble_index0, n_shift_ra, n_shift_ra_bar, d_start=INT16_MAX, numshift, N_ZC, u, offset, offset2, first_nonzero_root_idx;
-  c16_t prach[(4688 + 4 * 24576) * 2] __attribute__((aligned(32))) = {0};
-  int16_t prachF_tmp[(4688+4*24576)*4*2] __attribute__((aligned(32))) = {0};
+  c16_t prach[(4688 + 4 * 24576) * 2] __attribute__((aligned(32)));
+  int16_t prachF_tmp[(4688+4*24576)*4*2] __attribute__((aligned(32)));
 
   int Ncp = 0;
   int prach_start, prach_sequence_length, i, prach_len, dftlen, mu, kbar, K, n_ra_prb, k, prachStartSymbol, sample_offset_slot;
@@ -382,6 +382,17 @@ int32_t generate_nr_prach(PHY_VARS_NR_UE *ue, uint8_t gNB_id, int frame, uint8_t
     AssertFatal(1==0,"sample rate %f MHz not supported for numerology %d\n", fp->samples_per_subframe / 1000.0, mu);
   }
 
+  // The IDFT reads dftlen complex bins. The time-domain buffer holds the prefix
+  // and at most four repeats for a long preamble or twelve for a short one.
+  const int max_repeats = prach_sequence_length == 0 ? 4 : 12;
+  const size_t time_bytes = (Ncp + max_repeats * dftlen) * sizeof(*prach);
+  memset(prach, 0, min(time_bytes, sizeof(prach)));
+#ifdef PRACH_WRITE_OUTPUT_DEBUG
+  memset(prachF, 0, sizeof(prachF_tmp));
+#else
+  memset(prachF, 0, 2 * dftlen * sizeof(*prachF));
+#endif
+
   #ifdef NR_PRACH_DEBUG
     LOG_I(PHY, "PRACH [UE %d] Ncp %d, dftlen %d \n", Mod_id, Ncp, dftlen);
   #endif
```

#### （4）VRTSIM 客户端发射队列延后清零（`cc5a9b1091`）

```diff
diff --git a/executables/nr-ue.c b/executables/nr-ue.c
index c290a2e733..9332dc0b92 100644
--- a/executables/nr-ue.c
+++ b/executables/nr-ue.c
@@ -474,8 +474,10 @@ static void RU_write(nr_rxtx_thread_data_t *rxtxD, bool sl_tx_action)
   int tmp = openair0_write_reorder(&UE->rfdevice, proc->timestamp_tx, txp, rxtxD->writeBlockSize, fp->nb_antennas_tx, flags);
   AssertFatal(tmp == rxtxD->writeBlockSize, "");
 
-  for (int i = 0; i < fp->nb_antennas_tx; i++)
-    memset(txp[i], 0, rxtxD->writeBlockSize*4);
+  if (!UE->rfdevice.reOrder.writer_clears_samples) {
+    for (int i = 0; i < fp->nb_antennas_tx; i++)
+      memset(txp[i], 0, rxtxD->writeBlockSize * sizeof(int32_t));
+  }
 }
 
 void processSlotTX(void *arg)
diff --git a/radio/COMMON/common_lib.c b/radio/COMMON/common_lib.c
index a8461e40c3..df12db7dc5 100644
--- a/radio/COMMON/common_lib.c
+++ b/radio/COMMON/common_lib.c
@@ -196,6 +196,22 @@ static void writerEnqueue(re_order_t *ctx, openair0_timestamp timestamp, void **
   pthread_mutex_unlock(&ctx->mutex_store);
 }
 
+static void clear_write_samples(void **txp, int nsamps, int nbAnt)
+{
+  for (int i = 0; i < nbAnt; i++)
+    memset(txp[i], 0, nsamps * sizeof(int32_t));
+}
+
+static int writer_write_slot(openair0_device *device, openair0_timestamp timestamp, void **txp, int nsamps, int nbAnt, int flags)
+{
+  int written = nsamps;
+  if (flags || IS_SOFTMODEM_RFSIM)
+    written = device->trx_write_func(device, timestamp, txp, nsamps, nbAnt, flags);
+  if (device->reOrder.writer_clears_samples)
+    clear_write_samples(txp, nsamps, nbAnt);
+  return written;
+}
+
 static void writerProcessWaitingQueue(openair0_device *device)
 {
   bool found = false;
@@ -217,11 +233,8 @@ static void writerProcessWaitingQueue(openair0_device *device)
         ctx->queue[i].active = false;
         pthread_mutex_unlock(&ctx->mutex_store);
         found = true;
-        if (flags || IS_SOFTMODEM_RFSIM) {
-          int wroteSamples = device->trx_write_func(device, timestamp, txp, nsamps, nbAnt, flags);
-          if (wroteSamples != nsamps)
-            LOG_E(HW, "Failed to write to rf\n");
-        }
+        if (writer_write_slot(device, timestamp, txp, nsamps, nbAnt, flags) != nsamps)
+          LOG_E(HW, "Failed to write to rf\n");
         ctx->nextTS += nsamps;
         pthread_mutex_lock(&ctx->mutex_store);
       }
@@ -242,17 +256,19 @@ int openair0_write_reorder(openair0_device *device, openair0_timestamp timestamp
   LOG_D(HW, "received write order ts: %lu, nb samples %d, next ts %luflags %d\n", timestamp, nsamps, timestamp + nsamps, flags);
   if (!ctx->initDone) {
     ctx->nextTS = timestamp;
+    ctx->next_timestamp_valid = true;
     pthread_mutex_init(&ctx->mutex_write, NULL);
     pthread_mutex_init(&ctx->mutex_store, NULL);
     ctx->initDone = true;
   }
   if (pthread_mutex_trylock(&ctx->mutex_write) == 0) {
     // We have the write exclusivity
+    if (ctx->writer_clears_samples && !ctx->next_timestamp_valid) {
+      ctx->nextTS = timestamp;
+      ctx->next_timestamp_valid = true;
+    }
     if (llabs(timestamp - ctx->nextTS) < MAX_GAP) { // We are writing in sequence of the previous write
-      if (flags || IS_SOFTMODEM_RFSIM)
-        wroteSamples = device->trx_write_func(device, timestamp, txp, nsamps, nbAnt, flags);
-      else
-        wroteSamples = nsamps;
+      wroteSamples = writer_write_slot(device, timestamp, txp, nsamps, nbAnt, flags);
       ctx->nextTS += nsamps;
 
     } else {
diff --git a/radio/COMMON/common_lib.h b/radio/COMMON/common_lib.h
index 99920dd78b..8bf4417e83 100644
--- a/radio/COMMON/common_lib.h
+++ b/radio/COMMON/common_lib.h
@@ -397,6 +397,8 @@ typedef struct fhstate_s {
 #define WRITE_QUEUE_SZ 20
 typedef struct {
   bool initDone;
+  bool writer_clears_samples;
+  bool next_timestamp_valid;
   pthread_mutex_t mutex_write;
   pthread_mutex_t mutex_store;
   openair0_timestamp nextTS;
diff --git a/radio/vrtsim/vrtsim.c b/radio/vrtsim/vrtsim.c
index c5a65101ac..58e0273182 100644
--- a/radio/vrtsim/vrtsim.c
+++ b/radio/vrtsim/vrtsim.c
@@ -588,6 +588,7 @@ __attribute__((__visibility__("default"))) int device_init(openair0_device *devi
   device->trx_write_func = vrtsim_write;
   device->trx_read_func = vrtsim_read;
 
+  device->reOrder.writer_clears_samples = vrtsim_state->role == ROLE_CLIENT;
   device->type = RFSIMULATOR;
   device->openair0_cfg = &openair0_cfg[0];
   device->priv = vrtsim_state;
```

---

## 测试结果

以下两组数据均直接采自迁移收敛后的 **`oi-wireless-ran-base`（`9cb691eb4d`）**，运行条件统一为：**VRTSIM `1.0` 倍速、`n261`、`100 MHz`、`120 kHz`、66 PRB、`DDDSU`、PF 门限 `0`、空闲探测后置（`residual`）、MCS 上限 `9`**，按 **UE 1 → UE 3 → UE 2** 顺序接入独立网络命名空间。

### 1. 单 UE、双 UE、三 UE 连通与平均时延（复用 TEST-715）

[TEST-715](https://github.com/ming0526288/oiwireless-latency-analysis/blob/latency-standards-audit/research/latency-analysis/records/tests/TEST-715_base_VRTSIM实时1至3UE.md) 在各个阶段验证注册与独立 TUN 路由后并行发送 56 B ping（每台 20 发 20 收，全部计入均值）：

| 场景 | 发出／收到 | 平均 RTT（ms） | 直观现象 |
|---|---|---:|---|
| 单 UE | UE 1 `20/20` | `1.551` | 单终端畅通，无竞争等待 |
| 双 UE 同时发包 | UE 1、UE 3 各 `20/20` | `1.597` ／ `1.600` | 在“每槽最多 2 个上行名额”上限内，两台刚好各占 1 份，时延几乎不劣化 |
| 三 UE 同时发包 | UE 1、UE 2、UE 3 各 `20/20` | `1.599` ／ **`5.904`** ／ `1.614` | **第三台加入后立即突破 2 名额上限**：UE 2 平均 RTT 突然跳升到近 6 ms，UE 1 和 UE 3 依然保持 ~1.6 ms |

### 2. 三 UE 的 40 包逐包授权时序拆解（新测 TEST-716）

为定位 UE 2 为什么在三台并发时变成 `~6 ms`，[TEST-716](https://github.com/ming0526288/oiwireless-latency-analysis/blob/latency-standards-audit/research/latency-analysis/records/tests/TEST-716_base_VRTSIM实时三UE授权时序.md) 在同一 `9cb691eb4d` 构建上挂载只读 eBPF 探针与四路抓包，三台并行各发送 **40 个 56 B ping**（间隔 50 ms），全部 **120 个请求**均完成内部事件与 TUN/N3 配对（零丢包、零样本剔除）：

| 终端 | 平均 RTT（ms） | 入队后等 UE 接受授权（ms） | 授权后到基站收包（ms） | 最小／最大 RTT（ms） |
|---|---:|---:|---:|---:|
| **UE 1** | `1.656` | `0.082704` | `0.629184` | `1.446` ／ `2.204` |
| **UE 2** | **`6.057`** | **`4.501392`** | `0.656973` | `3.844` ／ `8.050` |
| **UE 3** | `1.551` | `0.028436` | `0.656380` | `1.390` ／ `1.751` |

*（注：当周期内主动探测授权在包入队前就已到达 UE 侧时，“入队后等待”按 `0` 计；例如 UE 1 和 UE 3 的“入队至 gNB 准备授权”均值分别为 `0.007542 ms` 和 `0.000000 ms`，而 UE 2 高达 `4.124356 ms`。全部样本均走周期内槽 0 下发授权、槽 4 发送上行数据。）*

#### 这组数据直接揭示了什么瓶颈？

1. **慢的不是空口发送，而是“根本排不上授权名额”**：一旦拿到授权，UE 2 从取得授权到基站 CRC 成功收包的耗时是 **`0.656973 ms`**，与 UE 1（`0.629184 ms`）、UE 3（`0.656380 ms`）几乎完全相同；**UE 2 多出来的 ~4.4 ms 几乎全部发生在授权之前**。
2. **244 轮授权被另两台占满**：统计 UE 2 这 40 个包在各自获授前的等待区间，分别等过了 3、4、6、7、8、9 个更早的调度轮次（对应 7、6、10、6、2、9 个请求），**合计 244 轮——这 244 轮里每一轮都是 UE 1 和 UE 3 各拿 1 份，UE 2 为 0 份**。整个近 2 秒窗口合计记录到 **3,177 轮授权（6,354 条准备事件）**，其中 3,098 轮给了 UE 1＋UE 3，仅 79 轮给了 UE 1＋UE 2。
3. **跨版本对比与已知边界**：迁移前参考分支 [TEST-711](https://github.com/ming0526288/oiwireless-latency-analysis/blob/latency-standards-audit/research/latency-analysis/records/tests/TEST-711_VRTSIM实时三UE上行授权逐包定位.md) 测得的同样特征是等待 238 轮、入队等授权 `4.395851 ms`（迁移前上行 N3 为 QFI 9，当前 base 上行 N3 为 QFI 0、下行为 QFI 9，均已单独核对并严格保留各自批次）。目前探针未同步采集基站对 UE 2 的 SR/积压状态，但已足以确认 **每槽 2 名额上限＋固定 UE 顺序探测** 是下一步[第五步轻量调度优化](../文献导读/第八步规划_单项优化设计与实现.md)的首要切入点。

> 依据定位：时隙长度与 PUSCH 授权见 TS 38.211 V19.5.0 §4.3.2、TS 38.214 V19.5.0 §6.1.2；SR/BSR 区分见教材 §13.1.1.4–5（本地 PDF 537–539 页）；测量边界参照 *Dissecting 5G New Radio Latency* §III–IV（本地 PDF 2–4 页）。真实单 UE 实物测试见 [真实USRP](真实USRP.md)。
