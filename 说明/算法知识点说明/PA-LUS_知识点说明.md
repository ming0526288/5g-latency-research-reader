# PA-LUS 算法深度说明

> **本页定位（一页读透，无需跳转其他页面）**：本页是面向 5G 通信零基础与论文答辩的 **PA-LUS（面向纯标准 BSR 的工业多用户 5G NR 主动自适应轻量化上行调度）完整知识库**，与本地完整版 Word 说明书内容严格同步。**零基础 5G 入门、历代算法缺陷对比、PA-LUS 完整英文原文与逐段中文精解、全部 10 条公式手把手代数字算一遍、9 张高清图解、12 方案全景表、18 项无线参数 + 22 项算法参数“为什么这么设”溯源与敏感性手册、8 道答辩必考问答、16 篇文献中文导读以及 57 词 A–Z 终极词典全部集成在本页**。直接利用右侧**本页目录**即可一键定位到任意小节，全程无需跳出当前页面。

**阅读速览与数据核验声明**

| 核心项 | 核验说明与范围声明 |
| --- | --- |
| **核心算法** | **PA-LUS**（APP 到达感知主动探测 + BIP 积压隔离保护），衍生三档：`PA-LUS` / `PA-LUS-Guard` / `PA-LUS-Budget` |
| **实测底座** | OpenAirInterface（OAI）+ VRTSIM 1.0 全栈测试床；12 组算法 × 3 轮同种子配对 = 36 个有效正式运行轮（另含 3 轮 `No-Probe` 及诊断留档） |
| **标准与边界** | 严格区分 **3GPP 国际标准铁律**（TS 22.104 / 23.501 / 29.281 / 38.104 / 38.211 / 38.213 / 38.214 / 38.300 / 38.321 / 38.322 / 38.331 本地原包）、**16 篇核验文献与教材**、**OAI 源码约束** 与 **本文非 3GPP 工程选择与仿真验证边界** |
| **推荐读法** | 零基础读者从第一篇顺着读到第四篇；准备组会或答辩时，用右侧目录直奔**第二篇（旧算法为什么不行）**、**4.3 节（22 个参数为什么这么设）** 与 **4.4 节（8 道灵魂拷问标准回答）**；遇到任何生词直接点右侧 **4.6 节（57 词 A–Z 大词典）** |

---

## 第一篇 零基础 5G 通信与上行调度全景入门

> **本篇导读**：本篇专为“只懂一点基础通信、想把整篇论文从头到尾彻底看明白”的读者编写。先用生活类比和具体数字打通 5G 物理层、协议栈、上行授权与时延统计的全部底座概念，再去读第三篇论文原文时，你会发现每一个英文缩写和公式都变得直白清晰。

### 1.1 用“工厂快递收发站”听懂整篇论文在解决什么问题

想象一个高度自动化的智能汽车组装工厂车间：车间顶部只有 **1 座 5G 基站（gNB**），可以把它看作整个车间的“唯一总调度员兼高速公路收费站”；车间里同时有 **3 台无线终端（UE，User Equipment**） 在不停地通过无线电波向基站和后台服务器上传数据（从终端发往基站的方向叫**上行 Uplink，缩写 UL**；从基站发回终端的方向叫**下行 Downlink，缩写 DL**）。

> **【核心场景类比】三台性格完全不同的“卡车”共用一条窄公路**
>
> **1. UE 1（机器视觉摄像头大包流）= 巨型重卡车**：每隔 **1.5 ms** 就要发一车 **1200 字节（B**） 的高清工业相机图像数据，持续速率高达 **6.40 Mbps**（每秒约 667 个大包）。它像一辆源源不断开进高速的巨型大货车，对吞吐量（总运货量）要求很高，不能丢货，但单趟晚到十几二十毫秒通常还能接受。
>
> **2. UE 2（工业机械臂控制小包流，本文核心主角！）= 急救小轿车**：每隔 **4 ms**（允许 ±0.2 ms 轻微波动）发一个小控制包，载荷只有 **128 B**，总速率仅 **0.256 Mbps**（还不到 UE 1 的 1/25）。但它极其娇贵：机械臂每隔 4 ms 就要完成一次“上报位置 → 边缘服务器算控制指令 → 收到回包执行动作”的闭环！只要往返总时间超过 **4 ms**（更理想的是 **≤ 2 ms**），机械臂控制精度就会抖动甚至触发急停保护。
>
> **3. UE 3（传感器事件触发突发流）= 偶尔出动的消防报警车**：“稀疏事件”指触发上报的事情发生得比较少（例如温度传感器发现温度越过阈值时，才发一条简短告警；“稀疏”说的是发包频率低，“小包”说的是载荷仅 64 B）。平时安静，平均每隔 **20 ms**（随机波动 ±5 ms）才突然发一个 **64 B** 的极小告警/状态包，总速率仅 **0.0256 Mbps**。平时不需要总占车道，但真有事发包时也不能被饿死、等上好几十毫秒。

**表 1-1  本文冻结的三终端异构工业业务负载档案（全部 12 组算法统一在此场景下同台竞技）**

| 终端编号 | 工业角色类比 | 应用层单包大小 | 发包周期（间隔） | 平均上行速率 | 核心痛点与指标诉求 |
| --- | --- | --- | --- | --- | --- |
| **UE 1** | 工业多目视觉回传；（大吞吐重卡） | 1200 B；（回包 64 B） | 1.5 ms；（约 667 包/秒） | 6.40 Mbps | 吞吐量必须无损维持 6.40 Mbps，不能因照顾小包而丢包或断流 |
| **UE 2**；（核心主角） | 机械臂闭环运动控制；（周期急救车） | 128 B；（加协议头约 164 B） | 4 ± 0.2 ms；（约 250 包/秒） | 0.256 Mbps | 要求极速低时延：核心盯住 **≤ 4 ms 达标率**、 **≤ 2 ms 极速达标率** 与 **上行 P99 尾时延** |
| **UE 3** | 稀疏事件触发传感器；（偶尔告警车） | 64 B；（加协议头约 96 B） | 20 ± 5 ms；（约 50 包/秒） | 0.0256 Mbps | 平时占空比极低，不能被大包或高频控制流拖垮导致 P99 飙升 |

> 说明：三类业务载荷与发包间隔属于本文为复现工业柔性装配混流场景设定的研究受控负载，非 3GPP 标准强制业务模型；回包采用非对称短回复（UE 1/2/3 下行回复载荷分别为 64/128/64 B），以聚焦上行竞争瓶颈。

看到这里你一定有个直觉疑问：**UE 2 的包只有 128 字节，这么小的一丁点数据，为什么在 5G 这么快的高速公路上竟然会卡上好几毫秒甚至几十毫秒**？ 这正是整篇论文从头到尾要抽丝剥茧解决的终极谜题。先把答案提前剧透给你，后面你会看到所有数学和实验如何一步步把这三把“锁”打开：

- **第一把锁（基站是个“睁眼瞎”+ 排座偏心**）：5G 上行不是终端想发就能发，必须等基站发“通行证（上行授权 Grant）”。新包刚到 UE 2 时，基站根本看不见！原版 OAI 基站虽会利用空闲名额盲发“试探通行证（主动探测）”，却按固定名单顺序（先给排前面的 UE 1 发），把中间的 UE 2 活活饿死，4 ms 达标率只有惨淡的 **28.9%**！
- **第二把锁（大货车占满全部车道 + 小通行证装不下 128 B 包**）：就算把试探通行证改成了公平轮流发，每当 UE 1 视觉大货车上路时，原版基站直接把整条 **66 车道（66 PRB**） 全划给 UE 1，导致同时间虽然还剩 1 个通行证名额，却 0 车道可用！更致命的是，原版试探通行证宽度写死为 **5 车道（5 PRB**），一次只能装 **118–123 字节**，而 UE 2 的 128 字节包穿上协议外衣后有 **约 164 字节**——硬生生被剪成两半、分两次发！不但把 ≤ 2 ms 的极速大门焊死（达标率不足 **2%**），还把基站原本想学的 4 ms 周期骗成了 2 ms（32 槽腰斩成 15 槽）！
- **第三把锁（紧挨大货车被尾气熏翻**）：就算给大货车强行收窄车道腾出空位，如果把 UE 2 小车紧贴着 UE 1 大货车的低频车道边缘塞进去，一旦大货车遇到瞬时无线抖动/丢包（DTX），紧邻的 UE 2 就会跟着出现大量“基站没检出有效传输块（无 TB 漏检）”故障（飙升至 **134–227 次**），还把 UE 3 尾时延拖垮到近 **30 ms**！

**本文提出的 PA-LUS 算法（主动自适应轻量化上行调度器**），就是完全不改手机/终端硬件和固件（严格遵守 3GPP 纯标准协议），只在基站侧用不到 **11.5 微秒**（0.0115 毫秒）的极速算法，一口气把这三把锁全部打开！

### 1.2 5G 物理层时间轴与频率轴：从 120 kHz 到 66 PRB 彻底讲透

很多初学者一看论文里蹦出“FR2 n261、100 MHz、120 kHz SCS、μ=3、0.125 ms 时隙、DDDSU、66 PRB、G=2”就头大。其实 5G 无线空口就只有两个维度：**横向是时间（什么时候能发），纵向是频率（给你多宽的车道**）。下面逐个拆解：

#### 1.2.1 时间轴：帧、子帧、时隙（Slot）与 OFDM 符号

根据 **3GPP TS 38.211 V19.5.0 §4.2 与 §4.3.2（表 4.3.2-1**） 以及教材《5G 移动通信系统设计与标准详解》（本地 PDF 第 77–80 页），5G NR 的时间像钟表刻度一样分四级切分：

- **无线帧（Radio Frame**）：永远固定 **10 ms**，编号 SFN 从 0 到 1023 循环（共 1024 帧，周期 10.24 秒）。
- **子帧（Subframe**）：1 帧固定切成 10 个子帧，每个子帧固定 **1 ms**。
- **时隙（Slot）与子载波间隔（SCS，参数集 μ**）：这是 5G 比 4G 灵活的地方！4G 子载波间隔写死为 15 kHz（每 1 ms 只有 1 个时隙），而 5G 允许按 $15 \times 2^\mu\text{ kHz}$ 缩放。本文使用毫米波高频段 **FR2 n261（27.5–28.35 GHz**），采用参数集 $\mu = 3$、子载波间隔 SCS = 120 kHz（TS 38.104 V20.1.0 表 5.3.2-2 允许 FR2 n261 使用 60 kHz 或 120 kHz）。于是每 1 ms 子帧被切成 $2^3 = 8$ 个时隙，**每个时隙只有 $1 / 8 = 0.125\text{ ms}$（125 微秒**）！每 10 ms 无线帧里共有 **80 个时隙**。这也是为什么后文反复强调“调度器 CPU 必须远低于 125 µs”——因为每 125 微秒基站就要完成一次排班！
- **OFDM 符号（Symbol**）：在正常循环前缀（Normal CP，TS 38.211 表 4.3.2-1）下，每个时隙固定包含 **14 个 OFDM 符号**（你可以把 1 个时隙看作 1 节车厢，里面有 14 排座位，每排座位持续约 8.9 微秒）。

#### 1.2.2 TDD 时分双工与非对称 DDDSU 帧结构

在本文使用的 **TDD（时分双工，Time Division Duplex**） 模式下，上行和下行共用同一段 100 MHz 频谱（中心频率 **27.54756 GHz**，有效资源栅格 **95.04 MHz**，参考起点 Point A 为 **27.50004 GHz**，SSB 参考点 **27.55056 GHz**），靠“错开时间”来区分谁在说话：某个时隙只给基站发下行（记作 **D**），某个时隙只给终端发上行（记作 **U**），中间夹一个混合过渡时隙（记作 **S**，用来给射频硬件留出收发切换的保护间隔）。

本文实验床沿用 OAI 毫米波经典非对称配置 DDDSU（即每 5 个时隙 = 0.625 ms 构成一个循环周期：3 个完整下行槽 D + 1 个混合槽 S + 1 个完整上行槽 U；其中混合槽 S 包含 6 个下行符号 D、4 个灵活保护符号 F 和 4 个上行符号 U，简写 6D4F4U）。注意：TS 38.213 V19.5.0 §11.1 与 TS 38.331 V19.4.0 §6.3.2 定义了周期与符号字段规则，但 3:1（DDDSU）和 6D4F4U 属于 OAI 既定工程配置选择，非 3GPP 唯一强制配比。

> **【秒懂关键数字】为什么 DDDSU 下上行机会如此金贵？**
>
> 算一笔极简单的账：1 个 DDDSU 周期 = 5 个时隙 × 0.125 ms = **0.625 ms**。在这 0.625 ms 里，只有 **1 个完整上行槽 U** 能用来稳稳地发上行数据（即每秒总共只有 1600 个完整上行槽）。
>
> 再看 UE 2 机械臂控制包的发包周期：**4 ms ÷ 0.125 ms/槽 = 32 个时隙**（约 6.4 个 DDDSU 周期）。如果 UE 2 错过了一个完整上行槽，单单等下一个完整上行槽就要白白多花 **0.625 ms**；如果连错两三轮，加上处理与下行回包，4 ms 的红线瞬间就破了！

#### 1.2.3 频率轴：PRB（物理资源块）与“名额 G=2”这两本不同的账

在频率维度，5G 把带宽切成一个个标准宽度的小块，叫做 **PRB（Physical Resource Block，物理资源块**）。根据 **TS 38.211 V19.5.0 §4.4.4**，1 个 PRB 在频域上固定占 **12 个连续子载波**。在 120 kHz 子载波间隔下，1 个 PRB 宽 $12 \times 120\text{ kHz} = 1.44\text{ MHz}$；在 100 MHz 信道带宽下，依据 **TS 38.104 V20.1.0 表 5.3.2-2**，最大可用 PRB 数恰好是 **66 个 PRB**（$66 \times 1.44\text{ MHz} = 95.04\text{ MHz}$，余下约 4.96 MHz 作为信道两侧保护带）。这 66 个 PRB 编号为 **RB 0 到 RB 65**。

理解这篇论文最关键的认知之一，是要分清基站发上行资源时的**两本完全独立的账**：

- **第一本账：授权名额（Grant Seats，记作 $G$ = 2**）——这取决于基站物理下行控制信道（PDCCH）的 CCE 控制单元容量和 OAI 调度器设计。你可以理解为“这个收费站每轮最多只允许放行 **2 辆车** 同时进高速”（3 台终端同时想发时，必然至少有 1 台本轮拿不到名额）。
- **第二本账：频域车道宽度（66 个连续 PRB**）——每辆拿到名额的车，还必须分配到一段**连续的 PRB 车道**（3GPP Type 1 频域分配，TS 38.214 §6.1.2.2.2）才能把数据装上去。如果第 1 辆车（UE 1 视觉大包）把全部 66 条车道（RB 0–65）全占光了，哪怕收费站手里还攥着第 2 张通行证名额，第 2 辆车也没车道可走——这就是论文里反复痛批的“**单终端满带宽占槽效应**”！

![图 1-1  单上行时隙 66 PRB 频谱车道分配对比：从“原版满宽占槽”到“PA-LUS 55+2+8+1 黄金频谱布局”](../插图/PA-LUS_图1-1_66PRB频谱车道对比.png)

### 1.3 MCS 9、TBS 与“为什么 5 PRB 装不下 128 B 控制包”手把手算一遍

有了车道（PRB），那 5 条车道到底能装多少字节（B）的货物？这由两个核心概念决定：**MCS（调制与编码方案**） 和 **TBS（传输块大小，Transport Block Size**）。

- **MCS（Modulation and Coding Scheme**）：决定了无线电波“每单位格子里塞多少比特”以及“加多少防错冗余”。MCS 越高（如 64QAM/256QAM），单车道装得越多，但越怕噪声；MCS 越低（如 QPSK），抗干扰越稳，但单车道装得少。本文受控实验将上行 MCS 上限固定为 MCS 9（对应 TS 38.214 V19.5.0 表 5.1.3.1-1 中的 QPSK 调制、调制阶数 $Q_m$ = 2 bit/符号、目标码率 $R_c$ = 679 / 1024 ≈ 0.663），属于保障工业高可靠通信并剥离自适应信道波动的实验工作点选择。
- **TBS（Transport Block Size**）：基站分配了多少个 PRB、占几个符号、用什么 MCS，就能通过 **TS 38.214 V19.5.0 §6.1.4.2** 的标准公式查表算出这一次授权物理层最多能装多少字节的 MAC 传输块，这就是 TBS。

> **【手把手代数字算一遍】为什么 128 B 的控制包会被 5 PRB 剪成两半，而 8 PRB 刚好一槽装完？**
>
> **第一步：算一算 128 B 的应用数据包“穿上协议外衣”后到底有多胖**！
> 应用程序生成 128 B 控制数据（含 16 B 测量头）后，从上到下穿过 5G 协议栈每一层都要套上一层信封（协议头）：
> • 应用载荷 = **128 B**
> • + UDP 传输层头（8 B）+ IPv4 网络层头（20 B）= **156 B**
> • + SDAP 头（1 B，TS 37.324）+ PDCP 头（2 B，TS 38.323）+ RLC AM 头（2–3 B，TS 38.322）+ MAC 子头（2–3 B，TS 38.321）≈ **+8 B**
> • **总计：真正交给物理层空口发送的整包体积 ≈ 164 B**！（若同时捎带 BSR 报告还要再加 2–4 B）
>
> **第二步：按 TS 38.214 §6.1.4.2 算一算 MCS 9 下 5 PRB 与 8 PRB 的箱子容量（TBS**）！
> 每个 PRB 含 12 个子载波，单个完整上行槽含 14 个符号（扣除 1 个解调参考信号 DMRS 符号及控制开销，有效数据资源粒子约 $N'_{\mathrm{RE}} \approx 132\text{–}138$ 个/PRB），单流传输 $v=1$，MCS 9 下 $Q_m=2, R_c=679/1024$：
> • **旧版固定 5 PRB 探测**：$N_{\mathrm{info}} \approx 5 \times 138 \times 2 \times (679/1024) \approx 915\text{ bit} \approx 114\text{–}123\text{ B}$ → 量化后 **TBS ≈ 118–123 B**！
> **惨剧发生**：箱子只有 123 B，货物有 164 B，**差了 41 字节装不下**！ RLC 层被迫把这一个控制包硬剪成两半：第 1 槽发前 ~120 B，再等基站重新调度下一轮发残余 ~44 B！
> • **本文 PA-LUS 自适应 8 PRB 探测**：$N_{\mathrm{info}} \approx 8 \times 138 \times 2 \times (679/1024) \approx 1464\text{ bit} \approx 183\text{–}193\text{ B}$ → 量化后 **TBS ≈ 193 B**！
> **完美一槽装完**：193 B > 164 B，还留有约 29 B 富余应对头波动与控制信令，**一次发送、零拆包、直接直通核心网**！
>
> **顺便看一眼 UE 3（64 B 稀疏小包**）：64 B + 28 B (UDP/IP) + 4~8 B (5G 协议头) ≈ **96–100 B** < 123 B，所以 **5 PRB 就完全装得下**！ 这就是为什么 PA-LUS 不需要写死任何编号，靠载荷大小自动就能把 UE 1/2/3 分化成 **5 / 8 / 5 PRB**！

![图 1-2  120 kHz DDDSU 时隙下三种上行授权对比：（a）传统 SR 握手；（b）固定 5 PRB 隐蔽拆两段；（c）PA-LUS 8 PRB 一槽直发](../插图/PA-LUS_图1-2_上行授权时序对比.png)

### 1.4 一个数据包的一生：SR / BSR / DCI / k₂ / HARQ / DTX 与四边界平台

为了看懂论文里的测量架构和调度机制，我们跟着 UE 2 发出的一个 128 B 控制包，从出生到收到回复完整走一遍全流程：

- **第 1 步（App 发包，时刻 $t_0$ → 虚拟网卡 TUN**）：运行在独立 Linux 网络命名空间（netns，用来把三台 UE 的网卡和路由彻底隔离，防止同一台主机上数据包走本地环回抄近道）里的测试客户端发出一个带 16 B 测量头的 UDP 包，进入 UE 的虚拟隧道网卡（TUN），正式踏入 5G 协议栈。
- **第 2 步（传统按需流程：举手 SR → 发证 DCI → 准备 k₂=4 → 空口 PUSCH**）：如果基站没有提前给 UE 2 预发“试探通行证”，数据包就只能先在终端 RLC 缓存里干等。终端必须等到下一个可用的物理上行控制信道（**PUCCH**），向基站发一个只有 1 比特的 **SR（Scheduling Request，调度请求，TS 38.321 §5.4.4**），大喊“我有货要发！”；基站解码 SR 后，在下一个下行槽通过物理下行控制信道（**PDCCH**）下发 **DCI（Downlink Control Information，下行控制信息**），告知终端“准许你在 4 个时隙之后（即上行调度偏移 **k₂ = 4 槽 = 0.5 ms**，TS 38.214 §6.1.2.1）在某某 PRB 上发车”；终端花 0.5 ms 完成编码组包后，才终于在物理上行共享信道（**PUSCH**）把数据发出去！这一套“举手→等回复→准备→发车”的折腾，加上对齐每 0.625 ms 才出现一次的完整上行槽，轻轻松松吃掉 **1.7–5.6 ms**！
- **第 3 步（标准 BSR 报库存**）：如果一次没发完，终端会在发送的数据包里顺带夹带一个 **BSR（Buffer Status Report，缓存状态报告，TS 38.321 §5.4.5**），告诉基站“我某个逻辑信道组（LCG）里大概还剩多少字节没发”。**极其重要的一点**：**3GPP 标准 BSR 只报“还剩多少字节（数量）”，根本不报“最老的包已经等了多久（队首等待时间 HOL**）”！（注：虽然 3GPP Release 19 在 TS 38.321 §5.4.9 新增了延迟状态报告 DSR，但目前商用终端普遍不支持，且本实验所有 PA-LUS 方案全程严格关闭私有 HOL 扩展，只用最基础的标准 SR/BSR！）
- **第 4 步（HARQ 重传与 DTX/无 TB 漏检**）：物理层空口发送并非 100% 永远成功。若基站收到信号但 CRC 校验出错，会触发物理层极速重传 **HARQ（混合自动重传请求**）；若基站明明发了授权，但在对应时隙上行接收解码路径根本没检出有效传输块（可能是信号受干扰湮没或终端来不及发），这就记作一次 **DTX（不连续发射）/ 无 TB 漏检（符号 $N_i^{\mathrm{miss}}$**）。连续 10 次上行 PUSCH DTX 在 OAI 中甚至会触发链路失步、直接停止调度！
- **第 5 步（核心网 N3 GTP-U 隧道与下行回包 $t_3$**）：基站解码完成后，经 RLC AM（确认模式，丢包会重组重传，TS 38.322）、PDCP、SDAP（本文承载配置为 **5QI 9 / 优先级 Priority 90 / 时延预算 PDB 300 ms**，TS 23.501 表 5.7.4-1）还原出 IP 包，套上 **GTP-U 隧道头（UDP 2152 端口，TS 29.281**） 通过 **N3 接口** 发往 5G 核心网用户面网元（**UPF**），再到达 UDP 回复服务端；服务端原样（或按 64/128/64 B）回发下行包，经基站下行调度传回终端，在终端客户端收到时记作时刻 **$t_3$**。

![图 1-3  本文 OAI + VRTSIM 1.0 多终端全栈测试床与四边界同钟逐包测量架构](../插图/PA-LUS_图1-3_测试床与四边界架构.png)

