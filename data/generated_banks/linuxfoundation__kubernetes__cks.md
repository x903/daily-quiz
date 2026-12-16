# CKS（Certified Kubernetes Security Specialist）模拟卷（20 题）

> 覆盖集群安全加固、RBAC、网络策略、运行时与供应链安全。共 20 题：12 道单项选择 + 8 道多项选择。

# 第一部分　单项选择题（第 1–12 题）

**1.** 为 Pod 设置安全上下文，禁止容器以 root 运行并挂载只读根文件系统，应在哪里配置？

- A. Pod/Container 的 securityContext（如 runAsNonRoot、readOnlyRootFilesystem）
- B. Service 的 spec
- C. ConfigMap 的 metadata
- D. Ingress 的 rules

**答案：A**

**解析**
- securityContext 可设置 runAsNonRoot、runAsUser、readOnlyRootFilesystem、allowPrivilegeEscalation、capabilities 等，限制容器权限。

---

**2.** 需要限制某个命名空间内的 Pod 只能访问指定后端，并拒绝其他出站流量，应使用？

- A. NetworkPolicy（默认拒绝 + 按标签放行必要流量）
- B. Service 的 type=ClusterIP
- C. Ingress 的 TLS 配置
- D. PodDisruptionBudget

**答案：A**

**解析**
- NetworkPolicy 通过 podSelector 和 ingress/egress 规则实现白名单式流量控制；需要 CNI 支持，可用于隔离和限制横向移动。

---

**3.** 关于 ServiceAccount 与权限，下列说法正确的是？

- A. Pod 默认使用命名空间的 default ServiceAccount，应避免为 default 授予过大权限并禁用自动挂载
- B. Pod 默认拥有 cluster-admin 权限
- C. ServiceAccount 只能在 kube-system 创建
- D. ServiceAccount token 无需任何保护

**答案：A**

**解析**
- Pod 默认挂载 default SA 的 token，若权限过大或被窃取风险高；应创建专用 SA、最小权限并设置 automountServiceAccountToken false（不需要时）。

---

**4.** 关于 Pod Security Admission（PSA），下列说法正确的是？

- A. 通过命名空间标签设置 privileged/baseline/restricted 模式，限制 Pod 的安全配置
- B. PSA 只能审计不能拒绝
- C. PSA 会自动加密 Secret
- D. PSA 用于网络隔离

**答案：A**

**解析**
- PSA 支持 enforce/audit/warn 三种模式，结合命名空间标签对 Pod 安全上下文进行校验，restricted 最严格。

---

**5.** 某 Secret 需要防止 etcd 数据泄露后被直接读取，最合适的措施是？

- A. 开启 etcd 静态加密（EncryptionConfiguration）并使用 KMS 等密钥管理
- B. 只把 Secret 改名
- C. 关闭 RBAC
- D. 把 Secret 写入 ConfigMap

**答案：A**

**解析**
- 默认 Secret 仅 base64 编码，etcd 静态加密可保护落盘数据；KMS 提供商还能将根密钥与集群分离，便于轮换。

---

**6.** 关于审计日志（Audit Logging），下列说法正确的是？

- A. 通过 API Server 审计策略配置记录谁在什么时间对哪些资源做了什么操作
- B. 审计日志只能记录登录失败
- C. 审计日志无法区分用户
- D. 开启审计不需要策略文件

**答案：A**

**解析**
- Kubernetes Audit 根据审计策略记录请求的用户、动作、资源、结果和请求体等，用于安全审计与事件调查，需配置审计策略和日志后端。

---

**7.** 关于镜像供应链安全，下列说法正确的是？

- A. 只使用可信镜像仓库、固定镜像摘要（digest）并执行签名验证和漏洞扫描
- B. 使用 latest 标签最安全
- C. 不需要扫描镜像漏洞
- D. 可随意使用公网未经验证的镜像

**答案：A**

**解析**
- 固定 digest 保证不可变性，签名验证确保来源可信，漏洞扫描发现已知问题；latest 标签可被覆盖，不可追溯。

---

**8.** 某 Pod 被配置为 hostNetwork: true 且挂载 hostPath，安全风险主要是什么？

- A. 可访问宿主机网络/文件系统，可能逃逸到节点并横向影响其他工作负载
- B. 只影响 Pod 重启速度
- C. 没有任何风险
- D. 会自动加密数据

**答案：A**

**解析**
- hostNetwork、hostPID、privileged 和 hostPath 等配置会扩大 Pod 对宿主机的访问能力，增加逃逸与横向移动风险，应通过准入策略限制。

---

**9.** 关于 kubelet 安全加固，下列说法正确的是？

- A. 禁用匿名认证、限制只读端口、启用鉴权授权并保护 kubelet 配置与证书
- B. 默认允许匿名访问最安全
- C. kubelet 不需要任何认证
- D. 开放 kubelet 端口给公网以便调试

**答案：A**

**解析**
- kubelet 暴露的 API 和端口若不安全配置可被用于创建恶意 Pod；应关闭匿名认证、启用 Webhook 鉴权和授权，限制网络访问。

---

**10.** 关于准入控制器（Admission Controller），下列说法正确的是？

- A. 在请求持久化前对对象进行校验或修改，可用于实施安全策略（如禁用特权容器）
- B. 准入控制器只处理网络流量
- C. 准入控制器在 Pod 运行后生效
- D. 准入控制器不能拒绝请求

