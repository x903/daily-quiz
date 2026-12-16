# 红帽 RHCA 模拟卷（20 题）

> 覆盖 OpenShift、高级自动化、Ceph 存储、Satellite 与性能调优。共 20 题：12 道单项选择 + 8 道多项选择。

# 第一部分　单项选择题（第 1–12 题）

**1.** OpenShift 中，用于构建、部署和管理容器化应用的核心 API 对象是？

- A. DeploymentConfig/Deployment、BuildConfig、ImageStream、Route 等资源
- B. 只能使用裸 Pod
- C. 只支持虚拟机
- D. 不使用 Kubernetes 资源

**答案：A**

**解析**
- OpenShift 在 Kubernetes 之上扩展了 BuildConfig、ImageStream、DeploymentConfig（新版推荐 Deployment）、Route、Project 等资源，提供完整应用平台能力。

---

**2.** 关于 OpenShift 的 Route 与 Kubernetes Ingress，下列说法正确的是？

- A. Route 是 OpenShift 原生七层路由资源，由 Router（HAProxy）实现；也支持 Ingress
- B. Route 只能用于四层 TCP
- C. Route 不提供 TLS 终止
- D. OpenShift 不支持外部访问

**答案：A**

**解析**
- Route 通过 HAProxy Router 暴露服务，支持 HTTP/HTTPS 路径/主机路由、TLS 终止与重加密，也可使用标准 Ingress。

---

**3.** 关于 OpenShift 的 SCC（Security Context Constraints），下列说法正确的是？

- A. 控制 Pod 可使用的用户、权限、卷类型等安全能力，类似集群级安全策略
- B. SCC 只控制网络流量
- C. SCC 无法限制特权容器
- D. 所有用户默认拥有 anyuid 权限

**答案：A**

**解析**
- SCC 定义 Pod 可请求的安全上下文范围，如 runAsUser、privileged、hostPath、capabilities 等；默认普通用户使用 restricted-v2 等受限 SCC。

---

**4.** OpenShift 集群中，用于监控和告警的内置组件通常是？

- A. Prometheus + Alertmanager + Grafana 组成的监控栈
- B. 只使用 syslog
- C. 只使用 SNMP
- D. 只使用 cron

**答案：A**

**解析**
- OpenShift 内置基于 Prometheus 的监控体系，采集平台和用户工作负载指标，Alertmanager 负责告警路由，Grafana 用于可视化。

---

**5.** Ansible 自动化中，需要跨多个主机协调滚动更新（每批更新一部分并等待健康检查），最合适的机制是？

- A. serial 配合 handlers/flush_handlers 和健康检查任务
- B. 一次性全部主机并行且不检查
- C. 只使用单个主机执行
- D. 关闭所有失败重试

**答案：A**

**解析**
- serial 控制每批主机数量，配合 run_once 或 flush_handlers 在批次间执行处理和检查，实现可控滚动更新与故障暂停。

---

**6.** 关于 Ansible Automation Platform（AAP）中的凭证与权限，下列说法正确的是？

- A. 凭证加密存储并可按组织/团队做 RBAC 授权，审计作业执行
- B. 凭证明文保存在 Playbook 中
- C. AAP 不支持 RBAC
- D. 所有用户共享管理员账号

**答案：A**

**解析**
- AAP 通过凭证 Center 加密管理 SSH/云/API 凭据，结合 RBAC、项目/清单/模板权限和作业审计实现企业级自动化治理。

---

**7.** 关于 Ceph 存储架构，下列说法正确的是？

- A. Ceph 是分布式存储系统，提供 RBD 块存储、CephFS 文件存储和 RGW 对象存储
- B. Ceph 只能提供块存储
- C. Ceph 依赖单点主节点存储所有数据
- D. Ceph 不支持副本或纠删码

**答案：A**

**解析**
- Ceph 统一分布式存储支持三种接口：RBD（块）、CephFS（文件）、RGW（对象），底层通过 CRUSH 分布数据并使用副本/纠删码保障可靠性。

---

**8.** 关于 Ceph Monitor（MON）的作用，下列说法正确的是？

- A. 维护集群映射（Cluster Map）和成员状态，通过 Paxos/仲裁保持一致性
- B. 只负责存储对象数据
- C. 只负责处理客户端文件读写
- D. MON 只能部署一个且无冗余

**答案：A**

**解析**
- MON 维护 Monitor Map、OSD Map、PG Map、CRUSH Map 等集群状态并做仲裁，通常部署奇数个（如 3 个）保证高可用。

---

**9.** 关于 Ceph OSD，下列说法正确的是？

- A. 每个 OSD 管理一块磁盘，负责数据存储、复制、恢复和心跳上报
- B. OSD 只负责元数据管理
- C. OSD 不参与数据恢复
- D. 一个节点最多只能有一个 OSD

**答案：A**

**解析**
- OSD 对应磁盘及其守护进程，负责对象存储、副本复制、故障恢复和向 MON 报告状态；PG 分布到多个 OSD 实现冗余。

---

**10.** Red Hat Satellite 的主要作用是？

- A. 集中管理 RHEL 主机的订阅、软件仓库、补丁、配置和系统生命周期
- B. 只提供 DNS 服务
- C. 只用于容器镜像构建
- D. 只能管理交换机

**答案：A**