> **【平台名词一次搞懂】什么是 OAI、VRTSIM 1.0 与 eBPF 非侵入探针？**
>
> • **OAI（OpenAirInterface**）：全球最知名的开源真实 5G 全栈协议软件（用 C 语言编写），包含完整的真实基站（gNB）和终端（nrUE）物理层、MAC、RLC、PDCP、SDAP、RRC 协议栈代码，不是“纸上谈兵”的理想数学仿真器。
>
> • **VRTSIM 1.0（Virtual Real-Time Radio Simulator**）：多终端共享内存实时射频仿真器。它用本机高速共享内存模拟真实无线电波传播（以 1.0 倍真实物理时间流速运行，1 秒仿真严格等于 1 秒现实时间），把 1 个基站和 3 台终端的 I/Q 波形实时连起来，并把基站、VRTSIM、3 台终端、核心网严格绑在不同 CPU 核上互不抢占，既保留了真实 OAI 完整协议栈行为，又实现了完全可控、可重复的同种子配对实验。
>
> • **eBPF 非侵入式调度探针**：运行在独立 CPU 核（CPU 0）上的 Linux 内核级只读观测技术。它就像给基站调度函数装了一台“高速透明摄像机”，在不改动调度逻辑、零丢失探针事件的前提下，实时拍下每次调度花了多少微秒 CPU、发了多少次空探测、触发了多少次 PRB 收口和无 TB 漏检！

### 1.5 论文里所有评价指标一眼看懂（看懂表格和图不再发懵）

**表 1-2  论文核心评价指标白话含义、计算口径与阅读技巧**

| 指标名称 | 大白话含义与数学口径 | 越__越好？ | 初学者最容易踩的坑 |
| --- | --- | --- | --- |
| **RTT**；（端到端往返时延） | 客户端发包 $t_0$ 到收到回复 $t_3$ 的完整来回总耗时（含上行 UL + 核心网 + 下行 DL） | 越小越好 | 不能拿 RTT 冒充纯上行时延！本文用四边界抓包把 UL（TUN→N3）和 DL（N3→TUN）严格切开 |
| **UL 均值**；（上行单向均值） | 全部有效包上行段（TUN→N3）耗时的算术平均值 | 越小越好 | 均值只反映“平时表现”，少数极慢的拖尾包会被平均掉，必须配合 P99 一起看 |
| **UL P99 / DL P99 / RTT P99**；（99 百分位尾时延） | 把 28 秒里所有包从快到慢排队，排在第 99% 位置那个慢包的耗时（意味着 99% 的包比它快，只有最慢 1% 比它慢） | 越小越好 | **铁律：均值可以直接相加（UL 均值 + DL 均值 ≈ RTT 均值），但 P99 绝对不能直接相加**！ 因为上行最慢的那 1% 和下行最慢的那 1% 不一定是同一个包 |
| **≤ 4 ms / ≤ 2 ms 达标率** | 在 2–30 s 稳态窗内，所有实发包中端到端 RTT ≤ 4 ms（常规控制闭环）或 ≤ 2 ms（亚周期极速档）的百分比 | 越高越好 | 分母严格按“实发包总数”算，未回复/丢失包直接算不达标，绝不靠删慢包刷分 |
| **> 8 ms 慢包占比** | 往返耗时超过 2 个完整控制周期（> 8 ms）的严重迟到包占比 | 越低越好 | 衡量机械臂会不会出现连续两拍丢控制指令的风险 |
| **均值 ± 样本 SD** | 完全相同条件下跑 3 轮独立配对实验（不同随机发包抖动序列）的均值 ± 样本标准差 | SD 越小越稳 | 比如 `18.62 ± 1.05 ms` 比 `18.17 ± 12.41 ms` 稳健得多——后者波动太大，工业现场不敢用 |
| **ECDF 曲线**；（经验累积分布函数） | 横轴是时延（ms），纵轴是“有多少比例的包快于该时延”（0 到 1.0） | 曲线越靠**左上角**越好 | 看图 3(b) 时，曲线在横轴 2 ms 处爬得越高，说明 ≤ 2 ms 的包越多！ |
| **帕累托前沿**；（Pareto Frontier） | 在“空探测开销（横轴，越少越好）”与“时延 P99（纵轴，越低越好）”二维图里，连起所有不被别人全面碾压的最优折中点 | 越靠**左下角**越好 | 没有一个参数能在所有指标同时拿第一，帕累托前沿帮你按工厂需求挑最优工作点 |
| **空探测次数**；（Blind Probes） | 28 秒内基站趁名额有剩余主动盲发给无 BSR 终端的试探授权总次数 | 适度偏低更省频谱 | 0 次探测会慢死（No-Probe 仅 27.8%），太多又占 PDCCH；讲究“花在刀刃上” |
| **无 TB 漏检**；（$N_i^{\mathrm{miss}}$） | 基站发了授权却在接收端没检出有效传输块的次数（含空探测没人发及 DTX 漏检） | 越少越健康 | 空探测本身可能没人发，但紧邻频域干扰会让 UE 2 的漏检飙到 227 次，DTX 冷却可压至 56 次 |
| **调度 CPU 均值 / P99** | 每轮上行主调度函数在通用 CPU 上实际消耗的微秒数（含 eBPF 探针开销） | 必须远低于 **125 µs** | 120 kHz 下每槽只有 125 µs，PA-LUS 均值仅 11.2–11.5 µs（< 10%），留有 > 83% 安全余量 |

---

## 第二篇 以前的算法为什么不行？PA-LUS 到底好在哪？

> **本篇导读**：读懂一篇好论文的核心，不是背诵它的公式，而是彻底明白：前人已经想过哪些办法？把那些成熟算法直接搬进我们的 5G 工业多终端场景里，为什么一个接一个栽了跟头？我们自己又是怎么从第 1 代、第 2 代甚至一次“负向踩坑实验”里一步步逼出 PA-LUS 终极方案的？

### 2.1 工业界现有方案为什么在本文场景行不通？

如果你去问通信工程师：“5G 上行发 SR 握手太慢怎么办？”十个人里有八个会脱口而出：“用 **配置授权（CG，Configured Grant**） 啊！或者上设备商的工业低时延特性包！”听起来很有道理，但在我们这套 120 kHz DDDSU 多终端异构场景里，一算细账立刻就会露馅。

#### 2.1.1 3GPP 静态配置授权（CG Type 1 / Type 2）的两大死穴

依据 **3GPP TS 38.321 V19.4.0 §5.4.1 / §5.8.2** 与 **TS 38.331 V19.4.0 §6.3.2（`ConfiguredGrantConfig`**），配置授权（CG）就像“包月固定班车”：基站提前给某台终端买好周期性的上行车票（Type 1 由 RRC 一次性配好永久生效；Type 2 由 RRC 配参数、再由 PDCCH DCI 激活/去激活），到点终端不用发 SR 就能直接发包。它听起来完美，却撞上了两大硬墙：

> **【算账实锤】为什么静态 CG 装不下我们的三台异构终端？**
>
> **死穴一：单槽只有 2 个名额，静态包车根本排不开**！
> 在本文 120 kHz DDDSU 网格下，完整上行槽每 **0.625 ms** 才来一次，且每槽最多只有 **$G$ = 2 个授权名额**。如果我们想用最短周期（0.625 ms）给三台终端都配上静态 CG 保证“来包即发”，那每个完整上行槽就需要 **3 份静态名额 > 2 份物理上限**，直接爆表无法配置！如果把 CG 周期拉长到 2 ms 或 4 ms 靠错开相位强行塞进去，一旦某台终端像 UE 1 那样突然要发大包重传或发生碰撞，可用间隔甚至被迫退到 10 ms / 20 ms，彻底丧失 4 ms 控制能力。
>
> **死穴二：业务抖动 + 载荷悬殊，静态预留不是“空跑浪费”就是“错位干等**”！
> 真实工业流量不是机械节拍器：UE 2 周期是 **4 ± 0.2 ms**（会左右漂移），UE 3 是 **20 ± 5 ms**（随机突发）。静态 CG 车次写死在固定时隙上——包早到 0.1 ms 还好，只要包晚到 0.05 ms 错过这班静态车，就得死等整整下一个 4 ms 周期！而为了防错过把静态班车排密，又会让绝大多数预留 PRB 空跑浪费（UE 3 每 20 ms 才发 1 个 64 B 包，静态预留 95% 以上时间都在运空气）。此外，我们此前在 200 MHz 单 UE 实测对比中也观察到，在动态主动探测路径已经就绪的基站上，静态 CG Type 1/Type 2 反而比动态主动授权多出约 0.095–0.150 ms 开销。

#### 2.1.2 主流设备商工业方案的定位与适用边界

**表 2-1  工业界代表性 5G 低时延方案与本文 PA-LUS 定位对比（依据本地 40–45 号产业白皮书）**

| 工业界方案 | 核心技术路线 | 擅长场景 | 为何无法直接解决本文痛点 |
| --- | --- | --- | --- |
| **华为 5G 确定性网络**；（静态 CG / 预调度） | 依赖配置授权周期预留与专网切片隔离 | 周期严格锁相、发包时间几乎零抖动的工业 PLC | 在名额仅 $G$=2、三类业务周期抖动且大小包混跑时，静态预留空转严重且无法自适应调整单包 PRB 宽度 |
| **爱立信 L4S / 时间关键通信** | 利用 ECN 显式拥塞标记与端到端低排队队列管理 | 需要端-管-边全链改造支持的实时音视频/XR 拥塞控制 | 偏重传输层拥塞控速与已知队列管理，**无法解决 5G MAC 层看不见终端隐藏新包的 SR 握手盲区** |
| **诺基亚 Agile Scheduler** | 面向企业专网的灵活 QoS 权重与多业务调度框架 | 商用闭源基站设备内多业务切片优先级划分 | 属闭源商业黑盒，未公开针对纯标准 BSR 下的小包二次拆包合并与频域保护带算法 |
| **英伟达 cuMAC / Aerial** | 将 MAC 调度与物理层并行卸载到专用 GPU 加速卡 | 超高密度（数十上百终端）大规模 MIMO 算力卸载 | 部署需要昂贵专用 GPU 硬件与 PCIe 搬运成本；而本文追求在**普通通用 CPU** 的 125 µs 中断内以微秒级纯软件轻量化解决 |

### 2.2 学术界五大经典与前沿算法为什么也不行？（原理 + 公式 + 实测证据）

为了公平对标，我们没有纸上谈兵，而是**亲手在完全相同的 OAI + VRTSIM 1.0 源码底座上**，把学术界最经典的 5 类上行调度算法全部实现并跑了严格同种子的 3 轮配对实测！下面逐一揭开它们的底牌：

#### 2.2.1 纯按需零探测（No-Probe）与原版 OAI 比例公平（PF-Legacy）

**1. 纯按需零探测（No-Probe**）：完全关闭基站主动探测，只等终端发 SR/BSR 才给授权。听起来最省无线资源（空探测严格为 **0 次**），但代价惨重——每个 UE 2 控制包都必须从头走一遍“等 PUCCH SR → 等 PDCCH DCI → 等 $k_2$=4 准备 → 发 PUSCH”，结果 UE 2 的 ≤ 4 ms 达标率只有 **27.81%**、上行单向 P99 高达 **33.92 ms**、往返 RTT P99 飙到 **52.48 ms**，完全无法满足 4 ms 机械臂闭环！

**2. OAI 原版比例公平基线（PF-Legacy**）：比例公平（Proportional Fair, PF）是 4G/5G 通信教材里最经典的基石算法，它的排序公式非常优雅：

$$
\Psi_i^{\mathrm{PF}} = \frac{\mathrm{TBS}_i}{\bar{R}_i} \tag{2-1}
$$

> **【大白话看懂 PF 公式与它为什么会失败】**
>
> • **公式意思**：分子 $\mathrm{TBS}_i$ 是“终端 $i$ 这一轮信道条件好不好、一次能发多少字节”；分母 $\bar{R}_i$ 是“它过去一段时间平均已经拿了多少吞吐量”。谁当前信道好、且过去吃得少，谁就排前面——兼顾了**系统总效率**和**长期吞吐公平**。
>
> • **原版 PF-Legacy 的两大硬伤**：
> ① **不懂时延紧迫度**：PF 只关心长期平均字节数，不管你是不是控制小包、也不管你已经等了 3 ms 还是 30 ms；
> ② **致命的“固定顺位后置探测”BUG**：原版 OAI 在分完有 BSR 积压的终端后，会把剩下的空名额拿去做盲探测，但它是**按终端接入列表的固定顺序从头往后发**！排在前面的 UE 1（视觉大包）常年把探测名额顺手抢光，排在中间的 UE 2（机械臂）活活饿死！结果原版 PF-Legacy 虽然一轮狂发了 **34,221 次**空探测，UE 2 的 ≤ 4 ms 达标率却只有 **28.92%** （只比零探测高 1 个百分点！），≤ 2 ms 达标率更是惨不忍睹的 **0.01%**！

#### 2.2.2 三大私有 HOL 学术强对照：EDF、M-LWDF 与 QUEST（2026）

为了解决 PF 不懂时延的问题，学术界提出了一整套“时延感知调度器”，其中最具代表性的就是经典的 **EDF**、**M-LWDF**，以及刚刚发表在顶刊 **IEEE TNSM 2026** 上的最新强基线 **QUEST**（Jano 等人，本地 PDF 24 号）。为了做最严苛的公平对比，我们在实验分支里甚至专门**魔改了 UE 固件**，让终端通过私有 16-bit BSR 扩展字段把每个队列最老数据包的精确等待时间——**队首等待时间（HOL，Head-of-Line Delay，记作 $D_i^{\mathrm{HOL}}$**）——实时偷传给基站！这三大强敌的打分公式如下：

$$
\begin{aligned}
\Psi_i^{\mathrm{EDF}} &= \frac{1}{\max\!\left(\varepsilon,\; \mathrm{PDB}_i - D_i^{\mathrm{HOL}}\right)}, \\
\Psi_i^{\mathrm{M\text{-}LWDF}} &= a_i \cdot D_i^{\mathrm{HOL}} \cdot \frac{\mathrm{TBS}_i}{\bar{R}_i}, \\
\Psi_i^{\mathrm{QUEST}} &= \frac{P_{\max}}{P_i} \cdot \frac{\mathrm{TBS}_i}{\max\!\left(\varepsilon,\; \mathrm{PDB}_i - D_i^{\mathrm{HOL}}\right)}.
\end{aligned} \tag{2-2}
$$

> **【彻底拆解】为什么连“开了外挂（改写 UE 固件透传精确 HOL）”的三大顶刊强基线，都打不过纯标准 BSR 的 PA-LUS？**
>
> • **EDF（最早截止期优先**）：谁离时延死线（PDB）越近，谁分数无限高、立刻插队先发。**缺点**：完全不看信道好坏，且容易因为单点偶发排队导致方差极大（实测 UE 2 UL P99 标准差高达 **±12.41 ms**！）。
>
> • **M-LWDF（修正最大加权延迟优先**）：把“队首等待时长 $D_i^{\mathrm{HOL}}$”直接乘在 PF 公式前面，既看信道公平又看谁等得久，是学术界公认的强悍选手（实测接入公平探测后拿到三强里最好的 **74.09%** 4 ms 达标率与 **20.64 ms** UL P99）。
>
> • **QUEST（IEEE TNSM 2026**）：融合 5G QoS 优先级权重 $P_{\max}/P_i$、信道效率 $\mathrm{TBS}_i$ 和截止期余量 $\mathrm{PDB}_i - D_i^{\mathrm{HOL}}$。在同 5QI 9（相同优先级和 PDB=300 ms）条件下，它依然高度依赖私有 16-bit HOL 扩展。
>
> **然而，这三座学术大山在我们真实 5G 全栈实验里暴露出了三大致命软肋**：
> **软肋 1（无法落地商用终端**）：三者都必须改写终端底层 MAC 固件，把标准 BSR 魔改成私有 16-bit HOL 格式——市面上买来的标准 5G 工业模组、机械臂无线网关根本发不出这个私有字段！
> **软肋 2（只管“看见的队列”，不管“看不见的新包**”）：实证发现（见图 2-1），**如果不配公平主动探测，即便给 EDF/M-LWDF/QUEST 开了私有 HOL 外挂，UE 2 的 4 ms 达标率依然惨遭锁死在 28.55%–30.39%**！ 因为包还在终端里没发 SR 前，基站连 HOL 字段都收不到，算分公式再厉害也是巧妇难为无米之炊！
> **软肋 3（同样被 5 PRB 二次拆包卡死脖子**）：即便我们好心把公平探测底座（APP-RR）装在它们下面，帮它们把 4 ms 达标率抬到了 **68.4%–74.1%**，但因为探测宽度仍是写死的 5 PRB，128 B 控制包依然每次被剪两半，导致三者的 **≤ 2 ms 极速达标率几乎归零（只有 0.26%–0.48%**！），且上行均值仍高达 **3.23–3.54 ms**！

![图 2-1  双轴瓶颈铁证：不带 APP 公平探测前，即便私有 HOL 算法也被锁在 28.5%–30.4%；接入 APP-RR 后全线跃升 +39.3 至 +43.7 个百分点](../插图/PA-LUS_图2-1_双轴瓶颈机制.png)

#### 2.2.3 AI 智能调度（DRL / Transformer / 扩散策略）与 AUGUSTE 预测框架的局限

- **深度强化学习（DRL）、Transformer 与扩散策略调度器**（如本地 PDF 7/8/9/10/11/13/14 号文献）：这类方法在离线 Python 仿真里很炫酷，但一放到 120 kHz 真实 OAI 基站里立刻碰壁——单个时隙总时长只有 **125 微秒（0.125 ms**），扣除物理层编解码、收发搬运和内核调度后，留给 MAC 调度器算法的真实 CPU 预算只有几十微秒！深度神经网络单次推理动辄毫秒级，在通用 CPU 上根本跑不进实时中断循环，而且面对突发工业工况漂移时的稳健性很难保证。
- **AUGUSTE（2026，本地 PDF 5 号**）：用在线学习 dApp 在 OAI 上预测包到达并提前发主动授权，思想非常有启发，但它主要面向**单终端预测**，没有面对多终端异构竞争下“UE 1 视觉大包把 66 PRB 全吃光导致同槽无处放探测”、“128 B 控制包被 5 PRB 探测拆两段导致周期学错一半”以及“低端紧邻频域复用导致无 TB 漏检飙升”这三个真实多用户耦合难题。

### 2.3 从 Base 到 PA-LUS 的四代演进踩坑史与七大核心优势

PA-LUS 并不是拍脑袋一步写出来的，而是像医生看病一样，**每一代先跑实测 → 用 eBPF 抓出新瓶颈 → 对症下药设计新机制 → 再用严格消融实验验证**，整整走了四代进化（中间还包含一次极其宝贵的“负向失败实验”反证了根因！）。图 2-2 一图看穿全部演进轨迹：

![图 2-2  从传统算法到 PA-LUS 四代演进与关键指标跃迁全景图（所有正式方案为 3 轮配对均值，Fix5-Cool 为 r2 诊断快检）](../插图/PA-LUS_图2-2_四代演进路线图.png)

**表 2-2  四代自研演进与踩坑复盘：每一代解决了什么问题？还卡在哪里？**

| 演进阶段与方案名 | 新增核心机制 | UE 2 ≤4 ms / ≤2 ms | UE 2 UL 均值 / P99 | 本阶段突破与暴露出的下一个瓶颈 |
| --- | --- | --- | --- | --- |
| **起点基线**；`PF-Legacy` | OAI 原版 PF + 固定顺位探测 | 28.92% /；0.01% | 5.21 ms /；28.26 ms | 暴露**瓶颈一**：固定顺位探测把 UE 2 活活饿死 |
| **第 1 代基础版**；`Base-RR` / `Base-Bud` | APP 公平轮转/单桶预算 + BIP 基础未服务债务 + $O(N)$ 基数排序 | 68.09% /；0.49%；（单桶 52.15%） | 3.58 ms /；27.29 ms | **突破**：4 ms 暴涨 +39.2 个百分点，彻底打破固定顺位饥饿！；**仍卡在**：仍落后私有 HOL M-LWDF（74.09%），因 UE 1 仍 3.5 万次占满 66 PRB 堵死探测，且 UE 3 稀疏流按绝对等待轮次抢了 UE 2 探测机会 |
| **第 2 代固定 5 PRB 版**；`PA-LUS-Fix5-RR` /；`Fix5-Bud` | 新增：间隔归一化轮转 + 基站本地连续 BSR 驻留 + 同槽探测车位预留 + 双桶预算 | 89.23% /；1.59%；（预算 81.66%） | 2.94 ms /；25.13 ms | **突破**：**首次在纯标准 BSR 下反超全部三类私有 HOL 强对照（74.09%**）！ `Fix5-Bud` 更是仅用 28.9k 次探测创下省探测帕累托拐点。**仍卡在**：暴露**瓶颈二**——5 PRB 探测装不下 164 B 包，迫使拆两段，≤2 ms 仅 1.59%，且 UE 2 周期被误学成 15 槽！ |
| **负向消融踩坑**；`Fix5-Cooldown`；（r2 诊断留档） | 保持固定 5 PRB，尝试仅在有效接收后加 25%/35% 周期发后冷却 | 58.35%–59.72%；（暴跌 -23 pp!） | RTT P99；34.4–44.5 ms | **极宝贵的反面铁证**：虽然强行激活了 1.2–1.7 万次 $S_{\mathrm{due}}$ 探测，但因 5 PRB 拆包没解决、学到的周期仍是错的 15.07 槽，冷却反而把真包到来前的探测冷掉了！**证明必须先根除 5 PRB 拆包**！ |
| **第 3 代终极方案**；**`PA-LUS`** ($G_{\mathrm{dtx}}$=0)；**`PA-LUS-Guard`** (32)；**`PA-LUS-Budget`** (8) | 新增：**逻辑突发分段合并 + 零硬编码载荷自适应 5/8/5 PRB + 高端逆向放置 + 2 PRB 保护带动态收口 + 大包 DTX 冷却** | **93.25% / 53.00%**；**90.57% / 49.91%**；**83.22% / 60.20%** | **1.75 / 21.18 ms**；**1.88 / 18.62 ms**；2.32 / 26.55 ms | **全面破局**：5/8/5 命中 96.9%–100%，周期精准恢复 31.6–31.9 槽，≤2 ms 暴涨 30–125 倍！`PA-LUS-Guard` 上行 P99 18.62 ms 正式反超私有 HOL M-LWDF（20.64 ms），无 TB 漏检降 75.3%！ |

> **【一句话背下来】PA-LUS 相比以前所有算法的“七大硬核优势”**
>
> **优势 1（零终端改造，即插即用**）：100% 遵循 3GPP 纯标准 SR/BSR 信令（`OAI_QUEST_HOL_BSR=0`），不改手机/工业模组一行固件，商用标准终端插上就能享受全部增益。
>
> **优势 2（零终端硬编码，全自动 5/8/5 PRB 分化**）：代码里**没有任何 `if (UE==2) width=8` 的作弊写死**！仅靠在线合并统计每台终端近期整包大小，自动把 UE 1/2/3 分化到 5 / 8 / 5 PRB（实测命中率 **96.9%–100.0%**），换别的包长也能自适应。
>
> **优势 3（打通 ≤ 2 ms 亚周期极速区间**）：终结了固定 5 PRB 隐蔽二次拆包，把 UE 2 的 ≤ 2 ms 极速达标率从 0.48%（私有 HOL M-LWDF）和 1.59%（Fix5）一口气推高到 **49.91%–60.20%**，上行均值砍掉约 40%（2.94 → **1.75–1.88 ms**）。
>
> **优势 4（4 ms 达标率刷新全场最高**）：`PA-LUS` ($G_{\mathrm{dtx}}$=0) 达 **93.25 ± 1.86%**，比原版 PF-Legacy 高 **+64.33 个百分点**，比改写终端固件的私有 HOL M-LWDF 还高 **+19.16 个百分点**。
>
> **优势 5（纯标准 BSR 正式反超私有 HOL 的上行尾时延**）：`PA-LUS-Guard` ($G_{\mathrm{dtx}}$=32) 将 UE 2 上行单向 P99 压至 **18.62 ± 1.05 ms**，正式击败魔改固件的私有 HOL M-LWDF（**20.64 ± 4.33 ms**），且跨轮标准差缩窄 **4 倍以上**！
>
> **优势 6（频域保护带 + DTX 冷却大幅净化空口**）：2 PRB 保护带 + 高端逆向放置 + 32 轮冷却将 UE 2 无 TB 漏检从 227 次骤降至 **56 次（-75.3%**），UE 3 往返 P99 从 29.64 ms 骤降至 **11.67 ms（-60.6%**），且 UE 1 视觉流 **6.40 Mbps 零吞吐损失**！
>
> **优势 7（严格 $O(N)$ 线性时间，超低 CPU 预算**）：16 轮基数排序 + IEEE-754 位映射保序，实测含探针主调度耗时仅 **11.19–11.52 µs**（不足 125 µs 时隙上限的 **9.2%**），P99 仅 **19.51–20.64 µs**，普通通用 CPU 轻松驾驭！

