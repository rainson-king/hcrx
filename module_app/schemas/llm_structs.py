from typing import Optional
from pydantic import BaseModel, Field

class FCExtraction(BaseModel):
    companyName: Optional[str] = None
    companyIndustry: Optional[str] = None
    moneyNeed: Optional[str] = None
    companyDebt: Optional[str] = None
    legalPersonDebt: Optional[str] = None
    urgency: Optional[str] = None
    mortgageableAssets: Optional[str] = None
    userCooperation: Optional[bool] = None
    urgency_state: bool = Field(default=False)
    next_question: str = Field(default="")


__all__ = [
    "FCExtraction",
]

