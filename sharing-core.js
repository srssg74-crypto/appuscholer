/* Appuscholar sharing core (Version 222): the plain rules for sharing one project with a supervisor.
   No network, no storage, no page access: it only checks and shapes data, so it can be tested on its own and the
   server rules (backend-tests/firestore.rules) can be kept in step with it. Nothing here is used by a screen yet.
   The switch below stays false until the screens, the privacy notice and the lawyer's read are done. */
(function (root) {
  var SHARING_ENABLED = false;
  var LIMITS = { title: 120, text: 100000, comment: 4000, email: 254, maxDays: 85, defaultDays: 30 };
  var EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

  function normalizeEmail(e) { return String(e == null ? '' : e).trim().toLowerCase(); }
  function isEmail(e) { var n = normalizeEmail(e); return n.length <= LIMITS.email && EMAIL.test(n); }

  // A share is plain text only. The app keeps its own formatting on the device; the supervisor reads text.
  function buildShare(input, uid, nowMs) {
    var errs = [];
    var title = String(input && input.title != null ? input.title : '').trim();
    var text = String(input && input.text != null ? input.text : '');
    var sup = normalizeEmail(input && input.supervisorEmail);
    var days = input && input.days != null ? Number(input.days) : LIMITS.defaultDays;
    if (!uid) errs.push('not signed in');
    if (!title) errs.push('title missing');
    if (title.length > LIMITS.title) errs.push('title too long');
    if (!text.trim()) errs.push('text missing');
    if (text.length > LIMITS.text) errs.push('text too long');
    if (!isEmail(sup)) errs.push('supervisor email not valid');
    if (!(days >= 1 && days <= LIMITS.maxDays) || Math.floor(days) !== days) errs.push('days must be a whole number from 1 to ' + LIMITS.maxDays);
    if (errs.length) return { ok: false, errors: errs };
    return { ok: true, doc: { ownerUid: uid, supervisorEmail: sup, title: title, text: text, expiresAtMs: nowMs + days * 86400000, schemaVersion: 1 } };
  }

  function buildComment(input, uid) {
    var text = String(input && input.text != null ? input.text : '').trim();
    var errs = [];
    if (!uid) errs.push('not signed in');
    if (!text) errs.push('comment missing');
    if (text.length > LIMITS.comment) errs.push('comment too long');
    if (errs.length) return { ok: false, errors: errs };
    return { ok: true, doc: { uid: uid, text: text, schemaVersion: 1 } };
  }

  function isExpired(share, nowMs) { return !share || !(share.expiresAtMs > nowMs); }

  var api = { SHARING_ENABLED: SHARING_ENABLED, LIMITS: LIMITS, normalizeEmail: normalizeEmail, isEmail: isEmail, buildShare: buildShare, buildComment: buildComment, isExpired: isExpired };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  Object.freeze(LIMITS); Object.freeze(api);
  root.AppuSharing = api;
})(typeof window !== 'undefined' ? window : globalThis);
