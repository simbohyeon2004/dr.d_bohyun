"""
② services 계층: 회원 업무 규칙
- 업무 규칙 판단, 트랜잭션 열기(with transaction() as conn), DTO ↔ VO 변환
- HTTP 상태 코드는 모름. 실패하면 utils/exceptions.py의 업무 예외를 던짐
- 메시지는 화면(프로토타입) 문구와 같게
"""

from app import config
from app.dao import member_dao
from app.db.database import transaction
from app.dto.member_dto import (
    LoginRequest,
    LoginResponse,
    MemberCreateRequest,
    MemberResponse,
    MemberUpdateRequest,
    PasswordChangeRequest,
)
from app.models.member import MemberVO
from app.utils import token_store
from app.utils.exceptions import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
)
from app.utils.security import hash_password, verify_password

# ----------------------------------------------------------------- 메시지 (화면 문구와 같게)
DUPLICATE_MESSAGE = "이미 등록된 군번입니다. 비밀번호를 잊었다면 재설정을 요청하십시오."
AGREE_MESSAGE = "보안 서약에 동의해야 신청할 수 있습니다."
LOGIN_FAIL_MESSAGE = "군번과 비밀번호를 확인해 주십시오."      # 군번이 없을 때와 비밀번호가 틀렸을 때 똑같이
LOCKED_MESSAGE = "5번 틀려서 계정이 잠겼습니다. 잠금을 해제하려면 비밀번호 재설정을 요청하십시오."
INACTIVE_MESSAGE = "로그인할 수 없는 계정입니다. 관리자에게 문의하십시오."
NOT_FOUND_MESSAGE = "회원 정보를 찾을 수 없습니다."
WRONG_CURRENT_PW_MESSAGE = "비밀번호가 맞지 않습니다."
SAME_PW_MESSAGE = "새 비밀번호가 현재 비밀번호와 같습니다. 다시 입력해 주십시오."

# 없는 군번일 때도 비밀번호 확인에 같은 시간이 걸리게 쓰는 가짜 해시 (서버 켤 때 한 번 만듦)
_DUMMY_HASH = hash_password("dummy-password-1!")


def to_response(vo: MemberVO) -> MemberResponse:
    """MemberVO → MemberResponse 변환 (password_hash, fail_count는 응답 모양에 없어서 자동으로 빠짐)"""
    return MemberResponse.model_validate(vo, from_attributes=True)


def signup(req: MemberCreateRequest) -> MemberResponse:
    """회원가입: 요청 권한으로 바로 ACTIVE 저장 (신청-승인 흐름은 회의 후)"""
    if not req.agree:
        raise BadRequestError(AGREE_MESSAGE)
    # TODO(회의 후): 신청-승인 흐름이 생기면 req.reason을 MEMBER_REQUEST.REASON에 저장

    password_hash = hash_password(req.password)      # 느린 작업이라 트랜잭션 밖에서

    with transaction() as conn:
        if member_dao.find_by_service_no(conn, req.service_no):
            raise ConflictError(DUPLICATE_MESSAGE)
        vo = MemberVO(
            member_id=None, service_no=req.service_no, password_hash=password_hash,
            name=req.name, rank=req.rank, unit=req.unit, role=req.role, status="PENDING", ######################### 검토 필요
        )
        new_id = member_dao.insert(conn, vo)
        saved = member_dao.find_by_id(conn, new_id)   # DB가 채운 값(가입 시각 등)까지 다시 읽기
    return to_response(saved)


def login(req: LoginRequest) -> LoginResponse:
    """로그인: 상태 확인 → 비밀번호 확인 → 실패 횟수·잠금 저장 → 토큰 발급"""
    with transaction() as conn:
        vo = member_dao.find_by_service_no(conn, req.service_no, for_update=True)

        if vo is None:
            verify_password(req.password, _DUMMY_HASH)   # 응답 시간을 맞추려고 일부러 확인
            raise UnauthorizedError(LOGIN_FAIL_MESSAGE)
        if vo.status == "LOCKED":                        # 비밀번호가 맞아도 막음
            raise ForbiddenError(LOCKED_MESSAGE)
        if vo.status != "ACTIVE":
            raise ForbiddenError(INACTIVE_MESSAGE)

        if verify_password(req.password, vo.password_hash):
            member_dao.update_login_state(conn, vo.member_id, 0, "ACTIVE", record_login_time=True)
            vo = member_dao.find_by_id(conn, vo.member_id)   # 마지막 로그인 시각 반영
            fail_count = 0
        else:
            fail_count = vo.fail_count + 1
            status = "LOCKED" if fail_count >= config.LOGIN_FAIL_LIMIT else "ACTIVE"
            member_dao.update_login_state(conn, vo.member_id, fail_count, status)

    # ★ 여기는 with 블록 밖 = 이미 commit 됨. 그래서 틀린 횟수가 저장된 뒤에 예외를 던짐
    if fail_count >= config.LOGIN_FAIL_LIMIT:
        raise ForbiddenError(LOCKED_MESSAGE)
    if fail_count > 0:
        left = config.LOGIN_FAIL_LIMIT - fail_count
        raise UnauthorizedError(f"{LOGIN_FAIL_MESSAGE} (남은 기회 {left}번)")

    return LoginResponse(access_token=token_store.create_token(vo.member_id), member=to_response(vo))


def logout(token: str) -> None:
    """로그아웃: 이 토큰을 더 못 쓰게 막기 (DB 작업 없음)"""
    token_store.delete_token(token)


def get_member(member_id: int) -> MemberResponse:
    """회원 한 명 조회"""
    with transaction() as conn:
        vo = member_dao.find_by_id(conn, member_id)
    if vo is None:
        raise NotFoundError(NOT_FOUND_MESSAGE)
    return to_response(vo)


def update_my_info(member_id: int, req: MemberUpdateRequest) -> MemberResponse:
    """내 이름·계급·소속 수정 후 바뀐 정보를 돌려줌 (member_id는 토큰에서 꺼낸 값)"""
    with transaction() as conn:
        if member_dao.update_info(conn, member_id, req.name, req.rank, req.unit) == 0:
            raise NotFoundError(NOT_FOUND_MESSAGE)
        vo = member_dao.find_by_id(conn, member_id)
    return to_response(vo)


def change_password(member_id: int, req: PasswordChangeRequest) -> None:
    """비밀번호 변경 후 이 회원의 기존 토큰을 모두 무효로"""
    with transaction() as conn:
        vo = member_dao.find_by_id(conn, member_id)
        if vo is None:
            raise NotFoundError(NOT_FOUND_MESSAGE)
        if not verify_password(req.current_password, vo.password_hash):
            raise BadRequestError(WRONG_CURRENT_PW_MESSAGE)
        if req.current_password == req.new_password:
            raise BadRequestError(SAME_PW_MESSAGE)
        member_dao.update_password(conn, member_id, hash_password(req.new_password))

    token_store.delete_tokens_of_member(member_id)    # commit 된 뒤에 토큰 무효화