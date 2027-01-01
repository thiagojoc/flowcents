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
// Apelido de quem está sendo avisado agora (users/{uid}.apelido). O service
// worker usa para chamar a pessoa pelo nome no lembrete.
let _apelidoAtual = '';
async function sendPush(tokens, dados, label){
  if(!tokens.length) return new Set();
  if(_apelidoAtual && !dados.apelido && dados.engracado === '1') dados = { ...dados, apelido: _apelidoAtual };
  const res = await admin.messaging().sendEachForMulticast({
    tokens,
    data: dados,
    // Urgente: sem isso o Android segura o aviso até a pessoa mexer no celular.
    // TTL de um dia: celular desligado recebe quando ligar, se ainda fizer sentido.
    webpush: { headers: { Urgency: 'high', TTL: '86400' }, fcmOptions: { link: 'https://flowcents.com.br/app/' } },
    android: { priority: 'high' }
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
  // O registro do GitHub é público: nunca imprimir título, nome ou conta.
  console.log(`  [${label}] aviso aceito em ${res.successCount} de ${tokens.length} aparelho(s).`);
  return invalid;
}

// Em transação: duas rodadas que acordam no mesmo segundo, só uma envia.
async function primeiraDoDia(caminho, dia){
  const ref = db.doc(caminho);
  return db.runTransaction(async t => {
    const ja = await t.get(ref);
    if(ja.exists && (ja.data() || {}).dia === dia) return false;
    t.set(ref, { dia, em: new Date().toISOString() }, { merge: true });
    return true;
  });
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
const _cacheMembro = new Map();
async function ehMembro(casaId, uid){
  const k = casaId + '/' + uid;
  if(!_cacheMembro.has(k)){
    try{ _cacheMembro.set(k, (await db.doc(`casas/${casaId}/membros/${uid}`).get()).exists); }
    catch(err){ _cacheMembro.set(k, false); }
  }
  return _cacheMembro.get(k);
}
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
  _apelidoAtual = String(data.apelido || '').trim().slice(0, 30);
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
  // O casaId do perfil é gravado pela própria pessoa: só vale se ela for
  // mesmo membro da casa (casas/{casaId}/membros/{uid}).
  if(data.casaId && await ehMembro(data.casaId, uid)){
    const casa = await lerCasa(data.casaId);
    if(casa){ fonte = casa; de = 'casa ' + String(data.casaId).slice(0, 8); }
  }

  // Dia e mês de hoje no horário de Brasília, para aniversários e clientes.
  const br = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Sao_Paulo', year: 'numeric', month: '2-digit', day: '2-digit' }).format(now);
  const [anoBR, mesBR, diaBR] = br.split('-');
  const extras = new Set();

  // Avisos que a pessoa desligou nos Ajustes do app.
  const off = new Set(Array.isArray(data.avisosOff) ? data.avisosOff : []);

  // Aniversário de quem usa o app.
  if(!off.has('aniversario') && fazAniversario(data.nascimento, br)){
    const nome = String(data.apelido || '').trim().slice(0, 30) || String(data.nome || '').trim().split(/\s+/)[0];
    (await sendPush(tokens, {
      titulo: `🎂 Hoje é o seu dia${nome ? ', ' + nome : ''}!`,
      corpo: 'O mundo ficou melhor no dia em que você chegou. Que nunca te falte saúde, amor e um bom motivo para sorrir.',
      tag: 'aniversario_' + anoBR
    }, label)).forEach(t => extras.add(t));
  }

  // Aprender: quem começou as aulas e parou há 3 dias ou mais recebe um
  // lembrete, no máximo a cada 3 dias, até concluir.
  const apr = data.aprender;
  if(!off.has('estudo') && apr && apr.inicio && Number(apr.feitas) < Number(apr.total)){
    const hojeIso = `${anoBR}-${mesBR}-${diaBR}`;
    const dias = d => Math.round((Date.parse(hojeIso) - Date.parse(String(d || hojeIso))) / 86400000);
    if(dias(apr.ultimaVez) >= 3 && (!data.aprenderAvisado || dias(data.aprenderAvisado) >= 3)){
      const corpo = apr.proxima ? `Próxima aula: "${apr.proxima}". Cabe no intervalo do café.` : 'Sua próxima aula está te esperando no app.';
      (await sendPush(tokens, { titulo: '📚 Bora continuar de onde parou?', corpo, tag: 'estudo' }, label)).forEach(t => extras.add(t));
      await db.doc(`users/${uid}`).set({ aprenderAvisado: hojeIso }, { merge: true });
    }
  }

  // Quem sumiu: 4 dias ou mais sem abrir o app, no máximo um aviso a cada
  // 4 dias e só até 30 dias de sumiço (depois disso vira e-mail, não push).
  if(!off.has('semUso') && data.ultimoAcesso){
    const hojeIso = `${anoBR}-${mesBR}-${diaBR}`;
    const semAbrir = Math.floor((Date.parse(hojeIso) - Date.parse(String(data.ultimoAcesso).slice(0, 10))) / 86400000);
    const ultimoAviso = data.semUsoAvisado ? Math.round((Date.parse(hojeIso) - Date.parse(data.semUsoAvisado)) / 86400000) : 99;
    if(semAbrir >= 4 && semAbrir <= 30 && ultimoAviso >= 4){
      const frases = [
        `Faz ${semAbrir} dias. Seus gastos não se lançam sozinhos 😅 Dois minutos e fica tudo em dia.`,
        `${semAbrir} dias sem aparecer! O app tá com saudade e o seu saldo tá curioso 👀`,
        `Sumiu, hein? Bora anotar o que saiu nesses ${semAbrir} dias antes que vire mistério 🕵️`
      ];
      (await sendPush(tokens, { titulo: 'Oi, sumido(a)! 👋', corpo: frases[semAbrir % frases.length], tag: 'semuso' }, label)).forEach(t => extras.add(t));
      await db.doc(`users/${uid}`).set({ semUsoAvisado: hojeIso }, { merge: true });
    }
  }

  // Modo profissional: quem vence hoje, quem atrasou e quem faz anos.
  if(!off.has('clientes') && fonte.modoPro && Array.isArray(fonte.clientes) && fonte.clientes.length){
    const mk = `${anoBR}-${mesBR}`, hoje = Number(diaBR);
    const ultimo = new Date(Number(anoBR), Number(mesBR), 0).getDate();
    const pagos = (fonte.clientesPagos || {})[mk] || {};
    // lembrar === false: o profissional silenciou os avisos só deste cliente.
    const ativos = fonte.clientes.filter(c => c && c.ativo !== false && c.lembrar !== false && String(c.criadoEm || '').slice(0, 7) <= mk);
    const p1 = c => String(c.nome || '').trim().split(/\s+/)[0];
    const vence = [], atras = [];
    const hojeD = new Date(Number(anoBR), Number(mesBR) - 1, hoje);
    ativos.forEach(c => {
      const diaMes = Math.min(parseInt(c.dia) || 1, ultimo);
      if(!pagos[c.id] && diaMes === hoje) vence.push(p1(c));
      // Atraso: mês atual e os dois anteriores, com os dias desde a mais antiga.
      let primeiro = null, n = 0;
      for(let k = 2; k >= 0; k--){
        const d = new Date(Number(anoBR), Number(mesBR) - 1 - k, 1);
        const mes = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0');
        if(String(c.criadoEm || '').slice(0, 7) > mes) continue;
        if(((fonte.clientesPagos || {})[mes] || {})[c.id]) continue;
        const ult = new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate();
        const venc = new Date(d.getFullYear(), d.getMonth(), Math.min(parseInt(c.dia) || 1, ult));
        if(venc >= hojeD) continue;
        n++; if(!primeiro) primeiro = venc;
      }
      if(n){ const dias = Math.round((hojeD - primeiro) / 86400000); atras.push(`${p1(c)} (${dias} ${dias === 1 ? 'dia' : 'dias'}${n > 1 ? ', ' + n + ' mensalidades' : ''})`); }
    });
    const niver = ativos.filter(c => String(c.nascimento || '').slice(5) === `${mesBR}-${diaBR}`).map(p1);
    const partes = [];
    if(vence.length) partes.push('Vence hoje: ' + vence.join(', '));
    if(atras.length) partes.push('Em atraso: ' + atras.join(', '));
    if(niver.length) partes.push('Aniversário: ' + niver.join(', '));
    if(partes.length){
      (await sendPush(tokens, { titulo: '👥 Seus clientes hoje', corpo: partes.join(' · ') }, label)).forEach(t => extras.add(t));
    }
  }
  // Agenda do dia, para quem usa o modo profissional.
  if(!off.has('agenda') && fonte.modoPro && Array.isArray(fonte.agenda) && fonte.agenda.length){
    const iso = `${anoBR}-${mesBR}-${diaBR}`;
    const ds = new Date(Number(anoBR), Number(mesBR) - 1, Number(diaBR)).getDay();
    const diaSem = d => { const [y, m, dd] = String(d).split('-').map(Number); return new Date(y, m - 1, dd).getDay(); };
    const cliDe = a => a.clienteId && (fonte.clientes || []).find(c => c && c.id === a.clienteId);
    const doDia = fonte.agenda.filter(a => a && !(a.excecoes || []).includes(iso) && (a.semanal ? (iso >= a.data && diaSem(a.data) === ds && (!a.ate || iso <= a.ate)) : a.data === iso))
      .filter(a => { const c = cliDe(a); return !c || c.lembrar !== false; })
      .sort((x, y) => String(x.hora).localeCompare(String(y.hora)));
    if(doDia.length){
      const quem = a => { const c = cliDe(a); return a.hora + ' ' + (c ? String(c.nome || '').trim().split(/\s+/)[0] : (a.titulo || 'Horário')); };
      const lista = doDia.slice(0, 5).map(quem).join(' · ') + (doDia.length > 5 ? ' e mais ' + (doDia.length - 5) : '');
      (await sendPush(tokens, { titulo: `Agenda de hoje: ${doDia.length} horário${doDia.length > 1 ? 's' : ''}`, corpo: lista }, label)).forEach(t => extras.add(t));
    }
  }
  // Renda mensal: no dia em que deve cair.
  if(!off.has('renda') && fonte !== data && Array.isArray(fonte.rendas) && fonte.rendas.length){
    try{ (await avisarRendas(data.casaId, fonte, data, tokens, label, br)).forEach(t => extras.add(t)); }
    catch(err){ console.error(`  [${label}] renda: erro`, err && err.code || ''); }
  }
  // Lembrete das metas: a pessoa escolheu no app um dia da semana ou do mês.
  // Um aviso por meta por dia, guardado em users/{uid}.metasLembradas.
  if(!off.has('metaLembrete') && Array.isArray(fonte.objetivos) && fonte.objetivos.length){
    const hojeIso = `${anoBR}-${mesBR}-${diaBR}`;
    const dSem = new Date(Number(anoBR), Number(mesBR) - 1, Number(diaBR)).getDay(), dMes = Number(diaBR);
    const ja = (data.metasLembradas && typeof data.metasLembradas === 'object') ? { ...data.metasLembradas } : {};
    const fmt = v => 'R$ ' + (Number(v) || 0).toFixed(2).replace('.', ',').replace(/\B(?=(\d{3})+(?!\d))/g, '.');
    let mudou = false;
    for(const g of fonte.objetivos){
      const l = g && g.lembrete;
      if(!l || !l.freq || g.concluido || ja[g.id] === hojeIso) continue;
      if(!(l.freq === 'semana' ? dSem === Number(l.dia) : dMes === Number(l.dia))) continue;
      const tem = (Number(g.inicial) || 0) + (Array.isArray(g.aportes) ? g.aportes : []).reduce((s, a) => s + (Number(a && a.valor) || 0), 0);
      const falta = Math.max(0, (Number(g.alvo) || 0) - tem);
      if(!(falta > 0)) continue;
      let porMes = '';
      if(g.prazo){
        const [py, pm] = String(g.prazo).split('-').map(Number);
        const meses = Math.max(1, (py - Number(anoBR)) * 12 + (pm - Number(mesBR)));
        porMes = ` Guardando ${fmt(falta / meses)} por mês, chega no prazo.`;
      }
      (await sendPush(tokens, { titulo: `${g.icone || '🎯'} Lembrete da meta: ${String(g.nome || '').slice(0, 40)}`, corpo: `Faltam ${fmt(falta)}.${porMes || ' Qualquer valor guardado hoje já encurta o caminho.'}`, tag: 'meta-' + g.id }, label)).forEach(t => extras.add(t));
      ja[g.id] = hojeIso; mudou = true;
    }
    if(mudou) await db.doc(`users/${uid}`).set({ metasLembradas: ja }, { merge: true });
  }
  if(extras.size) await removeInvalidTokens(uid, extras);

  if(off.has('contas')){ console.log(`  [${label}] lembretes de contas desligados.`); return; }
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
    // Conta pausada no app não gera lembrete.
    if(!f || f.active === false) return;
    if(f.desde && f.desde > monthKey(now)) return;
    if(f.ate && f.ate < monthKey(now)) return;  // conta encerrada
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
      estado: s.estado,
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


// ── Fechamento do dia, às 21h ──────────────────────────────────────────────
// Roda à noite (.github/workflows/fechamento.yml). Só avisa quem não anotou
// nada no dia, e só casas que usaram o app neste mês ou no anterior (quem
// sumiu de vez recebe o lembrete de sem uso, não este). Uma vez por dia.
const FECHAMENTO = process.env.FECHAMENTO === 'true';
const FRASES_FECHAMENTO = [
  'Hoje não teve nada anotado. Dia de folga do bolso ou esqueceu de mim?',
  'Nenhum gasto hoje? Se for verdade, parabéns. Se não for, leva 10 segundos.',
  'O dia está acabando e o app não sabe de nada. Me conta o que saiu hoje?',
  'Fechamento do dia: zero anotado. Dia sem gastar ou faltou anotar?',
  'Antes de dormir: teve gasto hoje? Fala que eu anoto.'
];
// Datas especiais: no dia, a mensagem entra no lugar da cobrança da noite.
// `casal` só vai para casa com duas pessoas. Textos aprovados pelo dono.
const DATAS = {
  natal: { titulo: '🎄 Feliz Natal', corpo: 'Nesta noite nasceu Jesus. Que a paz que Ele trouxe ao mundo esteja com você e com a sua família.' },
  anonovo: { titulo: '🎆 Feliz Ano Novo', corpo: a => `Você chegou até aqui, e só você sabe o que custou. Que ${a + 1} venha com paz, saúde e dinheiro em abundância. A gente segue com você.` },
  pascoa: { titulo: '🐣 Feliz Páscoa', corpo: 'Que hoje seja dia de recomeço, de casa em paz e de gente querida por perto.' },
  namorados: { titulo: '❤️ Feliz Dia dos Namorados', corpo: 'Hoje vale dividir a conta e a sobremesa com quem se ama.', casal: true },
  saojoao: { titulo: '🔥 Bom São João', corpo: 'Que não falte milho na mesa, forró na sala e gente boa em volta da fogueira.' },
  blackfriday: { titulo: '🛒 Amanhã é Black Friday', corpo: 'Antes de comprar, olha quanto ainda sobra no seu mês.', semNome: true }
};
function domingoDePascoa(a){
  const g = a % 19, c = Math.floor(a / 100), h = (c - Math.floor(c / 4) - Math.floor((8 * c + 13) / 25) + 19 * g + 15) % 30;
  const i = h - Math.floor(h / 28) * (1 - Math.floor(29 / (h + 1)) * Math.floor((21 - g) / 11));
  const j = (a + Math.floor(a / 4) + i + 2 - c + Math.floor(c / 4)) % 7, l = i - j;
  const m = 3 + Math.floor((l + 40) / 44), d = l + 28 - 31 * Math.floor(m / 4);
  return String(m).padStart(2, '0') + '-' + String(d).padStart(2, '0');
}
function dataEspecial(f){
  const a = Number(f.slice(0, 4)), md = f.slice(5);
  const fixas = { '12-24': 'natal', '12-31': 'anonovo', '06-12': 'namorados', '06-23': 'saojoao' };
  if(fixas[md]) return fixas[md];
  if(md === domingoDePascoa(a)) return 'pascoa';
  // Véspera da Black Friday: a quarta quinta-feira de novembro.
  const sem1 = new Date(Date.UTC(a, 10, 1)).getUTCDay();
  if(md === '11-' + (1 + (11 - sem1) % 7 + 21)) return 'blackfriday';
  return '';
}
function fazAniversario(nasc, f){
  const n = /^\d{4}-(\d{2}-\d{2})$/.exec(String(nasc || ''));
  if(!n) return false;
  const a = Number(f.slice(0, 4)), bissexto = new Date(Date.UTC(a, 1, 29)).getUTCMonth() === 1;
  return n[1] === f.slice(5) || (n[1] === '02-29' && !bissexto && f.slice(5) === '02-28');
}
// Devolve quem já recebeu mensagem hoje, para a cobrança não ir junto.
async function mensagensDoDia(f){
  const ano = Number(f.slice(0, 4)), dataHoje = dataEspecial(f), avisados = new Set(), vistos = new Set(); let enviados = 0;
  const todos = (await db.collection('users').get()).docs;
  const porCasa = new Map();
  if(dataHoje && DATAS[dataHoje].casal) for(const u of todos){
    const c = (u.data() || {}).casaId;
    if(c && await ehMembro(c, u.id)) porCasa.set(c, (porCasa.get(c) || 0) + 1);
  }
  for(const u of todos){
    const ud = u.data() || {}, label = u.id.slice(0, 6), chave = dataHoje;
    // Aniversário tem mensagem própria, de manhã: à noite não se cobra a pessoa.
    if(fazAniversario(ud.nascimento, f)) avisados.add(u.id);
    if(!chave || (ud.avisosOff || []).includes('fechamento')) continue;
    const msg = DATAS[chave];
    if(msg.casal && (porCasa.get(ud.casaId) || 0) < 2) continue;
    const tokens = (Array.isArray(ud.fcmTokens) ? ud.fcmTokens : []).filter(t => !vistos.has(t));
    if(!tokens.length) continue;
    tokens.forEach(t => vistos.add(t));
    // create() falha se já existir: duas rodadas juntas nunca mandam em dobro.
    try{ await db.doc(`ff_app/data_${f}_${u.id}`).create({ em: new Date().toISOString() }); }
    catch(err){ avisados.add(u.id); if(err && (err.code === 6 || err.code === 'already-exists')) continue; throw err; }
    const nome = msg.semNome ? '' : String(ud.apelido || '').trim().slice(0, 30);
    avisados.add(u.id); enviados++;
    try{
      const inval = await sendPush(tokens, { titulo: msg.titulo + (nome ? ', ' + nome : '') + (msg.semNome ? '' : '!'), corpo: typeof msg.corpo === 'function' ? msg.corpo(ano) : msg.corpo, tag: chave + '_' + ano }, label);
      await removeInvalidTokens(u.id, inval);
    }catch(err){ console.error(`  [${label}] erro:`, err && err.message || err); }
  }
  console.log(`Mensagens de ${f} (${dataHoje || 'dia comum'}): ${enviados} pessoa(s).`);
  return { avisados, dataHoje };
}
async function fechamentoDoDia(){
  const f = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Sao_Paulo', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
  const [ano, mes, dia] = f.split('-'), mk = `${ano}-${mes}`;
  const ant = new Date(Number(ano), Number(mes) - 2, 1), mkAnt = ant.getFullYear() + '-' + String(ant.getMonth() + 1).padStart(2, '0');
  {
    // O GitHub chega a atrasar o agendamento em horas (já rodou 1h45 da
    // manhã). Fora da janela das 20h às 22h59 de Brasília não avisa ninguém:
    // aviso de madrugada acorda a pessoa e ainda conta o dia errado.
    const hora = Number(new Intl.DateTimeFormat('en-GB', { timeZone: 'America/Sao_Paulo', hour: '2-digit', hourCycle: 'h23' }).format(new Date()));
    if(process.env.GITHUB_EVENT_NAME !== 'workflow_dispatch' && (hora < 20 || hora > 22)){ console.log(`Fora da janela (${hora}h em Brasília). Nada a fazer.`); return; }
    if(!(await primeiraDoDia('ff_app/fechamento', f))){ console.log(`Fechamento de ${f} já enviado. Nada a fazer.`); return; }
  }
  const { avisados, dataHoje } = await mensagensDoDia(f);
  // Em data especial, no Natal e no dia 1º ninguém é cobrado por não anotar.
  if(dataHoje || f.endsWith('-12-25') || f.endsWith('-01-01')){ console.log('Sem fechamento hoje.'); return; }
  const casas = await db.collection('casas').get();
  const frase = FRASES_FECHAMENTO[Number(dia) % FRASES_FECHAMENTO.length];
  let n = 0;
  for(const doc of casas.docs){
    const label = doc.id.slice(0, 6);
    try{
      const [m1, m0] = await Promise.all([db.doc(`casas/${doc.id}/meses/${mk}`).get(), db.doc(`casas/${doc.id}/meses/${mkAnt}`).get()]);
      const itens = Object.values((m1.exists && (m1.data() || {}).itens) || {});
      const usou = itens.length || Object.keys((m0.exists && (m0.data() || {}).itens) || {}).length;
      if(!usou) continue;
      if(itens.some(t => t && String(t.date || '').slice(0, 10) === f)) continue;
      const pagasHoje = Object.values(((doc.data() || {}).paidEm || {})[mk] || {}).includes(f);
      if(pagasHoje) continue;
      const membros = await db.collection('users').where('casaId', '==', doc.id).get();
      for(const u of membros.docs){
        const ud = u.data() || {};
        const tokens = Array.isArray(ud.fcmTokens) ? ud.fcmTokens : [];
        if(avisados.has(u.id)) continue;
        if(!tokens.length || (ud.avisosOff || []).includes('fechamento')) continue;
        if(!(await ehMembro(doc.id, u.id))) continue;
        const inval = await sendPush(tokens, { titulo: '🌙 Fechamento do dia', corpo: frase, tag: 'fechamento_' + f, abrir: 'lancar' }, label);
        await removeInvalidTokens(u.id, inval); n++;
      }
    }catch(err){ console.error(`  [${label}] erro:`, err && err.message || err); }
  }
  console.log(`Fechamento ${f}: ${n} aviso(s).`);
}

// ── Lembrete antes de cada horário da agenda ───────────────────────────────
// Roda a cada 15 minutos (.github/workflows/aulas.yml). Olha só as casas com
// modo profissional ligado e avisa dos horários que começam nos próximos
// minutos. O GitHub atrasa agendamentos, então o aviso chega entre 5 e 50
// minutos antes, com a hora escrita no texto.
const AULAS = process.env.AULAS === 'true';
const TERMOS = { aula: 'Aula', treino: 'Treino', sessao: 'Sessão', consulta: 'Consulta', atendimento: 'Atendimento' };
async function avisarAulas(){
  const f = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Sao_Paulo', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false }).formatToParts(new Date());
  const v = k => f.find(x => x.type === k).value;
  const iso = `${v('year')}-${v('month')}-${v('day')}`, agora = (Number(v('hour')) % 24) * 60 + Number(v('minute'));
  const ds = new Date(Number(v('year')), Number(v('month')) - 1, Number(v('day'))).getDay();
  const diaSem = d => { const [y, m, dd] = String(d).split('-').map(Number); return new Date(y, m - 1, dd).getDay(); };
  const casas = await db.collection('casas').where('modoPro', '==', true).get();
  console.log(`${casas.size} casa(s) com modo profissional · ${iso} ${v('hour')}:${v('minute')}`);
  for(const doc of casas.docs){
    const d = doc.data() || {}, label = doc.id.slice(0, 6);
    try{
      if(!Array.isArray(d.agenda) || !d.agenda.length) continue;
      const avisados = (d.aulaAvisada && d.aulaAvisada.dia === iso) ? (d.aulaAvisada.ids || []) : [];
      const cliDe = a => a.clienteId && (d.clientes || []).find(c => c && c.id === a.clienteId);
      const proximos = d.agenda.filter(a => {
        if(!a || (a.excecoes || []).includes(iso) || (a.feitos || {})[iso] || avisados.includes(a.id)) return false;
        const doDia = a.semanal ? (iso >= a.data && diaSem(a.data) === ds && (!a.ate || iso <= a.ate)) : a.data === iso;
        if(!doDia) return false;
        const c = cliDe(a); if(c && (c.lembrar === false || c.ativo === false)) return false;
        const [h, m] = String(a.hora || '').split(':').map(Number); if(isNaN(h)) return false;
        const falta = h * 60 + (m || 0) - agora;
        // Roda a cada 15 minutos: a janela de 3 a 25 minutos pega cada
        // horário uma vez (o controle de avisados evita repetir) e o aviso
        // chega perto dos 15 minutos prometidos, não 50 antes.
        a._falta = falta;
        return falta >= 3 && falta <= 25;
      });
      if(!proximos.length) continue;
      const membros = await db.collection('users').where('casaId', '==', doc.id).get();
      const novos = [];
      for(const a of proximos){
        const c = cliDe(a), nome = c ? String(c.nome || '').trim().split(/\s+/)[0] : (a.titulo || 'Horário');
        const titulo = (c ? (TERMOS[d.termoPro] || 'Aula') + ' com ' + nome : nome) + ' às ' + a.hora;
        for(const u of membros.docs){
          if(!(await ehMembro(doc.id, u.id))) continue;
          const tokens = Array.isArray((u.data() || {}).fcmTokens) ? u.data().fcmTokens : [];
          if(!tokens.length || ((u.data() || {}).avisosOff || []).includes('aulas')) continue;
          const inval = await sendPush(tokens, { titulo, corpo: 'Começa em ' + a._falta + ' minutos.', tag: 'aula_' + a.id + '_' + iso }, label);
          await removeInvalidTokens(u.id, inval);
        }
        novos.push(a.id);
      }
      await doc.ref.set({ aulaAvisada: { dia: iso, ids: [...avisados, ...novos] } }, { merge: true });
    }catch(err){ console.error(`  [${label}] erro:`, err && err.message || err); }
  }
}

// ── Todas as contas do mês pagas ────────────────────────────────────────────
// O app marca casas/{id}.quitadoAviso quando a última conta é paga. A rodada
// de 15 em 15 minutos espera 25 minutos, confere se continua tudo pago (a
// pessoa pode ter marcado sem querer) e só então avisa. Uma vez por mês e casa.
// Mesma lista de frases do app: testar-quitado.py confere.
const FRASES_QUITADO = [
  'Todas as contas do mês foram pagas. Isso mostra o teu comprometimento. Mesmo sendo o "básico da vida adulta", a gente sabe que tem mês que não é fácil, né? Então, parabéns por honrar seus compromissos.',
  'Mais um mês com todas as contas pagas. Pouca gente vê o esforço que tem por trás disso. A gente vê.',
  'Você fechou todas as contas do mês. Teve escolha difícil no caminho, e você bancou cada uma. Orgulho de acompanhar isso.',
  'Todas as contas do mês estão pagas. Agora dá para respirar. Esse descanso você conquistou.',
  'Nenhuma conta do mês ficou para trás. Parece pouco para quem olha de fora, mas é isso que segura uma casa de pé.',
  'As contas do mês estão todas pagas. Cuidar disso também é cuidar de quem mora com você.',
  'Você pagou tudo o que tinha para pagar neste mês. Palavra dada, palavra cumprida. Isso diz muito sobre você.',
  'Todas as contas do mês, pagas. Tem mês que sobra, tem mês que aperta, e você deu conta.',
  'Mês resolvido: todas as contas pagas. Hoje é dia de deitar a cabeça no travesseiro sem boleto na memória. Você merece.',
  'Você terminou de pagar as contas do mês. Constância não faz barulho, mas muda uma vida. Continua assim.',
  'Todas as contas do mês foram pagas. Se neste mês foi no aperto, vale em dobro. Parabéns por não ter deixado para lá.',
  'Está tudo pago neste mês. Cada conta dessas foi trabalho seu virando tranquilidade em casa.',
  'As contas do mês acabaram antes de você desistir delas. Seguir firme também é vitória.'
];
export function fraseQuitado(mes){ const [a, m] = String(mes).split('-').map(Number); return FRASES_QUITADO[(a * 12 + m - 1) % FRASES_QUITADO.length]; }
export function casaQuitada(casa, mes){
  const ativas = (Array.isArray(casa.fixedExpenses) ? casa.fixedExpenses : []).filter(f => f && f.active !== false
    && (!f.desde || mes >= f.desde) && (!f.ate || mes <= f.ate) && !(Array.isArray(f.pular) && f.pular.includes(mes)));
  const pagos = ((casa.paidFixed || {})[mes]) || [];
  return ativas.length >= 2 && Array.isArray(pagos) && ativas.every(f => f.id && pagos.includes(f.id));
}
// ── Renda mensal ──────────────────────────────────────────────────────────
// No dia em que o salário (ou outra renda) deve cair, e mais uma vez dois dias
// depois se ninguém confirmou. Mesmas contas do app: testar-renda.py confere.
// Valor e nome da renda não vão para o registro, que é público.
export function feriadoNacional(a, m, d){
  const md = String(m).padStart(2, '0') + '-' + String(d).padStart(2, '0');
  if(['01-01', '04-21', '05-01', '09-07', '10-12', '11-02', '11-15', '11-20', '12-25'].includes(md)) return true;
  const [pm, pd] = domingoDePascoa(a).split('-').map(Number), sx = new Date(Date.UTC(a, pm - 1, pd - 2));
  return sx.getUTCMonth() + 1 === m && sx.getUTCDate() === d;
}
const somaDias = (iso, n) => new Date(Date.parse(iso + 'T12:00:00Z') + n * 86400000).toISOString().slice(0, 10);
export function dataDaRenda(r, mes){
  const [a, m] = mes.split('-').map(Number), ult = new Date(Date.UTC(a, m, 0)).getUTCDate(), iso = d => mes + '-' + String(d).padStart(2, '0');
  if(!/^\d+u$/.test(String(r.dia))) return iso(Math.min(parseInt(r.dia) || 1, ult));
  for(let d = 1, k = 0; d <= ult; d++) if(new Date(Date.UTC(a, m - 1, d)).getUTCDay() !== 0 && !feriadoNacional(a, m, d) && ++k === parseInt(r.dia)) return iso(d);
  return iso(ult);
}
// As rendas que pedem aviso hoje, sem olhar ainda se já foram lançadas.
export function rendasDoDia(rendas, hoje, pessoa){
  const mes = hoje.slice(0, 7), ant = somaDias(mes + '-01', -1).slice(0, 7), out = [];
  (Array.isArray(rendas) ? rendas : []).forEach(r => { if(!r || !r.id || r.ativa === false || (pessoa && r.pessoa !== pessoa)) return;
    for(const m of [ant, mes]){
      if((r.desde && m < r.desde) || (r.ate && m > r.ate) || (r.pulados || []).includes(m)) continue;
      const d = dataDaRenda(r, m), sabado = /u$/.test(String(r.dia)) && new Date(d + 'T12:00:00Z').getUTCDay() === 6, pergunta = sabado ? somaDias(d, -1) : d;
      if(hoje === pergunta || hoje === somaDias(d, 2)) out.push({ r, mes: m, primeira: hoje === pergunta });
    } });
  return out;
}
export function rendaRecebida(r, mes, itens, rendas, solo){
  if(itens.some(t => t && t.renda === r.id && t.rendaMes === mes)) return true;
  const v = Number(r.valor) || 0, dif = (t, x) => Math.abs((Number(t.value) || 0) - (Number(x) || 0));
  return itens.some(t => t && t.type === 'income' && !t.renda && !/^(Saldo inicial|Repasse )/.test(t.description || '') && String(t.date || '').startsWith(mes) && (solo || t.person === r.pessoa) && dif(t, v) <= v * .2
    && !rendas.some(o => o && o.id !== r.id && o.pessoa === r.pessoa && dif(t, o.valor) < dif(t, v)));
}
async function avisarRendas(casaId, casa, data, tokens, label, hoje){
  const solo = casa.plano === 'individual', pessoa = solo ? '' : data.pessoa === 'patroa' ? 'esposa' : data.pessoa ? 'eu' : '', lista = rendasDoDia(casa.rendas, hoje, pessoa), inval = new Set();
  if(!lista.length || casa.bloqueada) return inval;
  const meses = [...new Set([...lista.map(x => x.mes), hoje.slice(0, 7)])];
  const itens = (await Promise.all(meses.map(m => db.doc(`casas/${casaId}/meses/${m}`).get()))).flatMap(s => Object.values((s.exists && (s.data() || {}).itens) || {}));
  for(const { r, mes, primeira } of lista){
    if(rendaRecebida(r, mes, itens, casa.rendas, solo)) continue;
    const nome = String(r.nome || 'Sua renda').slice(0, 40);
    (await sendPush(tokens, { titulo: `💰 ${nome}: já caiu?`, corpo: primeira ? 'Deve cair hoje. Quando cair, abra o app e toque em Caiu. Sem a entrada, o saldo não mostra quanto sobra.' : 'Ainda não está no app. Se já caiu, abra e toque em Caiu, que o saldo se acerta.', tag: 'renda_' + r.id + '_' + mes }, label)).forEach(t => inval.add(t));
  }
  return inval;
}
async function avisarQuitados(){
  const hora = Number(new Intl.DateTimeFormat('en-GB', { timeZone: 'America/Sao_Paulo', hour: '2-digit', hour12: false }).format(new Date())) % 24;
  if(hora < 7 || hora > 22) return;   // de madrugada não: sai às 7h
  const casas = await db.collection('casas').where('quitadoAviso.esperando', '==', true).get();
  console.log(`${casas.size} casa(s) com o mês quitado esperando aviso`);
  for(const doc of casas.docs){
    const label = doc.id.slice(0, 6);
    try{
      const a = (doc.data() || {}).quitadoAviso || {}, idade = Date.now() - Date.parse(a.em);
      if(idade >= 0 && idade < 25 * 60000) continue;
      // Em transação: decide e marca de uma vez, para duas rodadas não repetirem.
      const vai = await db.runTransaction(async t => {
        const s = await t.get(doc.ref), d = s.data() || {}, q = d.quitadoAviso || {};
        if(!q.esperando || q.em !== a.em) return false;
        const feitos = Array.isArray(d.quitadosAvisados) ? d.quitadosAvisados : [];
        const manda = /^\d{4}-\d{2}$/.test(q.mes || '') && !feitos.includes(q.mes) && !d.bloqueada && !(idade > 3 * 86400000) && casaQuitada(d, q.mes);
        t.update(doc.ref, { 'quitadoAviso.esperando': false, ...(manda ? { quitadosAvisados: [...feitos, q.mes].slice(-24) } : {}) });
        return manda;
      });
      if(!vai){ console.log(`  [${label}] não avisa.`); continue; }
      const membros = await db.collection('users').where('casaId', '==', doc.id).get();
      for(const u of membros.docs){
        if(!(await ehMembro(doc.id, u.id))) continue;
        const x = u.data() || {}, tokens = Array.isArray(x.fcmTokens) ? x.fcmTokens : [];
        if(!tokens.length || (x.avisosOff || []).includes('quitado')) continue;
        const nome = String(x.apelido || '').trim().slice(0, 30) || String(x.nome || '').trim().split(/\s+/)[0];
        await removeInvalidTokens(u.id, await sendPush(tokens, { titulo: `Parabéns${nome ? ', ' + nome : ''}!`, corpo: fraseQuitado(a.mes), tag: 'quitado_' + a.mes }, label));
      }
    }catch(err){ console.error(`  [${label}] erro:`, err && err.message || err); }
  }
}

async function main(){
  if(CRIAR_LICENCAS > 0){ await criarLicencas(); return; }
  if(AULAS){ await avisarAulas(); await avisarQuitados(); return; }
  if(FECHAMENTO){ await fechamentoDoDia(); return; }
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

  // Quem manda rodar é o Apps Script, às 8h02 (workflow_dispatch); as rodadas
  // agendadas do GitHub são reserva. A primeira do dia envia, venha de onde vier:
  // antes só a reserva marcava o dia, e o aviso das 8h saía de novo à tarde.
  {
    const dia = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Sao_Paulo', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
    // Lembrete de madrugada acorda a pessoa: cedo demais ou tarde demais, não envia.
    if(process.env.GITHUB_EVENT_NAME === 'schedule' && (now.getHours() < 7 || now.getHours() > 21)){ console.log(`Fora da janela (${now.getHours()}h em Brasília). Nada a fazer.`); return; }
    if(!(await primeiraDoDia('ff_app/lembretes', dia))){
      console.log(`Lembretes de ${dia} já enviados por uma rodada anterior. Nada a fazer.`);
      return;
    }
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
