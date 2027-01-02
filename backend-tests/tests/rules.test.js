import {initializeTestEnvironment, assertSucceeds, assertFails} from '@firebase/rules-unit-testing';
import {doc, setDoc, getDoc, getDocs, collection, query, where, updateDoc, deleteDoc, writeBatch, Timestamp, serverTimestamp, increment} from 'firebase/firestore';
import fs from 'node:fs';
import {before, after, beforeEach, test} from 'node:test';
import assert from 'node:assert/strict';

const PROJECT_ID='appuscholar-rules-tests';
let env;
const future = days => Timestamp.fromMillis(Date.now()+days*86400000);
const inviteData = (overrides={}) => ({label:'MA Psych 2026 trial',createdBy:'admin1',createdAt:serverTimestamp(),redeemBy:future(10),accessDays:180,maxUses:3,usedCount:0,active:true,...overrides});
const userData = (uid,code='ABCDEFGHJK',overrides={}) => ({displayName:'Test Student',email:`${uid}@example.test`,institution:'',course:'',plan:'free',status:'active',inviteCode:code,accessExpiresAt:future(100),consent:{version:'2026-10-v1',acceptedAt:serverTimestamp(),ageConfirmed18:true},createdAt:serverTimestamp(),schemaVersion:1,...overrides});
const context = (uid, claims={}) => env.authenticatedContext(uid,{email:`${uid}@example.test`,email_verified:true,...claims});
async function seedInvite(code='ABCDEFGHJK',data={}) { await env.withSecurityRulesDisabled(async c=>setDoc(doc(c.firestore(),`invites/${code}`),inviteData(data))); }
async function seedAdmin(uid='admin1') { await env.withSecurityRulesDisabled(async c=>setDoc(doc(c.firestore(),`admins/${uid}`),{createdAt:Timestamp.now()})); }
async function seedUser(uid='student1',code='ABCDEFGHJK',overrides={}) { await env.withSecurityRulesDisabled(async c=>setDoc(doc(c.firestore(),`users/${uid}`),userData(uid,code,overrides))); }
async function seedRedemption(uid='student1',code='ABCDEFGHJK') { await env.withSecurityRulesDisabled(async c=>setDoc(doc(c.firestore(),`invites/${code}/redemptions/${uid}`),{uid,redeemedAt:Timestamp.now()})); }
async function redeem(uid='student1',code='ABCDEFGHJK',overrides={}) {
  const db=context(uid).firestore(); const b=writeBatch(db);
  b.set(doc(db,`users/${uid}`),userData(uid,code,overrides));
  b.set(doc(db,`invites/${code}/redemptions/${uid}`),{uid,redeemedAt:serverTimestamp()});
  b.update(doc(db,`invites/${code}`),{usedCount:increment(1)});
  return b.commit();
}
async function tombstoneBatch(uid='student1',code='ABCDEFGHJK',overrides={}) {
  const db=context(uid).firestore(); const b=writeBatch(db);
  b.delete(doc(db,`invites/${code}/redemptions/${uid}`));
  b.set(doc(db,`users/${uid}`),{status:'deleting',deletionRequestedAt:serverTimestamp(),schemaVersion:1,...overrides});
  return b.commit();
}
before(async()=>{env=await initializeTestEnvironment({projectId:PROJECT_ID,firestore:{rules:fs.readFileSync(new URL('../firestore.rules',import.meta.url),'utf8')}});});
after(async()=>{await env.cleanup();});
beforeEach(async()=>{await env.clearFirestore();});

