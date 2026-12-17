from pydantic import BaseModel


class ItemInsert(BaseModel):
    name: str
    list_id: int
    ammount: int = 1
    state: bool = True
    aproximate_price: str = "0"
    actual_price: str | None = None
    description: str | None = None


class ItemUpdate(BaseModel):
    id: int
    name: str
    ammount: int = 1
    aproximate_price: str = "0"
    actual_price: str | None = None
    description: str | None = None

