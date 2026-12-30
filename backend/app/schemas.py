from pydantic import BaseModel, Field

class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=5, max_length=2000)

class GenerateResponse(BaseModel):
    job_id: str
    status: str

class JobResponse(BaseModel):
    job_id: str
    status: str
    error_code: str | None = None
