/* Appuscholar: a calm notice for a browser too old to run the app properly (Version 221).
   Written in plain old JavaScript on purpose: an old browser cannot read the newer code in the main page, so this
   small file has to work where the page does not. It checks for features the app uses, not for version numbers,
   except Firefox, where the missing feature (script-src-attr, Firefox 105) cannot be tested from a page.
   The main page also uses regular expressions with a look-behind, which Safari reads only from 16.4, so that is tested too.
   Nothing is sent anywhere. The student's saved work is not touched. */
(function () {
  try {
    var d = document;
    var old = [];
    var onForm = /form\.html$/.test(location.pathname || '');
    if (!(window.Promise && window.fetch)) old.push('promise');
    // The participant form never opens a dialog, so it does not need showModal; it needs DecompressionStream instead.
    if (!onForm && !(window.HTMLDialogElement && HTMLDialogElement.prototype && HTMLDialogElement.prototype.showModal)) old.push('dialog');
    if (onForm && !window.DecompressionStream) old.push('decompress');
    if (!String.prototype.replaceAll) old.push('replaceAll');
    if (!Object.fromEntries) old.push('fromEntries');
    if (!Array.prototype.flat) old.push('flat');
    // crypto.subtle is missing on a plain http address that is not localhost; that is a wrong address, not an old browser.
    if (!(window.crypto && window.crypto.subtle) && window.isSecureContext !== false) old.push('crypto');
    if (!onForm) { try { new RegExp('(?<=a)b'); } catch (e) { old.push('lookbehind'); } }
    var ff = /Firefox\/(\d+)/.exec(navigator.userAgent || '');
    var ffOnly = false;
    if (ff && parseInt(ff[1], 10) < 105) { old.push('firefox'); ffOnly = (old.length === 1); }
    window.__appuOldBrowser = old;
    if (!old.length) return;
    var KEY = 'appu_oldbrowser_until';
    try { var until = parseInt(localStorage.getItem(KEY) || '0', 10); if (until && until > new Date().getTime()) return; } catch (e) {}
    try { if (sessionStorage.getItem('appu_oldbrowser_ok') === '1') return; } catch (e) {}
    function show() {
      if (d.getElementById('appuOldBrowser') || !(d.body)) return;
      var b = d.createElement('div');
      b.id = 'appuOldBrowser';
      b.setAttribute('role', 'alert');
      var s = b.style;
      s.position = 'relative'; s.zIndex = '2147483647'; s.background = '#fff7e6'; s.color = '#3b2a06';
      s.borderBottom = '2px solid #8a5a00'; s.padding = '12px 16px'; s.font = '15px/1.5 system-ui, sans-serif';
      var en = d.createElement('p'); en.style.margin = '0 0 8px';
      en.setAttribute('lang', 'en');
      en.appendChild(d.createTextNode(ffOnly
        ? 'This version of Firefox is old. Some buttons in Appuscholar may stop working. Please update Firefox, or open the app in Chrome or Edge. Your saved work stays on this device.'
        : 'Your browser is out of date. Some buttons and pop-up boxes in Appuscholar will not work in it. Please update it, or open the app in the latest Chrome, Edge or Safari, or on another phone or computer. Your saved work stays on this device.'));
      var hi = d.createElement('p'); hi.style.margin = '0 0 10px'; hi.style.lineHeight = '1.7';
      hi.setAttribute('lang', 'hi');
      hi.appendChild(d.createTextNode(ffOnly
        ? 'यह Firefox पुराना है। Appuscholar के कुछ बटन काम करना बंद कर सकते हैं। कृपया Firefox को update करें, या app को Chrome या Edge में खोलें। आपका सहेजा हुआ काम इसी device पर रहता है।'
        : 'आपका browser पुराना है। Appuscholar के कुछ बटन और पॉप-अप बॉक्स इसमें काम नहीं करेंगे। कृपया इसे update करें, या app को Chrome, Edge या Safari के नए version में, या किसी और phone या computer पर खोलें। आपका सहेजा हुआ काम इसी device पर रहता है।'));
      var btn = d.createElement('button');
      btn.type = 'button';
      btn.appendChild(d.createTextNode('Continue anyway / फिर भी आगे बढ़ें'));
      var bs = btn.style;
      bs.font = 'inherit'; bs.padding = '10px 14px'; bs.minHeight = '44px'; bs.border = '1px solid #8a5a00'; bs.borderRadius = '6px'; bs.background = '#fff'; bs.color = '#3b2a06'; bs.cursor = 'pointer';
      btn.addEventListener('click', function () {
        try { localStorage.setItem(KEY, String(new Date().getTime() + 7 * 86400000)); } catch (e) {}
        try { sessionStorage.setItem('appu_oldbrowser_ok', '1'); } catch (e) {}
        if (b.parentNode) b.parentNode.removeChild(b);
      });
      b.appendChild(en); b.appendChild(hi); b.appendChild(btn);
      d.body.insertBefore(b, d.body.firstChild);
    }
    // Show it as soon as the page has a body, not after the slow outside scripts have loaded.
    if (d.body) { show(); }
    else {
      var fired = false;
      var go = function () { if (d.body && !fired) { fired = true; show(); if (mo) mo.disconnect(); } };
      var mo = null;
      if (window.MutationObserver) { mo = new MutationObserver(go); mo.observe(d.documentElement, { childList: true }); }
      d.addEventListener('DOMContentLoaded', go);
    }
  } catch (e) {}
})();