test('1. Valid batch redemption succeeds',async()=>{await seedInvite();await assertSucceeds(redeem());});
test('2. Creating a users doc outside the batch fails',async()=>{await seedInvite();await assertFails(setDoc(doc(context('student1').firestore(),'users/student1'),userData('student1')));});
test('3. Redemption with an unverified email fails',async()=>{await seedInvite();const db=env.authenticatedContext('student1',{email:'student1@example.test',email_verified:false}).firestore();const b=writeBatch(db);b.set(doc(db,'users/student1'),userData('student1'));b.set(doc(db,'invites/ABCDEFGHJK/redemptions/student1'),{uid:'student1',redeemedAt:serverTimestamp()});b.update(doc(db,'invites/ABCDEFGHJK'),{usedCount:increment(1)});await assertFails(b.commit());});
test('4. Expired code fails',async()=>{await seedInvite('ABCDEFGHJK',{redeemBy:Timestamp.fromMillis(Date.now()-1000)});await assertFails(redeem());});
test('5. Inactive code fails',async()=>{await seedInvite('ABCDEFGHJK',{active:false});await assertFails(redeem());});
test('6. Code already at maxUses fails',async()=>{await seedInvite('ABCDEFGHJK',{usedCount:3,maxUses:3});await assertFails(redeem());});
test('7. usedCount + 2 fails',async()=>{await seedInvite();const db=context('student1').firestore();const b=writeBatch(db);b.set(doc(db,'users/student1'),userData('student1'));b.set(doc(db,'invites/ABCDEFGHJK/redemptions/student1'),{uid:'student1',redeemedAt:serverTimestamp()});b.update(doc(db,'invites/ABCDEFGHJK'),{usedCount:2});await assertFails(b.commit());});
test('8. accessExpiresAt beyond accessDays fails',async()=>{await seedInvite('ABCDEFGHJK',{accessDays:1});await assertFails(redeem('student1','ABCDEFGHJK',{accessExpiresAt:future(3)}));});
test('9. Extra field on users doc fails',async()=>{await seedInvite();await assertFails(redeem('student1','ABCDEFGHJK',{extra:'not allowed'}));});
test('10a. Owner changing plan fails',async()=>{await seedUser();await assertFails(updateDoc(doc(context('student1').firestore(),'users/student1'),{plan:'paid'}));});
test('10b. Owner changing status fails',async()=>{await seedUser();await assertFails(updateDoc(doc(context('student1').firestore(),'users/student1'),{status:'suspended'}));});
test('10c. Owner changing accessExpiresAt fails',async()=>{await seedUser();await assertFails(updateDoc(doc(context('student1').firestore(),'users/student1'),{accessExpiresAt:future(200)}));});
test('11. Owner updating displayName succeeds',async()=>{await seedUser();await assertSucceeds(updateDoc(doc(context('student1').firestore(),'users/student1'),{displayName:'New Name'}));});
test('12. Another user reading my users doc fails',async()=>{await seedUser();await assertFails(getDoc(doc(context('student2').firestore(),'users/student1')));});
test('13a. Student who has already joined reading an invite fails',async()=>{await seedInvite();await seedUser();await assertFails(getDoc(doc(context('student1').firestore(),'invites/ABCDEFGHJK')));});
test('13c. Verified new user reading one invite by its code succeeds',async()=>{await seedInvite();await assertSucceeds(getDoc(doc(context('newuser').firestore(),'invites/ABCDEFGHJK')));});
test('13d. Unverified user reading an invite fails',async()=>{await seedInvite();await assertFails(getDoc(doc(context('newuser',{email_verified:false}).firestore(),'invites/ABCDEFGHJK')));});
test('13b. Student listing invites fails',async()=>{await seedInvite();await assertFails(getDocs(collection(context('student1').firestore(),'invites')));});
test('14a. Admin creating an invite succeeds',async()=>{await seedAdmin();const db=context('admin1').firestore();await assertSucceeds(setDoc(doc(db,'invites/BCDEFGHJK2'),inviteData({createdBy:'admin1'})));});
test('14b. Student creating an invite fails',async()=>{const db=context('student1').firestore();await assertFails(setDoc(doc(db,'invites/BCDEFGHJK2'),inviteData({createdBy:'student1'})));});
test('15. Any client writing to admins fails',async()=>{await assertFails(setDoc(doc(context('student1').firestore(),'admins/student1'),{role:'admin'}));});
test('16. ageConfirmed18 false fails',async()=>{await seedInvite();await assertFails(redeem('student1','ABCDEFGHJK',{consent:{version:'2026-10-v1',acceptedAt:serverTimestamp(),ageConfirmed18:false}}));});
test('17. Owner deleting own users doc outside the tombstone path fails',async()=>{await seedUser();await assertFails(deleteDoc(doc(context('student1').firestore(),'users/student1')));});
test('18. Same user redeeming a second time fails',async()=>{await seedInvite();await assertSucceeds(redeem());await assertFails(redeem());});
test('19a. Owner deleting own redemption doc succeeds',async()=>{await seedInvite();await seedRedemption();await assertSucceeds(deleteDoc(doc(context('student1').firestore(),'invites/ABCDEFGHJK/redemptions/student1')));});
test('19b. Another user deleting redemption fails',async()=>{await seedInvite();await seedRedemption();await assertFails(deleteDoc(doc(context('student2').firestore(),'invites/ABCDEFGHJK/redemptions/student1')));});
test('20. Any client lowering usedCount fails',async()=>{await seedInvite('ABCDEFGHJK',{usedCount:1});await assertFails(updateDoc(doc(context('student1').firestore(),'invites/ABCDEFGHJK'),{usedCount:0}));});
test('21. Owner writing tombstone with redemption deletion in same batch succeeds',async()=>{await seedUser();await seedRedemption();await assertSucceeds(tombstoneBatch());});
test('22. Tombstone with extra field fails',async()=>{await seedUser();await seedRedemption();await assertFails(tombstoneBatch('student1','ABCDEFGHJK',{displayName:'retained'}));});
test('23. Tombstone without deleting redemption in same batch fails',async()=>{await seedUser();await seedRedemption();await assertFails(setDoc(doc(context('student1').firestore(),'users/student1'),{status:'deleting',deletionRequestedAt:serverTimestamp(),schemaVersion:1}));});
test('24. UID whose users doc is a tombstone cannot redeem again',async()=>{await seedInvite();await env.withSecurityRulesDisabled(async c=>setDoc(doc(c.firestore(),'users/student1'),{status:'deleting',deletionRequestedAt:Timestamp.now(),schemaVersion:1}));await assertFails(redeem());});
test('25a. Owner updating tombstone fails',async()=>{await env.withSecurityRulesDisabled(async c=>setDoc(doc(c.firestore(),'users/student1'),{status:'deleting',deletionRequestedAt:Timestamp.now(),schemaVersion:1}));await assertFails(updateDoc(doc(context('student1').firestore(),'users/student1'),{status:'active'}));});
test('25b. Owner deleting tombstone fails',async()=>{await env.withSecurityRulesDisabled(async c=>setDoc(doc(c.firestore(),'users/student1'),{status:'deleting',deletionRequestedAt:Timestamp.now(),schemaVersion:1}));await assertFails(deleteDoc(doc(context('student1').firestore(),'users/student1')));});
test('25c. Admin deleting tombstone succeeds',async()=>{await seedAdmin();await env.withSecurityRulesDisabled(async c=>setDoc(doc(c.firestore(),'users/student1'),{status:'deleting',deletionRequestedAt:Timestamp.now(),schemaVersion:1}));await assertSucceeds(deleteDoc(doc(context('admin1').firestore(),'users/student1')));});
test('26. Fresh-session redemption with profileDetails creates the same user shape',async()=>{await seedInvite();const details={displayName:'Fresh Session Student',institution:'',course:'',consentVersion:'2026-10-v1',ageConfirmed18:true};const db=context('freshuid').firestore();const b=writeBatch(db);b.set(doc(db,'users/freshuid'),{displayName:details.displayName,email:'freshuid@example.test',institution:details.institution,course:details.course,plan:'free',status:'active',inviteCode:'ABCDEFGHJK',accessExpiresAt:future(100),consent:{version:details.consentVersion,acceptedAt:serverTimestamp(),ageConfirmed18:details.ageConfirmed18},createdAt:serverTimestamp(),schemaVersion:1});b.set(doc(db,'invites/ABCDEFGHJK/redemptions/freshuid'),{uid:'freshuid',redeemedAt:serverTimestamp()});b.update(doc(db,'invites/ABCDEFGHJK'),{usedCount:increment(1)});await assertSucceeds(b.commit());const s=await getDoc(doc(db,'users/freshuid'));assert.deepEqual(Object.keys(s.data()).sort(),['accessExpiresAt','consent','course','createdAt','displayName','email','institution','inviteCode','plan','schemaVersion','status'].sort());});

