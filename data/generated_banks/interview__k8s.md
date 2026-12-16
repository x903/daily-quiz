## Kubernetes 云原生

### Q1 一个 Pod 一直处于 CrashLoopBackOff，你如何排查？

- 考点：Pod / 排障
- 难度：进阶

**参考答案**

先 kubectl describe pod 看 Events（镜像拉取、挂载、探针、调度），再 kubectl logs <pod> --previous 看上一个容器实例的日志。检查启动命令、环境变量、ConfigMap/Secret 挂载、资源 limits 和 liveness/startup 探针；如果容器启动即退出且日志为空，可临时修改 command 为 sleep 进入容器调试。

**关键点**
- describe 看事件、logs --previous 看退出前日志
- 区分启动失败、OOMKilled、探针失败和挂载错误

**追问**
- 如果多个副本都反复重启，如何判断是配置问题还是节点问题？

### Q2 Pod 处于 Pending 状态，你怎么定位原因？

- 考点：调度 / Pending
- 难度：基础

**参考答案**

执行 kubectl describe pod <pod> 查看 Events，常见原因有资源不足（Insufficient cpu/memory）、节点亲和性/污点不匹配、PVC 未绑定、镜像拉取失败或节点 NotReady。根据事件定位调度器过滤原因，调整 requests、容忍度、PVC 或节点资源。

**关键点**
- Pending 通常是调度或存储绑定阶段失败
- 关注 Events 里的调度器过滤信息

**追问**
- 如何快速查看某个节点的可分配资源和污点？

### Q3 Service 访问不通，如何系统排查？

- 考点：Service / Endpoints / DNS
- 难度：进阶

**参考答案**

先确认 Service 的 selector 是否匹配 Pod 标签，查看 Endpoints/EndpointSlice 是否有就绪的 Pod；再检查 Pod 是否 Ready、端口名/ targetPort 是否一致。然后从 Pod 内测试 Service IP/DNS（nslookup、curl），检查 NetworkPolicy、kube-proxy 规则和 CNI 状态。

**关键点**
- selector 不匹配或 Pod 未就绪会导致无 Endpoints
- 区分 DNS 解析、Service 转发和 NetworkPolicy 拦截

**追问**
- 为什么 Pod 是 Running 但 Service 的 Endpoints 为空？

### Q4 Deployment 更新后新版本异常，如何回滚并验证？

- 考点：发布 / 回滚
- 难度：基础

**参考答案**

先查看 kubectl rollout status 和 kubectl describe deployment，确认新版本 Pod 状态；执行 kubectl rollout history deployment/<name> 查看历史版本，再用 kubectl rollout undo deployment/<name> --to-revision=<n> 回滚。回滚后用 rollout status、Pod 状态和业务探活确认恢复，并分析异常版本日志与发布配置。

**关键点**
- rollout history/undo 实现版本回滚
- 回滚后验证 Pod 就绪和业务接口

**追问**
- 如何设置让异常发布自动暂停或回滚？

### Q5 如何限制某个命名空间内 Pod 的 CPU 和内存使用总量？

- 考点：资源管理 / ResourceQuota
- 难度：基础

**参考答案**

在命名空间创建 ResourceQuota，指定 requests.cpu/memory、limits.cpu/memory 以及 pods 等对象数量上限；可配合 LimitRange 设置默认 requests/limits，避免提交未设置资源的 Pod 被配额直接拒绝或无限占用。配置后用 kubectl describe resourcequota 查看使用量。

**关键点**
- ResourceQuota 控制总量，LimitRange 控制单 Pod 默认值和范围
- 配额与 requests/limits 强相关，需要同时配置

**追问**
- 设置 ResourceQuota 后，未声明 limits 的 Pod 为什么会被拒绝创建？

### Q6 如何让 Pod 只有在配置就绪后才接收流量，同时避免启动慢被误杀？

- 考点：探针 / 可用性
- 难度：基础

**参考答案**

使用 readinessProbe 检查应用真实就绪状态，未通过时从 Service Endpoints 摘除；使用 startupProbe 覆盖启动阶段，在它成功前不执行 liveness/readiness，避免 liveness 在启动期间误杀容器；livenessProbe 只用于检测运行中僵死，参数需合理设置超时和失败阈值。

**关键点**
- readiness 控制流量，liveness 控制重启，startup 保护慢启动
- 探针参数需匹配应用启动和响应特性

**追问**
- readiness 和 liveness 都失败时会分别发生什么？同时配置时要注意什么？

### Q7 有状态服务需要稳定网络标识和独立存储，应该如何部署？

- 考点：StatefulSet / PVC
- 难度：进阶

**参考答案**

使用 StatefulSet，每个副本有固定序号和稳定 DNS（<pod>.<svc>），配合 volumeClaimTemplates 为每个副本创建独立 PVC；服务通常配 Headless Service 提供 DNS 直接解析到 Pod。再结合 PDB 和升级策略，确保滚动更新时逐步、可预期地替换副本。

