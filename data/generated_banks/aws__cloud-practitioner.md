# AWS Certified Cloud Practitioner（CLF-C02）模拟卷（20 题）

> 覆盖 AWS 云概念、核心服务、安全与计费。共 20 题：12 道单项选择 + 8 道多项选择。

# 第一部分　单项选择题（第 1–12 题）

**1.** 在 AWS 责任共担模型中，客户负责以下哪项？

- A. 配置安全组、管理 IAM 权限和加密自有数据
- B. 维护物理机房供电和制冷
- C. 管理底层虚拟化平台安全
- D. 维护全球骨干网络

**答案：A**

**解析**
- AWS 负责云的安全（基础设施、虚拟化层等），客户负责云中的安全（IAM、数据、网络配置、操作系统等）。

---

**2.** AWS 的区域（Region）与可用区（Availability Zone）的关系是？

- A. 一个区域包含多个相互隔离的可用区，可用区之间通过低时延网络互联
- B. 一个可用区包含多个区域
- C. 区域和可用区是同一个概念
- D. 可用区必须跨洲部署

**答案：A**

**解析**
- Region 是地理区域，AZ 是区域内的一个或多个独立数据中心；多 AZ 部署可实现高可用和容灾。

---

**3.** 以下哪项云服务提供可扩展的对象存储？

- A. Amazon S3
- B. Amazon EC2
- C. Amazon VPC
- D. AWS IAM

**答案：A**

**解析**
- S3 是对象存储服务，适合存放图片、日志、备份等非结构化数据；EC2 是计算，VPC 是网络，IAM 是身份权限。

---

**4.** 为了避免单台服务器故障导致业务中断，最直接的高可用设计是？

- A. 在多个可用区部署多台 EC2 实例，前端使用 Elastic Load Balancing 分发流量
- B. 只部署一台大规格实例
- C. 关闭 CloudWatch 监控
- D. 把所有数据放在实例本地盘

**答案：A**

**解析**
- 多 AZ 多实例配合负载均衡和健康检查，能在单实例或单 AZ 故障时保持服务可用。

---

**5.** Amazon EC2 安全组的作用是？

- A. 作为实例级别的虚拟防火墙，控制入站和出站流量
- B. 对 S3 对象做生命周期转换
- C. 为 RDS 自动创建备份
- D. 管理 IAM 用户

**答案：A**

**解析**
- 安全组是 Stateful 的实例级虚拟防火墙，仅配置允许规则，控制实例的进出流量。

---

**6.** 某应用流量波动很大，希望按请求自动伸缩且无需管理服务器，最合适的服务是？

- A. AWS Lambda
- B. Amazon EC2 预留实例
- C. Amazon Route 53
- D. AWS Artifact

**答案：A**

**解析**
- Lambda 是事件驱动的无服务器计算服务，按调用自动扩展并按用量计费，无需预置或管理服务器。

---

**7.** 关于 Amazon RDS 多可用区部署，下列说法正确的是？

- A. RDS 会自动维护一个同步备用实例，主实例故障时自动故障转移
- B. 多可用区只用于读扩展
- C. 需要手动切换，不能自动故障转移
- D. 多可用区不保证数据复制

**答案：A**

**解析**
- RDS Multi-AZ 通过同步复制到备用实例实现高可用和自动故障转移；读扩展通常使用只读副本（Read Replica）。

---

**8.** 用户需要为一个 S3 桶中的数据启用自动归档到更低成本存储层，最合适的工具是？

- A. S3 Lifecycle 生命周期策略
- B. EC2 Auto Scaling
- C. AWS CloudTrail
- D. Amazon CloudFront

**答案：A**

**解析**
- S3 Lifecycle 可按时间或访问模式自动把对象转换到 S3 Standard-IA、Glacier 等存储类，或过期删除。

---

**9.** 在 AWS 中，用于记录账户 API 操作和审计事件的サービス是？

- A. AWS CloudTrail
- B. Amazon CloudWatch
- C. AWS Config
- D. Amazon Inspector

**答案：A**

**解析**
- CloudTrail 记录控制面 API 调用及事件，用于审计和合规；CloudWatch 侧重监控指标与日志，Config 跟踪资源配置合规。

---

**10.** 关于 AWS 计费，下列说法正确的是？

- A. 不同服务计费方式不同，如 EC2 按实例运行时间/规格计费，S3 按存储量和请求计费
- B. 所有服务都免费
- C. 出站数据传输永远免费
- D. 只需为区域数量付费

**答案：A**

**解析**
- AWS 多数服务按使用量计费，如计算、存储、请求和流量；部分入站流量免费，出站流量通常计费。

---

**11.** 以下哪项可以帮助企业估算在 AWS 上的月度成本？

