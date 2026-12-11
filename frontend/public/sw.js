// 휴대폰 알림만 받는 서비스 워커. 화면 캐시는 하지 않는다.
self.addEventListener('push', (event) => {
  const data = event.data ? event.data.json() : {}
  event.waitUntil(self.registration.showNotification(data.title || '공지비서', {
    body: data.body || '',
    icon: '/icon-192.png',
    badge: '/icon-192.png',
    tag: 'gongjibiseo',
    data: { url: data.url || '/alerts' },
  }))
})

self.addEventListener('notificationclick', (event) => {
  event.notification.close()
  const url = event.notification.data.url
  event.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((windows) => {
    const open = windows.find((w) => new URL(w.url).origin === self.location.origin)
    return open ? open.navigate(url).then((w) => w.focus()) : self.clients.openWindow(url)
  }))
})
