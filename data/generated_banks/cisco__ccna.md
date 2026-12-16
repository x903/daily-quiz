# 思科 CCNA 200-301 模拟卷（20 题）

> 覆盖网络基础、交换、路由、IP 服务、安全与自动化。共 20 题：12 道单项选择 + 8 道多项选择。

# 第一部分　单项选择题（第 1–12 题）

**1.** 交换机在转发帧时，如果目的 MAC 地址在 MAC 地址表中不存在，会如何处理？

- A. 在除接收端口外的同一 VLAN 端口泛洪
- B. 直接丢弃并记录日志
- C. 从接收端口发回
- D. 转换成广播 IP 包路由

**答案：A**

**解析**
- 交换机对未知单播帧在同一 VLAN 内泛洪，同时学习源 MAC 与端口的映射，待目的主机回应后建立表项。

---

**2.** 下列关于 VLAN Trunk（802.1Q）的说法正确的是？

- A. Trunk 链路携带 VLAN 标签，可承载多个 VLAN 流量
- B. Trunk 只能承载一个 VLAN
- C. Access 端口默认给帧打上多个 VLAN 标签
- D. 802.1Q 使用 64 位标签

**答案：A**

**解析**
- Trunk 通过 802.1Q 标签在一条链路上区分多个 VLAN；Access 端口只属于一个 VLAN 且通常剥离标签。

---

**3.** 主机 A 的 IP 为 192.168.1.10/24，网关为 192.168.1.1；主机 B 为 10.0.0.5/24。A 向 B 发包时目的 MAC 地址是？

- A. 网关 192.168.1.1 的 MAC 地址
- B. 主机 B 的 MAC 地址
- C. 广播 MAC 地址
- D. A 自己的 MAC 地址

**答案：A**

**解析**
- B 不在 A 的网段内，A 需要通过默认网关转发；A 解析网关的 MAC 并把帧发给网关，三层地址仍是 B 的 IP。

---

**4.** 关于 IPv6 地址压缩规则，下列正确的是？

- A. 一组连续的 0 可用 :: 代替一次，前导 0 可省略
- B. :: 可以出现多次
- C. 地址中间和末尾的 0 都不能省略
- D. IPv6 地址长度是 64 位

**答案：A**

**解析**
- IPv6 每组前导零可省略，连续全零组可用 :: 压缩且只能使用一次；地址总长 128 位。

---

**5.** 一台思科交换机需要配置默认网关，应使用哪条命令？

- A. ip default-gateway 192.168.1.1
- B. ip route 0.0.0.0 0.0.0.0 192.168.1.1（二层交换机管理场景）
- C. ip address dhcp
- D. gateway 192.168.1.1

**答案：A**

**解析**
- 二层交换机管理流量默认网关使用 ip default-gateway；三层交换机可通过 ip route 配置默认路由。

---

**6.** 关于 OSPF 的 Router ID，下列说法正确的是？

- A. 未手动配置时自动选择最高的 Loopback 接口 IP，其次选择最高的物理接口 IP
- B. 必须手动配置
- C. 使用 MAC 地址作为 Router ID
- D. Router ID 可以重复

**答案：A**

**解析**
- OSPF Router ID 是 32 位标识，未手工配置时按最高 Loopback IP、再按最高活动物理接口 IP 选举；同一区域不能重复。

---

**7.** 思科设备中，查看路由表的命令是？

- A. show ip route
- B. show mac address-table
- C. show vlan brief
- D. show running-config interface

**答案：A**

**解析**
- show ip route 显示路由表条目及来源（直连、静态、动态），show mac address-table 用于查看 MAC 表。

---

**8.** 某接口配置了 switchport mode access 和 switchport access vlan 10，关于该接口正确的是？

- A. 该端口仅属于 VLAN 10，通常用于连接终端设备
- B. 该端口是 Trunk，可承载所有 VLAN
- C. 端口会自动成为三层路由接口
- D. 该端口无法转发数据

**答案：A**

**解析**
- Access 端口属于单一 VLAN，收发的无标签帧归入该 VLAN，通常连接 PC、打印机等终端；连接交换机间常用 Trunk。

---

**9.** 关于 DHCP，下列说法正确的是？

- A. 客户端可通过广播 Discover 发现 DHCP 服务器，服务器分配 IP、掩码、网关和 DNS 等参数
- B. DHCP 只能分配 IP 地址，不能提供网关
- C. DHCP 使用 TCP 67/68 端口
- D. 客户端无需请求即可永久使用地址

**答案：A**

**解析**
- DHCP 基于 UDP 67/68，通过 Discover/Offer/Request/ACK 分配地址及网关、DNS 等选项，租约有期限。

---

**10.** 关于 NAT 与 PAT，下列说法正确的是？

- A. PAT 使用源 IP 加源端口映射多个内部主机到同一公网 IP
- B. NAT 只能一对一转换，不支持多对一
- C. NAT 会改变目的 IP 但从不改变源 IP
- D. PAT 使用 ICMP 端口区分会话

**答案：A**

**解析**
- PAT（NAPT）通过源端口区分内部多个会话，复用同一公网 IP；适合内部主机访问互联网的典型场景。

---

**11.** 思科交换机配置 SSH 管理时，下列哪项是必需的？

