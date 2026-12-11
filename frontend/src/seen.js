// 피드에서 본 공지 id. 앱을 켰을 때 기준으로 처음 보는 공지에 NEW를 붙인다.
// 앱을 켜 둔 동안은 NEW가 그대로 있고, 다음에 열면 사라진다.
const MAX_IDS = 3000
let atLaunch

export function markNew(userId, cards) {
  const key = `seen-notices:${userId}`
  const stored = JSON.parse(localStorage.getItem(key) ?? 'null')
  // 처음 쓰는 기기에서는 모든 공지가 NEW로 뜨지 않게 기준만 저장한다.
  if (atLaunch === undefined) atLaunch = stored && new Set(stored)
  const ids = new Set([...(stored ?? []), ...cards.map((card) => card.id)])
  localStorage.setItem(key, JSON.stringify([...ids].slice(-MAX_IDS)))
  if (atLaunch) for (const card of cards) card.isNew = !atLaunch.has(card.id)
}
