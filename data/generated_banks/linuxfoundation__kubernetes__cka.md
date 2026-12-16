# CKA（Certified Kubernetes Administrator）模拟卷（20 题）

> 覆盖集群架构、工作负载、网络、存储、调度与排障。共 20 题：12 道单项选择 + 8 道多项选择。

# 第一部分　单项选择题（第 1–12 题）

**1.** 使用 kubeadm 初始化集群后，etcd 默认以什么方式部署？

- A. 作为控制面节点上的 Static Pod 运行，由 kubelet 管理
- B. 作为 Deployment 运行在 kube-system
- C. 以独立二进制由 systemd 管理
- D. 部署在外部宿主机且无法查看

**答案：A**

**解析**
- kubeadm 默认将 etcd、kube-apiserver、kube-controller-manager、kube-scheduler 以 Static Pod 形式部署在控制面节点，由 kubelet 监视并重启。

---

**2.** 某 Pod 处于 Pending 状态，描述信息显示“0/3 nodes are available: insufficient cpu”。最直接的处理是？

- A. 降低 Pod 的 CPU requests 或扩容/释放节点 CPU 资源
- B. 重启 kubelet
- C. 删除 Service
- D. 修改 kubeconfig

**答案：A**

**解析**
- 调度器根据节点可分配资源与 Pod requests 做过滤，CPU 不足会导致无法调度；应调整 requests 或增加节点资源。

---

**3.** 创建了一个 Deployment，期望 Pod 副本数为 3，但 kubectl get pods 显示只有 2 个 Running。最应先执行什么？

- A. kubectl describe deployment 与 kubectl get rs/pods 查看事件和副本状态
- B. 直接删除 Deployment 重建
- C. 重启所有节点
- D. 修改 Service 类型

**答案：A**

**解析**
- 应先查看 Deployment/ReplicaSet 状态与 Events，判断是调度、镜像拉取、资源不足还是探针失败导致副本未就绪。

---

**4.** 关于 Service 的类型，需要将集群内服务暴露到公网且由云厂商分配负载均衡，应选择？

- A. LoadBalancer
- B. ClusterIP
- C. ExternalName
- D. Headless Service

**答案：A**

**解析**
- ClusterIP 仅集群内访问，NodePort 通过节点端口暴露，LoadBalancer 通过云负载均衡对外暴露；ExternalName 做 DNS 别名。

---

**5.** 某应用需要每个节点运行一个日志采集 Pod，并在节点加入集群时自动在新节点启动。应使用什么资源？

- A. DaemonSet
- B. Deployment 且 replicas=1
- C. StatefulSet
- D. CronJob

**答案：A**

**解析**
- DaemonSet 确保每个（符合条件的）节点运行一个 Pod，节点加入会自动调度，节点移除时对应 Pod 被回收，常用于日志/监控代理。

---

**6.** 关于 PersistentVolume 与 PersistentVolumeClaim 的绑定，下列说法正确的是？

- A. PVC 根据容量、访问模式和 StorageClass 等条件匹配 PV 并绑定
- B. PVC 可以绑定任意 PV 而无需匹配条件
- C. PV 是命名空间级资源
- D. 绑定后可以随意跨命名空间共享 PVC

**答案：A**

**解析**
- PV 是集群级资源，PVC 是命名空间级资源；绑定需满足容量、访问模式、StorageClass 等条件，绑定关系一对一。

---

**7.** 某服务需要稳定网络标识和有序部署，多个副本需各自拥有稳定 DNS 名称和独立持久卷。应使用？

- A. StatefulSet
- B. Deployment
- C. DaemonSet
- D. Job

**答案：A**

**解析**
- StatefulSet 为每个副本提供稳定的序号、网络标识（如 pod-0.svc）和独立 PVC，保证有序扩缩与滚动更新，适合有状态应用。

---

**8.** 关于 ConfigMap 与 Secret，下列说法正确的是？

- A. ConfigMap 存放非敏感配置，Secret 用于保存敏感数据但默认只做 base64 编码，需配合加密和 RBAC 保护
- B. Secret 默认会自动使用强加密存储
- C. ConfigMap 只能以文件挂载
- D. Secret 可以被所有用户读取

**答案：A**

**解析**
- Secret 默认仅 base64 编码，必须通过 etcd 加密、RBAC、最小权限和合适的 Secret 类型保护；ConfigMap 可通过环境变量或卷注入。

---

**9.** 需要为 Pod 设置资源上限，防止其占用过多 CPU/内存影响同节点其他 Pod，应配置什么？

- A. resources.requests 和 resources.limits
- B. 只设置 NodePort
- C. 只设置 livenessProbe
- D. 只设置 readinessProbe

**答案：A**

**解析**
- requests 用于调度预留资源，limits 限制容器可使用的 CPU/内存上限；超过内存 limit 可能被 OOMKill。

---

**10.** 排查一个 Pod 启动后立即退出的问题，最有效的命令组合是？

- A. kubectl describe pod 查看事件，kubectl logs pod --previous 查看上一次容器日志
- B. kubectl get svc
- C. kubectl delete node
- D. kubectl rollout history deployment

**答案：A**

**解析**
- CrashLoopBackOff 需看 describe 的 Events（镜像、挂载、探针）以及上个容器日志，必要时 kubectl logs -f 或进入调试容器。

---

