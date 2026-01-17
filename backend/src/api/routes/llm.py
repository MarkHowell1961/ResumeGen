from fastapi import APIRouter, HTTPException, Query
import logging
import traceback

from ...models import (
    LLMProvider,
    LLMStatus,
    ModelInfo,
    GenerationRequest,
    GenerationResponse,
    IterationRequest,
    IterationResponse,
)
from ...storage.database import get_db
from ...storage.repositories.resume_repo import ResumeRepository
from ...storage.repositories.job_repo import JobRepository
from ...storage.repositories.document_repo import DocumentRepository
from ...core.llm import (
    get_provider,
    get_available_providers,
    LLMError,
    LLMConfigurationError,
)
from ...core.generator import engine

logger = logging.getLogger(__name__)

router = APIRouter()


async def get_resume_repo() -> ResumeRepository:
    """Get a resume repository instance."""
    db = await get_db()
    return ResumeRepository(db)


async def get_job_repo() -> JobRepository:
    """Get a job repository instance."""
    db = await get_db()
    return JobRepository(db)


async def get_document_repo() -> DocumentRepository:
    """Get a document repository instance."""
    db = await get_db()
    return DocumentRepository(db)


@router.get("/providers", response_model=list[LLMStatus])
async def list_providers():
    """List all available LLM providers and their status."""
    providers_info = await get_available_providers()

    result = []
    for info in providers_info:
        provider_enum = LLMProvider(info["id"])
        try:
            provider = get_provider(info["id"])
            models = await provider.list_models() if info["available"] else []
            result.append(
                LLMStatus(
                    provider=provider_enum,
                    available=info["available"],
                    models=models,
                    error=None if info["available"] else "Provider not configured",
                )
            )
        except LLMError as e:
            result.append(
                LLMStatus(
                    provider=provider_enum,
                    available=False,
                    models=[],
                    error=str(e),
                )
            )

    return result


@router.get("/providers/{provider}/models", response_model=list[ModelInfo])
async def list_models(provider: LLMProvider):
    """List available models for a specific provider."""
    try:
        llm_provider = get_provider(provider)
        models = await llm_provider.list_models()
        return models
    except LLMConfigurationError as e:
        # Return default models even if not configured
        llm_provider = get_provider(provider)
        return await llm_provider.list_models()
    except LLMError as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/providers/{provider}/available")
async def check_provider_available(provider: LLMProvider):
    """Check if a specific provider is available."""
    try:
        llm_provider = get_provider(provider)
        available = await llm_provider.is_available()
        return {
            "provider": provider.value,
            "available": available,
            "display_name": llm_provider.display_name,
        }
    except LLMError as e:
        return {
            "provider": provider.value,
            "available": False,
            "error": str(e),
        }


@router.post("/generate", response_model=GenerationResponse)
async def generate_variants(request: GenerationRequest):
    """Generate tailored resume variants for a job."""
    try:
        resume_repo = await get_resume_repo()
        job_repo = await get_job_repo()
        document_repo = await get_document_repo()

        master_resume = await resume_repo.get_by_id(request.master_resume_id)
        if not master_resume:
            raise HTTPException(
                status_code=404,
                detail=f"Master resume '{request.master_resume_id}' not found",
            )

        job = await job_repo.get_by_id(request.job_id)
        if not job:
            raise HTTPException(
                status_code=404,
                detail=f"Job '{request.job_id}' not found",
            )

        document_contents: list[dict] = []
        if request.document_ids:
            documents = await document_repo.list_by_ids(request.document_ids)
            for doc in documents:
                document_contents.append(
                    {
                        "id": doc.id,
                        "name": doc.name,
                        "type": doc.document_type.value,
                        "content": doc.content or "",
                        "summary": doc.summary,
                    }
                )

        response = await engine.generate_variants(
            master_resume=master_resume,
            job=job,
            llm_provider=request.llm_provider,
            model=request.model,
            num_variants=request.num_variants,
            temperature=request.temperature,
            document_contents=document_contents,
        )

        # Save generated variants to database for later retrieval
        for variant in response.variants:
            await resume_repo.save_variant(variant.resume)

        return response

    except HTTPException:
        raise
    except LLMError as e:
        logger.error(f"LLM Error in generate_variants: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"LLM Error: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error in generate_variants: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")


@router.post("/iterate", response_model=IterationResponse)
async def iterate_variant(request: IterationRequest):
    """Iterate on a selected variant based on user instruction."""
    try:
        resume_repo = await get_resume_repo()

        current_resume = await resume_repo.get_by_id(request.variant_id)
        if not current_resume:
            raise HTTPException(
                status_code=404,
                detail=f"Variant '{request.variant_id}' not found",
            )

        response = await engine.iterate_variant(
            current_resume=current_resume,
            instruction=request.instruction,
            llm_provider=request.llm_provider,
            model=request.model,
        )

        return response

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/test")
async def test_llm(
    provider: LLMProvider = Query(...),
    model: str = Query(...),
    prompt: str = Query(default="Say hello in exactly 5 words."),
):
    """Test an LLM provider with a simple prompt."""
    try:
        llm_provider = get_provider(provider)

        if not await llm_provider.is_available():
            raise HTTPException(
                status_code=400,
                detail=f"Provider {provider.value} is not available",
            )

        response = await llm_provider.generate(
            prompt=prompt,
            model=model,
            max_tokens=100,
        )

        return {
            "provider": provider.value,
            "model": model,
            "prompt": prompt,
            "response": response,
        }
    except LLMError as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status")
async def llm_status():
    """Check overall LLM system status."""
    providers_info = await get_available_providers()

    status = {}
    for info in providers_info:
        if info["available"]:
            status[info["id"]] = "available"
        else:
            status[info["id"]] = "not_configured"

    # Determine overall status
    any_available = any(info["available"] for info in providers_info)

    return {
        "status": "operational" if any_available else "degraded",
        "providers": status,
        "available_count": sum(1 for info in providers_info if info["available"]),
    }
