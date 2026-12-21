"""
③ dao 계층: DRONE_MEMBER 테이블 SQL 실행
- SQL만 실행합니다. 판단(업무 규칙), commit·rollback은 하지 않습니다.
- 연결(conn)은 services가 transaction()으로 열어서 넘겨줍니다.
- 값은 꼭 바인드 변수(:member_id 등)로 넘기기 (문자열을 이어 붙이지 않기)
"""

import oracledb

from app.models.member import MemberVO


# 조회할 때 쓰는 컬럼 목록 (실제 컬럼 → MemberVO 이름으로 별칭)
_SELECT_COLUMNS = """
    member_id, service_no, password_hash, name,
    rank_cd AS rank, unit, role_cd AS role, status,
    NVL(fail_cnt, 0) AS fail_count, last_login_at, created_at
    -- , updated_at                       -- TODO: MEMBER에 UPDATED_AT 추가되면 주석 제거
"""
#####################################################################################################################


def _fetch_one_vo(cur: oracledb.Cursor) -> MemberVO | None:
    """(도우미) 조회 결과 한 행을 MemberVO로 바꾸기. 결과가 없으면 None"""
    row = cur.fetchone()
    if row is None:
        return None
    cols = [d[0].lower() for d in cur.description]   # 'RANK' → 'rank'
    return MemberVO(**dict(zip(cols, row)))


def find_by_id(conn: oracledb.Connection, member_id: int) -> MemberVO | None:
    """회원 번호로 단건 조회. 없으면 None"""
    with conn.cursor() as cur:
        cur.execute(f"SELECT {_SELECT_COLUMNS} FROM member WHERE member_id = :member_id",
                    member_id=member_id)
        return _fetch_one_vo(cur)


def find_by_service_no(conn: oracledb.Connection, service_no: str, for_update: bool = False) -> MemberVO | None:
    """군번으로 단건 조회. 없으면 None (for_update=True면 트랜잭션이 끝날 때까지 그 행을 잠금)"""
    sql = f"SELECT {_SELECT_COLUMNS} FROM member WHERE service_no = :service_no"
    if for_update:
        sql += " FOR UPDATE"
    with conn.cursor() as cur:
        cur.execute(sql, service_no=service_no)
        return _fetch_one_vo(cur)

def insert(conn: oracledb.Connection, vo: MemberVO) -> int:
    """회원 한 명 저장. 새로 만들어진 MEMBER_ID를 돌려줌"""
    with conn.cursor() as cur:
        # TODO(월요일): IDENTITY 적용 후 아래 2줄 삭제, INSERT에서 member_id 빼고 RETURNING으로 받기
        cur.execute("SELECT NVL(MAX(member_id), 0) + 1 FROM member")
        new_id = cur.fetchone()[0]

        cur.execute("""
            INSERT INTO member (member_id, service_no, password_hash, name, rank_cd,
                                unit, role_cd, status, fail_cnt, created_at
                                -- , agreed_at        -- TODO(회의 후): 서약 동의 시각 컬럼 추가되면 주석 제거
                                )
            VALUES (:member_id, :service_no, :password_hash, :name, :rank,
                    :unit, :role, :status, :fail_count, SYSTIMESTAMP
                    -- , SYSTIMESTAMP                 -- TODO(회의 후): 위 줄과 같이 주석 제거
                    )
        """, member_id=new_id, service_no=vo.service_no, password_hash=vo.password_hash,
             name=vo.name, rank=vo.rank, unit=vo.unit, role=vo.role,
             status=vo.status, fail_count=vo.fail_count)
        return new_id

#####################################################################################################################
def update_info(conn: oracledb.Connection, member_id: int, name: str, rank: str, unit: str) -> int:
    """이름·계급·소속 수정. 바뀐 행 수를 돌려줌 (0이면 없는 회원)"""
    with conn.cursor() as cur:
        cur.execute("""
            UPDATE member
            SET name = :name, rank_cd = :rank, unit = :unit
                -- , updated_at = SYSTIMESTAMP   -- TODO: UPDATED_AT 추가되면 주석 제거            
            WHERE member_id = :member_id
        """, name=name, rank=rank, unit=unit, member_id=member_id)
        return cur.rowcount
#####################################################################################################################


#####################################################################################################################
def update_password(conn: oracledb.Connection, member_id: int, password_hash: str) -> int:
    """비밀번호 해시 수정. 바뀐 행 수를 돌려줌"""
    with conn.cursor() as cur:
        cur.execute("""
            UPDATE member
            SET password_hash = :password_hash
                -- , updated_at = SYSTIMESTAMP   -- TODO: UPDATED_AT 추가되면 주석 제거            
            WHERE member_id = :member_id
        """, password_hash=password_hash, member_id=member_id)
        return cur.rowcount
#####################################################################################################################


def update_login_state(
    conn: oracledb.Connection,
    member_id: int,
    fail_count: int,
    status: str,
    record_login_time: bool = False,
) -> int:
    """로그인 결과 저장: FAIL_CNT, STATUS 수정 (+ 성공이면 LAST_LOGIN_AT). 바뀐 행 수를 돌려줌"""
    sql = "UPDATE member SET fail_cnt = :fail_count, status = :status"
    if record_login_time:
        sql += ", last_login_at = SYSTIMESTAMP"
    sql += " WHERE member_id = :member_id"

    with conn.cursor() as cur:
        cur.execute(sql, fail_count=fail_count, status=status, member_id=member_id)
        return cur.rowcount