const past = days => Timestamp.fromMillis(Date.now()-days*86400000);
const erase = (uid='student1') => setDoc(doc(context('admin1').firestore(),`users/${uid}`),{status:'deleting',deletionRequestedAt:serverTimestamp(),schemaVersion:1});
test('27a. Admin erasing an account expired more than 90 days ago succeeds',async()=>{await seedAdmin();await seedUser('student1','ABCDEFGHJK',{accessExpiresAt:past(91)});await assertSucceeds(erase());});
test('27b. Admin erasing an account expired only 89 days ago fails',async()=>{await seedAdmin();await seedUser('student1','ABCDEFGHJK',{accessExpiresAt:past(89)});await assertFails(erase());});
test('27c. Admin erasing an active account fails',async()=>{await seedAdmin();await seedUser();await assertFails(erase());});
test('27d. Admin erasure that keeps a personal field fails',async()=>{await seedAdmin();await seedUser('student1','ABCDEFGHJK',{accessExpiresAt:past(120)});await assertFails(setDoc(doc(context('admin1').firestore(),'users/student1'),{status:'deleting',deletionRequestedAt:serverTimestamp(),schemaVersion:1,email:'student1@example.test'}));});
test('27e. A student erasing another expired account fails',async()=>{await seedUser('student2','ABCDEFGHJK',{accessExpiresAt:past(120)});await assertFails(setDoc(doc(context('student1').firestore(),'users/student2'),{status:'deleting',deletionRequestedAt:serverTimestamp(),schemaVersion:1}));});
test('27f. Erased account cannot redeem again',async()=>{await seedAdmin();await seedInvite();await seedUser('student1','ABCDEFGHJK',{accessExpiresAt:past(120)});await assertSucceeds(erase());await assertFails(redeem());});
test('28a. Admin listing all users succeeds',async()=>{await seedAdmin();await seedUser();await seedUser('student2');await assertSucceeds(getDocs(collection(context('admin1').firestore(),'users')));});
test('28b. Student listing all users fails',async()=>{await seedUser();await seedUser('student2');await assertFails(getDocs(collection(context('student1').firestore(),'users')));});
test('28c. Admin suspending a student succeeds',async()=>{await seedAdmin();await seedUser();await assertSucceeds(updateDoc(doc(context('admin1').firestore(),'users/student1'),{status:'suspended'}));});
test('28d. Admin adding 30 days of access succeeds',async()=>{await seedAdmin();await seedUser();await assertSucceeds(updateDoc(doc(context('admin1').firestore(),'users/student1'),{accessExpiresAt:Timestamp.fromMillis(Date.now()+60*86400000)}));});
test('28e. Admin changing a student name fails',async()=>{await seedAdmin();await seedUser();await assertFails(updateDoc(doc(context('admin1').firestore(),'users/student1'),{displayName:'Changed'}));});

