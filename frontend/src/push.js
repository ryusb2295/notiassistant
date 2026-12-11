import { api, MOCK } from './api'

// 아이폰은 홈 화면에 추가한 앱에서만 PushManager가 생긴다.
export const pushSupported = !MOCK && 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window

const registration = () => navigator.serviceWorker.register('/sw.js')

export async function currentSubscription() {
  if (!pushSupported) return null
  return (await registration()).pushManager.getSubscription()
}

function keyBytes(base64url) {
  const text = atob(base64url.replace(/-/g, '+').replace(/_/g, '/'))
  return Uint8Array.from(text, (c) => c.charCodeAt(0))
}

export async function enablePush() {
  if ((await Notification.requestPermission()) !== 'granted') {
    throw new Error('알림 권한이 꺼져 있어요. 휴대폰 설정에서 공지비서 알림을 허용해 주세요.')
  }
  const { key } = await api.pushKey()
  const reg = await registration()
  const subscription = (await reg.pushManager.getSubscription())
    ?? await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyBytes(key) })
  await api.pushSubscribe(subscription.toJSON())
}

export async function disablePush() {
  const subscription = await currentSubscription()
  if (!subscription) return
  await api.pushUnsubscribe(subscription.endpoint).catch(() => {})
  await subscription.unsubscribe()
}