**关键点**
- StatefulSet 提供稳定身份和有序管理
- Headless Service + volumeClaimTemplates 配套使用

**追问**
- StatefulSet 的 Pod 删除后 PVC 会保留吗？如何清理？

### Q8 Pod 无法挂载 PVC，可能的原因有哪些？

- 考点：存储 / PVC / PV
- 难度：进阶

**参考答案**

先看 kubectl describe pvc 和 pod 的事件，常见原因有 StorageClass/provisioner 不存在或不支持、PVC 与 PV 的容量/访问模式/StorageClass 不匹配、等待动态供给失败、节点亲和性或 topology 不匹配、以及权限或 CSI 驱动异常。用 kubectl get pv,pvc、describe 和 provisioner 日志定位。

**关键点**
- Pending PVC 关注 provisioner 和匹配条件错误
- Pod 侧事件会说明挂载失败具体原因

**追问**
- 如何判断 PVC 是等待绑定还是已经绑定但挂载失败？

### Q9 如何安全地驱逐节点上的 Pod 进行维护？

- 考点：节点维护 / drain
- 难度：基础

**参考答案**

使用 kubectl drain <node> --ignore-daemonsets --delete-emptydir-data（按需），先 cordon 禁止调度并在维护后 kubectl uncordon 恢复。确保业务有多副本和合适的 PodDisruptionBudget，避免驱逐导致全部副本不可用；有本地存储的 Pod 需评估数据影响。

**关键点**
- drain 会 cordon 并驱逐可迁移 Pod，DaemonSet 用 --ignore-daemonsets 保留
- PDB 和多副本是避免业务中断的关键

**追问**
- 如果 drain 卡住，如何查看是什么导致驱逐无法完成？

### Q10 Ingress 配置后访问返回 404 或 503，如何排查？

- 考点：Ingress / 路由
- 难度：进阶

**参考答案**

检查 Ingress 的 host/path 是否与实际请求匹配、IngressClass 是否被对应的 Controller 处理，以及后端 Service 名称和端口是否正确。404 通常是路由未命中，503 多为后端无可用 Endpoints 或超时；查看 Ingress Controller 日志、Service Endpoints 和 Pod Ready 状态定位。

**关键点**
- 404 看 host/path/class 匹配，503 看后端健康与 Endpoints
- Ingress Controller 日志能给出具体路由和后端错误

**追问**
- 同一个 Ingress 下部分路径正常、部分 404，可能是什么原因？

### Q11 HPA 为什么没有触发扩容？如何排查？

- 考点：自动扩缩 / HPA
- 难度：进阶

**参考答案**

先 kubectl describe hpa 看当前指标和事件，检查 metrics-server 是否正常、指标是否可用；确认 Deployment 设置了 resources.requests（CPU/内存利用率基于 requests 计算），当前指标是否真的超过目标阈值，以及 HPA 的 min/max、稳定窗口和冷却时间。若使用自定义指标，检查 adapter 和指标管道。

**关键点**
- HPA 依赖 metrics-server 和 Pod requests
- 检查阈值、窗口、冷却和扩缩上限

**追问**
- HPA 扩容后 Pod 一直 Pending，可能是什么问题？

### Q12 如何限制某个命名空间内 Pod 之间的网络访问，只允许必要流量？

- 考点：NetworkPolicy
- 难度：进阶

**参考答案**

创建默认拒绝的 NetworkPolicy（podSelector 为空、policyTypes 包含 Ingress/Egress），再针对具体应用用 podSelector/namespaceSelector 和端口规则放行必要流量。注意 NetworkPolicy 需要 CNI 支持，且策略是白名单叠加；先用测试 Pod 验证连通性，再逐步收紧。

**关键点**
- 默认拒绝 + 按标签/端口白名单放行
- 需要 CNI 实现支持并验证效果

**追问**
- 为什么创建了 NetworkPolicy 但流量仍然没有被限制？

### Q13 集群中某个节点 NotReady，如何处理？

- 考点：节点 / kubelet
- 难度：进阶

**参考答案**

先 kubectl describe node 查看 Conditions 和 Events，登录节点检查 kubelet 服务状态与日志、容器运行时状态、磁盘/内存压力和网络插件 Pod。常见原因是 kubelet 挂掉、容器运行时故障、磁盘压力、证书过期或网络中断；修复后观察节点状态恢复，必要时处理 taint。

**关键点**
- Conditions 和 kubelet 日志是首要线索
- 检查容器运行时、磁盘、内存和 CNI

**追问**
- 节点恢复后，如何确认上面的 Pod 已正常工作？

### Q14 Secret 如何防止被普通用户随意读取，etcd 中如何加密？

- 考点：安全 / Secret
- 难度：进阶

**参考答案**

