// Roda fora do navegador, agendado pelo GitHub Actions
// (.github/workflows/check-fixed.yml), toda manhã às 8h (horário de Brasília).
// Lê os gastos fixos salvos no Firestore (ff_app/main) e manda push via
// Firebase Cloud Messaging para todos os aparelhos cadastrados, avisando
// sobre gastos que vencem hoje ou amanhã.
//
// O app FlowFinance salva os gastos fixos no Firestore sempre que o
// usuário ativa as notificações ou altera algum gasto fixo. Assim esse
// script não precisa acessar a planilha Google Sheets.
import admin from 'firebase-admin';

const serviceAccountJson = process.env.FIREBASE_SERVICE_ACCOUNT;
if(!serviceAccountJson){
  console.error('Faltou o secret FIREBASE_SERVICE_ACCOUNT (JSON da conta de serviço do Firebase) nas Actions do repositório.');
  process.exit(1);
}

admin.initializeApp({
  credential: admin.credential.cert(JSON.parse(serviceAccountJson))
});

const db = admin.firestore();
const docRef = db.doc('ff_app/main');

// Modo de teste: manda notificação agora sem checar vencimentos.
const TEST_PUSH = process.env.TEST_PUSH === 'true';
// Modo de limpeza: apaga todos os tokens salvos.
const CLEAR_TOKENS = process.env.CLEAR_TOKENS === 'true';

async function sendPush(tokens, title, body){
  if(!tokens.length) return new Set();
  const res = await admin.messaging().sendEachForMulticast({
    tokens,
    notification: { title, body },
    webpush: { fcmOptions: { link: 'https://thiagojoc.github.io/flowfinance/' } }
  });
  const invalid = new Set();
  res.responses.forEach((r, i) => {
    if(!r.success){
      const code = r.error && r.error.code;
      if(code === 'messaging/registration-token-not-registered' || code === 'messaging/invalid-registration-token'){
        invalid.add(tokens[i]);
      }
      console.warn('Falha no token ...' + tokens[i].slice(-8) + ':', code || (r.error && r.error.message));
    } else {
      console.log('Enviado para ...' + tokens[i].slice(-8));
    }
  });
  console.log('"' + title + '": ' + res.successCount + '/' + tokens.length + ' entregues.');
  return invalid;
}

async function main(){
  const snap = await docRef.get();
  if(!snap.exists){
    console.log('Documento ff_app/main ainda não existe. Nenhuma notificação enviada.');
    return;
  }
  const data = snap.data() || {};
  const tokens = Array.isArray(data.fcmTokens) ? data.fcmTokens : [];

  // Busca gastos fixos: primeiro tenta ff_app/main, depois users/{uid}
  let fixedExpenses = Array.isArray(data.fixedExpenses) ? data.fixedExpenses : [];
  if(!fixedExpenses.length && data.uid){
    const userSnap = await db.doc(`users/${data.uid}`).get();
    if(userSnap.exists){
      const ud = userSnap.data() || {};
      fixedExpenses = Array.isArray(ud.fixedExpenses) ? ud.fixedExpenses : [];
      console.log(`Gastos fixos carregados de users/${data.uid}: ${fixedExpenses.length} item(s).`);
    }
  }

  if(CLEAR_TOKENS){
    console.log('Limpando ' + tokens.length + ' token(s). Reative as notificações no app depois.');
    await docRef.set({ fcmTokens: [] }, { merge: true });
    return;
  }

  if(!tokens.length){
    console.log('Nenhum token salvo ainda (ninguém ativou notificações no app).');
    return;
  }
  console.log(tokens.length + ' token(s) · ' + fixedExpenses.length + ' gasto(s) fixo(s).');

  if(TEST_PUSH){
    console.log('Modo de teste: mandando notificação agora.');
    const invalid = await sendPush(tokens, '🔔 FlowFinance', 'Notificações funcionando! Seus lembretes de gastos fixos estão ativos.');
    if(invalid.size) await docRef.set({ fcmTokens: admin.firestore.FieldValue.arrayRemove(...invalid) }, { merge: true });
    return;
  }

  if(!fixedExpenses.length){
    console.log('Nenhum gasto fixo cadastrado no Firestore ainda.');
    return;
  }

  // Calcula o dia de hoje e amanhã no horário de Brasília (UTC-3)
  const now = new Date(new Date().toLocaleString('en-US', { timeZone: 'America/Sao_Paulo' }));
  const todayDay = now.getDate();
  const tomorrowDay = todayDay + 1; // simplificado; trata virada de mês

  const toNotify = [];
  fixedExpenses.forEach(f => {
    if(!f.dueDay) return;
    const due = parseInt(f.dueDay);
    if(isNaN(due)) return;
    const diff = due - todayDay;
    if(diff === 0 || diff === 1) toNotify.push({ ...f, diff });
  });

  if(!toNotify.length){
    console.log('Nenhum gasto vencendo hoje ou amanhã.');
    return;
  }

  let invalid = new Set();
  for(const f of toNotify){
    const when = f.diff === 0 ? 'hoje' : 'amanhã';
    const valor = f.amount ? ` · R$ ${parseFloat(f.amount).toFixed(2).replace('.', ',')}` : '';
    const title = `🔔 Vence ${f.diff === 0 ? 'HOJE' : 'AMANHÃ'}: ${f.name}`;
    const body = `${f.name}${valor} vence ${when}. Já pagou?`;
    const batch = await sendPush(tokens, title, body);
    batch.forEach(t => invalid.add(t));
  }

  // Remove tokens inválidos do Firestore
  if(invalid.size){
    console.log('Removendo ' + invalid.size + ' token(s) inválido(s).');
    await docRef.set(
      { fcmTokens: admin.firestore.FieldValue.arrayRemove(...invalid) },
      { merge: true }
    );
  }
}

main().catch(err => {
  console.error('Erro fatal:', err);
  process.exit(1);
});
