/* 按大纲练习：范围选择（全部 / 按域 / 按知识点）、题量与题型、抽题预览与提交组卷 */
(function () {
    'use strict';

    var root = document.getElementById('syl-practice');
    if (!root) return;

    var options = {};
    try { options = JSON.parse(root.getAttribute('data-syllabus') || '{}'); } catch (e) { options = {}; }
    var certPath = root.getAttribute('data-cert-path') || options.cert && options.cert.path_slug || '';
    var certName = root.getAttribute('data-cert-name') || options.cert && options.cert.cert_name || '';
    var loggedIn = root.getAttribute('data-logged-in') === '1';
    var syllabusId = Number(root.getAttribute('data-syllabus-id') || options.syllabus_id || 0);

    var domainCards = document.getElementById('syl-domain-cards');
    var nodeGroups = document.getElementById('syl-node-groups');
    var scopeTools = document.getElementById('syl-scope-tools');
    var scopeHint = document.getElementById('syl-scope-hint');
    var selectedCountEl = document.getElementById('syl-selected-count');
    var previewMain = document.getElementById('syl-preview-main');
    var startInfo = document.getElementById('syl-start-info');
    var startBtn = document.getElementById('syl-start-btn');
    var notice = document.getElementById('syl-notice');
    var seg = document.getElementById('syl-scope-seg');
    var countGroup = document.getElementById('syl-count-group');
    var typeGroup = document.getElementById('syl-type-group');

    if (!startBtn) return;

    var state = {
        mode: 'all',
        count: '20',
        types: 'mixed',
        submitting: false
    };

    var HINTS = {
        all: '按全部 ' + (options.domains || []).length + ' 个知识域的权重等比分配题量，同知识点题目优先抽未做过的。',
        domains: '勾选想练的知识域，系统按所选域的权重等比分配题量；不选则无法开始。',
        nodes: '直接勾选末级知识点，题量按各知识点配额分配；适合针对薄弱点专项突破。'
    };

    function each(list, fn) { Array.prototype.forEach.call(list || [], fn); }
    function qsa(sel) { return root.querySelectorAll(sel); }

    function checkedDomains() {
        var out = [];
        each(qsa('input[name="domain"]'), function (input) {
            if (input.checked && !input.disabled) out.push(input);
        });
        return out;
    }

    function checkedNodes() {
        var out = [];
        each(qsa('input[name="node"]'), function (input) {
            if (input.checked && !input.disabled) out.push(input);
        });
        return out;
    }

    function num(value, fallback) {
        var n = Number(value);
        return isFinite(n) ? n : (fallback || 0);
    }

    // 汇总当前选择：可选题量、单/多选分布、知识点数、覆盖权重
    function selection() {
        var sel = { available: 0, single: 0, multiple: 0, nodes: 0, weight: 0, label: '全部知识域', codes: [], nodeIds: [] };
        var domains = options.domains || [];
        var totalWeight = 0;
        each(domains, function (d) { totalWeight += num(d.weight); });

        if (state.mode === 'all') {
            sel.available = num(options.total);
            sel.single = num(options.by_type && options.by_type.single);
            sel.multiple = num(options.by_type && options.by_type.multiple);
            each(domains, function (d) {
                each(d.nodes || [], function (n) { if (num(n.question_count) > 0) sel.nodes += 1; });
            });
            sel.weight = 100;
            sel.label = '全部 ' + domains.length + ' 个知识域';
            return sel;
        }

        if (state.mode === 'domains') {
            var picked = checkedDomains();
            var weight = 0;
            each(picked, function (input) {
                var code = input.value;
                sel.codes.push(code);
                var d = null;
                each(domains, function (x) { if (x.code === code) d = x; });
                if (!d) return;
                weight += num(d.weight);
                sel.available += num(d.question_count);
                each(d.nodes || [], function (n) {
                    sel.nodes += num(n.question_count) > 0 ? 1 : 0;
                    sel.single += num(n.single_count);
                    sel.multiple += num(n.multiple_count);
                });
            });
            sel.weight = totalWeight > 0 ? Math.round(weight / totalWeight * 1000) / 10 : Math.round(weight);
            sel.label = '已选 ' + picked.length + ' 个知识域';
            return sel;
        }

        // nodes 模式
        var nodes = checkedNodes();
        var domainsSet = {};
        var nodeWeight = 0;
        each(nodes, function (input) {
            var id = Number(input.value);
            sel.nodeIds.push(id);
            sel.available += num(input.getAttribute('data-questions'));
            sel.single += num(input.getAttribute('data-single'));
            sel.multiple += num(input.getAttribute('data-multiple'));
            sel.nodes += 1;
            var dcode = input.getAttribute('data-domains');
            if (!domainsSet[dcode]) {
                domainsSet[dcode] = true;
                nodeWeight += num(input.getAttribute('data-weight'));
            }
        });
        sel.weight = totalWeight > 0 ? Math.round(nodeWeight / totalWeight * 1000) / 10 : Math.round(nodeWeight);
        sel.label = '已选 ' + nodes.length + ' 个知识点';
        return sel;
    }

    function compute() {
        var sel = selection();
        var wanted = state.count === 'all'
            ? Math.min(100, sel.available)
            : Number(state.count || 20);
        if (wanted > 100) wanted = 100;
        var effective = Math.min(wanted, sel.available);

        var sGet = 0, mGet = 0;
        if (state.types === 'single') {
            sGet = Math.min(effective, sel.single);
        } else if (state.types === 'multiple') {
            mGet = Math.min(effective, sel.multiple);
        } else {
            var sWeight = num(options.single_count);
            var mWeight = num(options.multiple_count);
            if (sWeight + mWeight <= 0) { sWeight = 70; mWeight = 30; }
            var ratio = sWeight / (sWeight + mWeight);
            var sWant = Math.round(effective * ratio);
            sGet = Math.min(sWant, sel.single);
            mGet = Math.min(effective - sGet, sel.multiple);
            sGet = Math.min(effective - mGet, sel.single);
        }
        var actual = sGet + mGet;
        var duration = 0;
        if (effective > 0) {
            var baseDuration = num(options.duration_minutes);
            var baseTotal = num(options.total_questions);
            if (baseDuration > 0 && baseTotal > 0) {
                duration = Math.round(baseDuration * effective / baseTotal);
            } else if (baseDuration > 0) {
                duration = baseDuration;
            } else {
                duration = 20;
            }
            duration = Math.max(5, duration);
            if (baseDuration > 0) duration = Math.min(duration, baseDuration);
        }
        return {
            sel: sel, wanted: wanted, effective: effective,
            single: sGet, multiple: mGet, actual: actual, duration: duration
        };
    }

    function render() {
        var calc = compute();
        var sel = calc.sel;

        // 面板显隐
        if (domainCards) domainCards.hidden = state.mode !== 'domains';
        if (nodeGroups) nodeGroups.hidden = state.mode !== 'nodes';
        if (scopeTools) scopeTools.hidden = state.mode !== 'domains';
        if (scopeHint) scopeHint.textContent = HINTS[state.mode] || '';
        if (selectedCountEl) selectedCountEl.textContent = String(sel.codes.length);

        // 预览
        if (calc.effective <= 0) {
            var emptyText = state.mode === 'domains'
                ? '请至少勾选 1 个有题目的知识域'
                : (state.mode === 'nodes' ? '请至少勾选 1 个有题目的知识点' : '所选范围暂无可抽题目');
            previewMain.textContent = emptyText;
            startInfo.textContent = sel.label + ' · 暂无可抽题目';
        } else {
            var text = '将抽取 ' + calc.actual + ' 题（单选 ' + calc.single + ' · 多选 ' + calc.multiple + '），覆盖 ' + Math.min(calc.actual, sel.nodes) + ' 个知识点';
            if (calc.actual < calc.effective) {
                text += '（候选不足，已按可用题量调整）';
            } else if (calc.actual < calc.wanted) {
                text += '（该范围最多可抽 ' + calc.available + ' 题）';
            }
            previewMain.textContent = text;
            startInfo.innerHTML =
                '<b>' + esc(sel.label) + '</b> · <b>' + calc.actual + '</b> 题 · 覆盖权重 <b>' + sel.weight + '%</b>' +
                '<span class="syl-start-sep">/</span>预计用时 <b>' + calc.duration + '</b> 分钟' +
                '<span class="syl-start-sep">·</span>交卷后逐题解析，错题自动进入错题本';
        }

        startBtn.disabled = state.submitting || calc.actual <= 0;
        startBtn.textContent = state.submitting ? '正在组卷…' : '开始练习 →';
    }

    function esc(value) {
        return String(value === null || value === undefined ? '' : value)
            .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
    }

    function setMode(mode) {
        state.mode = mode;
        each(seg ? seg.querySelectorAll('button') : [], function (btn) {
            btn.classList.toggle('is-active', btn.getAttribute('data-mode') === mode);
        });
        render();
    }

    function setCount(value) {
        state.count = String(value);
        each(countGroup ? countGroup.querySelectorAll('button') : [], function (btn) {
            btn.classList.toggle('is-active', btn.getAttribute('data-count') === state.count);
        });
        render();
    }

    function setTypes(value) {
        state.types = value;
        each(typeGroup ? typeGroup.querySelectorAll('button') : [], function (btn) {
            btn.classList.toggle('is-active', btn.getAttribute('data-types') === state.types);
        });
        render();
    }

    function showNotice(message) {
        if (!notice) return;
        if (!message) { notice.hidden = true; notice.textContent = ''; return; }
        notice.hidden = false;
        notice.textContent = message;
    }

    // ---- 事件 ----
    if (seg) {
        seg.addEventListener('click', function (e) {
            var btn = e.target.closest('button[data-mode]');
            if (!btn) return;
            showNotice('');
            setMode(btn.getAttribute('data-mode'));
        });
    }
    if (countGroup) {
        countGroup.addEventListener('click', function (e) {
            var btn = e.target.closest('button[data-count]');
            if (!btn) return;
            showNotice('');
            setCount(btn.getAttribute('data-count'));
        });
    }
    if (typeGroup) {
        typeGroup.addEventListener('click', function (e) {
            var btn = e.target.closest('button[data-types]');
            if (!btn) return;
            showNotice('');
            setTypes(btn.getAttribute('data-types'));
        });
    }
    if (domainCards) {
        domainCards.addEventListener('change', function (e) {
            if (e.target && e.target.name === 'domain') { showNotice(''); render(); }
        });
    }
    if (nodeGroups) {
        nodeGroups.addEventListener('change', function (e) {
            if (e.target && e.target.name === 'node') { showNotice(''); render(); }
        });
    }
    var selectAll = document.getElementById('syl-select-all');
    var selectNone = document.getElementById('syl-select-none');
    if (selectAll) {
        selectAll.addEventListener('click', function () {
            each(qsa('input[name="domain"]'), function (input) { if (!input.disabled) input.checked = true; });
            showNotice(''); render();
        });
    }
    if (selectNone) {
        selectNone.addEventListener('click', function () {
            each(qsa('input[name="domain"]'), function (input) { input.checked = false; });
            showNotice(''); render();
        });
    }

    startBtn.addEventListener('click', async function () {
        if (state.submitting) return;
        showNotice('');
        if (!loggedIn) {
            location.href = '/login?next=' + encodeURIComponent(location.pathname + location.search);
            return;
        }
        var calc = compute();
        if (calc.actual <= 0) return;
        var scope = {
            type: 'syllabus',
            syllabus_id: syllabusId,
            domain_codes: state.mode === 'domains' ? calc.sel.codes : [],
            node_ids: state.mode === 'nodes' ? calc.sel.nodeIds : [],
            count: calc.effective,
            types: state.types
        };
        state.submitting = true;
        render();
        try {
            var res = await fetch('/api/practice/sessions', {
                method: 'POST',
                credentials: 'same-origin',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ scope: scope, cert_path: certPath })
            });
            var data = null;
            try { data = await res.json(); } catch (e) { data = null; }
            if (res.status === 401) {
                location.href = '/login?next=' + encodeURIComponent(location.pathname + location.search);
                return;
            }
            if (!data || !data.ok) {
                var message = data && data.error ? data.error : '组卷失败，请稍后重试';
                if (data && data.code === 'NO_QUESTIONS') {
                    message += '。可以返回大纲页换一个知识域或题量再试。';
                } else if (data && data.code === 'SYLLABUS_NOT_FOUND') {
                    message += '。大纲可能已换版，请刷新页面后重试。';
                }
                showNotice(message);
                state.submitting = false;
                render();
                return;
            }
            var session = data.data && (data.data.session || data.data);
            var slug = session && session.bank && session.bank.slug;
            if (!slug || !session.token) {
                showNotice('组卷返回数据异常，请稍后重试');
                state.submitting = false;
                render();
                return;
            }
            location.href = '/practice/' + encodeURIComponent(slug) + '?session=' + encodeURIComponent(session.token);
        } catch (err) {
            showNotice('网络异常，组卷失败，请检查网络后重试');
            state.submitting = false;
            render();
        }
    });

    // ---- 预选（来自认证页 / 详情页的「练题」按钮）----
    var initialMode = root.getAttribute('data-mode') || 'all';
    var preDomain = (root.getAttribute('data-preselect-domain') || '').toUpperCase();
    var preNode = Number(root.getAttribute('data-preselect-node') || 0);
    if (initialMode === 'domains' && preDomain) {
        each(qsa('input[name="domain"]'), function (input) {
            if (input.value.toUpperCase() === preDomain && !input.disabled) input.checked = true;
        });
        setMode('domains');
    } else if (initialMode === 'nodes' && preNode) {
        var found = false;
        each(qsa('input[name="node"]'), function (input) {
            if (Number(input.value) === preNode && !input.disabled) {
                input.checked = true;
                found = true;
            }
        });
        setMode(found ? 'nodes' : 'all');
    } else {
        setMode('all');
    }
})();
