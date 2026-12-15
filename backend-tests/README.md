# Firestore rules

`firestore.rules` is the copy of the rules that guard Appuscholar's accounts, invites and problem reports.
The live rules are published by hand from the Firebase console. This copy is not published by anything.

- The `users`, `invites` and `admins` blocks are the ones published on 25 Oct 2026 (compared line by line on 2 Nov).
- The `reports` block was rebuilt in Version 154 from the five fields `backend.js` sends. The console version
  (published 30 Nov) was not available when it was written. Open the console, compare the two, and keep the
  stricter of any pair of lines that differ.
- Any change: edit this file, let the rules tests pass on GitHub, then publish the same text in the console.

Tests run on every pull request that touches this folder (`.github/workflows/rules.yml`).
