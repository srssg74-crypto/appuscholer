/* Appuscholar sharing screen for the student (Version 223): send the open paper to a supervisor as plain text, see
   who it went to, read and answer comments, and take a share back.
   Nothing here runs while SHARING_ENABLED in sharing-core.js is false: the app never loads this file then.
   Everything a person typed (titles, comments) is put on the page with textContent, never as markup. */
(function () {
  var S = window.AppuSharing;
  var dlg = null;
  var ctx = null;

  var T = {
    title: ['Send to my supervisor', 'अपने supervisor को भेजें'],
    intro: ['Your supervisor reads a plain-text copy: no pictures, tables or formatting. They need an Appuscholar account that uses the same email address (ask your teacher for an invite code if they have none), and the link works only while they are signed in. The copy stays on Appuscholar\u2019s server until the date you choose. You can take it back at any time.',
      'Supervisor को plain-text प्रति दिखती है: तस्वीरें, tables और formatting नहीं। उनके पास उसी email वाला Appuscholar account होना चाहिए (न हो तो अपने शिक्षक से invite code माँगिए), और link तभी खुलता है जब वे sign in हों। प्रति आपकी चुनी तारीख़ तक Appuscholar के server पर रहती है। आप इसे कभी भी वापस ले सकते हैं।'],
    warn: ['Never send participants\u2019 names, answers or any data that could identify them.', 'Participants के नाम, जवाब या उन्हें पहचानने वाला कोई भी data कभी न भेजें।'],
    email: ['Supervisor\u2019s email address', 'Supervisor का email address'],
    name: ['Title', 'शीर्षक'],
    days: ['Keep the copy for', 'प्रति कितने दिन रहे'],
    dayWord: ['days', 'दिन'],
    chars: ['characters will be sent', 'अक्षर भेजे जाएँगे'],
    confirm: ['I have checked that this text holds no participant data.', 'मैंने देख लिया है कि इस text में participant data नहीं है।'],
    send: ['Send', 'भेजें'],
    close: ['Close', 'बंद करें'],
    mine: ['Sent so far', 'अब तक भेजा गया'],
    none: ['Nothing sent yet.', 'अभी कुछ नहीं भेजा।'],
    copyLink: ['Copy link', 'Link copy करें'],
    comments: ['Comments', 'टिप्पणियाँ'],
    del: ['Take back', 'वापस लें'],
    delAsk: ['Take this copy back? The link stops working and the comments are removed.', 'यह प्रति वापस लें? Link काम करना बंद कर देगा और टिप्पणियाँ हट जाएँगी।'],
    reply: ['Write a reply', 'जवाब लिखिए'],
    post: ['Post', 'भेजें'],
    you: ['You', 'आप'],
    noCom: ['No comments yet.', 'अभी कोई टिप्पणी नहीं।'],
    sent: ['Sent. Give your supervisor this link:', 'भेज दिया। अपने supervisor को यह link दीजिए:'],
    copied: ['Link copied.', 'Link copy हो गया।'],
    signin: ['Sign in to your Appuscholar account first (Profile).', 'पहले अपने Appuscholar account में sign in कीजिए (Profile)।'],
    sure: ['Tick the box to confirm.', 'पुष्टि के लिए box पर निशान लगाइए।'],
    working: ['Working\u2026', 'हो रहा है\u2026'],
    e_INVALID_INPUT: ['Check the fields: a valid email, a title, some text, and 1 to 89 days.', 'Fields जाँचिए: सही email, शीर्षक, कुछ text और 1 से 89 दिन।'],
    e_NOT_ALLOWED: ['The server did not allow this. Your account may be suspended or expired.', 'Server ने इसकी अनुमति नहीं दी। आपका account रुका हुआ या समाप्त हो सकता है।'],
    e_NETWORK: ['No connection. Try again.', 'Connection नहीं है। फिर कोशिश कीजिए।'],
    e_SHARING_OFF: ['Sharing is not open yet.', 'Sharing अभी शुरू नहीं हुई है।'],
    e_NOT_SIGNED_IN: ['Sign in to your Appuscholar account first (Profile).', 'पहले अपने Appuscholar account में sign in कीजिए (Profile)।'],
    e_EMAIL_NOT_VERIFIED: ['Verify your email address first.', 'पहले अपना email address verify कीजिए।'],
    e_SHARE_GONE: ['This copy is gone.', 'यह प्रति अब नहीं है।'],
    v_title: ['Write a title.', 'शीर्षक लिखिए।'],
    v_title_long: ['The title is too long.', 'शीर्षक बहुत लंबा है।'],
    v_text: ['The paper is empty.', 'Paper खाली है।'],
    v_text_long: ['The paper is longer than 100,000 characters. Send one part at a time.', 'Paper 1,00,000 अक्षरों से लंबा है। एक बार में एक हिस्सा भेजिए।'],
    v_email: ['Write a valid email address for your supervisor.', 'अपने supervisor का सही email address लिखिए।'],
    v_days: ['Choose how many days to keep the copy.', 'प्रति कितने दिन रहे, चुनिए।'],
    e_OTHER: ['Something went wrong. Try again.', 'कुछ गड़बड़ हुई। फिर कोशिश कीजिए।']
  };
  function t(k) { var v = T[k] || ['', '']; return ctx && ctx.hi ? v[1] : v[0]; }
  function vText(errs) {
    var map = { 'title missing': 'v_title', 'title too long': 'v_title_long', 'text missing': 'v_text', 'text too long': 'v_text_long', 'supervisor email not valid': 'v_email' };
    return errs.map(function (x) { return t(map[x] || (/^days/.test(x) ? 'v_days' : 'e_INVALID_INPUT')); }).join(' ');
  }
  function errText(e) { var k = 'e_' + (e && e.code); return T[k] ? t(k) : t('e_OTHER'); }

  function el(tag, props, kids) {
    var n = document.createElement(tag);
    if (props) Object.keys(props).forEach(function (k) {
      if (k === 'text') n.textContent = props[k];
      else if (k === 'style') n.style.cssText = props[k];
      else if (k.slice(0, 2) === 'on') n[k] = props[k];
      else n.setAttribute(k, props[k]);
    });
    (kids || []).forEach(function (c) { if (c) n.appendChild(c); });
    return n;
  }
  function fmtDate(ms) { try { return new Date(ms).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' }); } catch (e) { return ''; } }
  function linkFor(id) { return location.origin + location.pathname.replace(/[^\/]*$/, '') + 'shared.html#' + id; }

  function ensureDialog() {
    if (dlg && dlg.isConnected) return dlg;
    dlg = document.createElement('dialog');
    dlg.id = 'shareSupDlg';
    dlg.setAttribute('aria-labelledby', 'shareSupTitle');
    dlg.style.cssText = 'max-width:600px;width:94vw;max-height:90vh;overflow:auto;padding:18px 20px;border-radius:14px;border:1px solid var(--border,#ddd)';
    document.body.appendChild(dlg);
    return dlg;
  }

  function note(area, text, bad) { area.textContent = text; area.style.color = bad ? '#a32020' : '#1d6b3a'; }

  /* ---- the list of what was sent, with comments ---- */
  function renderShares(box, b) {
    box.textContent = '';
    b.listMyShares().then(function (list) {
      if (!list.length) { box.appendChild(el('p', { class: 'desc', text: t('none') })); return; }
      list.forEach(function (s) {
        var row = el('div', { 'data-share': s.id, style: 'border:1px solid var(--border,#ddd);border-radius:10px;padding:10px 12px;margin:8px 0' });
        row.appendChild(el('div', { style: 'font-weight:600', text: s.title }));
        row.appendChild(el('div', { class: 'desc', text: (ctx.hi ? s.supervisorEmail + ' को \u00b7 ' + fmtDate(s.expiresAtMs) + ' तक' : 'to ' + s.supervisorEmail + ' \u00b7 until ' + fmtDate(s.expiresAtMs)) }));
        var bar = el('div', { style: 'display:flex;gap:8px;flex-wrap:wrap;margin-top:8px' });
        var cbox = el('div', { style: 'margin-top:8px' });
        var msg = el('div', { 'aria-live': 'polite', style: 'font-size:13px;margin-top:6px' });
        bar.appendChild(el('button', { type: 'button', class: 'btn btn-ghost btn-sm', text: t('copyLink'), 'aria-label': t('copyLink') + ': ' + s.title, onclick: function () {
          var l = linkFor(s.id);
          (navigator.clipboard && navigator.clipboard.writeText ? navigator.clipboard.writeText(l) : Promise.reject()).then(function () { note(msg, t('copied')); }, function () { note(msg, l); });
        } }));
        bar.appendChild(el('button', { type: 'button', class: 'btn btn-ghost btn-sm', text: t('comments'), 'aria-label': t('comments') + ': ' + s.title, onclick: function () { openComments(cbox, b, s.id); } }));
        bar.appendChild(el('button', { type: 'button', class: 'btn btn-ghost btn-sm', text: t('del'), 'aria-label': t('del') + ': ' + s.title, onclick: function () {
          if (!window.confirm(t('delAsk'))) return;
          note(msg, t('working'));
          b.deleteShare(s.id).then(function () { renderShares(box, b); }, function (e) { note(msg, errText(e), true); });
        } }));
        row.appendChild(bar); row.appendChild(msg); row.appendChild(cbox);
        box.appendChild(row);
      });
    }, function (e) { box.appendChild(el('p', { class: 'desc', text: errText(e), style: 'color:#a32020' })); });
  }

  function openComments(cbox, b, id) {
    cbox.textContent = '';
    var list = el('div'), msg = el('div', { 'aria-live': 'polite', style: 'font-size:13px;margin-top:6px' });
    var ta = el('textarea', { rows: '3', maxlength: String(S.LIMITS.comment), 'aria-label': t('reply'), placeholder: t('reply'), style: 'width:100%;box-sizing:border-box;margin-top:6px' });
    function load() {
      list.textContent = '';
      b.listShareComments(id).then(function (cs) {
        if (!cs.length) list.appendChild(el('p', { class: 'desc', text: t('noCom') }));
        cs.forEach(function (c) {
          list.appendChild(el('div', { style: 'margin:6px 0;padding:6px 10px;border-left:3px solid ' + (c.mine ? '#6b3fd1' : '#999') },
            [el('div', { style: 'white-space:pre-wrap;overflow-wrap:anywhere', text: c.text }), el('div', { class: 'desc', text: (c.mine ? t('you') + ' \u00b7 ' : '') + fmtDate(c.atMs) })]));
        });
      }, function (e) { note(msg, errText(e), true); });
    }
    cbox.appendChild(list); cbox.appendChild(ta);
    cbox.appendChild(el('button', { type: 'button', class: 'btn btn-purple btn-sm', style: 'margin-top:6px', text: t('post'), onclick: function () {
      var v = S.buildComment({ text: ta.value }, 'x');
      if (!v.ok) { note(msg, t('e_INVALID_INPUT'), true); return; }
      b.addShareComment(id, ta.value).then(function () { ta.value = ''; msg.textContent = ''; load(); }, function (e) { note(msg, errText(e), true); });
    } }));
    cbox.appendChild(msg);
    load();
  }

  /* ---- the dialog ---- */
  function open(c) {
    ctx = c;
    var d = ensureDialog();
    d.textContent = '';
    var text = String(c.getText() || '');
    d.appendChild(el('h2', { id: 'shareSupTitle', style: 'margin:0 0 6px', text: t('title') }));
    d.appendChild(el('p', { class: 'desc', text: t('intro') }));
    d.appendChild(el('p', { style: 'font-weight:600;margin:6px 0', text: t('warn') }));
    var fEmail = el('input', { type: 'email', id: 'shareSupEmail', autocomplete: 'off', maxlength: String(S.LIMITS.email), style: 'width:100%;box-sizing:border-box' });
    var fTitle = el('input', { type: 'text', id: 'shareSupName', maxlength: String(S.LIMITS.title), style: 'width:100%;box-sizing:border-box' });
    fTitle.value = String(c.getTitle() || '').slice(0, S.LIMITS.title);
    var fDays = el('select', { id: 'shareSupDays' });
    [7, 14, 30, 60, S.LIMITS.maxDays].forEach(function (n) { var o = el('option', { value: String(n), text: n + ' ' + t('dayWord') }); if (n === S.LIMITS.defaultDays) o.selected = true; fDays.appendChild(o); });
    var chk = el('input', { type: 'checkbox', id: 'shareSupOk' });
    var msg = el('div', { id: 'shareSupMsg', 'aria-live': 'polite', style: 'font-size:14px;margin:8px 0;overflow-wrap:anywhere' });
    var mine = el('div', { id: 'shareSupList' });
    var form = el('div');
    form.appendChild(el('label', { for: 'shareSupEmail', style: 'display:block;margin-top:8px;font-weight:600', text: t('email') }));
    form.appendChild(fEmail);
    form.appendChild(el('label', { for: 'shareSupName', style: 'display:block;margin-top:8px;font-weight:600', text: t('name') }));
    form.appendChild(fTitle);
    form.appendChild(el('label', { for: 'shareSupDays', style: 'display:block;margin-top:8px;font-weight:600', text: t('days') }));
    form.appendChild(fDays);
    form.appendChild(el('p', { class: 'desc', id: 'shareSupCount', text: text.length.toLocaleString() + ' ' + t('chars') + (text.length > S.LIMITS.text ? ' (max ' + S.LIMITS.text.toLocaleString() + ')' : '') }));
    form.appendChild(el('label', { style: 'display:flex;gap:8px;align-items:flex-start;margin:8px 0' }, [chk, el('span', { text: t('confirm') })]));
    var send = el('button', { type: 'button', id: 'shareSupSend', class: 'btn btn-purple', text: t('send') });
    form.appendChild(send);
    d.appendChild(form);
    d.appendChild(msg);
    d.appendChild(el('h3', { style: 'margin:14px 0 4px', text: t('mine') }));
    d.appendChild(mine);
    d.appendChild(el('div', { style: 'display:flex;justify-content:flex-end;margin-top:12px' }, [el('button', { type: 'button', class: 'btn btn-ghost', text: t('close'), onclick: function () { d.close(); } })]));
    if (!d.open) d.showModal();

    c.backend().then(function (b) {
      if (!b) { note(msg, t('e_NETWORK'), true); return; }
      c.session().then(function (st) {
        if (!st || st.state !== 'ready') { note(msg, t('signin'), true); send.disabled = true; return; }
        renderShares(mine, b);
        send.onclick = function () {
          if (!chk.checked) { note(msg, t('sure'), true); return; }
          var input = { title: fTitle.value, text: c.getText(), supervisorEmail: fEmail.value, days: Number(fDays.value) };
          var v = S.buildShare(input, 'x', Date.now());
          if (!v.ok) { note(msg, vText(v.errors), true); return; }
          send.disabled = true; note(msg, t('working'));
          b.createShare(input).then(function (id) {
            msg.textContent = ''; msg.style.color = '#1d6b3a';
            msg.appendChild(document.createTextNode(t('sent') + ' '));
            msg.appendChild(el('code', { style: 'user-select:all', text: linkFor(id) }));
            send.disabled = false; chk.checked = false;
            renderShares(mine, b);
          }, function (e) { send.disabled = false; note(msg, errText(e), true); });
        };
      });
    }, function () { note(msg, t('e_NETWORK'), true); });
  }

  window.AppuSharingUI = { open: open, _linkFor: linkFor };
})();
