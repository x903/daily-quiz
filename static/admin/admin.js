/* 独立管理端前端：只通过 /api/admin/* 取数与提交，不含任何用户端导航组件。 */
(function () {
    'use strict';

    var API = '/api/admin';
    var SECTIONS = {
        overview: { title: '控制台概览', sub: '题库、用户与答题数据的整体情况' },
        sets:     { title: '题库管理',   sub: '按日期维护题库，支持逐题编辑与整体删除' },
        import:   { title: '题库导入',   sub: '上传 UTF-8 Markdown / JSON，并指定所属三级认证栏目' },
        intros:   { title: '认证介绍管理', sub: '搜索并编辑三级菜单详情页首屏展示的认证百科介绍' },
        users:    { title: '用户与权限', sub: '普通用户（users）与管理员（admins）分表管理' },
        password: { title: '修改密码',   sub: '修改当前管理员密码；改后所有设备都需要用新密码重新登录' },
        records:  { title: '答题记录',   sub: '全部用户的成绩明细' },
        categories:{ title: '认证分类',   sub: '34 个三级认证分类：题量、难度、上架状态与 SEO' },
        questions: { title: '题库管理',   sub: '按认证分类检索、新增、编辑与删除题目' },
        practice:  { title: '模拟题库',   sub: '按真实考试规则组卷、发布，并查看练习人次与平均分' },
        syllabus:  { title: '考试大纲管理', sub: '按认证维护考试大纲、知识域与知识点配额，跟踪覆盖缺口并发布新版本' },
        rankings:  { title: '排行榜数据', sub: '按日 / 周 / 月查看积分榜' },
        banners:   { title: '广告位管理', sub: '上传首页顶部 Banner，配置文案、跳转与投放时间' }
    };
    var view = document.getElementById('view');
    var titleEl = document.getElementById('page-title');
    var subEl = document.getElementById('page-sub');
    var toastEl = document.getElementById('toast');
    var modal = document.getElementById('modal');
    var modalTitle = document.getElementById('modal-title');
    var modalBody = document.getElementById('modal-body');
    var metaCache = null;
    var me = null;
    var toastTimer = null;

    function esc(value) {
        return String(value === null || value === undefined ? '' : value)
            .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
    }

    async function api(path, options) {
        var opts = Object.assign({ credentials: 'same-origin' }, options || {});
        var res = await fetch(API + path, opts);
        var data = null;
        try { data = await res.json(); } catch (e) { data = null; }
        // 只有带 ADMIN_AUTH_REQUIRED 的 401 才是会话失效；改密时「原密码错误」
        // 也走 4xx，不能让前端误以为掉线而跳登录页。
        if (res.status === 401 && (!data || !data.code || data.code === 'ADMIN_AUTH_REQUIRED')) {
            location.href = '/admin/login';
            throw new Error('管理员会话已失效');
        }
        if (!data) throw new Error('接口返回格式异常');
        if (!res.ok) {
            var err = new Error(data.error || '请求失败');
            err.payload = data;
            err.status = res.status;
            throw err;
        }
        return data;
    }

    function jsonBody(payload) {
        return {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        };
    }

    function toast(message, kind) {
        toastEl.textContent = message;
        toastEl.className = 'toast ' + (kind || '');
        toastEl.hidden = false;
        clearTimeout(toastTimer);
        toastTimer = setTimeout(function () { toastEl.hidden = true; }, 3200);
    }

    function parseHash() {
        // 支持 #syllabus（列表）与 #syllabus/6（详情，第二段为大纲 id）
        var raw = (location.hash || '').replace('#', '').split('?')[0];
        var seg = raw.split('/');
        var key = seg[0] || '';
        return { key: SECTIONS[key] ? key : 'overview', arg: seg[1] || '' };
    }

    function currentSection() {
        return parseHash().key;
    }

    function activateMenu(key) {
        Array.prototype.forEach.call(document.querySelectorAll('#admin-menu button'), function (btn) {
            btn.classList.toggle('active', btn.getAttribute('data-section') === key);
        });
        var cfg = SECTIONS[key] || SECTIONS.overview;
        titleEl.textContent = cfg.title;
        subEl.textContent = cfg.sub;
    }

    function openModal(title, html) {
        modalTitle.textContent = title;
        modalBody.innerHTML = html;
        modal.hidden = false;
    }
    function closeModal() { modal.hidden = true; modalBody.innerHTML = ''; }

    function setsTable(sets) {
        if (!sets || !sets.length) return '<div class="empty">暂无题库，请先在「题库导入」上传 Markdown。</div>';
        var rows = sets.map(function (s) {
            return '<tr>' +
                '<td>' + esc(s.date) + '</td>' +
                '<td>' + esc(s.title) + '</td>' +
                '<td class="muted">' + esc(s.category_path || '未分类') + '</td>' +
                '<td>' + esc(s.question_count) + '</td>' +
                '<td>' + esc(s.record_count) + '</td>' +
                '<td>' + esc(s.wrong_count) + '</td>' +
                '<td><div class="row-actions">' +
                    '<button type="button" class="btn btn-ghost btn-sm" data-action="edit" data-date="' + esc(s.date) + '">编辑</button>' +
                    '<button type="button" class="btn btn-danger btn-sm" data-action="delete" data-date="' + esc(s.date) + '">删除</button>' +
                '</div></td></tr>';
        }).join('');
        return '<table><thead><tr><th>日期</th><th>标题</th><th>所属栏目</th><th>题数</th><th>成绩</th><th>错题</th><th>操作</th></tr></thead><tbody>' + rows + '</tbody></table>';
    }

    function genericTable(rows, labels) {
        if (!rows || !rows.length) return '<div class="empty">暂无数据</div>';
        var keys = Object.keys(rows[0]).filter(function (k) { return k !== 'id'; });
        var head = keys.map(function (k) { return '<th>' + esc((labels && labels[k]) || k) + '</th>'; }).join('');
        var body = rows.map(function (row) {
            return '<tr>' + keys.map(function (k) {
                var val = row[k];
                if (typeof val === 'number' && k.indexOf('accuracy') >= 0) val = (val * 100).toFixed(1) + '%';
                if (val === null || val === undefined || val === '') val = '—';
                return '<td>' + esc(val) + '</td>';
            }).join('') + '</tr>';
        }).join('');
        return '<div style="overflow:auto"><table><thead><tr>' + head + '</tr></thead><tbody>' + body + '</tbody></table></div>';
    }

    // ---------------------------------------------------------------- 栏目三级联动
    function leafPaths(roots) {
        var paths = [];
        function walk(node, path) {
            var p = path.concat([{ label: node.label, slug: node.slug }]);
            if (node.children && node.children.length) {
                node.children.forEach(function (c) { walk(c, p); });
            } else { paths.push(p); }
        }
        (roots || []).forEach(function (r) { walk(r, []); });
        return paths;
    }
    function uniqueNodes(nodes) {
        var seen = {}, out = [];
        nodes.forEach(function (n) { if (n && !seen[n.slug]) { seen[n.slug] = 1; out.push(n); } });
        return out;
    }
    function optionsHtml(nodes, placeholder, selected) {
        return '<option value="">' + esc(placeholder) + '</option>' + uniqueNodes(nodes).map(function (n) {
            return '<option value="' + esc(n.slug) + '"' + (n.slug === selected ? ' selected' : '') + '>' + esc(n.label) + '</option>';
        }).join('');
    }
    function initCategoryPicker(scope, roots, selectedSlug) {
        var s1 = scope.querySelector('[data-level="1"]');
        var s2 = scope.querySelector('[data-level="2"]');
        var s3 = scope.querySelector('[data-level="3"]');
        var hidden = scope.querySelector('[name="category_slug"]');
        if (!s1 || !hidden) return;
        var paths = leafPaths(roots);
        var pre = paths.filter(function (p) { return p.some(function (n) { return n.slug === selectedSlug; }); })[0];

        function reloadLevel2() {
            var c1 = s1.value;
            var level2 = paths.filter(function (p) { return p[0].slug === c1; }).map(function (p) { return p[1]; });
            s2.innerHTML = optionsHtml(level2, '请选择二级', pre && pre[1] ? pre[1].slug : '');
            reloadLevel3();
        }
        function reloadLevel3() {
            var c1 = s1.value, c2 = s2.value;
            var level3 = paths.filter(function (p) { return p[0].slug === c1 && p[1] && p[1].slug === c2 && p[2]; })
                              .map(function (p) { return p[2]; });
            s3.innerHTML = optionsHtml(level3, '请选择三级', pre && pre[2] ? pre[2].slug : '');
            // 二级本身即叶子时，第三级留空
            s3.disabled = !uniqueNodes(level3).length;
            syncValue();
        }
        function syncValue() {
            var c1 = s1.value, c2 = s2.value, c3 = s3.value;
            var hit = paths.filter(function (p) {
                return p[0].slug === c1 && (p.length < 2 || p[1].slug === c2) && (p.length < 3 || p[2].slug === c3);
            })[0];
            var complete = hit && (hit.length === 3 ? !!c3 : hit.length === 2 ? !!c2 : !!c1);
            hidden.value = complete ? hit[hit.length - 1].slug : '';
        }
        s1.innerHTML = optionsHtml(paths.map(function (p) { return p[0]; }), '请选择一级', pre ? pre[0].slug : '');
        reloadLevel2();
        s1.addEventListener('change', function () { pre = null; reloadLevel2(); });
        s2.addEventListener('change', function () { pre = null; reloadLevel3(); });
        s3.addEventListener('change', function () { pre = null; syncValue(); });
        syncValue();
    }

    function pickerHtml() {
        return '<div class="picker-row">' +
            '<div><label>一级栏目</label><select data-level="1"></select></div>' +
            '<div><label>二级栏目</label><select data-level="2"></select></div>' +
            '<div><label>三级栏目</label><select data-level="3"></select></div>' +
            '</div><input type="hidden" name="category_slug" value="">';
    }

    async function getMeta() {
        if (!metaCache) metaCache = (await api('/meta')).data;
        return metaCache;
    }

    // ---------------------------------------------------------------- 各视图
    async function renderOverview() {
        var r = await api('/overview');
        var s = r.data.stats;
        var kpis = [
            ['普通用户', s.user_count], ['题库日期', s.set_count], ['答题记录', s.record_count],
            ['错题总数', s.wrong_count], ['管理员', s.admin_count], ['认证介绍', s.intro_count || 0]
        ].map(function (p) {
            return '<div class="kpi"><div class="num">' + esc(p[1]) + '</div><div class="label">' + esc(p[0]) + '</div></div>';
        }).join('');
        view.innerHTML = '<div class="kpi-grid">' + kpis + '</div>' +
            '<div class="card"><h2>题库清单</h2><p class="hint">可在「题库管理」中逐题编辑或删除。</p>' + setsTable(r.data.sets) + '</div>' +
            '<div class="card"><h2>最近答题记录</h2>' + genericTable(r.data.recent_records, {
                username: '用户', set_date: '题库日期', correct: '答对', total: '总题数',
                accuracy: '正确率', finished_at: '完成时间'
            }) + '</div>';
    }

    async function renderSets() {
        var r = await api('/sets');
        view.innerHTML = '<div class="card"><h2>题库管理</h2><p class="hint">共 ' + r.data.sets.length + ' 个日期的题库；修改题目不会重算历史成绩。</p>' +
            '<div class="btn-row" style="margin-bottom:14px"><button type="button" class="btn" data-go="import">＋ 导入新题库</button>' +
            '<button type="button" class="btn btn-ghost" data-action="reload">刷新列表</button></div>' +
            setsTable(r.data.sets) + '</div>';
    }

    async function renderImport() {
        var meta = await getMeta();
        var today = new Date().toISOString().slice(0, 10);
        view.innerHTML = '<div class="card"><h2>上传 Markdown / JSON 题库</h2>' +
            '<p class="hint">支持 UTF-8 编码的 .md 与 .json 文件；日期可从文件名 / 标题 / JSON 的 date 字段识别，所属栏目必须选到三级菜单的最末一级。导入后试题自动显示在对应菜单下。</p>' +
            '<form id="import-form">' +
                '<div class="form-grid">' +
                    '<div><label for="imp-date">导入日期</label><input type="date" id="imp-date" name="date" value="' + today + '"><span class="field-tip">留空则自动从文件名或正文识别</span></div>' +
                    '<div><label for="imp-title">题库标题</label><input type="text" id="imp-title" name="title" placeholder="留空则用文件名"></div>' +
                    '<div><label for="imp-fmt">题库格式</label><select id="imp-fmt" name="fmt"><option value="">自动识别（推荐）</option><option value="markdown">Markdown</option><option value="json">JSON</option></select></div>' +
                '</div>' +
                '<label>所属栏目（厂商 › 方向 › 等级）</label>' + pickerHtml() +
                '<label for="imp-file">Markdown / JSON 文件</label><input type="file" id="imp-file" name="md_file" accept=".md,.markdown,.txt,.json,text/markdown,application/json" required>' +
                '<div class="btn-row" style="margin-top:18px"><button type="submit" class="btn" id="imp-submit">开始导入</button></div>' +
            '</form></div>' +
            '<div id="import-feedback"></div>';
        initCategoryPicker(view, meta.categories, '');
        var pending = null;
        var feedback = document.getElementById('import-feedback');

        async function submit(payload, overwrite) {
            var form = new FormData();
            Object.keys(payload).forEach(function (k) { form.append(k, payload[k]); });
            if (overwrite) form.append('confirm_overwrite', '1');
            return await api('/import', { method: 'POST', body: form });
        }
        function snapshot() {
            var file = document.getElementById('imp-file').files[0];
            var fmtSelect = document.getElementById('imp-fmt');
            return {
                date: document.getElementById('imp-date').value,
                title: document.getElementById('imp-title').value,
                category_slug: view.querySelector('[name="category_slug"]').value,
                fmt: fmtSelect ? fmtSelect.value : '',
                file: file
            };
        }
        document.getElementById('import-form').addEventListener('submit', async function (e) {
            e.preventDefault();
            var snap = snapshot();
            var payload = { date: snap.date, title: snap.title, category_slug: snap.category_slug, fmt: snap.fmt, md_file: snap.file };
            if (!snap.category_slug) { toast('请选择完整的三级栏目', 'err'); return; }
            var btn = document.getElementById('imp-submit');
            btn.disabled = true; btn.textContent = '导入中…';
            try {
                var r = await submit(payload, false);
                feedback.innerHTML = '<div class="card"><h2>导入完成</h2><p>' + esc(r.message) + '</p></div>';
                toast(r.message, 'ok');
                pending = null;
            } catch (err) {
                if (err.status === 409 && err.payload && err.payload.reason === 'exists') {
                    pending = err.payload.pending_content;
                    feedback.innerHTML = '<div class="card"><h2>该日期题库已存在</h2>' +
                        '<div class="notice">覆盖会替换原题库及其题目，历史成绩不会自动重算。请确认后再继续。</div>' +
                        '<div class="btn-row"><button type="button" class="btn btn-danger" id="imp-overwrite">确认覆盖导入</button>' +
                        '<button type="button" class="btn btn-ghost" id="imp-cancel">取消</button></div></div>';
                    document.getElementById('imp-cancel').onclick = function () { feedback.innerHTML = ''; pending = null; };
                    document.getElementById('imp-overwrite').onclick = async function () {
                        try {
                            var p = snapshot();
                            var r2 = await submit({
                                date: p.date, title: p.title, category_slug: p.category_slug,
                                fmt: p.fmt, markdown: pending
                            }, true);
                            feedback.innerHTML = '<div class="card"><h2>覆盖导入完成</h2><p>' + esc(r2.message) + '</p></div>';
                            toast(r2.message, 'ok');
                            pending = null;
                        } catch (e2) { toast(e2.message, 'err'); }
                    };
                } else {
                    toast(err.message, 'err');
                }
            } finally {
                btn.disabled = false; btn.textContent = '开始导入';
            }
        });
    }

    function adminsTable(rows) {
        if (!rows || !rows.length) return '<div class="empty">暂无管理员</div>';
        var currentId = me ? me.id : null;
        var body = rows.map(function (a) {
            var isSelf = currentId !== null && Number(a.id) === Number(currentId);
            var action = isSelf
                ? '<button type="button" class="btn btn-ghost btn-sm" data-go="password">修改我的密码</button>'
                : '<button type="button" class="btn btn-ghost btn-sm" data-reset="' + esc(a.id) +
                  '" data-name="' + esc(a.username) + '">重置密码</button>';
            return '<tr>' +
                '<td>' + esc(a.username) + (isSelf ? '<span class="tag-self">当前登录</span>' : '') + '</td>' +
                '<td>' + esc(a.role || 'admin') + '</td>' +
                '<td>' + esc(a.status || 'active') + '</td>' +
                '<td class="muted">' + esc(a.last_login_at || '—') + '</td>' +
                '<td class="muted">' + esc(a.created_at || '—') + '</td>' +
                '<td><div class="row-actions">' + action + '</div></td></tr>';
        }).join('');
        return '<div style="overflow:auto"><table><thead><tr><th>管理员账号</th><th>角色</th><th>状态</th>' +
            '<th>最近登录</th><th>创建时间</th><th>操作</th></tr></thead><tbody>' + body + '</tbody></table></div>';
    }

    function openResetPassword(id, username) {
        openModal('重置「' + username + '」的密码',
            '<form id="reset-form">' +
                '<label for="rs-new">新密码</label>' +
                '<input type="password" id="rs-new" autocomplete="new-password" required>' +
                '<span class="field-tip">8-64 位，需同时包含字母和数字</span>' +
                '<label for="rs-confirm">确认新密码</label>' +
                '<input type="password" id="rs-confirm" autocomplete="new-password" required>' +
                '<label for="rs-operator">你的密码（确认是本人操作）</label>' +
                '<input type="password" id="rs-operator" autocomplete="current-password" required>' +
                '<p class="field-msg is-err" id="rs-msg" hidden></p>' +
                '<div class="btn-row" style="margin-top:18px"><button type="submit" class="btn">确认重置</button>' +
                '<button type="button" class="btn btn-ghost" data-close>取消</button></div>' +
            '</form>');
        var msg = document.getElementById('rs-msg');
        function show(text) { msg.textContent = text; msg.hidden = false; }
        document.getElementById('reset-form').addEventListener('submit', async function (e) {
            e.preventDefault();
            msg.hidden = true;
            var newPwd = document.getElementById('rs-new').value;
            var confirmPwd = document.getElementById('rs-confirm').value;
            var operatorPwd = document.getElementById('rs-operator').value;
            if (newPwd !== confirmPwd) { show('两次输入的新密码不一致'); return; }
            try {
                var res = await api('/admins/' + encodeURIComponent(id) + '/password', jsonBody({
                    new_password: newPwd,
                    confirm_password: confirmPwd,
                    operator_password: operatorPwd
                }));
                closeModal();
                toast(res.message, 'ok');
                await renderUsers();
            } catch (err) { show(err.message); }
        });
    }

    async function renderUsers() {
        var r = await api('/users');
        view.innerHTML = '<div class="card"><h2>普通用户（users 表）</h2>' + genericTable(r.data.users, {
            username: '用户名', role: '角色', record_count: '答题次数',
            avg_accuracy: '平均正确率', wrong_count: '错题数',
            created_at: '注册时间', last_login_at: '最近登录'
        }) + '</div>' +
        '<div class="card"><h2>管理员账号（admins 表）</h2>' +
        '<p class="hint">重置他人密码需要输入你自己的密码确认；被重置的账号在其他设备上的登录会立即失效。</p>' +
        adminsTable(r.data.admins) + '<form id="admin-create" class="form-grid" style="margin-top:16px">' +
            '<div><label>新增管理员账号</label><input type="text" name="username" required></div>' +
            '<div><label>初始密码（8-64 位，含字母和数字）</label><input type="password" name="password" required></div>' +
            '<div style="align-self:end"><button type="submit" class="btn">创建管理员</button></div>' +
        '</form></div>';
        document.getElementById('admin-create').addEventListener('submit', async function (e) {
            e.preventDefault();
            var f = new FormData(e.target);
            try {
                var res = await api('/admins', jsonBody({ username: f.get('username'), password: f.get('password') }));
                toast(res.message, 'ok');
                await renderUsers();
            } catch (err) { toast(err.message, 'err'); }
        });
        Array.prototype.forEach.call(view.querySelectorAll('[data-reset]'), function (btn) {
            btn.addEventListener('click', function () {
                openResetPassword(btn.getAttribute('data-reset'), btn.getAttribute('data-name'));
            });
        });
    }

    async function renderPassword() {
        view.innerHTML = '<div class="card" style="max-width:560px">' +
            '<h2>修改管理员密码</h2>' +
            '<p class="hint">当前账号：<b>' + esc(me ? me.username : '') + '</b>。新密码需 8-64 位，且同时包含字母和数字。</p>' +
            '<form id="pwd-form">' +
                '<label for="pwd-old">原密码</label>' +
                '<input type="password" id="pwd-old" autocomplete="current-password" required>' +
                '<label for="pwd-new">新密码</label>' +
                '<input type="password" id="pwd-new" autocomplete="new-password" required>' +
                '<span class="field-tip">不能与原密码相同，也不能包含空格</span>' +
                '<label for="pwd-confirm">确认新密码</label>' +
                '<input type="password" id="pwd-confirm" autocomplete="new-password" required>' +
                '<p class="field-msg is-err" id="pwd-msg" hidden></p>' +
                '<div class="btn-row" style="margin-top:18px">' +
                    '<button type="submit" class="btn" id="pwd-submit">保存新密码</button>' +
                '</div>' +
            '</form></div>' +
            '<div class="card" style="max-width:560px"><h2>改密后会怎样</h2>' +
            '<p class="hint">当前会话立即退出，其他设备上的管理端登录也会失效，需要用新密码重新登录。' +
            '如果忘记密码，可以请另一位管理员在「用户与权限」中重置。</p></div>';
        var msg = document.getElementById('pwd-msg');
        var btn = document.getElementById('pwd-submit');
        function show(text) { msg.textContent = text; msg.hidden = false; }
        document.getElementById('pwd-form').addEventListener('submit', async function (e) {
            e.preventDefault();
            msg.hidden = true;
            var oldPwd = document.getElementById('pwd-old').value;
            var newPwd = document.getElementById('pwd-new').value;
            var confirmPwd = document.getElementById('pwd-confirm').value;
            if (newPwd.length < 8 || newPwd.length > 64) { show('密码长度需为 8-64 位'); return; }
            if (!/[A-Za-z]/.test(newPwd) || !/\d/.test(newPwd)) { show('密码需同时包含字母和数字'); return; }
            if (/\s/.test(newPwd)) { show('密码不能包含空格'); return; }
            if (newPwd === oldPwd) { show('新密码不能与原密码相同'); return; }
            if (newPwd !== confirmPwd) { show('两次输入的新密码不一致'); return; }
            btn.disabled = true;
            btn.textContent = '正在保存…';
            try {
                var res = await api('/password', jsonBody({
                    old_password: oldPwd,
                    new_password: newPwd,
                    confirm_password: confirmPwd
                }));
                toast(res.message || '密码已修改', 'ok');
                setTimeout(function () { location.href = res.redirect || '/admin/login?pwd=1'; }, 900);
            } catch (err) {
                show(err.message);
                btn.disabled = false;
                btn.textContent = '保存新密码';
            }
        });
    }

    async function renderRecords() {
        var r = await api('/records');
        view.innerHTML = '<div class="card"><h2>全部答题记录</h2><p class="hint">共 ' + r.data.records.length + ' 条</p>' +
            genericTable(r.data.records, {
                username: '用户', set_date: '题库日期', correct: '答对', wrong: '答错',
                total: '总题数', accuracy: '正确率', duration: '用时(秒)', finished_at: '完成时间'
            }) + '</div>';
    }

    // ---------------------------------------------------------------- 认证介绍管理（五段式 CMS）
    var introItems = [];

    async function renderIntros(keyword) {
        var q = keyword || '';
        var r = await api('/intros' + (q ? '?q=' + encodeURIComponent(q) : ''));
        introItems = r.data.items || [];
        var rows = introItems.map(function (it) {
            var text = it.positioning || it.summary || '';
            var brief = text.length > 60 ? text.slice(0, 60) + '…' : text;
            var level = it.level_name ? ' / ' + it.level_name : '';
            return '<tr>' +
                '<td><b>' + esc(it.cert_name) + '</b><div class="muted">' + esc(it.path_slug) + '</div></td>' +
                '<td class="muted">' + esc(it.vendor_name) + '<br>' + esc(it.direction_name) + esc(level) + '</td>' +
                '<td>' + esc(it.difficulty || it.cat_difficulty || '') + '</td>' +
                '<td class="intro-cell">' + (it.intro_id ? esc(brief) : '<span class="tag">未配置</span>') + '</td>' +
                '<td class="muted">' + esc(it.updated_at || '系统预置') +
                    (it.updated_by ? '<br>' + esc(it.updated_by) : '') + '</td>' +
                '<td><button type="button" class="btn btn-ghost btn-sm" data-intro-edit="' + it.category_id + '">编辑</button></td>' +
                '</tr>';
        }).join('');
        view.innerHTML = '<div class="card"><h2>认证介绍管理</h2>' +
            '<p class="hint">共 ' + esc(r.data.total) + ' 个认证分类。这里的「认证定位 / 适合人群 / 考试方向 / 难度 / 备考建议」' +
            '会直接渲染在用户端三级认证页首屏，保存后立即生效；未配置时回退到系统预置文案。</p>' +
            '<form id="intro-search" class="intro-search">' +
                '<input type="search" name="q" value="' + esc(q) + '" placeholder="搜索认证名称 / 厂商 / 路径">' +
                '<button type="submit" class="btn">搜索</button>' +
                (q ? '<button type="button" class="btn btn-ghost" id="intro-clear">清空</button>' : '') +
            '</form>' +
            (introItems.length
                ? '<div style="overflow:auto"><table><thead><tr><th>认证名称</th><th>厂商 / 方向</th><th>难度</th>' +
                  '<th>认证定位</th><th>最近更新</th><th>操作</th></tr></thead><tbody>' + rows + '</tbody></table></div>'
                : '<div class="empty">没有匹配的认证分类</div>') +
            '</div>';
        document.getElementById('intro-search').addEventListener('submit', function (e) {
            e.preventDefault();
            renderIntros(String(new FormData(e.target).get('q') || ''))
                .catch(function (err) { toast(err.message, 'err'); });
        });
        var clear = document.getElementById('intro-clear');
        if (clear) clear.addEventListener('click', function () {
            renderIntros('').catch(function (err) { toast(err.message, 'err'); });
        });
        Array.prototype.forEach.call(view.querySelectorAll('[data-intro-edit]'), function (btn) {
            btn.addEventListener('click', function () {
                var item = introItems.filter(function (x) {
                    return String(x.category_id) === btn.getAttribute('data-intro-edit');
                })[0];
                if (item) openIntroEditor(item);
            });
        });
    }

    function openIntroEditor(it) {
        var difficulty = it.difficulty || it.cat_difficulty || '进阶';
        openModal('编辑认证介绍 · ' + it.cert_name,
            '<div class="notice">' + esc(it.path_slug) + ' · ' + esc(it.vendor_name) + ' › ' +
            esc(it.direction_name) + (it.level_name ? ' › ' + esc(it.level_name) : '') +
            '。五个字段都会展示在用户端认证页首屏，保存后立即生效。</div>' +
            '<form id="intro-edit-form">' +
                '<label>认证定位</label><textarea name="positioning" rows="3" required>' + esc(it.positioning || '') + '</textarea>' +
                '<label>适合人群</label><textarea name="audience" rows="2" required>' + esc(it.audience || '') + '</textarea>' +
                '<label>考试方向</label><textarea name="exam_topics" rows="3" required>' + esc(it.exam_topics || '') + '</textarea>' +
                '<div class="form-grid" style="margin-top:10px">' +
                    '<div><label>难度</label><select name="difficulty">' +
                        ['入门', '进阶', '高级', '专家'].map(function (d) {
                            return '<option value="' + d + '"' + (d === difficulty ? ' selected' : '') + '>' + d + '</option>';
                        }).join('') + '</select></div>' +
                    '<div><label>资料来源</label><input type="text" name="source" value="' + esc(it.source || '') + '"></div>' +
                '</div>' +
                '<label>备考建议</label><textarea name="advice" rows="3" required>' + esc(it.advice || '') + '</textarea>' +
                '<label>一句话摘要（用于 SEO 描述兜底与首页卡片）</label>' +
                '<textarea name="summary" rows="2">' + esc(it.summary || '') + '</textarea>' +
                '<div class="btn-row" style="margin-top:16px"><button type="submit" class="btn">保存介绍</button>' +
                '<button type="button" class="btn btn-ghost" data-close>取消</button></div></form>');
        document.getElementById('intro-edit-form').addEventListener('submit', async function (e) {
            e.preventDefault();
            var f = new FormData(e.target);
            try {
                var res = await api('/intros/' + it.category_id, jsonBody({
                    positioning: f.get('positioning'), audience: f.get('audience'),
                    exam_topics: f.get('exam_topics'), difficulty: f.get('difficulty'),
                    advice: f.get('advice'), summary: f.get('summary'), source: f.get('source')
                }));
                toast(res.message, 'ok');
                closeModal();
                await renderIntros('');
            } catch (err) { toast(err.message, 'err'); }
        });
    }

    // ---------------------------------------------------------------- 编辑 / 删除
    async function openEditor(date) {
        var r = await api('/sets/' + encodeURIComponent(date));
        var d = r.data;
        var meta = await getMeta();
        var typeOptions = Object.keys(meta.type_labels).map(function (code) {
            return { code: code, label: meta.type_labels[code] };
        });
        var questions = d.questions.map(function (q) {
            var opts = (q.letters || []).map(function (letter) {
                return '<div class="option-row"><span>' + esc(letter) + '.</span>' +
                    '<input type="text" name="q_' + q.id + '_option_' + esc(letter) + '" value="' + esc(q.options[letter] || '') + '" placeholder="选项内容（留空忽略）"></div>';
            }).join('');
            var types = typeOptions.map(function (t) {
                return '<option value="' + esc(t.code) + '"' + (t.code === q.type ? ' selected' : '') + '>' + esc(t.label) + '</option>';
            }).join('');
            return '<div class="q-card" id="q-card-' + q.id + '"><h3>第 ' + esc(q.set_index) + ' 题 <span class="muted">ID ' + q.id + '</span>' +
                '<label class="del"><input type="checkbox" name="q_' + q.id + '_delete" value="1" onchange="this.closest(\'.q-card\').classList.toggle(\'marked\', this.checked)"> 删除本题</label></h3>' +
                '<label>题型</label><select name="q_' + q.id + '_type">' + types + '</select>' +
                '<label>题干</label><textarea name="q_' + q.id + '_question" rows="2" required>' + esc(q.question) + '</textarea>' +
                '<label>选项</label>' + opts +
                '<label>正确答案</label><input type="text" name="q_' + q.id + '_answer" value="' + esc((q.answer || []).join('')) + '" required>' +
                '<label>解析</label><textarea name="q_' + q.id + '_explanation" rows="3">' + esc(q.explanation || '') + '</textarea></div>';
        }).join('');

        openModal('编辑题库 · ' + date,
            '<div class="notice">当前 ' + esc(d.stats.question_count) + ' 道题、' + esc(d.stats.record_count) +
            ' 条成绩、' + esc(d.stats.wrong_count) + ' 条错题。修改题目不会重算历史成绩。</div>' +
            '<form id="edit-form"><div class="form-grid">' +
                '<div><label>日期</label><input type="date" name="set_date" value="' + esc(date) + '" required></div>' +
                '<div><label>标题</label><input type="text" name="set_title" value="' + esc(d.set.title) + '" required></div>' +
            '</div><label>所属栏目（不选表示保持原归属：' + esc(d.set.category_path || '未分类') + '）</label>' + pickerHtml() +
            '<h2 style="font-size:15px;margin-top:18px">题目内容</h2>' + questions +
            '<div class="btn-row" style="margin-top:16px"><button type="submit" class="btn">保存修改</button>' +
            '<button type="button" class="btn btn-ghost" data-close>取消</button></div></form>');
        initCategoryPicker(modalBody, meta.categories, '');
        document.getElementById('edit-form').addEventListener('submit', async function (e) {
            e.preventDefault();
            try {
                var res = await api('/sets/' + encodeURIComponent(date), { method: 'POST', body: new FormData(e.target) });
                toast(res.message, 'ok');
                closeModal();
                render();
            } catch (err) { toast(err.message, 'err'); }
        });
    }

    async function openDelete(date) {
        var r = await api('/sets/' + encodeURIComponent(date) + '/delete-preview');
        var s = r.data.stats;
        openModal('删除题库 · ' + date,
            '<div class="notice">将永久删除「' + esc(r.data.set.title) + '」：' + esc(s.question_count) + ' 道题、' +
            esc(s.record_count) + ' 条成绩、' + esc(s.wrong_count) + ' 条错题，且不可恢复。</div>' +
            '<label>请输入日期 <b>' + esc(date) + '</b> 以确认</label>' +
            '<input type="text" id="confirm-date" placeholder="' + esc(date) + '">' +
            '<div class="btn-row" style="margin-top:16px"><button type="button" class="btn btn-danger" id="confirm-delete">确认删除</button>' +
            '<button type="button" class="btn btn-ghost" data-close>取消</button></div>');
        document.getElementById('confirm-delete').addEventListener('click', async function () {
            var value = document.getElementById('confirm-date').value.trim();
            if (value !== date) { toast('请准确输入日期后再删除', 'err'); return; }
            try {
                var res = await api('/sets/' + encodeURIComponent(date), {
                    method: 'DELETE', headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ confirm_text: value })
                });
                toast(res.message, 'ok');
                closeModal();
                render();
            } catch (err) { toast(err.message, 'err'); }
        });
    }


    // ================================================================
    // 认证题库网 v2：认证分类 / 题库管理 / 题库导入 / 排行榜
    // ================================================================
    async function loadCategoryOptions() {
        var res = await api('/cert-categories');
        return res.data.items || [];
    }

    function categoryOptionsHtml(items, selected) {
        var byVendor = {};
        items.forEach(function (c) {
            (byVendor[c.vendor_name] = byVendor[c.vendor_name] || []).push(c);
        });
        return Object.keys(byVendor).map(function (vendor) {
            return '<optgroup label="' + esc(vendor) + '">' + byVendor[vendor].map(function (c) {
                return '<option value="' + c.id + '"' +
                    (String(selected) === String(c.id) ? ' selected' : '') + '>' +
                    esc(c.cert_name) + '（' + c.question_count + ' 题）</option>';
            }).join('') + '</optgroup>';
        }).join('');
    }

    async function renderCategories(keyword) {
        var res = await api('/cert-categories' + (keyword ? '?q=' + encodeURIComponent(keyword) : ''));
        var items = res.data.items || [];
        var rows = items.map(function (c) {
            return '<tr>' +
                '<td><b>' + esc(c.cert_name) + '</b><div class="muted">' + esc(c.path_slug) +
                    (c.exam_code ? ' · ' + esc(c.exam_code) : '') + '</div></td>' +
                '<td>' + esc(c.vendor_name) + ' / ' + esc(c.direction_name) + '</td>' +
                '<td>' + esc(c.question_count) + '</td>' +
                '<td>' + esc(c.difficulty) + '</td>' +
                '<td>' + (c.status === 'active' ? '<span class="tag">上架</span>' : '<span class="tag">下架</span>') + '</td>' +
                '<td><div class="row-actions"><button type="button" class="btn btn-ghost btn-sm" data-cat-edit="' + c.id + '">编辑</button></div></td>' +
                '</tr>';
        }).join('');
        view.innerHTML = '<div class="card">' +
            '<div style="display:flex;gap:10px;margin-bottom:14px;flex-wrap:wrap">' +
                '<input id="cat-q" type="text" placeholder="搜索认证名称 / 路径 / 考试代码" style="flex:1;min-width:220px" value="' + esc(keyword || '') + '">' +
                '<button type="button" class="btn" id="cat-search">搜索</button>' +
            '</div>' +
            '<div class="muted" style="margin-bottom:10px">共 ' + items.length + ' 个认证分类，题库总量 ' +
                esc((res.data.stats || {}).questions || 0) + ' 道</div>' +
            '<table><thead><tr><th>认证</th><th>厂商 / 方向</th><th>题量</th><th>难度</th><th>状态</th><th>操作</th></tr></thead>' +
            '<tbody>' + rows + '</tbody></table></div>';
        document.getElementById('cat-search').addEventListener('click', function () {
            renderCategories(document.getElementById('cat-q').value.trim()).catch(function (e) { toast(e.message, 'err'); });
        });
        document.getElementById('cat-q').addEventListener('keydown', function (e) {
            if (e.key === 'Enter') { e.preventDefault(); document.getElementById('cat-search').click(); }
        });
        Array.prototype.forEach.call(view.querySelectorAll('[data-cat-edit]'), function (btn) {
            btn.addEventListener('click', function () {
                var item = items.filter(function (c) { return String(c.id) === btn.getAttribute('data-cat-edit'); })[0];
                if (item) openCategoryEditor(item);
            });
        });
    }

    function openCategoryEditor(c) {
        openModal('编辑认证分类 · ' + c.cert_name,
            '<div class="notice">分类名称与 SEO 会直接展示在用户端认证页；下架后该认证不再允许开始答题。</div>' +
            '<form id="cat-form">' +
                '<label>认证名称</label><input type="text" name="cert_name" value="' + esc(c.cert_name) + '" required>' +
                '<div class="form-grid" style="margin-top:10px">' +
                    '<div><label>考试代码</label><input type="text" name="exam_code" value="' + esc(c.exam_code) + '"></div>' +
                    '<div><label>难度</label><select name="difficulty">' +
                        ['入门', '进阶', '高级', '专家'].map(function (d) {
                            return '<option value="' + d + '"' + (d === c.difficulty ? ' selected' : '') + '>' + d + '</option>';
                        }).join('') + '</select></div>' +
                '</div>' +
                '<div class="form-grid" style="margin-top:10px">' +
                    '<div><label>状态</label><select name="status">' +
                        '<option value="active"' + (c.status === 'active' ? ' selected' : '') + '>上架</option>' +
                        '<option value="hidden"' + (c.status !== 'active' ? ' selected' : '') + '>下架</option>' +
                    '</select></div>' +
                    '<div><label>排序</label><input type="number" name="sort_order" value="' + esc(c.sort_order) + '"></div>' +
                '</div>' +
                '<label style="margin-top:10px">SEO 标题</label><input type="text" name="seo_title" value="' + esc(c.seo_title) + '">' +
                '<label>SEO 关键词</label><input type="text" name="seo_keywords" value="' + esc(c.seo_keywords) + '">' +
                '<label>SEO 描述</label><textarea name="seo_description" rows="2">' + esc(c.seo_description) + '</textarea>' +
                '<div class="btn-row" style="margin-top:16px"><button type="submit" class="btn">保存</button>' +
                '<button type="button" class="btn btn-ghost" data-close>取消</button></div>' +
            '</form>');
        document.getElementById('cat-form').addEventListener('submit', async function (e) {
            e.preventDefault();
            var f = new FormData(e.target);
            try {
                var res = await api('/cert-categories/' + c.id, jsonBody({
                    cert_name: f.get('cert_name'), exam_code: f.get('exam_code'),
                    difficulty: f.get('difficulty'), status: f.get('status'),
                    sort_order: f.get('sort_order'), seo_title: f.get('seo_title'),
                    seo_keywords: f.get('seo_keywords'), seo_description: f.get('seo_description')
                }));
                toast(res.message, 'ok');
                closeModal();
                await renderCategories('');
            } catch (err) { toast(err.message, 'err'); }
        });
    }

    async function renderQuestions(keyword, categoryId, page) {
        var cats = await loadCategoryOptions();
        var query = '?page=' + (page || 1);
        if (categoryId) query += '&category_id=' + encodeURIComponent(categoryId);
        if (keyword) query += '&q=' + encodeURIComponent(keyword);
        var res = await api('/questions' + query);
        var d = res.data;
        var rows = (d.questions || []).map(function (q) {
            return '<tr>' +
                '<td style="max-width:420px"><b>' + esc(q.question) + '</b><div class="muted">ID ' + q.id +
                    ' · 答案 ' + esc(q.answer) + '</div></td>' +
                '<td>' + esc(q.cert_name || '') + '</td>' +
                '<td>' + ({ single: '单选', multiple: '多选', judge: '判断' }[q.type] || q.type) + '</td>' +
                '<td>' + esc(q.difficulty) + '</td>' +
                '<td><div class="row-actions">' +
                    '<button type="button" class="btn btn-ghost btn-sm" data-q-edit="' + q.id + '">编辑</button>' +
                    '<button type="button" class="btn btn-danger btn-sm" data-q-del="' + q.id + '">删除</button>' +
                '</div></td></tr>';
        }).join('');
        view.innerHTML = '<div class="card">' +
            '<div style="display:flex;gap:10px;margin-bottom:14px;flex-wrap:wrap;align-items:center">' +
                '<select id="q-cat" style="min-width:220px"><option value="">全部分类</option>' +
                    categoryOptionsHtml(cats, categoryId) + '</select>' +
                '<input id="q-kw" type="text" placeholder="搜索题干 / 解析" value="' + esc(keyword || '') + '" style="flex:1;min-width:180px">' +
                '<button type="button" class="btn btn-ghost" id="q-search">搜索</button>' +
                '<button type="button" class="btn" id="q-new">+ 新增题目</button>' +
            '</div>' +
            '<div class="muted" style="margin-bottom:10px">共 ' + d.total + ' 道题 · 第 ' + d.page + '/' + d.pages + ' 页</div>' +
            '<table><thead><tr><th>题目</th><th>认证分类</th><th>题型</th><th>难度</th><th>操作</th></tr></thead>' +
            '<tbody>' + rows + (rows ? '' : '<tr><td colspan="5" class="empty">暂无题目</td></tr>') + '</tbody></table>' +
            '<div class="btn-row" style="margin-top:14px">' +
                (d.page > 1 ? '<button type="button" class="btn btn-ghost btn-sm" id="q-prev">上一页</button>' : '') +
                (d.page < d.pages ? '<button type="button" class="btn btn-ghost btn-sm" id="q-next">下一页</button>' : '') +
            '</div></div>';
        var catSel = document.getElementById('q-cat');
        document.getElementById('q-search').addEventListener('click', function () {
            renderQuestions(document.getElementById('q-kw').value.trim(), catSel.value, 1).catch(function (e) { toast(e.message, 'err'); });
        });
        catSel.addEventListener('change', function () {
            renderQuestions(document.getElementById('q-kw').value.trim(), catSel.value, 1).catch(function (e) { toast(e.message, 'err'); });
        });
        document.getElementById('q-new').addEventListener('click', function () {
            openQuestionEditor(null, cats, catSel.value || (cats[0] && cats[0].id));
        });
        if (document.getElementById('q-prev')) {
            document.getElementById('q-prev').addEventListener('click', function () {
                renderQuestions(keyword, catSel.value, d.page - 1).catch(function (e) { toast(e.message, 'err'); });
            });
        }
        if (document.getElementById('q-next')) {
            document.getElementById('q-next').addEventListener('click', function () {
                renderQuestions(keyword, catSel.value, d.page + 1).catch(function (e) { toast(e.message, 'err'); });
            });
        }
        Array.prototype.forEach.call(view.querySelectorAll('[data-q-edit]'), function (btn) {
            btn.addEventListener('click', async function () {
                try {
                    var id = btn.getAttribute('data-q-edit');
                    var one = await api('/questions?page=1&q=');
                    var found = (one.data.questions || []).filter(function (q) { return String(q.id) === id; })[0];
                    if (!found) {
                        var list = await api('/questions?page=1&category_id=' + encodeURIComponent(catSel.value || ''));
                        found = (list.data.questions || []).filter(function (q) { return String(q.id) === id; })[0];
                    }
                    if (found) openQuestionEditor(found, cats, found.cert_category_id);
                } catch (err) { toast(err.message, 'err'); }
            });
        });
        Array.prototype.forEach.call(view.querySelectorAll('[data-q-del]'), function (btn) {
            btn.addEventListener('click', async function () {
                if (!confirm('确认删除这道题？删除后不可恢复。')) return;
                try {
                    var res = await api('/questions/' + btn.getAttribute('data-q-del') + '/delete', { method: 'POST' });
                    toast(res.message, 'ok');
                    await renderQuestions(keyword, catSel.value, d.page);
                } catch (err) { toast(err.message, 'err'); }
            });
        });
    }

    function openQuestionEditor(q, cats, defaultCategory) {
        var options = q ? q.options : { A: '', B: '', C: '', D: '' };
        var optionRows = ['A', 'B', 'C', 'D'].map(function (key) {
            return '<div class="option-row"><span>' + key + '.</span><input type="text" name="opt_' + key +
                '" value="' + esc(options[key] || '') + '"></div>';
        }).join('');
        openModal(q ? '编辑题目 · ID ' + q.id : '新增题目',
            '<form id="q-form">' +
                '<label>认证分类</label><select name="category_id" required>' +
                    categoryOptionsHtml(cats, q ? q.cert_category_id : defaultCategory) + '</select>' +
                '<div class="form-grid" style="margin-top:10px">' +
                    '<div><label>题型</label><select name="type">' +
                        [['single', '单选题'], ['multiple', '多选题'], ['judge', '判断题']].map(function (t) {
                            return '<option value="' + t[0] + '"' + (q && q.type === t[0] ? ' selected' : '') + '>' + t[1] + '</option>';
                        }).join('') + '</select></div>' +
                    '<div><label>难度</label><select name="difficulty">' +
                        ['易', '中', '难'].map(function (d) {
                            return '<option value="' + d + '"' + (q && q.difficulty === d ? ' selected' : '') + '>' + d + '</option>';
                        }).join('') + '</select></div>' +
                '</div>' +
                '<label style="margin-top:10px">题干</label><textarea name="question" rows="3" required>' + esc(q ? q.question : '') + '</textarea>' +
                '<label>选项</label>' + optionRows +
                '<label>正确答案（多选写 A,B）</label><input type="text" name="answer" value="' + esc(q ? q.answer : '') + '" required>' +
                '<label>解析</label><textarea name="explanation" rows="3">' + esc(q ? q.explanation : '') + '</textarea>' +
                '<div class="btn-row" style="margin-top:16px"><button type="submit" class="btn">保存</button>' +
                '<button type="button" class="btn btn-ghost" data-close>取消</button></div>' +
            '</form>');
        document.getElementById('q-form').addEventListener('submit', async function (e) {
            e.preventDefault();
            var f = new FormData(e.target);
            var optionsObj = {};
            ['A', 'B', 'C', 'D'].forEach(function (key) {
                var value = String(f.get('opt_' + key) || '').trim();
                if (value) optionsObj[key] = value;
            });
            var body = {
                category_id: f.get('category_id'),
                type: f.get('type'),
                difficulty: f.get('difficulty'),
                question: f.get('question'),
                options: optionsObj,
                answer: f.get('answer'),
                explanation: f.get('explanation')
            };
            try {
                var res = q
                    ? await api('/questions/' + q.id, jsonBody(body))
                    : await api('/questions', jsonBody(body));
                toast(res.message, 'ok');
                closeModal();
                await renderQuestions('', body.category_id, 1);
            } catch (err) { toast(err.message, 'err'); }
        });
    }

    async function renderBankImport() {
        var cats = await loadCategoryOptions();
        function optionsFor(mode) {
            var list = cats.filter(function (c) {
                var isInterview = c.vendor_slug === 'interview' || String(c.path_slug || '').indexOf('interview/') === 0;
                return mode === 'interview' ? isInterview : !isInterview;
            });
            return categoryOptionsHtml(list, '');
        }
        view.innerHTML = '<div class="card">' +
            '<div class="notice">导入前必须选择分类：' +
                '<b>认证题库</b>（选择题）导入后会双写旧题库并自动生成已发布的「模拟题库」，题目同时进入该认证的模拟题库与每日答题抽题池；' +
                '<b>面试题库</b>（问答题）会按方向生成「面试刷题集」，题干公开、答案仅登录可见。' +
            '</div>' +
            '<form id="bank-import-form">' +
                '<label>题库类型</label><select name="bank_mode" id="bank-mode">' +
                    '<option value="exam">认证题库（单选 / 多选）</option>' +
                    '<option value="interview">面试题库（问答题，含参考答案 / 关键点 / 追问）</option>' +
                '</select>' +
                '<label style="margin-top:12px">认证分类（必选）</label><select name="category_id" id="bank-category" required>' +
                    '<option value="">请选择认证分类</option>' + optionsFor('exam') + '</select>' +
                '<label style="margin-top:12px">上传文件（Markdown / JSON）</label>' +
                '<input type="file" name="file" accept=".md,.markdown,.json,.txt">' +
                '<label style="margin-top:12px">或粘贴题目内容</label>' +
                '<textarea name="markdown" rows="10" placeholder="选择题：支持 Markdown 题目格式或 JSON questions 数组；面试题：按「## 方向名 / ### Q1 题干 / **参考答案** / **关键点** / **追问**」组织"></textarea>' +
                '<label style="margin-top:12px"><input type="checkbox" name="overwrite" value="1"> 覆盖该分类下的现有题目（仅替换自动导入的同名题库）</label>' +
                '<div class="btn-row" style="margin-top:16px"><button type="submit" class="btn">开始导入</button></div>' +
            '</form><div id="import-result" style="margin-top:16px"></div></div>';
        var modeSelect = document.getElementById('bank-mode');
        var categorySelect = document.getElementById('bank-category');
        modeSelect.addEventListener('change', function () {
            var isInterview = modeSelect.value === 'interview';
            categorySelect.innerHTML = '<option value="">' + (isInterview ? '请选择面试方向' : '请选择认证分类') + '</option>' +
                optionsFor(modeSelect.value);
            categorySelect.required = true;
        });
        document.getElementById('bank-import-form').addEventListener('submit', async function (e) {
            e.preventDefault();
            var form = e.target;
            var data = new FormData(form);
            if (!data.get('category_id')) {
                toast(modeSelect.value === 'interview' ? '请选择面试方向' : '请选择认证分类', 'err');
                return;
            }
            var btn = form.querySelector('button[type=submit]');
            btn.disabled = true; btn.textContent = '导入中…';
            try {
                var res = await api('/bank/import', { method: 'POST', body: data });
                var d = res.data || {};
                var practice = d.practice_bank || {};
                var extra = '';
                if (d.bank_mode === 'interview') {
                    extra = practice.name
                        ? '（面试题库：' + esc(practice.name) + '，' + esc(practice.inserted || 0) + ' 题，已发布）'
                        : (practice.reason ? '（' + esc(practice.reason) + '）' : '');
                }
                document.getElementById('import-result').innerHTML =
                    '<div class="notice">' + esc(res.message) + '（失败 ' + esc(d.failed || 0) + ' 道）' + extra + '</div>';
                toast(res.message, 'ok');
                form.reset();
                categorySelect.innerHTML = '<option value="">请选择认证分类</option>' + optionsFor('exam');
            } catch (err) {
                toast(err.message, 'err');
            } finally {
                btn.disabled = false; btn.textContent = '开始导入';
            }
        });
    }

    async function renderRankings(period) {
        period = period || 'day';
        var res = await api('/rankings?period=' + period + '&limit=50');
        var d = res.data;
        var rows = (d.rows || []).map(function (r) {
            return '<tr><td>' + r.rank + '</td><td>' + esc(r.display_name) + '</td><td>' + r.points +
                '</td><td>' + r.quiz_count + '</td><td>' + r.best_score + '</td><td class="muted">' + esc(r.updated_at) + '</td></tr>';
        }).join('');
        view.innerHTML = '<div class="card">' +
            '<div class="btn-row" style="margin-bottom:14px">' +
                [['day', '日榜'], ['week', '周榜'], ['month', '月榜']].map(function (p) {
                    return '<button type="button" class="btn ' + (p[0] === period ? '' : 'btn-ghost') +
                        '" data-rank-period="' + p[0] + '">' + p[1] + '</button>';
                }).join('') +
            '</div>' +
            '<div class="muted" style="margin-bottom:10px">周期：' + esc(d.period_key) + ' · 共 ' + (d.rows || []).length + ' 人</div>' +
            '<table><thead><tr><th>排名</th><th>昵称</th><th>积分</th><th>答题次数</th><th>最高分</th><th>更新时间</th></tr></thead>' +
            '<tbody>' + (rows || '<tr><td colspan="6" class="empty">本期暂无数据</td></tr>') + '</tbody></table></div>';
        Array.prototype.forEach.call(view.querySelectorAll('[data-rank-period]'), function (btn) {
            btn.addEventListener('click', function () {
                renderRankings(btn.getAttribute('data-rank-period')).catch(function (e) { toast(e.message, 'err'); });
            });
        });
    }

    // ---------------------------------------------------------------- 自由练习题库
    function bankPill(status) {
        var labels = { published: '已发布', draft: '草稿', disabled: '已停用' };
        return '<span class="bank-pill is-' + esc(status) + '">' + esc(labels[status] || status) + '</span>';
    }

    function bankCategoryOptionsHtml(items, selectedPath) {
        var byVendor = {};
        (items || []).forEach(function (c) {
            (byVendor[c.vendor_name] = byVendor[c.vendor_name] || []).push(c);
        });
        return Object.keys(byVendor).map(function (vendor) {
            return '<optgroup label="' + esc(vendor) + '">' + byVendor[vendor].map(function (c) {
                return '<option value="' + esc(c.path_slug) + '"' +
                    (selectedPath === c.path_slug ? ' selected' : '') + '>' +
                    esc(c.cert_name) + '</option>';
            }).join('') + '</optgroup>';
        }).join('');
    }

    async function renderPracticeBanks(keyword, status) {
        var query = '?q=' + encodeURIComponent(keyword || '') + '&status=' + encodeURIComponent(status || '');
        var res = await api('/practice-banks' + query);
        var d = res.data || {};
        var s = d.summary || {};
        var rows = (d.banks || []).map(function (b) {
            var hint = (b.publish_errors && b.publish_errors.length)
                ? '<div class="pb-row-hint">' + esc(b.publish_errors[0]) + '</div>' : '';
            var toggleLabel = b.status === 'published' ? '停用' : '发布';
            var toggleStatus = b.status === 'published' ? 'disabled' : 'published';
            return '<tr>' +
                '<td><b>' + esc(b.name) + '</b><div class="muted">/' + esc(b.slug) +
                    ' · 更新 ' + esc((b.updated_at || '').slice(0, 10)) + '</div></td>' +
                '<td>' + esc(b.cert_name) + '<div class="muted">' +
                    (b.bank_mode === 'interview' ? '面试题 · 问答题' : esc(b.level_tag) + ' · ' + esc(b.difficulty)) +
                    '</div></td>' +
                '<td><b>' + esc(b.question_count) + '</b> 题' +
                    '<div class="muted">每卷 ' + esc(b.total_questions) + ' 题 · ' +
                    esc(b.single_count) + ' 单选 · ' + esc(b.multiple_count) + ' 多选</div></td>' +
                '<td>' + esc(b.rule_name) + '<div class="muted">' + esc(b.duration_minutes) + ' 分钟 · ' +
                    esc(b.pass_score) + ' 分合格</div></td>' +
                '<td><b>' + esc(b.attempts || 0) + '</b> 人次 / ' + esc(b.participants || 0) + ' 人' +
                    '<div class="muted">平均 ' + esc(b.avg_score || 0) + ' 分</div></td>' +
                '<td>' + bankPill(b.status) + hint + '</td>' +
                '<td><div class="row-actions">' +
                    '<button type="button" class="btn btn-ghost btn-sm" data-pb-questions="' + b.id + '">题目</button>' +
                    '<button type="button" class="btn btn-ghost btn-sm" data-pb-edit="' + b.id + '">编辑</button>' +
                    '<button type="button" class="btn btn-ghost btn-sm" data-pb-toggle="' + b.id + '" data-status="' + toggleStatus + '">' + toggleLabel + '</button>' +
                    '<button type="button" class="btn btn-danger-ghost btn-sm" data-pb-del="' + b.id + '">删除</button>' +
                '</div></td></tr>';
        }).join('');
        var statusOptions = [
            ['', '全部状态'], ['published', '已发布'], ['draft', '草稿'], ['disabled', '已停用']
        ].map(function (item) {
            return '<option value="' + item[0] + '"' + (status === item[0] ? ' selected' : '') + '>' + item[1] + '</option>';
        }).join('');

        view.innerHTML = '<div class="kpi-grid">' +
                '<div class="kpi"><div class="num">' + esc(s.total || 0) + '</div><div class="label">题库总数</div></div>' +
                '<div class="kpi"><div class="num">' + esc(s.published || 0) + '</div><div class="label">已发布</div></div>' +
                '<div class="kpi"><div class="num">' + esc(s.attempts || 0) + '</div><div class="label">累计练习人次</div></div>' +
                '<div class="kpi"><div class="num">' + esc(s.avg_score || 0) + '</div><div class="label">整体平均分</div></div>' +
            '</div>' +
            '<div class="card">' +
                '<div class="pb-toolbar">' +
                    '<input id="pb-q" type="search" placeholder="搜索题库 / 认证" value="' + esc(keyword || '') + '">' +
                    '<select id="pb-status">' + statusOptions + '</select>' +
                    '<button type="button" class="btn btn-ghost" id="pb-search">搜索</button>' +
                    '<button type="button" class="btn" id="pb-new">+ 新建题库</button>' +
                    '<button type="button" class="btn btn-ghost" id="pb-rules">考试规则</button>' +
                '</div>' +
                '<div class="notice">发布校验：题库实际题量、单选/多选数量必须与所选考试规则完全一致；' +
                    '不满足时只能保存为草稿，无法发布到前端。</div>' +
                '<table class="pb-table"><thead><tr><th>题库</th><th>认证</th><th>实际 / 声明题量</th><th>规则</th>' +
                    '<th>练习数据</th><th>状态</th><th>操作</th></tr></thead><tbody>' +
                    (rows || '<tr><td colspan="7" class="empty">暂无题库，点击「新建题库」开始组卷</td></tr>') +
                '</tbody></table>' +
            '</div>';

        var qInput = document.getElementById('pb-q');
        var statusSel = document.getElementById('pb-status');
        function reload() {
            renderPracticeBanks(qInput.value.trim(), statusSel.value).catch(function (e) { toast(e.message, 'err'); });
        }
        document.getElementById('pb-search').addEventListener('click', reload);
        statusSel.addEventListener('change', reload);
        qInput.addEventListener('keydown', function (e) { if (e.key === 'Enter') reload(); });

        document.getElementById('pb-new').addEventListener('click', async function () {
            try {
                var cats = await loadCategoryOptions();
                openBankEditor(null, d.rules || [], cats);
            } catch (err) { toast(err.message, 'err'); }
        });
        document.getElementById('pb-rules').addEventListener('click', function () {
            openExamRules().catch(function (e) { toast(e.message, 'err'); });
        });
        Array.prototype.forEach.call(view.querySelectorAll('[data-pb-questions]'), function (btn) {
            btn.addEventListener('click', function () {
                renderBankQuestions(Number(btn.getAttribute('data-pb-questions'))).catch(function (e) { toast(e.message, 'err'); });
            });
        });
        Array.prototype.forEach.call(view.querySelectorAll('[data-pb-edit]'), function (btn) {
            btn.addEventListener('click', async function () {
                try {
                    var bank = (d.banks || []).filter(function (x) { return String(x.id) === btn.getAttribute('data-pb-edit'); })[0];
                    var cats = await loadCategoryOptions();
                    openBankEditor(bank, d.rules || [], cats);
                } catch (err) { toast(err.message, 'err'); }
            });
        });
        Array.prototype.forEach.call(view.querySelectorAll('[data-pb-toggle]'), function (btn) {
            btn.addEventListener('click', async function () {
                var next = btn.getAttribute('data-status');
                var tip = next === 'published' ? '发布后前端题库目录立即可见，确认发布？' : '停用后前端不再展示该题库，历史成绩仍保留，确认停用？';
                if (!confirm(tip)) return;
                try {
                    var out = await api('/practice-banks/' + btn.getAttribute('data-pb-toggle') + '/status', jsonBody({ status: next }));
                    toast(out.message, 'ok');
                    reload();
                } catch (err) {
                    if (err.payload && err.payload.details) {
                        openModal('发布校验未通过', '<div class="notice is-danger">' +
                            err.payload.details.map(function (x) { return '<div>• ' + esc(x) + '</div>'; }).join('') +
                            '</div><p class="muted">请补充题目或调整题量后再发布。</p>');
                    } else {
                        toast(err.message, 'err');
                    }
                }
            });
        });
        Array.prototype.forEach.call(view.querySelectorAll('[data-pb-del]'), function (btn) {
            btn.addEventListener('click', async function () {
                if (!confirm('删除题库会同时删除题库内的题目，且不可恢复；已有答题记录的题库不能删除。确认继续？')) return;
                try {
                    var out = await api('/practice-banks/' + btn.getAttribute('data-pb-del') + '/delete', { method: 'POST' });
                    toast(out.message, 'ok');
                    reload();
                } catch (err) { toast(err.message, 'err'); }
            });
        });
    }

    function openBankEditor(bank, rules, cats) {
        var isNew = !bank;
        var ruleCode = bank ? bank.rule_code : ((rules[0] && rules[0].code) || 'custom');
        var ruleOptions = rules.map(function (r) {
            return '<option value="' + esc(r.code) + '"' + (ruleCode === r.code ? ' selected' : '') + '>' +
                esc(r.name) + '（' + esc(r.total_questions) + ' 题 / ' + esc(r.duration_minutes) + ' 分钟）</option>';
        }).join('') + '<option value="custom"' + (ruleCode === 'custom' ? ' selected' : '') + '>自定义规则</option>';

        var values = {
            total: bank ? bank.total_questions : 30,
            single: bank ? bank.single_count : 20,
            multiple: bank ? bank.multiple_count : 10,
            score: bank ? bank.total_questions : 30,
            pass: bank ? bank.pass_score : 24,
            duration: bank ? bank.duration_minutes : 45
        };

        openModal(isNew ? '新建模拟题库' : '编辑题库 · ' + bank.name,
            '<form id="pb-form">' +
                '<div class="form-grid">' +
                    '<div><label>题库名称</label><input id="pbf-name" type="text" value="' + esc(bank ? bank.name : '') + '" placeholder="如 VPC 网络架构模拟卷" required></div>' +
                    '<div><label>URL 标识（可留空自动生成）</label><input id="pbf-slug" type="text" value="' + esc(bank ? bank.slug : '') + '" placeholder="vpc-architecture"></div>' +
                '</div>' +
                '<div class="form-grid">' +
                    '<div><label>所属认证</label><select id="pbf-cert">' + bankCategoryOptionsHtml(cats, bank ? bank.cert_path : 'aliyun/acp/cloud') + '</select></div>' +
                    '<div><label>分类标签</label><select id="pbf-level">' +
                        ['基础', '进阶', '冲刺', '错题本'].map(function (x) {
                            return '<option' + (bank && bank.level_tag === x ? ' selected' : '') + '>' + x + '</option>';
                        }).join('') + '</select></div>' +
                    '<div><label>难度</label><select id="pbf-difficulty">' +
                        ['简单', '中等', '困难'].map(function (x) {
                            return '<option' + (bank && bank.difficulty === x ? ' selected' : '') + '>' + x + '</option>';
                        }).join('') + '</select></div>' +
                '</div>' +
                '<label>考试规则</label><select id="pbf-rule">' + ruleOptions + '</select>' +
                '<div class="pb-rule-hint" id="pbf-rule-hint"></div>' +
                '<div class="form-grid">' +
                    '<div><label>总题数</label><input id="pbf-total" type="number" min="1" max="300" value="' + values.total + '"></div>' +
                    '<div><label>单选题数</label><input id="pbf-single" type="number" min="0" value="' + values.single + '"></div>' +
                    '<div><label>多选题数</label><input id="pbf-multiple" type="number" min="0" value="' + values.multiple + '"></div>' +
                    '<div><label>满分（每题 1 分 = 总题数）</label><input id="pbf-score" type="number" min="1" value="' + values.score + '" readonly></div>' +
                    '<div><label>及格分</label><input id="pbf-pass" type="number" min="0" value="' + values.pass + '"></div>' +
                    '<div><label>考试时长（分钟）</label><input id="pbf-duration" type="number" min="1" max="600" value="' + values.duration + '"></div>' +
                '</div>' +
                '<label>题库简介</label><textarea id="pbf-desc" rows="2" placeholder="一句话说明题库覆盖范围">' + esc(bank ? bank.description : '') + '</textarea>' +
                '<label>排序（数字越小越靠前）</label><input id="pbf-sort" type="number" value="' + (bank ? bank.sort_order : 0) + '">' +
                '<div class="btn-row" style="margin-top:16px"><button type="submit" class="btn">保存题库</button>' +
                '<button type="button" class="btn btn-ghost" data-close>取消</button></div>' +
            '</form>');

        var ruleSel = document.getElementById('pbf-rule');
        var lockedIds = ['pbf-total', 'pbf-single', 'pbf-multiple', 'pbf-score', 'pbf-pass', 'pbf-duration'];
        var fieldMap = {
            total: 'pbf-total', single: 'pbf-single', multiple: 'pbf-multiple',
            score: 'pbf-score', pass: 'pbf-pass', duration: 'pbf-duration'
        };
        function ruleOf(code) {
            return (rules || []).filter(function (r) { return r.code === code; })[0] || null;
        }
        function syncRule() {
            var rule = ruleOf(ruleSel.value);
            lockedIds.forEach(function (id) {
                var el = document.getElementById(id);
                el.readOnly = !!rule;
                el.classList.toggle('is-locked', !!rule);
            });
            if (rule) {
                document.getElementById('pbf-total').value = rule.total_questions;
                document.getElementById('pbf-single').value = rule.single_count;
                document.getElementById('pbf-multiple').value = rule.multiple_count;
                document.getElementById('pbf-score').value = rule.total_questions;
                document.getElementById('pbf-pass').value = rule.pass_score;
                document.getElementById('pbf-duration').value = rule.duration_minutes;
                document.getElementById('pbf-rule-hint').textContent = rule.description +
                    '（题库将严格按此规则校验，题量不可单独修改）';
            } else {
                document.getElementById('pbf-rule-hint').textContent = '自定义规则：请确保 单选题数 + 多选题数 = 总题数；满分固定等于总题数（答对 1 题得 1 分）。';
            }
        }
        // 满分固定等于总题数：总题数变化时同步，避免提交与计分规则冲突
        document.getElementById('pbf-total').addEventListener('input', function () {
            if (!ruleOf(ruleSel.value)) document.getElementById('pbf-score').value = this.value;
        });
        ruleSel.addEventListener('change', syncRule);
        syncRule();

        document.getElementById('pb-form').addEventListener('submit', async function (e) {
            e.preventDefault();
            var body = {
                name: document.getElementById('pbf-name').value.trim(),
                slug: document.getElementById('pbf-slug').value.trim(),
                cert_path: document.getElementById('pbf-cert').value,
                level_tag: document.getElementById('pbf-level').value,
                difficulty: document.getElementById('pbf-difficulty').value,
                description: document.getElementById('pbf-desc').value.trim(),
                rule_code: ruleSel.value,
                total_questions: Number(document.getElementById('pbf-total').value || 0),
                single_count: Number(document.getElementById('pbf-single').value || 0),
                multiple_count: Number(document.getElementById('pbf-multiple').value || 0),
                total_score: Number(document.getElementById('pbf-score').value || 0),
                pass_score: Number(document.getElementById('pbf-pass').value || 0),
                duration_minutes: Number(document.getElementById('pbf-duration').value || 0),
                sort_order: Number(document.getElementById('pbf-sort').value || 0)
            };
            try {
                var out = bank
                    ? await api('/practice-banks/' + bank.id, jsonBody(body))
                    : await api('/practice-banks', jsonBody(body));
                toast(out.message, 'ok');
                closeModal();
                await renderPracticeBanks('', '');
            } catch (err) { toast(err.message, 'err'); }
        });
    }

    async function renderBankQuestions(bankId) {
        var res = await api('/practice-banks/' + bankId);
        var d = res.data || {};
        var bank = d.bank || {};
        var stats = d.stats || {};
        var questions = d.questions || [];
        var errors = d.publish_errors || [];
        var rows = questions.map(function (q) {
            return '<tr>' +
                '<td class="muted">' + q.id + '</td>' +
                '<td>' + (q.type === 'multiple' ? '<span class="bank-pill is-multiple">多选</span>' : '<span class="bank-pill is-single">单选</span>') + '</td>' +
                '<td class="pb-q-text"><b>' + esc(q.question) + '</b></td>' +
                '<td>' + esc((q.answer || []).join(',')) + '</td>' +
                '<td class="muted">' + (q.explanation ? '有' : '—') + '</td>' +
                '<td><div class="row-actions">' +
                    '<button type="button" class="btn btn-ghost btn-sm" data-pbq-edit="' + q.id + '">编辑</button>' +
                    '<button type="button" class="btn btn-danger btn-sm" data-pbq-del="' + q.id + '">删除</button>' +
                '</div></td></tr>';
        }).join('');
        var errorHtml = errors.length
            ? '<div class="notice is-danger"><b>当前未达到发布条件：</b>' +
                errors.map(function (x) { return '<div>• ' + esc(x) + '</div>'; }).join('') + '</div>'
            : '';
        var toggleLabel = bank.status === 'published' ? '停用题库' : '发布题库';
        var toggleStatus = bank.status === 'published' ? 'disabled' : 'published';

        view.innerHTML = '<div class="card">' +
                '<div class="pb-detail-head">' +
                    '<div><button type="button" class="btn btn-ghost btn-sm" id="pb-back">← 返回题库列表</button>' +
                        '<h2>' + esc(bank.name) + '</h2>' +
                        '<p class="muted">' + esc(bank.cert_name) + ' · ' + esc(bank.rule_name) + ' · ' +
                            esc(bank.question_count) + '/' + esc(bank.total_questions) + ' 题 · ' +
                            esc(bank.single_count) + ' 单选 + ' + esc(bank.multiple_count) + ' 多选</p></div>' +
                    '<div class="row-actions">' +
                        '<button type="button" class="btn" id="pb-add">+ 新增题目</button>' +
                        '<button type="button" class="btn btn-ghost" id="pb-import">批量导入</button>' +
                        '<button type="button" class="btn btn-ghost" id="pb-toggle" data-status="' + toggleStatus + '">' + toggleLabel + '</button>' +
                    '</div>' +
                '</div>' + errorHtml +
                '<div class="kpi-grid" style="margin-top:16px">' +
                    '<div class="kpi"><div class="num">' + esc(bank.question_count) + '</div><div class="label">实际题量 / 声明 ' + esc(bank.total_questions) + '</div></div>' +
                    '<div class="kpi"><div class="num">' + esc(stats.attempts || 0) + '</div><div class="label">累计练习人次</div></div>' +
                    '<div class="kpi"><div class="num">' + esc(stats.participants || 0) + '</div><div class="label">参与人数</div></div>' +
                    '<div class="kpi"><div class="num">' + esc(stats.avg_score || 0) + '</div><div class="label">平均得分</div></div>' +
                    '<div class="kpi"><div class="num">' + esc(stats.pass_rate || 0) + '%</div><div class="label">合格率</div></div>' +
                '</div>' +
            '</div>' +
            '<div class="card"><h2>题目列表（' + questions.length + '）</h2>' +
                '<table><thead><tr><th>ID</th><th>题型</th><th>题干</th><th>答案</th><th>解析</th><th>操作</th></tr></thead><tbody>' +
                (rows || '<tr><td colspan="6" class="empty">还没有题目，点击「新增题目」或「批量导入」</td></tr>') +
                '</tbody></table></div>';

        document.getElementById('pb-back').addEventListener('click', function () {
            renderPracticeBanks('', '').catch(function (e) { toast(e.message, 'err'); });
        });
        document.getElementById('pb-add').addEventListener('click', function () {
            openPracticeQuestionEditor(bankId, null);
        });
        document.getElementById('pb-import').addEventListener('click', function () {
            openPracticeImport(bankId);
        });
        document.getElementById('pb-toggle').addEventListener('click', async function () {
            var next = this.getAttribute('data-status');
            try {
                var out = await api('/practice-banks/' + bankId + '/status', jsonBody({ status: next }));
                toast(out.message, 'ok');
                await renderBankQuestions(bankId);
            } catch (err) {
                if (err.payload && err.payload.details) {
                    openModal('发布校验未通过', '<div class="notice is-danger">' +
                        err.payload.details.map(function (x) { return '<div>• ' + esc(x) + '</div>'; }).join('') +
                        '</div><p class="muted">请补充题目或调整题量后再发布。</p>');
                } else { toast(err.message, 'err'); }
            }
        });
        Array.prototype.forEach.call(view.querySelectorAll('[data-pbq-edit]'), function (btn) {
            btn.addEventListener('click', function () {
                var q = questions.filter(function (x) { return String(x.id) === btn.getAttribute('data-pbq-edit'); })[0];
                openPracticeQuestionEditor(bankId, q);
            });
        });
        Array.prototype.forEach.call(view.querySelectorAll('[data-pbq-del]'), function (btn) {
            btn.addEventListener('click', async function () {
                if (!confirm('确认删除这道题？删除后该题的历史作答记录也会一并删除。')) return;
                try {
                    var out = await api('/practice-questions/' + btn.getAttribute('data-pbq-del') + '/delete', { method: 'POST' });
                    toast(out.message, 'ok');
                    await renderBankQuestions(bankId);
                } catch (err) { toast(err.message, 'err'); }
            });
        });
    }

    function openPracticeQuestionEditor(bankId, q) {
        var options = q ? (q.options || {}) : { A: '', B: '', C: '', D: '' };
        var optionRows = ['A', 'B', 'C', 'D'].map(function (key) {
            return '<div class="option-row"><span>' + key + '.</span><input id="pbq-opt-' + key + '" type="text" value="' +
                esc(options[key] || '') + '"></div>';
        }).join('');
        openModal(q ? '编辑题目 · ID ' + q.id : '新增题目',
            '<form id="pbq-form">' +
                '<div class="form-grid">' +
                    '<div><label>题型</label><select id="pbq-type">' +
                        '<option value="single"' + (q && q.type === 'single' ? ' selected' : '') + '>单选题</option>' +
                        '<option value="multiple"' + (q && q.type === 'multiple' ? ' selected' : '') + '>多选题</option>' +
                    '</select></div>' +
                    '<div><label>难度</label><select id="pbq-difficulty">' +
                        ['简单', '中等', '困难'].map(function (x) {
                            return '<option' + (q && q.difficulty === x ? ' selected' : '') + '>' + x + '</option>';
                        }).join('') + '</select></div>' +
                '</div>' +
                '<label>题干</label><textarea id="pbq-question" rows="4" required>' + esc(q ? q.question : '') + '</textarea>' +
                '<label>选项（至少两个，留空的选项会被忽略）</label>' + optionRows +
                '<label>正确答案（单选写 B，多选写 A,C）</label><input id="pbq-answer" type="text" value="' +
                    esc(q ? (q.answer || []).join(',') : '') + '" placeholder="A,C" required>' +
                '<label>解析</label><textarea id="pbq-exp" rows="4">' + esc(q ? q.explanation : '') + '</textarea>' +
                '<div class="btn-row" style="margin-top:16px"><button type="submit" class="btn">保存题目</button>' +
                '<button type="button" class="btn btn-ghost" data-close>取消</button></div>' +
            '</form>');
        document.getElementById('pbq-form').addEventListener('submit', async function (e) {
            e.preventDefault();
            var optionsObj = {};
            ['A', 'B', 'C', 'D'].forEach(function (key) {
                var value = document.getElementById('pbq-opt-' + key).value.trim();
                if (value) optionsObj[key] = value;
            });
            var body = {
                type: document.getElementById('pbq-type').value,
                question: document.getElementById('pbq-question').value.trim(),
                options: optionsObj,
                answer: document.getElementById('pbq-answer').value.trim(),
                explanation: document.getElementById('pbq-exp').value.trim(),
                difficulty: document.getElementById('pbq-difficulty').value
            };
            try {
                var out = q
                    ? await api('/practice-questions/' + q.id, jsonBody(body))
                    : await api('/practice-banks/' + bankId + '/questions', jsonBody(body));
                toast(out.message, 'ok');
                closeModal();
                await renderBankQuestions(bankId);
            } catch (err) { toast(err.message, 'err'); }
        });
    }

    function openPracticeImport(bankId) {
        openModal('批量导入题目',
            '<div class="notice">支持与「题库导入」相同的 Markdown / JSON 格式；模拟题库只接收单选题和多选题，判断题会被跳过。</div>' +
            '<form id="pb-import-form">' +
                '<label>上传文件（.md / .json / .txt）</label><input id="pb-import-file" type="file" accept=".md,.markdown,.json,.txt">' +
                '<label style="margin-top:12px">或直接粘贴题目内容</label><textarea id="pb-import-text" rows="12" placeholder="**1.** 题干&#10;- A. 选项&#10;**答案：B**&#10;**解析：** ..."></textarea>' +
                '<div class="btn-row" style="margin-top:16px"><button type="submit" class="btn">开始导入</button>' +
                '<button type="button" class="btn btn-ghost" data-close>取消</button></div>' +
            '</form>');
        document.getElementById('pb-import-form').addEventListener('submit', async function (e) {
            e.preventDefault();
            var form = new FormData();
            var text = document.getElementById('pb-import-text').value.trim();
            var file = document.getElementById('pb-import-file').files[0];
            if (text) form.append('markdown', text);
            if (file) form.append('file', file);
            if (!text && !file) { toast('请粘贴内容或选择文件', 'err'); return; }
            var btn = e.target.querySelector('button[type=submit]');
            btn.disabled = true; btn.textContent = '导入中…';
            try {
                var out = await api('/practice-banks/' + bankId + '/import', { method: 'POST', body: form });
                var result = out.data.result || {};
                toast(out.message, 'ok');
                closeModal();
                await renderBankQuestions(bankId);
                if ((result.failed || []).length) {
                    openModal('部分题目导入失败',
                        '<div class="notice is-danger">' + result.failed.map(function (x) {
                            return '<div>• ' + esc(x.question || '') + '：' + esc(x.reason || '') + '</div>';
                        }).join('') + '</div>');
                }
            } catch (err) {
                toast(err.message, 'err');
            } finally {
                btn.disabled = false; btn.textContent = '开始导入';
            }
        });
    }

    async function openExamRules() {
        var res = await api('/exam-rules');
        var rules = res.data.rules || [];
        var cards = rules.map(function (rule) {
            return '<form class="rule-card" data-rule="' + esc(rule.code) + '">' +
                '<div class="rule-card-head"><h3>' + esc(rule.name) + '</h3>' +
                    '<span class="muted">' + esc(rule.code) + ' · 关联 ' + esc(rule.bank_count || 0) + ' 个题库</span></div>' +
                '<div class="form-grid">' +
                    '<div><label>规则名称</label><input name="name" type="text" value="' + esc(rule.name) + '" required></div>' +
                    '<div><label>总题数</label><input name="total_questions" type="number" min="1" value="' + esc(rule.total_questions) + '" required></div>' +
                    '<div><label>单选题数</label><input name="single_count" type="number" min="0" value="' + esc(rule.single_count) + '" required></div>' +
                    '<div><label>多选题数</label><input name="multiple_count" type="number" min="0" value="' + esc(rule.multiple_count) + '" required></div>' +
                    '<div><label>满分（每题 1 分 = 总题数）</label><input name="total_score" type="number" min="1" value="' + esc(rule.total_questions) + '" readonly required></div>' +
                    '<div><label>及格分</label><input name="pass_score" type="number" min="0" value="' + esc(rule.pass_score) + '" required></div>' +
                    '<div><label>考试时长（分钟）</label><input name="duration_minutes" type="number" min="1" max="600" value="' + esc(rule.duration_minutes) + '" required></div>' +
                '</div>' +
                '<label>规则说明</label><textarea name="description" rows="2">' + esc(rule.description) + '</textarea>' +
                '<div class="btn-row" style="margin-top:10px"><button type="submit" class="btn btn-sm">保存规则</button></div>' +
            '</form>';
        }).join('');
        openModal('考试规则配置',
            '<div class="notice">修改规则只影响之后新建或重新保存的题库；已发布题库保存的是创建时的规则快照，' +
                '如要同步请在题库编辑页重新保存。</div>' + (cards || '<div class="empty">暂无规则</div>'));
        Array.prototype.forEach.call(modalBody.querySelectorAll('[data-rule]'), function (form) {
            var totalInput = form.querySelector('[name="total_questions"]');
            var scoreInput = form.querySelector('[name="total_score"]');
            if (totalInput && scoreInput) {
                var syncScore = function () { scoreInput.value = totalInput.value; };
                totalInput.addEventListener('input', syncScore);
                syncScore();
            }
            form.addEventListener('submit', async function (e) {
                e.preventDefault();
                var data = new FormData(form);
                var body = {};
                data.forEach(function (value, key) { body[key] = value; });
                body.vendor_slug = '';
                body.cert_path = '';
                try {
                    var out = await api('/exam-rules/' + form.getAttribute('data-rule'), jsonBody(body));
                    toast(out.message, 'ok');
                    closeModal();
                } catch (err) { toast(err.message, 'err'); }
            });
        });
    }

    // ---------------------------------------------------------------- 考试大纲（v1.2）
    var sylListState = { q: '', vendor: '', status: '', gap: false, page: 1 };
    var sylListCache = null;   // 最近一次列表响应：含 categories / vendors，供新建弹层复用
    var sylState = null;       // 当前详情页工作副本（域 / 知识点行内编辑）
    var sylKeepScroll = false; // 保存 / 发布 / 挂题后重绘详情时保持滚动位置

    function fmtNum(value, digits) {
        var n = Number(value);
        if (!isFinite(n)) n = 0;
        var p = Math.pow(10, digits === undefined ? 1 : digits);
        return String(Math.round(n * p) / p);
    }
    function pad2(n) { return n < 10 ? '0' + n : String(n); }
    function qTypeLabel(t) { return { single: '单选', multiple: '多选', judge: '判断', open: '问答' }[t] || t || ''; }
    function sylPill(status) {
        var labels = {
            published: '已发布', draft: '草稿', retired: '已下线', missing: '未录入',
            active: '有效', disabled: '已停用'
        };
        return '<span class="bank-pill is-' + esc(status) + '">' + esc(labels[status] || status) + '</span>';
    }
    function sylExportUrl() {
        return API + '/syllabi/export?gap=' + (sylListState.gap ? '1' : '0') +
            '&vendor=' + encodeURIComponent(sylListState.vendor || '') +
            '&status=' + encodeURIComponent(sylListState.status || '') +
            '&q=' + encodeURIComponent(sylListState.q || '');
    }
    function nextVersion(version) {
        var v = String(version || '').trim();
        var m = /^(.*?)(\d+)$/.exec(v);
        var out = m ? (m[1] + (parseInt(m[2], 10) + 1)) : (v ? v + ' 修订' : 'V1.0');
        return out.length > 24 ? out.slice(0, 24) : out;
    }
    function sylVal(id) {
        var el = document.getElementById(id);
        return el ? String(el.value || '').trim() : '';
    }
    function sylNum(id) {
        var n = Number(sylVal(id));
        return isFinite(n) ? n : 0;
    }

    async function renderSyllabusList() {
        var qs = '?page=' + (sylListState.page || 1) +
            '&vendor=' + encodeURIComponent(sylListState.vendor || '') +
            '&status=' + encodeURIComponent(sylListState.status || '') +
            '&q=' + encodeURIComponent(sylListState.q || '') +
            (sylListState.gap ? '&gap=1' : '');
        var res = await api('/syllabi' + qs);
        var d = res.data;
        sylListCache = d;
        sylListState.page = d.page;
        var s = d.summary || {};
        var kpis = [
            ['认证项目', s.total_certs || 0, '已录大纲 ' + (s.recorded || 0) + ' · 缺失 ' + (s.missing || 0)],
            ['已发布大纲', s.published || 0, '草稿 ' + (s.draft || 0) + ' · 已下线 ' + (s.retired || 0) + ' · 历史发布 ' + (s.syllabi_published || 0)],
            ['知识点覆盖率', fmtNum(s.coverage_pct) + '%', '已覆盖 ' + (s.node_covered || 0) + ' / ' + (s.node_total || 0) + ' 个知识点'],
            ['配额达成率', fmtNum(s.quota_pct) + '%', '已挂 ' + (s.question_bound || 0) + ' / 配额 ' + (s.quota_total || 0) + ' · 缺口 ' + (s.gap_total || 0) + ' 题'],
            ['待复核大纲', s.review_due || 0, '核对有效期 180 天' + (s.next_check_date ? ' · 下次 ' + s.next_check_date : '')]
        ].map(function (p) {
            return '<div class="kpi"><div class="num">' + esc(p[1]) + '</div><div class="label">' + esc(p[0]) +
                '</div><div class="syl-kpi-sub">' + esc(p[2]) + '</div></div>';
        }).join('');
        var vendorOpts = ['<option value="">全部厂商</option>'].concat((d.vendors || []).map(function (v) {
            return '<option value="' + esc(v.slug) + '"' + (sylListState.vendor === v.slug ? ' selected' : '') + '>' +
                esc(v.name || v.slug) + '</option>';
        })).join('');
        var statusOpts = [['', '全部状态'], ['published', '已发布'], ['draft', '草稿'], ['retired', '已下线'], ['missing', '未录入']].map(function (it) {
            return '<option value="' + it[0] + '"' + (sylListState.status === it[0] ? ' selected' : '') + '>' + it[1] + '</option>';
        }).join('');
        var rows = (d.items || []).map(function (r) {
            var gapInfo = '';
            if (!r.missing) {
                gapInfo = '<div class="muted">已挂 ' + esc(r.question_bound) + ' / 配额 ' + esc(r.quota_total) +
                    (r.gap > 0 ? ' · <span class="syl-gap-text">缺口 ' + esc(r.gap) + '</span>' : '') +
                    (r.over_quota ? ' · <span class="syl-over-text">超配</span>' : '') + '</div>';
            }
            return '<tr>' +
                '<td><b>' + esc(r.cert_name) + '</b><div class="muted">' + esc(r.path_slug || '') + ' · ' + esc(r.vendor_name || '') + '</div></td>' +
                '<td>' + (r.missing ? '<span class="muted">—</span>' :
                    '<b>' + esc(r.version) + '</b><div class="muted">' + esc(r.exam_code || '无考试代码') + '</div>') + '</td>' +
                '<td>' + (r.missing ? '<span class="muted">—</span>' :
                    '<b>' + fmtNum(r.coverage_pct) + '%</b><div class="muted">' + esc(r.node_covered) + ' / ' + esc(r.node_total) +
                    ' 个知识点 · ' + esc(r.domain_count) + ' 个域</div>') + '</td>' +
                '<td>' + (r.missing ? '<span class="muted">—</span>' :
                    '<b>' + fmtNum(r.quota_pct) + '%</b>' + gapInfo) + '</td>' +
                '<td>' + (r.missing ? '<span class="muted">—</span>' :
                    esc(r.source_level_label || '—') + '<div class="muted">核对 ' + esc(r.checked_at || '—') + '</div>') + '</td>' +
                '<td>' + sylPill(r.status) + '</td>' +
                '<td><div class="row-actions">' +
                    (r.syllabus_id
                        ? '<a class="btn btn-ghost btn-sm" href="#syllabus/' + r.syllabus_id + '">编辑</a>'
                        : '<button type="button" class="btn btn-sm" data-syl-new-cat="' + r.category_id + '">＋ 新建</button>') +
                '</div></td></tr>';
        }).join('');
        var pager = '<div class="syl-pager">' +
            '<button type="button" class="btn btn-ghost btn-sm" id="syl-prev"' + (d.page <= 1 ? ' disabled' : '') + '>上一页</button>' +
            '<span>第 ' + d.page + ' / ' + d.pages + ' 页 · 共 ' + d.total + ' 条' +
                (d.total !== d.all_total ? '（全部 ' + d.all_total + ' 个认证）' : '') + '</span>' +
            '<button type="button" class="btn btn-ghost btn-sm" id="syl-next"' + (d.page >= d.pages ? ' disabled' : '') + '>下一页</button>' +
            '</div>';

        view.innerHTML = '<div class="kpi-grid">' + kpis + '</div>' +
            '<div class="card">' +
                '<div class="pb-toolbar">' +
                    '<input id="syl-q" type="search" placeholder="搜索认证 / 路径 / 版本 / 考试代码" value="' + esc(sylListState.q || '') + '">' +
                    '<select id="syl-vendor">' + vendorOpts + '</select>' +
                    '<select id="syl-status">' + statusOpts + '</select>' +
                    '<label class="syl-check-label"><input type="checkbox" id="syl-gap"' + (sylListState.gap ? ' checked' : '') + '> 仅看缺口 / 未录入</label>' +
                    '<button type="button" class="btn btn-ghost" id="syl-search">筛选</button>' +
                    '<button type="button" class="btn" id="syl-new">＋ 新建大纲</button>' +
                    '<a class="btn btn-ghost" href="' + esc(sylExportUrl()) + '" download>⇩ 导出缺口清单</a>' +
                '</div>' +
                '<div class="notice">发布硬校验：知识域权重合计 = 100、知识点配额合计 = 总题量 = 单选 + 多选、至少 1 套「已发布」题库关联到当前大纲；' +
                    '软校验（知识点覆盖率 ≥ 90%、题库题目全部挂载、核对日期 ≤ 180 天）仅提示，不阻断发布。</div>' +
                '<div style="overflow:auto"><table class="pb-table syl-table"><thead><tr>' +
                    '<th>认证项目</th><th>大纲 / 版本</th><th>知识点覆盖</th><th>配额达成</th><th>来源</th><th>状态</th><th>操作</th>' +
                '</tr></thead><tbody>' +
                (rows || '<tr><td colspan="7" class="empty">没有符合筛选条件的认证项目</td></tr>') +
                '</tbody></table></div>' + pager +
            '</div>';

        function applyFilters() {
            sylListState.q = document.getElementById('syl-q').value.trim();
            sylListState.vendor = document.getElementById('syl-vendor').value;
            sylListState.status = document.getElementById('syl-status').value;
            sylListState.gap = document.getElementById('syl-gap').checked;
            sylListState.page = 1;
            render().catch(function (e) { toast(e.message, 'err'); });
        }
        document.getElementById('syl-search').addEventListener('click', applyFilters);
        document.getElementById('syl-q').addEventListener('keydown', function (e) { if (e.key === 'Enter') applyFilters(); });
        ['syl-vendor', 'syl-status', 'syl-gap'].forEach(function (id) {
            document.getElementById(id).addEventListener('change', applyFilters);
        });
        document.getElementById('syl-new').addEventListener('click', function () {
            openSyllabusCreate(null).catch(function (e) { toast(e.message, 'err'); });
        });
        Array.prototype.forEach.call(view.querySelectorAll('[data-syl-new-cat]'), function (btn) {
            btn.addEventListener('click', function () {
                openSyllabusCreate(Number(btn.getAttribute('data-syl-new-cat'))).catch(function (e) { toast(e.message, 'err'); });
            });
        });
        document.getElementById('syl-prev').addEventListener('click', function () {
            if (d.page <= 1) return;
            sylListState.page = d.page - 1;
            render().catch(function (e) { toast(e.message, 'err'); });
        });
        document.getElementById('syl-next').addEventListener('click', function () {
            if (d.page >= d.pages) return;
            sylListState.page = d.page + 1;
            render().catch(function (e) { toast(e.message, 'err'); });
        });
    }

    async function openSyllabusCreate(preselectCategoryId) {
        var cats = (sylListCache && sylListCache.categories) || null;
        if (!cats) {
            var metaRes = await api('/syllabi?page=1&page_size=1');
            sylListCache = metaRes.data;
            cats = sylListCache.categories || [];
        }
        var byVendor = {};
        cats.forEach(function (c) {
            var key = c.vendor_name || '其他';
            (byVendor[key] = byVendor[key] || []).push(c);
        });
        var options = Object.keys(byVendor).map(function (vendor) {
            return '<optgroup label="' + esc(vendor) + '">' + byVendor[vendor].map(function (c) {
                var label = c.cert_name + (c.has_syllabus ? '（已有大纲，可新建版本）' : '');
                return '<option value="' + c.id + '" data-code="' + esc(c.exam_code || '') + '"' +
                    (preselectCategoryId === c.id ? ' selected' : '') + '>' + esc(label) + '</option>';
            }).join('') + '</optgroup>';
        }).join('');
        openModal('新建考试大纲草稿',
            '<form id="syl-create-form">' +
                '<label for="syl-create-cat">认证分类</label>' +
                '<select id="syl-create-cat" required><option value="">请选择认证项目</option>' + options + '</select>' +
                '<div class="form-grid">' +
                    '<div><label for="syl-create-code">考试代码</label><input type="text" id="syl-create-code" maxlength="48" placeholder="如 H12-811"></div>' +
                    '<div><label for="syl-create-version">大纲版本号</label><input type="text" id="syl-create-version" maxlength="24" placeholder="如 V2.0" required></div>' +
                '</div>' +
                '<span class="field-tip">新建后为「草稿」状态，可录入知识域 / 知识点、关联题库，通过发布校验后发布。</span>' +
                '<div class="btn-row" style="margin-top:16px">' +
                    '<button type="submit" class="btn">创建草稿</button>' +
                    '<button type="button" class="btn btn-ghost" data-close>取消</button>' +
                '</div>' +
            '</form>');
        var catSel = document.getElementById('syl-create-cat');
        var codeInput = document.getElementById('syl-create-code');
        function fillCode() {
            var opt = catSel.options[catSel.selectedIndex];
            if (opt && opt.getAttribute('data-code')) codeInput.value = opt.getAttribute('data-code');
        }
        catSel.addEventListener('change', fillCode);
        if (preselectCategoryId) fillCode();
        document.getElementById('syl-create-form').addEventListener('submit', async function (e) {
            e.preventDefault();
            var btn = e.target.querySelector('button[type=submit]');
            btn.disabled = true;
            try {
                var out = await api('/syllabi', jsonBody({
                    category_id: Number(catSel.value || 0),
                    exam_code: codeInput.value.trim(),
                    version: document.getElementById('syl-create-version').value.trim()
                }));
                toast(out.message, 'ok');
                closeModal();
                location.hash = 'syllabus/' + out.data.id;
            } catch (err) {
                toast(err.message, 'err');
                btn.disabled = false;
            }
        });
    }

    function resetSylState(detail, gaps) {
        sylState = {
            detail: detail,
            domains: (detail.domains || []).map(function (dom) {
                return {
                    id: dom.id || 0, code: dom.code || '', name: dom.name || '', weight: dom.weight,
                    nodes: (dom.nodes || []).map(function (n) {
                        return {
                            id: n.id || 0, code: n.code || '', name: n.name || '', points: n.points || '',
                            quota: n.quota, question_count: n.question_count || 0,
                            single_count: n.single_count || 0, multiple_count: n.multiple_count || 0
                        };
                    })
                };
            }),
            gaps: gaps || { items: [], total_gap: 0 }
        };
    }

    function sylCheckHtml(checks) {
        return (checks || []).map(function (c) {
            var cls = c.ok ? 'is-ok' : (c.level === 'hard' ? 'is-bad' : 'is-warn');
            return '<div class="syl-check ' + cls + '">' +
                '<div class="syl-check-head"><span class="syl-check-mark">' + (c.ok ? '✓' : '✕') + '</span>' +
                '<span>' + esc(c.label || c.key) + '</span>' +
                '<span class="syl-level-tag' + (c.level === 'hard' ? ' is-hard' : '') + '">' +
                    (c.level === 'hard' ? '硬校验' : '软校验') + '</span></div>' +
                '<div class="syl-check-msg">' + esc(c.message || '') + '</div></div>';
        }).join('');
    }

    function updateSylTotals() {
        if (!sylState) return;
        var weightSum = 0, quotaSum = 0;
        sylState.domains.forEach(function (dom, di) {
            weightSum += Number(dom.weight) || 0;
            var dq = 0;
            (dom.nodes || []).forEach(function (n) { dq += Number(n.quota) || 0; });
            quotaSum += dq;
            var qEl = view.querySelector('[data-syl-domain-quota="' + di + '"]');
            if (qEl) qEl.textContent = String(dq);
        });
        var wEl = document.getElementById('syl-weight-sum');
        if (wEl) {
            var okWeight = Math.abs(weightSum - 100) <= 0.01;
            wEl.textContent = '权重合计 ' + fmtNum(weightSum) + '%' + (okWeight ? '' : '（需等于 100%）');
            wEl.className = 'syl-weight-sum ' + (okWeight ? 'is-ok' : 'is-bad');
        }
        var qSumEl = document.getElementById('syl-quota-sum');
        if (qSumEl) {
            var totalInput = document.getElementById('syl-f-total');
            var total = totalInput ? (Number(totalInput.value) || 0) : (Number(sylState.detail.total_questions) || 0);
            var okQuota = total > 0 && quotaSum === total;
            qSumEl.textContent = '节点配额合计 ' + quotaSum + ' 题' + (okQuota ? '（与总题数一致）' : '（与总题数 ' + total + ' 不一致）');
            qSumEl.className = okQuota ? 'muted syl-quota-sum' : 'syl-quota-sum syl-warn-text';
        }
    }

    function renderDomainsEditor() {
        var box = document.getElementById('syl-domains');
        if (!box || !sylState) return;
        var editable = !!sylState.detail.can_edit;
        var dis = editable ? '' : ' disabled';
        if (!sylState.domains.length) {
            box.innerHTML = '<div class="empty">还没有知识域' + (editable ? '，点击下方「添加知识域」开始录入。' : '。') + '</div>';
        } else {
            box.innerHTML = sylState.domains.map(function (dom, di) {
                var nodes = dom.nodes || [];
                var bound = nodes.reduce(function (sum, n) { return sum + (Number(n.question_count) || 0); }, 0);
                var rows = nodes.map(function (n, ni) {
                    var code = 'D' + (di + 1) + '-' + pad2(ni + 1);
                    var boundInfo = n.id
                        ? '<b>' + (n.question_count || 0) + '</b><div class="muted">单 ' + (n.single_count || 0) + ' · 多 ' + (n.multiple_count || 0) + '</div>'
                        : '<span class="muted">新</span>';
                    var pickBtn = (n.id && sylState.detail.status !== 'retired')
                        ? '<button type="button" class="btn btn-ghost btn-sm" data-syl-node-pick="' + n.id + '">挂题</button>' : '';
                    var quotaVal = (n.quota === null || n.quota === undefined) ? 0 : n.quota;
                    return '<tr>' +
                        '<td class="syl-code">' + code + '</td>' +
                        '<td><input type="text" data-syl-field="n-name" data-d="' + di + '" data-n="' + ni +
                            '" value="' + esc(n.name || '') + '" placeholder="知识点名称"' + dis + '></td>' +
                        '<td><textarea rows="2" data-syl-field="n-points" data-d="' + di + '" data-n="' + ni +
                            '" placeholder="考核要点，每行一条"' + dis + '>' + esc(n.points || '') + '</textarea></td>' +
                        '<td class="syl-num"><input type="number" min="0" step="1" data-syl-field="n-quota" data-d="' + di +
                            '" data-n="' + ni + '" value="' + esc(quotaVal) + '"' + dis + '></td>' +
                        '<td class="syl-num">' + boundInfo + '</td>' +
                        '<td><div class="row-actions">' + pickBtn +
                            (editable ? '<button type="button" class="btn btn-danger-ghost btn-sm" data-syl-del-node="' + di + ':' + ni + '">删除</button>' : '') +
                        '</div></td></tr>';
                }).join('');
                var weightVal = (dom.weight === null || dom.weight === undefined) ? 0 : dom.weight;
                return '<div class="syl-domain">' +
                    '<div class="syl-domain-head">' +
                        '<span class="syl-code syl-code-d">D' + (di + 1) + '</span>' +
                        '<input type="text" class="syl-domain-name" data-syl-field="d-name" data-d="' + di +
                            '" value="' + esc(dom.name || '') + '" placeholder="知识域名称"' + dis + '>' +
                        '<label class="syl-inline">权重 <input type="number" class="syl-w-input" min="0" max="100" step="0.01" data-syl-field="d-weight" data-d="' + di +
                            '" value="' + esc(weightVal) + '"' + dis + '>%</label>' +
                        '<span class="syl-inline muted">配额 <b data-syl-domain-quota="' + di + '">0</b> 题 · 已挂 ' + bound + ' 题</span>' +
                        (editable
                            ? '<button type="button" class="btn btn-danger-ghost btn-sm" data-syl-del-domain="' + di + '">删除域</button>'
                            : '<span class="syl-code">' + esc(dom.code || '') + '</span>') +
                    '</div>' +
                    '<table class="syl-node-table"><thead><tr>' +
                        '<th style="width:76px">编码</th><th style="width:24%">知识点名称</th><th>考核要点</th>' +
                        '<th style="width:88px">配额</th><th style="width:96px">已挂</th><th style="width:132px">操作</th>' +
                    '</tr></thead><tbody>' +
                    (rows || '<tr><td colspan="6" class="empty">该知识域还没有知识点</td></tr>') +
                    '</tbody></table>' +
                    '<div class="syl-domain-foot">' +
                        (editable ? '<button type="button" class="btn btn-ghost btn-sm" data-syl-add-node="' + di + '">＋ 添加知识点</button>' : '') +
                    '</div>' +
                '</div>';
            }).join('');
        }
        var addDomainBtn = document.getElementById('syl-add-domain');
        if (addDomainBtn) addDomainBtn.hidden = !editable;
        updateSylTotals();
    }

    function onDomainsInput(e) {
        var el = e.target;
        var field = el.getAttribute && el.getAttribute('data-syl-field');
        if (!field || !sylState) return;
        var di = Number(el.getAttribute('data-d'));
        var dom = sylState.domains[di];
        if (!dom) return;
        if (field === 'd-name') { dom.name = el.value; return; }
        if (field === 'd-weight') { dom.weight = el.value; updateSylTotals(); return; }
        var ni = Number(el.getAttribute('data-n'));
        var node = dom.nodes[ni];
        if (!node) return;
        if (field === 'n-name') node.name = el.value;
        else if (field === 'n-points') node.points = el.value;
        else if (field === 'n-quota') { node.quota = el.value; updateSylTotals(); }
    }

    function onDomainsClick(e) {
        if (!sylState) return;
        var addNode = e.target.closest('[data-syl-add-node]');
        if (addNode) {
            var di = Number(addNode.getAttribute('data-syl-add-node'));
            if (sylState.domains[di]) {
                sylState.domains[di].nodes.push({ id: 0, code: '', name: '', points: '', quota: 0, question_count: 0, single_count: 0, multiple_count: 0 });
                renderDomainsEditor();
            }
            return;
        }
        var delNode = e.target.closest('[data-syl-del-node]');
        if (delNode) {
            var parts = delNode.getAttribute('data-syl-del-node').split(':');
            var di2 = Number(parts[0]), ni = Number(parts[1]);
            var dom = sylState.domains[di2];
            if (!dom || !dom.nodes[ni]) return;
            var node = dom.nodes[ni];
            if (node.question_count > 0 &&
                !confirm('知识点「' + (node.name || '未命名') + '」已挂载 ' + node.question_count + ' 道题，删除后这些题目会变为未挂载。确认删除？')) return;
            dom.nodes.splice(ni, 1);
            renderDomainsEditor();
            return;
        }
        var delDom = e.target.closest('[data-syl-del-domain]');
        if (delDom) {
            var di3 = Number(delDom.getAttribute('data-syl-del-domain'));
            var target = sylState.domains[di3];
            if (!target) return;
            var bound = (target.nodes || []).reduce(function (sum, n) { return sum + (Number(n.question_count) || 0); }, 0);
            var tip = '确认删除知识域「' + (target.name || '未命名') + '」及其 ' + (target.nodes || []).length + ' 个知识点？' +
                (bound > 0 ? '该域下已挂载 ' + bound + ' 道题，删除后会变为未挂载。' : '');
            if (!confirm(tip)) return;
            sylState.domains.splice(di3, 1);
            renderDomainsEditor();
            return;
        }
        var pick = e.target.closest('[data-syl-node-pick]');
        if (pick) {
            openBindPicker(Number(pick.getAttribute('data-syl-node-pick'))).catch(function (err) { toast(err.message, 'err'); });
        }
    }

    function renderGapsBody() {
        var body = document.getElementById('syl-gaps-body');
        if (!body || !sylState) return;
        var onlyEl = document.getElementById('syl-gaps-only');
        var showAll = onlyEl && !onlyEl.checked;
        var linked = (sylState.detail.banks || [])[0] || null;
        var canPick = sylState.detail.status !== 'retired';
        var items = (sylState.gaps.items || []).filter(function (it) {
            return showAll || it.gap > 0 || it.over_quota;
        });
        body.innerHTML = items.map(function (it) {
            var gapText = it.gap > 0 ? '<span class="syl-gap-text">' + esc(it.gap) + '</span>' : '0';
            var action = '';
            if (canPick) {
                action = linked
                    ? '<button type="button" class="btn btn-ghost btn-sm" data-syl-pick-node="' + it.node_id + '">挂题</button>'
                    : '<span class="muted">先关联题库</span>';
            }
            var firstPoint = it.points ? String(it.points).split('\n')[0].slice(0, 90) : '';
            return '<tr>' +
                '<td>' + esc(it.domain_code) + ' · ' + esc(it.domain_name) + '</td>' +
                '<td><b>' + esc(it.node_code) + '</b> ' + esc(it.node_name) +
                    (firstPoint ? '<div class="muted syl-points-hint">' + esc(firstPoint) + '</div>' : '') + '</td>' +
                '<td>' + esc(it.quota) + '</td>' +
                '<td>' + esc(it.bound) + (it.over_quota ? ' <span class="syl-over-text">超配</span>' : '') + '</td>' +
                '<td>' + gapText + '</td>' +
                '<td>' + (it.suggested ? esc(it.suggested) : '<span class="muted">—</span>') + '</td>' +
                '<td>' + action + '</td></tr>';
        }).join('') || '<tr><td colspan="7" class="empty">所有知识点配额都已满足，没有缺口</td></tr>';
    }

    async function renderSyllabusDetail(id, keepScroll) {
        var scrollTop = keepScroll ? window.scrollY : 0;
        var results = await Promise.all([
            api('/syllabi/' + encodeURIComponent(id)),
            api('/syllabi/' + encodeURIComponent(id) + '/gaps')
        ]);
        var d = results[0].data.syllabus;
        var g = results[1].data;
        resetSylState(d, g);
        var editable = !!d.can_edit;
        var dis = editable ? '' : ' disabled';
        var status = d.status || 'draft';
        var hardFailed = d.hard_failed || [];
        var softFailed = d.soft_failed || [];
        var linkedBanks = d.banks || [];

        var metaParts = [esc(d.path_slug || ''), esc(d.vendor_name || ''),
            d.exam_code ? ('考试代码 ' + esc(d.exam_code)) : '未填考试代码', sylPill(status)];
        if (d.effective_from || d.effective_to) {
            metaParts.push('有效期 ' + esc(d.effective_from || '?') + ' ~ ' + esc(d.effective_to || '长期'));
        }
        var meta = metaParts.join(' <span class="syl-dot">·</span> ');

        var actions = [];
        if (editable) {
            actions.push('<button type="button" class="btn" id="syl-save-btn">保存草稿</button>');
            actions.push('<button type="button" class="btn" id="syl-publish-btn"' +
                (d.publish_ok ? '' : ' disabled title="请先通过全部硬校验"') + '>发布为现行版本</button>');
        }
        if (status === 'published') {
            actions.push('<button type="button" class="btn btn-danger-ghost" id="syl-retire-btn">下线</button>');
        }
        actions.push('<button type="button" class="btn btn-ghost" id="syl-clone-btn">克隆为新版本</button>');

        var banners = '';
        if (status === 'published') {
            banners += '<div class="notice">当前为<b>已发布</b>版本，结构与信息已锁定；需要调整请「克隆为新版本」，新版本发布后本版本会自动下线（历史版本仍可查阅）。</div>';
        } else if (status === 'retired') {
            banners += '<div class="notice">历史版本已下线，仅供查阅；如需继续使用请「克隆为新版本」。</div>';
        }
        if (hardFailed.length) {
            banners += '<div class="notice is-danger"><b>发布校验未通过：</b>' + hardFailed.map(function (c) {
                return '<div>• ' + esc(c.label || c.key) + '：' + esc(c.message || '') + '</div>';
            }).join('') + '</div>';
        } else if (softFailed.length) {
            banners += '<div class="notice"><b>软校验提示（不阻断发布）：</b>' + softFailed.map(function (c) {
                return '<div>• ' + esc(c.label || c.key) + '：' + esc(c.message || '') + '</div>';
            }).join('') + '</div>';
        }

        var checksCard = '<div class="card"><h2>发布校验</h2>' +
            '<div class="syl-checks">' + sylCheckHtml(d.checks) + '</div></div>';

        var levelOpts = [['A', 'A · 官方大纲'], ['B', 'B · 官方条目整理'], ['C', 'C · 站内整理']].map(function (it) {
            return '<option value="' + it[0] + '"' + ((d.source_level || 'B') === it[0] ? ' selected' : '') + '>' + it[1] + '</option>';
        }).join('');
        var basicCard = '<div class="card"><h2>大纲信息</h2>' +
            '<div class="form-grid">' +
                '<div><label for="syl-f-code">考试代码</label><input type="text" id="syl-f-code" maxlength="48" value="' + esc(d.exam_code || '') + '"' + dis + '></div>' +
                '<div><label for="syl-f-version">版本号</label><input type="text" id="syl-f-version" maxlength="24" value="' + esc(d.version || '') + '"' + dis + '></div>' +
                '<div><label for="syl-f-level">来源等级</label><select id="syl-f-level"' + dis + '>' + levelOpts + '</select></div>' +
                '<div><label for="syl-f-checked">核对日期</label><input type="date" id="syl-f-checked" value="' + esc(d.checked_at || '') + '"' + dis + '></div>' +
                '<div><label for="syl-f-from">生效日期</label><input type="date" id="syl-f-from" value="' + esc(d.effective_from || '') + '"' + dis + '>' +
                    '<span class="field-tip">留空则发布时自动填当天</span></div>' +
                '<div><label for="syl-f-checkedby">核对人</label><input type="text" id="syl-f-checkedby" maxlength="64" value="' + esc(d.checked_by || '') + '"' + dis + '></div>' +
                '<div><label for="syl-f-duration">考试时长（分钟）</label><input type="number" id="syl-f-duration" min="0" max="1440" value="' + esc(d.duration_minutes || 0) + '"' + dis + '></div>' +
                '<div><label for="syl-f-total">总题数</label><input type="number" id="syl-f-total" min="0" max="65535" value="' + esc(d.total_questions || 0) + '"' + dis + '></div>' +
                '<div><label for="syl-f-single">单选题数</label><input type="number" id="syl-f-single" min="0" max="65535" value="' + esc(d.single_count || 0) + '"' + dis + '></div>' +
                '<div><label for="syl-f-multiple">多选题数</label><input type="number" id="syl-f-multiple" min="0" max="65535" value="' + esc(d.multiple_count || 0) + '"' + dis + '></div>' +
                '<div><label for="syl-f-pass">及格分</label><input type="number" id="syl-f-pass" min="0" step="0.01" value="' + esc(d.pass_score || 0) + '"' + dis + '>' +
                    '<span class="field-tip">站内满分 = 总题数（答对 1 题得 1 分）</span></div>' +
                '<div><label for="syl-f-total-score">站内满分</label><input type="text" id="syl-f-total-score" class="is-locked" value="' + esc(fmtNum(d.total_score)) + '" disabled></div>' +
            '</div>' +
            '<label for="syl-f-url">来源链接</label><input type="text" id="syl-f-url" maxlength="500" value="' + esc(d.source_url || '') + '"' + dis + '>' +
            '<label for="syl-f-notes">备注</label><textarea id="syl-f-notes" rows="2" maxlength="500"' + dis + '>' + esc(d.notes || '') + '</textarea>' +
            (editable ? '' : '<p class="field-tip">当前状态不可编辑，请克隆为新版本后修改。</p>') +
            '</div>';

        var domainsCard = '<div class="card"><h2>知识域与知识点 ' +
                '<span class="syl-weight-sum" id="syl-weight-sum"></span>' +
                '<span class="syl-quota-sum" id="syl-quota-sum"></span></h2>' +
            '<div id="syl-domains"></div>' +
            '<div class="btn-row" style="margin-top:4px">' +
                (editable ? '<button type="button" class="btn btn-ghost" id="syl-add-domain">＋ 添加知识域</button>' : '') +
            '</div></div>';

        var bankRows = linkedBanks.map(function (b) {
            return '<tr>' +
                '<td><b>' + esc(b.name || '') + '</b><div class="muted">/' + esc(b.slug || '') + '</div></td>' +
                '<td>' + sylPill(b.status) + '</td>' +
                '<td>' + esc(b.active_count || 0) + ' 题<div class="muted">每卷 ' + esc(b.total_questions || 0) + ' 题</div></td>' +
                '<td>' + esc(b.bound_count || 0) + ' 题</td>' +
                '<td><div class="row-actions">' +
                    (status !== 'retired' ? '<button type="button" class="btn btn-ghost btn-sm" data-syl-pick-bank="' + b.id + '">管理挂题</button>' : '') +
                '</div></td></tr>';
        }).join('');
        var avail = d.available_banks || [];
        var bankAdd = '';
        if (status !== 'retired') {
            if (avail.length) {
                bankAdd = '<div class="syl-bank-add">' +
                    '<select id="syl-bank-add"><option value="">选择当前认证下的题库…</option>' +
                    avail.map(function (b) {
                        return '<option value="' + b.id + '">' + esc(b.name) + '（' + esc(b.active_count) + ' 题 · ' +
                            (b.status === 'published' ? '已发布' : '草稿') + '）</option>';
                    }).join('') + '</select>' +
                    '<button type="button" class="btn btn-ghost" id="syl-bank-bind">关联到当前大纲</button>' +
                    '<span class="field-tip" style="margin:0">只能关联当前认证下的题库；同认证可改挂版本，跨认证会被拒绝。</span>' +
                    '</div>';
            } else {
                bankAdd = '<p class="field-tip">当前认证下没有可关联的其他题库；请先在「模拟题库」中为该认证创建题库。</p>';
            }
        }
        var unbound = Number(d.unbound_questions || 0);
        var banksCard = '<div class="card"><h2>关联题库</h2>' +
            (unbound > 0 ? '<div class="notice">关联题库中还有 <b>' + unbound + '</b> 道题未挂载到知识点，可点击题库行的「管理挂题」批量挂载。</div>' : '') +
            '<table class="pb-table syl-table" id="syl-bank-table"><thead><tr><th>题库</th><th>状态</th><th>题库题量</th><th>已挂载</th><th>操作</th></tr></thead><tbody>' +
            (bankRows || '<tr><td colspan="5" class="empty">尚未关联题库；发布前至少需要 1 套已发布题库</td></tr>') +
            '</tbody></table>' + bankAdd + '</div>';

        var gapsCard = '<div class="card"><h2>缺口明细 <span class="muted syl-card-sub">合计缺口 ' + esc(g.total_gap || 0) + ' 题</span></h2>' +
            '<div class="pb-toolbar">' +
                '<label class="syl-check-label"><input type="checkbox" id="syl-gaps-only" checked> 只看有缺口 / 超配的知识点</label>' +
                '<span class="muted">按大纲顺序列出各知识点的配额、已挂题数与建议补题题型</span>' +
            '</div>' +
            '<div id="syl-gaps-table" style="overflow:auto"><table class="pb-table syl-table"><thead><tr>' +
                '<th>知识域</th><th>知识点</th><th>配额</th><th>已挂</th><th>缺口</th><th>建议题型</th><th>操作</th>' +
            '</tr></thead><tbody id="syl-gaps-body"></tbody></table></div></div>';

        view.innerHTML = '<div class="syl-back"><a class="btn btn-ghost btn-sm" href="#syllabus">← 返回大纲列表</a></div>' +
            '<div class="card"><div class="pb-detail-head">' +
                '<div><h2>' + esc(d.cert_name || '') + ' · ' + esc(d.version || '') + '</h2>' +
                '<p class="syl-head-meta">' + meta + '</p>' +
                '<p class="muted syl-head-updated">更新于 ' + esc(String(d.updated_at || '').slice(0, 19)) +
                    (d.created_by ? ' · 创建人 ' + esc(d.created_by) : '') + '</p></div>' +
                '<div class="btn-row">' + actions.join('') + '</div>' +
            '</div></div>' +
            banners + checksCard + basicCard + domainsCard + banksCard + gapsCard;

        // ---- 事件绑定 ----
        var saveBtn = document.getElementById('syl-save-btn');
        if (saveBtn) {
            saveBtn.addEventListener('click', function () {
                saveSyllabusDraft().catch(function (err) { toast(err.message, 'err'); });
            });
            document.getElementById('syl-publish-btn').addEventListener('click', function () {
                publishSyllabusDraft().catch(function (err) { toast(err.message, 'err'); });
            });
        }
        var retireBtn = document.getElementById('syl-retire-btn');
        if (retireBtn) retireBtn.addEventListener('click', function () {
            retireSyllabus().catch(function (err) { toast(err.message, 'err'); });
        });
        document.getElementById('syl-clone-btn').addEventListener('click', openCloneModal);

        var totalInput = document.getElementById('syl-f-total');
        if (totalInput) {
            totalInput.addEventListener('input', function () {
                var ts = document.getElementById('syl-f-total-score');
                if (ts) ts.value = fmtNum(totalInput.value);
                updateSylTotals();
            });
        }

        var domainsEl = document.getElementById('syl-domains');
        domainsEl.addEventListener('input', onDomainsInput);
        domainsEl.addEventListener('click', onDomainsClick);
        var addDomainBtn = document.getElementById('syl-add-domain');
        if (addDomainBtn) {
            addDomainBtn.addEventListener('click', function () {
                sylState.domains.push({
                    id: 0, code: '', name: '', weight: 0,
                    nodes: [{ id: 0, code: '', name: '', points: '', quota: 0, question_count: 0, single_count: 0, multiple_count: 0 }]
                });
                renderDomainsEditor();
            });
        }

        var bankTable = document.getElementById('syl-bank-table');
        if (bankTable) {
            bankTable.addEventListener('click', function (e) {
                var btn = e.target.closest('[data-syl-pick-bank]');
                if (!btn) return;
                openBindPicker(0, Number(btn.getAttribute('data-syl-pick-bank'))).catch(function (err) { toast(err.message, 'err'); });
            });
        }
        var bankBindBtn = document.getElementById('syl-bank-bind');
        if (bankBindBtn) {
            bankBindBtn.addEventListener('click', async function () {
                var sel = document.getElementById('syl-bank-add');
                var bankId = Number(sel && sel.value || 0);
                if (!bankId) { toast('请先选择要关联的题库', 'err'); return; }
                bankBindBtn.disabled = true;
                try {
                    var out = await api('/syllabi/' + d.id + '/bind', jsonBody({ bank_id: bankId }));
                    toast(out.message, 'ok');
                    sylKeepScroll = true;
                    await render();
                } catch (err) {
                    toast(err.message, 'err');
                    bankBindBtn.disabled = false;
                }
            });
        }

        document.getElementById('syl-gaps-only').addEventListener('change', renderGapsBody);
        document.getElementById('syl-gaps-table').addEventListener('click', function (e) {
            var pick = e.target.closest('[data-syl-pick-node]');
            if (!pick) return;
            openBindPicker(Number(pick.getAttribute('data-syl-pick-node'))).catch(function (err) { toast(err.message, 'err'); });
        });

        renderDomainsEditor();
        renderGapsBody();
        if (keepScroll) window.scrollTo(0, scrollTop);
        else window.scrollTo(0, 0);
    }

    async function saveSyllabusDraft() {
        if (!sylState) return;
        var d = sylState.detail;
        if (!d.can_edit) { toast('当前状态不可编辑，请先克隆为新版本', 'err'); return; }
        for (var di = 0; di < sylState.domains.length; di++) {
            var dom = sylState.domains[di];
            if (!String(dom.name || '').trim()) { toast('第 ' + (di + 1) + ' 个知识域缺少名称', 'err'); return; }
            for (var ni = 0; ni < (dom.nodes || []).length; ni++) {
                if (!String(dom.nodes[ni].name || '').trim()) {
                    toast('知识域「' + dom.name + '」第 ' + (ni + 1) + ' 个知识点缺少名称', 'err');
                    return;
                }
            }
        }
        var payload = {
            exam_code: sylVal('syl-f-code'),
            version: sylVal('syl-f-version'),
            effective_from: sylVal('syl-f-from'),
            duration_minutes: sylNum('syl-f-duration'),
            total_questions: sylNum('syl-f-total'),
            single_count: sylNum('syl-f-single'),
            multiple_count: sylNum('syl-f-multiple'),
            pass_score: sylNum('syl-f-pass'),
            source_level: sylVal('syl-f-level') || 'B',
            source_url: sylVal('syl-f-url'),
            checked_at: sylVal('syl-f-checked'),
            checked_by: sylVal('syl-f-checkedby'),
            notes: sylVal('syl-f-notes'),
            domains: sylState.domains.map(function (dom) {
                return {
                    id: dom.id || 0,
                    name: String(dom.name || '').trim(),
                    weight: Number(dom.weight) || 0,
                    nodes: (dom.nodes || []).map(function (n) {
                        return {
                            id: n.id || 0,
                            name: String(n.name || '').trim(),
                            points: String(n.points || ''),
                            quota: Math.round(Number(n.quota) || 0)
                        };
                    })
                };
            })
        };
        var btn = document.getElementById('syl-save-btn');
        if (btn) btn.disabled = true;
        try {
            var out = await api('/syllabi/' + d.id, jsonBody(payload));
            toast(out.message, 'ok');
            sylKeepScroll = true;
            await render();
        } catch (err) {
            toast(err.message, 'err');
            if (btn) btn.disabled = false;
        }
    }

    async function publishSyllabusDraft() {
        if (!sylState) return;
        var d = sylState.detail;
        if (!confirm('发布后「' + d.version + '」将成为现行大纲，该认证下其他已发布版本会自动下线。确认发布？')) return;
        try {
            var out = await api('/syllabi/' + d.id + '/publish', { method: 'POST' });
            toast(out.message, 'ok');
            sylKeepScroll = true;
            await render();
        } catch (err) {
            toast(err.message, 'err');
            sylKeepScroll = true;
            await render().catch(function () {});
        }
    }

    async function retireSyllabus() {
        if (!sylState) return;
        var d = sylState.detail;
        if (!confirm('下线后认证页将回退到认证介绍里的考试方向，本版本变为历史版本（仍可查阅但不可编辑）。确认下线「' + d.version + '」？')) return;
        try {
            var out = await api('/syllabi/' + d.id + '/retire', { method: 'POST' });
            toast(out.message, 'ok');
            sylKeepScroll = true;
            await render();
        } catch (err) { toast(err.message, 'err'); }
    }

    function openCloneModal() {
        if (!sylState) return;
        var d = sylState.detail;
        openModal('克隆为新版本',
            '<form id="syl-clone-form">' +
                '<label for="syl-clone-version">新版本号</label>' +
                '<input type="text" id="syl-clone-version" maxlength="24" value="' + esc(nextVersion(d.version)) + '" required>' +
                '<span class="field-tip">将复制当前大纲的全部知识域、知识点配额，并继承关联题库，生成一个新的「草稿」；当前版本状态不变。</span>' +
                '<div class="btn-row" style="margin-top:16px">' +
                    '<button type="submit" class="btn">创建草稿</button>' +
                    '<button type="button" class="btn btn-ghost" data-close>取消</button>' +
                '</div>' +
            '</form>');
        document.getElementById('syl-clone-form').addEventListener('submit', async function (e) {
            e.preventDefault();
            var version = document.getElementById('syl-clone-version').value.trim();
            try {
                var out = await api('/syllabi/' + d.id + '/clone', jsonBody({ version: version }));
                toast(out.message, 'ok');
                closeModal();
                if (location.hash === '#syllabus/' + out.data.id) await render();
                else location.hash = 'syllabus/' + out.data.id;
            } catch (err) { toast(err.message, 'err'); }
        });
    }

    async function openBindPicker(nodeId, bankId) {
        if (!sylState) return;
        var d = sylState.detail;
        var banks = d.banks || [];
        if (!banks.length) { toast('请先在本页「关联题库」中关联一套题库', 'err'); return; }
        var bank = null;
        if (bankId) bank = banks.filter(function (b) { return Number(b.id) === Number(bankId); })[0];
        bank = bank || banks[0];
        var nodeIndex = {};
        var groupsHtml = (d.domains || []).map(function (dom) {
            var opts = (dom.nodes || []).map(function (n) {
                nodeIndex[n.id] = (n.code || '') + ' ' + (n.name || '');
                return '<option value="' + n.id + '"' + (Number(nodeId) === Number(n.id) ? ' selected' : '') + '>' +
                    esc((n.code || '') + ' ' + (n.name || '')) + '</option>';
            }).join('');
            return opts ? '<optgroup label="' + esc((dom.code || '') + ' · ' + (dom.name || '')) + '">' + opts + '</optgroup>' : '';
        }).join('');
        openModal('题目挂载 · ' + (bank.name || ''),
            '<div class="syl-pick-head">' +
                '<div><label for="syl-pick-node">目标知识点</label><select id="syl-pick-node">' +
                    '<option value="0">— 不挂载（仅解绑）—</option>' + groupsHtml + '</select></div>' +
                '<div><label for="syl-pick-filter">显示范围</label><select id="syl-pick-filter">' +
                    '<option value="all">全部题目</option><option value="unbound">仅未挂载</option>' +
                    '<option value="node">仅当前知识点</option><option value="other">不在当前知识点</option>' +
                '</select></div>' +
            '</div>' +
            '<div class="syl-pick-tools">' +
                '<label class="syl-check-label"><input type="checkbox" id="syl-pick-all"> 全选当前可见</label>' +
                '<span class="muted" id="syl-pick-count"></span>' +
            '</div>' +
            '<div id="syl-pick-list" class="syl-pick-list"><div class="loading">正在加载题目…</div></div>' +
            '<div class="btn-row" style="margin-top:14px">' +
                '<button type="button" class="btn" id="syl-pick-bind">挂载所选到当前知识点</button>' +
                '<button type="button" class="btn btn-danger-ghost" id="syl-pick-unbind">解绑所选</button>' +
                '<button type="button" class="btn btn-ghost" data-close>关闭</button>' +
            '</div>' +
            '<p class="field-tip">挂载后题目归属所选知识点；把题目从原知识点改挂到新知识点会直接移动。题库题量较大时可用上方「显示范围」筛选。</p>');
        var listEl = document.getElementById('syl-pick-list');
        var nodeSel = document.getElementById('syl-pick-node');
        var filterSel = document.getElementById('syl-pick-filter');
        var allCb = document.getElementById('syl-pick-all');
        sylPick = { syllabusId: d.id, bankId: bank.id, questions: [], selected: {}, nodeIndex: nodeIndex };

        function visibleQuestions() {
            var target = Number(nodeSel.value || 0);
            var mode = filterSel.value;
            return sylPick.questions.filter(function (q) {
                var qn = Number(q.syllabus_node_id || 0);
                if (mode === 'unbound' && qn !== 0) return false;
                if (mode === 'node' && qn !== target) return false;
                if (mode === 'other' && qn === target) return false;
                return true;
            });
        }
        function selectedIds() {
            return Object.keys(sylPick.selected).filter(function (k) { return sylPick.selected[k]; })
                .map(function (k) { return Number(k); });
        }
        function updatePickCount() {
            var items = visibleQuestions();
            var countEl = document.getElementById('syl-pick-count');
            if (countEl) {
                countEl.textContent = '题库共 ' + sylPick.questions.length + ' 题 · 当前显示 ' + items.length +
                    ' 题 · 已选 ' + selectedIds().length + ' 题';
            }
            allCb.checked = items.length > 0 && items.every(function (q) { return !!sylPick.selected[q.id]; });
        }
        function renderPickList() {
            var items = visibleQuestions();
            listEl.innerHTML = items.map(function (q) {
                var qn = Number(q.syllabus_node_id || 0);
                var info = sylPick.nodeIndex[qn];
                var nodeText = qn
                    ? ('已挂 ' + esc(info || ('节点 #' + qn)))
                    : '<span class="syl-warn-text">未挂载</span>';
                return '<label class="syl-pick-row">' +
                    '<input type="checkbox" class="syl-pick-cb" value="' + q.id + '"' + (sylPick.selected[q.id] ? ' checked' : '') + '>' +
                    '<span class="syl-pick-id">#' + q.id + '</span>' +
                    '<span class="bank-pill is-' + esc(q.type) + '">' + esc(qTypeLabel(q.type)) + '</span>' +
                    '<span class="syl-pick-text">' + esc(String(q.question || '').replace(/\s+/g, ' ').slice(0, 110)) + '</span>' +
                    '<span class="syl-pick-qnode">' + nodeText + '</span>' +
                    '</label>';
            }).join('') || '<div class="empty">没有符合当前筛选条件的题目</div>';
            updatePickCount();
        }

        nodeSel.addEventListener('change', renderPickList);
        filterSel.addEventListener('change', renderPickList);
        allCb.addEventListener('change', function () {
            visibleQuestions().forEach(function (q) { sylPick.selected[q.id] = allCb.checked; });
            renderPickList();
        });
        listEl.addEventListener('change', function (e) {
            if (!e.target.classList || !e.target.classList.contains('syl-pick-cb')) return;
            sylPick.selected[e.target.value] = e.target.checked;
            updatePickCount();
        });
        async function submitBind(targetNode, verb) {
            var ids = selectedIds();
            if (!ids.length) { toast('请先勾选要' + verb + '的题目', 'err'); return; }
            if (verb === '挂载' && !targetNode) { toast('请选择要挂载到的知识点', 'err'); return; }
            if (verb === '解绑' && !confirm('确认把所选 ' + ids.length + ' 道题从知识点解绑？题目仍保留在题库中。')) return;
            try {
                var out = await api('/syllabi/' + d.id + '/bind', jsonBody({ question_ids: ids, node_id: targetNode }));
                toast(out.message, 'ok');
                closeModal();
                sylKeepScroll = true;
                await render();
            } catch (err) { toast(err.message, 'err'); }
        }
        document.getElementById('syl-pick-bind').addEventListener('click', function () {
            submitBind(Number(nodeSel.value || 0), '挂载');
        });
        document.getElementById('syl-pick-unbind').addEventListener('click', function () {
            submitBind(0, '解绑');
        });

        try {
            var res = await api('/practice-banks/' + bank.id);
            sylPick.questions = res.data.questions || [];
        } catch (err) {
            listEl.innerHTML = '<div class="empty">加载题目失败：' + esc(err.message) + '</div>';
            return;
        }
        renderPickList();
    }

    // ---------------------------------------------------------------- 调度
    // 串行渲染 + 导航代次：快速连点菜单时，先发出的请求即使晚回来，
    // 也不会把后点的页面覆盖掉（历史 bug：点「修改密码」偶尔停在概览）。
    var navSeq = 0;
    var renderQueue = Promise.resolve();

    // ------------------------------------------------------------------ 首页广告位 v2.3
    var bannerState = { page: 1, status: '', uploaded: '' };

    async function renderBanners() {
        var params = '?page=' + bannerState.page + '&page_size=10'
            + (bannerState.status ? '&status=' + encodeURIComponent(bannerState.status) : '');
        var data = (await api('/banners' + params)).data || {};
        var items = data.items || [];
        var rows = items.map(function (b) {
            var status = b.status === 'enabled'
                ? '<span class="tag-on">启用</span>' : '<span class="tag-off">停用</span>';
            if (b.status === 'enabled' && b.active) status = '<span class="tag-on">投放中</span>';
            var window = (b.valid_from ? esc(b.valid_from) : '立即')
                + ' ~ ' + (b.valid_to ? esc(b.valid_to) : '长期');
            return '<tr>'
                + '<td>' + b.id + '</td>'
                + '<td><b>' + esc(b.name) + '</b></td>'
                + '<td><img src="' + esc(b.image_url) + '" alt="" class="banner-thumb" onerror="this.style.display=\'none\'"></td>'
                + '<td>' + status + '</td>'
                + '<td>' + b.priority + '</td>'
                + '<td class="banner-window">' + window + '</td>'
                + '<td class="table-ops">'
                + '<button type="button" data-banner-edit="' + b.id + '">编辑</button>'
                + '<button type="button" data-banner-toggle="' + b.id + '" data-status="' + esc(b.status) + '">'
                + (b.status === 'enabled' ? '停用' : '启用') + '</button>'
                + '<button type="button" class="danger" data-banner-delete="' + b.id + '">删除</button>'
                + '</td></tr>';
        }).join('');

        view.innerHTML = '<div class="banner-toolbar">'
            + '<span class="muted">共 ' + (data.total || 0) + ' 条广告；同一时段只展示优先级最高的一条，未投放时首页显示每日名言。</span>'
            + '<button type="button" class="btn" id="banner-add">+ 新增广告</button></div>'
            + '<div class="filter-bar"><label>状态 <select id="banner-status">'
            + '<option value="">全部</option>'
            + '<option value="enabled"' + (bannerState.status === 'enabled' ? ' selected' : '') + '>启用</option>'
            + '<option value="disabled"' + (bannerState.status === 'disabled' ? ' selected' : '') + '>停用</option>'
            + '</select></label></div>'
            + '<div class="panel"><table class="admin-table"><thead><tr>'
            + '<th>ID</th><th>名称</th><th>图片</th><th>状态</th><th>优先级</th><th>投放时间</th><th>操作</th>'
            + '</tr></thead><tbody>' + (rows || '<tr><td colspan="7" class="empty">暂无广告，点击「新增广告」上传 Banner。</td></tr>') + '</tbody></table></div>'
            + '<div class="pager"><button type="button" data-banner-page="' + Math.max(1, bannerState.page - 1) + '">上一页</button>'
            + '<span>第 ' + bannerState.page + ' / ' + Math.max(1, data.pages || 1) + ' 页</span>'
            + '<button type="button" data-banner-page="' + Math.min(data.pages || 1, bannerState.page + 1) + '">下一页</button></div>';

        document.getElementById('banner-add').onclick = function () { openBannerEditor(null); };
        document.getElementById('banner-status').onchange = function (e) {
            bannerState.status = e.target.value; bannerState.page = 1; renderBanners();
        };
        Array.prototype.forEach.call(view.querySelectorAll('[data-banner-page]'), function (btn) {
            btn.onclick = function () { bannerState.page = parseInt(btn.getAttribute('data-banner-page'), 10); renderBanners(); };
        });
        Array.prototype.forEach.call(view.querySelectorAll('[data-banner-edit]'), function (btn) {
            btn.onclick = async function () {
                var detail = (await api('/banners/' + btn.getAttribute('data-banner-edit'))).data;
                openBannerEditor(detail);
            };
        });
        Array.prototype.forEach.call(view.querySelectorAll('[data-banner-toggle]'), function (btn) {
            btn.onclick = async function () {
                try {
                    await api('/banners/' + btn.getAttribute('data-banner-toggle') + '/toggle',
                        jsonBody({ status: btn.getAttribute('data-status') }));
                    toast('状态已更新'); renderBanners();
                } catch (err) { toast(err.message, 'error'); }
            };
        });
        Array.prototype.forEach.call(view.querySelectorAll('[data-banner-delete]'), function (btn) {
            btn.onclick = async function () {
                if (!confirm('确定删除这条广告？')) return;
                try {
                    await api('/banners/' + btn.getAttribute('data-banner-delete'), { method: 'DELETE' });
                    toast('广告已删除'); renderBanners();
                } catch (err) { toast(err.message, 'error'); }
            };
        });
    }

    function openBannerEditor(banner) {
        var b = banner || {};
        bannerState.uploaded = b.image_url || '';
        openModal(banner ? '编辑广告 #' + b.id : '新增广告', ''
            + '<div class="form-grid">'
            + '<label>广告名称<input type="text" id="bf-name" maxlength="100" value="' + esc(b.name || '') + '" placeholder="仅后台识别，不展示在前台"></label>'
            + '<label>优先级<input type="number" id="bf-priority" value="' + (b.priority || 0) + '"></label>'
            + '</div>'
            + '<label>广告图片（JPG / PNG / WebP，≤500KB，建议 1200×120）'
            + '<input type="file" id="bf-file" accept="image/jpeg,image/png,image/webp"></label>'
            + '<div id="bf-preview" class="banner-preview">'
            + (b.image_url ? '<img src="' + esc(b.image_url) + '" alt="预览">' : '<span>尚未上传图片</span>') + '</div>'
            + '<div class="form-grid">'
            + '<label>标题<input type="text" id="bf-title" maxlength="200" value="' + esc(b.title || '') + '"></label>'
            + '<label>副标题<input type="text" id="bf-subtitle" maxlength="200" value="' + esc(b.subtitle || '') + '"></label>'
            + '<label>按钮文案<input type="text" id="bf-cta" maxlength="50" value="' + esc(b.cta_text || '') + '"></label>'
            + '<label>跳转链接<input type="text" id="bf-link" maxlength="500" value="' + esc(b.link_url || '') + '" placeholder="站内路径或白名单 http(s) 地址"></label>'
            + '<label>生效时间<input type="datetime-local" id="bf-from" value="' + esc((b.valid_from || '').replace(' ', 'T')) + '"></label>'
            + '<label>失效时间<input type="datetime-local" id="bf-to" value="' + esc((b.valid_to || '').replace(' ', 'T')) + '"></label>'
            + '</div>'
            + '<label class="inline-check"><input type="checkbox" id="bf-enabled"' + (b.status === 'enabled' ? ' checked' : '') + '> 立即启用</label>'
            + '<div class="modal-actions"><button type="button" class="btn btn-ghost" id="bf-cancel">取消</button>'
            + '<button type="button" class="btn" id="bf-save">保存</button></div>');

        document.getElementById('bf-file').onchange = async function (e) {
            var file = e.target.files[0];
            if (!file) return;
            if (file.size > 500 * 1024) { toast('图片不能超过 500KB', 'error'); return; }
            var form = new FormData();
            form.append('image', file);
            try {
                var result = await api('/banners/upload', { method: 'POST', body: form });
                bannerState.uploaded = result.data.image_url;
                document.getElementById('bf-preview').innerHTML = '<img src="' + esc(bannerState.uploaded) + '" alt="预览">';
                toast('图片已上传');
            } catch (err) { toast(err.message, 'error'); }
        };
        document.getElementById('bf-cancel').onclick = closeModal;
        document.getElementById('bf-save').onclick = async function () {
            var val = function (id) { return document.getElementById(id).value.trim(); };
            var payload = {
                name: val('bf-name'), image_url: bannerState.uploaded,
                priority: parseInt(val('bf-priority'), 10) || 0,
                title: val('bf-title'), subtitle: val('bf-subtitle'),
                cta_text: val('bf-cta'), link_url: val('bf-link'),
                valid_from: val('bf-from'), valid_to: val('bf-to'),
                status: document.getElementById('bf-enabled').checked ? 'enabled' : 'disabled'
            };
            try {
                if (banner) await api('/banners/' + b.id, jsonBody(payload));
                else await api('/banners', jsonBody(payload));
                closeModal(); toast('广告已保存'); renderBanners();
            } catch (err) { toast(err.message, 'error'); }
        };
    }

    async function paint(key) {
        if (!Object.prototype.hasOwnProperty.call(SECTIONS, key)) {
            activateMenu('overview');
            view.innerHTML = '<div class="card"><div class="empty">' +
                '当前浏览器加载的管理端脚本不是最新版本，找不到「' + esc(key) + '」模块。<br>' +
                '请按 <b>Ctrl + F5</b>（macOS 为 <b>Cmd + Shift + R</b>）强制刷新后重试。</div></div>';
            return;
        }
        var hashArg = parseHash();
        var arg = hashArg.key === key ? hashArg.arg : '';
        activateMenu(key);
        view.innerHTML = '<div class="loading">正在加载管理数据…</div>';
        try {
            if (key === 'overview') await renderOverview();
            else if (key === 'sets') await renderSets();
            else if (key === 'import') await renderBankImport();
            else if (key === 'intros') await renderIntros('');
            else if (key === 'users') await renderUsers();
            else if (key === 'password') await renderPassword();
            else if (key === 'records') await renderRecords();
            else if (key === 'categories') await renderCategories('');
            else if (key === 'questions') await renderQuestions('', '', 1);
            else if (key === 'practice') await renderPracticeBanks('', '');
            else if (key === 'syllabus') {
                var keep = sylKeepScroll;
                sylKeepScroll = false;
                if (arg) await renderSyllabusDetail(arg, keep);
                else await renderSyllabusList();
            }
            else if (key === 'rankings') await renderRankings('day');
            else if (key === 'banners') await renderBanners();
        } catch (err) {
            view.innerHTML = '<div class="card"><div class="empty">加载失败：' + esc(err.message) + '</div></div>';
        }
    }

    function render() {
        var seq = ++navSeq;
        var key = currentSection();
        renderQueue = renderQueue.then(function () {
            // 排队期间用户已经切到别的模块，这一次就不必再渲染了
            if (seq !== navSeq) return null;
            return paint(key);
        });
        return renderQueue;
    }

    function goSection(key) {
        if (location.hash === '#' + key) {
            render();
            return;
        }
        // 交给 hashchange 统一渲染，避免同一导航被渲染两次
        location.hash = key;
    }

    document.getElementById('admin-menu').addEventListener('click', function (e) {
        var btn = e.target.closest('[data-section]');
        if (!btn) return;
        goSection(btn.getAttribute('data-section'));
    });
    view.addEventListener('click', function (e) {
        var go = e.target.closest('[data-go]');
        if (go) { goSection(go.getAttribute('data-go')); return; }
        var el = e.target.closest('[data-action]');
        if (!el) return;
        var action = el.getAttribute('data-action');
        var date = el.getAttribute('data-date');
        if (action === 'edit') openEditor(date).catch(function (err) { toast(err.message, 'err'); });
        if (action === 'delete') openDelete(date).catch(function (err) { toast(err.message, 'err'); });
        if (action === 'reload') render();
    });
    document.getElementById('modal-close').addEventListener('click', closeModal);
    modal.addEventListener('click', function (e) {
        if (e.target === modal || e.target.closest('[data-close]')) closeModal();
    });
    document.getElementById('logout-btn').addEventListener('click', async function () {
        try { await api('/logout', { method: 'POST' }); } catch (e) { /* 忽略 */ }
        location.href = '/admin/login';
    });
    window.addEventListener('hashchange', render);

    (async function boot() {
        try {
            var s = await api('/session');
            if (!s.data.logged_in) { location.href = '/admin/login'; return; }
            me = s.data.admin;
            document.getElementById('admin-name').textContent = s.data.admin.username;
            // replaceState 只补地址栏，不触发 hashchange，避免启动时渲染两遍
            if (!location.hash) history.replaceState(null, '', '#overview');
            await render();
        } catch (err) {
            view.innerHTML = '<div class="card"><div class="empty">初始化失败：' + esc(err.message) + '</div></div>';
        }
    })();
})();