通过 RBAC 限制只有必要的 ServiceAccount 和运维角色可 get/list Secret，避免过度授权；在 kube-apiserver 配置 EncryptionConfiguration 对 Secret 启用静态加密（推荐 KMS 提供商），并保护 kubeconfig、etcd 快照和节点访问权限。应用侧按需挂载，不用的 ServiceAccount 关闭自动挂载 token。

**关键点**
- RBAC 最小权限 + etcd 静态加密 + 凭据保护
- Secret 默认只是 base64，不是加密

**追问**
- 开启 etcd 加密后，已有 Secret 如何完成重新加密？

### Q15 集群 DNS 解析失败，如何排查 CoreDNS？

- 考点：DNS / CoreDNS
- 难度：进阶

**参考答案**

先看 kube-system 中 CoreDNS Pod 是否 Running、重启次数是否异常，查看 CoreDNS 日志；检查 CoreDNS 的 ConfigMap 配置、Service（kube-dns）Endpoints 是否存在。然后在测试 Pod 内用 nslookup/ dig 指定 CoreDNS ClusterIP 测试，检查 NetworkPolicy、节点本地 DNS 配置和 /etc/resolv.conf 的 search 域。

**关键点**
- 先确认 CoreDNS Pod/Service/Endpoints 健康
- 区分 CoreDNS 本身故障、网络策略和上游 DNS 问题

**追问**
- 为什么 Pod 内能解析 Service 名称却无法解析外网域名？

### Q16 如何查看集群事件和历史问题，并定位资源创建失败原因？

- 考点：Events / 排障
- 难度：基础

**参考答案**

用 kubectl get events --sort-by=.lastTimestamp 或 kubectl describe <resource> 查看事件；对于历史事件可部署事件采集/持久化方案。结合资源 status、conditions 和 controller 日志定位失败原因，必要时用 kubectl get -o yaml 查看完整对象状态字段。

**关键点**
- Events 默认保留时间有限，生产需持久化
- describe 与 -o yaml 的 status/conditions 互补

**追问**
- 事件已经过期，如何追溯之前某次发布失败的原因？

### Q17 如何实现滚动更新时业务不中断？

- 考点：发布 / 可用性
- 难度：进阶

**参考答案**

Deployment 使用 RollingUpdate 并合理设置 maxSurge/maxUnavailable，确保至少保留可用副本；Pod 配置 readinessProbe 让流量只进入就绪实例，配置合适的 terminationGracePeriodSeconds 和 preStop 钩子优雅退出；配合 PDB、多副本和跨节点反亲和，避免更新期间容量不足。

**关键点**
- readiness + 优雅终止 + 合理滚动参数
- 多副本、反亲和和 PDB 保障容量

**追问**
- 滚动更新时出现 502，通常和 Pod 终止流程有什么关系？

### Q18 如何备份和恢复 Kubernetes 集群的 etcd 数据？

- 考点：etcd / 备份恢复
- 难度：进阶

**参考答案**

使用 etcdctl snapshot save 对 etcd 数据目录做快照（指定 endpoint 和证书），定期备份并异地保存、验证可恢复。恢复时先停止 apiserver/etcd 等控制面组件，用 etcdctl snapshot restore 恢复到新数据目录，调整 etcd 配置和权限后启动控制面，并检查集群状态。操作前务必在测试环境演练。

**关键点**
- 快照需包含证书与端点配置，且要验证可恢复
- 恢复流程要停控制面、恢复数据目录、再启动验证

**追问**
- 恢复 etcd 快照会影响集群中哪些数据？

### Q19 如何为不同团队隔离集群资源？

- 考点：多租户 / 命名空间 / RBAC
- 难度：进阶

**参考答案**

按团队划分 Namespace，并用 Role/RoleBinding 授予命名空间内最小权限，必要时用 ResourceQuota 和 LimitRange 限制资源，用 NetworkPolicy 隔离网络。跨命名空间共享资源通过受控的 ClusterRole 或平台组件提供；结合 PSA 限制特权 Pod，并审计权限和配额使用。

**关键点**
- Namespace + RBAC + Quota + NetworkPolicy + PSA 组合隔离
- 避免给团队过大的 ClusterRole 权限

**追问**
- 如果两个团队需要共享一个数据库，网络和权限如何设计？

### Q20 如何在 Kubernetes 中优雅地运行批处理任务并避免重复执行？

- 考点：Job / 幂等 / 调度
- 难度：进阶

**参考答案**

一次性任务使用 Job，配置 completions、parallelism、backoffLimit 和 activeDeadlineSeconds；定时任务使用 CronJob 并设置 concurrencyPolicy（Forbid/Replace）避免重叠。任务逻辑要保证幂等，使用唯一业务键或锁防止重复处理；配合失败告警和 DLQ/重试机制，必要时用 Indexed Job 处理分片。

**关键点**
- Job 参数控制重试、并发和超时
- 幂等设计是避免重复副作用的关键

**追问**
- CronJob 某次执行失败后如何补跑？concurrencyPolicy 如何选？
