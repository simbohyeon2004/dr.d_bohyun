"""
dto: 모든 API가 같이 쓰는 응답 모양 { success, data, message }
"""

from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    success: bool          # 성공 여부
    data: T | None = None  # 실제 데이터 (없으면 null)
    message: str = ""      # 화면에 보여 줄 안내 문장

    @classmethod
    def ok(cls, data: T | None = None, message: str = "") -> "ApiResponse[T]":
        """성공 응답 만들기: success=True 로 채워서 돌려줌"""
        return cls(success=True, data=data, message=message)