**表 2-3  工业现场怎么选？PA-LUS 家族三档正式配置与两个特殊场景选型指南**

| 工厂核心诉求 | 推荐配置 | 关键实测指标亮点 | 需要接受的工程权衡 |
| --- | --- | --- | --- |
| **综合最稳、最低上行长尾**（主推默认！） | **PA-LUS-Guard**；（轮转 + $G_{\mathrm{dtx}}$=32） | UE 2 UL P99 **18.62 ± 1.05 ms**（反超私有 HOL）、4 ms **90.57 ± 0.44%**、无 TB 仅 **56 次**、UE 3 P99 **11.67 ms**、>8 ms 慢包仅 **4.84%** | UE 1 视觉大包 RTT P99 略升至 120.93 ms（但 6.40 Mbps 净吞吐 100% 无损） |
| **追求最高 4 ms 达标率与最低上行均值** | **PA-LUS**；（轮转 + $G_{\mathrm{dtx}}$=0） | 4 ms 达标率全场第一 **93.25 ± 1.86%**、UL 均值最低 **1.75 ms**、2 ms 达 **53.00%** | 无冷却保护，UE 2 无 TB 漏检 227 次、UE 3 尾时延升至 29.64 ms |
| **追求极致 ≤ 2 ms 亚周期控制交互** | **PA-LUS-Budget**；（双桶预算 + $G_{\mathrm{dtx}}$=8） | ≤ 2 ms 达标率全场第一 **60.20 ± 3.09%**、首次三轮稳定锁定 **19,672 次** $S_{\mathrm{due}}$ 精准探测 | 双桶门限下 4 ms 达标率 83.22%、UL P99 26.55 ms，且空探测仍 39.3k |
| **多小区频谱极紧张、严控空探测开销** | **PA-LUS-Fix5-Bud**；（固定 5 PRB 双桶） | 空探测仅 **28.92 千次**（比私有 HOL M-LWDF 少 **19.3%**），仍保持 **81.66%** 4 ms 达标率 | 受 5 PRB 拆包限制，≤ 2 ms 达标率仅 1.64% |
| **要求视觉大包 UE 1 尾时延最紧** | **PA-LUS-Fix5-RR**；（固定 5 PRB 轮转） | UE 1 RTT P99 全场最低 **98.66 ± 4.76 ms**，且 UE 2 4 ms 达 **89.23%** | UE 2 ≤ 2 ms 仅 1.59%，UL 均值 2.94 ms |

---

## 第三篇 PA-LUS 完整论文逐段精读与全名词解剖

> **本篇导读**：本篇将 PA-LUS 英文会议论文原文从标题、摘要、引言、系统建模、算法设计（含全部 8 条核心公式与算法 1 伪代码）到实验评估（含 12 组方案全景表与 5 组实测图）及结论完整收录。每一段都配齐“英文原文 + 精准中文翻译 + 大白话逻辑拆解 + 本段生词词典 + 公式代数字手算”，让你逐字逐句彻底吃透整篇文章。

### 3.0 论文标题、摘要（Abstract）与关键词（Index Terms）逐段精解

> **【论文标题原文与中文翻译】**
>
> **English Title**: PA-LUS: Proactive and Adaptive Lightweight Uplink Scheduling for Multi-User Industrial 5G NR under Standard BSR
>
> **精准中文翻译**：PA-LUS：面向纯标准 BSR 的工业多用户 5G NR 主动自适应轻量化上行调度

**表 3-1  标题核心词汇拆解**

| 本段名词 / 缩写 / 符号 | 中文含义与大白话解释 |
| --- | --- |
| **PA-LUS** | 本文所提调度器的英文总称，取自 **P**roactive and **A**daptive **L**ightweight **U**plink **S**cheduler（主动自适应轻量化上行调度器）的首字母缩写。 |
| **Proactive（主动的**） | 不等终端举手要资源（SR），基站提前把空闲名额做成“试探授权”主动发出去，消除握手等待。 |
| **Adaptive（自适应的**） | 基站不写死每台终端的带宽，而是根据在线统计到的真实包长自动调整探测宽度（自动分化 5/8/5 PRB）并动态收口大包 PRB。 |
| **Lightweight（轻量化的**） | 严格 $O(N)$ 线性时间复杂度，不跑慢速快排也不跑重型神经网络，CPU 只花 ~11 µs（< 125 µs 时隙上限的 10%）。 |
| **Standard BSR（纯标准 BSR**） | 只使用 3GPP 标准缓存状态报告，**零终端固件修改、零私有 HOL 扩展**——这是本文最硬核的工程落地卖点。 |

#### 摘要（Abstract）逐句精讲

> **【论文原文：Abstract】**
>
> Industrial flexible manufacturing cells require 5G New Radio (NR) uplinks to concurrently support high-throughput vision streams, periodic robotic control packets, and sporadic bursts in a shared resource pool. Under millimeter-wave 120 kHz subcarrier spacing (0.125 ms slots) and asymmetric DDDSU TDD, gNBs cannot observe newly arrived UE packets before Scheduling Request (SR) and Buffer Status Report (BSR) signaling while per-slot grant seats remain scarce. Using an OpenAirInterface + VRTSIM 1.0 full-stack testbed with four-boundary packet correlation and eBPF probes, we isolate three root bottlenecks: (i) fixed-order residual probing starves intermediate UEs; (ii) 66-PRB vision grants cause slot saturation while fixed 5-PRB probes (≈118–123 B TBS at MCS 9) split ≈164 B control packets across two slots and halve the learned period; and (iii) adjacent low-band co-scheduling elevates missing-TB (DTX) errors. Strictly under standard 3GPP SR/BSR (zero UE modifications and zero proprietary Head-of-Line (HOL) extensions), we propose PA-LUS, a Proactive and Adaptive Lightweight Uplink Scheduler coupling Arrival-aware Proactive Probing (APP) and Backlog Isolation and Protection (BIP) in O(N) time. Across 12 schemes (36 valid runs), PA-LUS achieves 96.9%–100.0% automatic 5/8/5-PRB sizing, lifting control-UE ≤ 2 ms delivery from 1.59% (5-PRB ablation) and 0.48% (HOL M-LWDF) to 49.91%–60.20%. Peak 4 ms delivery reaches 93.25% (+64.33 pp over legacy PF), while PA-LUS-Guard cuts control-UE UL P99 to 18.62 ms—outperforming proprietary-HOL M-LWDF (20.64 ms) with 4× tighter variance, 75.3% fewer missing-TB events, and 11.19–11.52 µs scheduler CPU time (<10% of a 125 µs slot).
>
> **精准中文翻译**：工业柔性制造单元要求 5G 新空口（NR）上行链路在共享资源池内同时承载大吞吐视觉流、周期性机械臂控制包与稀疏突发流。在毫米波 120 kHz 子载波间隔（0.125 ms 时隙）及非对称 DDDSU 时分双工下，在调度请求（SR）与缓存状态报告（BSR）信令完成前，基站无法观测到终端新到达数据包，同时每槽授权名额高度稀缺。依托 OpenAirInterface + VRTSIM 1.0 全栈测试床的四边界逐包关联与 eBPF 探针，我们锁定了三大根本瓶颈：（i）固定顺位后置探测导致中位终端饥饿；（ii）66 PRB 视觉大包授权引发单槽占满，同时固定 5 PRB 探测（MCS 9 下 TBS 约 118–123 B）将约 164 B 的控制包拆成两槽发送并使学到的周期折半；（iii）低端紧邻频域同槽复用显著抬高无传输块漏检（DTX）错误。在严格纯标准 3GPP SR/BSR（零终端改动、零私有队首时延 HOL 扩展）下，本文提出主动自适应轻量化上行调度器 PA-LUS，在 O(N) 时间内协同到达感知主动探测（APP）与积压隔离保护（BIP）双模块。覆盖 12 组方案（36 个有效正式运行轮）的实测表明，PA-LUS 实现 96.9%–100.0% 的自动 5/8/5 PRB 分化，将控制终端 ≤ 2 ms 达标率由 1.59%（固定 5 PRB 消融）与 0.48%（私有 HOL M-LWDF）跃升至 49.91%–60.20%；最高 4 ms 达标率达 93.25%（较原版 PF 提升 +64.33 个百分点）；PA-LUS-Guard 将控制终端上行单向 P99 压低至 18.62 ms——正式反超私有 HOL M-LWDF（20.64 ms）且跨轮方差缩窄 4 倍以上、无 TB 漏检减少 75.3%，主调度 CPU 耗时仅 11.19–11.52 µs（不足 125 µs 时隙上限的 10%）。

> **【摘要大白话拆解：IEEE 顶级摘要的“五步黄金结构”】**
>
> • **第 1–2 句（场景 + 痛点**）：交代工厂 3 种业务混跑，以及 5G 上行“基站睁眼瞎（不知道新包来了）+ 名额太少（每槽只有 2 个）”的根本矛盾。
>
> • **第 3 句（实证诊断**）：不是瞎猜问题，而是用真实 OAI 全栈 + 四边界抓包 + eBPF 探针，像做 CT 一样查出三大精确病根：固定顺位饿死、66 PRB 占满 + 5 PRB 拆包误学周期、紧邻复用 DTX 漏检。
>
> • **第 4 句（提出解法**）：亮出底牌——不改手机固件，提出双模块 $O(N)$ 算法 **PA-LUS = APP（负责聪明的提前探测）+ BIP（负责已知积压的隔离与保护**）。
>
> • **第 5–6 句（硬核成绩单**）：甩出最具冲击力的四组量化战果——2 ms 极速达标率从 0.48%–1.59% 飙到 **50%–60%**；4 ms 最高 **93.25%**；稳健版 UL P99 **18.62 ms** 击败改终端固件的私有 HOL M-LWDF；CPU 只花 **11.2 µs**！

**表 3-2  摘要专业名词词典**

| 本段名词 / 缩写 / 符号 | 中文含义与大白话解释 |
| --- | --- |
| **APP** | **A**rrival-aware **P**roactive **P**robing（到达感知主动探测模块），PA-LUS 两大模块之一，专治“基站看不见隐藏新包 + 5 PRB 拆包”。 |
| **BIP** | **B**acklog **I**solation and **P**rotection（积压隔离与保护模块），PA-LUS 两大模块之一，专治“已知积压排队不公 + 大包占满 66 PRB + DTX 频域串扰”。 |
| **pp（百分点**） | percentage points，两个百分数直接相减的差值。例如 93.25% − 28.92% = **+64.33 pp**（不能错写成“提高 64.33%”）。 |
| **5-PRB ablation（固定 5 PRB 消融**） | 对照实验专业词叫“消融（Ablation）”——故意关掉 PA-LUS 的自适应宽度（强行退回固定 5 PRB），看性能掉多少，用来证明“8 PRB 扩容”确实是真正功臣。 |
| **PA-LUS-Guard** | PA-LUS 家族开启 32 轮 DTX 冷却保护（$G_{\mathrm{dtx}}$=32）的完整稳健版，是本文综合最稳的主推默认档。 |

### 3.1 第一节：引言（Section I. Introduction）逐段精解

#### Section I · 第 1 段（工业需求与物理层瓶颈）

> **【论文原文 & 精准中文翻译】**
>
> Industrial flexible manufacturing cells—integrating robotic manipulators, mobile AGVs, and machine vision—require 5G NR uplinks to serve three heterogeneous traffic classes within one cell [1]–[3]: high-throughput vision frames, millisecond-scale periodic control packets (≤ 4 ms or ≤ 2 ms targets), and sporadic bursts. Under millimeter-wave 120 kHz subcarrier spacing (0.125 ms slots) and asymmetric DDDSU TDD (one full UL slot per 0.625 ms) [5], [9], uplink Physical Resource Blocks (PRBs) and per-slot grant seats dictate closed-loop control stability.
>
> **精准中文翻译**：集成机械臂、移动 AGV 与机器视觉的工业柔性制造单元，要求 5G NR 上行链路在同一小区内并行服务三类异构业务 [1]–[3]：高吞吐量视觉帧、毫秒级周期控制包（≤ 4 ms 或 ≤ 2 ms 目标）以及稀疏突发包。在毫米波 120 kHz 子载波间隔（0.125 ms 时隙）及非对称 DDDSU 时分双工（每 0.625 ms 仅 1 个完整上行槽）[5], [9] 下，上行物理资源块（PRB）与单槽授权名额直接决定了闭环控制的稳定性。

> **【大白话拆解】**
>
> 开篇第一段必须回答审稿人的第一个灵魂拷问：“**你研究的问题在现实世界里真的重要吗**？” 这里引用了咱们实验室两篇顶刊论文 [1][2]（多 AGV 闭环控制与 6G 智能机器系统）以及 3GPP 工业垂直行业权威标准 **TS 22.104 [3]**，证明“大包视觉 + 极速小包机械臂 + 偶尔告警传感器”三流共网是智能制造的真实刚需；紧接着点出物理现实：毫米波 120 kHz 下每 0.625 ms 才轮到 1 个完整上行槽，资源紧巴巴，直接引出冲突。

**表 3-3  引言第 1 段名词词典**

| 本段名词 / 缩写 / 符号 | 中文含义与大白话解释 |
| --- | --- |
| **AGV** | Automated Guided Vehicle，自动导引车/工厂无人搬运机器人。 |
| **Heterogeneous traffic（异构业务**） | 包长、发包频率、时延要求完全不同的多种数据流混在同一个基站里抢资源。 |
| **Closed-loop control（闭环控制**） | “传感器上报状态（UL）→ 边缘大脑算动作 → 下发执行指令（DL）”完整一圈。只要这一圈超过 4 ms，机械臂就可能抖动或失稳。 |

#### Section I · 第 2 段（为什么现有三类方案全有硬伤）

> **【论文原文 & 精准中文翻译】**
>
> Unlike downlink scheduling, 5G NR uplinks suffer intrinsic observability asymmetry: the gNB MAC cannot see newly arrived packets until SR/BSR handshakes finish [4], [14], incurring multi-millisecond access delays. Existing mitigations face three practical barriers: (i) 3GPP Configured Grants (CG) [4], [8] avoid SR handshakes yet suffer severe idle waste or seat exhaustion under heterogeneous jittered arrivals; (ii) delay-aware schedulers such as EDF, M-LWDF, and QUEST [13] rely on proprietary UE HOL reporting via modified UE firmware (standardized Rel-19 Delay Status Reporting [4] is not yet widely deployed); (iii) deep RL and generative schedulers [10], [11] struggle within the 125 µs real-time CPU budget at 120 kHz, while predictive dApps like AUGUSTE [12] do not tackle multi-UE slot saturation, hidden control-packet splitting, or co-scheduled interference.
>
> **精准中文翻译**：与下行调度不同，5G NR 上行存在固有的可观测不对称：在 SR/BSR 握手完成前，基站 MAC 看不见新到达的数据包 [4], [14]，从而引入数毫秒接入时延。现有缓解方案面临三类工程障碍：（i）3GPP 配置授权（CG）[4], [8] 虽免去 SR 握手，但在异构抖动到达下易造成严重空转浪费或名额耗尽；（ii）EDF、M-LWDF 与 QUEST [13] 等时延感知调度器依赖改写终端固件透传私有 HOL（3GPP Rel-19 标准延迟状态报告 DSR [4] 尚未普及）；（iii）深度强化学习与生成式调度器 [10], [11] 难以在 120 kHz 下满足 125 µs 实时 CPU 预算，而 AUGUSTE [12] 等预测 dApp 未解决多终端满宽占槽、隐蔽控制包拆包与同槽干扰问题。

> **【大白话拆解】**
>
> 这一段是论文的“文献批评（Gap Analysis）”：先点出上行比下行难在哪——下行数据就在基站自己内存里，想发就发；上行数据远在终端里，基站隔着空气根本看不见（叫**可观测不对称**）。接着一针见血地用三条把现有一切竞品（CG 派、私有 HOL 派、AI/预测派）各自为什么落不了地、解不了多用户耦合问题全部扒清楚（具体细节已在本文第二篇展开），完美为下一段“推出 PA-LUS”铺路！注意括号里特意客观注明了 **Rel-19 已新增标准 DSR**——这是为了严谨防止审稿人挑刺说“3GPP 早就出了 DSR 你怎么说没有”，同时客观交代目前商用生态尚未普及。

**表 3-4  引言第 2 段名词词典**

| 本段名词 / 缩写 / 符号 | 中文含义与大白话解释 |
| --- | --- |
| **Observability asymmetry（可观测不对称**） | 下行时基站对所有待发包了如指掌；上行时包藏在手机/机械臂缓存里，没发 SR/BSR 前基站一无所知。 |
| **DSR（Delay Status Report**） | 3GPP Release 19 在 TS 38.321 §5.4.9 新增的标准延迟状态报告机制，允许未来支持 Rel-19 的终端按标准上报队列剩余时延；但现有商用终端尚未广泛支持。 |
| **dApp** | O-RAN 架构中部署在基站近实时/实时层（CU/DU）的分布式微服务应用（AUGUSTE 论文采用的部署形态）。 |

#### Section I · 第 3 段（本文三大核心贡献总结）

> **【论文原文 & 精准中文翻译】**
>
> To overcome these limitations strictly within standard 3GPP SR/BSR (zero UE modifications), we conduct full-stack bottleneck dissection and real-time scheduler design on OAI + VRTSIM 1.0. Our contributions are threefold:
> • Empirical Root-Cause Dissection: Four-boundary packet correlation and eBPF probes isolate fixed-order probing starvation (+39.3–43.7 pp primary axis), 66-PRB slot saturation coupled with 5-PRB control-packet splitting (halving learned period 32 → 15 slots), and adjacent low-band missing-TB noise.
> • PA-LUS O(N) Two-Module Scheduler: We integrate Arrival-aware Proactive Probing (APP: burst merging, clipped-EWMA, tri-state windows, zero-hardcoded 5/8/5-PRB sizing, high-end reverse placement) with Backlog Isolation and Protection (BIP: local BSR dwell clock, 16-pass radix sort, 2-PRB guard-band capping, and DTX cooldown).
> • 36-Run Paired Evaluation & Tail Attribution: Across 12 schemes (including proprietary-HOL baselines), PA-LUS elevates UE 2 ≤ 2 ms delivery to 49.91%–60.20% and ≤ 4 ms to 93.25%, while PA-LUS-Guard beats HOL M-LWDF in UL P99 (18.62 vs. 20.64 ms) at 11.2 µs CPU cost and proves 60.2%–70.5% of residual RTT tails now reside in the downlink.
>
> **精准中文翻译**：为在严格纯标准 3GPP SR/BSR（零终端修改）内克服上述局限，我们在 OAI + VRTSIM 1.0 上开展了全栈瓶颈剖析与实时调度器设计。本文三大贡献为：
> • 实证根因剖析：利用四边界逐包关联与 eBPF 探针，锁定固定顺位探测饥饿（+39.3–43.7 个百分点主轴）、66 PRB 满宽占槽叠加 5 PRB 控制包拆包（将学到的周期由 32 槽腰斩为 15 槽）以及低端紧邻无 TB 漏检噪声三大根因。
> • PA-LUS 双模块 O(N) 调度器：将到达感知主动探测（APP：分段合并、限幅 EWMA、三态窗口、零硬编码 5/8/5 PRB 自适应宽度、高端逆向放置）与积压隔离保护（BIP：本地 BSR 驻留时钟、16 轮基数排序、2 PRB 保护带动态收口、DTX 冷却）深度融合。
> • 36 轮配对评估与尾时延归因：在含私有 HOL 基线在内的 12 组方案实测中，PA-LUS 将 UE 2 的 ≤ 2 ms 达标率提至 49.91%–60.20%、≤ 4 ms 达 93.25%，PA-LUS-Guard 以 18.62 ms 上行 P99 反超私有 HOL M-LWDF（20.64 ms）且 CPU 仅 11.2 µs，并证实剩余 60.2%–70.5% 的 RTT 尾时延现已位于下行段。

> **【大白话拆解】**
>
> 引言最后用三个短平快的要点（Bullet Points）把全篇论文的三大干货卖点钉死：**第一点是“查病准”（诊断贡献**），**第二点是“药方巧”（算法贡献**），**第三点是“疗效硬”（实验与归因贡献**）。审稿人扫一眼这三条就知道这篇论文既不是纯调参，也不是虚空建模，而是实打实从真实 5G 协议栈里挖出物理根因再闭环攻克的硬核系统论文。

### 3.2 第二节：系统模型、测量平台与实证瓶颈（Section II）逐段精解

#### Section II-A：5G NR FR2 帧结构与 TBS 量化边界

> **【论文原文 & 精准中文翻译】**
>
> Following 3GPP TS 38.211 [5] and TS 38.214 [7], the industrial cell operates in FR2 band n261 at 120 kHz SCS (μ = 3, T_slot = 0.125 ms, 80 slots/frame) with N_avail = 66 PRBs and DDDSU TDD (1 full UL slot per 0.625 ms). Constrained by PDCCH capacity, at most G = 2 UL PUSCH grants are issued per UL slot with offset k₂ = 4 slots [6]. Per TS 38.214 §6.1.4.1 [7], under robust QPSK (MCS 9, $Q_m$ = 2, code rate 679/1024), a legacy 5-PRB probe provides only ≈118–123 B TBS, whereas 8 PRBs provide ≈193 B. Thus, a 128 B control payload (≈164 B with UDP/IP/SDAP/PDCP/RLC/MAC headers) must split across two grants under 5-PRB probing, but clears in one slot under 8 PRBs.
>
> **精准中文翻译**：遵循 3GPP TS 38.211 [5] 与 TS 38.214 [7]，工业小区工作在 FR2 n261 频段、120 kHz 子载波间隔（μ=3，时隙 T_slot = 0.125 ms，每帧 80 槽），可用带宽 N_avail = 66 PRB，采用 DDDSU TDD（每 0.625 ms 含 1 个完整上行槽）。受限于 PDCCH 容量，每个上行槽最多下发 G = 2 个 PUSCH 授权，时域偏移 k₂ = 4 槽 [6]。依据 TS 38.214 §6.1.4.1 [7]，在稳健 QPSK（MCS 9，$Q_m$=2，码率 679/1024）下，原版 5 PRB 探测仅提供约 118–123 B TBS，而 8 PRB 提供约 193 B。因此，128 B 控制载荷（叠加 UDP/IP/SDAP/PDCP/RLC/MAC 协议头后约 164 B）在 5 PRB 探测下必然被拆成两次授权发送，而在 8 PRB 下可一槽清零直发。

> **【大白话拆解】**
>
> 这一小节只有 4 句话，却埋下了整篇论文最重要的物理伏笔——**123 B < 164 B < 193 B**！正是这几十个字节的“箱子大小量化门槛”，决定了后面为什么所有固定 5 PRB 的旧算法无论怎么调优先级，≤ 2 ms 达标率永远冲不过 2%，而 PA-LUS 一升级到 8 PRB 立马一飞冲天冲上 50%–60%！（详细手算过程见第一篇 1.3 节。）

