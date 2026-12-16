# CKAD（Certified Kubernetes Application Developer）模拟卷（20 题）

> 覆盖应用设计、配置、可观测性、服务暴露与多容器模式。共 20 题：12 道单项选择 + 8 道多项选择。

# 第一部分　单项选择题（第 1–12 题）

**1.** 需要为容器注入配置并支持修改后热更新（无需重建 Pod），最合适的做法是？

- A. 将 ConfigMap 以 Volume 挂载到容器，更新 ConfigMap 后文件会自动同步
- B. 通过 env 注入后修改 ConfigMap，环境变量会自动刷新
- C. 写死在镜像中
- D. 每次手工进入容器修改

**答案：A**

**解析**
- Volume 挂载的 ConfigMap/Secret 会在更新后最终同步到容器文件（有延迟）；env 注入的值在容器启动后不会自动更新，需重启 Pod。

---

**2.** 某 Pod 包含两个容器：主应用容器和一个将本地文件同步到对象存储的辅助容器。这属于哪种模式？

- A. Sidecar 模式（辅助容器与主容器共享 Pod 网络和存储卷）
- B. Init Container
- C. DaemonSet
- D. StatefulSet

**答案：A**

**解析**
- Sidecar 与主容器并行运行，可通过共享 Volume 协作；Init Container 在主容器启动前完成初始化后退出。

---

**3.** 关于 Init Container，下列说法正确的是？

- A. 在应用容器启动前按顺序运行，必须成功完成后主容器才会启动
- B. 与主容器并行运行
- C. 失败不会影响 Pod 启动
- D. 可以自动重启主容器

**答案：A**

**解析**
- Init Container 用于预置数据、等待依赖或初始化配置，按顺序串行执行，全部成功后才启动主容器；失败时按重启策略重试。

---

**4.** 某容器启动较慢，需要确保它在启动成功前不被流量访问，并且启动期间不被 liveness 探针误杀。应配置？

- A. startupProbe 保护慢启动，livenessProbe 和 readinessProbe 分别在启动成功后生效
- B. 只配置 livenessProbe 且初始延迟很短
- C. 只配置 readinessProbe 即可防止被杀
- D. 不配置任何探针

**答案：A**

**解析**
- startupProbe 成功前不会执行 liveness/readiness；它给慢启动应用留出时间，避免启动中就被 liveness 判定失败而重启。

---

**5.** 关于 Job 与 CronJob，下列说法正确的是？

- A. Job 运行一次性任务直到成功完成，CronJob 按 Cron 表达式周期创建 Job
- B. CronJob 不能创建 Job
- C. Job 默认会无限期持续运行
- D. CronJob 不支持并发策略

**答案：A**

**解析**
- Job 适合批处理任务，可配置 completions/parallelism 和重试；CronJob 按计划创建 Job，支持 concurrencyPolicy、startingDeadline 等。

---

**6.** 应用需要将请求头中的路径重写到不同后端路径，并终止 TLS，最合适的资源是？

- A. Ingress（配合 Ingress Controller）
- B. ClusterIP Service
- C. NetworkPolicy
- D. ConfigMap

**答案：A**

**解析**
- Ingress 提供七层 HTTP/HTTPS 路由、主机/路径匹配、TLS 终止和后端 Service 转发，需要部署 Ingress Controller。

---

**7.** 关于 Service 的 SessionAffinity，下列说法正确的是？

- A. 设置 ClientIP 可将同一客户端 IP 的请求固定转发到同一后端 Pod
- B. 默认开启且默认值为 ClientIP
- C. Service 不支持会话亲和
- D. SessionAffinity 用于跨命名空间通信

**答案：A**

**解析**
- Service 默认无亲和，可设置 sessionAffinity: ClientIP 基于客户端 IP 保持会话，也可通过 timeoutSeconds 调整超时。

---

**8.** 关于容器的 Command/Args 与镜像 ENTRYPOINT/CMD 的覆盖关系，下列说法正确的是？

- A. command 覆盖 ENTRYPOINT，args 覆盖 CMD
- B. args 覆盖 ENTRYPOINT
- C. command 只能追加不能覆盖
- D. 镜像的 ENTRYPOINT 无法被覆盖

**答案：A**

**解析**
- Kubernetes 中 command 对应 override ENTRYPOINT，args 对应 CMD；若只指定 args 则继续使用镜像 ENTRYPOINT，若只指定 command 则使用镜像 CMD 规则需注意组合。

---

**9.** 某 Pod 需要读取 Secret 中的用户名密码作为环境变量，下列做法正确的是？

- A. 在容器 env 中使用 valueFrom.secretKeyRef 引用 Secret 的键
- B. 将 Secret 明文写入 YAML
- C. 只能通过 hostPath 挂载
- D. Secret 不能被容器读取

**答案：A**

**解析**
- Secret 可通过 env（valueFrom.secretKeyRef）或 Volume 挂载注入；env 值不会自动刷新，敏感数据应配合 RBAC 和加密保护。

---

**10.** 关于自定义资源（CRD）与 Operator，下列说法正确的是？

- A. CRD 扩展 API 资源类型，Operator 通过控制器协调实现 CR 的自动化运维逻辑
- B. CRD 是一种存储卷
- C. Operator 必须修改 Kubernetes 源码
- D. CRD 不能与控制器配合

**答案：A**

**解析**
- CRD 定义新的 API 对象类型，Operator 是结合 CRD 和控制器逻辑的程序，将运维知识编码为自动化的 reconcile 流程。

---

**11.** 某 Pod 需要保持有序部署、每次只更新一个副本，并且不能同时运行新老版本，应使用什么？

