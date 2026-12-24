// Service worker do Firebase Cloud Messaging para o FlowCents.
// Fica rodando em segundo plano no navegador (mesmo com a aba do app
// fechada) e é quem recebe os avisos de gasto fixo vencendo mandados
// pelo GitHub Actions (scripts/check-and-notify.mjs), mostrando a
// notificação do sistema.
//
// Precisa ficar na raiz do site (mesma pasta do index.html) para cobrir o
// domínio inteiro. Service worker não é módulo ES, por isso usa a versão
// "compat" do SDK do Firebase via importScripts.
importScripts('https://www.gstatic.com/firebasejs/10.12.0/firebase-app-compat.js');
importScripts('https://www.gstatic.com/firebasejs/10.12.0/firebase-messaging-compat.js');

firebase.initializeApp({
  apiKey: "AIzaSyBEUjQj74kdNkspZp46WxmtDwLZAjAjrw0",
  authDomain: "flowfinance-e25d8.firebaseapp.com",
  projectId: "flowfinance-e25d8",
  storageBucket: "flowfinance-e25d8.firebasestorage.app",
  messagingSenderId: "496509335725",
  appId: "1:496509335725:web:75b4ab5fbb3b74dadf2e24"
});

const messaging = firebase.messaging();

// As mesmas frases do app: com a aba fechada, quem monta a notificação é o
// service worker. O servidor manda a situação (amanha, hoje, atrasada).
// Frases dos lembretes de conta, separadas pela situação. Cada uma serve para
// qualquer conta (aluguel, empréstimo, internet...), por isso nenhuma cita um
// tipo de conta. A primeira lista sorteava frase de luz até para empréstimo.
const FRASES_CONTA = {
  amanha: [
    "Amanhã ela vence. Hoje dá pra resolver com calma ☕",
    "Spoiler do episódio de amanhã: essa conta vence 🎬",
    "Aviso de véspera, igual mãe na noite antes da prova 📚",
    "Pagando hoje, amanhã você nem lembra que ela existia 😴",
    "Ela chega amanhã. Quem paga hoje chega antes dela 🏃",
    "Lembrete com um dia de folga. Aproveita a folga 😉",
    "Seu eu de amanhã já está agradecendo 🙏"
  ],
  hoje: [
    "Hoje é o dia. Paga e risca da lista ✅",
    "Vence hoje. Amanhã ela volta acompanhada de juros 😬",
    "Dia D dessa conta. Missão: pagar antes de dormir 🎯",
    "Pagou? Marca no app e ela some até o mês que vem 😌",
    "Hoje custa o valor da conta. Amanhã custa mais 💸",
    "Vence hoje. Resolve agora e o resto do dia é seu 🌤️",
    "Respira, paga, segue o baile 🕺"
  ],
  atrasada: [
    "Já venceu. Quanto antes pagar, menos juros vêm junto 🐢",
    "Atrasou, acontece. Só não deixa virar bola de neve ⛄",
    "Passou do prazo. Hoje ela pesa menos do que amanhã 🏋️",
    "Conta atrasada não some sozinha. A gente já torceu, não funciona 😅",
    "Já pagou e esqueceu de marcar? Abre o app e marca como paga ✅",
    "Cada dia de atraso soma juros. Pagar hoje para esse relógio ⏱️"
  ]
};
function getFunnyReminder(estado){
  const lista = FRASES_CONTA[estado] || FRASES_CONTA.hoje;
  return lista[Math.floor(Math.random() * lista.length)];
}

// O servidor manda SOMENTE `data`, nunca `notification`. Com `notification`
// no payload o navegador exibe sozinho E este handler exibe outra, e o
// aparelho mostra duas notificacoes identicas. So com dados, quem exibe e
// este handler, uma unica vez.
messaging.onBackgroundMessage((payload) => mostrarNotificacao(payload.data || {}));
// Com o app aberto o Firebase entrega o aviso à página, e o celular não mostra
// nada. A página devolve o aviso para cá e ele aparece do mesmo jeito.
self.addEventListener('message', (e) => {
  if(e.data && e.data.tipo === 'mostrar-aviso' && e.data.aviso) e.waitUntil(mostrarNotificacao(e.data.aviso));
});

