"""
utils: 로그인 확인 (router에서 Depends(get_current_member)로 사용)
"""

from dataclasses import dataclass

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.utils import token_store
from app.utils.exceptions import UnauthorizedError

# Authorization: Bearer <토큰> 헤더를 읽어 주는 도구
# auto_error=False: 헤더가 없을 때 FastAPI 기본 오류 대신 우리가 UnauthorizedError를 던지려고
bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class CurrentMember:
    member_id: int  # 로그인한 회원 번호
    token: str      # 요청에 붙어 온 토큰 (로그아웃할 때 지움)


def get_current_member(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> CurrentMember:
    """헤더의 토큰으로 로그인한 회원 알아내기"""
    # 1) Authorization 헤더가 없음
    if credentials is None:
        raise UnauthorizedError("로그인이 필요합니다.")

    # 2) 토큰 확인 (위조·만료·로그아웃이면 None)
    token = credentials.credentials
    member_id = token_store.get_member_id(token)
    if member_id is None:
        raise UnauthorizedError("로그인이 만료되었거나 올바르지 않습니다. 다시 로그인하십시오.")

    # 3) 로그인한 회원 정보 돌려주기
    return CurrentMember(member_id=member_id, token=token)