#### Section II-B：OAI + VRTSIM 1.0 全栈测量平台与观测手段

> **【论文原文 & 精准中文翻译】**
>
> We construct a closed-loop testbed combining full-stack OAI, the shared-memory radio simulator VRTSIM 1.0, and a 5GC UPF, with per-UE Linux namespaces/TUN interfaces and strict CPU core pinning. Three coexisting UEs carry frozen industrial loads: UE 1 (vision: 1200 B / 1.5 ms, 6.40 Mbps), UE 2 (control: 128 B / 4 ± 0.2 ms, 0.256 Mbps; primary target), and UE 3 (sporadic: 64 B / 20 ± 5 ms, 0.0256 Mbps). Each packet embeds a 16 B header correlated across four synchronized boundaries (app → TUN → N3 GTP-U → TUN → app) to decompose RTT into exact UL (TUN→N3) and DL (N3→TUN) latencies [16], while dedicated-core eBPF probes record scheduler CPU time, blind probes, PRB caps, and missing-TB events losslessly.
>
> **精准中文翻译**：我们构建了结合全栈 OAI、共享内存射频仿真器 VRTSIM 1.0 与 5GC UPF 的闭环测试床，为每台终端配置独立 Linux 网络命名空间/TUN 网卡并执行严格 CPU 核绑定。三台并存 UE 承载冻结的工业负载：UE 1（视觉：1200 B / 1.5 ms，6.40 Mbps）、UE 2（控制：128 B / 4±0.2 ms，0.256 Mbps，主评估对象）与 UE 3（稀疏：64 B / 20±5 ms，0.0256 Mbps）。每个数据包内嵌 16 B 测量头，跨四个同钟边界（应用 → TUN → N3 GTP-U → TUN → 应用）逐包关联，将 RTT 精确拆解为上行单向（TUN→N3）与下行单向（N3→TUN）时延 [16]；独立核心运行的 eBPF 探针零丢失采集调度 CPU 耗时、空探测、PRB 收口与无 TB 漏检事件。

> **【大白话拆解】**
>
> 这一小节相当于向审稿人展示我们的“**科学实验室仪器校准证书**”：第一，我们没把三台 UE 混在同一套网卡里导致操作系统走本地环回作弊，而是用 `netns + TUN` 强迫每个包真刀真枪飞过 5G 协议栈；第二，CPU 严格分核绑定，排除了“宿主机后台程序抢 CPU 导致假尖峰”；第三，四边界抓包把“上行”和“下行”像手术刀一样切开，这为第四节揪出“剩余 60%–70% 尾时延其实在下行段”打下了决定性基础！

#### Section II-C：三大底层上行瓶颈的实证定位

> **【论文原文 & 精准中文翻译】**
>
> Controlled ablations and eBPF traces expose three coupled root causes:
> 1) Legacy Fixed-Order Probing Starvation: OAI's legacy prober allocates spare seats in fixed UE-list order, starving intermediate UE 2. Without fair probing, even proprietary-HOL schedulers stall at 28.55%–30.39% ≤ 4 ms delivery (Fig. 1); enabling fair probing (APP-RR) lifts all five schedulers by +39.3–43.7 pp, proving hidden-arrival probing is the dominant axis.
> 2) 66-PRB Slot Saturation and 5-PRB Splitting: Even with APP-RR, fixed-5-PRB schemes achieve only 0.01%–1.64% ≤ 2 ms delivery and mislearn UE 2's 32-slot period as ≈15 slots. UE 1 consumes all 66 PRBs 32k–35k times/run (blocking the second seat), while 5-PRB probes (≈118–123 B TBS) split each ≈164 B control packet into two transmissions 10–15 slots apart, breaking both sub-2 ms clearing and period tracking.
> 3) Adjacent Low-Band Missing-TB Noise: Placing secondary grants immediately adjacent to a capped low-band large UE causes UE 2 missing-TB events ($N_2^{\mathrm{miss}}$) to spike to 134–227/run and inflates UE 3 RTT P99 toward 30 ms during large-UE PUSCH DTX bursts. Additionally, periodic ≈5 s VRTSIM/OAI PHY downlink perturbations impose an external floor on total RTT tails.
>
> **精准中文翻译**：受控消融与 eBPF 轨迹揭示了三项耦合根因：
> 1）原版固定顺位探测饥饿：OAI 原版探测器按固定 UE 列表顺位分配空闲名额，饿死了中位终端 UE 2。没有公平探测时，即便私有 HOL 调度器也被卡死在 28.55%–30.39% 的 ≤ 4 ms 达标率（图 1）；启用公平探测（APP-RR）后五类调度器全线拉升 +39.3 至 +43.7 个百分点，证明隐藏到达主动探测才是第一主轴。
> 2）66 PRB 满宽占槽与 5 PRB 隐蔽拆包：即便有了 APP-RR，所有固定 5 PRB 方案的 ≤ 2 ms 达标率仍仅 0.01%–1.64%，且基站把 UE 2 的 32 槽周期误学成约 15 槽。原因在于 UE 1 单轮 3.2–3.5 万次占满全部 66 PRB 堵死第二个名额，同时 5 PRB 探测（约 118–123 B TBS）把每个约 164 B 控制包拆成间隔 10–15 槽的两次传输，同时毁掉了亚 2 ms 直发和周期跟踪。
> 3）低端紧邻无 TB 漏检噪声：把次级授权紧挨着低端收口大包放置，会在大包出现 PUSCH DTX 突发期间导致 UE 2 无 TB 漏检（$N_2^{\mathrm{miss}}$）飙升至单轮 134–227 次，并将 UE 3 RTT P99 推高至近 30 ms。此外，VRTSIM/OAI PHY 每隔约 5 s 的周期下行扰动构成了总 RTT 尾时延的外部下限底噪。

> **【大白话拆解：这三大瓶颈是一环扣一环的“连环局”】**
>
> 注意论文用了一个非常精妙的词：**coupled root causes（耦合根因**）！为什么说它们互相耦合？
> • 先解开瓶颈 1（改成公平轮流探测），你才能看到瓶颈 2（大包占满 66 PRB + 5 PRB 把控制包拆成两段）；
> • 等你把 66 PRB 收口腾出空位给 UE 2（解瓶颈 2），又立刻撞上瓶颈 3（如果不把 UE 2 搬到高频远离大包、不留保护带、不在大包 DTX 时暂避锋芒，同槽紧邻复用反而让漏检飙到 227 次！）。
> 正因为摸清了这三道连环锁，第三节 PA-LUS 的每一个组件才都不是凭空拍脑袋加的，而是**一锁配一钥**！

### 3.3 第三节：PA-LUS 调度器设计（Section III）逐段、逐公式、逐行算法精解

> **【论文原文：Section III 开篇设计原则】**
>
> PA-LUS (Fig. 2) enforces four principles: (i) strict 3GPP standard SR/BSR (zero UE changes); (ii) known-demand priority (HARQ Retx → SR → BSR > 0 → probing); (iii) zero UE-role hardcoding; and (iv) strict O(N) complexity within 125 µs.
>
> **精准中文翻译**：PA-LUS（图 2）确立了四项硬性原则：（i）严格纯标准 3GPP SR/BSR（零 UE 修改）；（ii）已知需求绝对优先（HARQ 重传 → 显式 SR → 正 BSR 积压 → 剩余名额主动探测）；（iii）零终端角色硬编码；（iv）在 125 µs 时隙预算内严格保持 O(N) 线性时间复杂度。

![图 3-1  PA-LUS 双模块 O(N) 上行 MAC 调度器全流程架构图（对应英文论文 Fig. 2）](../插图/PA-LUS_图3-1_PA-LUS双模块架构.png)

#### Section III-A（1）：逻辑突发分段合并与限幅 EWMA 周期跟踪 —— 公式 (1) 与公式 (2)

> **【论文原文 & 精准中文翻译】**
>
> 1) Burst-Fragment Merging and Clipped-EWMA Tracking: To eliminate split-packet period halving, APP runs a burst merger at the UL MAC/SDU callback (ignoring <16 B headers). Given active burst onset $t_{\mathrm{start}}$ and accumulated bytes $B_{\mathrm{burst}}$, a fragment with offset $\Delta t_{\mathrm{start}}$ merges whenever Eq. (1) holds, where $\Delta_{\mathrm{merge}}$ = 20 slots (2.5 ms) and $B_{\mathrm{split}}$ = 136 B bracket the 5-PRB TBS boundary (≈123 B). Upon closing a burst, APP records its full byte size and updates period/jitter via clipped EWMA ($\Delta_i$ ∈ [8, 512] slots) in Eq. (2).
>
> **精准中文翻译**：1）分段突发合并与限幅 EWMA 跟踪：为根除拆包导致的周期折半，APP 在基站上行 MAC/SDU 接收回调入口运行逻辑突发合并器（过滤 <16 B 纯信令头）。设当前活跃逻辑突发起始时隙为 $t_{\mathrm{start}}$、累计字节为 $B_{\mathrm{burst}}$，当新分片偏移 $\Delta t_{\mathrm{start}}$ 满足式（1）时归并入同一逻辑包，其中 $\Delta_{\mathrm{merge}}$ = 20 槽（2.5 ms）与 $B_{\mathrm{split}}$ = 136 B 紧贴 5 PRB 的 TBS 边界（约 123 B）。仅在退出合并结算上一逻辑突发时，APP 才记录其完整整包字节数，并将合法到达间隔 $\Delta_i$ ∈ [8, 512] 槽喂入式（2）的限幅指数滑动平均（Clipped EWMA）更新周期与抖动估计。

$$
\Delta t_{\mathrm{start}} = 0 \;\;\lor\;\; \left(\Delta t_{\mathrm{start}} \le \Delta_{\mathrm{merge}} \;\land\; B_{\mathrm{burst}} \le B_{\mathrm{split}}\right) \tag{1}
$$

$$
\begin{aligned}
\hat{T}_i &\leftarrow \hat{T}_i + \frac{1}{8}\,\mathrm{clip}\!\left(\Delta_i - \hat{T}_i,\; -\frac{\hat{T}_i}{4},\; \frac{\hat{T}_i}{4}\right), \\
\hat{J}_i &\leftarrow \hat{J}_i + \frac{1}{8}\!\left(\min\!\left(|\Delta_i - \hat{T}_i|,\; \frac{\hat{T}_i}{2}\right) - \hat{J}_i\right).
\end{aligned} \tag{2}
$$

> **【手把手代数字算一遍】公式 (1) 和 (2) 怎么把“被骗成 15 槽”救回“真实 32 槽”？**
>
> **背景剧情**：系统刚启动还没扩容到 8 PRB 时，UE 2 发来一个 164 B 的控制包，被旧的 5 PRB 探测切成了两半：
> • 第 0 槽：基站收到**首段 120 B**（记录起始时间 $t_{\mathrm{start}} = 0$，累计字节 $B_{\mathrm{burst}} = 120\text{ B}$）。
> • 第 15 槽：基站收到**残余段 44 B**！以前没有式（1）时，基站傻傻以为“哇！才过 15 槽就来新包了，周期是 15 槽！”，而且以为包只有 44 B！
> • **现在套用公式 (1**)：算偏移 $\Delta t_{\mathrm{start}} = 15 - 0 = 15 \le \Delta_{\mathrm{merge}} (20)$，且先前累计 $B_{\mathrm{burst}} = 120 \le B_{\mathrm{split}} (136)$ —— **两个条件同时满足**！ 合并器立刻喊停：“别算新包！这 44 B 是刚才那半个包的尾巴！”于是把两半拼回整包 **$B_{\mathrm{burst}} = 120 + 44 = 164\text{ B}$**，且**绝不更新周期**！
> • 第 32 槽：真正的下一个 128 B 控制包首段（120 B）到达！此时 $\Delta t_{\mathrm{start}} = 32 > 20$（且 $B_{\mathrm{burst}} = 164 > 136$），退出合并！系统把上一包的真体积 **164 B** 提交给自适应宽度器，同时把真实间隔 **$\Delta_2 = 32$ 槽** 喂给公式 (2)！
>
> **再算公式 (2) 限幅 EWMA 的抗干扰魔力**：
> 假设基站已经稳稳学出 UE 2 周期 $\hat{T}_2 = 32$ 槽。突然有一次网络抖了一下，导致这包晚到了 18 槽（观测 $\Delta_2 = 50$ 槽，残差 $+18$）。如果没有限幅，均值会被一把拉歪；有了公式 (2) 的 `clip(..., -32/4, +32/4)`，残差最大只能按 **$+8$ 槽** 算，再乘平滑系数 $1/8$，周期只微调 $+8/8 = +1$ 槽（变成 33 槽，下一包正常 32 槽立刻拉回），**既能跟踪真实的慢速周期漂移，又绝不被偶发重传尖峰带偏**！

**表 3-5  公式 (1)(2) 名词与符号词典**

| 本段名词 / 缩写 / 符号 | 中文含义与大白话解释 |
| --- | --- |
| **EWMA** | Exponentially Weighted Moving Average（指数加权移动平均），通信/网络里最常用的轻量化在线平滑滤波器，只需保存 1 个旧均值，权重 $1/8$（即右移 3 位）计算极快。 |
| **Clipped（限幅**） | 给误差套上上下限（这里是 $\pm \hat{T}_i/4$），防止一次极端离群值把长期平均值一把扯坏。 |
| **$\hat{T}_i$ 与 $\hat{J}_i$** | 头上带小尖帽 `^` 在数学里统一表示“估计值”：$\hat{T}_i$ 是基站估计的终端 $i$ 发包周期（单位：时隙）；$\hat{J}_i$ 是估计的发包时间抖动幅度（单位：时隙）。 |
| **∨ 与 ∧** | 离散数学标准逻辑符号：`∨` 表示“或者（OR）”，`∧` 表示“并且（AND）”。 |

#### Section III-A（2）：三态到达窗口、双桶预算与间隔归一化轮转 —— 公式 (3) 与公式 (4)

> **【论文原文 & 精准中文翻译】**
>
> 2) Tri-State Window, Dual-Bucket Budget, and Normalized RR: After ≥ 4 bursts with bounded jitter $\hat{J}_i$ ≤ min(12, 0.25 $\hat{T}_i$), APP classifies elapsed slots $e_i$ into three states (treating unconverged or high-jitter UEs as fallback $S_{\mathrm{fb}}$) via Eq. (3), with asymmetric margins $w_{\mathrm{e}}$ = min(0.6 $\hat{T}_i$, max(18, κ $\hat{J}_i$)) and $w_{\mathrm{l}}$ = min(0.5 $\hat{T}_i$, max(8, κ $\hat{J}_i$)). Under PA-LUS-Budget, a 16-round sliding budget grants ρ_due = 80% to $S_{\mathrm{due}}$ and ρ_fb = 25% to $S_{\mathrm{fb}}$ while silencing $S_{\mathrm{out}}$. Under budget-free modes (PA-LUS / PA-LUS-Guard), inspired by lightweight fair queueing [15], candidates are ranked by an interval-normalized urgency key in Eq. (4), where $w_i$ counts rounds since UE i's last probe (32-slot default before convergence), focusing probes on fast control UEs without starving sporadic UEs.
>
> **精准中文翻译**：2）三态窗口、双桶预算与间隔归一化轮转：采样满 4 次逻辑突发且估计抖动满足周期性门限 $\hat{J}_i$ ≤ min(12, 0.25 $\hat{T}_i$) 时，APP 按距上次接收已过去的时隙数 $e_i$ 通过式（3）划分为三种窗口状态（未收敛或抖动超限的终端归入回退兜底态 $S_{\mathrm{fb}}$），其中非对称提前/滞后窗宽为 $w_{\mathrm{e}}$ = min(0.6 $\hat{T}_i$, max(18, κ $\hat{J}_i$)) 与 $w_{\mathrm{l}}$ = min(0.5 $\hat{T}_i$, max(8, κ $\hat{J}_i$))。在双桶预算模式（PA-LUS-Budget）下，16 轮滚动窗口为 $S_{\mathrm{due}}$ 分配 ρ_due = 80% 预算、为 $S_{\mathrm{fb}}$ 分配 ρ_fb = 25% 预算并静默 $S_{\mathrm{out}}$。在无硬预算轮转模式（PA-LUS / PA-LUS-Guard）下，借鉴轻量公平队列思想 [15]，按式（4）的间隔归一化紧迫度键值排序，其中 $w_i$ 为终端 i 距上次空探测的累计等待轮次（未收敛默认参考周期 32 槽），使探测密度自然向高频控制流倾斜同时不饿死稀疏流。

$$
W_i(t) = \begin{cases}
S_{\mathrm{fb}}, & \text{未收敛、抖动超限或 } e_i > 2\hat{T}_i + w_{\mathrm{l}}, \\
S_{\mathrm{due}}, & \hat{T}_i - w_{\mathrm{e}} \le e_i \le \hat{T}_i + w_{\mathrm{l}}, \\
S_{\mathrm{out}}, & \text{其他情况（窗外静默，暂不盲发探测）}.
\end{cases} \tag{3}
$$

$$
K_i^{\mathrm{probe}} = \left\lfloor \frac{256 \cdot w_i}{\max\!\left(8,\; \mathrm{round}(\hat{T}_i)\right)} \right\rfloor \tag{4}
$$

> **【手把手代数字算一遍】三态窗口（式 3）与间隔归一化轮转（式 4）怎么干活？**
>
> **先看式（3）三态窗口（相当于给每个终端装了“到点闹钟**”）：
> • 对 **UE 2（机械臂，周期 $\hat{T}_2 \approx 32$ 槽，实测抖动 $\hat{J}_2 \approx 4.7$ 槽**）：先查抖动 $4.7 \le \min(12, 0.25 \times 32 = 8)$，判定为**规整周期流**！算窗宽：提前窗 $w_{\mathrm{e}} = \min(19.2, \max(18, \dots)) = 18$ 槽，滞后窗 $w_{\mathrm{l}} = \min(16, \max(8, \dots)) \approx 8\text{–}10$ 槽。于是从第 14 槽到第 42 槽之间它进入 **临近到达态 $S_{\mathrm{due}}$** （闹钟响了！快提前发 DCI 等包来！），刚发完包的第 1–13 槽处于 **窗外静默态 $S_{\mathrm{out}}$** （刚交完货，暂时不会来新包，省下空探测！）。
> • 对 **UE 3（传感器，周期 160 槽 ± 40 槽随机波动**）：抖动太大超过 12 槽上限，永远待在 **回退兜底态 $S_{\mathrm{fb}}$**，在 `PA-LUS-Budget` 里只允许吃 25% 的小预算桶，绝不会去抢 UE 2 的 80% 专属大预算桶！
> • **为什么要“非对称（提前窗 18 槽 > 滞后窗 8 槽**）”？ 因为基站提前发 DCI 需要跨过 $k_2 = 4$ 槽准备期 + 下一个 DDDSU 槽对齐（5 槽）+ 协议栈软件处理提前量，所以必须“宁可提前半步等包，不能包到了才后知后觉”！
>
> **再看式（4）间隔归一化轮转（解决“4 ms 控制流 vs 20 ms 稀疏流”不公平难题**）：
> • 假设 UE 2（周期 32 槽）和 UE 3（周期 160 槽）都刚等了 **$w_2 = w_3 = 2$ 轮** 没拿到探测：
> - **旧版第 1 代 Base-RR（按绝对等待数排**）：两台都是 2 轮，平分秋色！结果 20 ms 才发一次包的 UE 3 拿走了一半探测，白白稀释了 4 ms 急着发包的 UE 2！
> - **PA-LUS 套用式（4**）：
> UE 2 紧迫分 = $\lfloor 256 \times 2 / 32 \rfloor = \mathbf{16}$；
> UE 3 紧迫分 = $\lfloor 256 \times 2 / 160 \rfloor = \mathbf{3}$！
> - **结果**：同样等 2 轮，UE 2 紧迫度是 UE 3 的 **5 倍**（正好等于周期比 $160/32 = 5$）！只有当 UE 3 攒够等了 11 轮（$\lfloor 256 \times 11 / 160 \rfloor = 17 > 16$）时才会轮到 UE 3 一次——既把高频探测精准喂给机械臂，又保证稀疏传感器绝不会被饿死！乘以 256 只是为了用纯整数移位除法避免慢速浮点计算。

#### Section III-A（3）：零硬编码载荷自适应探测宽度与高端逆向频域放置 —— 公式 (5)

> **【论文原文 & 精准中文翻译】**
>
> 3) Payload-Adaptive Probe Sizing and Reverse Placement: Using merged burst mean $\bar{B}_i^{\mathrm{burst}}$ (≥ 4 samples) and threshold $B_{\min}$ = TBS($N_{\min}$) − 8, APP computes the target probe bytes in Eq. (5), with $B_{\mathrm{margin}}$ = 16 B, $B_{\mathrm{cap}}$ = 320 B, and $N_{\min}$ = 5 PRBs. Without hardcoding, Eq. (5) keeps UE 1 (≥ 1200 B) and UE 3 (≈96 B) at 5 PRBs while sizing UE 2 (≈164 B → ≈180 B) via the active MCS TBS table to 8 PRBs (≈193 B TBS, capped at $N_{\mathrm{probe,max}}$ = 9). APP then places probes and secondary small UEs via high-end reverse contiguous PRB search downward from RB 64 to avoid low-band large-UE interference.
>
> **精准中文翻译**：3）载荷自适应探测宽度与逆向放置：利用合并后逻辑整包字节均值 $\bar{B}_i^{\mathrm{burst}}$（采样满 4 次）与单探测门槛 $B_{\min}$ = TBS($N_{\min}$) − 8，APP 通过式（5）计算目标探测字节需求，其中余量 $B_{\mathrm{margin}}$ = 16 B、上限 $B_{\mathrm{cap}}$ = 320 B、最小宽度 $N_{\min}$ = 5 PRB。无需任何硬编码，式（5）自动让 UE 1（≥1200 B）与 UE 3（约 96 B）保持 5 PRB，而把 UE 2（约 164 B → 约 180 B）经当前 MCS 下的 TBS 表反演精确扩容至 8 PRB（TBS 约 193 B，封顶 $N_{\mathrm{probe,max}}$ = 9）。随后 APP 从 RB 64 向低端执行高端逆向连续 PRB 搜索放置探测与次级小包，从频域上避开低端大包干扰。

$$
B_{\mathrm{target},i} = \begin{cases}
\left\lceil \bar{B}_i^{\mathrm{burst}} \right\rceil + B_{\mathrm{margin}}, & B_{\min} < \bar{B}_i^{\mathrm{burst}} \le B_{\mathrm{cap}}, \\
0 \; (\text{维持 } N_{\min}), & \text{其他情况}.
\end{cases} \tag{5}
$$

> **【手把手代数字算一遍】公式 (5) 怎么做到“零硬编码自动分化 5 / 8 / 5 PRB”？**
>
> 当前 MCS 9 下，最小宽度 $N_{\min} = 5$ PRB 的容量 $\mathrm{TBS}(5) \approx 123\text{ B}$，因此扩容门槛 $B_{\min} = 123 - 8 = \mathbf{115\text{ B}}$，上限 $B_{\mathrm{cap}} = \mathbf{320\text{ B}}$。把三台终端的合并包长直接代入区间 (**115 B, 320 B]**：
> • **UE 1（视觉大包，$\bar{B}_1^{\mathrm{burst}} \approx 1236\text{ B}$**）：$1236 > 320$（超上限！视觉大包本来就大，绝不能靠盲探测给它预留几十个 PRB 浪费频谱！）→ 返回 0，**自动保持 5 PRB**！
> • **UE 2（控制小包，$\bar{B}_2^{\mathrm{burst}} \approx 164\text{ B}$**）：$115 < 164 \le 320$（正好落入中小型控制包区间！）→ 算目标字节 $B_{\mathrm{target},2} = 164 + 16 = \mathbf{180\text{ B}}$ → 调用 OAI 标准函数按 MCS 9 反查最小 PRB 数：7 PRB 只能装 ~168 B（不够 180 B），**8 PRB 能装 ~193 B（≥ 180 B**！） → **自动精准收敛到 8 PRB**！
> • **UE 3（稀疏小包，$\bar{B}_3^{\mathrm{burst}} \approx 96\text{ B}$**）：$96 \le 115$（本来 5 PRB 就能一槽装完，何必多占车道！）→ 返回 0，**自动保持 5 PRB**！
> **你看，整个过程根本不需要知道“谁是机械臂、谁是摄像头”，换任何新终端进来它都能自动按包大小给自己量体裁衣**！

