// Roda fora do navegador, agendado pelo GitHub Actions
// (.github/workflows/check-fixed.yml), toda manhã às 8h (horário de Brasília).
//
// Percorre TODOS os usuários (coleção `users`) e, para cada um, manda push
// via Firebase Cloud Messaging apenas para os aparelhos daquele usuário,
// avisando só sobre os gastos fixos dele que vencem hoje ou amanhã.
//
// Nada é compartilhado entre contas: tokens e gastos vivem em users/{uid}.
// O app salva os gastos fixos sempre que o usuário ativa notificações ou
// altera algum gasto, então este script não precisa da planilha Google.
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

// Modo de teste: manda notificação agora sem checar vencimentos.
const TEST_PUSH = process.env.TEST_PUSH === 'true';
// Modo de limpeza: apaga os tokens salvos de todos os usuários.
const CLEAR_TOKENS = process.env.CLEAR_TOKENS === 'true';

// Quantos dias faltam até o vencimento, tratando virada de mês e meses
// curtos (dia 31 em fevereiro cai no último dia do mês).
function daysUntilDue(dueDay, now){
  const y = now.getFullYear();
  const m = now.getMonth();
  const today = now.getDate();

  const lastDayThisMonth = new Date(y, m + 1, 0).getDate();
  const effectiveThisMonth = Math.min(dueDay, lastDayThisMonth);
  if(effectiveThisMonth >= today) return effectiveThisMonth - today;

  const lastDayNextMonth = new Date(y, m + 2, 0).getDate();
  const effectiveNextMonth = Math.min(dueDay, lastDayNextMonth);
  return (lastDayThisMonth - today) + effectiveNextMonth;
}

function monthKey(now){
  return now.getFullYear() + '-' + String(now.getMonth() + 1).padStart(2, '0');
}

function formatBRL(value){
  const n = parseFloat(value);
  if(isNaN(n)) return '';
  return ' · R$ ' + n.toFixed(2).replace('.', ',');
}

// Manda uma notificação para os tokens de UM usuário.
// Devolve os tokens que o Firebase marcou como inválidos.
// IMPORTANTE: manda SÓ `data`, nunca o campo `notification`.
// Com `notification` no payload, o navegador exibe a notificação sozinho E o
// onBackgroundMessage do service worker exibe outra, resultando em duas
// notificações idênticas no aparelho. Mandando só dados, quem monta e exibe
// é o service worker, uma vez só e com o texto que a gente escolhe.
async function sendPush(tokens, dados, label){
  if(!tokens.length) return new Set();
  const res = await admin.messaging().sendEachForMulticast({
    tokens,
    data: dados,
    webpush: { fcmOptions: { link: 'https://thiagojoc.github.io/flowfinance/' } }
  });
  const invalid = new Set();
  res.responses.forEach((r, i) => {
    if(r.success) return;
    const code = r.error && r.error.code;
    if(code === 'messaging/registration-token-not-registered' || code === 'messaging/invalid-registration-token'){
      invalid.add(tokens[i]);
    }
    console.warn(`  [${label}] falha no token ...${tokens[i].slice(-8)}: ${code || (r.error && r.error.message)}`);
  });
  console.log(`  [${label}] "${dados.titulo}": ${res.successCount}/${tokens.length} entregues.`);
  return invalid;
}

async function removeInvalidTokens(uid, invalid){
  if(!invalid.size) return;
  console.log(`  [${uid}] removendo ${invalid.size} token(s) inválido(s).`);
  await db.doc(`users/${uid}`).set(
    { fcmTokens: admin.firestore.FieldValue.arrayRemove(...invalid) },
    { merge: true }
  );
}

