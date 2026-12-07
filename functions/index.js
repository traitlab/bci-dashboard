// Crown map access emails, sent with Resend. The admin address, sender and key are Firebase secrets, never in the repo:
//   firebase functions:secrets:set RESEND_API_KEY / ACCESS_ADMIN / ACCESS_FROM
const {onDocumentCreated} = require('firebase-functions/v2/firestore');
const {defineSecret} = require('firebase-functions/params');

const KEY = defineSecret('RESEND_API_KEY'), ADMIN = defineSecret('ACCESS_ADMIN'), FROM = defineSecret('ACCESS_FROM');
const PAGE = 'https://bci.kanopia.org/crown-map.html';
const opts = {region: 'northamerica-northeast1', secrets: [KEY, ADMIN, FROM]};

const send = async (to, subject, text) => {
  const r = await fetch('https://api.resend.com/emails', {method: 'POST',
    headers: {Authorization: `Bearer ${KEY.value()}`, 'Content-Type': 'application/json'},
    body: JSON.stringify({from: FROM.value(), to, subject, text})});
  if (!r.ok) throw new Error(`Resend ${r.status}: ${await r.text()}`);
};

// a reader asked for access: tell the admin, who approves on the page's review list
exports.accessRequested = onDocumentCreated({...opts, document: 'requests/{email}'}, e =>
  send(ADMIN.value(), `Crown map access request: ${e.params.email}`,
    `${e.params.email} asked for access to the crown map.\n\nReview pending requests: ${PAGE}?review\n`));

// the admin approved a request: tell the reader they are in
exports.accessGranted = onDocumentCreated({...opts, document: 'members/{email}'}, e =>
  e.data?.get('source') === 'request' ? send(e.params.email, 'You can open the crown map',
    `Your access to the BCI crown map is approved. Open it here and sign in with ${e.params.email}:\n\n${PAGE}\n`) : null);

