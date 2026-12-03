# 第三步启动命令 · PF 与异构三 UE VRTSIM 1.0 基线

本页记录 `TEST-722` 在 `oi-wireless-ran-base` 上实际验证通过的 VRTSIM 1.0 分终端启动命令与异构 UDP 业务入口（保持原核心网运行，核组隔离与收尾还原详见 `TEST-722`）。原双 UE 轻载 ping 命令仍可直接复用：[第二步门限 0 双 UE 的实际命令](第二步/1_门限0的ping多UE.md)。

## 1. 先核对实际调度入口（只读）

```bash
cd ~/oiwireless/oi-wireless-ran-base
rg -n 'static void pf_ul|base_coeff|qsort\(UE_sched' openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_ulsch.c
```

## 2. 分终端启动 gNB 与三台 UE（VRTSIM 1.0，以主测组 `oi-pfhetero1203-main` 为例）

- 无线配置：`n261 / 100 MHz / 120 kHz / 66 PRB / DDDSU`、门限 0、MCS 上限 9、空闲探测后置（`OAI_RESEARCH_PROBE_POLICY=residual`）。
- 依次按 `UE 1 → UE 3 → UE 2` 在独立终端启动，确认各自独立 TUN 接口与反向 UPF 路由后再启动业务。

**终端 1：gNB**

```bash
cd ~/oiwireless/oi-wireless-ran-base/cmake_targets/ran_build/build
sudo OAI_RESEARCH_PROBE_POLICY=residual ./nr-softmodem -O ../../../targets/PROJECTS/GENERIC-NR-5GC/CONF/gnb1.sa.band261.fr2.66PRB.5slot.100MHz.gate0.vrtsim.conf --sa --device.name vrtsim --vrtsim.role server --vrtsim.timescale 1.0 --vrtsim.num_ues 3 --vrtsim.connection_descriptor /tmp/oi-pfhetero1203-main.desc --vrtsim.shm_channel_name oi-pfhetero1203-main
```

**终端 2：UE 1（`s2m56u0`，`ue_id=0`，`ue_cpu=5`）**

```bash
cd ~/oiwireless/oi-wireless-ran-base/cmake_targets/ran_build/build
sudo ip netns exec s2m56u0 ./nr-uesoftmodem --band 261 -C 27547560000 -r 66 --numerology 3 --ssb 301 --sa -O ~/oiwireless/analysis-source-audit/step2-multiue56-20261118/environment/private/ue0.conf --ue-txgain 0 --ue-rxgain 20 --ue-fo-compensation --device.name vrtsim --vrtsim.role client --vrtsim.ue_id 0 --vrtsim.ue_cpu 5 --vrtsim.connection_descriptor /tmp/oi-pfhetero1203-main.desc --vrtsim.shm_channel_name oi-pfhetero1203-main
```

*(UE 2、UE 3 在独立终端将命名空间、配置、ID 与 CPU 分别替换为 `s2m56u1 / ue1.conf / ue_id=1 / ue_cpu=6` 与 `s2m56u2 / ue2.conf / ue_id=2 / ue_cpu=7`。)*

## 3. 独立异构 UDP 业务与四边界统计工具

- 工具位于研究仓库 `research/latency-analysis/step3-pf-hetero-v1/`（含 `traffic.py`、`analyze.py`、`test_offline.py` 与完整 `README.md`）。
- 业务端与回显端、四路 `tcpdump` 即时模式抓包及只读授权探针与 RAN 进程严格分离；各档（同构轻载 / 先导 / 异构主测 / 异构高压）的完整执行命令保存在本地证据目录 `analysis-source-audit/step3-pf-hetero-20261203/*/commands.txt`。

[第三步规划](../文献导读/第三步规划_PF基线与调度核验.md) · [第三步知识点](../算法知识点说明/十二步知识点/第三步知识点_PF.md) · [第三步结果与分析](../研究结果与分析/第三步结果与分析_PF.md) · [返回启动命令总目录](启动命令总目录.md)