#### Section III-B（1）：基站本地纯标准 BSR 驻留时钟与严格 O(N) 复合排序 —— 公式 (6)

> **【论文原文 & 精准中文翻译】**
>
> 1) Standard BSR Local Dwell Clock and O(N) Sorting: Starting a gNB-local clock on SR or BSR: 0 → >0 transitions (resetting upon drain) yields capped dwell $\hat{D}_i^{\mathrm{BSR}}(t)$ ≤ 50 ms. Combined with unserved-round gap $g_i$, BIP scores known-backlog UEs via Eq. (6), with $\alpha_{\mathrm{age}}$ = 0.04 $\mathrm{ms}^{-1}$, $\alpha_{\mathrm{gap}}$ = 0.50, and hard promotion (bit 63 set) whenever $g_i$ ≥ 4. Exploiting IEEE-754 order preservation for positive doubles, BIP and APP execute a 16-pass 4-bit radix sort with zero-difference nibble skipping, guaranteeing O(16N + N_avail) = O(N) time with zero heap allocation.
>
> **精准中文翻译**：1）纯标准 BSR 本地驻留时钟与 O(N) 排序：在终端触发 SR 或 BSR 首次由 0 转正时在基站本地启动计时（积压清空即复位），获得封顶连续驻留时长 $\hat{D}_i^{\mathrm{BSR}}(t)$ ≤ 50 ms。结合离散未服务轮次欠账 $g_i$，BIP 通过式（6）为已知积压终端打分，其中 $\alpha_{\mathrm{age}}$ = 0.04 $\mathrm{ms}^{-1}$、$\alpha_{\mathrm{gap}}$ = 0.50，且每当 $g_i$ ≥ 4 时置位最高位（bit 63）实现防饥饿硬置顶。利用 IEEE-754 正双精度浮点数二进制位模式严格保序的性质，BIP 与 APP 统一执行带零差异半字节跳过的 16 轮 4-bit 基数排序，严格保证 O(16N + N_avail) = O(N) 线性时间且零动态堆内存分配。

$$
\Psi_i = \frac{\mathrm{TBS}_i}{\bar{R}_i}\left(1 + \alpha_{\mathrm{age}} \hat{D}_i^{\mathrm{BSR}}(t) + \alpha_{\mathrm{gap}} g_i\right) \tag{6}
$$

> **【大白话拆解 + 手算】没改 UE 固件拿不到 HOL，BIP 怎么“反杀”私有 HOL 算法？什么又是 IEEE-754 基数排序？**
>
> **妙招 1：在基站自己家里偷摆一只“秒表”（本地 BSR 驻留计时 $\hat{D}_i^{\mathrm{BSR}}(t)$**）：
> 虽然标准 BSR 不告诉基站包在手机里等了多久，但基站自己明明知道“我是在哪一帧哪一槽第一次看见你举手（SR）或 BSR 变正的”！从那一刻起，基站本地记个时间戳，每过 1 槽加 0.125 ms，直到把你清空才归零！再配上“你连续几轮有货却没轮到你发”的欠账数 $g_i$：
> • 举个例子：某 UE 积压已滞留 10 ms、且连续 2 轮没排上队（$g_i=2$），它的紧迫放大倍率 = $1 + 0.04 \times 10 + 0.50 \times 2 = \mathbf{2.4\text{ 倍}}$！如果连续 **4 轮** 没排上（$g_i \ge 4$），直接把 64 位排序整数的最高位（bit 63）打成 1，瞬间变成宇宙第一优先级强行置顶，**彻底杜绝任何终端被无限期饿死**！
>
> **妙招 2：什么是“IEEE-754 位模式保序 + 16 轮 4-bit 基数排序”？（为什么比快速排序快且稳**？）
> • 计算机里正小数（`double`，64 位）按 IEEE-754 标准存储有一个绝妙数学性质：**只要两个数都是正数，把它们的 64 个 0/1 比特直接当成 64 位无符号整数比大小，大小顺序和原小数完全一模一样**！（代码里只需一行 `memcpy` 零开销转换）。
> • 常规快速排序（`qsort`）要不停做浮点比较，平均 $O(N \log N)$、最坏退化到 $O(N^2)$，耗时会抖动；而 **基数排序（Radix Sort**） 根本不做两两比较，直接把 64 位整数切成 **16 组、每组 4 bit（0~15 共 16 个桶**） 按桶分拣，而且通过异或掩码自动跳过所有终端比特完全相同的组——耗时严格与终端数 $N$ 成线性正比 $O(N)$，全程使用栈上固定数组（零 `malloc` 堆分配），稳得像瑞士手表！

#### Section III-B（2）：同槽动态 PRB 收口、2 PRB 保护带与 DTX 冷却状态机 —— 公式 (7) 与公式 (8)

> **【论文原文 & 精准中文翻译】**
>
> 2) Dynamic PRB Capping, Guard Band, and DTX Cooldown: When $M_{\mathrm{rem}}$ ≥ 2, a large UE has BSR > 1000 B, a co-scheduled small UE or eligible probe exists, and $d_{\mathrm{guard}}[k]$ = 0, BIP caps the large UE's PRBs via Eq. (7), where $N_{\mathrm{guard}}$ = 2 PRBs forms an explicit frequency guard band and +1 respects the top sentinel (yielding 55 + 2 + 8 PRBs for 8-PRB control probes, or full 66 PRBs when solo). Any large-UE PUSCH DTX/missing-TB event reloads a cell cooldown counter in Eq. (8) that temporarily pauses capping to clear retransmissions. Algorithm 1 outlines the per-slot O(N) execution.
>
> **精准中文翻译**：2）动态 PRB 收口、保护带与 DTX 冷却：当本槽剩余名额 $M_{\mathrm{rem}}$ ≥ 2、大包终端 BSR > 1000 B、存在同槽待发小包或合法待发探测且冷却计数 $d_{\mathrm{guard}}[k]$ = 0 时，BIP 通过式（7）收口大包的连续 PRB 上限，其中 $N_{\mathrm{guard}}$ = 2 PRB 构成显式频域保护带，+1 遵循顶部哨兵边界（8 PRB 控制探测下构成 55 + 2 + 8 PRB，无次级候选时则独占全部 66 PRB）。任何大包终端 PUSCH DTX/无 TB 漏检事件都会按式（8）重载小区冷却计数器，暂时停止收口以快速清退重传。算法 1 总结了逐槽 O(N) 执行流程。

$$
N_{\mathrm{limit}}^{\mathrm{large}} = N_{\mathrm{avail}} - \left(\max\!\left(N_{\mathrm{req,max}},\; N_{\min}\right) + N_{\mathrm{guard}} + 1\right) \tag{7}
$$

$$
d_{\mathrm{guard}}[k+1] = \begin{cases}
G_{\mathrm{dtx}}, & \text{大积压 UE 触发 DTX / 无 TB 漏检}, \\
\max\!\left(d_{\mathrm{guard}}[k] - 1,\; 0\right), & \text{其他情况（每上行调度轮递减 1）}.
\end{cases} \tag{8}
$$

> **【手把手代数字算一遍】式（7）的 55 + 2 + 8 + 1 = 66 与式（8）DTX 冷却“防连锁车祸”**
>
> **代入式（7**）：载波总宽 $N_{\mathrm{avail}} = 66$，当前待发探测最大宽度 $N_{\mathrm{req,max}} = 8$（UE 2），最小宽 $N_{\min} = 5$，保护带 $N_{\mathrm{guard}} = 2$，OAI 顶部哨兵边界 $+1$（源码 `find_residual_probe_rbs_high` 要求 `rbStart + req_rb < bwp_size`，即不能触碰最高索引 RB 65）：
> • $N_{\mathrm{limit}}^{\mathrm{large}} = 66 - (\max(8, 5) + 2 + 1) = 66 - 11 = \mathbf{55\text{ PRB}}$！
> • 精确排布（回头看第一篇图 1-1）：**RB 0–54（UE 1 大包 55 PRB） | RB 55–56（2 PRB 空保护带） | RB 57–64（UE 2 8 PRB 直发） | RB 65（1 PRB 顶部哨兵**）！
> • 如果当前这个槽没有小包要发、也不需要盲探测，式（7）自动关闭，UE 1 立刻收回全部 **66 PRB**，一丁点频谱不浪费！
>
> **代入式（8）DTX 冷却状态机（就像高速上大货车爆胎时，先让旁道清空 32 拍让它安全靠边**！）：
> • 在 `PA-LUS-Guard`（$G_{\mathrm{dtx}} = 32$）下，只要基站观测到大包终端（BSR > 1000 B）突然发生一次无 TB 漏检（DTX），冷却计数器立刻满血重载为 **$d_{\mathrm{guard}} = 32$**；
> • 接下来连续 **32 个上行调度轮**（约 $32 \times 0.625\text{ ms} = 20\text{ ms}$）里，$d_{\mathrm{guard}} > 0$，暂时不强行把 UE 1 压成 55 PRB 跟小包硬拼同槽，让 UE 1 独占完整频带迅速清完重传积压、恢复平稳；32 轮后 $d_{\mathrm{guard}}$ 归零，自动无缝恢复 55+2+8 高效复用！
> • **实测效果惊人**：仅仅这一条 3 行代码的冷却机，把 UE 2 无 TB 漏检从 **227 次砍到 56 次（-75.3%**），把 UE 3 尾时延从 **29.64 ms 砍到 11.67 ms（-60.6%**）！

#### 算法 1（Algorithm 1：PA-LUS 逐上行槽 O(N) 调度主流程）逐行大白话解读

**表 3-6  Algorithm 1 逐步骤英文伪代码与大白话对照解读**

| 步骤 | 论文 Algorithm 1 原文动作 | 大白话翻译：基站这一步到底在干嘛？ |
| --- | --- | --- |
| **输入** | Active UEs *U*, seats $M_{\mathrm{rem}}$ ← $G$, free RBs $R$, $d_{\mathrm{guard}}$, mode | 准备本轮排班：拿到在线终端名单、2 张通行证名额、66 条空闲车道位图、当前冷却倒计时和运行模式（轮转/双桶）。 |
| **第 1 步** | Update $\hat{D}_i^{\mathrm{BSR}}$, $g_i$, $N_{\mathrm{req},i}$ via (1)–(5); find $N_{\mathrm{req,max}}$ | 先盘点每台终端：更新本地 BSR 秒表、未服务欠账、各自算出的自适应探测宽度（5/8/5 PRB），并记住本轮最宽需要多少 PRB（8 PRB）。 |
| **第 2 步** | Allocate HARQ retx and explicit SRs first; update $M_{\mathrm{rem}}$ and $R$ | **硬性铁律**：如果谁有物理层重传（HARQ）或刚刚举了手（SR），天大地大它们最大！先发证，扣减名额和车道。 |
| **第 3 步**；（BIP 阶段） | Score $\mathrm{BSR}_i>0$ UEs via (6) (bit 63 set if $g_i$≥4); 16-pass radix sort | 把所有报了正 BSR 库存的终端按式（6）算综合分（等够 4 轮直接置顶），用极速 16 轮 $O(N)$ 基数排序排好队。 |
| **第 4 步**；（BIP 分配） | Loop sorted UEs: if large (>1000 B) & $M_{\mathrm{rem}}$≥2 & $d_{\mathrm{guard}}$=0 & secondary exists → cap via (7) from RB 0; else if small & large active → reverse from RB 64 | 依次给排好队的终端发车道：① 轮到视觉大包且有次级小包/探测等着、又不在冷却期 → 按式（7）收口到 55 PRB，放低端 RB 0 起步；② 轮到次级小包且低端有大包 → 从高端 RB 64 倒着塞进去，远离低端干扰；③ 获配终端的欠账 $g_i$ 清零，名额减 1。 |
| **第 5 步**；（APP 阶段） | If $M_{\mathrm{rem}}$>0: filter probes by (3) (dual-bucket if Budget); radix-sort by (4); reverse-allocate $N_{\mathrm{req},i}$ from RB 64 downward; check CCE/HARQ/TDA; emit standard UL DCI | 如果已知有货的都安排完了、手里还剩空闲名额：启动 APP 主动探测！按三态窗/双桶预算筛选候选，按式（4）归一化紧迫分基数排序，从高端 RB 64 倒着切出 $N_{\mathrm{req},i}$（如 UE 2 切 8 PRB），完整通过原版 CCE/HARQ/时域校验后发出标准 3GPP DCI！ |
| **第 6 步** | Increment $g_i$ for unserved $\mathrm{BSR}_i>0$ UEs; step $d_{\mathrm{guard}}$ via (8) | 收尾记账：有正 BSR 但本轮没抢到名额的终端欠账 $g_i$ 加 1（下轮更有机会置顶），并把冷却计数器 $d_{\mathrm{guard}}$ 减 1。 |

### 3.4 第四节：实验评估（Section IV. Experimental Evaluation）逐段精解

#### Section IV-A：实验协议与 12 组对照方案谱系

> **【论文原文 & 精准中文翻译】**
>
> All evaluations run on the frozen 3-UE OAI + VRTSIM 1.0 testbed (120 kHz, DDDSU, 66 PRBs, MCS ≤ 9, G = 2) over three paired random seeds (2–30 s window, ≈27k packets/run; 12 schemes × 3 rounds = 36 valid runs, plus 3 No-Probe runs). The 12 schemes cover: (i) standard-BSR PA-LUS family: PA-LUS ($G_{\mathrm{dtx}}$ = 0), PA-LUS-Guard ($G_{\mathrm{dtx}}$ = 32), and PA-LUS-Budget ($G_{\mathrm{dtx}}$ = 8); (ii) ablations: PA-LUS-Fix5-RR/Bud, Base-RR/Bud, and APP-RR (PF); (iii) proprietary-HOL baselines (modified UE firmware atop APP-RR): M-LWDF, EDF, and QUEST [13]; and (iv) legacy baselines: PF-Legacy and No-Probe.
>
> **精准中文翻译**：所有实验均在冻结的三终端 OAI + VRTSIM 1.0 测试床（120 kHz、DDDSU、66 PRB、MCS ≤ 9、G = 2）上以三组完全一致的配对随机种子运行（2–30 s 稳态窗，单轮约 2.7 万关联包；12 组方案 × 3 轮 = 36 个有效正式轮，另含 3 轮 No-Probe 零探测对照）。12 组方案覆盖四类：（i）纯标准 BSR PA-LUS 家族：PA-LUS（$G_{\mathrm{dtx}}$=0）、PA-LUS-Guard（$G_{\mathrm{dtx}}$=32）与 PA-LUS-Budget（$G_{\mathrm{dtx}}$=8）；（ii）逐项消融变体：PA-LUS-Fix5-RR/Bud、Base-RR/Bud 与 APP-RR (PF)；（iii）私有 HOL 强对照（在 APP-RR 底座上改写 UE 固件）：M-LWDF、EDF 与 QUEST [13]；（iv）原版基线：PF-Legacy 与 No-Probe。

> **【大白话拆解：什么叫“同种子三轮配对实验”与“2–30 s 稳态窗”？】**
>
> • **为什么要跑 3 轮、还必须用“完全一样的随机种子（Paired Seeds**）”？
> UE 2 的发包间隔有 ±0.2 ms 随机抖动，UE 3 有 ±5 ms 随机抖动。如果 A 算法随机抽到一局“风平浪静”的发包序列，B 算法随机抽到一局“正好撞车”的序列，那对比就不公平！用 3 组冻结好的随机种子（Round 1 / Round 2 / Round 3），等于让 12 位选手**跑完全相同的 3 条赛道**，再算 3 轮均值 ± 样本标准差（SD），既公平又把偶然波动暴露得清清楚楚！
>
> • **为什么舍弃前 2 秒、只统计 2–30 s 窗**？
> 刚开始发包的前 2 秒处于预热期（建立流量统计、周期采样收敛、TCP/协议栈冷启动），行业标准测量做法是舍弃预热窗，统计稳定后的 28 秒（每轮合计约 27,000 个跨层关联包：UE 1 约 18,660 包、UE 2 约 7,000 包、UE 3 约 1,400 包），且**绝不删慢包、绝不挑好轮凑数**！
>
> • **为什么要拉 12 组这么多方案做对照**？
> 论文最怕审稿人问：“你加了七个机制，我怎么知道每个机制是不是真有用？还是你瞎堆代码碰巧蒙对了？”把 PA-LUS 的部件像拆积木一样一块一块拆掉（`PA-LUS` → 拆掉自适应 8 PRB 变 `Fix5` → 拆掉归一化轮转和预留变 `Base` → 拆掉 BIP 变 `APP-RR` → 拆掉公平探测变 `PF-Legacy` → 拆掉探测变 `No-Probe`），再把业界/学界“开外挂改终端固件”的三大强敌（`M-LWDF / EDF / QUEST`）拉来同台跑，每一分收益是谁赚的清清楚楚！

#### 表 3-7（对应论文 Table I）：十二组方案三轮配对实测全景总表与逐列读表指南

**表 3-7  十二组上行调度方案三轮配对正式实测全景对比表（2–30 s 统计窗，均值 ± 样本 SD）**

| 调度方案；（信令口径） | UE 2；≤2 ms；(%) | UE 2；≤4 ms；(%) | UE 2；UL 均值；(ms) | UE 2；UL P99；(ms) | UE 2；DL P99；(ms) | UE 2；RTT P99；(ms) | UE 1；RTT P99；(ms) | UE 3；RTT P99；(ms) | 空探测；(千次) | UE 2；无 TB；(次) | CPU；均值/P99；(µs) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **PA-LUS**；(标准, $G_{\mathrm{dtx}}$=0) | 53.00；±1.27 | **93.25**；±1.86 | **1.75**；±0.20 | 21.18；±5.93 | 26.17；±3.25 | 34.47；±5.34 | 110.98；±11.49 | 29.64；±11.77 | 41.03；±2.47 | 227.0；±64.0 | 11.34 /；20.64 |
| **PA-LUS-Guard**；(标准, $G_{\mathrm{dtx}}$=32) | 49.91；±4.73 | **90.57**；±0.44 | 1.88；±0.05 | **18.62**；±1.05 | 25.95；±5.22 | 35.24；±4.62 | 120.93；±12.11 | 11.67；±3.89 | 39.33；±2.82 | **56.0**；±23.4 | 11.19 /；19.51 |
| **PA-LUS-Budget**；(标准, $G_{\mathrm{dtx}}$=8) | **60.20**；±3.09 | 83.22；±0.96 | 2.32；±0.22 | 26.55；±4.79 | 28.88；±3.13 | 41.67；±6.66 | 112.27；±8.93 | 17.62；±16.15 | 39.26；±2.44 | 108.7；±18.2 | 11.52 /；19.85 |
| PA-LUS-Fix5-RR；(固定5RB消融) | 1.59；±0.93 | 89.23；±3.01 | 2.94；±0.49 | 25.13；±7.96 | 23.05；±3.74 | 33.81；±4.07 | **98.66**；±4.76 | 15.25；±9.95 | 38.10；±3.76 | 134.3；±50.0 | 8.92 /；17.11 |
| PA-LUS-Fix5-Bud；(固定5RB预算) | 1.64；±0.13 | 81.66；±1.05 | 3.14；±0.24 | 25.16；±4.30 | 24.62；±4.22 | 37.09；±1.03 | 111.40；±15.77 | 14.68；±10.71 | **28.92**；±0.83 | 127.3；±15.6 | 10.41 /；19.05 |
| *APP-RR+M-LWDF*；(私有 HOL) | 0.48；±0.12 | 74.09；±2.43 | 3.23；±0.13 | 20.64；±4.33 | **10.62**；±9.95 | **28.62**；±4.37 | 104.65；±6.04 | **6.92**；±0.21 | 35.82；±2.28 | 40.7；±10.6 | 8.26 /；14.93 |
| *APP-RR+EDF*；(私有 HOL) | 0.35；±0.05 | 68.37；±6.07 | 3.40；±0.39 | 18.17；±12.41 | 22.15；±10.02 | 34.48；±13.79 | 102.11；±15.26 | 13.50；±10.46 | 34.87；±2.55 | 43.3；±42.3 | 8.22 /；14.81 |
| *APP-RR+QUEST*；(私有 HOL) | 0.26；±0.21 | 69.65；±1.10 | 3.54；±0.15 | 25.13；±4.88 | 24.65；±2.89 | 37.94；±0.72 | 105.41；±1.87 | 8.00；±0.60 | 33.14；±2.39 | 47.3；±22.9 | 8.18 /；14.70 |
| Base-RR；(基础双模块) | 0.49；±0.37 | 68.09；±5.84 | 3.58；±0.22 | 27.29；±5.58 | 28.45；±3.42 | 39.84；±4.29 | 107.02；±5.97 | 7.57；±0.42 | 33.42；±3.54 | 73.0；±17.1 | 8.30 /；16.40 |
| Base-Bud；(基础单桶预算) | 0.12；±0.10 | 52.15；±2.17 | 4.06；±0.11 | 26.25；±2.60 | 26.64；±2.46 | 37.27；±2.75 | 106.97；±7.28 | 8.56；±0.96 | 21.53；±0.18 | 53.0；±4.0 | 7.85 /；15.55 |
| APP-RR (PF)；(单探测消融) | 0.34；±0.26 | 68.19；±5.51 | 3.39；±0.27 | 20.85；±10.75 | 28.14；±6.17 | 38.63；±9.57 | 111.82；±18.01 | 11.48；±8.19 | 32.45；±0.69 | 51.0；±20.1 | 8.22 /；15.49 |
| PF-Legacy；(原版 OAI 基线) | 0.01；±0.01 | 28.92；±0.27 | 5.21；±0.23 | 28.26；±6.30 | 29.58；±1.18 | 45.39；±3.65 | 113.94；±3.98 | 13.93；±10.04 | 34.22；±1.66 | 54.0；±12.5 | 8.35 /；15.82 |

> 注：全部 12 组方案 UE 1 视觉有效上行吞吐均稳在 6.396–6.400 Mbps（零吞吐损失）；另测零探测基线 No-Probe（三轮配对均值）UE 2 ≤4 ms 为 27.81 ± 0.76%、UL P99 为 33.92 ± 3.97 ms、RTT P99 为 52.48 ± 6.36 ms、空探测严格为 0。斜体组需改写 UE 固件透传私有 16-bit HOL。

