# 思科 CCNP Data Center 350-601 DCCOR 模拟卷（20 题）

> 覆盖 NX-OS、VXLAN EVPN、ACI、存储网络与数据中心自动化。共 20 题：12 道单项选择 + 8 道多项选择。

# 第一部分　单项选择题（第 1–12 题）

**1.** Cisco Nexus 交换机运行的操作系统是？

- A. NX-OS
- B. IOS XE
- C. IOS XR
- D. CatOS

**答案：A**

**解析**
- Nexus 数据中心交换机运行 NX-OS，具备基于 Linux 的内核、独立管理面与数据面以及丰富的虚拟化与自动化特性。

---

**2.** 关于 VXLAN 的 VNI，下列说法正确的是？

- A. VNI 为 24 位标识，用于区分租户网络，最多支持约 1600 万个 VNI
- B. VNI 只有 12 位，等同于 VLAN ID
- C. VNI 仅用于路由表
- D. VNI 无法与 VLAN 映射

**答案：A**

**解析**
- VXLAN 使用 24 位 VNI 标识二层网络，突破 VLAN 4094 的限制；Nexus 上可将 VLAN 映射到 VNI。

---

**3.** 在 VXLAN EVPN 网络中，负责 BUM 流量转发并抑制泛洪的是？

- A. EVPN 控制面学习的 MAC/IP 路由与 ARP 抑制，未知单播可转为已知单播或按策略处理
- B. STP
- C. OSPF
- D. CDP

**答案：A**

**解析**
- EVPN 通过 MP-BGP 分发 MAC/IP 可达性，VTEP 提前学习主机位置，并可做 ARP 抑制，减少未知单播和 BUM 泛洪。

---

**4.** Cisco ACI 架构中，负责集中策略管理和控制的是？

- A. APIC 控制器
- B. Spine 交换机
- C. Leaf 交换机
- D. 终端网卡

**答案：A**

**解析**
- ACI 采用 Spine-Leaf 架构，APIC 作为 SDN 控制器提供策略模型、配置下发和租户管理；Leaf 执行策略，Spine 负责转发。

---

**5.** 关于 ACI 中的 Tenant、VRF、Bridge Domain 和 EPG，下列说法正确的是？

- A. Tenant 是隔离单元，VRF 提供三层隔离，BD 提供二层广播域，EPG 对应用进行策略分组
- B. EPG 只能表示物理服务器
- C. VRF 用于二层转发
- D. Tenant 不能包含多个 VRF

**答案：A**

**解析**
- ACI 策略模型以 Tenant 为租户边界，VRF 隔离路由，BD 定义二层域，EPG 将同类应用端点归组并施加 Contract 策略。

---

**6.** 数据中心存储网络中的 Fibre Channel 主要提供什么？

- A. 块级存储访问的低延迟高可靠专用网络
- B. 文件级共享服务
- C. 对象存储接口
- D. 仅用于 IP 路由

**答案：A**

**解析**
- FC 是专用存储网络协议，通过 HBA、FC 交换机连接主机和存储阵列，提供块级访问与低延迟特性。

---

**7.** 关于 Nexus 的 vPC（Virtual Port Channel），下列说法正确的是？

- A. 两台 Nexus 设备逻辑上组成一台设备，下游设备可同时双活接入两条链路而避免 STP 阻塞
- B. vPC 只能用于单台设备
- C. vPC 必须关闭 STP 才能工作
- D. vPC 不支持多链路冗余

**答案：A**

**解析**
- vPC 通过 peer-link 和 peer-keepalive 协调两台 Nexus，向下游呈现统一逻辑设备，实现双活链路和冗余，避免 STP 阻断。

---

**8.** 数据中心网络中，Underlay 使用 ECMP 的目的是？

- A. 在多条等价路径之间负载分担并提供链路冗余
- B. 阻止所有多路径转发
- C. 只走单条路径保证顺序
- D. 用于替代 BGP

**答案：A**

**解析**
- Spine-Leaf Underlay 通常运行 OSPF/IS-IS/BGP，通过 ECMP 将流量均匀分散到多条等价链路，提高带宽利用率与可靠性。

---

**9.** 关于 Cisco Nexus 的 vPC peer-link 作用，下列说法正确的是？

- A. 承载 vPC 成员间的控制同步和部分二层流量，需保证高带宽
- B. 只用于带外管理
- C. 可以随意配置为 100Mbps 链路
- D. 不承载任何数据

**答案：A**

**解析**
- peer-link 用于同步 MAC/ARP 等表项并承载对等体间及孤岛端口流量，应使用高带宽聚合链路，避免成为瓶颈。

---

**10.** 关于数据中心网络自动化，下列工具/接口正确的是？

- A. NX-OS 支持 NX-API、NETCONF/RESTCONF 和 Ansible 模块实现自动化配置
- B. Nexus 只能用命令行逐台配置
- C. ACI 不支持 API
- D. 自动化与数据中心无关

**答案：A**