const reportData = (uid,overrides={}) => ({uid,text:'The page froze when I pressed Save.',facts:'Version 154, phone',appVersion:'154',at:serverTimestamp(),...overrides});
test('29a. Active verified student sending a report succeeds',async()=>{await seedUser();await assertSucceeds(setDoc(doc(context('student1').firestore(),'reports/r1'),reportData('student1')));});
test('29b. A signed-in user with no users doc sending a report fails',async()=>{await assertFails(setDoc(doc(context('newuser').firestore(),'reports/r1'),reportData('newuser')));});
test('29c. Unverified email sending a report fails',async()=>{await seedUser();await assertFails(setDoc(doc(context('student1',{email_verified:false}).firestore(),'reports/r1'),reportData('student1')));});
test('29d. Suspended student sending a report fails',async()=>{await seedUser('student1','ABCDEFGHJK',{status:'suspended'});await assertFails(setDoc(doc(context('student1').firestore(),'reports/r1'),reportData('student1')));});
test('29d2. Student whose access has expired sending a report fails',async()=>{await seedUser('student1','ABCDEFGHJK',{accessExpiresAt:new Date(Date.now()-86400000)});await assertFails(setDoc(doc(context('student1').firestore(),'reports/r1'),reportData('student1')));});
test('29e. Report with an extra field fails',async()=>{await seedUser();await assertFails(setDoc(doc(context('student1').firestore(),'reports/r1'),reportData('student1',{extra:'x'})));});
test('29f. Report written under another uid fails',async()=>{await seedUser();await assertFails(setDoc(doc(context('student1').firestore(),'reports/r1'),reportData('student2')));});
test('29g. Report text over 4000 characters fails',async()=>{await seedUser();await assertFails(setDoc(doc(context('student1').firestore(),'reports/r1'),reportData('student1',{text:'x'.repeat(4001)})));});
test('29h. Report text under 5 characters fails',async()=>{await seedUser();await assertFails(setDoc(doc(context('student1').firestore(),'reports/r1'),reportData('student1',{text:'hi'})));});
test('29i. Student reading or listing reports fails',async()=>{await seedUser();await env.withSecurityRulesDisabled(async c=>setDoc(doc(c.firestore(),'reports/r1'),{uid:'student1',text:'hello there',facts:'',appVersion:'154',at:Timestamp.now()}));await assertFails(getDoc(doc(context('student1').firestore(),'reports/r1')));await assertFails(getDocs(collection(context('student1').firestore(),'reports')));});
test('29j. Admin listing and deleting reports succeeds',async()=>{await seedAdmin();await env.withSecurityRulesDisabled(async c=>setDoc(doc(c.firestore(),'reports/r1'),{uid:'student1',text:'hello there',facts:'',appVersion:'154',at:Timestamp.now()}));const db=context('admin1').firestore();await assertSucceeds(getDocs(collection(db,'reports')));await assertSucceeds(deleteDoc(doc(db,'reports/r1')));});
test('29k. Nobody can change a report after it is sent',async()=>{await seedUser();await seedAdmin();await env.withSecurityRulesDisabled(async c=>setDoc(doc(c.firestore(),'reports/r1'),{uid:'student1',text:'hello there',facts:'',appVersion:'154',at:Timestamp.now()}));await assertFails(updateDoc(doc(context('student1').firestore(),'reports/r1'),{text:'changed text'}));await assertFails(updateDoc(doc(context('admin1').firestore(),'reports/r1'),{text:'changed text'}));});
test('29l. Student deleting a report fails',async()=>{await seedUser();await env.withSecurityRulesDisabled(async c=>setDoc(doc(c.firestore(),'reports/r1'),{uid:'student1',text:'hello there',facts:'',appVersion:'154',at:Timestamp.now()}));await assertFails(deleteDoc(doc(context('student1').firestore(),'reports/r1')));});

