## Linux 系统运维

### Q1 线上服务器 CPU 使用率达到 100%，你如何快速定位是哪个进程或哪类负载导致的？

- 考点：性能定位 / CPU
- 难度：基础

**参考答案**

先用 uptime 看负载，再用 top 按 CPU 排序定位高占用进程，必要时用 top -Hp <pid> 看线程；同时用 vmstat 观察 r 队列、us/sy/wa 比例区分用户态计算、系统调用还是 IO 等待。若是 Java 等应用，再结合应用监控、火焰图或 perf 进一步定位热点方法。

**关键点**
- 区分 us/sy/wa/irq：用户态、内核态、IO 等待和中断各指向不同方向
- 关注 CPU 使用率的同时看负载和上下文切换，避免只看单指标

**追问**
- 如果 CPU 不高但负载很高，你会怎么排查？

### Q2 服务器内存看起来被占满，但业务没报 OOM，如何判断是不是真的内存不足？

- 考点：内存 / OOM / 缓存
- 难度：基础

**参考答案**

用 free -h 看 available 而不是只看 free；Linux 会把空闲内存用于 page cache/buffer，available 才代表可回收的可用内存。再检查 /proc/meminfo 的 MemAvailable、Slab、PageCache，结合 dmesg | grep -i oom 看是否发生过 OOM Killer，并用 ps 按 RSS 排序定位大进程。

**关键点**
- 关注 available、swap 使用和是否出现 OOM Killer 日志
- page cache 和 Slab 能否回收决定真实内存压力

**追问**
- OOM Killer 选择杀哪个进程，可以怎么干预？

### Q3 磁盘提示 No space left on device，但 df 显示还有空间，可能是什么原因？

- 考点：inode / 已删除文件占用 / 挂载
- 难度：进阶

**参考答案**

先看 df -i 检查 inode 是否耗尽，再看 df -h 确认实际挂载点是否与目录一致（可能挂在了被覆盖的目录下）。如果磁盘使用率高但 ls 看不到大文件，用 lsof +L1 检查是否有已删除但仍被进程打开的文件，重启相关进程或清空句柄后释放空间。

**关键点**
- 空间满和 inode 满是两类不同问题
- 已删除但被进程持有的文件不会释放块，lsof +L1 可定位

**追问**
- 如何避免日志把小容量分区撑满？

### Q4 系统启动后卡在 emergency mode，常见原因和排查顺序是什么？

- 考点：开机流程 / fstab / 引导
- 难度：进阶

**参考答案**

先看控制台错误提示和 journalctl -xb 的红色失败单元；常见原因包括 /etc/fstab 挂载项错误（UUID 变了、设备不存在、xfs 损坏）和根文件系统只读。进入 emergency shell 后可检查 mount -a 报错、注释异常 fstab 行并重新挂载，或使用 xfs_repair 修复文件系统。

**关键点**
- 优先看 systemd 失败单元和 fstab 校验
- 修改 fstab 后务必用 mount -a 验证再重启

**追问**
- 根文件系统损坏无法挂载时，如何进入救援模式修复？

### Q5 如何查看某端口被哪个进程监听，以及某进程监听了哪些端口？

- 考点：网络 / 进程
- 难度：基础

**参考答案**

使用 ss -tulnp 查看所有 TCP/UDP 监听端口及对应进程（需要相应权限），或用 lsof -i :端口查看占用进程；查某进程的监听端口可使用 ss -tulnp | grep <pid>。注意容器环境中进程可能位于容器命名空间，需要进入容器查看。

**关键点**
- ss 比 netstat 更现代且默认可用
- 看不到进程名时检查权限或是否在容器内

**追问**
- 端口已被占用，如何判断能否安全停止该进程？

### Q6 磁盘 IO 延迟突然升高，如何定位是哪个进程或哪块盘的问题？

- 考点：磁盘 IO / iostat / 进程
- 难度：进阶

**参考答案**

先用 iostat -x 1 看各设备的 %util、await、r/s、w/s 和队列深度；再用 iotop 定位高 IO 进程，结合 pidstat -d 查看进程级读写。若 await 高但 util 不满，关注单次 IO 大小、队列和存储后端；同时排除大文件拷贝、日志刷盘和数据库慢查询。

**关键点**
- await 和 %util 结合看，区分吞吐饱和与延迟问题
- 进程级用 iotop/pidstat，必要时结合应用日志

**追问**
- 如果是日志写入导致的 IO 高，如何临时和长期处理？

### Q7 某服务无法启动，systemctl start 失败，你如何排查？

- 考点：systemd / 服务排障
- 难度：基础

**参考答案**

执行 systemctl status <service> -l 查看状态和退出码，再用 journalctl -u <service> -n 100 --no-pager 看完整日志。检查 unit 文件 ExecStart 路径、配置文件权限、端口占用和依赖服务；修改自定义 unit 后要先 daemon-reload。

