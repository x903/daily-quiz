/* =========================================================================
   运维面试题库前端交互（方向页 & 刷题页）
   - 答案只在点击「查看参考答案」后通过 POST /api/interview/questions/<id>/reveal
     获取，未登录由服务端返回 401 + login_url，这里直接跳转，不在前端拼地址；
   - 自评 POST /api/interview/ratings，成功后刷新进度面板；
   - 刷题页按「到期 → 未自评 → 薄弱」排序，支持分页、筛选、快捷键与 ?q= 定位。
   ========================================================================= */
(function () {
    'use strict';

    var RATING_LABELS = { 1: '没答上来', 2: '答得模糊', 3: '答得清楚' };
    var DIFF_RANK = { '入门': 1, '基础': 1, '进阶': 2, '中等': 2, '高级': 3, '困难': 3, '专家': 4 };
    var state = { filter: 'all', page: 1, pageSize: 20, total: 0 };
    var pendingFocusQ = '';
    var activeCard = null;

    // ---------------------------------------------------------------------
    // 基础工具
    // ---------------------------------------------------------------------
    function escapeHtml(value) {
        return String(value == null ? '' : value).replace(/[&<>"']/g, function (ch) {
            return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch];
        });
    }

    function inlineMd(text) {
        var safe = escapeHtml(text);
        safe = safe.replace(/`([^`]+)`/g, function (_m, code) { return '<code>' + code + '</code>'; });
        safe = safe.replace(/\*\*([^*]+)\*\*/g, function (_m, bold) { return '<strong>' + bold + '</strong>'; });
        return safe;
    }

    // 轻量 Markdown 渲染：段落 / 列表 / 小标题 / 行内加粗与代码 / 代码块
    function renderMarkdown(md) {
        var lines = String(md || '').replace(/\r\n?/g, '\n').split('\n');
        var out = [];
        var para = [];
        var list = [];
        var code = null;

        function flushPara() {
            if (!para.length) return;
            out.push('<p>' + para.map(inlineMd).join('<br>') + '</p>');
            para = [];
        }
        function flushList() {
            if (!list.length) return;
            out.push('<ul>' + list.map(function (item) { return '<li>' + inlineMd(item) + '</li>'; }).join('') + '</ul>');
            list = [];
        }

        lines.forEach(function (raw) {
            var line = raw.replace(/\s+$/, '');
            if (code !== null) {
                if (/^```/.test(line.trim())) {
                    out.push('<pre><code>' + escapeHtml(code.join('\n')) + '</code></pre>');
                    code = null;
                } else {
                    code.push(raw);
                }
                return;
            }
            if (/^```/.test(line.trim())) { flushPara(); flushList(); code = []; return; }
            if (!line.trim()) { flushPara(); flushList(); return; }
            var heading = line.match(/^#{2,4}\s+(.*)$/);
            if (heading) { flushPara(); flushList(); out.push('<h4>' + inlineMd(heading[1]) + '</h4>'); return; }
            var bullet = line.match(/^\s*[-*]\s+(.*)$/);
            if (bullet) { flushPara(); list.push(bullet[1]); return; }
            var numbered = line.match(/^\s*\d+[.)]\s+(.*)$/);
            if (numbered) { flushPara(); list.push(numbered[1]); return; }
            flushList();
            para.push(line.trim());
        });
        if (code !== null) out.push('<pre><code>' + escapeHtml(code.join('\n')) + '</code></pre>');
        flushPara();
        flushList();
        return out.join('');
    }

    // 统一请求封装：401 且有 login_url 时立即跳转登录（服务端生成，带原题回跳）
    function api(url, options) {
        var opts = Object.assign({ credentials: 'same-origin', headers: { 'Accept': 'application/json' } }, options || {});
        if (opts.body !== undefined && opts.body !== null && typeof opts.body !== 'string') {
            opts.headers['Content-Type'] = 'application/json';
            opts.body = JSON.stringify(opts.body);
        }
        return fetch(url, opts).then(function (resp) {
            return resp.json().catch(function () { return {}; }).then(function (data) {
                if (resp.status === 401 && data && data.login_url) {
                    window.location.href = data.login_url;
                    var loginErr = new Error('LOGIN_REQUIRED');
                    loginErr.loginRequired = true;
                    throw loginErr;
                }
                if (!resp.ok || (data && data.ok === false)) {
                    var err = new Error((data && data.error) || ('请求失败（' + resp.status + '）'));
                    err.status = resp.status;
                    err.data = data;
                    throw err;
                }
                return data || {};
            });
        });
    }

    function pageRoot() {
        return document.querySelector('[data-page="direction"], [data-page="practice"]');
    }

    function currentSlug() {
        var root = pageRoot();
        return root ? (root.dataset.slug || '') : '';
    }

    // ---------------------------------------------------------------------
    // 进度面板
    // ---------------------------------------------------------------------
    function refreshProgress() {
        var slug = currentSlug();
        var panel = document.querySelector('[data-progress-panel]');
        if (!slug || !panel || !panel.querySelector('[data-progress-mastery]')) return Promise.resolve();
        return api('/api/interview/progress?slug=' + encodeURIComponent(slug)).then(function (data) {
            var mastery = panel.querySelector('[data-progress-mastery]');
            if (mastery) mastery.textContent = (Number(data.mastery) || 0).toFixed(1);
            var bar = panel.querySelector('[data-progress-bar]');
            if (bar) bar.style.width = Math.max(0, Math.min(100, Number(data.mastery) || 0)) + '%';
            var meta = panel.querySelector('[data-progress-meta]');
            if (meta) {
                meta.textContent = '共 ' + data.total + ' 题 · 已自评 ' + data.rated +
                    ' · 已掌握 ' + data.mastered + ' · 待复习 ' + data.due;
            }
        }).catch(function () { /* 进度刷新失败不影响答题 */ });
    }

    // ---------------------------------------------------------------------
    // 卡片：展开答案 / 自评
    // ---------------------------------------------------------------------
    function setRatingTag(el, rating) {
        if (!el) return;
        var value = Number(rating) || 0;
        el.textContent = value ? RATING_LABELS[value] || '未自评' : '未自评';
        el.className = 'iv-rating-tag' + (value ? ' iv-rating-' + value : ' is-none');
    }

    function renderAnswer(box, data) {
        var html = '<h4>参考答案</h4><div class="iv-answer-body">' + renderMarkdown(data.answer_md) + '</div>';
        var points = Array.isArray(data.key_points) ? data.key_points : [];
        var followUps = Array.isArray(data.follow_ups) ? data.follow_ups : [];
        if (points.length) {
            html += '<div class="iv-answer-meta"><h4>关键点</h4><ul class="iv-answer-list">' +
                points.map(function (p) { return '<li>' + escapeHtml(p) + '</li>'; }).join('') + '</ul></div>';
        }
        if (followUps.length) {
            html += '<div class="iv-answer-meta"><h4>面试官追问</h4><ul class="iv-answer-list">' +
                followUps.map(function (p) { return '<li>' + escapeHtml(p) + '</li>'; }).join('') + '</ul></div>';
        }
        box.innerHTML = html;
    }

    function toggleReveal(card, btn) {
        // 方向页用 data-answer 容器，刷题页模板用 .iv-answer（data-slot="answer"）
        var box = card.querySelector('.iv-answer');
        var rateBox = card.querySelector('.iv-rate');
        if (!box || !btn) return Promise.resolve();
        if (card.dataset.revealed === '1') {
            box.hidden = true;
            if (rateBox) rateBox.hidden = true;
            btn.textContent = '查看参考答案';
            btn.classList.remove('is-open');
            card.dataset.revealed = '0';
            return Promise.resolve();
        }
        var ready = card.dataset.loaded === '1'
            ? Promise.resolve()
            : (function () {
                btn.disabled = true;
                btn.textContent = '加载中…';
                return api('/api/interview/questions/' + encodeURIComponent(card.dataset.qid) + '/reveal', { method: 'POST' })
                    .then(function (data) {
                        renderAnswer(box, data);
                        card.dataset.loaded = '1';
                    })
                    .catch(function (err) {
                        if (err && err.loginRequired) return Promise.reject(err);
                        box.hidden = false;
                        box.innerHTML = '<div class="iv-answer-error">' + escapeHtml(err.message || '答案加载失败，请稍后重试') + '</div>';
                        btn.disabled = false;
                        btn.textContent = '查看参考答案';
                        card.dataset.revealed = '0';
                        throw err;
                    });
            })();
        return ready.then(function () {
            box.hidden = false;
            if (rateBox) rateBox.hidden = false;
            btn.disabled = false;
            btn.textContent = '收起答案';
            btn.classList.add('is-open');
            card.dataset.revealed = '1';
        }).catch(function () { /* 已在上方处理错误展示 */ });
    }

    function submitRating(card, btn) {
        var qid = card.dataset.qid;
        var rating = Number(btn.dataset.rate);
        if (!qid || !rating) return;
        var buttons = card.querySelectorAll('.iv-rate-btn');
        buttons.forEach(function (b) { b.disabled = true; });
        api('/api/interview/ratings', { method: 'POST', body: { question_id: Number(qid), rating: rating } })
            .then(function (data) {
                var tag = card.querySelector('[data-rating-tag]') || card.querySelector('[data-slot="rating"]');
                setRatingTag(tag, data.rating || rating);
                if (card.dataset.revealed === '1') {
                    card.querySelectorAll('.iv-rate-btn').forEach(function (b) {
                        b.classList.toggle('is-selected', Number(b.dataset.rate) === Number(data.rating || rating));
                    });
                }
                var hint = card.querySelector('[data-slot="hint"]');
                if (hint && data.next_review_at) {
                    hint.textContent = '下次复习：' + String(data.next_review_at).slice(0, 16);
                }
                refreshProgress();
            })
            .catch(function (err) {
                if (err && err.loginRequired) return;
                showNotice(err.message || '自评失败，请稍后重试', true);
            })
            .then(function () {
                buttons.forEach(function (b) { b.disabled = false; });
            });
    }

    function bindCard(card, revealBtn) {
        if (revealBtn) {
            revealBtn.addEventListener('click', function (event) {
                event.preventDefault();
                toggleReveal(card, revealBtn);
            });
        }
        card.querySelectorAll('.iv-rate-btn').forEach(function (btn) {
            btn.addEventListener('click', function (event) {
                event.preventDefault();
                submitRating(card, btn);
            });
        });
        card.addEventListener('focusin', function () {
            if (activeCard !== card) {
                if (activeCard) activeCard.classList.remove('is-focus');
                activeCard = card;
                card.classList.add('is-focus');
            }
        });
    }

    // ---------------------------------------------------------------------
    // 提示条
    // ---------------------------------------------------------------------
    function showNotice(message, isError) {
        var box = document.querySelector('[data-practice-notice]');
        if (!box) return;
        box.hidden = false;
        box.textContent = message;
        box.className = 'iv-practice-notice' + (isError ? ' is-error' : '');
        if (box._timer) clearTimeout(box._timer);
        box._timer = setTimeout(function () { box.hidden = true; }, isError ? 6000 : 3200);
    }

    // ---------------------------------------------------------------------
    // 方向页：服务端渲染的文章卡，仅登录后绑定交互
    // ---------------------------------------------------------------------
    function initDirectionPage(root) {
        var loggedIn = root.dataset.loggedIn === '1';
        if (!loggedIn) return;
        root.querySelectorAll('.iv-card').forEach(function (card) {
            bindCard(card, card.querySelector('.iv-reveal-btn'));
        });
        var q = new URLSearchParams(window.location.search).get('q');
        if (!q) return;
        var target = root.querySelector('.iv-card[data-qid="' + q.replace(/[^0-9]/g, '') + '"]');
        if (!target) return;
        target.scrollIntoView({ block: 'center' });
        var btn = target.querySelector('.iv-reveal-btn');
        if (btn) toggleReveal(target, btn);
    }

    // ---------------------------------------------------------------------
    // 刷题页：前端按接口组卷渲染
    // ---------------------------------------------------------------------
    function buildCard(item) {
        var tpl = document.getElementById('iv-card-tpl');
        var node = tpl.content.firstElementChild.cloneNode(true);
        node.dataset.qid = item.id;
        node.dataset.qindex = item.index || '';
        node.querySelector('[data-slot="index"]').textContent = 'Q' + (item.index || '');
        var level = node.querySelector('[data-slot="level"]');
        level.textContent = item.level || '中等';
        level.className = 'diff-tag diff-' + (DIFF_RANK[item.level] || 2);
        var tops = node.querySelector('[data-slot="tops"]');
        tops.innerHTML = (item.tops || []).map(function (t) {
            return '<span class="iv-top">#' + escapeHtml(t) + '</span>';
        }).join('');
        node.querySelector('[data-slot="question"]').textContent = item.question || '';
        setRatingTag(node.querySelector('[data-slot="rating"]'), item.rating);
        var hint = node.querySelector('[data-slot="hint"]');
        if (hint && item.next_review_at) {
            hint.textContent = '下次复习：' + String(item.next_review_at).slice(0, 16);
        }
        bindCard(node, node.querySelector('[data-slot="reveal"]'));
        return node;
    }

    function renderPager(pagerEl, total, page, pageSize, onPage) {
        var pages = Math.max(1, Math.ceil(total / pageSize));
        if (!pagerEl) return;
        if (pages <= 1) { pagerEl.hidden = true; pagerEl.innerHTML = ''; return; }
        pagerEl.hidden = false;
        pagerEl.innerHTML =
            '<button type="button" class="iv-page-link" data-page="' + (page - 1) + '"' + (page <= 1 ? ' disabled' : '') + '>← 上一页</button>' +
            '<span class="iv-page-info">第 ' + page + ' / ' + pages + ' 页</span>' +
            '<button type="button" class="iv-page-link" data-page="' + (page + 1) + '"' + (page >= pages ? ' disabled' : '') + '>下一页 →</button>';
        pagerEl.querySelectorAll('button[data-page]').forEach(function (btn) {
            btn.addEventListener('click', function () {
                if (btn.disabled) return;
                onPage(Number(btn.dataset.page));
            });
        });
    }

    function setActive(card) {
        if (!card) return;
        if (activeCard && activeCard !== card) activeCard.classList.remove('is-focus');
        activeCard = card;
        card.classList.add('is-focus');
        if (document.activeElement !== card) {
            try { card.focus({ preventScroll: true }); } catch (_e) { card.focus(); }
        }
    }

    function focusQuestion(qid) {
        var listEl = document.querySelector('[data-interview-list]');
        if (!listEl) return Promise.resolve();
        var safeQid = String(qid).replace(/[^0-9]/g, '');
        if (!safeQid) return Promise.resolve();
        var card = listEl.querySelector('.iv-card[data-qid="' + safeQid + '"]');
        var locate = card
            ? Promise.resolve(card)
            : api('/api/interview/questions/' + encodeURIComponent(safeQid)).then(function (item) {
                if (!item || !item.id) throw new Error('题目不存在');
                var built = buildCard({
                    id: item.id, index: '★', question: item.question, level: item.level,
                    tops: item.tops, rating: item.rating, next_review_at: item.next_review_at
                });
                listEl.insertBefore(built, listEl.firstChild);
                showNotice('已定位到指定题目，其余题目仍按掌握度排期排列。');
                return built;
            });
        return locate.then(function (target) {
            setActive(target);
            target.scrollIntoView({ block: 'center' });
            var btn = target.querySelector('.iv-reveal-btn');
            if (btn) return toggleReveal(target, btn);
        }).catch(function (err) {
            if (err && err.loginRequired) return;
            showNotice(err.message || '题目不存在或已下线', true);
        });
    }

    function loadPractice(page, focusQ) {
        var root = document.querySelector('.iv-practice');
        if (!root) return Promise.resolve();
        var slug = root.dataset.slug || '';
        var listEl = root.querySelector('[data-interview-list]');
        var pagerEl = root.querySelector('[data-interview-pager]');
        var notice = root.querySelector('[data-practice-notice]');
        if (notice) notice.hidden = true;
        listEl.innerHTML = '<div class="iv-loading">正在加载题目…</div>';
        var url = '/api/interview/questions?slug=' + encodeURIComponent(slug) +
            '&page=' + encodeURIComponent(page) +
            '&page_size=' + encodeURIComponent(state.pageSize) +
            '&filter=' + encodeURIComponent(state.filter);
        return api(url).then(function (data) {
            state.total = Number(data.total) || 0;
            state.page = Number(data.page) || 1;
            state.pageSize = Number(data.page_size) || state.pageSize;
            if (pagerEl) pagerEl.hidden = true;
            if (!data.items || !data.items.length) {
                var title = state.filter === 'due' ? '暂无到期复习题'
                    : state.filter === 'unmastered' ? '全部题目都已掌握'
                    : '题库建设中';
                var tip = state.filter === 'all'
                    ? '这个方向的面试题正在整理，上线后会出现在这里。'
                    : '可以切换到「全部优先」继续练习。';
                listEl.innerHTML = '<div class="empty-box"><h3>' + title + '</h3><p class="muted">' + tip + '</p></div>';
                return;
            }
            listEl.innerHTML = '';
            data.items.forEach(function (item) { listEl.appendChild(buildCard(item)); });
            renderPager(pagerEl, state.total, state.page, state.pageSize, function (next) {
                loadPractice(next);
                window.scrollTo({ top: 0, behavior: 'smooth' });
            });
            activeCard = null;
            var q = focusQ;
            if (q) return focusQuestion(q);
            return undefined;
        }).catch(function (err) {
            if (err && err.loginRequired) return;
            listEl.innerHTML = '<div class="empty-box"><h3>题目加载失败</h3><p class="muted">' +
                escapeHtml(err.message || '请检查网络后重试') + '</p>' +
                '<button type="button" class="btn btn-sm" data-retry>重新加载</button></div>';
            var retry = listEl.querySelector('[data-retry]');
            if (retry) retry.addEventListener('click', function () { loadPractice(state.page); });
        });
    }

    function initPracticePage(root) {
        var initialQ = (root.dataset.initialQ || '').trim();
        var retryQ = initialQ;
        loadPractice(1, retryQ);

        root.querySelectorAll('.iv-filter').forEach(function (btn) {
            btn.addEventListener('click', function () {
                var next = btn.dataset.filter || 'all';
                if (next === state.filter) return;
                state.filter = next;
                root.querySelectorAll('.iv-filter').forEach(function (b) {
                    b.classList.toggle('is-active', b === btn);
                });
                loadPractice(1);
            });
        });
        var shuffle = root.querySelector('[data-shuffle]');
        if (shuffle) {
            shuffle.addEventListener('click', function () {
                loadPractice(1);
                window.scrollTo({ top: 0, behavior: 'smooth' });
            });
        }
        // ?q= 已处理过一次后清掉地址栏参数，避免刷新或「换一批」时反复定位
        if (initialQ && window.history && window.history.replaceState) {
            var url = new URL(window.location.href);
            url.searchParams.delete('q');
            window.history.replaceState({}, '', url.pathname + (url.search || ''));
        }
    }

    // ---------------------------------------------------------------------
    // 键盘快捷键：↑/↓（或 K/J）切题，Enter 展开/收起，1/2/3 自评
    // ---------------------------------------------------------------------
    function initKeyboard() {
        document.addEventListener('keydown', function (event) {
            if (event.metaKey || event.ctrlKey || event.altKey) return;
            var target = event.target || {};
            var tag = String(target.tagName || '').toLowerCase();
            if (tag === 'input' || tag === 'textarea' || tag === 'select' || target.isContentEditable) return;
            var cards = Array.prototype.slice.call(document.querySelectorAll('.iv-card'));
            if (!cards.length) return;
            if (!activeCard || cards.indexOf(activeCard) === -1) activeCard = cards[0];
            var index = cards.indexOf(activeCard);
            var key = event.key;

            if (key === 'ArrowDown' || key === 'j' || key === 'J') {
                event.preventDefault();
                var next = cards[Math.min(cards.length - 1, index + 1)];
                setActive(next);
                next.scrollIntoView({ block: 'nearest' });
                return;
            }
            if (key === 'ArrowUp' || key === 'k' || key === 'K') {
                event.preventDefault();
                var prev = cards[Math.max(0, index - 1)];
                setActive(prev);
                prev.scrollIntoView({ block: 'nearest' });
                return;
            }
            if (key === 'Enter') {
                if (target.closest && target.closest('button, a')) return;
                event.preventDefault();
                var revealBtn = activeCard.querySelector('.iv-reveal-btn');
                if (revealBtn && !revealBtn.disabled) revealBtn.click();
                return;
            }
            if (key === '1' || key === '2' || key === '3') {
                var rateBox = activeCard.querySelector('.iv-rate');
                if (!rateBox || rateBox.hidden) return;
                var rateBtn = rateBox.querySelector('.iv-rate-btn[data-rate="' + key + '"]');
                if (rateBtn && !rateBtn.disabled) {
                    event.preventDefault();
                    rateBtn.click();
                }
            }
        });
    }

    // ---------------------------------------------------------------------
    // 启动
    // ---------------------------------------------------------------------
    function init() {
        var root = pageRoot();
        if (!root) return;
        var page = root.dataset.page;
        if (page === 'direction') {
            initDirectionPage(root);
        } else if (page === 'practice') {
            initPracticePage(root);
        }
        initKeyboard();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
