// Roda fora do navegador, agendado pelo GitHub Actions
// (.github/workflows/check-fixed.yml), toda manhã às 8h (horário de Brasília).
//
// Percorre TODOS os usuários (coleção `users`) e, para cada um, manda push
// via Firebase Cloud Messaging apenas para os aparelhos daquele usuário,
// avisando sobre as contas da casa dele que estão vencidas, vencem hoje
// ou vencem amanhã.
//
// Token é do aparelho e vive em users/{uid}. Conta a pagar é da família e
// vive em casas/{casaId}, para os dois logins do casal verem a mesma lista.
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
// Intervalo entre os avisos de contas de um mesmo usuário (minutos).
const ESPACO_MS = Math.max(0, Number(process.env.ESPACO_MIN ?? 5)) * 60000;
// Modo de limpeza: apaga os tokens salvos de todos os usuários.
const CLEAR_TOKENS = process.env.CLEAR_TOKENS === 'true';
// Modo de criar licenças de teste: quantidade pedida, plano e de quem são.
const CRIAR_LICENCAS = Math.min(20, Math.max(0, parseInt(process.env.CRIAR_LICENCAS || '0') || 0));
const LICENCA_PLANO = process.env.LICENCA_PLANO === 'individual' ? 'individual' : 'casal';
const DONO_EMAIL = String(process.env.DONO_EMAIL || '').trim().toLowerCase();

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
    webpush: { fcmOptions: { link: 'https://thiagojoc.github.io/flowcents/' } }
  });
  const invalid = new Set();
  res.responses.forEach((r, i) => {
    if(r.success) return;
    const code = r.error && r.error.code;
    // invalid-argument é o que o Firebase devolve para token de aparelho
    // antigo ou malformado: também sai da lista, senão falha todo dia.
    if(code === 'messaging/registration-token-not-registered' || code === 'messaging/invalid-registration-token' || code === 'messaging/invalid-argument'){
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

// Em que pe esta a conta hoje. Atraso conta: conta vencida e nao paga
// continua cobrando todo dia, ate ser marcada como paga.
function situacaoDaConta(dueDay, now){
  const y = now.getFullYear(), mo = now.getMonth(), hoje = now.getDate();
  const ultimoDia = new Date(y, mo + 1, 0).getDate();
  const venceEsteMes = Math.min(dueDay, ultimoDia);
  if(venceEsteMes <  hoje)     return { estado: 'atrasada', dias: hoje - venceEsteMes, dia: venceEsteMes };
  if(venceEsteMes === hoje)    return { estado: 'hoje',     dias: 0, dia: venceEsteMes };
  if(venceEsteMes === hoje+1)  return { estado: 'amanha',   dias: 1, dia: venceEsteMes };
  return { estado: 'longe', dias: venceEsteMes - hoje, dia: venceEsteMes };
}

// Uma leitura por casa, nao uma por membro: num casal, os dois logins
// apontam para o mesmo documento.
const _cacheCasa = new Map();
async function lerCasa(casaId){
  if(_cacheCasa.has(casaId)) return _cacheCasa.get(casaId);
  let d = null;
  try{
    const snap = await db.doc(`casas/${casaId}`).get();
    d = snap.exists ? (snap.data() || {}) : null;
  }catch(err){
    console.warn(`  casa ${casaId.slice(0,8)}: ${err && err.message || err}`);
  }
  _cacheCasa.set(casaId, d);
  return d;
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
      titulo: '🔔 FlowCents',
      corpo: 'Notificações funcionando! Seus lembretes de gastos fixos estão ativos.'
    }, label);
    await removeInvalidTokens(uid, invalid);
    return;
  }

  // Contas a pagar são da casa, não do login. Sem casa (conta que ainda não
  // abriu o app depois da mudança), cai no documento do próprio login.
  let fonte = data, de = 'login';
  if(data.casaId){
    const casa = await lerCasa(data.casaId);
    if(casa){ fonte = casa; de = 'casa ' + String(data.casaId).slice(0, 8); }
  }

  // Dia e mês de hoje no horário de Brasília, para aniversários e clientes.
  const br = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Sao_Paulo', year: 'numeric', month: '2-digit', day: '2-digit' }).format(now);
  const [anoBR, mesBR, diaBR] = br.split('-');
  const extras = new Set();

  // Aniversário de quem usa o app.
  if(typeof data.nascimento === 'string' && data.nascimento.slice(5) === `${mesBR}-${diaBR}`){
    const nome = String(data.nome || '').trim().split(/\s+/)[0];
    (await sendPush(tokens, {
      titulo: `🎂 Feliz aniversário${nome ? ', ' + nome : ''}!`,
      corpo: 'Que o novo ano venha com as contas em dia e muita coisa boa para comemorar.'
    }, label)).forEach(t => extras.add(t));
  }

  // Modo profissional: quem vence hoje, quem atrasou e quem faz anos.
  if(fonte.modoPro && Array.isArray(fonte.clientes) && fonte.clientes.length){
    const mk = `${anoBR}-${mesBR}`, hoje = Number(diaBR);
    const ultimo = new Date(Number(anoBR), Number(mesBR), 0).getDate();
    const pagos = (fonte.clientesPagos || {})[mk] || {};
    const ativos = fonte.clientes.filter(c => c && c.ativo !== false && String(c.criadoEm || '').slice(0, 7) <= mk);
    const p1 = c => String(c.nome || '').trim().split(/\s+/)[0];
    const vence = [], atras = [];
    ativos.forEach(c => {
      if(pagos[c.id]) return;
      const dia = Math.min(parseInt(c.dia) || 1, ultimo);
      if(dia === hoje) vence.push(p1(c)); else if(dia < hoje) atras.push(p1(c));
    });
    const niver = ativos.filter(c => String(c.nascimento || '').slice(5) === `${mesBR}-${diaBR}`).map(p1);
    const partes = [];
    if(vence.length) partes.push('Vence hoje: ' + vence.join(', '));
    if(atras.length) partes.push(atras.length + ' em atraso');
    if(niver.length) partes.push('Aniversário: ' + niver.join(', '));
    if(partes.length){
      (await sendPush(tokens, { titulo: '👥 Seus clientes hoje', corpo: partes.join(' · ') }, label)).forEach(t => extras.add(t));
    }
  }
  // Agenda do dia, para quem usa o modo profissional.
  if(fonte.modoPro && Array.isArray(fonte.agenda) && fonte.agenda.length){
    const iso = `${anoBR}-${mesBR}-${diaBR}`;
    const ds = new Date(Number(anoBR), Number(mesBR) - 1, Number(diaBR)).getDay();
    const diaSem = d => { const [y, m, dd] = String(d).split('-').map(Number); return new Date(y, m - 1, dd).getDay(); };
    const doDia = fonte.agenda.filter(a => a && !(a.excecoes || []).includes(iso) && (a.semanal ? (iso >= a.data && diaSem(a.data) === ds && (!a.ate || iso <= a.ate)) : a.data === iso))
      .sort((x, y) => String(x.hora).localeCompare(String(y.hora)));
    if(doDia.length){
      (await sendPush(tokens, { titulo: `🗓 ${doDia.length} horário${doDia.length > 1 ? 's' : ''} hoje`, corpo: 'O primeiro é às ' + doDia[0].hora + '.' }, label)).forEach(t => extras.add(t));
    }
  }
  if(extras.size) await removeInvalidTokens(uid, extras);

  const fixedExpenses = Array.isArray(fonte.fixedExpenses) ? fonte.fixedExpenses : [];
  if(!fixedExpenses.length){
    console.log(`  [${label}] nenhuma conta cadastrada (${de}).`);
    return;
  }

  // Contas já marcadas como pagas neste mês não geram lembrete.
  // As marcações são ids; versões antigas gravavam a posição na lista.
  const paidMap = fonte.paidFixed || {};
  const paidThisMonth = Array.isArray(paidMap[monthKey(now)]) ? paidMap[monthKey(now)] : [];

  const toNotify = [];
  fixedExpenses.forEach((f, idx) => {
    const pago = (f.id && paidThisMonth.includes(f.id)) || paidThisMonth.includes(idx);
    if(pago) return;
    const due = parseInt(f.dueDay);
    if(isNaN(due) || due < 1 || due > 31) return;
    const sit = situacaoDaConta(due, now);
    if(sit.estado !== 'longe') toNotify.push({ ...f, sit, idx });
  });

  if(!toNotify.length){
    console.log(`  [${label}] nada vencido, vencendo hoje ou amanhã (${de}).`);
    return;
  }

  // Um aviso por vez, com intervalo entre eles: várias contas no mesmo dia
  // não chegam todas juntas. Primeiro o que vence hoje, depois o atrasado,
  // por último o que vence amanhã.
  const ordem = { hoje: 0, atrasada: 1, amanha: 2 };
  toNotify.sort((a, b) => (ordem[a.sit.estado] ?? 3) - (ordem[b.sit.estado] ?? 3) || (Number(b.amount) || 0) - (Number(a.amount) || 0));
  const invalid = new Set();
  let primeiro = true;
  for(const f of toNotify){
    if(!primeiro && ESPACO_MS > 0){
      console.log(`  [${label}] aguardando ${Math.round(ESPACO_MS / 60000)} min até o próximo aviso.`);
      await new Promise(r => setTimeout(r, ESPACO_MS));
    }
    primeiro = false;
    const s = f.sit;
    const titulo = s.estado === 'atrasada'
      ? `⚠️ Em atraso: ${f.name}${formatBRL(f.amount)} · venceu dia ${s.dia}`
      : `🔔 Vence ${s.estado === 'hoje' ? 'HOJE' : 'AMANHÃ'}: ${f.name}${formatBRL(f.amount)}`;
    // O service worker monta o texto final e sorteia a frase do lembrete.
    // A etiqueta é a mesma a cada disparo do dia, então vários avisos no mesmo
    // dia atualizam um aviso só em vez de empilhar vários na tela.
    const batch = await sendPush(tokens, {
      titulo,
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

// Cria licenças de teste e deixa os códigos na conta do dono, onde só ele
// enxerga (Mais, em Ajustes do app). Os códigos nunca vão para o registro da rodada,
// que é público.
async function criarLicencas(){
  const { randomInt } = await import('node:crypto');
  const snap = await db.collection('users').get();
  let dono = snap.docs.find(d => String((d.data() || {}).email || '').toLowerCase() === DONO_EMAIL);
  if(!dono && snap.size === 1) dono = snap.docs[0];
  if(!dono){ console.error('Não achei a conta do dono para guardar os códigos. Nada foi criado.'); process.exit(1); }
  const letras = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789', novos = [];
  for(let i = 0; i < CRIAR_LICENCAS; i++){
    let c = 'FC'; for(let k = 0; k < 10; k++) c += letras[randomInt(letras.length)];
    const ref = db.doc('licencas/' + c);
    if((await ref.get()).exists){ i--; continue; }
    const criadaEm = new Date().toISOString();
    await ref.set({ plano: LICENCA_PLANO, origem: 'teste', criadaEm });
    novos.push({ codigo: c, plano: LICENCA_PLANO, criadoEm: criadaEm });
  }
  await dono.ref.set({ codigosTeste: admin.firestore.FieldValue.arrayUnion(...novos) }, { merge: true });
  console.log(`${novos.length} licença(s) de teste criada(s), plano ${LICENCA_PLANO}. Os códigos estão na conta ${dono.id.slice(0, 6)}, em Mais, Ajustes, no app.`);
}

async function main(){
  if(CRIAR_LICENCAS > 0){ await criarLicencas(); return; }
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

  // Rodadas agendadas de reserva: o GitHub às vezes pula um horário. Há três
  // tentativas por dia e só a primeira que rodar envia.
  if(process.env.GITHUB_EVENT_NAME === 'schedule'){
    const dia = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Sao_Paulo', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
    const ref = db.doc('ff_app/lembretes');
    const ja = await ref.get();
    if(ja.exists && (ja.data() || {}).dia === dia){
      console.log(`Lembretes de ${dia} já enviados por uma rodada anterior. Nada a fazer.`);
      return;
    }
    await ref.set({ dia, em: new Date().toISOString() }, { merge: true });
  }

  // Cada usuário em paralelo: o intervalo entre os avisos de um não atrasa os do outro.
  await Promise.all(snap.docs.map(async doc => {
    console.log(`Usuário ${doc.id.slice(0, 6)}:`);
    try{
      await processUser(doc.id, doc.data() || {}, now);
    }catch(err){
      // Falha em um usuário não pode derrubar os outros
      console.error(`  [${doc.id.slice(0, 6)}] erro:`, err && err.message || err);
    }
  }));
}

main().catch(err => {
  console.error('Erro fatal:', err);
  process.exit(1);
});