**关键点**
- status 看摘要，journalctl 看详细日志
- daemon-reload 与依赖顺序常是问题根源

**追问**
- 如何设置服务在失败后自动重启并限制重启次数？

### Q8 如何安全地找出并清理磁盘上占用空间最大的文件或目录，避免误删？

- 考点：磁盘 / 文件排查
- 难度：基础

**参考答案**

从根或因空间告警的挂载点开始，用 du -xhd1 /path | sort -h 逐层下钻定位大目录，再用 find 按大小和时间筛选大文件（注意 -xdev 不跨文件系统）。删除前确认文件是否在使用、是否有备份，优先清理日志/临时文件并采用 truncate 或日志轮转，避免直接 rm 正在写入的文件。

**关键点**
- du 逐层定位、find 精确筛选，避免全盘盲扫
- 删除前确认归属与用途，已打开文件用 truncate 释放空间

**追问**
- 为什么 rm 一个大日志后 du 显示空间释放了而 df 没有？

### Q9 用户反馈无法登录服务器，可能有哪些原因？如何逐项排查？

- 考点：SSH / 登录 / 权限
- 难度：基础

**参考答案**

依次检查网络和端口（ping、nc 或 telnet 22）、sshd 服务状态、认证日志 /var/log/secure 或 journalctl -u sshd。常见原因有密钥或密码错误、用户被锁定、家目录权限不对（.ssh/authorized_keys 权限应为 600、目录 700）、SELinux 上下文错误、PAM 或磁盘满导致无法写入。

**关键点**
- 先看 sshd 日志里的失败原因，再查权限和 SELinux
- 家目录/authorized_keys 权限过宽会导致公钥登录被拒

**追问**
- 如果是密钥登录失败，如何临时开启密码或调试日志定位？

### Q10 如何查看并修改文件的 SELinux 上下文，使其在重启后仍生效？

- 考点：SELinux
- 难度：进阶

**参考答案**

用 ls -Z 查看当前上下文，使用 semanage fcontext -a -t httpd_sys_content_t '/srv/www(/.*)?' 添加规则，再执行 restorecon -Rv /srv/www 应用默认上下文。仅用 chcon 临时修改在 relabel 后可能丢失，因此持久化要写 fcontext 规则。

**关键点**
- semanage fcontext 持久定义，restorecon 应用
- chcon 是临时变更，不适合长期维护

**追问**
- 如何查看 SELinux 拒绝日志并判断是上下文问题还是布尔值未开启？

### Q11 服务器上某个服务需要监听非标准端口，但 SELinux 阻止了绑定，如何处理？

- 考点：SELinux / 端口标签
- 难度：进阶

**参考答案**

用 ausearch -m avc -ts recent 或 sealert 确认 AVC 拒绝；用 semanage port -l 查看服务允许的端口类型，再通过 semanage port -a -t http_port_t -p tcp 8088 添加端口标签。修改后重启服务验证，避免直接关闭 SELinux。

**关键点**
- 先看 AVC 确认拒绝原因，再调整端口标签
- semanage port -a 持久修改 SELinux 端口策略

**追问**
- 如果允许的端口已存在且被其他类型占用，如何修改而非直接添加？

### Q12 如何限制某个服务最多使用 2 核 CPU 和 4G 内存？

- 考点：cgroups / systemd 资源限制
- 难度：进阶

**参考答案**

在 systemd unit 的 [Service] 中配置 CPUQuota=200%、MemoryMax=4G（或 MemoryLimit），执行 systemctl daemon-reload 并重启服务，用 systemctl show <service> | grep -E 'CPUQuota|MemoryMax' 验证。也可以用 systemd-run --scope 临时限制，或用 tuned profile 做系统级调优。

**关键点**
- CPUQuota 以百分比表示，200% 对应 2 个 CPU 核
- 修改 unit 后需 daemon-reload 生效

**追问**
- MemoryMax 和 MemoryHigh 有什么区别？

### Q13 日志文件增长过快，如何配置 logrotate 并验证？

- 考点：日志管理 / logrotate
- 难度：基础

**参考答案**

在 /etc/logrotate.d/ 下添加配置，指定日志路径、daily/size 触发条件、rotate 保留份数、compress、missingok、notifempty 和 postrotate 通知服务重新打开日志文件（如 nginx -s reopen 或 kill -USR1）。使用 logrotate -d /etc/logrotate.conf 调试配置，并用 logrotate -f 强制切割验证。

**关键点**
- 切割后要通知进程重新打开文件，否则空间不释放
- -d 调试、-f 强制验证配置

**追问**
- 为什么配置了 logrotate 后磁盘空间仍然没释放？

### Q14 两台服务器时间不一致导致认证或日志错乱，如何配置时间同步？

- 考点：时间同步 / chrony
- 难度：基础

**参考答案**