- A. AWS Pricing Calculator
- B. AWS IAM Access Analyzer
- C. Amazon SNS
- D. AWS Well-Architected Tool

**答案：A**

**解析**
- Pricing Calculator 用于按服务规格和用量估算成本；AWS Cost Explorer 和 Budgets 用于分析实际支出与设置预算告警。

---

**12.** 某团队希望使用托管服务减少数据库运维工作，同时应用无需改动应用代码使用 MySQL 协议。最合适的是？

- A. Amazon RDS for MySQL
- B. 在 EC2 上自建 MySQL
- C. Amazon S3
- D. AWS Lambda

**答案：A**

**解析**
- RDS for MySQL 提供托管备份、补丁、高可用与故障转移，应用继续使用 MySQL 连接方式，可降低运维负担。

---

# 第二部分　多项选择题（第 13–20 题）

**13.** AWS Well-Architected Framework 包含哪些支柱？（多选）

- A. 运营卓越
- B. 安全
- C. 可靠性、性能效率
- D. 成本优化与可持续发展

**答案：ABCD**

**解析**
- Well-Architected 六大支柱为运营卓越、安全、可靠性、性能效率、成本优化和可持续发展。

---

**14.** IAM 中保障安全的最佳实践包括哪些？（多选）

- A. 为 root 账号启用 MFA 且日常不使用 root
- B. 遵循最小权限原则配置策略
- C. 使用角色和临时凭证，避免长期 Access Key
- D. 为所有员工共享 root 账号密码

**答案：ABC**

**解析**
- 保护 root、最小权限、MFA 和使用角色/临时凭证是 IAM 的核心安全实践；共享 root 凭据风险极高。

---

**15.** 关于 Amazon VPC，下列说法正确的有？（多选）

- A. VPC 是逻辑隔离的虚拟网络，可自定义 CIDR 网段
- B. 子网部署在可用区内，可分为公有子网和私有子网
- C. 安全组控制实例级别流量，网络 ACL 作用于子网级别
- D. VPC 中不能配置路由表

**答案：ABC**

**解析**
- VPC 提供逻辑隔离网络，子网与可用区绑定，路由表控制子网流量路径；安全组是有状态实例级防火墙，NACL 是无状态子网级控制。

---

**16.** AWS 全球基础设施与高可用设计相关能力包括哪些？（多选）

- A. Route 53 提供全球 DNS 与健康检查、故障转移路由
- B. CloudFront 通过边缘节点加速内容分发
- C. 多区域部署可提升灾难恢复能力
- D. 所有服务只能部署在单一数据中心

**答案：ABC**

**解析**
- Route 53、CloudFront 和多区域架构共同提供全球访问、加速与容灾能力；AWS 服务分布在全球多个区域和可用区。

---

**17.** 关于 AWS 安全与合规服务，下列说法正确的有？（多选）

- A. AWS Shield 提供 DDoS 防护
- B. AWS WAF 基于规则过滤 Web 应用流量
- C. Amazon GuardDuty 提供威胁检测
- D. Amazon Macie 用于发现和保护敏感数据（如 S3 中的 PII）

**答案：ABCD**

**解析**
- Shield 防 DDoS、WAF 做 Web 应用层防护、GuardDuty 做威胁检测、Macie 发现敏感数据，都是常见安全服务。

---

**18.** 降低 AWS 成本的常见方式包括哪些？（多选）

- A. 稳定工作负载使用 Savings Plans 或预留实例
- B. 可中断任务使用 Spot 实例
- C. 使用 Cost Explorer 和 Budgets 监控与告警
- D. 对所有空闲资源不做任何清理

**答案：ABC**

**解析**
- 计费模式优化、利用 Spot、成本可视化和清理闲置资源都是常见降本手段；闲置资源持续计费会推高成本。

---

**19.** 关于 Amazon CloudWatch，下列说法正确的有？（多选）

- A. 收集和监控指标
- B. 收集日志并设置日志指标过滤
- C. 可配置告警并触发自动伸缩或通知
- D. 用于记录 API 审计事件的唯一服务

**答案：ABC**

**解析**
- CloudWatch 负责指标、日志、告警与事件；API 审计主要由 CloudTrail 负责。

---

**20.** 迁移上云时，AWS 提供的常见支持包括哪些？（多选）

- A. AWS Database Migration Service 用于数据库迁移
- B. AWS Snow 系列设备用于离线批量数据传输
- C. AWS Application Migration Service 用于服务器迁移
- D. AWS Support 计划提供不同等级的技术支持

**答案：ABCD**

**解析**
- DMS、Snow、Application Migration Service 分别覆盖数据库、离线数据和服务器迁移场景，Support 计划提供技术支持 SLA。