// ---- Version 222: sharing one project with a supervisor ----
const SUP_EMAIL='sup1@example.test';
const shareData=(o={})=>({ownerUid:'student1',supervisorEmail:SUP_EMAIL,title:'Chapter 2 draft',text:'Plain text of the draft.',createdAt:serverTimestamp(),expiresAt:future(30),schemaVersion:1,...o});
async function seedShare(id='share1',o={}){await env.withSecurityRulesDisabled(async c=>setDoc(doc(c.firestore(),`shares/${id}`),shareData({createdAt:Timestamp.now(),...o})));}
async function seedComment(sid='share1',cid='c1',o={}){await env.withSecurityRulesDisabled(async c=>setDoc(doc(c.firestore(),`shares/${sid}/comments/${cid}`),{uid:'sup1',text:'Please check the aims.',createdAt:Timestamp.now(),schemaVersion:1,...o}));}
const commentData=(uid,o={})=>({uid,text:'A comment.',createdAt:serverTimestamp(),schemaVersion:1,...o});
const sdb=(uid,claims)=>context(uid,claims).firestore();

test('S1. Active verified student creating a share succeeds',async()=>{await seedUser();await assertSucceeds(setDoc(doc(sdb('student1'),'shares/share1'),shareData()));});
test('S2. Student with no profile cannot create a share',async()=>{await assertFails(setDoc(doc(sdb('student1'),'shares/share1'),shareData()));});
test('S3. Student whose access has ended cannot create a share',async()=>{await seedUser('student1','ABCDEFGHJK',{accessExpiresAt:past(1)});await assertFails(setDoc(doc(sdb('student1'),'shares/share1'),shareData()));});
test('S4. Unverified email cannot create a share',async()=>{await seedUser();await assertFails(setDoc(doc(sdb('student1',{email_verified:false}),'shares/share1'),shareData()));});
test('S5. ownerUid must be the caller',async()=>{await seedUser();await assertFails(setDoc(doc(sdb('student1'),'shares/share1'),shareData({ownerUid:'student2'})));});
test('S6. Extra field on a share fails',async()=>{await seedUser();await assertFails(setDoc(doc(sdb('student1'),'shares/share1'),shareData({extra:'no'})));});
test('S7. Expiry beyond 90 days fails',async()=>{await seedUser();await assertFails(setDoc(doc(sdb('student1'),'shares/share1'),shareData({expiresAt:future(91)})));});
test('S8. Expiry in the past fails',async()=>{await seedUser();await assertFails(setDoc(doc(sdb('student1'),'shares/share1'),shareData({expiresAt:past(1)})));});
test('S9. Text over 100000 characters fails',async()=>{await seedUser();await assertFails(setDoc(doc(sdb('student1'),'shares/share1'),shareData({text:'x'.repeat(100001)})));});
test('S10. Empty text or empty title fails',async()=>{await seedUser();await assertFails(setDoc(doc(sdb('student1'),'shares/share1'),shareData({text:''})));await assertFails(setDoc(doc(sdb('student1'),'shares/share2'),shareData({title:''})));});
test('S11. Supervisor email that is not an email, or has capitals, fails',async()=>{await seedUser();await assertFails(setDoc(doc(sdb('student1'),'shares/share1'),shareData({supervisorEmail:'not-an-email'})));await assertFails(setDoc(doc(sdb('student1'),'shares/share2'),shareData({supervisorEmail:'Sup1@Example.test'})));});
test('S12. Owner reads own share; owner lists own shares',async()=>{await seedUser();await seedShare();await assertSucceeds(getDoc(doc(sdb('student1'),'shares/share1')));await assertSucceeds(getDocs(query(collection(sdb('student1'),'shares'),where('ownerUid','==','student1'))));});
test('S13. Supervisor with a verified email and an active profile reads the share',async()=>{await seedUser('sup1');await seedShare();await assertSucceeds(getDoc(doc(sdb('sup1'),'shares/share1')));});
test('S14. Supervisor with an unverified email cannot read',async()=>{await seedUser('sup1');await seedShare();await assertFails(getDoc(doc(sdb('sup1',{email_verified:false}),'shares/share1')));});
test('S15. Supervisor with no profile cannot read',async()=>{await seedShare();await assertFails(getDoc(doc(sdb('sup1'),'shares/share1')));});
test('S16. Supervisor whose access has ended cannot read',async()=>{await seedUser('sup1','ABCDEFGHJK',{accessExpiresAt:past(1)});await seedShare();await assertFails(getDoc(doc(sdb('sup1'),'shares/share1')));});
test('S17. Another signed-in user and an admin cannot read',async()=>{await seedUser('other1');await seedAdmin();await seedShare();await assertFails(getDoc(doc(sdb('other1'),'shares/share1')));await assertFails(getDoc(doc(sdb('admin1'),'shares/share1')));});
test('S18. After expiry the supervisor cannot read and the owner still can',async()=>{await seedUser();await seedUser('sup1');await seedShare('share1',{expiresAt:past(1)});await assertFails(getDoc(doc(sdb('sup1'),'shares/share1')));await assertSucceeds(getDoc(doc(sdb('student1'),'shares/share1')));});
test('S19. Nobody but the owner can list shares',async()=>{await seedUser('sup1');await seedShare();await assertFails(getDocs(collection(sdb('sup1'),'shares')));await assertFails(getDocs(query(collection(sdb('sup1'),'shares'),where('supervisorEmail','==',SUP_EMAIL))));});
test('S20. Owner edits text and expiry; cannot change owner or supervisor',async()=>{await seedUser();await seedShare();await assertSucceeds(updateDoc(doc(sdb('student1'),'shares/share1'),{text:'Edited.',expiresAt:future(10)}));await assertFails(updateDoc(doc(sdb('student1'),'shares/share1'),{ownerUid:'student2'}));await assertFails(updateDoc(doc(sdb('student1'),'shares/share1'),{supervisorEmail:'new@example.test'}));});
test('S21. Supervisor cannot edit or delete the share',async()=>{await seedUser('sup1');await seedShare();await assertFails(updateDoc(doc(sdb('sup1'),'shares/share1'),{text:'changed'}));await assertFails(deleteDoc(doc(sdb('sup1'),'shares/share1')));});
test('S22. Supervisor and owner can comment; a stranger cannot',async()=>{await seedUser();await seedUser('sup1');await seedUser('other1');await seedShare();await assertSucceeds(setDoc(doc(sdb('sup1'),'shares/share1/comments/c1'),commentData('sup1')));await assertSucceeds(setDoc(doc(sdb('student1'),'shares/share1/comments/c2'),commentData('student1')));await assertFails(setDoc(doc(sdb('other1'),'shares/share1/comments/c3'),commentData('other1')));});
test('S23. Comment rules: own uid, 1 to 4000 characters, no extras, not after expiry',async()=>{await seedUser('sup1');await seedShare();await assertFails(setDoc(doc(sdb('sup1'),'shares/share1/comments/c1'),commentData('student1')));await assertFails(setDoc(doc(sdb('sup1'),'shares/share1/comments/c2'),commentData('sup1',{text:''})));await assertFails(setDoc(doc(sdb('sup1'),'shares/share1/comments/c3'),commentData('sup1',{text:'x'.repeat(4001)})));await assertFails(setDoc(doc(sdb('sup1'),'shares/share1/comments/c4'),commentData('sup1',{extra:1})));await seedShare('share2',{expiresAt:past(1)});await assertFails(setDoc(doc(sdb('sup1'),'shares/share2/comments/c5'),commentData('sup1')));});
test('S24. Comments are read by the owner and the supervisor only',async()=>{await seedUser();await seedUser('sup1');await seedUser('other1');await seedShare();await seedComment();await assertSucceeds(getDoc(doc(sdb('student1'),'shares/share1/comments/c1')));await assertSucceeds(getDoc(doc(sdb('sup1'),'shares/share1/comments/c1')));await assertSucceeds(getDocs(collection(sdb('student1'),'shares/share1/comments')));await assertFails(getDoc(doc(sdb('other1'),'shares/share1/comments/c1')));await assertFails(getDocs(collection(sdb('other1'),'shares/share1/comments')));});
test('S25. Comments cannot be edited; the supervisor cannot delete them',async()=>{await seedUser();await seedUser('sup1');await seedShare();await seedComment();await assertFails(updateDoc(doc(sdb('sup1'),'shares/share1/comments/c1'),{text:'changed'}));await assertFails(updateDoc(doc(sdb('student1'),'shares/share1/comments/c1'),{text:'changed'}));await assertFails(deleteDoc(doc(sdb('sup1'),'shares/share1/comments/c1')));});
test('S26. Owner deletes the comments and the share in one batch',async()=>{await seedUser();await seedShare();await seedComment();const db=sdb('student1');const b=writeBatch(db);b.delete(doc(db,'shares/share1/comments/c1'));b.delete(doc(db,'shares/share1'));await assertSucceeds(b.commit());await env.withSecurityRulesDisabled(async c=>{assert.equal((await getDoc(doc(c.firestore(),'shares/share1'))).exists(),false);assert.equal((await getDoc(doc(c.firestore(),'shares/share1/comments/c1'))).exists(),false);});});
test('S27. Comments on a share that does not exist fail',async()=>{await seedUser('sup1');await assertFails(setDoc(doc(sdb('sup1'),'shares/nope/comments/c1'),commentData('sup1')));});