**解析**
- Satellite 提供内容管理（仓库同步/生命周期环境）、订阅管理、主机注册、补丁与配置管理（可集成 Ansible），适合大规模 RHEL 环境治理。

---

**11.** 关于 Linux 性能调优方法，最先应该做什么？

- A. 建立基线并采集指标（CPU、内存、IO、网络），定位瓶颈后再做针对性调整
- B. 直接盲目修改所有内核参数
- C. 关闭所有监控
- D. 只增加内存不做分析

**答案：A**

**解析**
- 性能调优必须基于测量数据，使用 top/vmstat/iostat/sar/perf 等工具定位 CPU、内存、IO 或网络瓶颈，再结合 tuned 等做定向优化。

---

**12.** 关于 tuned，下列说法正确的是？

- A. 通过预定义 profile 动态调整内核参数以适应不同负载类型（如 throughput-performance、virtual-guest）
- B. 只用于修改防火墙规则
- C. 会永久关闭 SELinux
- D. 只能管理磁盘分区

**答案：A**

**解析**
- tuned 根据选定的 profile 调整 CPU 调度、磁盘、网络等内核参数，可手动或根据系统类型自动选择，是 RHEL 性能配置的常用工具。

---

# 第二部分　多项选择题（第 13–20 题）

**13.** OpenShift 集群运维常见管理任务包括哪些？（多选）

- A. 通过 oc 或 Web Console 管理项目和资源
- B. 监控节点/集群健康与容量
- C. 管理用户、组和 RBAC 权限
- D. 升级集群与 Operator/组件生命周期管理

**答案：ABCD**

**解析**
- OpenShift 运维覆盖资源管理、监控容量、身份权限以及集群和 Operator 升级，需使用 oc、Console 和 Cluster Version Operator 等工具。

---

**14.** 关于 OpenShift 应用发布与流量管理，下列说法正确的有？（多选）

- A. 可通过 Route/Ingress 暴露服务并支持 TLS
- B. Deployment 支持滚动更新和回滚
- C. Service 为 Pod 提供稳定访问入口
- D. OpenShift 不支持健康检查和自愈

**答案：ABC**

**解析**
- OpenShift 基于 Kubernetes 提供 Deployment 滚动更新、Service 和 Route/Ingress 流量管理，并支持探针、自愈和监控。

---

**15.** 关于 Ansible 高级应用，下列说法正确的有？（多选）

- A. 可使用 role dependencies 管理角色依赖
- B. 可通过 dynamic inventory 对接云平台/CMDB
- C. 可使用 lookup 插件读取文件、环境变量或密码管理器
- D. Playbook 无法根据外部数据动态决策

**答案：ABC**

**解析**
- Ansible 支持角色依赖、动态清单、lookup 插件和条件判断，能够根据外部数据动态生成配置，实现复杂自动化场景。

---

**16.** 关于 Ceph 高可用与数据保护，下列说法正确的有？（多选）

- A. 副本策略可设置 size 与 min_size 保证写入一致性
- B. 纠删码池节省空间但重建开销较大
- C. CRUSH 规则控制数据在故障域（主机/机架）间的分布
- D. 所有数据只放在一个 OSD 上最安全

**答案：ABC**

**解析**
- Ceph 通过副本/EC、CRUSH 故障域和 min_size 机制保证数据可靠与写入一致性；单 OSD 存储会形成单点并丢失冗余。

---

**17.** 关于 Satellite 内容管理，下列说法正确的有？（多选）

- A. 可同步上游仓库到不同生命周期环境（Library/Dev/Prod）
- B. 支持按主机订阅和内容视图限制可见仓库
- C. 可下发补丁并报告主机合规状态
- D. Satellite 只能离线使用，无法同步上游内容

**答案：ABC**

**解析**
- Satellite 通过内容视图和生命周期环境管理仓库与版本，按主机订阅授权；支持同步上游内容并进行补丁与合规管理。

---

**18.** 关于 Linux 性能分析工具，下列说法正确的有？（多选）

- A. top/vmstat 查看 CPU、内存和进程状态
- B. iostat 查看磁盘 IO，sar 收集历史性能数据
- C. perf 可做 CPU 采样和调用栈分析
- D. 只看负载平均值就能定位所有瓶颈

**答案：ABC**

**解析**
- 不同工具覆盖 CPU、内存、IO 和网络等维度，perf 可深入函数级热点；load average 只反映系统压力概览，无法定位具体瓶颈。

---

**19.** 关于 RHEL 调优与资源管理，下列说法正确的有？（多选）

- A. 可用 tuned 选择合适 profile 并持久化
- B. 可用 systemd slice/resource control 限制服务资源
- C. 调整内核参数应评估影响并在变更窗口验证
- D. 为追求性能可以关闭所有安全机制且不做评估

**答案：ABC**

**解析**
- tuned、systemd cgroups 和 sysctl 调优需按业务评估并逐步验证；关闭 SELinux 等安全机制会引入合规与安全风险，应谨慎评估。

---

**20.** 关于混合云/企业自动化架构，下列说法正确的有？（多选）

- A. 使用统一自动化平台管理配置、补丁和合规
- B. 通过 API/事件驱动实现自动化响应和编排
- C. 记录作业执行日志并做审计
- D. 每个团队各自手工维护脚本且不做共享

**答案：ABC**

**解析**
- 企业自动化需要统一平台、API 驱动和审计可见性；分散手工脚本难以复用、审计和规模化，容易产生配置漂移。