**11.** 使用 kubectl 将 Deployment 镜像从 v1 更新到 v2 后，发现异常希望回到 v1。应使用？

- A. kubectl rollout undo deployment/<name>
- B. kubectl delete deployment
- C. kubectl scale deployment --replicas=0
- D. kubectl drain node

**答案：A**

**解析**
- Deployment 默认保留 revisionHistoryLimit 历史版本，kubectl rollout undo 可回滚到上一版本，也可 --to-revision 指定版本。

---

**12.** 关于 kubeadm 加入工作节点，下列说法正确的是？

- A. 在目标节点执行 kubeadm join 并使用控制面 token 和 CA 证书 hash 完成 TLS 引导
- B. 只需复制 kubeconfig 即可加入
- C. 工作节点无需安装容器运行时
- D. join 不需要网络可达 API Server

**答案：A**

**解析**
- kubeadm join 通过 bootstrap token 和 CA hash 验证控制面并完成 TLS 引导，节点需安装 kubelet/容器运行时并能访问 API Server 与镜像仓库。

---

# 第二部分　多项选择题（第 13–20 题）

**13.** Kubernetes 控制面核心组件包括哪些？（多选）

- A. kube-apiserver
- B. etcd
- C. kube-scheduler
- D. kube-controller-manager

**答案：ABCD**

**解析**
- API Server 提供统一 REST 入口，etcd 保存集群状态，Scheduler 负责调度，Controller Manager 运行各类控制器维持期望状态。

---

**14.** 关于 RBAC，下列说法正确的有？（多选）

- A. Role 作用于命名空间，ClusterRole 是集群级
- B. RoleBinding 可绑定同命名空间的 Role/ClusterRole
- C. ClusterRoleBinding 授予集群范围权限
- D. RBAC 默认拒绝，需要显式授予权限

**答案：ABCD**

**解析**
- RBAC 基于 Role/ClusterRole 定义权限，通过 RoleBinding/ClusterRoleBinding 绑定到用户、组或 ServiceAccount；默认无权限，遵循最小权限。

---

**15.** 关于 Pod 探针，下列说法正确的有？（多选）

- A. livenessProbe 失败会杀掉并重启容器
- B. readinessProbe 失败会将 Pod 从 Service Endpoints 中摘除
- C. startupProbe 用于保护启动慢的容器，成功前其他探针不执行
- D. readinessProbe 失败会直接删除 Pod

**答案：ABC**

**解析**
- liveness 处理僵死容器并重启；readiness 控制是否接收流量；startup 保护慢启动。readiness 失败不会删除 Pod，只摘除流量。

---

**16.** 关于 NetworkPolicy，下列说法正确的有？（多选）

- A. 需要 CNI 插件支持才能生效
- B. 默认拒绝入站和出站的 Pod 可通过 policyTypes 和规则精细控制流量
- C. 可通过 namespaceSelector 和 podSelector 选择对象
- D. 默认情况下所有 Pod 之间流量都被拒绝

**答案：ABC**

**解析**
- NetworkPolicy 由 CNI 实现；Kubernetes 默认允许所有 Pod 互访，只有存在选择该 Pod 的策略且规则限制时才生效，策略为白名单语义。

---

**17.** 排查节点 NotReady 的常见检查项包括哪些？（多选）

- A. 节点 kubelet 状态与日志
- B. 节点网络、容器运行时和磁盘压力
- C. 节点条件 Conditions 与 taints
- D. 只检查 Pod 的 Service 类型

**答案：ABC**

**解析**
- NotReady 通常源于 kubelet 异常、容器运行时故障、网络插件问题或资源压力，需查看 describe node 的 Conditions 与系统日志。

---

**18.** 关于 StorageClass 与动态供给，下列说法正确的有？（多选）

- A. StorageClass 定义 provisioner、参数和 reclaimPolicy
- B. PVC 可指定 storageClassName 触发动态创建 PV
- C. 访问模式包括 ReadWriteOnce、ReadOnlyMany、ReadWriteMany 等
- D. 所有存储插件都支持所有访问模式

**答案：ABC**

**解析**
- StorageClass 描述动态存储供给方式和回收策略，PVC 引用后由 provisioner 创建 PV；访问模式支持取决于底层存储插件。

---

**19.** 关于集群证书与 kubeconfig 运维，下列说法正确的有？（多选）

- A. kubeconfig 保存集群、用户和上下文信息
- B. 客户端证书/密钥用于认证，应严格控制文件权限
- C. kubeadm 可执行证书检查与更新
- D. kubeconfig 可以公开共享给所有用户

**答案：ABC**

**解析**
- kubeconfig 与证书属于敏感凭据，应限制权限并纳入轮换；kubeadm certs check-expiration/renew 可检查与更新控制面证书。

---

**20.** 在生产集群中进行节点维护（如更换硬件）时，正确操作包括哪些？（多选）

- A. kubectl drain 驱逐 Pod 并标记不可调度，同时考虑 DaemonSet 和本地存储
- B. 确保 Pod 有合适的副本与 PDB，避免驱逐导致业务中断
- C. 维护完成后 uncordon 恢复调度
- D. 直接关机不做任何驱逐

**答案：ABC**

**解析**
- drain 会 cordon 并驱逐普通 Pod（可用 --ignore-daemonsets），配合 PDB 与多副本可减少中断；直接关机可能造成业务不可用和数据风险。
