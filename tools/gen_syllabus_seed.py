# -*- coding: utf-8 -*-
"""生成 syllabus_seed.py：把 v1.2 文档表 6 的 40 个认证考纲转成结构化种子数据。

一次性构建脚本（保留在仓库便于换版时重跑）：
    python tools/gen_syllabus_seed.py

产出：项目根目录 syllabus_seed.py，包含 ``SYLLABI`` 列表；运行时由
``syllaby.seed_syllabi`` 幂等写入数据库，不依赖本脚本。
"""
from __future__ import annotations

import io
import math
import re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "syllabus_seed.py"

CHECKED_AT = "2026-12-15"

# 厂商官方入口（附录表 21）
SOURCE_URLS = {
    "aliyun": "https://www.aliyun.com/certification",
    "huawei": "https://e.huawei.com/cn/talent/cert",
    "aws": "https://aws.amazon.com/certification/",
    "cisco": "https://www.cisco.com/site/us/en/learn/training-certifications/certifications/index.html",
    "linuxfoundation": "https://training.linuxfoundation.org/certification/",
    "redhat": "https://www.redhat.com/en/services/certifications",
}

# 路径 → (考试代码, 版本, 时长, 及格比例, 来源等级)
META = {
    "aliyun/aca": ("ACA", "2026 新版", 60, 0.80, "A"),
    "aliyun/acp/cloud": ("ACP", "新版", 120, 0.80, "A"),
    "aliyun/acp/llm": ("ACP", "现行", 120, 0.80, "A"),
    "aliyun/acp/bigdata": ("ACP", "现行", 120, 0.80, "A"),
    "aliyun/ace/architect": ("ACE", "现行", 120, 0.80, "A"),
    "huawei/datacom/hcia": ("H12-811", "V2.0", 90, 0.60, "A"),
    "huawei/datacom/hcip": ("H12-821+H12-831", "现行", 90, 0.60, "A"),
    "huawei/datacom/hcie": ("H12-891+H12-892", "V2.0", 90, 0.60, "A"),
    "huawei/cloud/hcia": ("H13-511", "V5.5", 90, 0.60, "A"),
    "huawei/cloud/hcip": ("H13-527", "V4.0", 90, 0.60, "A"),
    "huawei/cloud/hcie": ("H13-531+H13-536", "V3.5", 90, 0.60, "A"),
    "huawei/security/hcia": ("H12-711", "V4.0", 90, 0.60, "A"),
    "huawei/security/hcip": ("H12-721+H12-725", "现行", 90, 0.60, "A"),
    "huawei/security/hcie": ("H12-731/732/733", "V2.0", 90, 0.60, "A"),
    "huawei/storage/hcia": ("H13-611", "V4.5/V5.0", 90, 0.60, "A"),
    "huawei/storage/hcip": ("H13-624", "V5.5", 90, 0.60, "A"),
    "huawei/storage/hcie": ("H13-629/630/631", "V2.0", 90, 0.60, "A"),
    "aws/cloud-practitioner": ("CLF-C02", "C02", 90, 0.70, "A"),
    "aws/solutions-architect/associate": ("SAA-C03", "C03", 130, 0.72, "A"),
    "aws/solutions-architect/professional": ("SAP-C03", "C03", 180, 0.75, "A"),
    "aws/developer": ("DVA-C02", "C02", 130, 0.72, "A"),
    "aws/sysops": ("SOA-C02", "C02", 130, 0.72, "A"),
    "aws/devops": ("DOP-C02", "C02", 180, 0.75, "A"),
    "aws/security": ("SCS-C03", "C03", 170, 0.75, "A"),
    "aws/machine-learning": ("MLA-C02", "C02", 130, 0.72, "A"),
    "cisco/ccna": ("200-301", "v1.1", 120, 0.825, "A"),
    "cisco/ccnp/enterprise": ("350-401 ENCOR", "v1.2", 120, 0.825, "A"),
    "cisco/ccnp/security": ("350-701 SCOR", "现行", 120, 0.825, "A"),
    "cisco/ccnp/data-center": ("350-601 DCCOR", "现行", 120, 0.825, "A"),
    "cisco/ccnp/service-provider": ("350-501 SPCOR", "现行", 120, 0.825, "A"),
    "cisco/ccie/enterprise": ("350-401 + LAB", "v2.0", 120, 0.825, "A"),
    "cisco/ccie/security": ("350-701 + LAB", "v6.0", 120, 0.825, "A"),
    "cisco/ccie/data-center": ("350-601 + LAB", "v3.0", 120, 0.825, "A"),
    "cisco/ccie/service-provider": ("350-501 + LAB", "v5.0", 120, 0.825, "A"),
    "linuxfoundation/kubernetes/cka": ("CKA", "v1.35", 120, 0.66, "A"),
    "linuxfoundation/kubernetes/ckad": ("CKAD", "现行", 120, 0.66, "A"),
    "linuxfoundation/kubernetes/cks": ("CKS", "现行", 120, 0.67, "A"),
    "redhat/rhel/rhcsa": ("EX200", "RHEL 10", 180, 0.70, "B"),
    "redhat/rhel/rhce": ("EX294", "2026 版", 240, 0.70, "B"),
    "redhat/rhel/rhca": ("RHCA", "2026 框架", 240, 0.70, "B"),
}

# 路径 → (名称, 考试代码/版本, 官方形式, 知识域与权重, 配额, 是否 B 级来源)
# 与 v1.2 文档表 6 完全一致（知识域文本在下方解析成结构化数据）。
ROWS = [
    ("阿里云 ACA 云计算", "aliyun/aca", "ACA（2026 新版）", "60 分钟 · 50 题（35 单选 + 15 多选）· 100 分制 80 及格",
     "云计算概念与基础 15 · 云核心技术与服务 40 · 云上安全、身份与合规 15 · 云上业务与 AI 创新 10 · 云成本、架构与迁移 20", 50, False),
    ("阿里云 ACP 云计算", "aliyun/acp/cloud", "ACP（新版）", "120 分钟 · 100 题（70 单选 + 30 多选）· 100 分制 80 及格",
     "基础云应用架构 35 · 复杂云网络架构 25 · 云上高可用高性能架构 25 · 云上安全体系架构 15", 100, False),
    ("阿里云 ACP 大模型", "aliyun/acp/llm", "ACP（现行）", "120 分钟 · 75 题（50 单选×1 分 + 25 多选×2 分）· 100 分制 80 及格",
     "应用开发 17 · 提示词工程 15 · 检索增强 20 · 微调 16 · 多 Agent 及多模态 16 · 生产环境应用实践 16", 75, False),
    ("阿里云 ACP 大数据", "aliyun/acp/bigdata", "ACP（现行）", "120 分钟 · 100 题（70 单选 + 30 多选）· 100 分制 80 及格",
     "MaxCompute 55 · DataWorks 20 · 数据集成 10 · Quick BI 5 · PAI 5 · 其他云产品配合 5", 100, False),
    ("阿里云 ACE 云计算架构师", "aliyun/ace/architect", "ACE（现行）", "笔试 120 分钟 · 100 题（70 + 30）· 80 及格；另含 8 小时实验 + 1 小时面试",
     "架构设计 15 · 计算 12 · 存储 5 · 数据库 15 · 网络 12 · 云原生容器 13 · 安全与合规 14 · 混合云 14", 100, False),
    ("华为 HCIA-数通", "huawei/datacom/hcia", "H12-811 V2.0", "笔试 90 分钟 · 1000 分制 600 及格",
     "数通网络基础 10 · 以太网技术 20 · IP 技术 25 · 网络安全与服务 15 · 数据中心网络基础 5 · WLAN 10 · 网络运维与排障 10 · 园区组网 5", 100, False),
    ("华为 HCIP-数通", "huawei/datacom/hcip", "H12-821 + H12-831", "两门笔试（各 90 分钟）",
     "H12-821：路由基础 3 · OSPF 16 · IS-IS 8 · BGP 17 · 路由与流量控制 10 · 交换 7 · 组播 9 · IPv6 3 · 安全 9 · 可靠性 8 · 服务与管理 2 · WLAN 6 · 网络解决方案 2<br>H12-831：IGP 高级 17 · BGP 高级 10 · IPv6 路由 20 · 以太网高级 10 · MPLS 19 · 网络运维 7 · 排障 10 · 割接 7", 100, False),
    ("华为 HCIE-数通", "huawei/datacom/hcie", "H12-891 笔试 + H12-892 实验（V2.0）", "笔试 + 8 小时实验；V1.0 于 2027-03-31 下线",
     "园区网络规划与部署 43–48 · 广域承载 25–34 · 网络自动化 10–11 · 网络智能运维 13–16（高级路由交换 0）", 100, False),
    ("华为 HCIA-云计算", "huawei/cloud/hcia", "H13-511 V5.5", "笔试 90 分钟",
     "云计算概述 5 · 服务器 2 · 存储 5 · 网络 10 · 操作系统 4 · 虚拟化介绍 4 · 华为虚拟化平台 6 · 管理与使用 25 · 桌面云概述 5 · 规划部署 8 · 业务发放 17 · 特性管理 5 · 趋势 4", 80, False),
    ("华为 HCIP-云计算", "huawei/cloud/hcip", "H13-527 V4.0", "两门笔试",
     "FusionCompute 40 · FusionAccess 60", 80, False),
    ("华为 HCIE-云计算", "huawei/cloud/hcie", "H13-531 笔试 + H13-536 实验（V3.5）", "笔试 + 实验",
     "架构及高阶服务 5 · 规划 8 · 部署 7 · 运维 13 · 迁移 7 · 云原生 33 · 灾备 7 · 安全 20", 80, False),
    ("华为 HCIA-安全", "huawei/security/hcia", "H12-711 V4.0", "笔试 90 分钟",
     "网络安全概念 5 · 网络基础 10 · 威胁防范 5 · 防火墙安全策略 10 · NAT 10 · 双机热备 10 · 用户管理 10 · 入侵防御 10 · 加解密 10 · PKI 5 · 加密应用 15", 80, False),
    ("华为 HCIP-安全", "huawei/security/hcip", "H12-721 V3.0 + H12-725 V4.0", "两门笔试",
     "H12-721：设备管理 14 · 智能路由 13 · SLB 7 · 高可用 13 · VPN 37 · 带宽管理 8 · 虚拟系统 8<br>H12-725：高可靠 7 · 流量管理 5 · 虚拟系统 6 · 智能选路 6 · IPSec VPN 13 · SSL VPN 9 · 攻击防御 12 · 漏洞与渗透 10 · 内容过滤 12 · 应急响应 5 · NAC 15", 80, False),
    ("华为 HCIE-安全", "huawei/security/hcie", "H12-731 / 732 / 733 V2.0", "笔试 + 实验",
     "安全管理 10 · 攻防 40 · 组网规划 23 · 云安全 10 · 运维分析 17", 80, False),
    ("华为 HCIA-存储", "huawei/storage/hcia", "H13-611 V4.5 / V5.0", "笔试 90 分钟",
     "存储趋势 5 · 存储基础技术 50 · 智能存储产品特性 35 · 运维 10", 80, False),
    ("华为 HCIP-存储", "huawei/storage/hcip", "H13-624 V5.5", "两门笔试",
     "产品技术与应用 50 · 部署 15 · 性能调优 15 · 运维与故障处理 20", 80, False),
    ("华为 HCIE-存储", "huawei/storage/hcie", "H13-629 / 630 / 631 V2.0", "笔试 + 实验",
     "传统数据中心存储 15 · 视频云 5 · 云数据中心 10 · 备份 20 · 容灾 40 · 迁移 10", 80, False),
    ("AWS Cloud Practitioner（云从业者）", "aws/cloud-practitioner", "CLF-C02", "90 分钟 · 65 题（50 题计分）· 1000 分制 700 及格",
     "云概念 24 · 安全与合规 30 · 技术与服务 34 · 账单、定价与支持 12", 65, False),
    ("AWS Solutions Architect – Associate", "aws/solutions-architect/associate", "SAA-C03", "130 分钟 · 65 题 · 1000 分制 720 及格",
     "安全架构 30 · 韧性架构 26 · 高性能架构 24 · 成本优化 20", 65, False),
    ("AWS Solutions Architect – Professional", "aws/solutions-architect/professional", "SAP-C02 → SAP-C03（2026-11-17）", "180 分钟 · 75 题 · 750 及格",
     "C02：复杂企业 26 · 新方案 29 · 持续改进 25 · 迁移现代化 20<br>C03：云原生架构 25 · 安全合规监管 25 · 成本 15 · 韧性迁移连续性 15 · 卓越运营自动化 20", 75, False),
    ("AWS Developer – Associate", "aws/developer", "DVA-C02", "130 分钟 · 65 题 · 720 及格",
     "开发 32 · 安全 26 · 部署 24 · 排障与优化 18", 65, False),
    ("AWS SysOps Administrator – Associate", "aws/sysops", "SOA-C02", "130 分钟 · 65 题 + 实验 · 720 及格",
     "监控、日志与修复 20 · 可靠性与连续性 16 · 部署与预置自动化 18 · 安全与合规 16 · 联网与内容分发 18 · 成本与性能 12", 65, False),
    ("AWS DevOps Engineer – Professional", "aws/devops", "DOP-C02", "180 分钟 · 75 题 · 750 及格",
     "SDLC 自动化 22 · 配置管理与 IaC 17 · 弹性云方案 15 · 监控与日志 15 · 事件响应 14 · 安全与合规 17", 75, False),
    ("AWS Security – Specialty", "aws/security", "SCS-C02 → SCS-C03（2025-12-02）", "170 分钟 · 65 题 · 750 及格",
     "C02：威胁检测与响应 14 · 日志与监控 18 · 基础设施安全 20 · IAM 16 · 数据保护 18 · 管理治理 14<br>C03：检测 16 · 事件响应 14 · 基础设施 18 · IAM 20 · 数据保护 18 · 安全基础与监管 14", 65, False),
    ("AWS Machine Learning – Specialty", "aws/machine-learning", "MLA-C01 → MLA-C02（2026-09-29）", "130 分钟 · 65 题 · 720 及格",
     "C01：数据准备 28 · 模型开发 26 · 部署编排 22 · 监控维护与安全 24<br>C02：数据准备 28 · 模型开发 24 · 部署编排 24 · 监控维护与安全 24", 65, False),
    ("思科 CCNA", "cisco/ccna", "200-301 v1.1 → v2.0（2027-02-03 首考）", "120 分钟 · 1000 分制 825 及格",
     "v1.1：网络基础 20 · 网络接入 20 · IP 连接 25 · IP 服务 10 · 安全基础 15 · 自动化与可编程 10<br>v2.0：网络基础设施与连通 25 · 交换与网络接入 25 · IP 路由 20 · 网络服务与安全 20 · AI 与网络运维管理 10", 100, False),
    ("思科 CCNP Enterprise", "cisco/ccnp/enterprise", "350-401 ENCOR v1.2", "120 分钟 · 825 及格；2026-03-19 起去掉无线域",
     "架构 15 · 虚拟化 10 · 基础设施 30 · 网络保障 10 · 安全 20 · 自动化与 AI 15", 80, False),
    ("思科 CCNP Security", "cisco/ccnp/security", "350-701 SCOR", "120 分钟 · 825 及格",
     "安全概念 25 · 网络安全 20 · 云安全 15 · 内容安全 15 · 端点安全 10 · 安全网络访问与可见性 15", 80, False),
    ("思科 CCNP Data Center", "cisco/ccnp/data-center", "350-601 DCCOR", "120 分钟 · 825 及格",
     "网络 25 · 计算 25 · 存储网络 20 · 自动化 15 · 安全 15", 80, False),
    ("思科 CCNP Service Provider", "cisco/ccnp/service-provider", "350-501 SPCOR", "120 分钟 · 825 及格",
     "架构 15 · 网络 30 · MPLS 与 SR 20 · 服务 20 · 自动化 15", 80, False),
    ("思科 CCIE Enterprise", "cisco/ccie/enterprise", "350-401 笔试 + 8 小时 LAB v2.0", "笔试 + 8 小时实验",
     "设计 3 小时 50 · 部署、运维与优化 5 小时 50（笔试范围同 ENCOR）", 80, False),
    ("思科 CCIE Security", "cisco/ccie/security", "350-701 笔试 + 8 小时 LAB v6.0", "笔试 + 8 小时实验",
     "安全架构与运维 50 · 安全部署与故障排查 50（笔试范围同 SCOR）", 80, False),
    ("思科 CCIE Data Center", "cisco/ccie/data-center", "350-601 笔试 + 8 小时 LAB v3.0", "笔试 + 8 小时实验",
     "数据中心架构 50 · 部署、自动化与排障 50（笔试范围同 DCCOR）", 80, False),
    ("思科 CCIE Service Provider", "cisco/ccie/service-provider", "350-501 笔试 + 8 小时 LAB v5.0", "笔试 + 8 小时实验",
     "服务商架构 50 · 部署、服务与自动化 50（笔试范围同 SPCOR）", 80, False),
    ("Linux 基金会 CKA", "linuxfoundation/kubernetes/cka", "Kubernetes v1.35", "2 小时 · 15–20 道实操 · 66% 及格",
     "集群架构、安装与配置 25 · 工作负载与调度 15 · 服务与网络 20 · 存储 10 · 故障排查 30", 40, False),
    ("Linux 基金会 CKAD", "linuxfoundation/kubernetes/ckad", "现行", "2 小时 · 实操 · 66% 及格",
     "应用设计与构建 20 · 应用部署 20 · 可观测性与维护 15 · 环境配置与安全 25 · 服务与网络 20", 40, False),
    ("Linux 基金会 CKS", "linuxfoundation/kubernetes/cks", "现行（需持有效 CKA）", "2 小时 · 实操 · 67% 及格",
     "集群安装 15 · 集群强化 15 · 系统强化 10 · 微服务漏洞最小化 20 · 供应链安全 20 · 监控、日志与运行时安全 20", 50, False),
    ("红帽 RHCSA", "redhat/rhel/rhcsa", "EX200（RHEL 10）", "3 小时实操 · 70% 及格",
     "必备工具 / 软件管理 / 运行系统 / 本地存储 / 文件系统 / 部署配置与维护 / 用户与群组 / 基本联网 / 安全（SELinux、firewalld）九域均分 11.1", 40, True),
    ("红帽 RHCE", "redhat/rhel/rhce", "EX294（Ansible 自动化）", "4 小时实操 · 70% 及格；2026-05-11 起五领域五层级",
     "Ansible 核心组件 / ansible.cfg 与 navigator / 清单 / Playbook / 变量条件与错误处理 / 角色与内容集 / 模板 / Vault / 自动化 RHCSA 任务 / Git / VS Code 共 11 条均分 9.1", 40, True),
    ("红帽 RHCA", "redhat/rhel/rhca", "5 门组合（2026-05-11 新框架）", "5 门实操（管理员 / 开发 1 + 工程师 1 + 专家 3）",
     "企业 Linux 20 · Ansible 自动化 20 · OpenShift 20 · 云原生应用 20 · AI 20", 50, True),
]

# HCIA-Datacom 的 24 个末级知识点（8 域 / 100 题，与文档表 17、原型图一致）
HCIA_NODES = {
    "D1": [
        ("数通网络概述与分层模型", "网络的定义、组成与分类\nOSI 参考模型与 TCP/IP 模型的层次划分\n各层典型设备与协议", 4),
        ("网络设备与接口基础", "路由器、交换机、防火墙等设备的作用\n设备接口类型与线缆介质\n设备登录与管理方式", 3),
        ("网络协议与传输介质", "常用网络协议与端口号\n双绞线、光纤等传输介质特性\n网络拓扑结构", 3),
    ],
    "D2": [
        ("以太网帧与 MAC 地址", "以太网帧结构与 MAC 地址\n单播、广播、组播\n冲突域与广播域", 6),
        ("交换机工作原理与 VLAN", "交换机 MAC 地址表学习与转发\nVLAN 划分与端口类型（Access / Trunk）\nVLAN 间通信", 5),
        ("生成树协议 STP / RSTP", "STP 工作原理与根桥选举\nRSTP 快速收敛机制\n边缘端口与保护机制", 5),
        ("链路聚合与端口安全", "链路聚合模式与负载分担\n端口隔离与端口安全\n风暴控制与流量抑制", 4),
    ],
    "D3": [
        ("IPv4 地址与子网划分", "IPv4 地址分类与私有地址\n子网掩码与 CIDR 计算\nVLSM 与地址规划", 6),
        ("IP 路由基础与静态路由", "路由表与最长匹配原则\n静态路由与默认路由\n路由引入与路由汇总", 5),
        ("OSPF 路由协议", "OSPF 邻居建立与区域划分\nRouter-LSA / Network-LSA\nDR / BDR 选举与开销计算\n默认路由下发与认证", 8),
        ("IPv6 地址与配置", "IPv6 地址类型与格式\nNDP 与无状态地址自动配置\nIPv6 静态路由与 OSPFv3", 4),
        ("ICMP 与 DHCP", "ICMP 差错报文与常用工具\nDHCP 报文交互与 DORA 过程", 2),
    ],
    "D4": [
        ("ACL 访问控制列表", "基本 ACL 与高级 ACL\nACL 匹配顺序与通配符掩码\nACL 在接口上的应用方向", 5),
        ("AAA 与用户管理", "AAA 架构与认证授权计费\n本地用户与权限级别\nTelnet / SSH 登录配置", 4),
        ("NAT 地址转换", "静态 NAT 与动态 NAT\nNAT Server 与 Easy IP\nNAT 排障要点", 4),
        ("DHCP 与 DNS 服务", "DHCP 地址池与选项配置\nDNS 解析与中继", 2),
    ],
    "D5": [
        ("数据中心网络架构与虚拟化", "传统数据中心与云数据中心网络架构\nSpine-Leaf 架构特点\n网络虚拟化基础（VXLAN、vSwitch）", 5),
    ],
    "D6": [
        ("WLAN 原理与组网", "802.11 标准与频段\nWLAN 组网架构（AC、AP、STA）\nCAPWAP 隧道与 AP 上线", 4),
        ("AP 上线与配置", "AP 认证与上线过程\nSSID 与 VAP 配置\n射频调优基础", 3),
        ("WLAN 安全与漫游", "WPA2 / WPA3 加密机制\n802.1X 认证\n漫游与负载均衡", 3),
    ],
    "D7": [
        ("网络设备管理与备份", "设备文件系统与配置文件\n软件升级与补丁\n日志与 NTP 时间同步", 4),
        ("常用排障工具与方法", "ping、tracert、display 系列命令\n分层排障思路\n故障信息收集", 3),
        ("典型网络故障处理", "物理层与链路故障\n路由与互通故障\nVLAN 与 DHCP 故障", 3),
    ],
    "D8": [
        ("园区网典型组网与方案", "典型园区网分层架构\n接入层与汇聚层设计\nVLAN 规划与路由方案", 5),
    ],
}


def split_int(total: int, weights: list[float]) -> list[int]:
    """最大余数法：按权重把整数 total 拆给各权重，结果之和严格等于 total。"""
    wsum = sum(weights) or 1
    raw = [total * w / wsum for w in weights]
    base = [int(math.floor(v)) for v in raw]
    rest = total - sum(base)
    order = sorted(range(len(weights)), key=lambda i: (raw[i] - base[i], -i), reverse=True)
    for i in order[:rest]:
        base[i] += 1
    return base


def parse_spec(path: str, text: str) -> list[dict]:
    """把文档表 6 的「知识域」字符串解析成 [{name, weight}]；含多卷/换版口径。"""
    if path.startswith("cisco/ccie/"):
        text = "架构设计 50 · 部署、运维与优化 50"
    if path == "huawei/datacom/hcie":
        text = "园区网络规划与部署 45.5 · 广域承载 29.5 · 网络自动化 10.5 · 网络智能运维 14.5"
    if path == "redhat/rhel/rhcsa":
        names = ["必备工具", "软件管理", "运行系统", "本地存储", "文件系统",
                 "部署配置与维护", "用户与群组", "基本联网", "安全（SELinux、firewalld）"]
        weights = [11.1] * 8 + [11.2]
        return [{"name": n, "weight": w} for n, w in zip(names, weights)]
    if path == "redhat/rhel/rhce":
        names = ["Ansible 核心组件", "ansible.cfg 与 navigator", "清单", "Playbook",
                 "变量条件与错误处理", "角色与内容集", "模板", "Vault",
                 "自动化 RHCSA 任务", "Git", "VS Code"]
        weights = [9.1] * 10 + [9.0]
        return [{"name": n, "weight": w} for n, w in zip(names, weights)]

    parts = [p.strip() for p in text.split("<br>") if p.strip()]
    if len(parts) > 1:
        prefixes = []
        for p in parts:
            m = re.match(r"^([A-Za-z0-9.\-]+)：", p)
            prefixes.append(m.group(1) if m else "")
        # 旧 → 新版：取现行版本（在 2026-12-15 核对日已生效的新版）
        if any(pre.startswith(("C0", "v")) for pre in prefixes):
            pick = {
                "aws/solutions-architect/professional": "C03",
                "aws/security": "C03",
                "aws/machine-learning": "C02",
                "cisco/ccna": "v1.1",
            }[path]
            keep = next(p for p, pre in zip(parts, prefixes) if pre == pick)
            return _parse_pairs(keep.split("：", 1)[1])
        # 两门笔试：按 50:50 折算到同一套站内大纲
        out = []
        for p, pre in zip(parts, prefixes):
            body = p.split("：", 1)[1]
            for item in _parse_pairs(body):
                out.append({"name": f"{pre} · {item['name']}", "weight": round(item["weight"] * 0.5, 2)})
        return out
    return _parse_pairs(parts[0])


def _parse_pairs(text: str) -> list[dict]:
    out = []
    for item in text.split(" · "):
        item = item.strip()
        if not item:
            continue
        name, weight = item.rsplit(" ", 1)
        weight = float(weight)
        out.append({"name": name.strip(), "weight": weight})
    return out


def build_nodes(path: str, domains: list[dict], total: int) -> list[dict]:
    """按域权重分域题量，再拆到末级知识点；HCIA-Datacom 使用显式知识点。"""
    domain_quotas = split_int(total, [d["weight"] for d in domains])
    for d, q in zip(domains, domain_quotas):
        d["quota"] = q
    result = []
    for idx, domain in enumerate(domains, start=1):
        domain["code"] = f"D{idx}"
        quota = domain["quota"]
        nodes = []
        if path == "huawei/datacom/hcia":
            for seq, (name, points, node_quota) in enumerate(HCIA_NODES[domain["code"]], start=1):
                nodes.append({
                    "code": f"{domain['code']}-{seq:02d}", "name": name,
                    "points": points, "quota": node_quota,
                })
        elif quota >= 2:
            q1 = max(1, int(Decimal(quota) * Decimal("0.55").quantize(Decimal("1"), rounding=ROUND_HALF_UP)))
            q1 = min(q1, quota - 1)
            nodes.append({
                "code": f"{domain['code']}-01", "name": f"{domain['name']}基础与概念",
                "points": "核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型",
                "quota": q1,
            })
            nodes.append({
                "code": f"{domain['code']}-02", "name": f"{domain['name']}应用与排障",
                "points": "典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项",
                "quota": quota - q1,
            })
        else:
            nodes.append({
                "code": f"{domain['code']}-01", "name": domain["name"],
                "points": "核心概念与原理\n典型应用与配置\n常见问题与排障",
                "quota": quota,
            })
        domain["nodes"] = nodes
        result.extend(nodes)
    return result