function mostrarNotificacao(d){
  const titulo = d.titulo || 'FlowCents';
  let corpo = d.engracado === '1' ? getFunnyReminder(d.estado) : (d.corpo || '');
  // Chama a pessoa pelo nome ou apelido que ela escolheu no app.
  if(d.apelido && corpo) corpo = d.apelido + ', ' + corpo.charAt(0).toLowerCase() + corpo.slice(1);

  const opcoes = {
    body: corpo,
    icon: 'icon-192.png',
    badge: 'icon-192.png',
    // Mesma tag = o sistema substitui a anterior em vez de empilhar repetida
    // Cada assunto tem a sua etiqueta: aviso de clientes não apaga o da agenda.
    tag: d.fixedId ? ('fixo_' + d.fixedId + '_' + (d.month || '')) : ('ff_' + (d.tag || titulo)),
    renotify: true,
    data: d
  };
  if (d.fixedId) opcoes.actions = [{ action: 'paid', title: '\u2705 Paguei' }];

  return self.registration.showNotification(titulo, opcoes);
}

// Clicar na notificação (ou na action "Paguei") abre o app.
// Se clicou em "Paguei", passa o índice do fixo via URL para o app processar.
self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  const action = event.action;
  const notifData = event.notification.data || {};

  let targetUrl = './';
  if (notifData.abrir && /^[a-z]+$/.test(notifData.abrir)) targetUrl = './?abrir=' + notifData.abrir;
  if (action === 'paid' && notifData.fixedId) {
    // Passa o id do gasto fixo (não a posição na lista, que muda ao excluir)
    targetUrl = `./?markFixedPaid=${encodeURIComponent(notifData.fixedId)}&month=${notifData.month || ''}`;
  }

  event.waitUntil(
    clients.matchAll({ type: 'window', includeUncontrolled: true }).then((list) => {
      // Se já tem uma janela aberta, navega para ela com o parâmetro
      for (const client of list) {
        if ('navigate' in client) {
          client.navigate(targetUrl);
          return client.focus();
        }
        if ('focus' in client) return client.focus();
      }
      if (clients.openWindow) return clients.openWindow(targetUrl);
    })
  );
});

// ── Abrir sem internet ─────────────────────────────────────────────
// O app promete guardar o que a pessoa lança sem conexão, então ele também
// precisa abrir sem conexão. Páginas e arquivos do próprio site: tenta a
// rede primeiro (para a versão nova chegar na hora) e cai na cópia guardada
// se a rede falhar ou demorar. Bibliotecas do Firebase e fontes têm versão
// no endereço e não mudam: vêm da cópia guardada quando existe.
const CACHE_APP = 'flowcents-app-v1';

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE_APP).then(c => c.addAll(['./', './index.html', './manifest.json'])).catch(() => {}));
  self.skipWaiting();
});
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('flowcents-app-') && k !== CACHE_APP).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

function _redeComPrazo(req, ms){
  return new Promise((ok, falha) => {
    const t = setTimeout(() => falha(new Error('demorou')), ms);
    fetch(req).then(r => { clearTimeout(t); ok(r); }, e => { clearTimeout(t); falha(e); });
  });
}

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if(req.method !== 'GET') return;
  const url = new URL(req.url);
  const mesmoSite = url.origin === self.location.origin;
  const imutavel = url.hostname === 'www.gstatic.com' || url.hostname === 'fonts.gstatic.com' || url.hostname === 'cdn.jsdelivr.net' || url.hostname === 'cdnjs.cloudflare.com';
  const fontesCss = url.hostname === 'fonts.googleapis.com';
  if(!mesmoSite && !imutavel && !fontesCss) return;      // banco, login e o resto seguem direto
  if(mesmoSite && url.pathname.endsWith('versao.json')) return; // conferência de versão sempre na rede

  if(imutavel){
    e.respondWith(caches.match(req).then(c => c || fetch(req).then(r => {
      if(r && (r.ok || r.type === 'opaque')){ const cp = r.clone(); caches.open(CACHE_APP).then(ca => ca.put(req, cp)); }
      return r;
    })));
    return;
  }

  e.respondWith(_redeComPrazo(req, req.mode === 'navigate' ? 4000 : 6000).then(r => {
    if(r && r.ok){ const cp = r.clone(); caches.open(CACHE_APP).then(ca => ca.put(req, cp)); }
    return r;
  }).catch(() => caches.match(req, { ignoreSearch: req.mode === 'navigate' })
    .then(c => c || (req.mode === 'navigate' ? caches.match('./index.html') : undefined))
    .then(c => c || Response.error())));
});