- A. 配置 hostname、domain name、RSA 密钥、本地用户名密码和 line vty 的 transport input ssh
- B. 只需要配置 enable 密码
- C. 不需要生成 RSA 密钥
- D. 必须在所有端口启用 telnet

**答案：A**

**解析**
- SSH 需要主机名和域名生成 RSA 密钥，配置本地用户认证，并在 VTY 线路指定 transport input ssh；Telnet 明文不安全。

---

**12.** 关于思科设备中 CDP 与 LLDP，下列说法正确的是？

- A. 都是邻居发现协议，用于发现直连设备信息；CDP 是思科私有协议，LLDP 是 IEEE 标准
- B. 两者都是路由协议
- C. CDP 只能发现三层邻居
- D. LLDP 仅用于 IPv6

**答案：A**

**解析**
- CDP 与 LLDP 均用于发现直连邻居的型号、端口和地址等信息；CDP 为思科私有，LLDP 为厂商中立标准协议。

---

# 第二部分　多项选择题（第 13–20 题）

**13.** 关于生成树协议 STP/RSTP，下列说法正确的有？（多选）

- A. 消除二层环路，选举根桥并阻塞冗余端口
- B. 端口状态包括 Blocking、Listening、Learning、Forwarding 等（传统 STP）
- C. 根桥选举比较 Bridge ID（优先级 + MAC），优先级越低越优
- D. STP 会自动聚合链路带宽

**答案：ABC**

**解析**
- STP 通过根桥选举和端口角色/状态切换防环，Bridge ID 越小越优；链路带宽聚合由 EtherChannel 实现。

---

**14.** 下列关于 Trunk 与 VTP 的说法正确的有？（多选）

- A. Trunk 封装 802.1Q 标签，可承载多个 VLAN
- B. Native VLAN 上的帧通常不打标签
- C. 两端 Trunk 的 Native VLAN 应保持一致，避免流量错乱
- D. Access 端口可以承载多个 VLAN 的带标签流量

**答案：ABC**

**解析**
- Trunk 承载多 VLAN，Native VLAN 流量不带标签，两端不一致会导致 VLAN 错位；Access 端口只属于一个 VLAN。

---

**15.** 关于路由基础，下列说法正确的有？（多选）

- A. 静态路由手工配置，适合简单或默认路由场景
- B. 管理距离（AD）用于比较不同来源路由的可信度
- C. 最长前缀匹配优先于前缀较短的匹配
- D. 默认路由 0.0.0.0/0 比所有明细路由都优先

**答案：ABC**

**解析**
- 路由选路先比较前缀长度，最长匹配优先，再比较管理距离和度量值；默认路由最后匹配所有未命中流量。

---

**16.** 关于 OSPF 的基本概念，下列说法正确的有？（多选）

- A. 邻居通过 Hello 报文发现和维持，Hello 间隔和 Dead 间隔需匹配
- B. 区域 0 是骨干区域
- C. 支持 VLSM 和 CIDR，使用 SPF 算法
- D. OSPF 使用 TCP 协议号 89 建立邻接

**答案：ABC**

**解析**
- OSPF 使用 Hello 建立邻居、LSA 同步链路状态并运行 SPF 计算；协议号是 89，直接封装在 IP 中而非 TCP。

---

**17.** 网络安全基础配置包括哪些？（多选）

- A. 为 VTY 配置 SSH 并限制可访问的源地址
- B. 启用端口安全（Port Security）限制 MAC 数量
- C. 对未使用端口执行 shutdown 并划入隔离 VLAN
- D. 所有设备使用相同的默认口令且不修改

**答案：ABC**

**解析**
- 收敛管理面访问、端口安全和关闭闲置端口可降低攻击面；默认口令不改是常见入侵入口。

---

**18.** 关于 ACL（访问控制列表），下列说法正确的有？（多选）

- A. 标准 ACL 只匹配源 IP，扩展 ACL 可匹配源/目的 IP、协议和端口
- B. ACL 按顺序匹配，命中第一条即停止
- C. 每个 ACL 末尾有隐式 deny any
- D. 标准 ACL 应尽量放在靠近源的位置

**答案：ABC**

**解析**
- ACL 顺序匹配、末尾隐式拒绝；标准 ACL 只匹配源地址，适合放在靠近目的端，扩展 ACL 应尽量靠近源端以尽早过滤。

---

**19.** 关于思科 IOS 设备管理与操作，下列说法正确的有？（多选）

- A. 使用 copy running-config startup-config 保存配置
- B. 使用 show running-config 查看当前运行配置
- C. 使用 show interfaces status 查看接口状态
- D. 修改配置后无需保存会自动写入启动配置

**答案：ABC**

**解析**
- running-config 在运行内存中，修改后需显式保存到 startup-config 否则重启丢失；show 命令用于查看运行状态。

---

**20.** 关于网络自动化与可编程性，下列说法正确的有？（多选）

- A. REST API 使用 HTTP 方法和 JSON/XML 交换数据
- B. NETCONF/YANG 用于标准化配置与状态访问
- C. Ansible 等工具可通过 SSH/NETCONF 批量配置网络设备
- D. 所有网络配置都只能通过手动登录逐台完成

**答案：ABC**

**解析**
- 网络自动化可通过 REST API、NETCONF/YANG 和编排工具实现批量、可重复的配置管理，逐台手工操作效率低且易出错。
