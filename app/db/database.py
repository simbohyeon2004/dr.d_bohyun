"""
④ db 계층: Oracle 연결 풀과 트랜잭션
- 연결 풀을 만들고 닫습니다.
- transaction(): 연결을 빌려주고, 끝나면 commit / 오류면 rollback 합니다.
- 업무 로직은 넣지 않습니다.
"""

from collections.abc import Iterator
from contextlib import contextmanager

import oracledb

from app import config


# 서버 전체가 같이 쓰는 연결 풀 (init_pool에서 만듦)
_pool: oracledb.ConnectionPool | None = None


def init_pool() -> None:
    """연결 풀 만들기 (서버가 켜질 때 main.py의 lifespan에서 한 번 호출)"""
    global _pool
    if _pool is not None:        
        return
    if not config.DB_PASSWORD:     # 비밀번호가 비어 있으면 알기 쉬운 오류
        raise RuntimeError("DB_PASSWORD가 비어 있습니다. .env 파일을 확인하세요.")  ################## 엥 이멘트가맞누

    _pool = oracledb.create_pool(
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        dsn=config.DB_DSN,
        min=config.DB_POOL_MIN,
        max=config.DB_POOL_MAX,
    )



def close_pool() -> None:
    """연결 풀 닫기 (서버가 꺼질 때 호출)"""
    global _pool
    if _pool is not None:
        _pool.close(force=True)   
        _pool = None


@contextmanager
def transaction() -> Iterator[oracledb.Connection]:
    """트랜잭션 하나 열기. services에서 with transaction() as conn: 으로 사용"""
    if _pool is None:              # 1) 풀이 없으면 만들기
        init_pool()

    conn = _pool.acquire()         # 1) 풀에서 연결 빌리기
    try:
        yield conn                 # 2) 서비스의 with 블록이 여기서 실행됨
        conn.commit()              # 3) 문제없이 끝나면 commit
    except Exception:
        conn.rollback()            # 4) 예외가 나면 rollback
        raise                      #    예외는 다시 던져서 위로 알리기
    finally:
        _pool.release(conn)        # 5) 성공이든 실패든 연결 반납
