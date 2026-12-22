"""
dto: 회원 기능에서 화면과 주고받는 데이터 모양
- Request DTO: 화면 → 서버. 형식 검사는 여기서 끝냄 (걸리면 422)
- Response DTO: 서버 → 화면. password_hash, fail_count는 절대 넣지 않기
"""

import re
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints

# ----------------------------------------------------------------- 코드 목록
# 계급: 이병 일병 상병 병장 / 하사 중사 상사 원사 / 준위 / 소위 중위 대위 / 소령 중령 / 군무원
Rank = Literal["PVT", "PFC", "CPL", "SGT", "SSG", "SFC", "MSG", "SGM",
               "WO", "2LT", "1LT", "CPT", "MAJ", "LTC", "CIV"]
# 요청 권한: 운용통제관 / 정비관 / 열람  (ADMIN은 신청 불가, 승인으로만 부여)
RequestRole = Literal["OPERATOR", "MAINTAINER", "VIEWER"]

# 군번 형식: 숫자 2자리 - 숫자 5~8자리 (예: 22-12345678)
SERVICE_NO_PATTERN = r"^\d{2}-\d{5,8}$"


# ----------------------------------------------------------------- 공통 입력 형식
def _check_password_rule(v: str) -> str:
    """영문·숫자·특수문자를 모두 포함해야 함"""
    if not (re.search(r"[A-Za-z]", v) and re.search(r"\d", v) and re.search(r"[^A-Za-z0-9]", v)):
        raise ValueError("비밀번호는 영문, 숫자, 특수문자를 모두 포함해야 합니다.")
    return v


# 앞뒤 공백 제거 O
ServiceNo = Annotated[str, StringConstraints(strip_whitespace=True, pattern=SERVICE_NO_PATTERN)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]
Unit = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
Reason = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
# 앞뒤 공백 제거 X (비밀번호)
NewPassword = Annotated[str, StringConstraints(min_length=8, max_length=64),
                        AfterValidator(_check_password_rule)]
AnyPassword = Annotated[str, StringConstraints(min_length=1, max_length=64)]


# ----------------------------------------------------------------- Request
class MemberCreateRequest(BaseModel):
    """회원가입 요청"""
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "service_no": "22-12345678", "password": "drdrone!23", "name": "홍길동",
        "rank": "1LT", "unit": "제3보급대대 관제반", "role": "OPERATOR", "agree": True,
        "reason": "12월 전입, 보급 임무 운용 담당",
    }]})

    service_no: ServiceNo
    password: NewPassword
    name: Name
    rank: Rank
    unit: Unit
    role: RequestRole      # 요청 권한
    agree: bool            # 보안 서약 동의 (false면 서비스에서 400)
    reason: Reason | None = None   # 신청 사유 (선택). TODO: 신청-승인 흐름 생기면 MEMBER_REQUEST.REASON에 저장


class MemberUpdateRequest(BaseModel):
    """내 정보 수정 요청 (군번·비밀번호·권한은 여기서 바꾸지 않음)"""
    name: Name
    rank: Rank
    unit: Unit


class PasswordChangeRequest(BaseModel):
    """비밀번호 변경 요청"""
    current_password: AnyPassword   # 지금 비밀번호 (규칙 검사 X: 맞는지만 확인)
    new_password: NewPassword       # 새 비밀번호 (규칙 검사 O)


class LoginRequest(BaseModel):
    """로그인 요청"""
    model_config = ConfigDict(json_schema_extra={"examples": [
        {"service_no": "22-12345678", "password": "drdrone!23"}]})

    service_no: ServiceNo
    password: AnyPassword


# ----------------------------------------------------------------- Response
class MemberResponse(BaseModel):
    """회원 정보 응답 (password_hash, fail_count 없음)"""
    member_id: int
    service_no: str
    name: str
    rank: str
    unit: str | None = None      # DB는 NULL 허용
    role: str
    status: str
    last_login_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None   # TODO: MEMBER에 UPDATED_AT 추가 전까지 항상 None
########################################################################################################################

class LoginResponse(BaseModel):
    """로그인 성공 응답. 화면은 access_token을 Authorization: Bearer <토큰> 헤더로 보냄"""
    access_token: str
    token_type: str = "bearer"
    member: MemberResponse