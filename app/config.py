"""
설정값 모음: .env 파일의 값을 읽어서 상수로 둡니다.
"""

import os

from dotenv import load_dotenv

load_dotenv()  # drone-demo 폴더의 .env를 읽어 환경변수로 등록

# DB 접속 정보 (.env에 적기. 비밀번호는 절대 코드에 쓰지 않기)
DB_USER: str = os.getenv("DB_USER", "scott")
DB_PASSWORD: str = os.getenv("DB_PASSWORD", "")
DB_DSN: str = os.getenv("DB_DSN", "localhost:1521/FREEPDB1")

# 연결 풀 크기
DB_POOL_MIN: int = int(os.getenv("DB_POOL_MIN", "1"))
DB_POOL_MAX: int = int(os.getenv("DB_POOL_MAX", "4"))

# 비밀번호를 이 횟수만큼 연속으로 틀리면 계정 잠금
LOGIN_FAIL_LIMIT: int = int(os.getenv("LOGIN_FAIL_LIMIT", "5"))

# 로그인 토큰 유효 시간(분)
TOKEN_EXPIRE_MINUTES: int = int(os.getenv("TOKEN_EXPIRE_MINUTES", "60"))

# 비밀번호 해시 반복 횟수 (클수록 안전하지만 느림)
PASSWORD_HASH_ITERATIONS: int = int(os.getenv("PASSWORD_HASH_ITERATIONS", "200000"))

# JWT 서명 비밀키·방식 (.env의 JWT_SECRET. 깃에 올리지 않기)
JWT_SECRET: str = os.getenv("JWT_SECRET", "")
JWT_ALGORITHM: str = "HS256"
