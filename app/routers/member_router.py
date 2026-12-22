"""
① routers 계층 (Controller): 회원 API 창구
- 주소와 HTTP 방식을 정하고, 요청을 받아 member_service에 넘기고, ApiResponse.ok(...)로 돌려줌
- 입력 형식 검사는 Request DTO가, 로그인 확인은 Depends(get_current_member)가 해 줌

API
    POST /api/members               회원가입      (로그인 필요 없음)  → 201
    POST /api/members/login         로그인        (로그인 필요 없음)
    POST /api/members/logout        로그아웃      (로그인 필요)
    GET  /api/members/me            내 정보 조회  (로그인 필요)
    PUT  /api/members/me            내 정보 수정  (로그인 필요)
    PUT  /api/members/me/password   비밀번호 변경 (로그인 필요)
"""

from fastapi import APIRouter, Depends, status

from app.dto.common_dto import ApiResponse
from app.dto.member_dto import (
    LoginRequest,
    LoginResponse,
    MemberCreateRequest,
    MemberResponse,
    MemberUpdateRequest,
    PasswordChangeRequest,
)
from app.services import member_service
from app.utils.deps import CurrentMember, get_current_member

router = APIRouter(prefix="/api/members", tags=["회원"])


@router.post("", response_model=ApiResponse[MemberResponse], status_code=status.HTTP_201_CREATED, summary="회원가입")
def signup(req: MemberCreateRequest):
    """계정 등록 (요청 권한으로 바로 사용 가능. 신청-승인 흐름은 회의 후)"""
    return ApiResponse.ok(member_service.signup(req), "계정을 등록했습니다.")


@router.post("/login", response_model=ApiResponse[LoginResponse], summary="로그인")
def login(req: LoginRequest):
    """로그인 성공 시 토큰 발급. 화면은 Authorization: Bearer <토큰> 으로 보냄"""
    return ApiResponse.ok(member_service.login(req), "로그인했습니다.")


@router.post("/logout", response_model=ApiResponse[None], summary="로그아웃")
def logout(current: CurrentMember = Depends(get_current_member)):
    """지금 토큰을 더 못 쓰게 막기"""
    member_service.logout(current.token)
    return ApiResponse.ok(message="로그아웃했습니다.")


# "/me"처럼 고정된 주소는 "/{member_id}" 같은 변수 주소보다 위에 적기
@router.get("/me", response_model=ApiResponse[MemberResponse], summary="내 정보 조회")
def get_me(current: CurrentMember = Depends(get_current_member)):
    """토큰 주인의 정보"""
    return ApiResponse.ok(member_service.get_member(current.member_id))


@router.put("/me", response_model=ApiResponse[MemberResponse], summary="내 정보 수정 (이름·계급·소속)")
def update_me(req: MemberUpdateRequest, current: CurrentMember = Depends(get_current_member)):
    """회원 번호는 화면이 보낸 값이 아니라 토큰에서 꺼낸 값만 사용"""
    return ApiResponse.ok(member_service.update_my_info(current.member_id, req), "정보를 수정했습니다.")


@router.put("/me/password", response_model=ApiResponse[None], summary="비밀번호 변경")
def change_password(req: PasswordChangeRequest, current: CurrentMember = Depends(get_current_member)):
    """바꾸면 지금 토큰을 포함한 기존 토큰이 모두 무효 → 다시 로그인"""
    member_service.change_password(current.member_id, req)
    return ApiResponse.ok(message="비밀번호를 바꿨습니다. 새 비밀번호로 다시 로그인 하십시오.")
