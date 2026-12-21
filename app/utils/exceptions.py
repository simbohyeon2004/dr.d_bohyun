"""
utils: 업무 예외 + 오류 처리기
- services는 HTTP를 모르므로 아래 업무 예외만 던짐
- register_exception_handlers(app): 모든 오류를 { success: false, data: null, message } 모양으로 바꿔 응답
"""

import logging

import oracledb
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("app")


# ----------------------------------------------------------------- 업무 예외
class AppException(Exception):
    """모든 업무 예외의 부모. status_code와 message를 가짐"""

    status_code: int = 400

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class BadRequestError(AppException):
    """400: 요청 내용이 업무 규칙에 맞지 않음 (예: 지금 비밀번호 틀림)"""
    status_code = 400


class UnauthorizedError(AppException):
    """401: 로그인 안 됨 / 토큰 없음·만료 / 군번·비밀번호 틀림"""
    status_code = 401


class ForbiddenError(AppException):
    """403: 로그인은 됐지만 허용 안 됨 (예: 잠긴 계정)"""
    status_code = 403


class NotFoundError(AppException):
    """404: 대상이 없음"""
    status_code = 404


class ConflictError(AppException):
    """409: 이미 있음 (예: 같은 군번으로 가입)"""
    status_code = 409


# ----------------------------------------------------------------- 오류 처리기
# 422 메시지에 쓸 필드 이름 (화면에 보이는 이름)
FIELD_LABELS = {
    "service_no": "군번", "password": "비밀번호", "name": "이름", "rank": "계급",
    "unit": "소속 부대", "role": "요청 권한", "agree": "보안 서약", "reason": "신청 사유",
    "current_password": "지금 비밀번호", "new_password": "새 비밀번호",
}
# 주소 자체가 잘못됐을 때
HTTP_MESSAGES = {404: "요청한 주소를 찾을 수 없습니다.", 405: "허용되지 않는 요청 방식입니다."}
# DB 오류 코드별 응답
DB_ERRORS = {
    "ORA-00001": (409, "이미 등록된 정보입니다. 다시 시도해 주십시오."),           # UNIQUE·PK 중복
    "ORA-12899": (400, "입력값이 너무 깁니다. 다시 입력해 주십시오."),                             # 컬럼 크기 초과
    "ORA-02291": (409, "연결된 정보가 없어서 저장할 수 없습니다."),              # FK 부모 없음
    "ORA-02292": (409, "연결된 정보가 있어서 지울 수 없습니다."),                # FK 자식 있음
}
DB_DOWN = (503, "DB에 연결할 수 없습니다. 잠시 후 다시 시도해 주십시오.")
SERVER_ERROR = (500, "서버 오류가 발생했습니다. 잠시 후 다시 시도해 주십시오.")


def _fail(status_code: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"success": False, "data": None, "message": message})


def _app_error(request: Request, exc: AppException):
    return _fail(exc.status_code, exc.message)


def _validation_error(request: Request, exc: RequestValidationError):
    # 사용자가 입력한 값(비밀번호 등)은 응답에 다시 담지 않고, 필드 이름만 알려줌
    labels = []
    for err in exc.errors():
        field = next((p for p in reversed(err["loc"]) if isinstance(p, str) and p != "body"), None)
        label = FIELD_LABELS.get(field, field)
        if label and label not in labels:
            labels.append(label)
    return _fail(422, f"입력값을 확인해 주십시오: {', '.join(labels)}" if labels else "요청 형식이 올바르지 않습니다.")


def _http_error(request: Request, exc: StarletteHTTPException):
    return _fail(exc.status_code, HTTP_MESSAGES.get(exc.status_code, str(exc.detail)))


def _db_error(request: Request, exc: oracledb.Error):
    err = exc.args[0] if exc.args else None
    code = getattr(err, "full_code", "")           # 예: "ORA-00001", "DPY-6005"
    if code in DB_ERRORS:
        return _fail(*DB_ERRORS[code])
    logger.exception("DB 오류 %s", code)            # 원인은 서버 터미널에만
    if isinstance(exc, (oracledb.OperationalError, oracledb.InterfaceError)) or code.startswith("DPY-6"):
        return _fail(*DB_DOWN)
    return _fail(*SERVER_ERROR)


def _unexpected_error(request: Request, exc: Exception):
    logger.exception("예상하지 못한 오류")          # 원인은 서버 터미널에만
    return _fail(*SERVER_ERROR)


def register_exception_handlers(app: FastAPI) -> None:
    """main.py에서 한 번 호출: 모든 오류 처리기 등록"""
    app.add_exception_handler(AppException, _app_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(oracledb.Error, _db_error)
    app.add_exception_handler(Exception, _unexpected_error)