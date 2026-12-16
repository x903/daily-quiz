# 红帽 RHCSA 模拟卷（20 题）

> 覆盖 RHEL 系统管理、存储、systemd、网络、SELinux 与容器基础。共 20 题：12 道单项选择 + 8 道多项选择。

# 第一部分　单项选择题（第 1–12 题）

**1.** 某用户需要将文件所有者改为 alice、所属组改为 dev，同时自己也要能读写该文件。文件权限 640（rw-r-----），当前用户属于 dev 组。下列命令正确的是？

- A. chown alice:dev file，并确认当前用户属于 dev 组即可按组权限读写
- B. chmod 777 file 再 chown root:root file
- C. chmod 640 file 但文件属主仍是 root，当前用户无法读取
- D. chgrp 无法改变文件所属组

**答案：A**

**解析**
- 权限位 rw-r----- 表示属主可读写、属组可读；当前用户属于 dev 组时具有读权限，但写权限需要属主或组写权限（660），题干“自己能读写”需注意权限；若需写应调整为 660。标准操作使用 chown/chgrp/chmod。

---

**2.** 需要创建一个新用户 bob，家目录为 /home/bob，登录 shell 为 /bin/bash，并将其加入 wheel 组（可执行 sudo）。下列命令组合正确的是？

- A. useradd -m -s /bin/bash bob && usermod -aG wheel bob
- B. useradd bob 自动获得 sudo 权限
- C. passwd -a wheel bob
- D. groupadd bob 即可获得 sudo 权限

**答案：A**

**解析**
- useradd -m 创建家目录，-s 指定 shell；usermod -aG 把用户追加到附加组，wheel 组在 RHEL 中默认具有 sudo 权限。

---

**3.** 关于 systemd，某服务需要开机自动启动，并立即启动该服务，应执行？

- A. systemctl enable --now <service>
- B. systemctl start <service> 即可开机自启
- C. systemctl reload <service> 即开自启
- D. service <name> enable

**答案：A**

**解析**
- enable 设置开机自启（创建符号链接），--now 同时立即启动；仅 start 只启动当前会话，重启后不会自动启动。

---

**4.** 需要查看某服务的日志并持续跟踪新输出，应使用？

- A. journalctl -u <service> -f
- B. systemctl status <service>
- C. cat /var/log/messages 仅查看旧日志
- D. journalctl --vacuum-time 仅清理日志

**答案：A**

**解析**
- journalctl -u 过滤指定 unit，-f 跟踪（follow）最新日志；systemctl status 只显示状态摘要和最近少量日志。

---

**5.** 创建了新的分区 /dev/sdb1，需要格式化为 XFS 并持久挂载到 /data。正确步骤是？

- A. mkfs.xfs /dev/sdb1；创建挂载点；在 /etc/fstab 中用 UUID 或设备路径配置挂载并 mount -a 验证
- B. mount /dev/sdb1 /data 即可持久化
- C. mount 命令重启后仍生效
- D. 无需格式化直接挂载

**答案：A**

**解析**
- 格式化后挂载，写入 /etc/fstab（推荐 UUID）并用 mount -a 校验语法，否则重启会丢失挂载甚至启动失败。

---

**6.** 关于 LVM，下列命令顺序正确的是？

- A. pvcreate → vgcreate → lvcreate → mkfs → mount
- B. vgcreate → pvcreate → lvcreate
- C. lvcreate → vgcreate → pvcreate
- D. mkfs → pvcreate → lvcreate

**答案：A**

**解析**
- LVM 先创建物理卷 PV，再组合为卷组 VG，然后在 VG 上创建逻辑卷 LV，格式化后挂载；可在 VG 中扩展 LV。

---

**7.** 需要把现有逻辑卷 /dev/vg0/lv_data 扩容 2G 并扩展其 XFS 文件系统。下列步骤正确的是？

- A. lvextend -L +2G /dev/vg0/lv_data && xfs_growfs /data
- B. resize2fs /dev/vg0/lv_data
- C. mkfs.xfs /dev/vg0/lv_data 重建文件系统
- D. pvcreate -L +2G /dev/vg0/lv_data

**答案：A**

**解析**
- 先从 VG 中扩展 LV，再扩展文件系统；XFS 用 xfs_growfs 在线扩容（EXT4 用 resize2fs），重新 mkfs 会丢失数据。

---

**8.** RHEL 8/9 中配置静态 IP、网关和 DNS，推荐使用什么工具？

- A. nmcli 或 NetworkManager 配置文件/ nmtui
- B. ifconfig 与 /etc/hosts
- C. route 命令并写入 rc.local
- D. 直接编辑 /etc/resolv.conf 即可持久配置全部网络

**答案：A**

**解析**
- RHEL 使用 NetworkManager 管理网络，nmcli/nmtui 或 /etc/NetworkManager/system-connections 配置连接并持久保存；/etc/resolv.conf 可能被 NetworkManager 覆盖。

---

**9.** 关于 SELinux 模式，下列说法正确的是？

- A. Enforcing 强制执行策略并拒绝违规访问，Permissive 只记录警告不拒绝，Disabled 关闭
- B. Permissive 会拒绝所有访问
- C. Enforcing 只记录不拒绝
- D. getenforce 用于修改模式

**答案：A**

**解析**
- Enforcing 强制生效，Permissive 记录 AVC 但不阻断便于排障，Disabled 关闭；getenforce 查看状态，setenforce 临时切换（重启后恢复需改配置）。

---

**10.** 部署 Web 服务时，把网站目录改到 /srv/www，访问仍被拒绝，SELinux 日志显示 AVC denied。最合适的处理是？