> **【教你 30 秒一眼看穿这张大表的“5 个核心胜负点”】**
>
> • **看第 2 列（UE 2 ≤ 2 ms**）：上面前三行（PA-LUS 家族）全在 **49.9%–60.2%**，从第 4 行往下全部暴跌到 **0.01%–1.64%**！一条断崖般的分水岭，直观证明了 8 PRB 一槽直发的代际碾压！
>
> • **看第 3 列（UE 2 ≤ 4 ms**）：从最底行原版 PF-Legacy 的 **28.92%** → 中间私有 HOL M-LWDF 的 **74.09%** → Fix5-RR 的 **89.23%** → 顶行 PA-LUS 的 **93.25%** 与 PA-LUS-Guard 的 **90.57 ± 0.44%** （注意 ±0.44% 稳得惊人！）。
>
> • **看第 5 列（UE 2 UL P99）vs 第 6/7 列（DL P99 / RTT P99**）：这是答辩时老师最可能问的细节！你可能会疑惑：“为什么私有 HOL M-LWDF 的总 RTT P99 是 28.62 ms，比 PA-LUS-Guard 的 35.24 ms 低？”**答案就在第 5 列和第 6 列**！ 盯住第 5 列纯上行 UL P99：**PA-LUS-Guard 是 18.62 ± 1.05 ms，已经明显击败了 M-LWDF 的 20.64 ± 4.33 ms**！ 而 M-LWDF 总 RTT 低纯粹是因为第 6 列**下行 DL P99** 某轮碰巧没撞上 VRTSIM 5 秒下行尖峰（看它极大波动 `10.62 ± 9.95 ms`，标准差接近均值本身！）。我们做的纯上行调度器，在上行战场已经干脆利落地赢了！
>
> • **看第 9 列 & 第 11 列（UE 3 RTT P99 & UE 2 无 TB 漏检**）：对比第 1 行 `PA-LUS (G=0)` 和第 2 行 `PA-LUS-Guard (G=32)`——无 TB 漏检从 **227 降到 56**，UE 3 尾时延从 **29.64 ms 降到 11.67 ms**，直观看到 32 轮 DTX 冷却立大功！
>
> • **看最后 1 列（CPU 均值 / P99**）：所有 PA-LUS 仅 **11.19–11.52 µs / 19.51–20.64 µs**，只比原版 PF（8.35 µs）多了区区 3 微秒，离 125 µs 的时隙死线远着呢！

#### Section IV-B：端到端时延对比与逐项消融分析（附 Fig. 3 与 Fig. 4 读图教程）

> **【论文原文 & 精准中文翻译】**
>
> Table I, Fig. 3, and Fig. 4 yield four key insights:
> 1) Sub-2 ms Breakthrough via One-Shot Probing: PF-Legacy reaches only 28.92% ≤ 4 ms delivery. While PA-LUS-Fix5-RR lifts ≤ 4 ms delivery to 89.23%—already beating all proprietary-HOL baselines—5-PRB splitting caps ≤ 2 ms at 1.59%–1.64%. Enabling PA-LUS burst merging and adaptive 8-PRB sizing shifts UE 2's CDF sharply left (Fig. 3(b)), boosting ≤ 2 ms delivery to 49.91%–60.20% (+48–59 pp over Fix5 and M-LWDF) and cutting UL mean latency ≈40% to 1.75–1.88 ms. PA-LUS ($G_{\mathrm{dtx}}$ = 0) peaks at 93.25±1.86% ≤ 4 ms (+64.33 pp over PF-Legacy) with lossless 6.40 Mbps UE 1 vision throughput.
> 2) PA-LUS-Guard Beats Proprietary-HOL M-LWDF: Activating 32-round cooldown (PA-LUS-Guard) sustains 90.57±0.44% ≤ 4 ms delivery (4× tighter SD), cuts UE 2 missing-TB events by 75.3% (227→56), reduces UE 3 RTT P99 by 60.6% (29.64→11.67 ms), and achieves 18.62±1.05 ms UE 2 UL P99—beating proprietary-HOL M-LWDF (20.64±4.33 ms) with 4× lower variance and only 4.84±0.57% slow (>8 ms) packets.
> 3) Negative Ablation: Keeping fixed 5-PRB probes with 25%/35% post-RX cooldown (Fix5-Cooldown) triggered 12.4k–16.7k $S_{\mathrm{due}}$ grants yet collapsed to 58.35%–59.72% ≤ 4 ms (−23 pp vs. Fix5-Bud) because its learned period remained trapped at 15.07 slots, confirming fragmentation removal is essential.
> 4) Probe-Overhead Pareto Frontier: In Fig. 4, PA-LUS-Guard (39.3k probes, 18.62 ms) dominates the standard-BSR frontier past HOL M-LWDF. Overhead-sensitive deployments can select knee point PA-LUS-Fix5-Bud (28.92k probes, −19.3% vs. M-LWDF, 81.66% 4 ms), while ultra-fast ≤ 2 ms control favors PA-LUS-Budget (60.20%).
>
> **精准中文翻译**：表 I、图 3 与图 4 提炼出四项核心结论：
> 1）自适应一槽直发打通 ≤ 2 ms 极速区间：原版 PF-Legacy 仅达 28.92% 的 4 ms 达标率；固定 5 PRB 消融 PA-LUS-Fix5-RR 虽已以 89.23% 超越全部私有 HOL 基线，但受制于 5 PRB 拆包，≤ 2 ms 占比仅 1.59%–1.64%。启用 PA-LUS 分段合并与 8 PRB 自适应扩容后，UE 2 经验分布曲线剧烈左移（图 3(b)），≤ 2 ms 达标率跃升至 49.91%–60.20%（较 Fix5 与 M-LWDF 提升 48–59 个百分点），上行均值砍去约 40% 至 1.75–1.88 ms；PA-LUS（$G_{\mathrm{dtx}}$=0）以 93.25±1.86% 创全场最高 4 ms 达标率（+64.33 个百分点），且 UE 1 视觉净吞吐无损维持 6.40 Mbps。
> 2）PA-LUS-Guard 在纯标准 BSR 下正式反超私有 HOL M-LWDF：开启 32 轮 DTX 冷却后，PA-LUS-Guard 将 4 ms 达标率稳在 90.57±0.44%（标准差缩窄 4 倍），将 UE 2 无 TB 漏检压降 75.3%（227→56）、UE 3 RTT P99 压降 60.6%（29.64→11.67 ms），并将 UE 2 上行单向 P99 压至 18.62±1.05 ms——正式击败改写 UE 固件的私有 HOL M-LWDF（20.64±4.33 ms）且方差缩窄 4 倍以上，超 8 ms 慢包降至 4.84±0.57%。
> 3）负向消融反证根因：保持固定 5 PRB 并叠加 25%/35% 发后冷却的负向消融 Fix5-Cooldown 虽触发了 1.24–1.67 万次 $S_{\mathrm{due}}$ 探测，但因学到的周期仍困在 15.07 槽，4 ms 达标率反跌至 58.35%–59.72%（较 Fix5-Bud 倒退 23 个百分点），证实消除拆包是前提。
> 4）探测开销—时延帕累托前沿：图 4 中 PA-LUS-Guard（39.3k 探测，18.62 ms）占据标准 BSR 支配点并突破私有 HOL M-LWDF 边界；对探测开销极敏感的场景可选拐点 PA-LUS-Fix5-Bud（28.92k 探测，省 19.3%，4 ms 达标 81.66%），追求极致 ≤ 2 ms 控制则首选 PA-LUS-Budget（60.20%）。

![图 3-2  三类异构工业终端端到端 RTT 经验 CDF 对比（对应论文 Fig. 3）——注意看中图 UE 2 红/绿实线在 2 ms 竖线处一飞冲天](../插图/PA-LUS_图3-2_三终端ECDF曲线.png)

![图 3-3  空探测授权开销与 UE 2 时延性能帕累托前沿（右图对应论文 Fig. 4）——越靠左下角（省探测+低 P99）越优](../插图/PA-LUS_图3-3_帕累托前沿.png)

> **【手把手教你读懂图 3-2（ECDF）和图 3-3（帕累托前沿）】**
>
> • **怎么读图 3-2（三终端 ECDF**）：
> ① 看中图 `(b) UE 2 控制小包`：横轴画了两条虚线——绿色 `2 ms` 和红色 `4 ms`。在 `2 ms` 竖线位置，所有旧算法（灰虚线 PF-Legacy、橙线 Base、紫线私有 HOL M-LWDF、蓝线 Fix5）全都趴在地板 `y ≈ 0` 上；而三条 **PA-LUS 家族实线/点划线** 在 `2 ms` 处瞬间垂直拉升到 `y = 0.50–0.60`！
> ② 看左图 `(a) UE 1 视觉大包`：所有曲线几乎重合（甚至 `PA-LUS-Guard` 在中低段更靠左上），证明“照顾 UE 2 没有牺牲视觉大包正常体验”。
> ③ 看右图 `(c) UE 3 突发小包`：曲线都在 5–10 ms 内迅速贴近 1.0，稀疏告警流同样稳健。
>
> • **怎么读图 3-3（帕累托前沿**）：
> 看右图 `(b) UE 2 上行 UL P99 vs 空探测开销`：横轴越往左越省探测，纵轴越往下尾时延越低，所以**左下角是天堂**。绿色虚线串起了所有纯标准 BSR 的最优帕累托前沿（`No-Probe` → `Base-Bud` → `Fix5-Bud` → **`PA-LUS-Guard` 红五角星**）；你可以亲眼看到，紫色三角形（改了终端固件的私有 HOL M-LWDF）已经被咱们的纯标准 BSR 红五角星 **`PA-LUS-Guard`** 甩在上方了！

#### Section IV-C：白盒内部机制核验、尾时延上下行归因与实时复杂度（附 Fig. 5）

> **【论文原文 & 精准中文翻译】**
>
> Fig. 5 provides white-box eBPF confirmation: (i) without hardcoding, PA-LUS differentiates UE 1/2/3 to 5/8/5 PRBs at 96.9%–100.0% accuracy (Fig. 5(a)), restoring UE 2's learned period to 31.62–31.90 slots (<1.2% error vs. 32 slots) and locking 19,672 $S_{\mathrm{due}}$ probes/run under PA-LUS-Budget; and (ii) 4,225–6,557 dynamic PRB caps/run plus $G_{\mathrm{dtx}}$ = 32 cooldown cut missing-TB errors by 75.3% (Fig. 5(b)).
> Per-packet attribution of the slowest 1% RTT samples (Fig. 5(c)) proves that 60.2%–70.5% of remaining extreme RTTs are now downlink-dominated (DL P99 = 25.95–28.88 ms vs. UL P99 = 18.62–21.18 ms), clustering at periodic ≈5 s PHY perturbations. This explains M-LWDF's high-variance DL P99 (10.62±9.95 ms); isolating the uplink confirms PA-LUS-Guard's clear superiority. Finally, Table I shows PA-LUS executes in 11.19–11.52 µs mean (<9.2% of 125 µs) and 19.51–20.64 µs P99, preserving >83% real-time CPU headroom.
>
> **精准中文翻译**：图 5 提供了白盒 eBPF 核验：（i）在零硬编码下，PA-LUS 将 UE 1/2/3 自动分化为 5/8/5 PRB，准确率高达 96.9%–100.0%（图 5(a)），将 UE 2 学到的周期精准恢复至 31.62–31.90 槽（距真实 32 槽误差 < 1.2%），并使 PA-LUS-Budget 每轮稳定锁定 19,672 次 $S_{\mathrm{due}}$ 精准探测；（ii）单轮 4,225–6,557 次动态 PRB 收口配合 $G_{\mathrm{dtx}}$ = 32 冷却将无 TB 漏检错误削减 75.3%（图 5(b)）。
> 对最慢 1% RTT 样本执行逐包上下行归因（图 5(c)）证实，剩余极端 RTT 中 60.2%–70.5% 现已由下行段主导（DL P99 = 25.95–28.88 ms 高于已优化至 18.62–21.18 ms 的上行 UL P99），且高度聚集在约 5 s 周期的 PHY 扰动窗口。这解释了 M-LWDF 高方差下行 P99（10.62±9.95 ms）的由来；剥离下行后聚焦纯上行段，PA-LUS-Guard 优势确凿。最后，表 I 显示 PA-LUS 调度均值仅 11.19–11.52 µs（不足 125 µs 的 9.2%）、P99 仅 19.51–20.64 µs，留有超 83% 的实时 CPU 余量。

![图 3-4  PA-LUS 核心内部机制白盒核验（对应论文 Fig. 5）：（a）5/8/5 自动分化；（b）DTX 冷却降噪；（c）最慢 1% 尾时延归因](../插图/PA-LUS_图3-4_白盒机制与尾时延归因.png)

> **【大白话拆解：什么叫“白盒核验”与“剩余长尾转移到下行”？】**
>
> • **什么叫“白盒核验（White-box Verification**）”？
> 如果只给你看“端到端时延变快了”，那叫“黑盒结果”——万一是碰巧呢？我们用 eBPF 探针直接钻进基站 MAC 肚子里面把内部计数器全拍了出来：你设计的 5/8/5 自动分化到底命中了多少？**96.9%–100.0%**！ 你设计的分段合并到底把周期救回 32 槽了吗？**31.62–31.90 槽（误差 < 1.2%**）！ 你设计的动态收口到底触发了吗？**每轮精准触发 4,225–6,557 次**！ 每一环内部机制都和公式推导严丝合缝，彻底堵死“黑盒调参巧合”质疑！
>
> • **什么叫“最慢 1% 尾时延 60.2%–70.5% 已转由下行主导**”？
> 我们把每轮最慢的 1% 往返包（大约 70 个极慢包）一个个拎出来，分别对比它们自己的“上行段耗时 $D_n^{\mathrm{UL}}$”和“下行段耗时 $D_n^{\mathrm{DL}}$”，发现 **60.2%–70.5% 的极慢包其实是下行段慢（不是上行慢**！），而且发生时间像闹钟一样每隔约 5 秒钟准点出现一次（来自 VRTSIM/OAI 物理层周期同步抖动引发的下行 RLC AM 重传等待）。这说明：**我们把上行链路已经打磨到极高水准，瓶颈已经成功“推给了下行**”，为下一步做上下行跨层协同优化指明了精确靶点！

### 3.5 第五节：结论与展望（Section V. Conclusion）逐段精解

> **【论文原文 & 精准中文翻译】**
>
> We proposed PA-LUS, an O(N) uplink MAC scheduler strictly compliant with standard 3GPP SR/BSR and zero UE firmware changes. Through full-stack OAI + VRTSIM 1.0 dissection, we resolved fixed-order probing starvation, 66-PRB slot saturation coupled with 5-PRB control-packet splitting, and adjacent low-band DTX noise. Paired 36-run evaluations show automatic 5/8/5-PRB sizing, 49.91%–60.20% ≤ 2 ms delivery, 93.25% peak ≤ 4 ms delivery, and 18.62 ms UL P99—beating proprietary-HOL M-LWDF at 11.2 µs CPU cost. While current validation targets three UEs under VRTSIM 1.0 and DDDSU (MCS ≤ 9), future work will address cross-layer UL/DL co-design for the remaining 60%–70% downlink tail, dynamic MCS scaling, and multi-UE over-the-air USRP trials.
>
> **精准中文翻译**：本文提出了严格遵循 3GPP 纯标准 SR/BSR、零终端固件改动的 O(N) 上行 MAC 调度器 PA-LUS。通过全栈 OAI + VRTSIM 1.0 剖析，我们攻克了固定顺位探测饥饿、66 PRB 满宽占槽叠加 5 PRB 控制包拆包以及低端紧邻 DTX 噪声三大瓶颈。36 轮配对评估展示了自动 5/8/5 PRB 分化、49.91%–60.20% 的 ≤ 2 ms 达标率、93.25% 的最高 ≤ 4 ms 达标率以及 18.62 ms 的上行 P99——在仅 11.2 µs CPU 开销下正式击败私有 HOL M-LWDF。当前验证限定于 VRTSIM 1.0、三终端与 DDDSU（MCS ≤ 9）工作点；未来工作将面向剩余 60%–70% 的下行尾时延开展上下行跨层协同设计、动态 MCS 缩放泛化以及多终端真实空口 USRP 测试。

> **【大白话拆解：高水平论文的“诚实收尾法则”】**
>
> 最后一句特意主动写清实验边界（**VRTSIM 1.0 仿真 + 3 终端 + 固定 DDDSU + MCS ≤ 9**），绝不吹牛说“我已经通过了商用百终端真实空口认证”，而是把剩余的 **60%–70% 下行尾时延、更大终端规模自适应 MCS、多台物理 USRP 真射频复测** 坦诚列为未来工作。这在 IEEE 评审和硕士论文答辩里都是极受赞赏的严谨科研态度！

---

## 第四篇 全套参数“为什么这么设？”溯源总库与 A–Z 名词词典

> **本篇导读**：本篇回答科研与答辩中最硬核的问题：论文里的每一个数字（从 120 kHz、66 PRB、MCS 9 到 PA-LUS 里的 20 槽、136 B、16 B、320 B、2 PRB 保护带、0.04/0.50 权重、$G_{\mathrm{dtx}}$=32）到底是怎么来的？哪些是 3GPP 协议铁律？哪些是 OAI 代码约束？哪些是本文工程设计（正文与表格均已显式标明工程选择与边界）？调大或调小会有什么后果？文末附 8 道答辩必考题标准回答、16 条文献导读与 57 词 A–Z 终极词典。

### 4.1 先懂规矩：论文里所有参数的“四级来源划分”

写通信论文和做答辩时，最忌讳的一件事就是**把“自己工程里拍板选的参数”吹成“3GPP 国际标准规定的**”！按照本研究严格执行的溯源规范，本文所有参数必须清清楚楚划归以下四类（其中第 ④ 类工程选择与研究假设在本页说明 中**均已显式注明“非 3GPP 工程选择”与适用边界**）：

**表 4-1  参数与结论的四级来源划分标准**

| 来源等级 | 定义与含义 | 举个直观例子 | 答辩怎么说才专业？ |
| --- | --- | --- | --- |
| **① 3GPP 协议原文定义** | 国际标准白纸黑字写明的数学关系、表格数值、消息字段或合法范围（本地均已逐条核验原版 Word） | 正常 CP 每槽 14 符号（TS 38.211 表 4.3.2-1）；n261 100 MHz 120 kHz 最大 66 PRB（TS 38.104 表 5.3.2-2）；MCS 9 对应 QPSK 码率 679/1024（TS 38.214 表 5.1.3.1-1） | “依据 3GPP TS XX.XXX VXX.X.X 第 X.X 节/表 X-X……” |
| **② 已有论文与权威教材** | 经同行评审的学术论文或 5G 权威教材给出的算法定义、测量方法或公式参考 | 四边界逐包关联参考 IFIP Networking 2025 [14]；QUEST 公式源自 IEEE TNSM 2026 [13]；欠额公平轮转思想借鉴 SIGCOMM 1995 DRR [15]；物理层概念辅助参考《5G 移动通信系统设计与标准详解》 | “沿用/对标文献 [X] 的口径/方法，但在……方面存在差异” |
| **③ OAI / VRTSIM 实现约束** | 开源协议栈 OAI 或仿真器 VRTSIM 1.0 底层 C 代码自带的机制或硬边界，并非 3GPP 强制要求 | 单槽双名额 $G$ = 2；OAI 最小探测宽度写死 5 PRB；高端逆向搜索的 `+1` 顶部哨兵边界（`rbStart + req_rb < bwp_size`，留空 RB 65）；10 次连续 PUSCH DTX 停调度保护 | “这是 OAI 当前协议栈源码实现边界，而非 3GPP 标准禁止” |
| **④ 本文工程选择与标定** | 协议未直接规定、由本研究针对工业场景推导、标定或假设的具体配比、阈值和实验条件 | DDDSU 3:1 与 6D4F4U 具体配比；MCS 上限固定 9；三终端 1200/128/64 B 负载；PA-LUS 的 20 槽合并窗、136 B 拆包上限、16 B 余量、320 B 封顶、2 PRB 保护带、$G_{\mathrm{dtx}}$=32 轮冷却 | “这是结合物理层 TBS 边界与先导实验标定的工程研究参数，非 3GPP 标准强制值，其适用边界为……” |

### 4.2 无线物理层与实验床 18 项基础参数逐条溯源

**表 4-2  系统无线配置、承载与测试床 18 项基础参数完整溯源表（非 3GPP 工程选择均在来源依据列显式标明）**

