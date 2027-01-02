/* Appuscholar: a calm notice for a browser too old to run the app properly (Version 221).
   Written in plain old JavaScript on purpose: an old browser cannot read the newer code in the main page, so this
   small file has to work where the page does not. It checks for features the app uses, not for version numbers,
   except Firefox, where the missing feature (script-src-attr, Firefox 105) cannot be tested from a page.
   Nothing is sent anywhere. The student's saved work is not touched. */
(function () {
  try {
    var old = [];
    var d = document;
    if (!(window.Promise && window.fetch)) old.push('promise');
    if (!(window.HTMLDialogElement && HTMLDialogElement.prototype && HTMLDialogElement.prototype.showModal)) old.push('dialog');
    if (!(String.prototype.replaceAll)) old.push('replaceAll');
    if (!(Object.fromEntries)) old.push('fromEntries');
    if (!(Array.prototype.flat)) old.push('flat');
    if (!(window.crypto && window.crypto.subtle)) old.push('crypto');
    var ff = /Firefox\/(\d+)/.exec(navigator.userAgent || '');
    if (ff && parseInt(ff[1], 10) < 105) old.push('firefox');
    window.__appuOldBrowser = old;
    if (!old.length) return;
    try { if (sessionStorage.getItem('appu_oldbrowser_ok') === '1') return; } catch (e) {}
    function show() {
      if (d.getElementById('appuOldBrowser')) return;
      var b = d.createElement('div');
      b.id = 'appuOldBrowser';
      b.setAttribute('role', 'alert');
      var s = b.style;
      s.position = 'relative'; s.zIndex = '2147483647'; s.background = '#fff7e6'; s.color = '#3b2a06';
      s.borderBottom = '2px solid #c9932e'; s.padding = '12px 16px'; s.font = '15px/1.5 system-ui, sans-serif';
      var en = d.createElement('p'); en.style.margin = '0 0 6px';
      en.appendChild(d.createTextNode('Your browser is out of date. Some buttons and windows in Appuscholar will not work in it. Please update Chrome, Edge, Firefox or Safari, or open the app on another phone or computer. Your saved work stays on this device.'));
      var hi = d.createElement('p'); hi.style.margin = '0 0 8px';
      hi.setAttribute('lang', 'hi');
      hi.appendChild(d.createTextNode('आपका browser पुराना है। Appuscholar के कुछ बटन और खिड़कियाँ इसमें नहीं चलेंगी। कृपया Chrome, Edge, Firefox या Safari का नया version लें, या app को किसी और phone या computer पर खोलें। आपका सहेजा हुआ काम इसी device पर रहता है।'));
      var btn = d.createElement('button');
      btn.type = 'button';
      btn.appendChild(d.createTextNode('Continue anyway / फिर भी आगे बढ़ें'));
      var bs = btn.style;
      bs.font = 'inherit'; bs.padding = '6px 12px'; bs.border = '1px solid #c9932e'; bs.borderRadius = '6px'; bs.background = '#fff'; bs.cursor = 'pointer';
      btn.addEventListener('click', function () {
        try { sessionStorage.setItem('appu_oldbrowser_ok', '1'); } catch (e) {}
        if (b.parentNode) b.parentNode.removeChild(b);
      });
      b.appendChild(en); b.appendChild(hi); b.appendChild(btn);
      (d.body || d.documentElement).insertBefore(b, (d.body || d.documentElement).firstChild);
    }
    if (d.body) show(); else d.addEventListener('DOMContentLoaded', show);
  } catch (e) {}
})();