- A. 配置正确的文件安全上下文（semanage fcontext + restorecon）或通过布尔值/策略放行
- B. 关闭 SELinux 是唯一办法
- C. chmod 777 目录即可
- D. 重启系统自动修复

**答案：A**

**解析**
- SELinux 基于类型上下文控制访问，移动目录后上下文可能仍为 user_home_t；应使用 semanage fcontext 定义并 restorecon 应用，而不是关闭 SELinux。

---

**11.** 需要配置 firewalld 允许 http 服务通过并立即生效，同时永久生效。应执行？

- A. firewall-cmd --permanent --add-service=http && firewall-cmd --reload
- B. firewall-cmd --add-service=http 永久生效
- C. iptables -F 并保存
- D. systemctl stop firewalld

**答案：A**

**解析**
- firewalld 的 --permanent 写入永久配置但需 --reload 生效；不加 --permanent 的规则重启后丢失。两者结合可立即且持久生效。

---

**12.** 使用 Podman 运行一个容器，要求端口映射 8080:80、后台运行并命名 web。下列命令正确的是？

- A. podman run -d --name web -p 8080:80 <image>
- B. podman run --rm <image>（前台）
- C. podman build -t web ...
- D. podman ps 即可创建容器

**答案：A**

**解析**
- podman run -d 后台运行，--name 指定容器名，-p 映射端口；无根用户也可通过 rootless Podman 运行容器。

---

# 第二部分　多项选择题（第 13–20 题）

**13.** 关于 Linux 文件权限，下列说法正确的有？（多选）

- A. chmod 750 file 表示属主 rwx、属组 r-x、其他 ---
- B. setuid 位允许程序以文件属主身份运行
- C. setgid 位用于目录时，新建文件继承目录属组
- D. sticky bit 用于目录时，仅属主或 root 可删除文件

**答案：ABCD**

**解析**
- 750 分解为 rwx/r-x/---；setuid 提升为属主权限，setgid 影响执行身份和目录继承，sticky bit 常配合 /tmp 防止删除他人文件。

---

**14.** 关于 systemd 服务单元，下列说法正确的有？（多选）

- A. 常用段落有 [Unit]、[Service]、[Install]
- B. ExecStart 定义启动命令，ExecReload 定义重载命令
- C. 修改自定义 unit 后执行 systemctl daemon-reload 并重启服务
- D. 修改 unit 文件后无需 daemon-reload 即可生效

**答案：ABC**

**解析**
- systemd unit 通过三个主要段落描述依赖、服务和安装信息；修改 unit 后必须 daemon-reload 重新加载，再 restart 服务生效。

---

**15.** 关于 LVM 与存储管理，下列说法正确的有？（多选）

- A. 可在 VG 空闲空间充足时在线扩展 LV 和大多数文件系统
- B. 新磁盘分区可通过 pvcreate 加入现有 VG
- C. LVM 快照可用于临时备份或测试
- D. 删除 LV 后数据仍可完整保留在 VG 中

**答案：ABC**

**解析**
- LVM 支持弹性扩容、添加 PV 和快照；删除 LV 会释放其逻辑空间，数据无法保留。

---

**16.** 关于网络配置与排查，下列说法正确的有？（多选）

- A. ip addr/ip route 查看地址与路由
- B. ss -tulnp 查看监听端口和进程
- C. ping/traceroute 或 tracepath 检查连通路径，/etc/hosts 或 DNS 排查解析
- D. 修改 /etc/hosts 不需要任何权限

**答案：ABC**

**解析**
- ip/ss 用于查看网络配置和连接状态，ping/trace 检查连通性，DNS 解析问题查 /etc/hosts 与 resolv.conf；修改系统文件需要 root 权限。

---

**17.** 关于 RHEL 软件包管理（dnf/yum），下列说法正确的有？（多选）

- A. dnf install 安装软件包，dnf remove 卸载
- B. dnf provides 可查找命令所属软件包
- C. dnf update 更新已安装包，dnf repolist 查看仓库
- D. rpm -e 自动解决所有依赖冲突

**答案：ABC**

**解析**
- dnf 能自动解析依赖并管理仓库；rpm 是底层工具，-e 卸载时不会自动处理依赖关系，可能会报依赖错误。

---

**18.** 关于 SELinux 管理，下列说法正确的有？（多选）

- A. getenforce 查看当前模式，setenforce 临时切换
- B. /etc/selinux/config 配置重启后的默认模式
- C. restorecon -Rv 恢复文件默认上下文
- D. semanage port 可调整服务允许监听的端口标签

**答案：ABCD**

**解析**
- SELinux 运维常用命令包括查看/切换模式、编辑配置持久化、恢复文件上下文和调整端口标签，排障时先看 AVC 日志。

---

**19.** 关于 firewalld 与网络访问控制，下列说法正确的有？（多选）

- A. firewall-cmd --list-all 查看当前区域规则
- B. 支持按服务、端口、源地址配置放行
- C. 变更 --permanent 后需要 reload 生效
- D. firewalld 与直接写入 iptables 规则互不影响

**答案：ABC**

**解析**
- firewalld 通过区域管理规则，支持服务/端口/源地址；永久变更需 reload；直接使用 iptables 编辑可能与 firewalld 规则冲突，应统一管理。

---

**20.** 关于 RHEL 容器管理，下列说法正确的有？（多选）

- A. Podman 可运行 rootless 容器，无需常驻守护进程
- B. 可配置用户级 systemd 单元（quadlet/generate systemd）让容器开机自启
- C. 容器镜像可通过 skopeo 复制/检查
- D. RHEL 只能使用 Docker，不能使用 Podman

**答案：ABC**

**解析**
- RHEL 默认使用 Podman（无守护进程、支持 rootless），可通过 systemd/quadlet 管理容器生命周期，skopeo 用于镜像搬运与检查。
