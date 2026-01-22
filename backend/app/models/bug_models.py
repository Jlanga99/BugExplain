from pydantic import BaseModel

class BugReport(BaseModel):
    title: str
    body: str