- A. StatefulSet 的 RollingUpdate 策略配合 partition，或设置 UpdateStrategy 控制更新
- B. Deployment 的 Recreate
- C. DaemonSet
- D. Job

**答案：A**

**解析**
- StatefulSet 支持 OrderedReady 管理策略和 partition 灰度更新；Deployment 也支持 Recreate/RollingUpdate，但无稳定身份和顺序保证。

---

**12.** 排查容器应用无法访问 Service 的问题，最应首先检查什么？

- A. Service 的 selector 是否匹配 Pod 标签、Endpoints/EndpointSlice 是否非空、Pod 是否 Ready
- B. 只检查节点 CPU
- C. 删除 Deployment
- D. 只检查镜像大小

**答案：A**

**解析**
- Service 通过 selector 选择 Pod，Endpoints 只为 Ready 的 Pod 生成；selector 不匹配或 Pod 未就绪是常见根因，再检查 DNS/NetworkPolicy/端口。

---

# 第二部分　多项选择题（第 13–20 题）

**13.** 常见多容器 Pod 设计模式包括哪些？（多选）

- A. Sidecar：辅助主容器工作
- B. Init Container：启动前初始化
- C. Ambassador/Adapter：代理或转换主容器网络/接口
- D. 把不相关服务全部塞进一个 Pod 以节省资源

**答案：ABC**

**解析**
- Sidecar、Init、Ambassador、Adapter 是常见模式，让容器共享网络/存储协作；不相关服务应拆分到不同 Pod 以便独立扩缩和发布。

---

**14.** 关于 ConfigMap 与 Secret 的使用，下列说法正确的有？（多选）

- A. 可通过环境变量或 Volume 注入
- B. 更新 ConfigMap 后，Volume 挂载文件最终会同步更新
- C. Secret 应用 RBAC 限制访问，并可开启 etcd 加密
- D. 环境变量注入的值在 ConfigMap 更新后会立即自动更新

**答案：ABC**

**解析**
- ConfigMap/Secret 支持 env 和 Volume 两种注入方式；Volume 会同步更新，env 不会自动刷新；Secret 需 RBAC 和加密保护。

---

**15.** 关于应用可观测性，下列说法正确的有？（多选）

- A. 使用 liveness/readiness/startup 探针反馈应用健康状态
- B. 输出结构化日志到 stdout/stderr，由集群日志系统采集
- C. 通过 Metrics 接口/工具采集应用指标
- D. 把日志只写在容器本地磁盘且不轮转

**答案：ABC**

**解析**
- 探针、结构化日志和指标是应用可观测性的基础；本地日志随容器删除丢失且可能撑满磁盘，应输出到标准流由集群采集。

---

**16.** 关于 Kubernetes Service 与 DNS，下列说法正确的有？（多选）

- A. ClusterIP Service 在集群内有稳定虚拟 IP 和 DNS 名称
- B. Headless Service（clusterIP: None）返回后端 Pod IP，便于客户端直接发现
- C. Pod 可通过 Service 名称解析，依赖集群 DNS（CoreDNS）
- D. NodePort Service 只能集群内访问

**答案：ABC**

**解析**
- ClusterIP 提供稳定虚拟 IP/DNS；Headless 不分配虚拟 IP 直接返回 Pod 地址；NodePort 在每个节点开放端口，可从集群外访问。

---

**17.** 关于资源配额与限制，下列说法正确的有？（多选）

- A. LimitRange 为命名空间内 Pod 设置默认 requests/limits
- B. ResourceQuota 限制命名空间资源总量和对象数量
- C. requests 影响调度，limits 限制运行时上限
- D. 设置 limits 后容器可以无限使用内存

**答案：ABC**

**解析**
- LimitRange 提供默认值与范围约束，ResourceQuota 控制命名空间配额总和；requests 用于调度，limits 是运行时上限，超内存会被 OOMKill。

---

**18.** 关于 Deployment 更新与回滚，下列说法正确的有？（多选）

- A. spec.strategy 支持 RollingUpdate 和 Recreate
- B. RollingUpdate 可通过 maxSurge/maxUnavailable 控制批次
- C. kubectl rollout undo 可回滚到历史版本
- D. 修改 Deployment 镜像后必须先删除所有 Pod 才会更新

**答案：ABC**

**解析**
- Deployment 默认 RollingUpdate，通过 maxSurge/maxUnavailable 控制更新节奏；修改模板会触发新 ReplicaSet，支持 rollout undo 回滚。

---

**19.** 关于 CKAD 考试/实践中常用的 kubectl 操作，下列说法正确的有？（多选）

- A. kubectl run 临时 Pod 调试，kubectl exec -it 进入容器
- B. kubectl logs -c 指定容器、--previous 查看上一次日志
- C. kubectl set image deployment/... 更新镜像
- D. kubectl get pods 可以查看 Pod 内所有容器的完整日志

**答案：ABC**

**解析**
- kubectl 提供运行、执行、日志、更新镜像等常用命令；多容器 Pod 日志需用 -c 指定容器，--previous 查看上一次实例日志。

---

**20.** 关于应用配置与安全实践，下列说法正确的有？（多选）

- A. 镜像使用固定 tag/digest 保证部署可追溯
- B. 使用 securityContext 设置非 root 和只读文件系统
- C. 通过探针和 PDB 保障滚动更新期间的可用性
- D. 将所有敏感配置以明文写入 Deployment 的 env

**答案：ABC**

**解析**
- 固定镜像版本、最小权限安全上下文和可用性保障是生产最佳实践；明文敏感配置应放入 Secret 并通过安全方式注入。