**解析**
- Nexus 与 ACI 都提供 REST API、NX-API 等接口，可结合 Ansible、Terraform 等工具实现声明式自动化。

---

**11.** 关于 ACI 的 Contract，下列说法正确的是？

- A. 定义 EPG 之间允许的通信规则（类似分布式防火墙策略）
- B. 用于配置物理电源
- C. 只能拒绝所有流量且无法放行
- D. 是硬件连线规范

**答案：A**

**解析**
- Contract 定义 Provider 与 Consumer EPG 之间的访问规则（协议、端口、方向等），由 Leaf 硬件分布式执行，实现白名单式通信控制。

---

**12.** 数据中心运维中，使用 Telemetry（流式遥测）相比传统 SNMP 轮询的优势是？

- A. 以更高频率、更细粒度持续推送性能和状态数据，适合大规模实时监控
- B. 只能每分钟轮询一次
- C. 无法监控接口状态
- D. 不需要任何网络连接

**答案：A**

**解析**
- Model-Driven Telemetry 由设备主动推送数据，采样频率高、开销可控，可实现接近实时的分析和故障发现。

---

# 第二部分　多项选择题（第 13–20 题）

**13.** 数据中心 Spine-Leaf 架构的优势包括哪些？（多选）

- A. 任意 Leaf 到 Leaf 之间路径跳数一致，可预测时延
- B. 支持水平扩展，增加 Spine/Leaf 即可扩容
- C. 通过 ECMP 实现多路径负载分担
- D. 依赖 STP 阻塞大量链路

**答案：ABC**

**解析**
- Spine-Leaf 提供无环三层转发、ECMP 多路径和可预测低时延，不依赖 STP 阻塞链路，适合大规模数据中心。

---

**14.** 关于 VXLAN EVPN 多租户网络，下列说法正确的有？（多选）

- A. 通过 VNI 隔离不同租户
- B. EVPN 使用 MP-BGP 分发 MAC/IP 路由
- C. 通过 Anycast Gateway 实现分布式网关
- D. 必须使用单台 VTEP 才能工作

**答案：ABC**

**解析**
- VXLAN EVPN 支持 VNI 隔离、MP-BGP 控制面和分布式 Anycast 网关，VTEP 可分布在多台 Leaf/交换机上实现多活与扩展。

---

**15.** 关于 Cisco ACI，下列说法正确的有？（多选）

- A. APIC 管理策略和配置
- B. Leaf 执行策略，Spine 负责高速转发
- C. 支持与虚拟化平台（VMware/Nutanix 等）和容器集成
- D. ACI 只能用命令行逐台配置

**答案：ABC**

**解析**
- ACI 是策略驱动的 SDN 架构，APIC 管理策略，Leaf/Spine 执行转发，支持计算、虚拟化与容器环境集成。

---

**16.** 存储网络设计的关键考虑包括哪些？（多选）

- A. 双 Fabric 冗余与多路径
- B. 合理 Zoning，避免全互联
- C. 流量隔离与 QoS 保障
- D. 所有主机接同一台 FC 交换机且不做冗余

**答案：ABC**

**解析**
- FC SAN 需要双 Fabric、多路径、精细化 Zoning 和流量隔离；单交换机接入会带来单点故障。

---

**17.** 关于 Nexus vPC，下列说法正确的有？（多选）

- A. 需配置 peer-link 和 peer-keepalive
- B. 建议 peer-keepalive 走独立管理网络
- C. 支持双活接入和跨设备链路聚合
- D. 无需任何一致性检查

**答案：ABC**

**解析**
- vPC 对 peer-link 带宽、peer-keepalive 独立链路和 vPC domain 参数一致性有要求，否则可能导致双活断裂或转发异常。

---

**18.** 数据中心运维监控常用手段包括哪些？（多选）

- A. SNMP 轮询设备指标
- B. Model-Driven Telemetry 流式遥测
- C. Syslog 日志与 NetFlow/sFlow 流量分析
- D. 只在故障后人工登录查看

**答案：ABC**

**解析**
- SNMP、Telemetry、日志与流量分析可提供实时和历史的运维数据；故障后才查看会延长 MTTR。

---

**19.** 数据中心自动化与 IaC 的实践包括哪些？（多选）

- A. 使用 Ansible/NX-API 批量配置交换机
- B. 使用 Git 版本化管理配置模板
- C. 先测试验证再灰度部署
- D. 自动化脚本不需要备份和回滚计划

**答案：ABC**

**解析**
- 自动化需版本化、可测试、可回滚，并在灰度中验证；无备份和回滚的变更风险很高。

---

**20.** 关于数据中心高可用设计，下列说法正确的有？（多选）

- A. 双核心/双 Spine 冗余
- B. 服务器双网卡分别接入不同 Leaf，配合 vPC 或 LACP
- C. 电源、风扇和链路冗余
- D. 单核心单链路即可满足所有高可用需求

**答案：ABC**

**解析**
- 数据中心高可用需要设备、链路、网卡和供电多层面冗余；单核心单链路存在明显单点。