使用 chrony 配置 NTP 时间源：在 /etc/chrony.conf 中配置 server/ntp 源，启动并启用 chronyd；用 chronyc sources -v 和 chronyc tracking 检查同步状态和偏差。确保防火墙放行 UDP 123，并统一所有节点的时区和 NTP 来源。

**关键点**
- 检查 chronyc sources/tracking 确认同步源和偏移
- 注意 UDP 123 放行和统一时间源

**追问**
- 如果服务器无法访问外网 NTP，如何在内网搭建时间源？

### Q15 如何查看系统启动过程中失败的服务，并分析启动耗时？

- 考点：systemd / 启动分析
- 难度：基础

**参考答案**

执行 systemctl --failed 查看失败的 unit，用 journalctl -b -p err 查看本次启动的错误日志；用 systemd-analyze blame 查看各服务启动耗时排序，systemd-analyze critical-chain 查看关键启动链路，定位拖慢启动的服务并优化其依赖或超时。

**关键点**
- --failed 和 journalctl -b -p err 定位失败服务
- blame/critical-chain 分析启动耗时链路

**追问**
- 某服务启动耗时很长且阻塞了其他服务，如何调整依赖和超时？

### Q16 如何创建并挂载 swap 分区/文件，并保证重启后生效？

- 考点：内存 / swap / fstab
- 难度：基础

**参考答案**

创建分区或 dd 生成 swap 文件并 chmod 600，执行 mkswap 初始化，swapon 启用以立即生效；在 /etc/fstab 中添加对应条目（swap 类型、sw 选项），重启后用 swapon --show 和 free -h 验证。注意 swap 文件不宜放在 btrfs 等不支持的文件系统上。

**关键点**
- mkswap + swapon 立即生效，fstab 持久化
- swap 文件权限和文件系统类型要正确

**追问**
- 创建 swapfile 时如何避免文件碎片或空洞问题？

### Q17 如何排查 DNS 解析异常（域名解析慢或解析到错误地址）？

- 考点：DNS / 解析
- 难度：进阶

**参考答案**

先检查 /etc/resolv.conf 的 nameserver 配置，用 dig @<DNS> example.com 或 nslookup 分别测试本地和目标 DNS，确认是解析失败还是结果错误。再用 getent hosts 验证 NSS 配置（/etc/nsswitch.conf、/etc/hosts 优先级），排查 DNS 服务器超时、搜索域和权威记录 TTL 问题。

**关键点**
- 区分 NSS、/etc/hosts 与 DNS 服务器本身的问题
- 用 dig 指定服务器对比解析结果

**追问**
- 解析时快时慢，可能是什么原因？如何用抓包确认？

### Q18 如何设置用户密码策略（复杂度、有效期、历史密码）？

- 考点：用户安全 / PAM
- 难度：基础

**参考答案**

在 /etc/login.defs 配置 PASS_MAX_DAYS、PASS_MIN_DAYS、PASS_MIN_LEN 等基础策略，在 /etc/security/pwquality.conf 配置复杂度（minlen、minclass 等），通过 /etc/pam.d/system-auth 与 password-auth 中的 pam_pwquality、pam_pwhistory 控制校验和密码历史。修改后用 chage -l 用户验证，注意密码策略对 root 或已有密码的影响。

**关键点**
- pwquality 控复杂度，pwhistory 控历史密码
- chage -l 查看用户密码有效期信息

**追问**
- 密码策略调整后，如何强制用户下次登录修改密码？

### Q19 如何查看某个目录下最近被修改的文件，并审计谁改了什么？

- 考点：日志 / 审计
- 难度：进阶

**参考答案**

用 find /path -type f -mmin -30 或 -newermt 查看最近修改文件；结合 stat 查看 mtime/ctime/owner。审计层面可查 /var/log/secure 的 sudo 记录、auim 或 /var/log/audit/audit.log 的 execve 事件，必要时配置 auditd 对关键目录设置 watch 规则。

**关键点**
- find 按时间筛选、stat 看元数据
- 审计依赖 auditd 规则和系统日志留存

**追问**
- auditd 如何对某个目录配置只监控写和属性修改事件？

### Q20 生产环境要做一次内核参数调优，如何确保变更安全可回滚？

- 考点：变更管理 / sysctl
- 难度：进阶

**参考答案**

先记录当前值与基线，将修改写入 /etc/sysctl.d/99-xxx.conf 而不是直接改 /etc/sysctl.conf，逐项评估参数影响并用 sysctl -w 小范围验证，观察 CPU、内存、网络和业务指标；保留原配置和回滚脚本，在变更窗口执行并准备回退预案，必要时重启验证持久化效果。

**关键点**
- 配置持久化到 /etc/sysctl.d/，变更前记录基线
- 小步验证、可回滚，避免一次性改大量参数

**追问**
- 哪些内核参数改动需要重启才能生效，如何确认？