**答案：A**

**解析**
- Admission Controller 在内置验证后介入，可修改或拒绝 API 请求；ValidatingAdmissionPolicy/OPA Gatekeeper 等可实施自定义安全策略。

---

**11.** 需要检测容器运行时异常行为（如反弹 shell、提权、写入敏感目录），应部署什么？

- A. 运行时安全工具（如 Falco）基于系统调用和规则告警/阻断
- B. 只依靠镜像扫描
- C. 只依靠 NetworkPolicy
- D. 只在 CI 阶段检查

**答案：A**

**解析**
- 镜像扫描只发现构建期漏洞，运行时安全工具监控系统调用和容器行为，可检测异常进程、文件修改和网络连接。

---

**12.** 关于 etcd 备份与恢复的安全，下列说法正确的是？

- A. 备份文件包含集群敏感数据，应加密存储、限制访问并定期验证恢复流程
- B. 备份文件可以公开存放
- C. etcd 备份不需要权限控制
- D. 恢复 etcd 不影响集群状态

**答案：A**

**解析**
- etcd 快照包含所有 Secret 和配置，属于高敏感数据；需加密、访问审计并定期演练恢复，确保灾难时可恢复。

---

# 第二部分　多项选择题（第 13–20 题）

**13.** 集群安全加固的常见措施包括哪些？（多选）

- A. 最小权限 RBAC 与定期权限审计
- B. 启用 etcd 静态加密与 Secret 管理
- C. 使用 PSA/准入策略限制特权容器
- D. 给所有用户绑定 cluster-admin

**答案：ABC**

**解析**
- 最小权限、加密和准入控制是集群加固核心；全员 cluster-admin 会绕过隔离和审计，风险极高。

---

**14.** 关于 NetworkPolicy 的安全实践，下列说法正确的有？（多选）

- A. 默认拒绝入站和出站，只按业务需要放行
- B. 按命名空间和标签划分隔离边界
- C. 对数据库等敏感服务限制来源 Pod
- D. 默认允许所有流量不做限制

**答案：ABC**

**解析**
- 零信任思路下应默认拒绝并按需放行，通过标签和命名空间隔离业务；默认全放行会增加横向攻击面。

---

**15.** 关于容器运行时安全，下列说法正确的有？（多选）

- A. 禁用 privileged 容器和危险 capabilities
- B. 使用只读根文件系统并限制 hostPath 挂载
- C. 运行非 root 用户并设置 seccomp/AppArmor 配置
- D. 允许所有容器挂载宿主机根目录

**答案：ABC**

**解析**
- 非 root、只读文件系统、能力裁剪、seccomp/AppArmor 和限制 hostPath 可降低容器逃逸风险；挂载宿主机根目录极其危险。

---

**16.** 关于 Kubernetes 供应链安全，下列说法正确的有？（多选）

- A. 使用可信仓库并对镜像签名验证
- B. 固定镜像 digest 防止被篡改
- C. CI 阶段进行依赖和镜像漏洞扫描
- D. 使用 latest 标签并允许任何人推送镜像

**答案：ABC**

**解析**
- 供应链安全应覆盖可信来源、完整性校验、扫描和最小化构建；latest 与开放推送会导致不可控和供应链攻击风险。

---

**17.** 关于审计与监控，下列说法正确的有？（多选）

- A. 配置 API Server 审计策略并集中保护审计日志
- B. 监控 kubelet/API Server 异常请求和认证失败
- C. 使用运行时检测工具发现异常进程和文件变化
- D. 关闭审计日志以节省磁盘

**答案：ABC**

**解析**
- 审计日志、控制面监控和运行时检测共同构成安全可观测性；关闭审计会失去事件调查和合规依据。

---

**18.** 排查 Pod 权限过大或异常访问 API 的方法包括哪些？（多选）

- A. 使用 kubectl auth can-i --as 检查权限
- B. 检查 RoleBinding/ClusterRoleBinding 和 ServiceAccount 绑定
- C. 查看审计日志确认实际 API 调用
- D. 只重启 Pod 不检查权限

**答案：ABC**

**解析**
- auth can-i 模拟权限检查，RBAC 对象确认授权关系，审计日志还原调用记录，三者结合可定位过度授权或异常访问。

---

**19.** 关于集群凭据与证书管理，下列说法正确的有？（多选）

- A. 定期检查和轮换控制面证书与 kubeconfig
- B. 限制 kubeconfig 文件权限和分发范围
- C. 使用短期 token 和自动轮换机制
- D. 所有员工共享同一份管理员 kubeconfig

**答案：ABC**

**解析**
- 证书/token 轮换、文件权限控制和最小分发能降低凭据泄露风险；共享管理员 kubeconfig 无法审计且扩大影响面。

---

**20.** 关于安全事件响应，下列说法正确的有？（多选）

- A. 隔离受感染 Pod/节点，保留审计日志和容器镜像用于取证
- B. 检查是否存在恶意的 RBAC、ServiceAccount 或 DaemonSet
- C. 修复漏洞并轮换可能泄露的密钥
- D. 发现异常后直接删除所有日志和命名空间

**答案：ABC**

**解析**
- 事件响应需隔离遏制、取证分析、排查持久化后门并修复轮换凭据；删除日志会破坏取证和根因分析。
