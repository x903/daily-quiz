/* 考试大纲：认证页模块展开、版本切换、详情页手风琴与锚点目录 */
(function () {
    'use strict';

    // ---- 认证页：展开其余知识域 ----
    var more = document.getElementById('syl-show-more');
    if (more) {
        var rows = document.querySelectorAll('#syl-domain-list .is-extra');
        var expanded = false;
        var labelOpen = more.textContent.trim();
        var total = Number(more.getAttribute('data-total') || 0);
        more.addEventListener('click', function () {
            expanded = !expanded;
            Array.prototype.forEach.call(rows, function (row) { row.hidden = !expanded; });
            more.textContent = expanded
                ? '收起其余 ' + (total > 4 ? total - 4 : rows.length) + ' 个知识域'
                : labelOpen;
            more.classList.toggle('is-open', expanded);
        });
    }

    // ---- 详情页：版本切换 ----
    var sel = document.getElementById('syl-version-select');
    if (sel) {
        sel.addEventListener('change', function () {
            var base = sel.getAttribute('data-base') || location.pathname;
            location.href = base + '?v=' + encodeURIComponent(sel.value);
        });
    }

    // ---- 详情页：手风琴 + 锚点目录 ----
    var acc = document.getElementById('syl-accordion');
    if (acc) {
        var setOpen = function (item, open) {
            if (!item) return;
            item.classList.toggle('is-open', open);
            var head = item.querySelector('.syl-acc-head');
            if (head) head.setAttribute('aria-expanded', open ? 'true' : 'false');
        };

        acc.addEventListener('click', function (e) {
            var head = e.target.closest('.syl-acc-head');
            if (!head) return;
            var item = head.closest('.syl-acc-item');
            if (!item) return;
            setOpen(item, !item.classList.contains('is-open'));
        });

        // 点击目录 / 任意页内锚点：目标是折叠的域时先展开
        document.addEventListener('click', function (e) {
            var link = e.target.closest('a[href^="#"]');
            if (!link) return;
            var hash = link.getAttribute('href');
            if (!hash || hash.length < 2) return;
            var target = document.getElementById(hash.slice(1));
            if (target && target.classList.contains('syl-acc-item')) {
                setOpen(target, true);
            }
        });

        var openHash = function () {
            var hash = location.hash;
            if (!hash || hash.length < 2) return;
            var target = document.getElementById(hash.slice(1));
            if (target && target.classList.contains('syl-acc-item')) {
                setOpen(target, true);
                try { target.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
                catch (err) { target.scrollIntoView(); }
            }
        };
        window.addEventListener('hashchange', openHash);
        if (location.hash) openHash();
    }
})();
