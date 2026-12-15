from pydantic import BaseModel

class InsertMarket(BaseModel):
    name: str

class UpdateMarket(BaseModel):
    id: int
    name: str
