# Review guide for Appuscholar

Used by the independent reviewer (a separate agent that did not write the change) before every release. Appuscholar is a single-file web app (index.html, auth.html, backend.js, form.html, sw.js) for Indian psychology and medical students, in English and Hindi. Review every pull request against these points, in this order of importance.

## 1. Student and participant data stay on the device
- Study work (documents, papers, questionnaires, answers, data files) lives in the browser (localStorage, IndexedDB). Flag any new network call that sends it anywhere: Firebase, an AI provider, an analytics service, a URL parameter.
- Firestore holds only accounts, invites, redemptions and problem reports. Flag any new Firestore collection or field, and any change to what a problem report sends.
- Participant answers and the code-to-name key must never reach an AI call.

## 2. Security
- Escape every value that comes from storage, a file, a backup, a pasted scale or the network before it goes into innerHTML. Brought scales pass through myScaleClean; keep it that way.
- No secrets in the repository. AI keys belong to each student and stay in their browser.
- Links opened from data must be http or https only.
- Stored or restored document HTML (saved documents, backups, imports) is shown, counted or restored only after safeStoredHTML / the inert-parser cleaner. A new path that reads document HTML from storage goes through it too.
- Every pdf.js getDocument call passes isEvalSupported:false. Flag a new call without it.
- Every CSV a student or researcher downloads goes through csvNoFormula (or the page's own guard in kit.html), so a cell starting with = + - @ cannot run as a spreadsheet formula.
- Every CDN script carries a pinned version and an integrity hash; a new library or a changed version comes with its hash and passes the real-libraries check.
- Every page keeps its content security policy. A new outside service is added to connect-src on purpose, and the change says why.
- GitHub workflows: actions pinned to a full commit hash, checkout with persist-credentials: false, and no ${{ }} values placed straight inside run: scripts (pass them through env). zizmor checks this on every pull request.

## 3. The student writes
- No feature may write sentences for the student to paste into their thesis, rewrite another author's words as the student's own, or change wording to get past a similarity checker.
- AI help gives feedback, questions, word- or term-level help, or checks; never finished paragraphs.
- No-AI mode must keep working: every new feature has a path without an AI key, or says plainly that it needs one.

## 4. Statistics and numbers
- Any change to a statistical function needs a check against a reference value (tests/stats_check.py). Flag p printed as .000, rounding that changes a conclusion, and wrong degrees of freedom.

## 5. Both languages
- Every new visible string has an English and a Hindi version. Hindi is written from the meaning, not translated word for word. In Hindi, a hypothesis is "सही" or "सही नहीं", never "सच".

## 6. Version and tests
- One release a day: APP_VERSION, APP_BUILD and the VER in sw.js move together, one step up.
- New global function names must not clash with existing ones (the file is one big script).
- New behaviour comes with a test in tests/.

## Not worth flagging
Style preferences in the existing code, long lines, and the single-file layout itself.
