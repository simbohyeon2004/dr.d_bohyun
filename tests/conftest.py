"""
테스트 공통 준비 (pytest가 자동으로 읽음)
- 실제 팀 DB를 씀 → 규완님 PC가 켜져 있어야 함
- 테스트 회원은 군번 '99-0000'으로 시작. 테스트 전후로 자동 삭제
"""

import pytest
from fastapi.testclient import TestClient

from app.db.database import transaction
from app.main import app
from app.utils import token_store

TEST_SERVICE_NO = "99-00000001"
PASSWORD = "drdrone!23"


def _delete_test_members() -> None:
    """테스트 회원만 지우기 (실제 회원과 겹치지 않게 '99-0000'으로 시작하는 군번만)"""
    with transaction() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM member WHERE service_no LIKE '99-0000%'")


def member_data(**changes) -> dict:
    """회원가입 요청 기본값. 바꾸고 싶은 값만 넘기면 됨: member_data(rank='중위')"""
    data = {
        "service_no": TEST_SERVICE_NO, "password": PASSWORD, "name": "테스트",
        "rank": "1LT", "unit": "테스트부대", "role": "OPERATOR", "agree": True,
    }
    return {**data, **changes}


@pytest.fixture(scope="session")
def client():
    """테스트용 클라이언트: 서버를 따로 켜지 않고 요청을 보냄 (연결 풀 열기·닫기 포함)"""
    with TestClient(app) as c:
        yield c
    # 마지막 정리는 풀이 닫힌 뒤라 여기서 다시 열림 → 끝나고 한 번 더 지움
    _delete_test_members()


@pytest.fixture(autouse=True)
def clean(client):
    """매 테스트 전에 테스트 회원과 토큰 기록을 비움 → 테스트끼리 서로 영향 없음"""
    _delete_test_members()
    token_store.clear_all_tokens()
    yield


@pytest.fixture
def member(client) -> dict:
    """가입까지 마친 테스트 회원"""
    res = client.post("/api/members", json=member_data())
    assert res.status_code == 201, res.text
    return res.json()["data"]


@pytest.fixture
def token(client, member) -> str:
    """위 회원으로 로그인해서 받은 토큰"""
    res = client.post("/api/members/login", json={"service_no": TEST_SERVICE_NO, "password": PASSWORD})
    assert res.status_code == 200, res.text
    return res.json()["data"]["access_token"]


@pytest.fixture
def auth(token) -> dict:
    """토큰을 붙인 요청 헤더 (Swagger의 Authorize와 같은 역할)"""
    return {"Authorization": f"Bearer {token}"}