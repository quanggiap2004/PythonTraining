from fastapi import APIRouter, Depends, status

from app.schemas.company import CompanyRegisterRequest, CompanyRegisterResponse
from app.services.auth_service import AuthService

router = APIRouter()


@router.post("/register", response_model=CompanyRegisterResponse, status_code=status.HTTP_201_CREATED)
async def register_company(
    request: CompanyRegisterRequest,
    service: AuthService = Depends(AuthService),
):
    return await service.register_company(request)
