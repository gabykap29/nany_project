from pydantic import BaseModel

class InsertLists(BaseModel):
    market_id: int
    name: str
class RenameList(BaseModel):
    name: str
    id: int