| 序号与参数 | 本实验实际取值 | 通俗含义与设置原因 | 精确协议 / 文献 / 代码依据与边界 |
| --- | --- | --- | --- |
| 1. 工作频段与小区号 | FR2 毫米波 **n261**，单小区 PCI 0 | 27.5–28.35 GHz 毫米波工业专网频段，单小区排除多小区干扰聚焦调度本身 | TS 38.104 V20.1.0 表 5.2-2（定义 n261 频段范围）；单小区来自 OAI 原配置 |
| 2. 信道带宽与可用 PRB | **100 MHz**，上下行各 **66 PRB**（资源栅格 95.04 MHz） | 在 120 kHz 子载波间隔下，100 MHz 信道按标准最大可容纳 66 个 PRB（$66 \times 12 \times 120\text{ kHz} = 95.04\text{ MHz}$） | TS 38.104 V20.1.0 表 5.3.2-2 / 表 5.3.5-2；TS 38.211 V19.5.0 §4.4.4；TS 38.331 V19.4.0 §6.3.2 |
| 3. 物理载频与参考点 | Point A **27.50004 GHz**，载波中心 **27.54756 GHz**，SSB **27.55056 GHz** | 基站和三台终端统一锁定的射频中心频率与同步块位置，确保三 UE 接入同一小区 | TS 38.104 V20.1.0 表 5.4.2.1-1；实测 gNB 日志 `DL_Bandwidth:100` 与 UE `-C 27547560000 -r 66 --ssb 301` 复核一致 |
| 4. 子载波间隔与时隙时长 | **120 kHz**（$\mu=3$），每槽 **0.125 ms**（125 µs），每帧 80 槽 | 毫米波大子载波间隔能大幅压缩空口发送粒度（比 30 kHz 的 0.5 ms 快 4 倍），但也把调度器 CPU 死线压紧到 125 µs | TS 38.211 V19.5.0 §4.2 / §4.3.2 表 4.3.2-1；教材《5G 宝典》§4.2（PDF 第 77–78 页）；选取 μ=3 为本实验配置，不外推 240 kHz 实测 |
| 5. 每槽 OFDM 符号数 | 正常 CP（Normal CP）固定 **14 个符号/槽** | 每个 0.125 ms 时隙内的时间微格数，是算 TBS 和混合槽切分的基础 | TS 38.211 V19.5.0 §4.3.2 表 4.3.2-1（注意：仅限正常 CP，扩展 CP 为 12 符号） |
| 6. TDD 周期与上下行图样 | **DDDSU**（周期 5 槽 = 0.625 ms，3 完整 D + 1 混合 S + 1 完整 U）；混合槽 **6D + 4F + 4U** | 经典非对称大下行配置：每 0.625 ms 只有 1 个完整上行槽，高度放大了上行名额与 PRB 稀缺矛盾 | TS 38.213 V19.5.0 §11.1 与 TS 38.331 V19.4.0 §6.3.2 定义字段规则；3:1 配比与 6D4F4U 为 OAI 既有工程配置选择，非 3GPP 强制唯一配比；限定非 SBFD 传统 TDD |
| 7. 上行调度偏移 $k_2$ | 固定 **$k_2 = 4$ 槽**（0.5 ms） | 基站在下行槽发出 UL DCI 后，终端在 4 个时隙后发送对应 PUSCH（留出终端解码与组包准备时间） | TS 38.214 V19.5.0 §6.1.2.1 定义时域偏移表；教材 §6.4.3（PDF 第 211–213 页）；固定 k₂=4 来自 OAI RRC/TDA 实现配置 |
| 8. 单上行槽授权名额 $G$ | 每完整上行槽最多 **$G = 2$ 份**并行 PUSCH 授权 | 受限于 PDCCH CCE 容量及 OAI 调度器设计，三台终端并存时必然发生 3 抢 2 名额竞争 | OAI `gNB_scheduler_ulsch.c` 调度与 PDCCH 控制面实现边界（非 3GPP 固定上限） |
| 9. 上行 MCS 上限 | 受控固定 **MCS 上限 = 9**（QPSK，$Q_m$=2，码率 679/1024） | 保障工业高可靠 QPSK 调制、稳定 20 Mbps 量级上行总容量，同时剥离信道自适应波动以便精准归因调度器差异 | TS 38.214 V19.5.0 表 5.1.3.1-1 定义 MCS 9 参数；教材 §6.4.1（PDF 第 205–206 页）；固定上限 9 为本文受控研究选择，自适应高 MCS 留作后续泛化 |
| 10. 5 PRB vs 8 PRB 的 TBS 边界 | MCS 9 下 **5 PRB ≈ 118–123 B**；**8 PRB ≈ 193 B** | 正是 123 B < 164 B（控制包带头总长）< 193 B 这一物理量化门槛，构成了 PA-LUS 8 PRB 一槽直发的数学根基 | TS 38.214 V19.5.0 §6.1.4.2 标准 TBS 查表公式与 OAI `nr_compute_tbs` / `nr_find_nb_rb` 实算核验 |
| 11. 标准 SR / BSR 信令边界 | 全程关闭私有 HOL（纯标准 SR / BSR，0 次私有 HOL 解码） | 确保 PA-LUS 无需改写终端固件即可直接服务商用标准 5G 工业模组；私有 HOL 仅用于强对照基线 EDF/M-LWDF/QUEST | TS 38.300 V19.4.0 §10.2/10.3；TS 38.321 V19.4.0 §5.4.1/5.4.4/5.4.5（动态授权、SR、BSR）；注：Rel-19 §5.4.9 已有标准 DSR，本实验未启用 |
| 12. 承载 QoS 配置 | **5QI = 9，Priority = 90，PDB = 300 ms**（三 UE 统一） | 冻结相同默认承载 QoS 档位，剥离不同 5QI 静态切片特权干扰，纯粹比拼 MAC 调度算法本身优劣 | TS 23.501 V20.3.0 表 5.7.4-1；全部正式轮均通过 eBPF 承载核验确认三 UE 一致为 5QI 9 / P90 / 300 ms |
| 13. 三 UE 异构业务负载 | UE 1: 1200 B/1.5 ms（6.4 Mbps）；UE 2: 128 B/4±0.2 ms（0.256 Mbps）；UE 3: 64 B/20±5 ms（0.0256 Mbps） | 模拟工业柔性装配车间“视觉大包 + 机械臂控制小包 + 稀疏传感器告警”三流混跑，并在 6.4 Mbps 视觉流下制造真实的满宽占槽与名额竞争 | 需求背景参考 TS 22.104 V19.2.0 与实验室机械臂/AGV 文献 [1][2]；具体字节与抖动数值为本文冻结的受控实验负载，非 3GPP 标准强制业务模型 |
| 14. 射频环境与主机隔离 | VRTSIM 1.0 实时共享内存仿真 + 严格 CPU 分核绑定 + 独立 netns/TUN | 以 1.0 倍真实物理时钟流速运行完整 OAI 协议栈，避免同机路由旁路与宿主机抢占抖动 | 共享内存射频仿真环境边界（无真实无线多径衰落与功控误差），物理硬件仅做过单 UE DPDKRF 兼容复核，多机 USRP 实测留作后续工作 |
| 15. 四边界抓包与测量头 | 每包内嵌 **16 B 测量头**，同钟抓 **App / TUN / N3 (UDP 2152**) 四点 | 精确分离 RTT、上行单向（TUN→N3）与下行单向（N3→TUN），严格杜绝用 RTT 冒充单向时延 | 方法参考 IFIP Networking 2025 [14] 与 LatencyScope [16]；GTP-U 见 TS 29.281 V19.2.0 §4.2.1；Linux `SO_BINDTODEVICE` / `clock_gettime` 工程实现 |
| 16. eBPF 零丢失白盒探针 | 独立 CPU 0 核采集，每轮验收 **0 抓包内核丢弃、0 探针丢失** | 无侵入实测调度 CPU 耗时、5/8/5 命中率、PRB 收口次数、$S_{\mathrm{due}}$ 命中与无 TB 漏检 | Linux eBPF 只读探针工程实现（每轮均核验 ELF 符号偏移无折叠，私有 HOL 事件严格为 0） |
| 17. 统计窗与三轮配对协议 | 每轮发包 30 s，舍弃前 2 s 预热，统计 **2–30 s 窗**（约 2.7 万包/轮），**3 组同号随机种子** | 消除预热瞬态与随机抖动偶然性；达标率严格以“实发包数”为分母，绝不删异常慢包 | 本文实验统计协议；3 轮均值 ± 样本 SD 反映跨种子稳健性；约 7000 样本/轮支撑可靠 P99，但尚不足以支撑 P99.99 宣称 |
| 18. 10-DTX 停调度验收边界 | 每轮检查关停前无连续 10 次 PUSCH DTX 停调度、三 UE 30/30 s 连续回复 | OAI 底层保护机制在连续 10 次上行 DTX 时会判定链路失步停止调度；未通过验收的诊断轮全部留档不删也不混入正式均值 | OAI MAC/PHY 链路失步实现机制；历史失败/重试尝试均在本地审计目录完整留档可查 |

### 4.3 PA-LUS（APP + BIP）全部 22 个核心参数“为什么这么设？”手册

> **【重要边界提醒（非 3GPP 强制参数边界声明）】**
>
> 本节列出的全部 22 个 PA-LUS 调度器内部算法参数，均属于在 3GPP TS 38.300 §10.2/§10.3 允许的“基站本地动态调度实现自由度”内，由本文结合 MCS 9 物理层 TBS 量化边界、120 kHz DDDSU 时隙网格及先导消融实测自主设计的工程参数，均非 3GPP 协议强制规定值。答辩或撰写推广章节时，切忌将其误称为标准强制常数！

**表 4-3  PA-LUS 全部 22 个核心算法参数设计原理、敏感性分析（调大/调小会怎样）与来源依据总表**

| 编号与参数；（取值） | 所属模块与作用 | 为什么设成这个数？（核心推导依据） | 调大了会怎样？ / 调小了会怎样？；（敏感性与工程权衡） |
| --- | --- | --- | --- |
| **参数 01**；最小分片门槛；`16 B` | APP 接收入口；（分片过滤） | 过滤掉只有几字节的纯 MAC 控制信令（如纯 BSR、空填充 PDU），只让承载真实业务载荷的分片（哪怕是拆包后剩下的 30–50 B 残余尾巴）进入突发合并器。 | **调太大**（如旧版 32 B）：会漏掉小拆包残余段，导致合并后的总字节偏小；**调太小**（如 0 B）：纯信令/填充杂包也会误触发到达时钟，污染周期学习。 |
| **参数 02**；突发合并时间窗；$\Delta_{\mathrm{merge}}$ = 20 槽；（2.5 ms） | APP 式（1）；分段突发合并 | 实测发现 5 PRB 拆包后，首段与二段补传之间的间隔集中在 **10–15 槽**（1.25–1.875 ms）；取 20 槽（2.5 ms）刚好完整包住所有拆包残余段，又远小于 UE 2 真实周期 32 槽（4 ms），不会把两个不同的控制包错并成一个。 | **调太大**（如 ≥ 32 槽）：会把前后两个真实 4 ms 控制包错粘成一个大包，周期翻倍错学成 64 槽；**调太小**（如 10 槽）：包不住 15 槽间隔的二段补传，周期仍会被腰斩错学为 15 槽！ |
| **参数 03**；首段拆包字节上限；$B_{\mathrm{split}}$ = 136 B | APP 式（1）；分段突发合并 | MCS 9 下 5 PRB 的 TBS 上限约 **118–123 B**。若某次首段接收超过 136 B，说明它已经不是“被 5 PRB 卡住的拆包首段”，而是正常大包（如 UE 1 一次发几百上千字节），不应触发小包合并逻辑。取 136 B 在 123 B 基础上留出 ~13 B 裕量。 | **调太大**（如 1500 B）：会把 UE 1 连续到达的多个视觉大包（间隔 12 槽 < 20 槽）误合并成巨包；**调太小**（如 100 B）：首段 120 B 直接超限不合并，式（1）形同虚设！ |
| **参数 04**；合法周期采样区间；[8, 512] 槽；（1–64 ms） | APP 式（2）；周期估计器 | 下限 8 槽（1 ms）屏蔽同槽/相邻槽连续多段发送的噪声（UE 1 最小周期 1.5 ms = 12 槽 > 8 槽）；上限 512 槽（64 ms）涵盖从 1.5 ms 视觉、4 ms 机械臂到 20 ms 稀疏传感器等绝大多数工业周期流，超 64 ms 视为静默重置采样。 | **下限太小**：相邻上行槽（5 槽）重传会混入间隔；**上限太小**（如 100 槽）：20 ms（160 槽）业务根本进不了估计器。 |
| **参数 05**；EWMA 平滑因子；1 / 8（0.125） | APP 式（2）；周期/抖动/字节平滑 | 经典网络协议（如 TCP RTT 估计 RFC 6298）同款 1/8 权重：既只需 CPU 极快移位/乘常数，又能平滑掉单包抖动、在约 8–15 个包内跟上真实业务变化。 | **调太大**（如 1/2）：抗噪差，抖一次估计值乱跳；**调太小**（如 1/64）：收敛太慢，业务周期变了半天跟不上。 |
| **参数 06**；残差限幅比例；±$\hat{T}_i$ / 4 | APP 式（2）；Clipped-EWMA | 每当无线发生一次 HARQ/RLC 重传尖峰，单次到达间隔可能暴涨 2–3 倍；把单次更新误差硬限在 ±25% 内，确保单次异常最多拉偏周期 25%/8 ≈ 3%，极大增强了周期锁定的抗干扰稳健性。 | **取消限幅**：一次 30 ms 抖动就会把 32 槽周期拉歪到 55 槽，导致随后好几秒错失 $S_{\mathrm{due}}$ 窗口；**限得太死**（如 ±5%）：真实业务改周期时追得太慢。 |
| **参数 07**；最小收敛采样数；4 次 | APP 式（3）（5）；周期与载荷收敛门限 | 刚接入前 1–3 个包常夹杂建链/冷启动瞬态；攒满 4 个完整合并突发后再开启三态窗口和自适应扩容（对 UE 2 只需 4×4 ms = 16 ms 就能极速收敛，对 UE 1 仅需 6 ms），兼顾启动速度与防误判。 | **调太大**（如 30 次）：冷启动慢半拍，前 120 ms 都在拆包；**调太小**（如 1 次）：第一个异常包就可能触发错误宽度。 |
| **参数 08**；周期抖动判定门限；$\gamma_{\mathrm{jit}}$ = 25% 且；硬封顶 12 槽 | APP 式（3）；判断是否为周期流 | UE 2 机械臂实测抖动约 4.5–4.9 槽（占 32 槽的 ~15% < 25% 且 < 12 槽），稳稳过关进入精准周期态；而 UE 3 稀疏流随机波动 ±5 ms（±40 槽 >> 12 槽），被自动挡在回退兜底态 $S_{\mathrm{fb}}$。先导实验曾验证放宽抖动门槛反而增加 UE 3 误探测并拉低 UE 2 达标率，故正式组严格保留 25%。 | **放太宽**（如 50%）：会把随机突发流误判成周期流，错把 80% 专属预算桶浪费给随机流；**卡太严**（如 10%）：UE 2 自身 15% 的协议栈软件抖动也会被踢出 $S_{\mathrm{due}}$，导致精准预测失效！ |
| **参数 09**；非对称提前/滞后窗；$w_{\mathrm{e}}$ ≥ 18 槽（≤0.6*T̂*）；$w_{\mathrm{l}}$ ≥ 8 槽（≤0.5*T̂*） | APP 式（3）；$S_{\mathrm{due}}$ 窗口宽度 | 提前窗（18 槽 = 2.25 ms）必须大于滞后窗（8 槽 = 1 ms）：因为基站提前发 DCI 必须跨过 $k_2$=4 槽（0.5 ms）准备期 + DDDSU 上行槽对齐（0.625 ms）+ 协议栈抖动，宁可提前半步铺好通行证等包来，不能包到了才发。 | **窗太窄**（如提前仅 4 槽）：稍微早到 0.2 ms 就错过提前授权，退化回慢速 SR；**窗太宽**（如超过 1.0 *T̂*）：整个周期全是 $S_{\mathrm{due}}$，失去窗口节流意义。 |
| **参数 10**；超时回退门限；$e_i$ > 2$\hat{T}_i$ + $w_{\mathrm{l}}$ | APP 式（3）；防业务停发死锁 | 如果某台周期终端超过 2 个完整周期还没动静（可能业务暂停或换频），若一直锁在 $S_{\mathrm{out}}$ 会彻底收不到探测；超过 $2\hat{T}_i + w_{\mathrm{l}}$ 自动退回 $S_{\mathrm{fb}}$ 兜底态，重新保证低频巡检。 | **不设此退路**：业务一旦突发停顿再重启，终端会被永远晾在 $S_{\mathrm{out}}$；**设太小**（如 1.1 *T̂*）：刚迟到一丁点就误回退。 |
| **参数 11**；双桶滚动周期与比例；16 轮滚动；$\rho_{\mathrm{due}}$=80%, $\rho_{\mathrm{fb}}$=25% | APP 双桶预算；（PA-LUS-Budget） | 16 个上行调度轮（10 ms，刚好 1 个无线帧）内总名额 $16 \times 2 = 32$ 份：给高置信 $S_{\mathrm{due}}$ 终端留足 80% 专属预算（保证 UE 2 到点就能抢到 8 PRB 一槽直发，创造 60.20% ≤2 ms 奇迹！），给不确定的 $S_{\mathrm{fb}}$ 终端只给 25% 小桶节流防乱发。 | **把 $\rho_{\mathrm{due}}$ 调低**（如 40%）：可省探测（类似 Fix5-Bud 降至 28.9k），但 UE 2 ≤2 ms 极速达标率会下降；**把 $\rho_{\mathrm{fb}}$ 调高**（如 80%）：失去节流效果，空探测暴涨。 |
| **参数 12**；间隔归一化缩放系数与默认周期；256（左移 8 位）；默认周期 32 槽 | APP 式（4）；间隔归一化轮转 | 乘以 256（`wait << 8`）把小数除法 `wait / interval` 转成高精度纯整数定点运算，避免浮点除法开销；未收敛前默认参考 32 槽（4 ms），与工业控制典型周期对齐。借鉴 DRR [15] 轻量公平思想。 | **不归一化（旧 Base-RR**）：20 ms 的 UE 3 和 4 ms 的 UE 2 等权抢探测，直接拖垮 UE 2 约 20 个百分点；**不乘 256 直接整除**：`2 / 32 = 0`，全截断成 0 丧失排序分辨力！ |
| **参数 13**；扩容触发门槛；$B_{\min}$ = TBS($N_{\min}$) − 8 | APP 式（5）；载荷自适应扩容 | 一旦近期逻辑整包均值距离最小宽度 TBS 只差不到 8 字节（即极可能装不下、被迫拆包），立即触发自适应扩容；留 8 B 警戒缓冲抵消 RLC/MAC 子头和 BSR 字段微小波动（如 MCS 9 下 123−8=115 B，UE 3 的 96 B 稳稳不扩容、UE 2 的 164 B 稳稳触发扩容）。 | **减得太多**（如 −40 B）：UE 3 仅 96 B 也会被误扩成 8 PRB 浪费频谱；**不留 8 B 缓冲**：包长恰好 120 B 踩在 123 B 边缘时容易因加 4 B BSR 头意外拆包。 |
| **参数 14**；自适应目标余量；$B_{\mathrm{margin}}$ = 16 B | APP 式（5）；载荷自适应扩容 | 在实测逻辑整包均值（约 164 B）之上固定加 16 B 余量（求得 180 B → 反演 8 PRB 得 TBS ≈ 193 B），专门覆盖偶尔同时携带 Long/Short BSR、MAC 子头变化或轻微包长波动，确保单槽装包 100% 稳妥。 | **设太小**（如 0–4 B）：164 B 可能刚好卡到 7 PRB（TBS ≈ 168 B），稍微加个 BSR 头就又拆包；**设太大**（如 64 B）：164+64=228 B 会多扩成 10 PRB，挤压 UE 1 大包车道。 |
| **参数 15**；自适应载荷封顶；$B_{\mathrm{cap}}$ = 320 B | APP 式（5）；区分小包与大包 | 精准划分“值得用主动探测一槽直发的工业控制小包（≤ 320 B）”与“应走 BSR 正常调度的大吞吐视觉流（≥ 1200 B）”。让 UE 1 自动留在 5 PRB（绝不拿大带宽给视觉流做盲探测），同时兼容常见 64–256 B 工业控制报文。 | **设太大**（如 1500 B）：基站会盲目给 UE 1 视觉流发几十 PRB 的空探测，瞬间抽干整条载波；**设太小**（如 150 B）：164 B 的 UE 2 被拒之门外，退化回 5 PRB 拆包！ |
| **参数 16**；探测宽度上下限；$N_{\min}$ = 5 PRB，；$N_{\mathrm{probe,max}}$ = 9 PRB | APP 宽度边界；（环境变量可配） | 下限 5 PRB 来自 OAI 原生最小上行授权约束；上限 9 PRB 保证哪怕短时 MCS 略微波动（或包略大至 ~200 B）时仍能单槽装完，同时和 2 PRB 保护带加起来最多只占 12 PRB，确保 UE 1 大包永远保底 ≥ 54 PRB（维持 6.40 Mbps 无损吞吐）。 | **上限设太大**（如 20 PRB）：大包同槽收口太狠会掉吞吐；**上限设太小**（如 5–7 PRB）：装不下 164 B 控制包！ |
| **参数 17**；本地 BSR 驻留封顶；$D_{\max}$ = 50 ms | BIP 式（6）；纯标准 BSR 本地时钟 | 终端 BSR 一直非空时，本地计时器最多涨到 50 ms 就饱和封顶，既足以显著区分“刚到 2 ms 的新包”和“拖了 30 ms 的老积压”，又防止极端链路暂停时驻留时长飙到几千毫秒导致权重数值溢出爆炸。 | **不封顶**：偶发长断流会让单台终端权重飙升上万倍，永久霸占调度；**封得太低**（如 5 ms）：所有排队超 5 ms 的包分不出谁更老。 |
| **参数 18**；复合打分双权重；$\alpha_{\mathrm{age}}$ = 0.04 $\mathrm{ms}^{-1}$，；$\alpha_{\mathrm{gap}}$ = 0.50 | BIP 式（6）；融合公平与时延紧迫度 | 连续驻留每多等 1 ms 评分涨 **4%** （等 25 ms 翻 1 倍、封顶 50 ms 涨 2 倍）；离散未服务每多落空 1 轮涨 **50%** （落空 2 轮翻 1 倍）。这种温和而递增的斜率既保住了 PF 信道效率与 UE 1 6.40 Mbps 零吞吐损失，又让滞留积压迅速插队清零。 | **权重设太激进**（如 10 倍/ms）：完全退化成不看信道的纯 FIFO，破坏视觉大包吞吐公平；**设太小**（如 0）：退化回纯 PF，完全不懂时延紧迫度。 |
| **参数 19**；防饥饿硬置顶门限；$g_{\max}$ = 4 轮；（置位 bit 63） | BIP 式（6）；64-bit 硬兜底机制 | 在 DDDSU（0.625 ms/轮）下，4 个上行调度轮 = **2.5 ms**。只要任何已知有正 BSR 的终端连续 4 轮没抢到名额，直接把 64 位整数最高位 bit 63 置 1 无条件排第一，强行把最坏队列饥饿锁在 2.5 ms 级别以内！ | **设太大**（如 20 轮 = 12.5 ms）：饥饿兜底太晚，早错过了 4 ms 闭环死线；**设太小**（如 1 轮）：每轮都乱置顶，覆盖掉了正常 PF 效率排序。 |
| **参数 20**；大/小包动态收口门限；大包 > 1000 B，；小包 ≤ 512 B | BIP 式（7）；识别大小包触发收口 | 清晰区分 UE 1 视觉大包（1200 B > 1000 B）与 UE 2/3 控制及告警小包（128 B / 64 B ≤ 512 B）。只有当大包超过 1000 B 且同槽确实存在待发小包或探测候选时才触发收口，避免对普通小包误收口。 | **门限设太低**（如 200 B）：连控制包自己都被当大包收口限宽；**设太高**（如 5000 B）：UE 1 的 1200 B 单包触发不了收口，回到 66 PRB 满宽占槽死局！ |
| **参数 21**；频域保护带与顶部哨兵；$N_{\mathrm{guard}}$ = 2 PRB +；OAI `+1` 哨兵边界 | BIP 式（7）&；APP 高端逆向放置 | 2 PRB（2.88 MHz）显式保护带把低端大包（RB 0–54）与高端小包（RB 57–64）在物理频域上干净切开，大幅降低邻道干扰与接收串扰；`+1` 严格匹配 OAI 源码约束 `rbStart + req_rb < bwp_size`（保留 RB 65 不越界，保证零断言崩溃）。 | **保护带 = 0**：大包与小包紧贴，邻道串扰叠加无保护导致无 TB 漏检居高；**保护带太大**（如 10 PRB）：白白浪费 14.4 MHz 频谱，压低大包单槽吞吐。 |
| **参数 22**；大包 DTX 冷却窗口；$G_{\mathrm{dtx}}$ ∈ {0, 8, 32} 轮；（另曾诊断 16 轮） | BIP 式（8）；DTX 冷却保护状态机 | 实测三档定量对比：**0 轮**（不冷却）追求极致 4 ms 93.25%，但漏检 227 次；**8 轮**（5 ms）在 `PA-LUS-Budget` 中折中将漏检减半至 109 次；**32 轮**（20 ms，约 5 个控制周期）在 `PA-LUS-Guard` 中让大包彻底清完重传再恢复复用，漏检狂降 **75.3% 至 56 次**、UE 3 P99 狂降 **60.6% 至 11.67 ms**、UE 2 UL P99 创全场最低 **18.62 ms**！（注：16 轮诊断轮因 UE 3 偶发 10-DTX 判无效留档未入选正式 3 档）。 | **调太大**（如 200 轮 = 125 ms）：一次 DTX 就暂停收口一百多毫秒，期间 UE 2 长期拿不到同槽 8 PRB 车位，4 ms 达标率大跌；**调为 0**：无保护，易在大包扰动期波及 UE 2/UE 3。 |

### 4.4 导师与评审最爱问的 8 道“灵魂拷问”标准回答（答辩通关秘籍）

**表 4-4  论文答辩 / 组会高频尖锐问题与硬核满分回答**

