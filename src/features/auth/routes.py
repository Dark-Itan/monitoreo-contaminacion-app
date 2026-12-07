"""Endpoints de autenticacion. Solo transporte HTTP: la logica vive en AuthService."""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Body, Depends, Request, status

from src.features.auth.application.schemas import (
    LoginRequest,
    LoginResponse,
    LogoutResponse,
    RegisterRequest,
    RegisterResponse,
    UserResponse,
    UserUpdateRequest,
)
from src.features.auth.application.services import AuthService
from src.features.auth.dependencies import (
    get_auth_service,
    get_current_user,
    require_roles,
)
from src.features.auth.domain.entities import Role, User
from src.core.rate_limit import limiter

router = APIRouter(prefix="/auth", tags=["Auth"])

admin_only = require_roles(Role.ADMIN)


@router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
    summary="Iniciar sesion",
)
@limiter.limit("5/minute")
def login(
    request: Request,
    payload: LoginRequest = Body(...),
    service: AuthService = Depends(get_auth_service),
) -> LoginResponse:
    token, user = service.login(str(payload.email), payload.password)
    return LoginResponse(
        access_token=token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar usuario (solo admin)",
    dependencies=[Depends(admin_only)],
)
def register(
    payload: RegisterRequest,
    service: AuthService = Depends(get_auth_service),
) -> RegisterResponse:
    user = service.register(
        email=str(payload.email),
        password=payload.password,
        full_name=payload.full_name,
        role=payload.role,
    )
    return RegisterResponse(id=user.id, email=user.email, role=user.role)


@router.get(
    "/users",
    response_model=list[UserResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar usuarios (solo admin)",
)
def list_users(
    service: AuthService = Depends(get_auth_service),
    _: User = Depends(admin_only),
) -> list[UserResponse]:
    return [
        UserResponse.model_validate(user) for user in service.list_users()
    ]


@router.patch(
    "/users/{user_id}",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar rol o estado de un usuario (solo admin)",
)
def update_user(
    user_id: UUID,
    payload: UserUpdateRequest,
    service: AuthService = Depends(get_auth_service),
    current_user: User = Depends(admin_only),
) -> UserResponse:
    updated = service.update_user(
        user_id,
        role=payload.role,
        is_active=payload.is_active,
        actor_id=current_user.id,
    )
    return UserResponse.model_validate(updated)


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Usuario autenticado",
)
def me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.post(
    "/logout",
    response_model=LogoutResponse,
    status_code=status.HTTP_200_OK,
    summary="Cerrar sesion (JWT stateless)",
)
def logout(_: User = Depends(get_current_user)) -> LogoutResponse:
    # El JWT es stateless: el cliente debe descartar el token.
    return LogoutResponse(message="Sesion cerrada correctamente")
