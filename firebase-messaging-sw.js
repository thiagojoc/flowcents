// Service worker do Firebase Cloud Messaging para o FlowFinance.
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

// As mesmas frases do app, porque o lembrete engraçado precisa existir aqui:
// com a aba fechada, quem monta e exibe a notificacao e o service worker.
const FUNNY_REMINDERS = [
"Ei, sua carteira ligou. Ela quer uma conversa séria 💸",
  "Alerta vermelho! Conta chegou mais rápido que encomenda dos Correios 🚨",
  "O boleto não falha. Diferente de dieta e academia 💪",
  "Seu dinheiro tem compromisso marcado. Ele vai comparecer 📅",
  "Lembra quando você disse 'mês que vem tá melhor'? O mês que vem chegou 🗓️",
  "Essa conta tá aqui mais fiel que WhatsApp de segunda 🫡",
  "Todo mês, sem falta, igual ressaca de segunda-feira 🥴",
  "Sua conta não tem férias. Inveja, né? 🏖️",
  "Boleto na área! Mais pontual que você nunca foi 🎯",
  "Dinheiro vai embora, mas a conta fica. Amor verdadeiro ❤️",
  "Aviso: seu saldo vai sentir um aperto carinhoso 🤗",
  "O vencimento tá chegando mais rápido que segunda-feira 😱",
  "Você lembrou de tudo hoje. Mas essa conta não te esquece 🧠",
  "Essa conta é tipo ex: sempre aparece na hora errada 📲",
  "Ei! Seu futuro eu agradece por você pagar isso em dia 🙏",
  "Conta chegou. Finja surpresa 🎭",
  "Mais um boleto no cinto, parceiro 🤠",
  "Saiu do zero a R$ 0,00 em pagamentos hoje. Começando bem! 🎉",
  "O serviço não avisa quando vai cortar. Você avisa? 😅",
  "Sua conta de luz não tem senso de humor. Mas você tem 💡",
  "Pagar em dia é autocuidado financeiro. Ou algo assim 🧘",
  "Essa fatura não se resolve com boa vontade. Infelizmente 😤",
  "Vencimento bateu. Seu cartão está esperando na sala 👛",
  "Mais um desafio do mês desbloqueado: sobreviver às contas 🎮",
  "Lembrete amigável de que a vida adulta é ininterrupta 📢",
  "Seu fintech te manda um beijo e um boleto 😘💸",
  "Conta à vista: quem não paga, leva juros e vergonha 😬",
  "Olha, pelo menos essa conta você sabe quanto vai chegar 🤷",
  "Todo mês a mesma história. Pelo menos é previsível, né? 📖",
  "Alerta financeiro ativado. Modo economia: obrigatório 🚦",
  "Seu orçamento pediu socorro silenciosamente 🆘",
  "Conta chegou mais rápido que a inflação. E já é dizer 📈",
  "Hoje é dia de fazer o cofrinho chorar 🐷😢",
  "Você batalhou o mês todo. Parabéns, o boleto chegou primeiro 🏆",
  "Lembra do 13º? Ele passou voando por aqui uma vez 👋",
  "A conta quer ser paga antes do happy hour 🍻",
  "Alô, reserva de emergência? Pode deixar, não é com você ainda 😅",
  "Essa conta existe desde antes da inflação subir. É veterana 🎖️",
  "Pagou? Você oficialmente venceu o mês 🥳",
  "Não deixa pra amanhã o que o juros pode cobrar hoje ⚡",
  "O cartão tá aqui, calmo. Mas tá de olho em você 👀",
  "Seja a mudança que você quer ver no seu saldo 🌱",
  "Esta notificação foi paga com suor e horas trabalhadas. Aproveite 😂",
  "Conta cheia de personalidade. E de valor também 💁",
  "Mais um round nessa luta chamada vida financeira 🥊",
  "Sua conta agradece a pontualidade. Ou vai agradecer 😇",
  "Vence logo. Como toda coisa boa e toda coisa ruim também 🌀",
  "Isso aqui não é aviso, é oportunidade de ser responsável 🤓",
  "Pague logo que a terapia financeira custa mais caro 💆",
  "Conta chegou. Respira. Paga. Repete 🔁",
];
function getFunnyReminder(){
  return FUNNY_REMINDERS[Math.floor(Math.random() * FUNNY_REMINDERS.length)];
}

// O servidor manda SOMENTE `data`, nunca `notification`. Com `notification`
// no payload o navegador exibe sozinho E este handler exibe outra, e o
// aparelho mostra duas notificacoes identicas. So com dados, quem exibe e
// este handler, uma unica vez.
messaging.onBackgroundMessage((payload) => {
  const d = payload.data || {};
  const titulo = d.titulo || 'FlowFinance';
  const corpo = d.engracado === '1' ? getFunnyReminder() : (d.corpo || '');

  const opcoes = {
    body: corpo,
    icon: 'icon-192.png',
    badge: 'icon-192.png',
    // Mesma tag = o sistema substitui a anterior em vez de empilhar repetida
    tag: d.fixedId ? ('fixo_' + d.fixedId + '_' + (d.month || '')) : 'flowfinance',
    renotify: true,
    data: d
  };
  if (d.fixedId) opcoes.actions = [{ action: 'paid', title: '\u2705 Paguei' }];

  self.registration.showNotification(titulo, opcoes);
});

// Clicar na notificação (ou na action "Paguei") abre o app.
// Se clicou em "Paguei", passa o índice do fixo via URL para o app processar.
self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  const action = event.action;
  const notifData = event.notification.data || {};

  let targetUrl = './';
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
