# 红帽 RHCE（EX294 Ansible 自动化）模拟卷（20 题）

> 覆盖 Ansible 清单、Playbook、变量、角色、模板与排错。共 20 题：12 道单项选择 + 8 道多项选择。

# 第一部分　单项选择题（第 1–12 题）

**1.** 默认的 Ansible 主机清单文件路径是？

- A. /etc/ansible/hosts
- B. /etc/hosts
- C. ~/.ssh/config
- D. /etc/ansible/ansible.cfg

**答案：A**

**解析**
- Ansible 默认使用 /etc/ansible/hosts 作为 inventory，可在 ansible.cfg 中通过 inventory 配置或命令行 -i 指定自定义清单。

---

**2.** 关于 Ansible ad-hoc 命令，下列哪条可以检查所有主机连通性？

- A. ansible all -m ping
- B. ansible-playbook ping.yml
- C. ansible-galaxy install ping
- D. ansible-doc ping

**答案：A**

**解析**
- ansible all -m ping 使用 ping 模块测试受管节点连通性和认证；ansible-doc 用于查看模块文档。

---

**3.** Playbook 中某任务需要在配置变更时触发重启服务，但仅在变更时执行一次。应使用什么机制？

- A. notify handlers，处理程序在 play 结束时或 flush_handlers 时执行
- B. 在任务后直接写 shell 重启
- C. 把 restart 任务放到 pre_tasks
- D. 使用 ignore_errors

**答案：A**

**解析**
- changed 状态的任务通过 notify 触发 handler，handler 只运行一次且仅在通知时执行，保证幂等并避免每次都重启服务。

---

**4.** 关于 Ansible 变量优先级，下列说法正确的是？

- A. 命令行 -e extra vars 优先级最高
- B. 角色默认变量 defaults 优先级最高
- C. 主机清单变量优先级最高
- D. 所有变量优先级相同

**答案：A**

**解析**
- Ansible 变量优先级从低到高包括 role defaults、inventory group/host vars、play vars、host_vars、task vars、extra vars 等，-e 临时变量最高。

---

**5.** 某 Playbook 中使用 with_items 或 loop 安装多个软件包，下列写法正确的是？

- A. 使用 loop: "{{ packages }}" 并在任务参数中引用 item
- B. 直接写 packages: "{{ packages }}"
- C. Ansible 不支持循环
- D. 必须为每个包写一个 Play

**答案：A**

**解析**
- loop 遍历列表，当前元素为 item，可传入 yum/dnf 模块的 name 参数；也可使用 yum/dnf 的 name 列表一次性安装，更高效。

---

**6.** 需要使用 Jinja2 模板根据变量生成配置文件并仅在变化时部署，正确模块是？

- A. template 模块
- B. copy 模块（不递归渲染变量）
- C. file 模块
- D. lineinfile 模块

**答案：A**

**解析**
- template 模块用 Jinja2 渲染模板文件并比较目标内容，有变更才更新并可触发 handler；copy 只复制静态文件。

---

**7.** 关于 Ansible 角色（Role）目录结构，下列说法正确的是？

- A. 角色包含 defaults、vars、tasks、handlers、templates、files、meta 等目录
- B. 角色只能包含 tasks 目录
- C. 角色不能复用
- D. 角色必须只有一个文件

**答案：A**

**解析**
- Role 通过标准目录组织变量、任务、处理程序、模板和文件等，便于复用和共享；meta 目录定义依赖关系。

---

**8.** 需要加密保存敏感变量（如密码），应使用什么工具？

- A. ansible-vault 加密变量文件/字符串
- B. ansible-galaxy 加密
- C. ansible-doc 加密
- D. ansible-inventory 加密

**答案：A**

**解析**
- ansible-vault 可加密整个文件或单个变量，执行 playbook 时用 --ask-vault-pass 或 --vault-password-file 解密；密钥应与密文分开管理。

---

**9.** 某任务在第一次运行成功修改后，再次运行显示 changed 说明什么？

- A. 任务不具备幂等性，可能未使用 Ansible 模块而直接执行 shell 命令
- B. 任务一定是错误的
- C. Ansible 不支持幂等
- D. 必须忽略该状态

**答案：A**

**解析**
- Ansible 幂等要求重复执行结果一致且状态不变时不报 changed；使用 shell/command 而未设置 changed_when 常导致每次 changed。

---

**10.** 关于 become 权限提升，下列说法正确的是？

- A. 在 Play 或任务中设置 become: true 并使用合适的 become_method/become_user，在受管节点执行需要特权的操作
- B. become 不需要任何 sudo 配置
- C. Ansible 会自动修改远程 sudoers
- D. become 只能在控制节点生效

**答案：A**

**解析**
- become 通过 sudo/su 等提权执行任务，受管节点需为远程用户配置相应 sudo 权限；注意不要明文存放 sudo 密码，可用 vault 管理。

---

**11.** 需要使用 Ansible 管理受管节点上的逻辑卷，应使用哪个模块？

- A. lvol / lvg
- B. mount
- C. service
- D. user

**答案：A**

