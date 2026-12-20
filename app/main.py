"""FastAPI application for automatic CAD tank design."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi

from .routers import design_router
from .models.tank import (
    TankSpecification,
    NozzleSpec,
    ManholeSpec,
    TitleBlockConfig,
    DrawingRequest,
)

app = FastAPI(
    title="Tank CAD Designer API",
    description="""
Automatic CAD drawing application for water storage tanks.

## Features
- Generate 3D STEP files from parametric specifications
- Create AS 1100-1992 compliant technical drawings
- Support for various tank configurations:
  - Multiple nozzle types and positions
  - Structural ribs
  - Manholes
  - Mounting holes
- Configurable company title blocks
- Multiple material support (LDPE, Polyethylene, Fibreglass)

## Bot Integration
The `/design/quick` endpoint provides a simplified interface for bot integrations.
""",
    version="1.0.0",
    contact={
        "name": "Tank CAD API",
    },
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(design_router)


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Tank CAD Designer API",
        "version": "1.0.0",
        "docs": "/docs",
        "openapi": "/openapi.json",
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/schema/tank")
async def get_tank_schema():
    """Get the JSON schema for TankSpecification."""
    return TankSpecification.model_json_schema()


@app.get("/schema/drawing-request")
async def get_drawing_request_schema():
    """Get the JSON schema for DrawingRequest."""
    return DrawingRequest.model_json_schema()


@app.get("/example/tank")
async def get_example_tank():
    """Get an example tank specification based on R18200.pdf reference."""
    return {
        "name": "R18200",
        "capacity_litres": 18200,
        "height_mm": 4000,
        "diameter_mm": 3100,
        "wall_thickness_mm": 12,
        "material": "LDPE",
        "rib_count": 7,
        "rib_height_mm": 26,
        "nozzles": [
            {
                "nozzle_type": "THREADED",
                "size_mm": 200,
                "schedule": "SCH40",
                "angle_deg": 45,
                "height_mm": 200,
                "label": "OUTLET",
            },
            {
                "nozzle_type": "THREADED",
                "size_mm": 80,
                "schedule": "SCH40",
                "angle_deg": 45,
                "height_mm": 2150,
                "label": "INLET",
            },
            {
                "nozzle_type": "THREADED",
                "size_mm": 50,
                "schedule": "SCH40",
                "angle_deg": 315,
                "height_mm": 3400,
                "label": "OVERFLOW",
            },
        ],
        "manhole": {"diameter_mm": 476, "position_height_mm": None},
        "mounting_holes": False,
    }


@app.get("/example/drawing-request")
async def get_example_drawing_request():
    """Get an example complete drawing request."""
    tank_example = await get_example_tank()
    return {
        "tank": tank_example,
        "title_block": {
            "company_name": "D & G Berry Consultants Pty. Ltd.",
            "company_acn": "005 870 360",
            "drawn_by": "CAD SYSTEM",
            "checked_by": None,
            "approved_by": None,
        },
        "tolerances": {
            "linear_x": 0.5,
            "linear_xx": 0.025,
            "linear_xxx": 0.01,
            "angular_x": 1.0,
            "angular_xx": 0.5,
            "unspecified_radius_mm": 1.0,
            "unspecified_draft_angle_deg": 1.0,
        },
        "sheet_size": "A3",
        "scale": "1:30",
        "include_section_view": True,
        "include_dimension_table": True,
        "revision": "A",
        "revision_description": "ORIGINAL ISSUE",
        "part_number": None,
        "drawing_number": "R18200",
    }


def custom_openapi():
    """Generate custom OpenAPI schema with examples."""
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi
