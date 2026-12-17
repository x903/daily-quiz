"""按大纲知识域生成题库的事实库。

事实条目为 4 元组: (tag, true_stmt, false_stmt, why)
- tag: 主题标签，用于题干措辞
- true_stmt: 经过核对的正确陈述
- false_stmt: 与该陈述对应的典型错误说法
- why: 解析要点

生成器基于成对的正确/错误陈述派生单选（选正确 / 选错误）、多选（选所有正确项）、
判断式单选三类题目，保证答案可判定、解析可追溯。
"""

import re

from . import themes

THEMES: dict[str, list[tuple[str, str, str, str]]] = themes.THEMES

# 关键词 -> 主题。按命中数打分，取分数最高的主题；命中并列时按出现顺序。
_KEYWORD_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("ospf", ("ospf",)),
    ("isis", ("is-is", "isis")),
    ("bgp", ("bgp",)),
    ("mpls", ("mpls", "sr-mpls", "segment routing")),
    ("ipv6", ("ipv6",)),
    ("multicast", ("组播", "multicast", "pim", "igmp")),
    ("wlan", ("wlan", "无线", "wi-fi")),
    ("ethernet", ("以太网", "交换", "vlan", "stp", "链路聚合")),
    ("routing", ("路由基础", "智能路由", "路由与流量控制", "静态路由", "路由表", "igp")),
    ("network_security", ("网络安全", "安全概念", "威胁防范", "攻击防御", "入侵防御", "漏洞", "攻防", "应急响应")),
    ("firewall", ("防火墙", "安全策略", "内容过滤", "nac")),
    ("nat_vpn", ("nat", "vpn", "ipsec", "ssl vpn", "双机热备", "高可用")),
    ("network_ops", ("网络运维", "排障", "运维分析", "割接", "服务与管理", "设备管理")),
    ("networking_basics", ("网络基础", "ip 技术", "ip技术", "ip 连接", "ip 服务", "园区组网", "园区网络", "广域承载", "数据中心网络", "网络接入")),
    ("wireless_lan", ("wlan",)),
    ("automation", ("自动化", "可编程", "网络智能运维", "ai")),
    ("virtualization", ("虚拟化", "fusioncompute", "服务器")),
    ("vdi", ("桌面云", "fusionaccess")),
    ("cloud_storage", ("云存储", "对象存储", "oss", "s3", "块存储", "文件存储")),
    ("storage_tech", ("存储基础", "存储技术", "智能存储", "传统数据中心存储", "存储趋势", "存储", "文件系统", "本地存储")),
    ("datacenter", ("数据中心", "云数据中心", "规划部署", "视频云", "备份", "容灾", "迁移")),
    ("database", ("数据库", "rds", "polardb", "polar db", "nosql")),
    ("cloud_network", ("云网络", "复杂云网络", "专有网络", "vpc", "负载均衡", "slb", "cdn", "联网", "内容分发")),
    ("cloud_compute", ("计算", "ecs", "弹性计算", "云服务器", "服务器")),
    ("load_balance", ("负载均衡", "slb", "clb")),
    ("iam", ("iam", "身份", "用户管理", "权限", "pki", "加解密", "加密应用")),
    ("cloud_security", ("云安全", "安全与合规", "安全合规", "安全体系", "安全架构", "身份与合规")),
    ("ha_dr", ("高可用", "可靠性", "连续性", "灾备", "容灾", "可靠性")),
    ("monitoring", ("监控", "日志", "可观测", "运维", "事件响应", "检测")),
    ("cost", ("成本", "账单", "定价", "计费")),
    ("migration", ("迁移",)),
    ("containers", ("容器", "云原生", "openshift", "kubernetes", "k8s")),
    ("kubernetes", ("集群", "pod", "工作负载", "调度", "微服务")),
    ("devops_ci", ("devops", "sdlc", "部署", "交付", "sops", "sysops")),
    ("ansible", ("ansible", "playbook", "清单", "yaml")),
    ("linux", ("必备工具", "运行系统", "软件管理", "linux", "企业 linux", "操作系统")),
    ("linux_security", ("selinux", "firewalld", "系统强化", "集群强化", "供应链", "漏洞最小化")),
    ("git_tools", ("git", "vs code", "vscode")),
    ("bigdata", ("maxcompute", "dataworks", "大数据", "数据集成", "quick", "bi", "数据准备")),
    ("data_integration", ("数据集成", "etl")),
    ("bi", ("quick bi", "quickbi", "bi")),
    ("ai_llm", ("大模型", "llm", "提示词", "prompt", "检索增强", "rag", "微调", "agent", "多模态", "ai", "模型开发", "机器学习", "machine learning")),
    ("architecture", ("架构设计", "架构", "卓越运营", "云原生架构", "应用设计")),
    ("server", ("服务器", "主机")),
    ("os", ("操作系统", "linux")),
    ("cloud_basics", ("云计算", "云概念", "云核心技术", "基础", "概念", "服务", "业务", "创新", "安全基础")),
]

_VENDOR_DEFAULT = {
    "aliyun": "cloud_basics",
    "aws": "cloud_basics",
    "huawei": "networking_basics",
    "cisco": "networking_basics",
    "linuxfoundation": "kubernetes",
    "redhat": "linux",
}


def _norm(name: str) -> str:
    return re.sub(r"[\s·・\-_（）()]+", "", (name or "").lower())


def themes_for_domain(vendor: str, domain_name: str) -> list[str]:
    """按知识域名称匹配技术主题，返回按相关度排序的主题 key 列表。"""
    text = _norm(domain_name)
    scored: list[tuple[int, int, str]] = []
    for idx, (key, words) in enumerate(_KEYWORD_RULES):
        score = 0
        for w in words:
            if _norm(w) in text:
                score += 1
        if score:
            scored.append((score, -idx, key))
    if not scored:
        default = _VENDOR_DEFAULT.get(vendor, "cloud_basics")
        return [default] if default in THEMES else [next(iter(THEMES))]
    scored.sort(reverse=True)
    out = [k for _, _, k in scored]
    # 最多取 3 个主题，避免事实过杂
    return out[:3]


def facts_for_domain(vendor: str, domain_name: str) -> list[tuple[str, str, str, str]]:
    """返回该知识域可用的事实列表（去重且保序）。"""
    seen: set[str] = set()
    out: list[tuple[str, str, str, str]] = []
    for key in themes_for_domain(vendor, domain_name):
        for fact in THEMES.get(key, []):
            if fact[1] in seen:
                continue
            seen.add(fact[1])
            out.append(fact)
    if not out:
        key = _VENDOR_DEFAULT.get(vendor, "cloud_basics")
        out = list(THEMES.get(key, []))
    return out