**解析**
- lvg 管理卷组，lvol 管理逻辑卷；还需 filesystem 创建文件系统、mount 挂载并写入 fstab，组合实现存储自动化。

---

**12.** 执行 playbook 时提示某任务连接超时或认证失败，排查顺序最合理的是？

- A. 检查 inventory 主机/端口、SSH 连通性与密钥、远程用户权限以及 ansible.cfg 配置
- B. 直接重装 Ansible
- C. 删除所有剧本
- D. 关闭防火墙后不再检查网络

**答案：A**

**解析**
- 连接问题通常来自清单地址、SSH 密钥/用户、端口或网络可达性，先 ansible ping 或 ssh 手动验证，再检查 ssh 配置和权限。

---

# 第二部分　多项选择题（第 13–20 题）

**13.** 关于 Ansible inventory 与配置文件，下列说法正确的有？（多选）

- A. 支持 INI 和 YAML 格式清单
- B. 可定义 group_vars 和 host_vars 目录/文件存放变量
- C. ansible.cfg 可配置 inventory、remote_user、roles_path 等
- D. 清单中的分组不能有子组

**答案：ABC**

**解析**
- Inventory 支持 INI/YAML，分组可嵌套，变量可按组/主机放在 group_vars/host_vars；ansible.cfg 控制默认行为。

---

**14.** 关于 Playbook 结构与执行，下列说法正确的有？（多选）

- A. Playbook 是 YAML 文件，由多个 Play 组成
- B. 每个 Play 可指定 hosts、become、vars、tasks、handlers 等
- C. 可使用 --check 做 dry-run，--diff 查看变更差异
- D. 执行 playbook 不能只针对某个标签（tags）

**答案：ABC**

**解析**
- Playbook 由 Play 列表组成，字段描述目标主机、变量和任务；支持 --check、--diff 和 --tags/--skip-tags 控制执行范围。

---

**15.** 关于 Ansible 变量和 facts，下列说法正确的有？（多选）

- A. 可通过 setup 模块或默认收集获取 facts（ansible_facts）
- B. 可在 Play 中使用 vars、vars_files、include_vars、extra vars 等定义变量
- C. facts 可用于模板和条件判断
- D. facts 只能手工定义，不能自动采集

**答案：ABC**

**解析**
- Ansible 默认收集 facts（可关闭），也可用 setup 获取；变量来源多样并按优先级覆盖，facts 常用于条件、模板和主机配置。

---

**16.** 关于 Ansible 模板与条件循环，下列说法正确的有？（多选）

- A. Jinja2 模板支持变量、过滤器、循环和条件
- B. when 用于任务条件执行
- C. loop 可遍历列表/字典，handlers 可被 notify 触发
- D. 模板中不能使用 ansible_facts

**答案：ABC**

**解析**
- Ansible 使用 Jinja2 渲染模板，when 控制任务执行，loop 循环，notify 触发 handler；facts 可在模板中直接引用。

---

**17.** 关于 Ansible 角色与集合（Collections），下列说法正确的有？（多选）

- A. ansible-galaxy 可初始化角色和安装角色/集合
- B. 角色可在 playbook 的 roles 或 include_role/import_role 中使用
- C. collections 可打包模块、插件和角色，便于分发
- D. 角色和集合都必须手动复制文件，不能用 galaxy 管理

**答案：ABC**

**解析**
- ansible-galaxy 用于创建和下载角色/集合，collections 是 Ansible 内容分发单元，可包含模块、插件、角色等。

---

**18.** 关于错误处理与幂等性，下列说法正确的有？（多选）

- A. ignore_errors 可忽略失败继续执行，但应谨慎使用
- B. block/rescue/always 可实现异常处理和清理逻辑
- C. 使用 changed_when/failed_when 可自定义任务状态判断
- D. 所有任务都应直接使用 shell 模块而不用幂等模块

**答案：ABC**

**解析**
- block/rescue/always 提供结构化错误处理，changed_when/failed_when 修正状态判断；优先使用幂等模块，避免无必要 shell 命令。

---

**19.** 关于 ansible-vault 与敏感数据管理，下列说法正确的有？（多选）

- A. 可加密整个变量文件或使用 encrypt_string 加密单个变量
- B. 可通过 --vault-id 管理多个密码文件
- C. 加密密码文件应妥善保管并与代码分开
- D. 将 vault 密码直接提交到 Git 仓库是安全做法

**答案：ABC**

**解析**
- ansible-vault 支持文件级和变量级加密以及多 vault-id；密码应与密文分离并严格权限管理，提交密码到仓库会失去加密意义。

---

**20.** 关于 Ansible 自动化最佳实践，下列说法正确的有？（多选）

- A. 用角色组织可复用逻辑，变量与代码分离
- B. 保持任务幂等，重复执行不产生副作用
- C. 先在测试环境验证并做版本控制
- D. 在生产环境直接使用 root 无限制执行未经审核的 Playbook

**答案：ABC**

**解析**
- 角色化、幂等、测试和版本控制是 Ansible 落地关键；未经审核的高权限执行会带来大面积配置错误风险。
