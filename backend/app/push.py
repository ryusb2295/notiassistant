"""휴대폰 푸시 알림. 알림함에 쌓인 알림 중 아직 안 보낸 것을 Web Push로 보낸다."""
from __future__ import annotations

import base64
import json
import logging
import sqlite3
from datetime import datetime
from functools import lru_cache

from cryptography.hazmat.primitives import serialization
from py_vapid import Vapid
from pywebpush import WebPushException, webpush

from . import config

log = logging.getLogger(__name__)
QUIET_UNTIL_HOUR = 8  # 자정에 생긴 마감 알림이 새벽에 울리지 않게 아침까지 미룬다.


@lru_cache
def vapid() -> Vapid:
    """서버 키. 처음 쓸 때 만들어 data 폴더에 둔다. 키가 바뀌면 기존 구독이 모두 끊긴다."""
    if config.VAPID_KEY_PATH.exists():
        return Vapid.from_file(str(config.VAPID_KEY_PATH))
    key = Vapid()
    key.generate_keys()
    config.VAPID_KEY_PATH.parent.mkdir(parents=True, exist_ok=True)
    key.save_key(str(config.VAPID_KEY_PATH))
    return key


def public_key() -> str:
    raw = vapid().public_key.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def subscribe(conn: sqlite3.Connection, user_id: str, endpoint: str, p256dh: str, auth: str) -> None:
    """같은 기기에서 다른 계정으로 켜면 그 계정으로 넘어간다. 이미 쌓인 알림은 보내지 않는다."""
    with conn:
        conn.execute(
            "INSERT INTO push_subscriptions (endpoint, user_id, p256dh, auth) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(endpoint) DO UPDATE SET user_id = excluded.user_id, p256dh = excluded.p256dh, auth = excluded.auth",
            (endpoint, user_id, p256dh, auth),
        )
        conn.execute("UPDATE alerts SET pushed = 1 WHERE user_id = ?", (user_id,))


def message(alerts: list[sqlite3.Row]) -> dict[str, str]:
    if len(alerts) == 1:
        alert = alerts[0]
        return {"title": alert["title"], "body": alert["body"], "url": f"/notice/{alert['notice_id']}"}
    return {"title": f"새 알림 {len(alerts)}개", "body": alerts[0]["body"], "url": "/alerts"}


def send_pending(conn: sqlite3.Connection, user_id: str, now: datetime) -> int:
    """안 보낸 알림을 한 번에 묶어 보낸다. 보낸 기기 수를 돌려준다."""
    if now.hour < QUIET_UNTIL_HOUR:
        return 0
    alerts = conn.execute(
        "SELECT id, notice_id, title, body FROM alerts "
        "WHERE user_id = ? AND pushed = 0 AND read = 0 AND deleted = 0 ORDER BY id DESC",
        (user_id,),
    ).fetchall()
    if not alerts:
        return 0
    payload = json.dumps(message(alerts), ensure_ascii=False)
    sent = 0
    for sub in conn.execute("SELECT * FROM push_subscriptions WHERE user_id = ?", (user_id,)).fetchall():
        info = {"endpoint": sub["endpoint"], "keys": {"p256dh": sub["p256dh"], "auth": sub["auth"]}}
        try:
            webpush(info, payload, vapid_private_key=vapid(), vapid_claims={"sub": config.VAPID_SUBJECT},
                    ttl=24 * 3600, timeout=10)
            sent += 1
        except WebPushException as error:
            # 404, 410은 사용자가 알림을 끄거나 앱을 지운 경우라 구독을 지운다.
            if error.response is not None and error.response.status_code in (404, 410):
                with conn:
                    conn.execute("DELETE FROM push_subscriptions WHERE endpoint = ?", (sub["endpoint"],))
            else:
                log.warning("푸시 실패: %s", error)
    with conn:
        conn.executemany("UPDATE alerts SET pushed = 1 WHERE id = ?", [(a["id"],) for a in alerts])
    return sent


def subscribed_users(conn: sqlite3.Connection) -> list[str]:
    return [row[0] for row in conn.execute("SELECT DISTINCT user_id FROM push_subscriptions")]