| 序号与尖锐问题 | 直白透彻的标准答辩回答要点 |
| --- | --- |
| **Q1**：你们只测了 3 台终端，如果是 30 台或 100 台终端，PA-LUS 还能跑吗？ | ① **算法复杂度层面完全没问题**：PA-LUS 全程严格 $O(N)$ 16 轮基数排序 + 零堆分配，3 终端 CPU 仅 11.2 µs，就算扩到 50 终端仍远低于 125 µs 预算；② **诚实承认无线容量与实验边界**：当前正式 36 轮配对实验限定于 3 终端与单槽 $G$=2 名额工作点；终端数远大于 $G$=2 时，APP 间隔归一化轮转与双桶预算能防探测雪崩，但物理容量仍受 PDCCH 名额与 66 PRB 总带宽制约，更大规模（4–8+ 终端）实测是我们明确列出的下一步工作。 |
| **Q2**：3GPP Rel-19 已经定义了标准 DSR（延迟状态报告），那你们强调“纯标准 BSR”还有意义吗？ | 非常有意义！我们已在正文明确引用了 **TS 38.321 V19.4.0 §5.4.9** 承认 Rel-19 DSR 的存在，但：① 现实工厂中存量商用 5G 模组、机械臂无线网关普遍仅支持基础 Rel-15/16/17 SR/BSR，短期无法全线换代；② **更本质的是，DSR 跟私有 HOL 一样，依然只在“有积压上报后”才起作用，解不了“包刚到达终端前基站看不见”的隐藏到达盲区和 5 PRB 拆包问题**！ 未来商用终端普及 DSR 后，BIP 完全可以把标准 DSR 与 PA-LUS 的 APP 模块平滑融合。 |
| **Q3**：你们的 5/8/5 PRB 是不是代码里偷偷写死了 `if (UE == 2) prb = 8`？ | **绝对没有**！ 论文与代码严格遵守**零 UE 角色硬编码原则**（可现场查看 `nr_ul_mac_opt.h` 的 `ul_probe_target_bytes_v3` 函数）：代码里没有任何 C-RNTI、端口号或业务 ID 判断。三类分化完全由公式（5）按在线合并后的真实逻辑整包字节自动涌现——大于 320 B 的 UE 1 和小于 115 B 的 UE 3 自动留 5 PRB，落在 (115, 320] B 的 UE 2 自动加 16 B 余量经当前 MCS 查表收敛到 8 PRB，白盒 eBPF 实测命中率高达 **96.9%–100.0%**！ |
| **Q4**：为什么表 I 里私有 HOL M-LWDF 的总往返 RTT P99（28.62 ms）比你们 PA-LUS-Guard（35.24 ms）低？是不是没打过？ | **恰恰相反，上行战场我们已经正式打赢了**！ 四边界拆解把真相照得一清二楚：① 看**纯上行单向 UL P99**：PA-LUS-Guard 是 **18.62 ± 1.05 ms**，正式击败改写 UE 固件的私有 HOL M-LWDF（**20.64 ± 4.33 ms**），且标准差小了 4 倍；② M-LWDF 总 RTT 低纯粹是因为其**下行 DL P99** 出现 `10.62 ± 9.95 ms` 的极端跨轮波动（某轮碰巧避开了 VRTSIM 5 秒下行同步尖峰），而逐包归因证实 PA-LUS 最慢 1% RTT 中 **60.2%–70.5% 已是下行段主导（25.95–28.88 ms**）——纯上行调度器管不了下行！ |
| **Q5**：你们把 UE 1 从 66 PRB 压到 55 PRB，视觉大包吞吐量掉了吗？ | **零损失**！ 表 I 注释及实测证实，全部 12 组方案下 UE 1 视觉有效上行交付吞吐均稳稳维持在 **6.396–6.400 Mbps**（满额 6.40 Mbps）。原因有二：① 55 PRB 在 MCS 9 下单槽仍远高于 6.4 Mbps 平均需求；② 式（7）是**动态收口**——单轮只有 4,225–6,557 次存在次级待发小包/探测时才收口，其余 3.2–3.4 万次 UE 1 依然独占全部 66 PRB，零闲置浪费！ |
| **Q6**：你们为什么要专门写那个失败的 `Fix5-Cooldown`（负向消融）？实验做砸了不藏起来吗？ | 科研规范严禁藏匿失败证据，更重要的是它恰恰提供了**最硬核的因果反证**！审稿人可能会想：“也许不用把 5 PRB 扩成 8 PRB，只要发完探测冷却一下也能锁住周期呢？”`Fix5-Cooldown` 实测证明：不扩宽 8 PRB 根除拆包，光加冷却反而让 4 ms 达标率暴跌 23 个百分点（58.4%–59.7%），因为学到的周期还是错的 15 槽！这个负向实验把 PA-LUS 的因果链锁得滴水不漏。 |
| **Q7**：你们固定 MCS ≤ 9，要是实际车间信道变好升到 MCS 20（64QAM），或者变差降到 MCS 5 怎么办？ | PA-LUS 的公式（5）天生是**按当前实时 MCS 动态查表反演 PRB 宽度**的（调用 OAI 原生 `nr_find_nb_rb`）：如果 MCS 升到 20，5 PRB 本身 TBS 就能装下 164 B，式（5）会自动判定不需要扩容、省回 5 PRB；如果 MCS 降到 5，式（5）也会在上限 $N_{\mathrm{probe,max}}$ 内自动多给 PRB。当然，本文正式 36 轮实测仅在 MCS ≤ 9 工作点完成验证，动态自适应 MCS 波动下的稳健性属于明确声明的后续泛化验证范围。 |
| **Q8**：为什么用 VRTSIM 1.0 仿真而不用真实 USRP 空口跑三台机？结论真实吗？ | VRTSIM 1.0 跑的是 **100% 真实的 OAI 5G 全栈 C 代码（含真实物理层编解码、MAC、RLC、PDCP、SDAP、5GC UPF 与 1.0 倍实时时钟**），只把空口天线替换为本机共享内存以便精确复现 3 组完全同号随机种子、排除外界无线电磁干扰；我们之前也已在真实 DPDKRF 硬件上复核过单 UE 接入兼容性。但我们同样**诚实标注边界**：共享内存不含真实多径衰落、射频功控与硬件信道估计误差，待多套物理 USRP 终端与同步套件到位后，需开展多机真实空口复测以进一步确认真射频增益。 |

### 4.5 论文全部 16 条本地核验参考文献中文导读（每篇讲了啥、用在哪）

**表 4-5  PA-LUS 论文全部 16 条参考文献导读表（均经本地 3GPP 原包 / 论文 PDF 逐条核验）**

| 编号 | 标准 / 文献名称与来源 | 它核心讲了什么？ | 在本文哪一节起了什么作用？ |
| --- | --- | --- | --- |
| **[1]** | Zhou, Feng 等, *IEEE TVT* 2025；多 AGV 感通控一体化闭环控制 | 面向工业多 AGV 的感知-通信-控制联合闭环架构 | 第 I 节引言：支撑工业柔性制造多机器人闭环低时延通信刚需 |
| **[2]** | Feng, Wei 等, *IEEE Network* 2021；6G 智能机器感通算一体化系统 | 面向智能机器系统的通信、感知与计算协同框架 | 第 I 节引言：奠定实验室智能制造通信背景 |
| **[3]** | 3GPP **TS 22.104 V19.2.0** (2024)；工业垂直领域信息物理控制业务需求 | 定义工业运动控制、机器人协同等垂直行业的端到端毫秒级时延需求 | 第 I 节引言：工业 4 ms / 亚毫秒确定性需求权威标准依据 |
| **[4]** | 3GPP **TS 38.321 V19.4.0** (2026)；NR MAC 协议规范（含 SR/BSR/CG/DSR） | 规定上行动态授权（§5.4.1）、SR（§5.4.4）、标准 BSR（§5.4.5）、CG 及 Rel-19 DSR（§5.4.9） | 第 I/II/III 节：界定纯标准 SR/BSR 边界、解释 BSR 不含 HOL 及 Rel-19 DSR 现状 |
| **[5]** | 3GPP **TS 38.211 V19.5.0** (2026)；NR 物理信道与调制 | 规定参数集 $\mu$、120 kHz 时隙 0.125 ms、正常 CP 14 符号与 12 子载波 PRB 栅格 | 第 I/II 节：物理层时间/频率网格权威依据 |
| **[6]** | 3GPP **TS 38.213 V19.5.0** (2026)；NR 控制面物理层过程 | 规定 TDD 上下行方向配置（§11.1）、PDCCH/DCI 授权与 HARQ 反馈时序 | 第 II 节：解释 DDDSU 与 $k_2$=4 调度偏移及控制面约束 |
| **[7]** | 3GPP **TS 38.214 V19.5.0** (2026)；NR 数据面物理层过程（MCS/TBS） | 规定 PUSCH 时域/Type 1 频域分配、MCS 9 参数表与 TBS 计算公式（§6.1.4.2） | 第 II/III 节：算出 5 PRB ≈ 118–123 B 与 8 PRB ≈ 193 B 的最核心标准依据 |
| **[8]** | 3GPP **TS 38.331 V19.4.0** (2026)；NR RRC 协议规范 | 定义 `TDD-UL-DL-Pattern` 与 `ConfiguredGrantConfig` 等高层配置字段 | 第 I 节：静态配置授权 CG 与 TDD 周期字段标准来源 |
| **[9]** | Esswie & Pedersen, arXiv 2020；工业工厂 5G TDD 中断时延与吞吐分析 | 分析工业车间非对称 TDD 配置对上行/下行中断时延与吞吐的权衡 | 第 I 节：印证工业 TDD 非对称结构下上行时延瓶颈 |
| **[10]** | Zhao 等, *China Commun.* 2024；基于 Transformer DRL 的多用户资源分配 | 代表基于深度强化学习与注意力机制的多用户无线资源调度 | 第 I 节：作为高算力 AI 调度代表，对比说明 125 µs 实时 CPU 预算挑战 |
| **[11]** | Nouri 等, arXiv 2025；基于扩散策略的 6G O-RAN 生成式资源分配 | 代表最新生成式扩散模型在无线资源分配中的探索 | 第 I 节：同上，对比凸显 PA-LUS 11.2 µs 轻量化 $O(N)$ 优势 |
| **[12]** | Elkael 等, arXiv 2026；**AUGUSTE**：预测性 URLLC 调度在线学习 dApp | 在 OAI 上通过在线学习预测包到达并提前下发主动授权的前沿工作 | 第 I 节：最接近的预测探测前沿对照，指明其未解决多 UE 满宽占槽与 5 PRB 拆包 |
| **[13]** | Jano 等, *IEEE TNSM* 2026；**QUEST**：用户 QoS 感知上行资源调度 | 通过魔改 UE 固件在 BSR 夹带私有 16-bit HOL 的最新顶刊上行调度器 | 第 I/IV 节：本文实测复现的三大私有 HOL 强基线之一，同台配对硬碰硬！ |
| **[14]** | Hamici-Aubert 等, *IFIP Networking* 2025；剖析 5G NR 时延：跨层交互与生延操作 | 提出跨协议栈边界逐包关联拆解 5G 真实 OAI 时延的经典测量方法 | 第 I/II 节：指导本文四边界同钟逐包测量与协议栈分层时延剖析 |
| **[15]** | Shreedhar & Varghese, *ACM SIGCOMM* 1995；基于赤字轮转（DRR）的高效公平队列 | 提出严格 $O(1)$/$O(N)$ 轻量化欠额公平轮转经典计算机网络算法 | 第 III-A 节：启发 PA-LUS 无预算轮转与债务公平的轻量设计思想 |
| **[16]** | Maghsoudnia 等, arXiv 2026；**LatencyScope**：5G RAN 时延系统级数学框架 | 建立 5G RAN 上行多终端竞争与分段时延拆解的系统级分析框架 | 第 II-B 节：支撑本文四边界上下行分段归因方法 |

### 4.6 全书 57 个专业名词、英文缩写与符号 A–Z 终极速查大词典

以后不论看中文毕业论文、英文会议论文还是读源码日志，只要遇到卡壳的英文缩写或数学符号，直接按首字母来这张总表 3 秒查出大白话解释：

**表 4-6  PA-LUS 论文与 5G 上行调度 57 词 A–Z 终极速查大词典**

| 缩写 / 符号 | 英文全称 / 中文直译 | 大白话解释与本实验对应意义 |
| --- | --- | --- |
| **3GPP** | 3rd Generation Partnership Project（第三代合作伙伴计划） | 制定全球 4G/5G/6G 通信国际标准的权威组织，所有 TS 38.xxx 协议都由它发布。 |
| **5GC** | 5G Core Network（5G 核心网） | 基站背后的大脑网络，包含 AMF（管接入认证）、SMF（管会话）、UPF（转发用户数据）等网元。 |
| **5QI** | 5G QoS Identifier（5G 服务质量标识） | 给不同业务贴的 QoS 等级标签；本文三终端统一设为 5QI 9（Priority 90、PDB 300 ms）以公平比拼算法。 |
| **Ablation（消融实验**） | 控制变量逐项拆部件测试 | 把 PA-LUS 的某个核心功能故意关掉（如关掉 8 PRB 退回 Fix5），看指标掉多少，用来铁证每个部件的真实贡献。 |
| **AM（RLC AM**） | Acknowledged Mode（RLC 确认模式） | RLC 层的一种可靠传输模式：丢了分段会自动重传并按序重组；本实验下行 5 s 尖峰常触发 DL RLC AM 重组等待。 |
| **APP** | Arrival-aware Proactive Probing（到达感知主动探测模块） | 本文 PA-LUS 两大核心模块之一，负责猜包什么时候来、算需要多宽车道（5/8/5 PRB）并提前发试探通行证。 |
| **BIP** | Backlog Isolation and Protection（积压隔离与保护模块） | 本文 PA-LUS 两大核心模块之一，负责给已知积压用 $O(N)$ 排序、对视觉大包动态收口留保护带、并在 DTX 时冷却保护。 |
| **BSR** | Buffer Status Report（缓存状态报告） | 终端夹在数据里发给基站的报告，告诉基站“我缓存里还剩多少字节”；**标准 BSR 只报字节数，不报包等了多久（HOL**）。 |
| **CCE** | Control Channel Element（控制信道单元） | 基站下行 PDCCH 用来发送 DCI 通行证的最小物理控制资源单位；PA-LUS 严格保留原版 CCE 校验防冲突。 |
| **CG** | Configured Grant（配置授权） | 3GPP 免 SR 握手的周期静态预留授权（类似包月固定班车）；分 Type 1（RRC 配好即生效）与 Type 2（DCI 激活）。 |
| **Clipped EWMA** | 限幅指数加权移动平均 | 带误差上下限（±*T̂*/4）的平滑滤波器，防止单次重传尖峰把学到的发包周期拉歪。 |
| **CP（Normal CP**） | Cyclic Prefix（循环前缀） | 每个 OFDM 符号前加的防多径干扰保护段；正常 CP 下 1 个时隙固定包含 14 个 OFDM 符号。 |
| **C-RNTI** | Cell Radio Network Temporary Identifier（小区无线网络临时标识） | 基站给每台接入终端发的“临时工牌号”（16 位整数）；PA-LUS 严禁按工牌号硬编码特殊优待。 |
| **DCI** | Downlink Control Information（下行控制信息） | 基站通过 PDCCH 下发给终端的“调度通行证”，写明终端在哪个时隙、用哪几条 PRB、用什么 MCS 发送数据。 |
| **DDDSU** | 3 下行 + 1 混合 + 1 上行 TDD 帧图样 | 本文 120 kHz 下的 5 槽（0.625 ms）循环图样，每周期仅 1 个完整上行槽 U，上行资源极其稀缺。 |
| **DL / UL** | Downlink（下行）/ Uplink（上行） | DL 是基站→终端方向；UL 是终端→基站方向。本文主攻 UL，并用四边界证明剩余尾时延 60%–70% 已在 DL。 |
| **DMRS** | Demodulation Reference Signal（解调参考信号） | 物理层插在数据包里的“定位标尺”，帮基站估计信道并正确解调数据，会占用少量 RE 开销。 |
| **DRR** | Deficit Round Robin（赤字轮转调度） | Shreedhar & Varghese（SIGCOMM 1995）提出的经典 $O(1)$ 轻量化公平队列算法，启发了本文欠账轮转思想。 |
| **DSR** | Delay Status Report（延迟状态报告） | 3GPP Rel-19 在 TS 38.321 §5.4.9 新增的标准延迟报告机制，目前商用终端尚未普及，本文不依赖它。 |
| **DTX** | Discontinuous Transmission（不连续发射 / 基站漏检） | 基站发了授权却未在 PUSCH 检出有效发射信号；连续 10 次 PUSCH DTX 在 OAI 中会触发链失步停调度。 |
| **eBPF** | extended Berkeley Packet Filter（扩展伯克利包过滤器） | Linux 内核级非侵入高速观测工具，本文在独立核上用它零丢失采集调度耗时、空探测、PRB 收口与无 TB 漏检。 |
| **ECDF / CDF** | Empirical Cumulative Distribution Function（经验累积分布函数） | 展示“有多少比例的包时延 ≤ $x$”的统计曲线；曲线越靠左上角代表整体时延越快。 |
| **EDF** | Earliest Deadline First（最早截止期优先） | 谁离时延死线 PDB 越近谁先发的经典算法；依赖私有 HOL，且不看信道导致方差极大。 |
| **FR2（n261**） | Frequency Range 2（高频毫米波频段，24.25–52.6 GHz） | 毫米波高频段；n261 覆盖 27.5–28.35 GHz，带宽大、支持 120 kHz 超短 0.125 ms 时隙。 |
| **$G$（Grant Seats**） | 每完整上行槽最大并行授权名额 | 本文测试床为 $G$ = 2，即每轮最多同时发给 2 台终端上行通行证，3 台终端并存必然发生 3 抢 2。 |
| **$G_{\mathrm{dtx}}$ 与 $d_{\mathrm{guard}}$** | DTX 冷却保护窗口长度与当前倒计时 | 大包触发 DTX 时把 $d_{\mathrm{guard}}$ 重载为 $G_{\mathrm{dtx}}$（本文测 0/8/32 轮），期间暂停动态收口保护大包平稳渡过扰动。 |
| **gNB** | Next Generation NodeB（5G NR 基站） | 5G 无线接入网的核心基站设备；本文 PA-LUS 算法完全部署在 gNB 的上行 MAC 调度器内部。 |
| **GTP-U / N3** | GPRS Tunnelling Protocol User Plane（用户面隧道协议） | 基站（gNB）与核心网（UPF）之间传输用户数据的 N3 接口隧道（走 UDP 2152 端口），是本文上行终点抓包边界。 |
| **HARQ** | Hybrid Automatic Repeat reQuest（混合自动重传请求） | 物理层/MAC 层毫秒级纠错重传机制；在 PA-LUS 四级优先级中永远排在最前面（绝对第一优先）。 |
| **HOL** | Head-of-Line Delay（队首等待时间） | 终端发送队列里最老那个数据包从入队到现在的精确等待时长；标准 BSR 不含此字段，强基线靠魔改 UE 固件透传。 |
| **IEEE-754** | 浮点数国际二进制表示标准 | 正双精度浮点数按位转成 64 位无符号整数后大小顺序完全不变，PA-LUS 借此实现零比较 $O(N)$ 基数排序。 |
| **$k_2$** | UL Grant 到 PUSCH 发送的时域时隙偏移 | 基站下发上行 DCI 后，终端延迟 $k_2$ 槽才在空口发数据；本文固定 $k_2$ = 4 槽（0.5 ms）。 |
| **LCG** | Logical Channel Group（逻辑信道组） | 终端把多个逻辑信道分组后按组上报 BSR 缓存字节量（标准最多 8 组）。 |
| **MAC** | Medium Access Control（媒体接入控制层） | 5G 协议栈第 2 层的核心调度大管家，决定每 0.125 ms 谁能上车、用多少 PRB、何时重传。PA-LUS 就写在这一层。 |
| **MCS** | Modulation and Coding Scheme（调制与编码方案） | 综合表示调制阶数（如 QPSK/16QAM/64QAM）与码率的索引号；本文受控上限固定 MCS 9（QPSK，稳定高可靠）。 |
| **M-LWDF** | Modified Largest Weighted Delay First（修正最大加权延迟优先） | 把 HOL 等待时间乘在 PF 公式上的强经典调度器；是本文实测最强的私有 HOL 强对照（4 ms 74.09%，UL P99 20.64 ms）。 |
| **$N_i^{\mathrm{miss}}$（无 TB 漏检**） | 已授权但基站未检出有效传输块的次数 | 衡量同槽频域干扰和 DTX 噪声的关键白盒指标；PA-LUS-Guard 将 UE 2 该项从 227 次压降 75.3% 至 56 次。 |
| **netns / TUN** | Linux Network Namespace（网络命名空间）/ 虚拟隧道网卡 | 把 3 台同机运行的 UE 彻底隔离在独立网络栈中，保证所有数据包必须真刀真枪飞过 5G 协议栈而不走本地环回。 |
| **NR** | New Radio（5G 新空口） | 3GPP 制定的第五代移动通信无线接入技术标准体系。 |
| **OAI** | OpenAirInterface（开源 5G 协议栈平台） | 由法国 EURECOM 牵头维护的全球主流开源完整 5G 基站/终端 C 语言软件实现。 |
| **OFDM** | Orthogonal Frequency Division Multiplexing（正交频分复用） | 5G 物理层把宽带切成无数正交窄子载波并行传数据的基础波形技术。 |
| **P99（99 百分位**） | 99th Percentile Tail Latency（99% 尾时延） | 99% 的包都快于该值、只有最慢 1% 超过该值的边界指标，是工业低时延最重要的长尾稳定性考核标准。 |
| **PA-LUS** | Proactive and Adaptive Lightweight Uplink Scheduler | 本文提出的主动自适应轻量化上行调度器总称，由 APP + BIP 双模块构成；衍生三档：PA-LUS / PA-LUS-Guard / PA-LUS-Budget。 |
| **PDB** | Packet Delay Budget（分组时延预算） | 5G QoS 定义的数据包最大可容忍单向传输时延上限（本文统一 5QI 9 对应 300 ms）。 |
| **PDCCH / PUCCH** | 物理下行控制信道 / 物理上行控制信道 | PDCCH 负责基站往下发 DCI 通行证；PUCCH 负责终端往上发 SR 举手请求和 ACK/NACK 反馈。 |
| **PDCP / RLC / SDAP** | 5G 第 2 层用户面协议子层 | 数据包从上到下依次穿过 SDAP（QoS 映射）→ PDCP（加密排序）→ RLC（分段重组）→ MAC（调度组包），每层都会加协议头。 |
| **PF** | Proportional Fair（比例公平调度） | 按“当前瞬时速率 / 历史平均吞吐”打分的经典基线调度器，兼顾效率与吞吐公平但不感知低时延。 |
| **PRB（RB 0–65**） | Physical Resource Block（物理资源块） | 频域资源分配最小单位（12 子载波 = 1.44 MHz @ 120 kHz）；本文 100 MHz 共 66 PRB，编号 RB 0 到 RB 65。 |
| **PUSCH** | Physical Uplink Shared Channel（物理上行共享信道） | 真正承载终端用户上行数据（视频、控制包、告警包）的空口高速主干道。 |
| **QPSK** | Quadrature Phase Shift Keying（正交相移键控） | 每符号传 2 比特（$Q_m$=2）的高抗噪调制方式；本文 MCS 9 即采用 QPSK。 |
| **QUEST** | User-Based QoS Aware Uplink Resource Scheduling（IEEE TNSM 2026） | 融合优先级、TBS 与私有 16-bit HOL 截止期余量的最新顶刊上行调度器，是本文同台配对的强对照之一。 |
| **Radix Sort（基数排序**） | 非比较桶排序算法（本文 16 轮 4-bit） | 不靠两两比较，按二进制位分桶排定 64 位整数键值，保证严格 $O(N)$ 线性时间与零最坏抖动。 |
| **RTT** | Round-Trip Time（端到端往返时延） | 数据包从应用发出 $t_0$ 经上行到服务器再经下行回到应用 $t_3$ 的完整来回总时间。 |
| **$S_{\mathrm{due}}$ / $S_{\mathrm{out}}$ / $S_{\mathrm{fb}}$** | APP 三态到达窗口状态 | $S_{\mathrm{due}}$（临近到达态：快到点了集中探测）、$S_{\mathrm{out}}$（窗外静默态：刚发完省探测）、$S_{\mathrm{fb}}$（回退兜底态：未收敛或随机流低频兜底）。 |
| **SR** | Scheduling Request（调度请求） | 终端在 PUCCH 上发给基站的 1 比特“举手信号”，申请基站发一份上行授权。 |
| **TBS** | Transport Block Size（传输块大小） | 单次上行授权在物理层实际能装下的 MAC 字节容量（如 MCS 9 下 5 PRB ≈ 118–123 B，8 PRB ≈ 193 B）。 |
| **VRTSIM 1.0** | Virtual Real-Time Radio Simulator（实时射频仿真器） | 以 1.0 倍真实物理流速运行多 UE 完整 OAI 协议栈的共享内存射频仿真平台。 |
