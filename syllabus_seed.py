# -*- coding: utf-8 -*-
"""认证题库网 v1.2 考纲种子数据（由 tools/gen_syllabus_seed.py 生成，勿手改）。

覆盖 40 个认证：阿里云 5、华为 12、AWS 8、思科 9、Linux 基金会 3、红帽 3。
核对日期 2026-12-15；来源等级 A=官方大纲 / B=官方目标条目整理（无公开权重）。
站内配额合计 2,985 题；站内满分 = 配额题量，及格分 = 配额 × 官方及格比例（四舍五入）。
"""

SYLLABI = [
    {
        'path': 'aliyun/aca',
        'cert_name': '阿里云 ACA 云计算',
        'exam_code': 'ACA',
        'version': '2026 新版',
        'source_level': 'A',
        'source_url': 'https://www.aliyun.com/certification',
        'duration_minutes': 60,
        'total_questions': 50,
        'single_count': 35,
        'multiple_count': 15,
        'pass_score': 40,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '云计算概念与基础', 'weight': 15.0, 'quota': 8, 'nodes': [
                {'code': 'D1-01', 'name': '云计算概念与基础基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D1-02', 'name': '云计算概念与基础应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '云核心技术与服务', 'weight': 40.0, 'quota': 20, 'nodes': [
                {'code': 'D2-01', 'name': '云核心技术与服务基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 19},
                {'code': 'D2-02', 'name': '云核心技术与服务应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '云上安全、身份与合规', 'weight': 15.0, 'quota': 7, 'nodes': [
                {'code': 'D3-01', 'name': '云上安全、身份与合规基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 6},
                {'code': 'D3-02', 'name': '云上安全、身份与合规应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '云上业务与 AI 创新', 'weight': 10.0, 'quota': 5, 'nodes': [
                {'code': 'D4-01', 'name': '云上业务与 AI 创新基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D4-02', 'name': '云上业务与 AI 创新应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '云成本、架构与迁移', 'weight': 20.0, 'quota': 10, 'nodes': [
                {'code': 'D5-01', 'name': '云成本、架构与迁移基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D5-02', 'name': '云成本、架构与迁移应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'aliyun/acp/cloud',
        'cert_name': '阿里云 ACP 云计算',
        'exam_code': 'ACP',
        'version': '新版',
        'source_level': 'A',
        'source_url': 'https://www.aliyun.com/certification',
        'duration_minutes': 120,
        'total_questions': 100,
        'single_count': 70,
        'multiple_count': 30,
        'pass_score': 80,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '基础云应用架构', 'weight': 35.0, 'quota': 35, 'nodes': [
                {'code': 'D1-01', 'name': '基础云应用架构基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 34},
                {'code': 'D1-02', 'name': '基础云应用架构应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '复杂云网络架构', 'weight': 25.0, 'quota': 25, 'nodes': [
                {'code': 'D2-01', 'name': '复杂云网络架构基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 24},
                {'code': 'D2-02', 'name': '复杂云网络架构应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '云上高可用高性能架构', 'weight': 25.0, 'quota': 25, 'nodes': [
                {'code': 'D3-01', 'name': '云上高可用高性能架构基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 24},
                {'code': 'D3-02', 'name': '云上高可用高性能架构应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '云上安全体系架构', 'weight': 15.0, 'quota': 15, 'nodes': [
                {'code': 'D4-01', 'name': '云上安全体系架构基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 14},
                {'code': 'D4-02', 'name': '云上安全体系架构应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'aliyun/acp/llm',
        'cert_name': '阿里云 ACP 大模型',
        'exam_code': 'ACP',
        'version': '现行',
        'source_level': 'A',
        'source_url': 'https://www.aliyun.com/certification',
        'duration_minutes': 120,
        'total_questions': 75,
        'single_count': 53,
        'multiple_count': 22,
        'pass_score': 60,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '应用开发', 'weight': 17.0, 'quota': 13, 'nodes': [
                {'code': 'D1-01', 'name': '应用开发基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 12},
                {'code': 'D1-02', 'name': '应用开发应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '提示词工程', 'weight': 15.0, 'quota': 11, 'nodes': [
                {'code': 'D2-01', 'name': '提示词工程基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 10},
                {'code': 'D2-02', 'name': '提示词工程应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '检索增强', 'weight': 20.0, 'quota': 15, 'nodes': [
                {'code': 'D3-01', 'name': '检索增强基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 14},
                {'code': 'D3-02', 'name': '检索增强应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '微调', 'weight': 16.0, 'quota': 12, 'nodes': [
                {'code': 'D4-01', 'name': '微调基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D4-02', 'name': '微调应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '多 Agent 及多模态', 'weight': 16.0, 'quota': 12, 'nodes': [
                {'code': 'D5-01', 'name': '多 Agent 及多模态基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D5-02', 'name': '多 Agent 及多模态应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D6', 'name': '生产环境应用实践', 'weight': 16.0, 'quota': 12, 'nodes': [
                {'code': 'D6-01', 'name': '生产环境应用实践基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D6-02', 'name': '生产环境应用实践应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'aliyun/acp/bigdata',
        'cert_name': '阿里云 ACP 大数据',
        'exam_code': 'ACP',
        'version': '现行',
        'source_level': 'A',
        'source_url': 'https://www.aliyun.com/certification',
        'duration_minutes': 120,
        'total_questions': 100,
        'single_count': 70,
        'multiple_count': 30,
        'pass_score': 80,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': 'MaxCompute', 'weight': 55.0, 'quota': 55, 'nodes': [
                {'code': 'D1-01', 'name': 'MaxCompute基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 54},
                {'code': 'D1-02', 'name': 'MaxCompute应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': 'DataWorks', 'weight': 20.0, 'quota': 20, 'nodes': [
                {'code': 'D2-01', 'name': 'DataWorks基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 19},
                {'code': 'D2-02', 'name': 'DataWorks应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '数据集成', 'weight': 10.0, 'quota': 10, 'nodes': [
                {'code': 'D3-01', 'name': '数据集成基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D3-02', 'name': '数据集成应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': 'Quick BI', 'weight': 5.0, 'quota': 5, 'nodes': [
                {'code': 'D4-01', 'name': 'Quick BI基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D4-02', 'name': 'Quick BI应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': 'PAI', 'weight': 5.0, 'quota': 5, 'nodes': [
                {'code': 'D5-01', 'name': 'PAI基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D5-02', 'name': 'PAI应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D6', 'name': '其他云产品配合', 'weight': 5.0, 'quota': 5, 'nodes': [
                {'code': 'D6-01', 'name': '其他云产品配合基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D6-02', 'name': '其他云产品配合应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'aliyun/ace/architect',
        'cert_name': '阿里云 ACE 云计算架构师',
        'exam_code': 'ACE',
        'version': '现行',
        'source_level': 'A',
        'source_url': 'https://www.aliyun.com/certification',
        'duration_minutes': 120,
        'total_questions': 100,
        'single_count': 70,
        'multiple_count': 30,
        'pass_score': 80,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '架构设计', 'weight': 15.0, 'quota': 15, 'nodes': [
                {'code': 'D1-01', 'name': '架构设计基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 14},
                {'code': 'D1-02', 'name': '架构设计应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '计算', 'weight': 12.0, 'quota': 12, 'nodes': [
                {'code': 'D2-01', 'name': '计算基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D2-02', 'name': '计算应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '存储', 'weight': 5.0, 'quota': 5, 'nodes': [
                {'code': 'D3-01', 'name': '存储基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D3-02', 'name': '存储应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '数据库', 'weight': 15.0, 'quota': 15, 'nodes': [
                {'code': 'D4-01', 'name': '数据库基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 14},
                {'code': 'D4-02', 'name': '数据库应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '网络', 'weight': 12.0, 'quota': 12, 'nodes': [
                {'code': 'D5-01', 'name': '网络基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D5-02', 'name': '网络应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D6', 'name': '云原生容器', 'weight': 13.0, 'quota': 13, 'nodes': [
                {'code': 'D6-01', 'name': '云原生容器基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 12},
                {'code': 'D6-02', 'name': '云原生容器应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D7', 'name': '安全与合规', 'weight': 14.0, 'quota': 14, 'nodes': [
                {'code': 'D7-01', 'name': '安全与合规基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 13},
                {'code': 'D7-02', 'name': '安全与合规应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D8', 'name': '混合云', 'weight': 14.0, 'quota': 14, 'nodes': [
                {'code': 'D8-01', 'name': '混合云基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 13},
                {'code': 'D8-02', 'name': '混合云应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'huawei/datacom/hcia',
        'cert_name': '华为 HCIA-数通',
        'exam_code': 'H12-811',
        'version': 'V2.0',
        'source_level': 'A',
        'source_url': 'https://e.huawei.com/cn/talent/cert',
        'duration_minutes': 90,
        'total_questions': 100,
        'single_count': 70,
        'multiple_count': 30,
        'pass_score': 60,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '数通网络基础', 'weight': 10.0, 'quota': 10, 'nodes': [
                {'code': 'D1-01', 'name': '数通网络概述与分层模型', 'points': '网络的定义、组成与分类\nOSI 参考模型与 TCP/IP 模型的层次划分\n各层典型设备与协议', 'quota': 4},
                {'code': 'D1-02', 'name': '网络设备与接口基础', 'points': '路由器、交换机、防火墙等设备的作用\n设备接口类型与线缆介质\n设备登录与管理方式', 'quota': 3},
                {'code': 'D1-03', 'name': '网络协议与传输介质', 'points': '常用网络协议与端口号\n双绞线、光纤等传输介质特性\n网络拓扑结构', 'quota': 3},
            ]},
            {'code': 'D2', 'name': '以太网技术', 'weight': 20.0, 'quota': 20, 'nodes': [
                {'code': 'D2-01', 'name': '以太网帧与 MAC 地址', 'points': '以太网帧结构与 MAC 地址\n单播、广播、组播\n冲突域与广播域', 'quota': 6},
                {'code': 'D2-02', 'name': '交换机工作原理与 VLAN', 'points': '交换机 MAC 地址表学习与转发\nVLAN 划分与端口类型（Access / Trunk）\nVLAN 间通信', 'quota': 5},
                {'code': 'D2-03', 'name': '生成树协议 STP / RSTP', 'points': 'STP 工作原理与根桥选举\nRSTP 快速收敛机制\n边缘端口与保护机制', 'quota': 5},
                {'code': 'D2-04', 'name': '链路聚合与端口安全', 'points': '链路聚合模式与负载分担\n端口隔离与端口安全\n风暴控制与流量抑制', 'quota': 4},
            ]},
            {'code': 'D3', 'name': 'IP 技术', 'weight': 25.0, 'quota': 25, 'nodes': [
                {'code': 'D3-01', 'name': 'IPv4 地址与子网划分', 'points': 'IPv4 地址分类与私有地址\n子网掩码与 CIDR 计算\nVLSM 与地址规划', 'quota': 6},
                {'code': 'D3-02', 'name': 'IP 路由基础与静态路由', 'points': '路由表与最长匹配原则\n静态路由与默认路由\n路由引入与路由汇总', 'quota': 5},
                {'code': 'D3-03', 'name': 'OSPF 路由协议', 'points': 'OSPF 邻居建立与区域划分\nRouter-LSA / Network-LSA\nDR / BDR 选举与开销计算\n默认路由下发与认证', 'quota': 8},
                {'code': 'D3-04', 'name': 'IPv6 地址与配置', 'points': 'IPv6 地址类型与格式\nNDP 与无状态地址自动配置\nIPv6 静态路由与 OSPFv3', 'quota': 4},
                {'code': 'D3-05', 'name': 'ICMP 与 DHCP', 'points': 'ICMP 差错报文与常用工具\nDHCP 报文交互与 DORA 过程', 'quota': 2},
            ]},
            {'code': 'D4', 'name': '网络安全与服务', 'weight': 15.0, 'quota': 15, 'nodes': [
                {'code': 'D4-01', 'name': 'ACL 访问控制列表', 'points': '基本 ACL 与高级 ACL\nACL 匹配顺序与通配符掩码\nACL 在接口上的应用方向', 'quota': 5},
                {'code': 'D4-02', 'name': 'AAA 与用户管理', 'points': 'AAA 架构与认证授权计费\n本地用户与权限级别\nTelnet / SSH 登录配置', 'quota': 4},
                {'code': 'D4-03', 'name': 'NAT 地址转换', 'points': '静态 NAT 与动态 NAT\nNAT Server 与 Easy IP\nNAT 排障要点', 'quota': 4},
                {'code': 'D4-04', 'name': 'DHCP 与 DNS 服务', 'points': 'DHCP 地址池与选项配置\nDNS 解析与中继', 'quota': 2},
            ]},
            {'code': 'D5', 'name': '数据中心网络基础', 'weight': 5.0, 'quota': 5, 'nodes': [
                {'code': 'D5-01', 'name': '数据中心网络架构与虚拟化', 'points': '传统数据中心与云数据中心网络架构\nSpine-Leaf 架构特点\n网络虚拟化基础（VXLAN、vSwitch）', 'quota': 5},
            ]},
            {'code': 'D6', 'name': 'WLAN', 'weight': 10.0, 'quota': 10, 'nodes': [
                {'code': 'D6-01', 'name': 'WLAN 原理与组网', 'points': '802.11 标准与频段\nWLAN 组网架构（AC、AP、STA）\nCAPWAP 隧道与 AP 上线', 'quota': 4},
                {'code': 'D6-02', 'name': 'AP 上线与配置', 'points': 'AP 认证与上线过程\nSSID 与 VAP 配置\n射频调优基础', 'quota': 3},
                {'code': 'D6-03', 'name': 'WLAN 安全与漫游', 'points': 'WPA2 / WPA3 加密机制\n802.1X 认证\n漫游与负载均衡', 'quota': 3},
            ]},
            {'code': 'D7', 'name': '网络运维与排障', 'weight': 10.0, 'quota': 10, 'nodes': [
                {'code': 'D7-01', 'name': '网络设备管理与备份', 'points': '设备文件系统与配置文件\n软件升级与补丁\n日志与 NTP 时间同步', 'quota': 4},
                {'code': 'D7-02', 'name': '常用排障工具与方法', 'points': 'ping、tracert、display 系列命令\n分层排障思路\n故障信息收集', 'quota': 3},
                {'code': 'D7-03', 'name': '典型网络故障处理', 'points': '物理层与链路故障\n路由与互通故障\nVLAN 与 DHCP 故障', 'quota': 3},
            ]},
            {'code': 'D8', 'name': '园区组网', 'weight': 5.0, 'quota': 5, 'nodes': [
                {'code': 'D8-01', 'name': '园区网典型组网与方案', 'points': '典型园区网分层架构\n接入层与汇聚层设计\nVLAN 规划与路由方案', 'quota': 5},
            ]},
        ],
    },
    {
        'path': 'huawei/datacom/hcip',
        'cert_name': '华为 HCIP-数通',
        'exam_code': 'H12-821+H12-831',
        'version': '现行',
        'source_level': 'A',
        'source_url': 'https://e.huawei.com/cn/talent/cert',
        'duration_minutes': 90,
        'total_questions': 100,
        'single_count': 70,
        'multiple_count': 30,
        'pass_score': 60,
        'checked_at': '2026-12-15',
        'notes': '双科笔试按两门各占 50% 折算到同一套站内大纲。',
        'domains': [
            {'code': 'D1', 'name': 'H12-821 · 路由基础', 'weight': 1.5, 'quota': 2, 'nodes': [
                {'code': 'D1-01', 'name': 'H12-821 · 路由基础基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 1},
                {'code': 'D1-02', 'name': 'H12-821 · 路由基础应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': 'H12-821 · OSPF', 'weight': 8.0, 'quota': 8, 'nodes': [
                {'code': 'D2-01', 'name': 'H12-821 · OSPF基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D2-02', 'name': 'H12-821 · OSPF应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': 'H12-821 · IS-IS', 'weight': 4.0, 'quota': 4, 'nodes': [
                {'code': 'D3-01', 'name': 'H12-821 · IS-IS基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D3-02', 'name': 'H12-821 · IS-IS应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': 'H12-821 · BGP', 'weight': 8.5, 'quota': 9, 'nodes': [
                {'code': 'D4-01', 'name': 'H12-821 · BGP基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 8},
                {'code': 'D4-02', 'name': 'H12-821 · BGP应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': 'H12-821 · 路由与流量控制', 'weight': 5.0, 'quota': 5, 'nodes': [
                {'code': 'D5-01', 'name': 'H12-821 · 路由与流量控制基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D5-02', 'name': 'H12-821 · 路由与流量控制应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D6', 'name': 'H12-821 · 交换', 'weight': 3.5, 'quota': 4, 'nodes': [
                {'code': 'D6-01', 'name': 'H12-821 · 交换基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D6-02', 'name': 'H12-821 · 交换应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D7', 'name': 'H12-821 · 组播', 'weight': 4.5, 'quota': 5, 'nodes': [
                {'code': 'D7-01', 'name': 'H12-821 · 组播基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D7-02', 'name': 'H12-821 · 组播应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D8', 'name': 'H12-821 · IPv6', 'weight': 1.5, 'quota': 2, 'nodes': [
                {'code': 'D8-01', 'name': 'H12-821 · IPv6基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 1},
                {'code': 'D8-02', 'name': 'H12-821 · IPv6应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D9', 'name': 'H12-821 · 安全', 'weight': 4.5, 'quota': 4, 'nodes': [
                {'code': 'D9-01', 'name': 'H12-821 · 安全基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D9-02', 'name': 'H12-821 · 安全应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D10', 'name': 'H12-821 · 可靠性', 'weight': 4.0, 'quota': 4, 'nodes': [
                {'code': 'D10-01', 'name': 'H12-821 · 可靠性基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D10-02', 'name': 'H12-821 · 可靠性应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D11', 'name': 'H12-821 · 服务与管理', 'weight': 1.0, 'quota': 1, 'nodes': [
                {'code': 'D11-01', 'name': 'H12-821 · 服务与管理', 'points': '核心概念与原理\n典型应用与配置\n常见问题与排障', 'quota': 1},
            ]},
            {'code': 'D12', 'name': 'H12-821 · WLAN', 'weight': 3.0, 'quota': 3, 'nodes': [
                {'code': 'D12-01', 'name': 'H12-821 · WLAN基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 2},
                {'code': 'D12-02', 'name': 'H12-821 · WLAN应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D13', 'name': 'H12-821 · 网络解决方案', 'weight': 1.0, 'quota': 1, 'nodes': [
                {'code': 'D13-01', 'name': 'H12-821 · 网络解决方案', 'points': '核心概念与原理\n典型应用与配置\n常见问题与排障', 'quota': 1},
            ]},
            {'code': 'D14', 'name': 'H12-831 · IGP 高级', 'weight': 8.5, 'quota': 8, 'nodes': [
                {'code': 'D14-01', 'name': 'H12-831 · IGP 高级基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D14-02', 'name': 'H12-831 · IGP 高级应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D15', 'name': 'H12-831 · BGP 高级', 'weight': 5.0, 'quota': 5, 'nodes': [
                {'code': 'D15-01', 'name': 'H12-831 · BGP 高级基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D15-02', 'name': 'H12-831 · BGP 高级应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D16', 'name': 'H12-831 · IPv6 路由', 'weight': 10.0, 'quota': 10, 'nodes': [
                {'code': 'D16-01', 'name': 'H12-831 · IPv6 路由基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D16-02', 'name': 'H12-831 · IPv6 路由应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D17', 'name': 'H12-831 · 以太网高级', 'weight': 5.0, 'quota': 5, 'nodes': [
                {'code': 'D17-01', 'name': 'H12-831 · 以太网高级基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D17-02', 'name': 'H12-831 · 以太网高级应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D18', 'name': 'H12-831 · MPLS', 'weight': 9.5, 'quota': 9, 'nodes': [
                {'code': 'D18-01', 'name': 'H12-831 · MPLS基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 8},
                {'code': 'D18-02', 'name': 'H12-831 · MPLS应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D19', 'name': 'H12-831 · 网络运维', 'weight': 3.5, 'quota': 3, 'nodes': [
                {'code': 'D19-01', 'name': 'H12-831 · 网络运维基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 2},
                {'code': 'D19-02', 'name': 'H12-831 · 网络运维应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D20', 'name': 'H12-831 · 排障', 'weight': 5.0, 'quota': 5, 'nodes': [
                {'code': 'D20-01', 'name': 'H12-831 · 排障基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D20-02', 'name': 'H12-831 · 排障应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D21', 'name': 'H12-831 · 割接', 'weight': 3.5, 'quota': 3, 'nodes': [
                {'code': 'D21-01', 'name': 'H12-831 · 割接基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 2},
                {'code': 'D21-02', 'name': 'H12-831 · 割接应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'huawei/datacom/hcie',
        'cert_name': '华为 HCIE-数通',
        'exam_code': 'H12-891+H12-892',
        'version': 'V2.0',
        'source_level': 'A',
        'source_url': 'https://e.huawei.com/cn/talent/cert',
        'duration_minutes': 90,
        'total_questions': 100,
        'single_count': 70,
        'multiple_count': 30,
        'pass_score': 60,
        'checked_at': '2026-12-15',
        'notes': '官方权重为区间：园区 43–48%、广域 25–34%、自动化 10–11%、智能运维 13–16%，此处取区间中值录入。',
        'domains': [
            {'code': 'D1', 'name': '园区网络规划与部署', 'weight': 45.5, 'quota': 46, 'nodes': [
                {'code': 'D1-01', 'name': '园区网络规划与部署基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 45},
                {'code': 'D1-02', 'name': '园区网络规划与部署应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '广域承载', 'weight': 29.5, 'quota': 30, 'nodes': [
                {'code': 'D2-01', 'name': '广域承载基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 29},
                {'code': 'D2-02', 'name': '广域承载应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '网络自动化', 'weight': 10.5, 'quota': 10, 'nodes': [
                {'code': 'D3-01', 'name': '网络自动化基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D3-02', 'name': '网络自动化应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '网络智能运维', 'weight': 14.5, 'quota': 14, 'nodes': [
                {'code': 'D4-01', 'name': '网络智能运维基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 13},
                {'code': 'D4-02', 'name': '网络智能运维应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'huawei/cloud/hcia',
        'cert_name': '华为 HCIA-云计算',
        'exam_code': 'H13-511',
        'version': 'V5.5',
        'source_level': 'A',
        'source_url': 'https://e.huawei.com/cn/talent/cert',
        'duration_minutes': 90,
        'total_questions': 80,
        'single_count': 56,
        'multiple_count': 24,
        'pass_score': 48,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '云计算概述', 'weight': 5.0, 'quota': 4, 'nodes': [
                {'code': 'D1-01', 'name': '云计算概述基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D1-02', 'name': '云计算概述应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '服务器', 'weight': 2.0, 'quota': 2, 'nodes': [
                {'code': 'D2-01', 'name': '服务器基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 1},
                {'code': 'D2-02', 'name': '服务器应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '存储', 'weight': 5.0, 'quota': 4, 'nodes': [
                {'code': 'D3-01', 'name': '存储基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D3-02', 'name': '存储应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '网络', 'weight': 10.0, 'quota': 8, 'nodes': [
                {'code': 'D4-01', 'name': '网络基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D4-02', 'name': '网络应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '操作系统', 'weight': 4.0, 'quota': 3, 'nodes': [
                {'code': 'D5-01', 'name': '操作系统基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 2},
                {'code': 'D5-02', 'name': '操作系统应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D6', 'name': '虚拟化介绍', 'weight': 4.0, 'quota': 3, 'nodes': [
                {'code': 'D6-01', 'name': '虚拟化介绍基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 2},
                {'code': 'D6-02', 'name': '虚拟化介绍应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D7', 'name': '华为虚拟化平台', 'weight': 6.0, 'quota': 5, 'nodes': [
                {'code': 'D7-01', 'name': '华为虚拟化平台基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D7-02', 'name': '华为虚拟化平台应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D8', 'name': '管理与使用', 'weight': 25.0, 'quota': 20, 'nodes': [
                {'code': 'D8-01', 'name': '管理与使用基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 19},
                {'code': 'D8-02', 'name': '管理与使用应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D9', 'name': '桌面云概述', 'weight': 5.0, 'quota': 4, 'nodes': [
                {'code': 'D9-01', 'name': '桌面云概述基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D9-02', 'name': '桌面云概述应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D10', 'name': '规划部署', 'weight': 8.0, 'quota': 6, 'nodes': [
                {'code': 'D10-01', 'name': '规划部署基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 5},
                {'code': 'D10-02', 'name': '规划部署应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D11', 'name': '业务发放', 'weight': 17.0, 'quota': 14, 'nodes': [
                {'code': 'D11-01', 'name': '业务发放基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 13},
                {'code': 'D11-02', 'name': '业务发放应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D12', 'name': '特性管理', 'weight': 5.0, 'quota': 4, 'nodes': [
                {'code': 'D12-01', 'name': '特性管理基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D12-02', 'name': '特性管理应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D13', 'name': '趋势', 'weight': 4.0, 'quota': 3, 'nodes': [
                {'code': 'D13-01', 'name': '趋势基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 2},
                {'code': 'D13-02', 'name': '趋势应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'huawei/cloud/hcip',
        'cert_name': '华为 HCIP-云计算',
        'exam_code': 'H13-527',
        'version': 'V4.0',
        'source_level': 'A',
        'source_url': 'https://e.huawei.com/cn/talent/cert',
        'duration_minutes': 90,
        'total_questions': 80,
        'single_count': 56,
        'multiple_count': 24,
        'pass_score': 48,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': 'FusionCompute', 'weight': 40.0, 'quota': 32, 'nodes': [
                {'code': 'D1-01', 'name': 'FusionCompute基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 31},
                {'code': 'D1-02', 'name': 'FusionCompute应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': 'FusionAccess', 'weight': 60.0, 'quota': 48, 'nodes': [
                {'code': 'D2-01', 'name': 'FusionAccess基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 47},
                {'code': 'D2-02', 'name': 'FusionAccess应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'huawei/cloud/hcie',
        'cert_name': '华为 HCIE-云计算',
        'exam_code': 'H13-531+H13-536',
        'version': 'V3.5',
        'source_level': 'A',
        'source_url': 'https://e.huawei.com/cn/talent/cert',
        'duration_minutes': 90,
        'total_questions': 80,
        'single_count': 56,
        'multiple_count': 24,
        'pass_score': 48,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '架构及高阶服务', 'weight': 5.0, 'quota': 4, 'nodes': [
                {'code': 'D1-01', 'name': '架构及高阶服务基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D1-02', 'name': '架构及高阶服务应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '规划', 'weight': 8.0, 'quota': 6, 'nodes': [
                {'code': 'D2-01', 'name': '规划基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 5},
                {'code': 'D2-02', 'name': '规划应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '部署', 'weight': 7.0, 'quota': 6, 'nodes': [
                {'code': 'D3-01', 'name': '部署基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 5},
                {'code': 'D3-02', 'name': '部署应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '运维', 'weight': 13.0, 'quota': 10, 'nodes': [
                {'code': 'D4-01', 'name': '运维基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D4-02', 'name': '运维应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '迁移', 'weight': 7.0, 'quota': 6, 'nodes': [
                {'code': 'D5-01', 'name': '迁移基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 5},
                {'code': 'D5-02', 'name': '迁移应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D6', 'name': '云原生', 'weight': 33.0, 'quota': 26, 'nodes': [
                {'code': 'D6-01', 'name': '云原生基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 25},
                {'code': 'D6-02', 'name': '云原生应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D7', 'name': '灾备', 'weight': 7.0, 'quota': 6, 'nodes': [
                {'code': 'D7-01', 'name': '灾备基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 5},
                {'code': 'D7-02', 'name': '灾备应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D8', 'name': '安全', 'weight': 20.0, 'quota': 16, 'nodes': [
                {'code': 'D8-01', 'name': '安全基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 15},
                {'code': 'D8-02', 'name': '安全应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'huawei/security/hcia',
        'cert_name': '华为 HCIA-安全',
        'exam_code': 'H12-711',
        'version': 'V4.0',
        'source_level': 'A',
        'source_url': 'https://e.huawei.com/cn/talent/cert',
        'duration_minutes': 90,
        'total_questions': 80,
        'single_count': 56,
        'multiple_count': 24,
        'pass_score': 48,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '网络安全概念', 'weight': 5.0, 'quota': 4, 'nodes': [
                {'code': 'D1-01', 'name': '网络安全概念基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D1-02', 'name': '网络安全概念应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '网络基础', 'weight': 10.0, 'quota': 8, 'nodes': [
                {'code': 'D2-01', 'name': '网络基础基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D2-02', 'name': '网络基础应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '威胁防范', 'weight': 5.0, 'quota': 4, 'nodes': [
                {'code': 'D3-01', 'name': '威胁防范基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D3-02', 'name': '威胁防范应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '防火墙安全策略', 'weight': 10.0, 'quota': 8, 'nodes': [
                {'code': 'D4-01', 'name': '防火墙安全策略基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D4-02', 'name': '防火墙安全策略应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': 'NAT', 'weight': 10.0, 'quota': 8, 'nodes': [
                {'code': 'D5-01', 'name': 'NAT基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D5-02', 'name': 'NAT应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D6', 'name': '双机热备', 'weight': 10.0, 'quota': 8, 'nodes': [
                {'code': 'D6-01', 'name': '双机热备基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D6-02', 'name': '双机热备应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D7', 'name': '用户管理', 'weight': 10.0, 'quota': 8, 'nodes': [
                {'code': 'D7-01', 'name': '用户管理基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D7-02', 'name': '用户管理应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D8', 'name': '入侵防御', 'weight': 10.0, 'quota': 8, 'nodes': [
                {'code': 'D8-01', 'name': '入侵防御基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D8-02', 'name': '入侵防御应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D9', 'name': '加解密', 'weight': 10.0, 'quota': 8, 'nodes': [
                {'code': 'D9-01', 'name': '加解密基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D9-02', 'name': '加解密应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D10', 'name': 'PKI', 'weight': 5.0, 'quota': 4, 'nodes': [
                {'code': 'D10-01', 'name': 'PKI基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D10-02', 'name': 'PKI应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D11', 'name': '加密应用', 'weight': 15.0, 'quota': 12, 'nodes': [
                {'code': 'D11-01', 'name': '加密应用基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D11-02', 'name': '加密应用应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'huawei/security/hcip',
        'cert_name': '华为 HCIP-安全',
        'exam_code': 'H12-721+H12-725',
        'version': '现行',
        'source_level': 'A',
        'source_url': 'https://e.huawei.com/cn/talent/cert',
        'duration_minutes': 90,
        'total_questions': 80,
        'single_count': 56,
        'multiple_count': 24,
        'pass_score': 48,
        'checked_at': '2026-12-15',
        'notes': '双科笔试按两门各占 50% 折算到同一套站内大纲。',
        'domains': [
            {'code': 'D1', 'name': 'H12-721 · 设备管理', 'weight': 7.0, 'quota': 6, 'nodes': [
                {'code': 'D1-01', 'name': 'H12-721 · 设备管理基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 5},
                {'code': 'D1-02', 'name': 'H12-721 · 设备管理应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': 'H12-721 · 智能路由', 'weight': 6.5, 'quota': 5, 'nodes': [
                {'code': 'D2-01', 'name': 'H12-721 · 智能路由基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D2-02', 'name': 'H12-721 · 智能路由应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': 'H12-721 · SLB', 'weight': 3.5, 'quota': 3, 'nodes': [
                {'code': 'D3-01', 'name': 'H12-721 · SLB基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 2},
                {'code': 'D3-02', 'name': 'H12-721 · SLB应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': 'H12-721 · 高可用', 'weight': 6.5, 'quota': 5, 'nodes': [
                {'code': 'D4-01', 'name': 'H12-721 · 高可用基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D4-02', 'name': 'H12-721 · 高可用应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': 'H12-721 · VPN', 'weight': 18.5, 'quota': 15, 'nodes': [
                {'code': 'D5-01', 'name': 'H12-721 · VPN基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 14},
                {'code': 'D5-02', 'name': 'H12-721 · VPN应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D6', 'name': 'H12-721 · 带宽管理', 'weight': 4.0, 'quota': 3, 'nodes': [
                {'code': 'D6-01', 'name': 'H12-721 · 带宽管理基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 2},
                {'code': 'D6-02', 'name': 'H12-721 · 带宽管理应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D7', 'name': 'H12-721 · 虚拟系统', 'weight': 4.0, 'quota': 3, 'nodes': [
                {'code': 'D7-01', 'name': 'H12-721 · 虚拟系统基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 2},
                {'code': 'D7-02', 'name': 'H12-721 · 虚拟系统应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D8', 'name': 'H12-725 · 高可靠', 'weight': 3.5, 'quota': 3, 'nodes': [
                {'code': 'D8-01', 'name': 'H12-725 · 高可靠基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 2},
                {'code': 'D8-02', 'name': 'H12-725 · 高可靠应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D9', 'name': 'H12-725 · 流量管理', 'weight': 2.5, 'quota': 2, 'nodes': [
                {'code': 'D9-01', 'name': 'H12-725 · 流量管理基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 1},
                {'code': 'D9-02', 'name': 'H12-725 · 流量管理应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D10', 'name': 'H12-725 · 虚拟系统', 'weight': 3.0, 'quota': 2, 'nodes': [
                {'code': 'D10-01', 'name': 'H12-725 · 虚拟系统基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 1},
                {'code': 'D10-02', 'name': 'H12-725 · 虚拟系统应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D11', 'name': 'H12-725 · 智能选路', 'weight': 3.0, 'quota': 2, 'nodes': [
                {'code': 'D11-01', 'name': 'H12-725 · 智能选路基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 1},
                {'code': 'D11-02', 'name': 'H12-725 · 智能选路应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D12', 'name': 'H12-725 · IPSec VPN', 'weight': 6.5, 'quota': 5, 'nodes': [
                {'code': 'D12-01', 'name': 'H12-725 · IPSec VPN基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D12-02', 'name': 'H12-725 · IPSec VPN应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D13', 'name': 'H12-725 · SSL VPN', 'weight': 4.5, 'quota': 4, 'nodes': [
                {'code': 'D13-01', 'name': 'H12-725 · SSL VPN基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D13-02', 'name': 'H12-725 · SSL VPN应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D14', 'name': 'H12-725 · 攻击防御', 'weight': 6.0, 'quota': 5, 'nodes': [
                {'code': 'D14-01', 'name': 'H12-725 · 攻击防御基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D14-02', 'name': 'H12-725 · 攻击防御应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D15', 'name': 'H12-725 · 漏洞与渗透', 'weight': 5.0, 'quota': 4, 'nodes': [
                {'code': 'D15-01', 'name': 'H12-725 · 漏洞与渗透基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D15-02', 'name': 'H12-725 · 漏洞与渗透应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D16', 'name': 'H12-725 · 内容过滤', 'weight': 6.0, 'quota': 5, 'nodes': [
                {'code': 'D16-01', 'name': 'H12-725 · 内容过滤基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D16-02', 'name': 'H12-725 · 内容过滤应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D17', 'name': 'H12-725 · 应急响应', 'weight': 2.5, 'quota': 2, 'nodes': [
                {'code': 'D17-01', 'name': 'H12-725 · 应急响应基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 1},
                {'code': 'D17-02', 'name': 'H12-725 · 应急响应应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D18', 'name': 'H12-725 · NAC', 'weight': 7.5, 'quota': 6, 'nodes': [
                {'code': 'D18-01', 'name': 'H12-725 · NAC基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 5},
                {'code': 'D18-02', 'name': 'H12-725 · NAC应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'huawei/security/hcie',
        'cert_name': '华为 HCIE-安全',
        'exam_code': 'H12-731/732/733',
        'version': 'V2.0',
        'source_level': 'A',
        'source_url': 'https://e.huawei.com/cn/talent/cert',
        'duration_minutes': 90,
        'total_questions': 80,
        'single_count': 56,
        'multiple_count': 24,
        'pass_score': 48,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '安全管理', 'weight': 10.0, 'quota': 8, 'nodes': [
                {'code': 'D1-01', 'name': '安全管理基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D1-02', 'name': '安全管理应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '攻防', 'weight': 40.0, 'quota': 32, 'nodes': [
                {'code': 'D2-01', 'name': '攻防基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 31},
                {'code': 'D2-02', 'name': '攻防应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '组网规划', 'weight': 23.0, 'quota': 18, 'nodes': [
                {'code': 'D3-01', 'name': '组网规划基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 17},
                {'code': 'D3-02', 'name': '组网规划应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '云安全', 'weight': 10.0, 'quota': 8, 'nodes': [
                {'code': 'D4-01', 'name': '云安全基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D4-02', 'name': '云安全应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '运维分析', 'weight': 17.0, 'quota': 14, 'nodes': [
                {'code': 'D5-01', 'name': '运维分析基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 13},
                {'code': 'D5-02', 'name': '运维分析应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'huawei/storage/hcia',
        'cert_name': '华为 HCIA-存储',
        'exam_code': 'H13-611',
        'version': 'V4.5/V5.0',
        'source_level': 'A',
        'source_url': 'https://e.huawei.com/cn/talent/cert',
        'duration_minutes': 90,
        'total_questions': 80,
        'single_count': 56,
        'multiple_count': 24,
        'pass_score': 48,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '存储趋势', 'weight': 5.0, 'quota': 4, 'nodes': [
                {'code': 'D1-01', 'name': '存储趋势基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D1-02', 'name': '存储趋势应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '存储基础技术', 'weight': 50.0, 'quota': 40, 'nodes': [
                {'code': 'D2-01', 'name': '存储基础技术基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 39},
                {'code': 'D2-02', 'name': '存储基础技术应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '智能存储产品特性', 'weight': 35.0, 'quota': 28, 'nodes': [
                {'code': 'D3-01', 'name': '智能存储产品特性基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 27},
                {'code': 'D3-02', 'name': '智能存储产品特性应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '运维', 'weight': 10.0, 'quota': 8, 'nodes': [
                {'code': 'D4-01', 'name': '运维基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D4-02', 'name': '运维应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'huawei/storage/hcip',
        'cert_name': '华为 HCIP-存储',
        'exam_code': 'H13-624',
        'version': 'V5.5',
        'source_level': 'A',
        'source_url': 'https://e.huawei.com/cn/talent/cert',
        'duration_minutes': 90,
        'total_questions': 80,
        'single_count': 56,
        'multiple_count': 24,
        'pass_score': 48,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '产品技术与应用', 'weight': 50.0, 'quota': 40, 'nodes': [
                {'code': 'D1-01', 'name': '产品技术与应用基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 39},
                {'code': 'D1-02', 'name': '产品技术与应用应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '部署', 'weight': 15.0, 'quota': 12, 'nodes': [
                {'code': 'D2-01', 'name': '部署基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D2-02', 'name': '部署应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '性能调优', 'weight': 15.0, 'quota': 12, 'nodes': [
                {'code': 'D3-01', 'name': '性能调优基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D3-02', 'name': '性能调优应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '运维与故障处理', 'weight': 20.0, 'quota': 16, 'nodes': [
                {'code': 'D4-01', 'name': '运维与故障处理基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 15},
                {'code': 'D4-02', 'name': '运维与故障处理应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'huawei/storage/hcie',
        'cert_name': '华为 HCIE-存储',
        'exam_code': 'H13-629/630/631',
        'version': 'V2.0',
        'source_level': 'A',
        'source_url': 'https://e.huawei.com/cn/talent/cert',
        'duration_minutes': 90,
        'total_questions': 80,
        'single_count': 56,
        'multiple_count': 24,
        'pass_score': 48,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '传统数据中心存储', 'weight': 15.0, 'quota': 12, 'nodes': [
                {'code': 'D1-01', 'name': '传统数据中心存储基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D1-02', 'name': '传统数据中心存储应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '视频云', 'weight': 5.0, 'quota': 4, 'nodes': [
                {'code': 'D2-01', 'name': '视频云基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D2-02', 'name': '视频云应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '云数据中心', 'weight': 10.0, 'quota': 8, 'nodes': [
                {'code': 'D3-01', 'name': '云数据中心基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D3-02', 'name': '云数据中心应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '备份', 'weight': 20.0, 'quota': 16, 'nodes': [
                {'code': 'D4-01', 'name': '备份基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 15},
                {'code': 'D4-02', 'name': '备份应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '容灾', 'weight': 40.0, 'quota': 32, 'nodes': [
                {'code': 'D5-01', 'name': '容灾基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 31},
                {'code': 'D5-02', 'name': '容灾应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D6', 'name': '迁移', 'weight': 10.0, 'quota': 8, 'nodes': [
                {'code': 'D6-01', 'name': '迁移基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D6-02', 'name': '迁移应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'aws/cloud-practitioner',
        'cert_name': 'AWS Cloud Practitioner（云从业者）',
        'exam_code': 'CLF-C02',
        'version': 'C02',
        'source_level': 'A',
        'source_url': 'https://aws.amazon.com/certification/',
        'duration_minutes': 90,
        'total_questions': 65,
        'single_count': 46,
        'multiple_count': 19,
        'pass_score': 46,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '云概念', 'weight': 24.0, 'quota': 16, 'nodes': [
                {'code': 'D1-01', 'name': '云概念基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 15},
                {'code': 'D1-02', 'name': '云概念应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '安全与合规', 'weight': 30.0, 'quota': 19, 'nodes': [
                {'code': 'D2-01', 'name': '安全与合规基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 18},
                {'code': 'D2-02', 'name': '安全与合规应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '技术与服务', 'weight': 34.0, 'quota': 22, 'nodes': [
                {'code': 'D3-01', 'name': '技术与服务基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 21},
                {'code': 'D3-02', 'name': '技术与服务应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '账单、定价与支持', 'weight': 12.0, 'quota': 8, 'nodes': [
                {'code': 'D4-01', 'name': '账单、定价与支持基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D4-02', 'name': '账单、定价与支持应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'aws/solutions-architect/associate',
        'cert_name': 'AWS Solutions Architect – Associate',
        'exam_code': 'SAA-C03',
        'version': 'C03',
        'source_level': 'A',
        'source_url': 'https://aws.amazon.com/certification/',
        'duration_minutes': 130,
        'total_questions': 65,
        'single_count': 46,
        'multiple_count': 19,
        'pass_score': 47,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '安全架构', 'weight': 30.0, 'quota': 19, 'nodes': [
                {'code': 'D1-01', 'name': '安全架构基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 18},
                {'code': 'D1-02', 'name': '安全架构应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '韧性架构', 'weight': 26.0, 'quota': 17, 'nodes': [
                {'code': 'D2-01', 'name': '韧性架构基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 16},
                {'code': 'D2-02', 'name': '韧性架构应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '高性能架构', 'weight': 24.0, 'quota': 16, 'nodes': [
                {'code': 'D3-01', 'name': '高性能架构基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 15},
                {'code': 'D3-02', 'name': '高性能架构应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '成本优化', 'weight': 20.0, 'quota': 13, 'nodes': [
                {'code': 'D4-01', 'name': '成本优化基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 12},
                {'code': 'D4-02', 'name': '成本优化应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'aws/solutions-architect/professional',
        'cert_name': 'AWS Solutions Architect – Professional',
        'exam_code': 'SAP-C03',
        'version': 'C03',
        'source_level': 'A',
        'source_url': 'https://aws.amazon.com/certification/',
        'duration_minutes': 180,
        'total_questions': 75,
        'single_count': 53,
        'multiple_count': 22,
        'pass_score': 56,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '云原生架构', 'weight': 25.0, 'quota': 19, 'nodes': [
                {'code': 'D1-01', 'name': '云原生架构基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 18},
                {'code': 'D1-02', 'name': '云原生架构应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '安全合规监管', 'weight': 25.0, 'quota': 19, 'nodes': [
                {'code': 'D2-01', 'name': '安全合规监管基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 18},
                {'code': 'D2-02', 'name': '安全合规监管应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '成本', 'weight': 15.0, 'quota': 11, 'nodes': [
                {'code': 'D3-01', 'name': '成本基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 10},
                {'code': 'D3-02', 'name': '成本应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '韧性迁移连续性', 'weight': 15.0, 'quota': 11, 'nodes': [
                {'code': 'D4-01', 'name': '韧性迁移连续性基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 10},
                {'code': 'D4-02', 'name': '韧性迁移连续性应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '卓越运营自动化', 'weight': 20.0, 'quota': 15, 'nodes': [
                {'code': 'D5-01', 'name': '卓越运营自动化基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 14},
                {'code': 'D5-02', 'name': '卓越运营自动化应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'aws/developer',
        'cert_name': 'AWS Developer – Associate',
        'exam_code': 'DVA-C02',
        'version': 'C02',
        'source_level': 'A',
        'source_url': 'https://aws.amazon.com/certification/',
        'duration_minutes': 130,
        'total_questions': 65,
        'single_count': 46,
        'multiple_count': 19,
        'pass_score': 47,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '开发', 'weight': 32.0, 'quota': 21, 'nodes': [
                {'code': 'D1-01', 'name': '开发基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 20},
                {'code': 'D1-02', 'name': '开发应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '安全', 'weight': 26.0, 'quota': 17, 'nodes': [
                {'code': 'D2-01', 'name': '安全基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 16},
                {'code': 'D2-02', 'name': '安全应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '部署', 'weight': 24.0, 'quota': 15, 'nodes': [
                {'code': 'D3-01', 'name': '部署基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 14},
                {'code': 'D3-02', 'name': '部署应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '排障与优化', 'weight': 18.0, 'quota': 12, 'nodes': [
                {'code': 'D4-01', 'name': '排障与优化基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D4-02', 'name': '排障与优化应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'aws/sysops',
        'cert_name': 'AWS SysOps Administrator – Associate',
        'exam_code': 'SOA-C02',
        'version': 'C02',
        'source_level': 'A',
        'source_url': 'https://aws.amazon.com/certification/',
        'duration_minutes': 130,
        'total_questions': 65,
        'single_count': 46,
        'multiple_count': 19,
        'pass_score': 47,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '监控、日志与修复', 'weight': 20.0, 'quota': 13, 'nodes': [
                {'code': 'D1-01', 'name': '监控、日志与修复基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 12},
                {'code': 'D1-02', 'name': '监控、日志与修复应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '可靠性与连续性', 'weight': 16.0, 'quota': 10, 'nodes': [
                {'code': 'D2-01', 'name': '可靠性与连续性基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D2-02', 'name': '可靠性与连续性应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '部署与预置自动化', 'weight': 18.0, 'quota': 12, 'nodes': [
                {'code': 'D3-01', 'name': '部署与预置自动化基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D3-02', 'name': '部署与预置自动化应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '安全与合规', 'weight': 16.0, 'quota': 10, 'nodes': [
                {'code': 'D4-01', 'name': '安全与合规基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D4-02', 'name': '安全与合规应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '联网与内容分发', 'weight': 18.0, 'quota': 12, 'nodes': [
                {'code': 'D5-01', 'name': '联网与内容分发基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D5-02', 'name': '联网与内容分发应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D6', 'name': '成本与性能', 'weight': 12.0, 'quota': 8, 'nodes': [
                {'code': 'D6-01', 'name': '成本与性能基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D6-02', 'name': '成本与性能应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'aws/devops',
        'cert_name': 'AWS DevOps Engineer – Professional',
        'exam_code': 'DOP-C02',
        'version': 'C02',
        'source_level': 'A',
        'source_url': 'https://aws.amazon.com/certification/',
        'duration_minutes': 180,
        'total_questions': 75,
        'single_count': 53,
        'multiple_count': 22,
        'pass_score': 56,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': 'SDLC 自动化', 'weight': 22.0, 'quota': 17, 'nodes': [
                {'code': 'D1-01', 'name': 'SDLC 自动化基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 16},
                {'code': 'D1-02', 'name': 'SDLC 自动化应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '配置管理与 IaC', 'weight': 17.0, 'quota': 13, 'nodes': [
                {'code': 'D2-01', 'name': '配置管理与 IaC基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 12},
                {'code': 'D2-02', 'name': '配置管理与 IaC应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '弹性云方案', 'weight': 15.0, 'quota': 11, 'nodes': [
                {'code': 'D3-01', 'name': '弹性云方案基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 10},
                {'code': 'D3-02', 'name': '弹性云方案应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '监控与日志', 'weight': 15.0, 'quota': 11, 'nodes': [
                {'code': 'D4-01', 'name': '监控与日志基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 10},
                {'code': 'D4-02', 'name': '监控与日志应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '事件响应', 'weight': 14.0, 'quota': 10, 'nodes': [
                {'code': 'D5-01', 'name': '事件响应基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D5-02', 'name': '事件响应应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D6', 'name': '安全与合规', 'weight': 17.0, 'quota': 13, 'nodes': [
                {'code': 'D6-01', 'name': '安全与合规基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 12},
                {'code': 'D6-02', 'name': '安全与合规应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'aws/security',
        'cert_name': 'AWS Security – Specialty',
        'exam_code': 'SCS-C03',
        'version': 'C03',
        'source_level': 'A',
        'source_url': 'https://aws.amazon.com/certification/',
        'duration_minutes': 170,
        'total_questions': 65,
        'single_count': 46,
        'multiple_count': 19,
        'pass_score': 49,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '检测', 'weight': 16.0, 'quota': 10, 'nodes': [
                {'code': 'D1-01', 'name': '检测基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D1-02', 'name': '检测应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '事件响应', 'weight': 14.0, 'quota': 9, 'nodes': [
                {'code': 'D2-01', 'name': '事件响应基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 8},
                {'code': 'D2-02', 'name': '事件响应应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '基础设施', 'weight': 18.0, 'quota': 12, 'nodes': [
                {'code': 'D3-01', 'name': '基础设施基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D3-02', 'name': '基础设施应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': 'IAM', 'weight': 20.0, 'quota': 13, 'nodes': [
                {'code': 'D4-01', 'name': 'IAM基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 12},
                {'code': 'D4-02', 'name': 'IAM应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '数据保护', 'weight': 18.0, 'quota': 12, 'nodes': [
                {'code': 'D5-01', 'name': '数据保护基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D5-02', 'name': '数据保护应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D6', 'name': '安全基础与监管', 'weight': 14.0, 'quota': 9, 'nodes': [
                {'code': 'D6-01', 'name': '安全基础与监管基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 8},
                {'code': 'D6-02', 'name': '安全基础与监管应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'aws/machine-learning',
        'cert_name': 'AWS Machine Learning – Specialty',
        'exam_code': 'MLA-C02',
        'version': 'C02',
        'source_level': 'A',
        'source_url': 'https://aws.amazon.com/certification/',
        'duration_minutes': 130,
        'total_questions': 65,
        'single_count': 46,
        'multiple_count': 19,
        'pass_score': 47,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '数据准备', 'weight': 28.0, 'quota': 18, 'nodes': [
                {'code': 'D1-01', 'name': '数据准备基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 17},
                {'code': 'D1-02', 'name': '数据准备应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '模型开发', 'weight': 24.0, 'quota': 16, 'nodes': [
                {'code': 'D2-01', 'name': '模型开发基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 15},
                {'code': 'D2-02', 'name': '模型开发应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '部署编排', 'weight': 24.0, 'quota': 16, 'nodes': [
                {'code': 'D3-01', 'name': '部署编排基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 15},
                {'code': 'D3-02', 'name': '部署编排应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '监控维护与安全', 'weight': 24.0, 'quota': 15, 'nodes': [
                {'code': 'D4-01', 'name': '监控维护与安全基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 14},
                {'code': 'D4-02', 'name': '监控维护与安全应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'cisco/ccna',
        'cert_name': '思科 CCNA',
        'exam_code': '200-301',
        'version': 'v1.1',
        'source_level': 'A',
        'source_url': 'https://www.cisco.com/site/us/en/learn/training-certifications/certifications/index.html',
        'duration_minutes': 120,
        'total_questions': 100,
        'single_count': 70,
        'multiple_count': 30,
        'pass_score': 83,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '网络基础', 'weight': 20.0, 'quota': 20, 'nodes': [
                {'code': 'D1-01', 'name': '网络基础基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 19},
                {'code': 'D1-02', 'name': '网络基础应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '网络接入', 'weight': 20.0, 'quota': 20, 'nodes': [
                {'code': 'D2-01', 'name': '网络接入基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 19},
                {'code': 'D2-02', 'name': '网络接入应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': 'IP 连接', 'weight': 25.0, 'quota': 25, 'nodes': [
                {'code': 'D3-01', 'name': 'IP 连接基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 24},
                {'code': 'D3-02', 'name': 'IP 连接应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': 'IP 服务', 'weight': 10.0, 'quota': 10, 'nodes': [
                {'code': 'D4-01', 'name': 'IP 服务基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D4-02', 'name': 'IP 服务应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '安全基础', 'weight': 15.0, 'quota': 15, 'nodes': [
                {'code': 'D5-01', 'name': '安全基础基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 14},
                {'code': 'D5-02', 'name': '安全基础应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D6', 'name': '自动化与可编程', 'weight': 10.0, 'quota': 10, 'nodes': [
                {'code': 'D6-01', 'name': '自动化与可编程基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D6-02', 'name': '自动化与可编程应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'cisco/ccnp/enterprise',
        'cert_name': '思科 CCNP Enterprise',
        'exam_code': '350-401 ENCOR',
        'version': 'v1.2',
        'source_level': 'A',
        'source_url': 'https://www.cisco.com/site/us/en/learn/training-certifications/certifications/index.html',
        'duration_minutes': 120,
        'total_questions': 80,
        'single_count': 56,
        'multiple_count': 24,
        'pass_score': 66,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '架构', 'weight': 15.0, 'quota': 12, 'nodes': [
                {'code': 'D1-01', 'name': '架构基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D1-02', 'name': '架构应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '虚拟化', 'weight': 10.0, 'quota': 8, 'nodes': [
                {'code': 'D2-01', 'name': '虚拟化基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D2-02', 'name': '虚拟化应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '基础设施', 'weight': 30.0, 'quota': 24, 'nodes': [
                {'code': 'D3-01', 'name': '基础设施基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 23},
                {'code': 'D3-02', 'name': '基础设施应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '网络保障', 'weight': 10.0, 'quota': 8, 'nodes': [
                {'code': 'D4-01', 'name': '网络保障基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D4-02', 'name': '网络保障应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '安全', 'weight': 20.0, 'quota': 16, 'nodes': [
                {'code': 'D5-01', 'name': '安全基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 15},
                {'code': 'D5-02', 'name': '安全应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D6', 'name': '自动化与 AI', 'weight': 15.0, 'quota': 12, 'nodes': [
                {'code': 'D6-01', 'name': '自动化与 AI基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D6-02', 'name': '自动化与 AI应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'cisco/ccnp/security',
        'cert_name': '思科 CCNP Security',
        'exam_code': '350-701 SCOR',
        'version': '现行',
        'source_level': 'A',
        'source_url': 'https://www.cisco.com/site/us/en/learn/training-certifications/certifications/index.html',
        'duration_minutes': 120,
        'total_questions': 80,
        'single_count': 56,
        'multiple_count': 24,
        'pass_score': 66,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '安全概念', 'weight': 25.0, 'quota': 20, 'nodes': [
                {'code': 'D1-01', 'name': '安全概念基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 19},
                {'code': 'D1-02', 'name': '安全概念应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '网络安全', 'weight': 20.0, 'quota': 16, 'nodes': [
                {'code': 'D2-01', 'name': '网络安全基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 15},
                {'code': 'D2-02', 'name': '网络安全应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '云安全', 'weight': 15.0, 'quota': 12, 'nodes': [
                {'code': 'D3-01', 'name': '云安全基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D3-02', 'name': '云安全应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '内容安全', 'weight': 15.0, 'quota': 12, 'nodes': [
                {'code': 'D4-01', 'name': '内容安全基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D4-02', 'name': '内容安全应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '端点安全', 'weight': 10.0, 'quota': 8, 'nodes': [
                {'code': 'D5-01', 'name': '端点安全基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D5-02', 'name': '端点安全应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D6', 'name': '安全网络访问与可见性', 'weight': 15.0, 'quota': 12, 'nodes': [
                {'code': 'D6-01', 'name': '安全网络访问与可见性基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D6-02', 'name': '安全网络访问与可见性应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'cisco/ccnp/data-center',
        'cert_name': '思科 CCNP Data Center',
        'exam_code': '350-601 DCCOR',
        'version': '现行',
        'source_level': 'A',
        'source_url': 'https://www.cisco.com/site/us/en/learn/training-certifications/certifications/index.html',
        'duration_minutes': 120,
        'total_questions': 80,
        'single_count': 56,
        'multiple_count': 24,
        'pass_score': 66,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '网络', 'weight': 25.0, 'quota': 20, 'nodes': [
                {'code': 'D1-01', 'name': '网络基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 19},
                {'code': 'D1-02', 'name': '网络应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '计算', 'weight': 25.0, 'quota': 20, 'nodes': [
                {'code': 'D2-01', 'name': '计算基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 19},
                {'code': 'D2-02', 'name': '计算应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '存储网络', 'weight': 20.0, 'quota': 16, 'nodes': [
                {'code': 'D3-01', 'name': '存储网络基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 15},
                {'code': 'D3-02', 'name': '存储网络应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '自动化', 'weight': 15.0, 'quota': 12, 'nodes': [
                {'code': 'D4-01', 'name': '自动化基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D4-02', 'name': '自动化应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '安全', 'weight': 15.0, 'quota': 12, 'nodes': [
                {'code': 'D5-01', 'name': '安全基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D5-02', 'name': '安全应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'cisco/ccnp/service-provider',
        'cert_name': '思科 CCNP Service Provider',
        'exam_code': '350-501 SPCOR',
        'version': '现行',
        'source_level': 'A',
        'source_url': 'https://www.cisco.com/site/us/en/learn/training-certifications/certifications/index.html',
        'duration_minutes': 120,
        'total_questions': 80,
        'single_count': 56,
        'multiple_count': 24,
        'pass_score': 66,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '架构', 'weight': 15.0, 'quota': 12, 'nodes': [
                {'code': 'D1-01', 'name': '架构基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D1-02', 'name': '架构应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '网络', 'weight': 30.0, 'quota': 24, 'nodes': [
                {'code': 'D2-01', 'name': '网络基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 23},
                {'code': 'D2-02', 'name': '网络应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': 'MPLS 与 SR', 'weight': 20.0, 'quota': 16, 'nodes': [
                {'code': 'D3-01', 'name': 'MPLS 与 SR基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 15},
                {'code': 'D3-02', 'name': 'MPLS 与 SR应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '服务', 'weight': 20.0, 'quota': 16, 'nodes': [
                {'code': 'D4-01', 'name': '服务基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 15},
                {'code': 'D4-02', 'name': '服务应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '自动化', 'weight': 15.0, 'quota': 12, 'nodes': [
                {'code': 'D5-01', 'name': '自动化基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D5-02', 'name': '自动化应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'cisco/ccie/enterprise',
        'cert_name': '思科 CCIE Enterprise',
        'exam_code': '350-401 + LAB',
        'version': 'v2.0',
        'source_level': 'A',
        'source_url': 'https://www.cisco.com/site/us/en/learn/training-certifications/certifications/index.html',
        'duration_minutes': 120,
        'total_questions': 80,
        'single_count': 56,
        'multiple_count': 24,
        'pass_score': 66,
        'checked_at': '2026-12-15',
        'notes': 'CCIE 笔试范围同对应核心考试，实验部分按设计 / 部署 50:50 计权重。',
        'domains': [
            {'code': 'D1', 'name': '架构设计', 'weight': 50.0, 'quota': 40, 'nodes': [
                {'code': 'D1-01', 'name': '架构设计基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 39},
                {'code': 'D1-02', 'name': '架构设计应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '部署、运维与优化', 'weight': 50.0, 'quota': 40, 'nodes': [
                {'code': 'D2-01', 'name': '部署、运维与优化基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 39},
                {'code': 'D2-02', 'name': '部署、运维与优化应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'cisco/ccie/security',
        'cert_name': '思科 CCIE Security',
        'exam_code': '350-701 + LAB',
        'version': 'v6.0',
        'source_level': 'A',
        'source_url': 'https://www.cisco.com/site/us/en/learn/training-certifications/certifications/index.html',
        'duration_minutes': 120,
        'total_questions': 80,
        'single_count': 56,
        'multiple_count': 24,
        'pass_score': 66,
        'checked_at': '2026-12-15',
        'notes': 'CCIE 笔试范围同对应核心考试，实验部分按设计 / 部署 50:50 计权重。',
        'domains': [
            {'code': 'D1', 'name': '架构设计', 'weight': 50.0, 'quota': 40, 'nodes': [
                {'code': 'D1-01', 'name': '架构设计基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 39},
                {'code': 'D1-02', 'name': '架构设计应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '部署、运维与优化', 'weight': 50.0, 'quota': 40, 'nodes': [
                {'code': 'D2-01', 'name': '部署、运维与优化基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 39},
                {'code': 'D2-02', 'name': '部署、运维与优化应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'cisco/ccie/data-center',
        'cert_name': '思科 CCIE Data Center',
        'exam_code': '350-601 + LAB',
        'version': 'v3.0',
        'source_level': 'A',
        'source_url': 'https://www.cisco.com/site/us/en/learn/training-certifications/certifications/index.html',
        'duration_minutes': 120,
        'total_questions': 80,
        'single_count': 56,
        'multiple_count': 24,
        'pass_score': 66,
        'checked_at': '2026-12-15',
        'notes': 'CCIE 笔试范围同对应核心考试，实验部分按设计 / 部署 50:50 计权重。',
        'domains': [
            {'code': 'D1', 'name': '架构设计', 'weight': 50.0, 'quota': 40, 'nodes': [
                {'code': 'D1-01', 'name': '架构设计基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 39},
                {'code': 'D1-02', 'name': '架构设计应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '部署、运维与优化', 'weight': 50.0, 'quota': 40, 'nodes': [
                {'code': 'D2-01', 'name': '部署、运维与优化基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 39},
                {'code': 'D2-02', 'name': '部署、运维与优化应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'cisco/ccie/service-provider',
        'cert_name': '思科 CCIE Service Provider',
        'exam_code': '350-501 + LAB',
        'version': 'v5.0',
        'source_level': 'A',
        'source_url': 'https://www.cisco.com/site/us/en/learn/training-certifications/certifications/index.html',
        'duration_minutes': 120,
        'total_questions': 80,
        'single_count': 56,
        'multiple_count': 24,
        'pass_score': 66,
        'checked_at': '2026-12-15',
        'notes': 'CCIE 笔试范围同对应核心考试，实验部分按设计 / 部署 50:50 计权重。',
        'domains': [
            {'code': 'D1', 'name': '架构设计', 'weight': 50.0, 'quota': 40, 'nodes': [
                {'code': 'D1-01', 'name': '架构设计基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 39},
                {'code': 'D1-02', 'name': '架构设计应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '部署、运维与优化', 'weight': 50.0, 'quota': 40, 'nodes': [
                {'code': 'D2-01', 'name': '部署、运维与优化基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 39},
                {'code': 'D2-02', 'name': '部署、运维与优化应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'linuxfoundation/kubernetes/cka',
        'cert_name': 'Linux 基金会 CKA',
        'exam_code': 'CKA',
        'version': 'v1.35',
        'source_level': 'A',
        'source_url': 'https://training.linuxfoundation.org/certification/',
        'duration_minutes': 120,
        'total_questions': 40,
        'single_count': 28,
        'multiple_count': 12,
        'pass_score': 26,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '集群架构、安装与配置', 'weight': 25.0, 'quota': 10, 'nodes': [
                {'code': 'D1-01', 'name': '集群架构、安装与配置基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D1-02', 'name': '集群架构、安装与配置应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '工作负载与调度', 'weight': 15.0, 'quota': 6, 'nodes': [
                {'code': 'D2-01', 'name': '工作负载与调度基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 5},
                {'code': 'D2-02', 'name': '工作负载与调度应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '服务与网络', 'weight': 20.0, 'quota': 8, 'nodes': [
                {'code': 'D3-01', 'name': '服务与网络基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D3-02', 'name': '服务与网络应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '存储', 'weight': 10.0, 'quota': 4, 'nodes': [
                {'code': 'D4-01', 'name': '存储基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D4-02', 'name': '存储应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '故障排查', 'weight': 30.0, 'quota': 12, 'nodes': [
                {'code': 'D5-01', 'name': '故障排查基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 11},
                {'code': 'D5-02', 'name': '故障排查应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'linuxfoundation/kubernetes/ckad',
        'cert_name': 'Linux 基金会 CKAD',
        'exam_code': 'CKAD',
        'version': '现行',
        'source_level': 'A',
        'source_url': 'https://training.linuxfoundation.org/certification/',
        'duration_minutes': 120,
        'total_questions': 40,
        'single_count': 28,
        'multiple_count': 12,
        'pass_score': 26,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '应用设计与构建', 'weight': 20.0, 'quota': 8, 'nodes': [
                {'code': 'D1-01', 'name': '应用设计与构建基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D1-02', 'name': '应用设计与构建应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '应用部署', 'weight': 20.0, 'quota': 8, 'nodes': [
                {'code': 'D2-01', 'name': '应用部署基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D2-02', 'name': '应用部署应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '可观测性与维护', 'weight': 15.0, 'quota': 6, 'nodes': [
                {'code': 'D3-01', 'name': '可观测性与维护基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 5},
                {'code': 'D3-02', 'name': '可观测性与维护应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '环境配置与安全', 'weight': 25.0, 'quota': 10, 'nodes': [
                {'code': 'D4-01', 'name': '环境配置与安全基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D4-02', 'name': '环境配置与安全应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '服务与网络', 'weight': 20.0, 'quota': 8, 'nodes': [
                {'code': 'D5-01', 'name': '服务与网络基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D5-02', 'name': '服务与网络应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'linuxfoundation/kubernetes/cks',
        'cert_name': 'Linux 基金会 CKS',
        'exam_code': 'CKS',
        'version': '现行',
        'source_level': 'A',
        'source_url': 'https://training.linuxfoundation.org/certification/',
        'duration_minutes': 120,
        'total_questions': 50,
        'single_count': 35,
        'multiple_count': 15,
        'pass_score': 34,
        'checked_at': '2026-12-15',
        'notes': '',
        'domains': [
            {'code': 'D1', 'name': '集群安装', 'weight': 15.0, 'quota': 8, 'nodes': [
                {'code': 'D1-01', 'name': '集群安装基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 7},
                {'code': 'D1-02', 'name': '集群安装应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '集群强化', 'weight': 15.0, 'quota': 7, 'nodes': [
                {'code': 'D2-01', 'name': '集群强化基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 6},
                {'code': 'D2-02', 'name': '集群强化应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '系统强化', 'weight': 10.0, 'quota': 5, 'nodes': [
                {'code': 'D3-01', 'name': '系统强化基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D3-02', 'name': '系统强化应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '微服务漏洞最小化', 'weight': 20.0, 'quota': 10, 'nodes': [
                {'code': 'D4-01', 'name': '微服务漏洞最小化基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D4-02', 'name': '微服务漏洞最小化应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '供应链安全', 'weight': 20.0, 'quota': 10, 'nodes': [
                {'code': 'D5-01', 'name': '供应链安全基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D5-02', 'name': '供应链安全应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D6', 'name': '监控、日志与运行时安全', 'weight': 20.0, 'quota': 10, 'nodes': [
                {'code': 'D6-01', 'name': '监控、日志与运行时安全基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D6-02', 'name': '监控、日志与运行时安全应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'redhat/rhel/rhcsa',
        'cert_name': '红帽 RHCSA',
        'exam_code': 'EX200',
        'version': 'RHEL 10',
        'source_level': 'B',
        'source_url': 'https://www.redhat.com/en/services/certifications',
        'duration_minutes': 180,
        'total_questions': 40,
        'single_count': 28,
        'multiple_count': 12,
        'pass_score': 28,
        'checked_at': '2026-12-15',
        'notes': '官方未公布权重，按目标域条目均分（站内口径）；站内配额为站内设定，不代表官方题量。',
        'domains': [
            {'code': 'D1', 'name': '必备工具', 'weight': 11.1, 'quota': 5, 'nodes': [
                {'code': 'D1-01', 'name': '必备工具基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D1-02', 'name': '必备工具应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': '软件管理', 'weight': 11.1, 'quota': 5, 'nodes': [
                {'code': 'D2-01', 'name': '软件管理基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D2-02', 'name': '软件管理应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '运行系统', 'weight': 11.1, 'quota': 5, 'nodes': [
                {'code': 'D3-01', 'name': '运行系统基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D3-02', 'name': '运行系统应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '本地存储', 'weight': 11.1, 'quota': 4, 'nodes': [
                {'code': 'D4-01', 'name': '本地存储基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D4-02', 'name': '本地存储应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '文件系统', 'weight': 11.1, 'quota': 4, 'nodes': [
                {'code': 'D5-01', 'name': '文件系统基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D5-02', 'name': '文件系统应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D6', 'name': '部署配置与维护', 'weight': 11.1, 'quota': 4, 'nodes': [
                {'code': 'D6-01', 'name': '部署配置与维护基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D6-02', 'name': '部署配置与维护应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D7', 'name': '用户与群组', 'weight': 11.1, 'quota': 4, 'nodes': [
                {'code': 'D7-01', 'name': '用户与群组基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D7-02', 'name': '用户与群组应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D8', 'name': '基本联网', 'weight': 11.1, 'quota': 4, 'nodes': [
                {'code': 'D8-01', 'name': '基本联网基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D8-02', 'name': '基本联网应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D9', 'name': '安全（SELinux、firewalld）', 'weight': 11.2, 'quota': 5, 'nodes': [
                {'code': 'D9-01', 'name': '安全（SELinux、firewalld）基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 4},
                {'code': 'D9-02', 'name': '安全（SELinux、firewalld）应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'redhat/rhel/rhce',
        'cert_name': '红帽 RHCE',
        'exam_code': 'EX294',
        'version': '2026 版',
        'source_level': 'B',
        'source_url': 'https://www.redhat.com/en/services/certifications',
        'duration_minutes': 240,
        'total_questions': 40,
        'single_count': 28,
        'multiple_count': 12,
        'pass_score': 28,
        'checked_at': '2026-12-15',
        'notes': '官方未公布权重，按目标域条目均分（站内口径）；站内配额为站内设定，不代表官方题量。',
        'domains': [
            {'code': 'D1', 'name': 'Ansible 核心组件', 'weight': 9.1, 'quota': 4, 'nodes': [
                {'code': 'D1-01', 'name': 'Ansible 核心组件基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D1-02', 'name': 'Ansible 核心组件应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': 'ansible.cfg 与 navigator', 'weight': 9.1, 'quota': 4, 'nodes': [
                {'code': 'D2-01', 'name': 'ansible.cfg 与 navigator基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D2-02', 'name': 'ansible.cfg 与 navigator应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': '清单', 'weight': 9.1, 'quota': 4, 'nodes': [
                {'code': 'D3-01', 'name': '清单基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D3-02', 'name': '清单应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': 'Playbook', 'weight': 9.1, 'quota': 4, 'nodes': [
                {'code': 'D4-01', 'name': 'Playbook基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D4-02', 'name': 'Playbook应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': '变量条件与错误处理', 'weight': 9.1, 'quota': 4, 'nodes': [
                {'code': 'D5-01', 'name': '变量条件与错误处理基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D5-02', 'name': '变量条件与错误处理应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D6', 'name': '角色与内容集', 'weight': 9.1, 'quota': 4, 'nodes': [
                {'code': 'D6-01', 'name': '角色与内容集基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D6-02', 'name': '角色与内容集应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D7', 'name': '模板', 'weight': 9.1, 'quota': 4, 'nodes': [
                {'code': 'D7-01', 'name': '模板基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 3},
                {'code': 'D7-02', 'name': '模板应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D8', 'name': 'Vault', 'weight': 9.1, 'quota': 3, 'nodes': [
                {'code': 'D8-01', 'name': 'Vault基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 2},
                {'code': 'D8-02', 'name': 'Vault应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D9', 'name': '自动化 RHCSA 任务', 'weight': 9.1, 'quota': 3, 'nodes': [
                {'code': 'D9-01', 'name': '自动化 RHCSA 任务基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 2},
                {'code': 'D9-02', 'name': '自动化 RHCSA 任务应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D10', 'name': 'Git', 'weight': 9.1, 'quota': 3, 'nodes': [
                {'code': 'D10-01', 'name': 'Git基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 2},
                {'code': 'D10-02', 'name': 'Git应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D11', 'name': 'VS Code', 'weight': 9.0, 'quota': 3, 'nodes': [
                {'code': 'D11-01', 'name': 'VS Code基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 2},
                {'code': 'D11-02', 'name': 'VS Code应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
    {
        'path': 'redhat/rhel/rhca',
        'cert_name': '红帽 RHCA',
        'exam_code': 'RHCA',
        'version': '2026 框架',
        'source_level': 'B',
        'source_url': 'https://www.redhat.com/en/services/certifications',
        'duration_minutes': 240,
        'total_questions': 50,
        'single_count': 35,
        'multiple_count': 15,
        'pass_score': 35,
        'checked_at': '2026-12-15',
        'notes': '官方未公布权重，按目标域条目均分（站内口径）；站内配额为站内设定，不代表官方题量。',
        'domains': [
            {'code': 'D1', 'name': '企业 Linux', 'weight': 20.0, 'quota': 10, 'nodes': [
                {'code': 'D1-01', 'name': '企业 Linux基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D1-02', 'name': '企业 Linux应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D2', 'name': 'Ansible 自动化', 'weight': 20.0, 'quota': 10, 'nodes': [
                {'code': 'D2-01', 'name': 'Ansible 自动化基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D2-02', 'name': 'Ansible 自动化应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D3', 'name': 'OpenShift', 'weight': 20.0, 'quota': 10, 'nodes': [
                {'code': 'D3-01', 'name': 'OpenShift基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D3-02', 'name': 'OpenShift应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D4', 'name': '云原生应用', 'weight': 20.0, 'quota': 10, 'nodes': [
                {'code': 'D4-01', 'name': '云原生应用基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D4-02', 'name': '云原生应用应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
            {'code': 'D5', 'name': 'AI', 'weight': 20.0, 'quota': 10, 'nodes': [
                {'code': 'D5-01', 'name': 'AI基础与概念', 'points': '核心概念、术语与分类\n基本原理与体系结构\n典型应用场景与选型', 'quota': 9},
                {'code': 'D5-02', 'name': 'AI应用与排障', 'points': '典型配置与操作步骤\n常见问题与排障思路\n最佳实践与注意事项', 'quota': 1},
            ]},
        ],
    },
]
