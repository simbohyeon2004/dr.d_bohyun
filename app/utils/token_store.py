"""
utils: 로그인 토큰 (JWT)
- 토큰 안에 회원 번호(sub)와 만료 시각(exp)을 넣고, 서버 비밀키로 서명
- 서버는 발급한 토큰을 보관하지 않음. 로그아웃한 토큰만 메모리에 기억해서 막음
  (서버를 껐다 켜면 로그아웃 목록은 사라짐)
"""

import secrets
from datetime import datetime, timedelta, timezone
from threading import Lock

import jwt

from app import config

# 로그아웃한 토큰 목록: key = 토큰 문자열, value = 그 토큰의 만료 시각
_revoked: dict[str, datetime] = {}

################################################################################
_lock = Lock()  # 여러 요청이 동시에 _revoked를 고치지 못하게
################################################################################


def _now() -> datetime:
    return datetime.now(timezone.utc)


def create_token(member_id: int) -> str:
    """새 JWT를 만들어 돌려줌 (로그인 성공 시)"""
    if not config.JWT_SECRET:
        raise RuntimeError("JWT_SECRET이 비어 있습니다. .env 파일을 확인하세요.")

    now = _now()
    payload = {
        "sub": str(member_id),                     # 토큰 주인 (문자열이어야 함)
        "iat": now,                                # 발급 시각
        "iat_ms": _now_ms(),                       # 발급 시각(밀리초): 비밀번호 변경 후 무효화 비교용
        "exp": now + timedelta(minutes=config.TOKEN_EXPIRE_MINUTES),  # 만료 시각
        "jti": secrets.token_hex(8),               # 토큰마다 다른 번호 (같은 초에 두 번 로그인해도 구별)
    }
    return jwt.encode(payload, config.JWT_SECRET, algorithm=config.JWT_ALGORITHM)


def get_member_id(token: str) -> int | None:
    """토큰으로 회원 번호 찾기. 위조·만료·로그아웃된 토큰이면 None"""
    with _lock:
        if token in _revoked:
            return None
    try:
        payload = jwt.decode(token, config.JWT_SECRET, algorithms=[config.JWT_ALGORITHM])
    except jwt.PyJWTError:
        return None

    member_id = int(payload["sub"])
    with _lock:
        revoked_before = _revoked_before_ms.get(member_id)
    if revoked_before is not None and payload.get("iat_ms", 0) <= revoked_before:
        return None                                # 비밀번호 변경 전에 발급된 토큰
    return member_id


def delete_token(token: str) -> None:
    """토큰 하나 막기 (로그아웃)"""
    try:
        payload = jwt.decode(token, config.JWT_SECRET, algorithms=[config.JWT_ALGORITHM])
    except jwt.PyJWTError:
        return                                     # 이미 못 쓰는 토큰이면 할 일 없음

    expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
    with _lock:
        _revoked[token] = expires_at
        # 만료 시각이 지난 토큰은 어차피 못 쓰니 목록에서 정리
        for t, exp in list(_revoked.items()):
            if exp <= _now():
                del _revoked[t]


def delete_tokens_of_member(member_id: int) -> None:
    """이 회원의 토큰 모두 막기 (비밀번호 변경 후): 지금 이전에 발급된 토큰은 무효"""
    with _lock:
        _revoked_before_ms[member_id] = _now_ms()



######################################################################
def clear_all_tokens() -> None:
    """로그아웃 목록·무효 기준 비우기 (테스트용)"""
    with _lock:
        _revoked.clear()
        _revoked_before_ms.clear()
######################################################################




# 로그아웃한 토큰 목록: key = 토큰 문자열, value = 그 토큰의 만료 시각
_revoked: dict[str, datetime] = {}
# 회원별 무효 기준 시각(밀리초): 이 시각 이전에 발급된 토큰은 무효 (비밀번호 변경 시 기록)
_revoked_before_ms: dict[int, int] = {}




################################################################################
_lock = Lock()  # 여러 요청이 동시에 _revoked를 고치지 못하게
################################################################################

def _now() -> datetime:
    return datetime.now(timezone.utc)


def _now_ms() -> int:
    return int(_now().timestamp() * 1000)        