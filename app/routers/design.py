"""Design API router for tank CAD generation."""

import os
import uuid
from typing import Dict, Any
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, StreamingResponse
from io import BytesIO

from ..models.tank import (
    DrawingRequest,
    DesignResponse,
    DesignStatus,
    TankSpecification,
    TitleBlockConfig,
)
from ..services.drawing_generator import generate_drawing
from ..services.solidcraft_client import LocalCADGenerator

router = APIRouter(prefix="/design", tags=["design"])

designs: Dict[str, Dict[str, Any]] = {}

OUTPUT_DIR = os.getenv("CAD_OUTPUT_DIR", "/tmp/cad_output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

cad_generator = LocalCADGenerator(OUTPUT_DIR)


def process_design(design_id: str, request: DrawingRequest):
    """Background task to process the design."""
    try:
        designs[design_id]["status"] = "processing"

        step_path = cad_generator.generate_step(request.tank, design_id)
        designs[design_id]["step_path"] = step_path
        designs[design_id]["step_file_ready"] = True

        pdf_data = generate_drawing(request)
        pdf_path = os.path.join(OUTPUT_DIR, f"{design_id}.pdf")
        with open(pdf_path, "wb") as f:
            f.write(pdf_data)
        designs[design_id]["pdf_path"] = pdf_path
        designs[design_id]["drawing_ready"] = True

        designs[design_id]["status"] = "completed"

    except Exception as e:
        designs[design_id]["status"] = "failed"
        designs[design_id]["error"] = str(e)


@router.post("", response_model=DesignResponse)
async def create_design(request: DrawingRequest, background_tasks: BackgroundTasks):
    """Create a new tank design from specifications.
    
    Accepts a complete DrawingRequest with tank parameters, title block
    configuration, and drawing options. Returns a design ID that can be
    used to retrieve the STEP file and PDF drawing.
    """
    design_id = str(uuid.uuid4())[:8]

    designs[design_id] = {
        "request": request.model_dump(),
        "status": "queued",
        "step_file_ready": False,
        "drawing_ready": False,
        "step_path": None,
        "pdf_path": None,
        "error": None,
    }

    background_tasks.add_task(process_design, design_id, request)

    return DesignResponse(
        design_id=design_id,
        status="queued",
        message=f"Design {design_id} queued for processing",
    )


@router.post("/quick", response_model=DesignResponse)
async def create_quick_design(
    tank: TankSpecification,
    company_name: str = "Tank Designs Pty Ltd",
    background_tasks: BackgroundTasks = None,
):
    """Quick design endpoint with minimal configuration.
    
    Accepts just a TankSpecification and uses default title block settings.
    Useful for bot integrations that need a simple interface.
    """
    request = DrawingRequest(
        tank=tank,
        title_block=TitleBlockConfig(company_name=company_name),
    )

    return await create_design(request, background_tasks)


@router.get("/{design_id}/status", response_model=DesignStatus)
async def get_design_status(design_id: str):
    """Get the status of a design job."""
    if design_id not in designs:
        raise HTTPException(status_code=404, detail="Design not found")

    design = designs[design_id]
    return DesignStatus(
        design_id=design_id,
        status=design["status"],
        step_file_ready=design["step_file_ready"],
        drawing_ready=design["drawing_ready"],
        error=design.get("error"),
    )


@router.get("/{design_id}/step")
async def download_step(design_id: str):
    """Download the STEP file for a design."""
    if design_id not in designs:
        raise HTTPException(status_code=404, detail="Design not found")

    design = designs[design_id]

    if not design["step_file_ready"]:
        raise HTTPException(status_code=400, detail="STEP file not ready")

    step_path = design["step_path"]
    if not os.path.exists(step_path):
        raise HTTPException(status_code=500, detail="STEP file not found on disk")

    return FileResponse(
        step_path,
        media_type="application/step",
        filename=f"{design_id}.step",
    )


@router.get("/{design_id}/drawing")
async def download_drawing(design_id: str):
    """Download the PDF drawing for a design."""
    if design_id not in designs:
        raise HTTPException(status_code=404, detail="Design not found")

    design = designs[design_id]

    if not design["drawing_ready"]:
        raise HTTPException(status_code=400, detail="Drawing not ready")

    pdf_path = design["pdf_path"]
    if not os.path.exists(pdf_path):
        raise HTTPException(status_code=500, detail="PDF file not found on disk")

    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=f"{design_id}.pdf",
    )


@router.get("/{design_id}")
async def get_design(design_id: str):
    """Get the full design details including the original request."""
    if design_id not in designs:
        raise HTTPException(status_code=404, detail="Design not found")

    design = designs[design_id]
    return {
        "design_id": design_id,
        "status": design["status"],
        "step_file_ready": design["step_file_ready"],
        "drawing_ready": design["drawing_ready"],
        "request": design["request"],
        "error": design.get("error"),
    }


@router.delete("/{design_id}")
async def delete_design(design_id: str):
    """Delete a design and its associated files."""
    if design_id not in designs:
        raise HTTPException(status_code=404, detail="Design not found")

    design = designs[design_id]

    if design["step_path"] and os.path.exists(design["step_path"]):
        os.remove(design["step_path"])

    if design["pdf_path"] and os.path.exists(design["pdf_path"]):
        os.remove(design["pdf_path"])

    del designs[design_id]

    return {"message": f"Design {design_id} deleted"}


@router.get("")
async def list_designs():
    """List all designs and their statuses."""
    return [
        {
            "design_id": design_id,
            "status": design["status"],
            "tank_name": design["request"]["tank"]["name"],
            "step_file_ready": design["step_file_ready"],
            "drawing_ready": design["drawing_ready"],
        }
        for design_id, design in designs.items()
    ]