def main() -> None:
    syllabi = []
    for name, path, code_text, form, spec, quota, is_b in ROWS:
        exam_code, version, duration, ratio, level = META[path]
        assert not is_b or level == "B", f"{path} 来源等级应为 B"
        domains = parse_spec(path, spec)
        weight_sum = sum(d["weight"] for d in domains)
        assert abs(weight_sum - 100) <= 0.01, f"{path} 权重合计 {weight_sum}"
        nodes = build_nodes(path, domains, quota)
        node_quota = sum(n["quota"] for n in nodes)
        assert node_quota == quota, f"{path} 节点配额 {node_quota} != {quota}"
        single, multiple = split_int(quota, [7, 3])
        pass_score = int((Decimal(quota) * Decimal(str(ratio))).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        vendor = path.split("/")[0]
        notes = ""
        if level == "B":
            notes = "官方未公布权重，按目标域条目均分（站内口径）；站内配额为站内设定，不代表官方题量。"
        if path == "huawei/datacom/hcie":
            notes = "官方权重为区间：园区 43–48%、广域 25–34%、自动化 10–11%、智能运维 13–16%，此处取区间中值录入。"
        if path.startswith("cisco/ccie/"):
            notes = "CCIE 笔试范围同对应核心考试，实验部分按设计 / 部署 50:50 计权重。"
        if path.startswith("huawei/datacom/hcip") or path.startswith("huawei/security/hcip"):
            notes = "双科笔试按两门各占 50% 折算到同一套站内大纲。"
        syllabi.append({
            "path": path,
            "cert_name": name,
            "exam_code": exam_code,
            "version": version,
            "source_level": level,
            "source_url": SOURCE_URLS[vendor],
            "duration_minutes": duration,
            "total_questions": quota,
            "single_count": single,
            "multiple_count": multiple,
            "pass_score": pass_score,
            "checked_at": CHECKED_AT,
            "notes": notes,
            "domains": domains,
        })

    lines = [
        "# -*- coding: utf-8 -*-",
        '"""认证题库网 v1.2 考纲种子数据（由 tools/gen_syllabus_seed.py 生成，勿手改）。',
        "",
        "覆盖 40 个认证：阿里云 5、华为 12、AWS 8、思科 9、Linux 基金会 3、红帽 3。",
        "核对日期 2026-12-15；来源等级 A=官方大纲 / B=官方目标条目整理（无公开权重）。",
        "站内配额合计 2,985 题；站内满分 = 配额题量，及格分 = 配额 × 官方及格比例（四舍五入）。",
        '"""',
        "",
        "SYLLABI = [",
    ]
    for item in syllabi:
        lines.append("    {")
        for key in ("path", "cert_name", "exam_code", "version", "source_level",
                    "source_url", "duration_minutes", "total_questions", "single_count",
                    "multiple_count", "pass_score", "checked_at", "notes"):
            lines.append(f"        {key!r}: {item[key]!r},")
        lines.append("        'domains': [")
        for d in item["domains"]:
            lines.append("            {'code': %r, 'name': %r, 'weight': %r, 'quota': %r, 'nodes': [" % (
                d["code"], d["name"], d["weight"], d["quota"]))
            for n in d["nodes"]:
                lines.append("                {'code': %r, 'name': %r, 'points': %r, 'quota': %r}," % (
                    n["code"], n["name"], n["points"], n["quota"]))
            lines.append("            ]},")
        lines.append("        ],")
        lines.append("    },")
    lines.append("]")
    lines.append("")
    OUT.write_text("\n".join(lines), encoding="utf-8")

    total_quota = sum(s["total_questions"] for s in syllabi)
    total_domains = sum(len(s["domains"]) for s in syllabi)
    total_nodes = sum(len(d["nodes"]) for s in syllabi for d in s["domains"])
    print(f"written {OUT.name}: certs={len(syllabi)} quota={total_quota} domains={total_domains} nodes={total_nodes}")


if __name__ == "__main__":
    main()
