from abc import ABC, abstractmethod
from uuid import UUID

from users.schemas import (
    CreateUserRequest,
    UserResponse,
    UpdateUserRequest,
    DeleteUserResponse,
)


class IUserService(ABC):

    @abstractmethod
    async def create_user(
        self,
        request: CreateUserRequest
    ) -> UserResponse:
        pass

    @abstractmethod
    async def get_user(
        self,
        email: str
    ) -> UserResponse:
        pass

    @abstractmethod
    async def list_users(
        self
    ) -> list[UserResponse]:
        pass

    @abstractmethod
    async def update_user_role(
        self,
        user_id: UUID,
        new_role: str,
        current_admin_id: UUID
    ) -> UserResponse:
        pass

    @abstractmethod
    async def update_user_status(
        self,
        user_id: UUID,
        is_active: bool,
        current_admin_id: UUID
    ) -> UserResponse:
        pass

    @abstractmethod
    async def update_user(
        self,
        email: str,
        request: UpdateUserRequest
    ) -> UserResponse:
        pass

    @abstractmethod
    async def delete_user(
        self,
        email: str
    ) -> DeleteUserResponse:
        pass

    @abstractmethod
    async def delete_user_by_id(
        self,
        user_id: UUID,
        current_admin_id: UUID
    ) -> DeleteUserResponse:
        pass