async function processUser(uid, data, now){
  const tokens = Array.isArray(data.fcmTokens) ? data.fcmTokens : [];
  if(!tokens.length) return;

  const label = uid.slice(0, 6);

  if(CLEAR_TOKENS){
    console.log(`  [${label}] limpando ${tokens.length} token(s).`);
    await db.doc(`users/${uid}`).set({ fcmTokens: [] }, { merge: true });
    return;
  }

  if(TEST_PUSH){
    const invalid = await sendPush(tokens, {
      titulo: '🔔 FlowFinance',
      corpo: 'Notificações funcionando! Seus lembretes de gastos fixos estão ativos.'
    }, label);
    await removeInvalidTokens(uid, invalid);
    return;
  }

  const fixedExpenses = Array.isArray(data.fixedExpenses) ? data.fixedExpenses : [];
  if(!fixedExpenses.length){
    console.log(`  [${label}] nenhum gasto fixo cadastrado.`);
    return;
  }

  // Gastos já marcados como pagos neste mês não geram lembrete.
  // As marcações são ids; versões antigas gravavam a posição na lista.
  const paidMap = data.paidFixed || {};
  const paidThisMonth = Array.isArray(paidMap[monthKey(now)]) ? paidMap[monthKey(now)] : [];

  const toNotify = [];
  fixedExpenses.forEach((f, idx) => {
    const pago = (f.id && paidThisMonth.includes(f.id)) || paidThisMonth.includes(idx);
    if(pago) return;
    const due = parseInt(f.dueDay);
    if(isNaN(due) || due < 1 || due > 31) return;
    const diff = daysUntilDue(due, now);
    if(diff === 0 || diff === 1) toNotify.push({ ...f, diff, idx });
  });

  if(!toNotify.length){
    console.log(`  [${label}] nada vencendo hoje ou amanhã.`);
    return;
  }

  const invalid = new Set();
  for(const f of toNotify){
    const hoje = f.diff === 0;
    // O service worker monta o texto final e sorteia a frase do lembrete.
    // O botão "Paguei" precisa do id do gasto, não da posição na lista.
    const batch = await sendPush(tokens, {
      titulo: `🔔 Vence ${hoje ? 'HOJE' : 'AMANHÃ'}: ${f.name}${formatBRL(f.amount)}`,
      engracado: '1',
      fixedId: f.id ? String(f.id) : '',
      month: monthKey(now)
    }, label);
    batch.forEach(t => invalid.add(t));
  }

  await removeInvalidTokens(uid, invalid);
}

// Migração única: antes da separação por usuário, todos os tokens ficavam
// num array global em ff_app/main. Move o que sobrou para o dono registrado
// e esvazia o array. Vira no-op assim que rodar uma vez.
async function migrarTokensAntigos(){
  const legacyRef = db.doc('ff_app/main');
  const snap = await legacyRef.get();
  if(!snap.exists) return;

  const d = snap.data() || {};
  const tokens = Array.isArray(d.fcmTokens) ? d.fcmTokens : [];
  if(!tokens.length) return;

  if(!d.uid){
    console.log(`ff_app/main tem ${tokens.length} token(s) sem dono registrado. Descartando.`);
    await legacyRef.set({ fcmTokens: [] }, { merge: true });
    return;
  }

  console.log(`Migrando ${tokens.length} token(s) de ff_app/main para users/${d.uid.slice(0,6)}.`);
  await db.doc(`users/${d.uid}`).set(
    { fcmTokens: admin.firestore.FieldValue.arrayUnion(...tokens) },
    { merge: true }
  );
  await legacyRef.set({ fcmTokens: [] }, { merge: true });
}

async function main(){
  try{
    await migrarTokensAntigos();
  }catch(err){
    console.warn('Migração de tokens antigos falhou (seguindo mesmo assim):', err && err.message || err);
  }

  const snap = await db.collection('users').get();
  if(snap.empty){
    console.log('Nenhum usuário na coleção `users`. Nada a fazer.');
    return;
  }

  // Data de hoje no horário de Brasília
  const now = new Date(new Date().toLocaleString('en-US', { timeZone: 'America/Sao_Paulo' }));
  console.log(`${snap.size} usuário(s) · ${now.toLocaleDateString('pt-BR')}`);

  for(const doc of snap.docs){
    console.log(`Usuário ${doc.id.slice(0, 6)}:`);
    try{
      await processUser(doc.id, doc.data() || {}, now);
    }catch(err){
      // Falha em um usuário não pode derrubar os outros
      console.error(`  [${doc.id.slice(0, 6)}] erro:`, err && err.message || err);
    }
  }
}

main().catch(err => {
  console.error('Erro fatal:', err);
  process.exit(1);
});
