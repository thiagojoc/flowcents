// Envio único de 24/12/2026: repete a mensagem de Natal só para a conta que não a viu.
import admin from 'firebase-admin';
admin.initializeApp({ credential: admin.credential.cert(JSON.parse(process.env.FIREBASE_SERVICE_ACCOUNT)) });
const users = (await admin.firestore().collection('users').get()).docs.filter(d => d.id.startsWith('IOnSj2'));
if(users.length !== 1){ console.log('Conta não encontrada.'); process.exit(1); }
const u = users[0].data(), tokens = Array.isArray(u.fcmTokens) ? u.fcmTokens : [], nome = String(u.apelido || '').trim().slice(0, 30);
if(!tokens.length){ console.log('Nenhum aparelho com aviso ligado.'); process.exit(1); }
const r = await admin.messaging().sendEachForMulticast({ tokens,
  data: { titulo: '🎄 Feliz Natal' + (nome ? ', ' + nome : '') + '!', corpo: 'O que mais vale na vida nunca vai aparecer num extrato. Que esta noite você tenha tudo isso por perto.', tag: 'natal_2026_2' },
  webpush: { headers: { Urgency: 'high', TTL: '86400' }, fcmOptions: { link: 'https://flowcents.com.br/app/' } }, android: { priority: 'high' } });
r.responses.forEach((x, i) => console.log(`aparelho ${i + 1}: ${x.success ? 'aceito' : 'recusado ' + ((x.error && x.error.code) || '')}`));
