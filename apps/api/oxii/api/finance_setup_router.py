from fastapi import APIRouter

from oxii.api.decisions_router import OperationDep, Response
from oxii.modules.foundation.finance_setup import CreateFinancialAccount

router = APIRouter(tags=["finance"])


@router.post("/finance/accounts")
async def create_account(body: CreateFinancialAccount, op: OperationDep) -> Response:
    return await op.run(body)
