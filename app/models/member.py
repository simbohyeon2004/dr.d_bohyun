"""
models (VO): DRONE_MEMBER 테이블 한 행의 모양
- 테이블 정의는 sql/create_member.sql 참고
- 비밀번호 해시 등 내부 값까지 모두 들어 있으므로 화면에 그대로 내보내지 않습니다. (DTO로 바꿔서 보냄)
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class MemberVO:
    member_id: int | None          # 회원 번호(PK). 가입 전에는 None
    service_no: str                # 군번 = 로그인 아이디
    password_hash: str             # 비밀번호 해시값 (원래 비밀번호는 저장하지 않음)
    name: str                      # 이름
    rank: str                      # 계급
    unit: str                      # 소속 부대
    role: str = "USER"             # USER / ADMIN
    status: str = "ACTIVE"         # ACTIVE / PENDING / LOCKED
    fail_count: int = 0            # 비밀번호 연속 오류 횟수
    last_login_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None ########################################
