"""
utils: 비밀번호 해시·확인 (표준 라이브러리 hashlib, hmac, secrets 사용)
저장 형식 예: "pbkdf2_sha256$반복횟수$salt$해시"
"""

import hashlib
import hmac
import secrets

from app import config

ALGORITHM = "pbkdf2_sha256"


def hash_password(plain_password: str) -> str:
    """평문 비밀번호 → 저장용 해시 문자열"""
    salt = secrets.token_hex(16)                        # 매번 다른 무작위 값
    iterations = config.PASSWORD_HASH_ITERATIONS        # 기본 200000번 반복
    digest = hashlib.pbkdf2_hmac(
        "sha256", plain_password.encode(), salt.encode(), iterations
    ).hex()
    return f"{ALGORITHM}${iterations}${salt}${digest}"


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """입력한 비밀번호가 저장된 해시와 맞는지 확인"""
    try:
        algorithm, iterations, salt, digest = stored_hash.split("$")
    except ValueError:                                  # 형식이 이상하면 무조건 실패
        return False
    if algorithm != ALGORITHM:
        return False

    new_digest = hashlib.pbkdf2_hmac(
        "sha256", plain_password.encode(), salt.encode(), int(iterations)
    ).hex()
    return hmac.compare_digest(new_digest, digest)      # 같은지 비교