from fastapi import APIRouter

from .resume import router as resume_router
from .job import router as job_router
from .llm import router as llm_router
from .export import router as export_router
from .template import router as template_router
from .documents import router as documents_router
from .chat import router as chat_router

api_router = APIRouter()
api_router.include_router(resume_router, prefix="/resumes", tags=["resumes"])
api_router.include_router(job_router, prefix="/jobs", tags=["jobs"])
api_router.include_router(llm_router, prefix="/llm", tags=["llm"])
api_router.include_router(export_router, prefix="/export", tags=["export"])
api_router.include_router(template_router, prefix="/templates", tags=["templates"])
api_router.include_router(documents_router, prefix="/documents", tags=["documents"])
api_router.include_router(chat_router, prefix="/chat", tags=["chat"])
