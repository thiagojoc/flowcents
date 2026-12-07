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
  apiKey: "AIzaSyBTqzj-9-AOI181sPCKvRsVGDujkWogIGI",
  authDomain: "flowbody-30162.firebaseapp.com",
  projectId: "flowbody-30162",
  storageBucket: "flowbody-30162.firebasestorage.app",
  messagingSenderId: "440511544358",
  appId: "1:440511544358:web:00dc29d16295ed23f3fae7"
});

const messaging = firebase.messaging();

// Mensagem chegando com a aba fechada ou em segundo plano: monta a
// notificação do sistema operacional com o título/corpo mandados pelo
// script de verificação.
messaging.onBackgroundMessage((payload) => {
  const data = payload.notification || {};
  const extraData = payload.data || {};
  self.registration.showNotification(data.title || 'FlowFinance', {
    body: data.body || '',
    icon: 'icon-192.png',
    badge: 'icon-192.png',
    actions: [{ action: 'paid', title: '✅ Paguei' }],
    data: extraData
  });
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
