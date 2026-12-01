# VRTSIM仿真

## 演变过程

我从 `oi-wireless-ran` 的[实物基线](https://github.com/ming0526288/oi-wireless-ran/commit/76a089a934)和[原始目录源码版本](https://github.com/ming0526288/oi-wireless-ran/commit/545dd1fc5d)出发。实物链路由 DPDKRF 连接射频设备。VRTSIM 用主机时钟和共享内存交换 I/Q 采样，倍率 1.0 以实际时间推进。独立参考分支 `oi-wireless-ran-vrtsim-base` 汇合了门限 0 试验和 VRTSIM 设备移植两条支线，随后把整合后的功能选择性迁入 `oi-wireless-ran-base`。

### 先期门限 0 试验与 VRTSIM 独立链路

| Git 步骤 | 改动文件与函数 | 现象、用途及依据 |
|---|---|---|
| [先期外部控制与 RFsim 扩展](https://github.com/ming0526288/oi-wireless-ran/commit/383aa52a31) | `nr-softmodem.c` 启动 `external_ul_mcs_control.c/.h`，`gNB_scheduler_ulsch.c` 将外部值纳入上行 MCS 上限。同时修改 `radio/rfsimulator/simulator.c` 及 DPDK 配置。 | 为调度和低时延试验提供可调条件。外部控制和 RFsim 扩展属于工程实现，MCS 对应 TS 38.214 V19.5.0 §6.1.4。 |
| [串行化 UE 配置](https://github.com/ming0526288/oi-wireless-ran/commit/b46b09c03d) | `config_ue.c` 的 `configure_ss_coreset()` 先构造完整 CORESET 与 SearchSpace 再发布。SIB1 与 CellGroup 更新复用 `mac_IF_mutex`，在 `NR_IF_Module.h` 声明。 | 防止调度线程读到只初始化一半的配置。TS 38.331 V19.4.0 §6.3.2 的 PDCCH-Config、SearchSpace 和 ControlResourceSet 定义字段，互斥属于进程实现。 |
| [修正 FR2 SSB 索引](https://github.com/ming0526288/oi-wireless-ran/commit/f70913920e) | `nr_ue_procedures.c` 的 `nr_ue_decode_mib()` 保留 DM-RS 低 3 位，再与 PBCH 高 3 位按位组合。 | 避免重复解码 MIB 时累加已写入的高位。依据 TS 38.213 V19.5.0 §4.1、TS 38.212 V19.4.0 §7.1.1。 |
| [修正 UL MAC 子头](https://github.com/ming0526288/oi-wireless-ran/commit/48451e0161) | `nr_mac_sdu.h` 按长度取 2 或 3 字节子头并核算剩余容量，`nr_ue_scheduler.c` 的 `fill_mac_sdu()`、`nr_ue_get_sdu()` 接入该处理。 | 准确处理 255/256 字节边界，防止组包长度和实际子头不一致。依据 TS 38.321 V19.4.0 §6.1.2、§6.2.1。 |
| [按配置设置 N3 QFI](https://github.com/ming0526288/oi-wireless-ran/commit/b28aec139f) | `cucp_cuup_handler.c` 的 `e1_bearer_context_setup()` 用该 DRB 的单一 QoS flow QFI 创建 N3 隧道。 | 原路径上行以 0 作标记。参考版改用实际分配的 QFI，并检查单流限制。依据 TS 38.415 V19.1.0 §5.4.2.1、§5.5.2.2 和 §5.5.3.3。 |
| [统一上行探测资格](https://github.com/ming0526288/oi-wireless-ran/commit/a3be3ed8aa) 与 [统一 MCS 上限](https://github.com/ming0526288/oi-wireless-ran/commit/2454ac6fea) | `gNB_scheduler_ulsch.c` 的 `pf_ul()` 取消首 UE 必定有调度资格的特例，随后去掉首 UE 的固定 MCS 9 特例。 | 让各 UE 按同一门限和上限比较，减少列表顺序的附加变量。TS 38.321 V19.4.0 §5.4.1、§5.4.4–5.4.5 和 TS 38.214 V19.5.0 §6.1.4 解释授权、SR、BSR 和 MCS。 |
| [RFsim 启动同步](https://github.com/ming0526288/oi-wireless-ran/commit/673e2767f5) | `radio/rfsimulator/simulator.c` 以 `pending_sync` 隔离待同步连接，`synchronize_pending_clients()` 等发送突发末再激活。 | 处理 TCP 仿真启动时的采样互等。突发边界和超时属于 RFsim 工程实现。 |
| [修复重传 RB 记账](https://github.com/ming0526288/oi-wireless-ran/commit/8eab4c7d7c) | `gNB_scheduler_ulsch.c` 的 `allocate_ul_retransmission()` 修改 `*n_rb_sched` 的值。 | 使后续分配使用扣除重传后的余额，修复原来的指针运算。频域资源分配参考 TS 38.214 V19.5.0 §6.1.2.2，预算是实现内部变量。 |
| [固化 100 MHz 配置](https://github.com/ming0526288/oi-wireless-ran/commit/f101a4841f)、[补启动命令](https://github.com/ming0526288/oi-wireless-ran/commit/e38538b86b) 和 [记录原顺序 ping 基线](https://github.com/ming0526288/oi-wireless-ran/commit/cd33aedfdf) | 新增 `100MHz.gate0.dpdk.conf`、分终端命令说明和对应测试记录。配置设门限 0、UL/DL MCS 上限 9。 | 使后续调度比较使用同一组配置。TDD 和 RACH 字段见 TS 38.331 V19.4.0 §6.3.2，门限和数值属于实验选择。 |
| [让空闲探测后置](https://github.com/ming0526288/oi-wireless-ran/commit/3de9ad6130) 与 [整理命令目录](https://github.com/ming0526288/oi-wireless-ran/commit/4973fcedf7) | 在 `pf_ul()`、`allocate_minimum_ul_grant()` 和 `find_residual_probe_rbs()` 增加后置与剩余连续 PRB 搜索，随后修订命令文档以使用相同仓库。 | 把纯空闲探测交给剩余时频资源、控制信道候选和名额。依据 TS 38.321 V19.4.0 §5.4.1、§5.4.4–5.4.5、TS 38.214 V19.5.0 §6.1.2，优先次序和命令目录属于工程实现。 |
| [独立接入 VRTSIM](https://github.com/ming0526288/oi-wireless-ran/commit/74f1ac38e7) | 从原始目录版本分支，新增 `radio/vrtsim/` 的 `device_init()`、`vrtsim_connect()`、收发和墙钟推进，配套 `shm_td_iq_channel` 与 CMake 开关。 | 在独立共享内存路径上支持多路 UE I/Q，同时从描述文件区分 UE 流。共享内存、描述文件与倍率属于仿真实现。 |
| [合并门限 0 和设备支线](https://github.com/ming0526288/oi-wireless-ran/commit/f6221b20ac) | 以 VRTSIM 设备提交与命令整理提交为两个父节点，合入 UE、gNB、N3 等门限 0 分支改动，新增 `100MHz.gate0.vrtsim.conf`。 | 让同一组调度条件运行在 VRTSIM。按 TS 38.331 V19.4.0 §6.3.2 表达配置，虚拟设备不接实际中频。 |
| [修复 I/Q 环和发送生命周期](https://github.com/ming0526288/oi-wireless-ran/commit/66ee364d7e) | `shm_td_iq_channel.c` 的创建、连接及收发函数按流管理鲁棒互斥和页状态，回卷后拒绝读出旧采样。 `vrtsim.c` 共享一条下行，分别管理多条上行。 `nr-ue.c` 和 `common_lib.c` 将清零移至队列消费后，并处理重同步。 | 解决旧样本回卷重现和待发送指针先被清零的问题。环缓冲、锁、零填充和生命周期属于工程实现。 |
| [缩小 PRACH 清零范围](https://github.com/ming0526288/oi-wireless-ran/commit/9a5da56bca) | `nr_prach.c` 的 `generate_nr_prach()` 按 IDFT 输入和含 CP 的前导实际范围清零。 | 减少多 UE 启动时的 RU 时间压力，220 组波形与能量一致。PRACH 映射见 TS 38.211 V19.5.0 §6.3.3.2。参考分支双 UE、三 UE 的 1.0 证据见 TEST-707、TEST-710 与 TEST-711。 |

### 迁入当前 base

| Git 步骤 | 改动文件与函数 | 现象、用途及依据 |
|---|---|---|
| [恢复实物基线](https://github.com/ming0526288/oi-wireless-ran/commit/af45190857) | 恢复 DPDKRF 读写、UE 的 `RU_write()` 和公共乱序队列，以及 RRC／PRACH 配置、gNB 接收调度的原版路径。 | 为选择性迁移建立已通真机的参照。PRACH 与响应依据 TS 38.211 V19.5.0 §6.3.3.2、TS 38.213 V19.5.0 §8.1–8.2，详见 [真实USRP](真实USRP.md)。 |
| [迁入重传 RB 计数](https://github.com/ming0526288/oi-wireless-ran/commit/8e970f2cec) | `allocate_ul_retransmission()` 扣减实际 RB 余额。 | 重传后资源预算正确，依据同参考支线的 RB 修复。 |
| [接入 VRTSIM 和共享内存](https://github.com/ming0526288/oi-wireless-ran/commit/80ef917c7c) | `radio/CMakeLists.txt`、`radio/vrtsim/` 与 `common/utils/shm_iq_channel/` 接入参考版已修复的共享 I/Q 模块，另加 VRTSIM 基础配置。 | 同一源码可分别构建和加载 VRTSIM 与 DPDKRF。设备选择和共享环属于工程实现。 |
| [迁入空闲探测后置](https://github.com/ming0526288/oi-wireless-ran/commit/56d0dab3e5) | `gNB_scheduler_ulsch.c` 的 `pf_ul()` 与最小授权、剩余 PRB 辅助函数迁入。 `legacy` 保留原优先次序，`residual` 下各 UE 使用配置的 MCS 上限。 | 对齐参考试验的授权顺序，同时保持实物默认启动选择。依据 TS 38.321 V19.4.0 §5.4、TS 38.214 V19.5.0 §6.1.2 和 §6.1.4。 |
| [迁入 PRACH 清零优化](https://github.com/ming0526288/oi-wireless-ran/commit/b5931dd779) | 迁入同一 `nr_prach.c` 波形实现与局部清零。 | 减少发送前导的准备时间，复用参考版等波形核验。依据同参考支线的 PRACH 优化。 |
| [校验 PUSCH 目标槽](https://github.com/ming0526288/oi-wireless-ran/commit/ecc2241014) | `nr_ue_scheduler.c` 的 `nr_ue_pusch_scheduler()` 在提交前检查 TDD 槽方向，错误目标返回失败并记录帧槽与 K2。 | 处理真机出现的目标槽断言。TS 38.213 V19.5.0 §11.1、TS 38.214 V19.5.0 §6.1.2.1。 |
| [限定队列修复在 VRTSIM 客户端启用](https://github.com/ming0526288/oi-wireless-ran/commit/cc5a9b1091) | `vrtsim.c` 的 `device_init()` 设置清零责任。 `RU_write()`、`writer_write_slot()`、`openair0_write_reorder_clear_context()` 共用队列，VRTSIM 客户端消费后清零并重建时间基准。 | 解决仿真中排队样本被提前清零，其他设备沿用既有清零路径。发送缓冲与重同步属于工程实现。 |
| [收录验收用仿真配置](https://github.com/ming0526288/oi-wireless-ran/commit/9cb691eb4d) | 将实际核验过的 `100MHz.gate0.vrtsim.conf` 按字节复制到 base。 | 同一仓库中可复现 100 MHz、120 kHz、DDDSU、66 PRB、门限 0、MCS 上限 9。依据 TS 38.331 V19.4.0 §6.3.2，配置取值和后置开关是实验设置。 |

## 测试结果

### 迁移后连通短测

[TEST-715](https://github.com/ming0526288/oiwireless-latency-analysis/blob/latency-standards-audit/research/latency-analysis/records/tests/TEST-715_base_VRTSIM实时1至3UE.md) 使用 VRTSIM 1.0、门限 0、空闲探测后置，按 UE 1 → UE 3 → UE 2 依次加入，各阶段通过独立 TUN 路由发送 56 B ping。双 UE 和三 UE 在各自阶段并行发包。

| 场景 | 发出／收到 | 平均 RTT（ms） |
|---|---|---:|
| 单 UE | UE 1 20/20 | 1.551 |
| 双 UE | UE 1、UE 3 各 20/20 | 1.597／1.600 |
| 三 UE | UE 1、UE 2、UE 3 各 20/20 | 1.599／5.904／1.614 |

### 迁移后三 UE 的 40 包授权时序

[TEST-716](https://github.com/ming0526288/oiwireless-latency-analysis/blob/latency-standards-audit/research/latency-analysis/records/tests/TEST-716_base_VRTSIM实时三UE授权时序.md) 在 [当前 base 构建](https://github.com/ming0526288/oi-wireless-ran/commit/9cb691eb4d)上按相同无线配置和接入顺序补测。三台各并行发 40 个 56 B ping，间隔 50 ms，各 40/40。探针和四路抓包零丢弃，120 个请求均通过内部事件及 TUN/N3 配对，保留全部样本。

| 终端 | 平均 RTT（ms） | 入队后等 UE 接受授权（ms） | 授权后到基站收包（ms） |
|---|---:|---:|---:|
| UE 1 | 1.656 | 0.082704 | 0.629184 |
| UE 2 | 6.057 | 4.501392 | 0.656973 |
| UE 3 | 1.551 | 0.028436 | 0.656380 |

UE 1、UE 2、UE 3 的最小／最大 RTT（ms）分别为 1.446／2.204、3.844／8.050、1.390／1.751。入队至 gNB 准备授权均值依次为 0.007542、4.124356、0.000000 ms。授权已在入队前准备或接受时，等待记为 0。授权后段从入队与 UE 接受授权的较晚时刻算至成功 CRC。全部样本对应周期内槽 0 发授权、槽 4 发数据。两个分段只覆盖上行内部时序，RTT 还包括其他处理和下行回复。

UE 2 的 40 个请求分别等过 3、4、6、7、8、9 个更早的授权轮次，对应 7、6、10、6、2、9 个请求。合计 **244 轮**，每轮 UE 1 与 UE 3 各得到一份授权，UE 2 未获授权。首请求入队至最后成功 CRC 共有 **3,177 个记录到授权的帧槽**和 **6,354 条准备授权事件**。全窗口中，3,098 轮由 UE 1 和 UE 3 各得一份，79 轮由 UE 1 和 UE 2 各得一份。244 轮是这段窗口中 UE 2 的等待区间，全部 3,177 轮的逐轮归属保存在 TEST-716 的本地核验产物。分段数据将 UE 2 的额外时延定位在授权前。现有记录未同步采集基站对 UE 2 的 SR 和积压状态，尚不足以确认其在这些轮次已经满足调度条件。

迁移前 [TEST-711](https://github.com/ming0526288/oiwireless-latency-analysis/blob/latency-standards-audit/research/latency-analysis/records/tests/TEST-711_VRTSIM实时三UE上行授权逐包定位.md) 的 238 轮来自参考分支，UE 2 入队等授权均值为 4.395851 ms。两轮均显示主要差异在授权前。迁移前 N3 双向 QFI 为 9，本轮抓包确认上行 QFI 0、下行 QFI 9。上行变化与当前 base 的 `e1_bearer_context_setup()` 保留原标记一致。分析显式传入上行 QFI 0 后完成其余配对检查。两次测量各自保留，QFI 差异也纳入跨版本解释边界。

时隙与 PUSCH 授权依据分别见 TS 38.211 V19.5.0 §4.3.2、TS 38.214 V19.5.0 §6.1.2。SR 与 BSR 的区别见《5G 移动通信系统设计与标准详解》§13.1.1.4–5（本地 PDF 537–539 页），业务 RTT 边界参照《Dissecting 5G New Radio Latency》§III–IV（本地 PDF 2–4 页）。本轮结论适用于指定 VRTSIM 短测，实物短测见 [真实USRP](真实USRP.md)。
