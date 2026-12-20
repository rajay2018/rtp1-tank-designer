"""Tests for the drawing generator."""

import pytest
from io import BytesIO
from PyPDF2 import PdfReader

from app.models.tank import (
    TankSpecification,
    NozzleSpec,
    ManholeSpec,
    TitleBlockConfig,
    ToleranceSpec,
    DrawingRequest,
    MaterialType,
)
from app.services.drawing_generator import generate_drawing, AS1100DrawingGenerator


@pytest.fixture
def sample_tank():
    """Create a sample tank specification."""
    return TankSpecification(
        name="R18200",
        capacity_litres=18200,
        height_mm=4000,
        diameter_mm=3100,
        wall_thickness_mm=12,
        material=MaterialType.LDPE,
        rib_count=7,
        nozzles=[
            NozzleSpec(
                size_mm=200,
                height_mm=200,
                angle_deg=45,
                label="OUTLET",
            ),
            NozzleSpec(
                size_mm=80,
                height_mm=2150,
                angle_deg=45,
                label="INLET",
            ),
        ],
        manhole=ManholeSpec(diameter_mm=476),
    )


@pytest.fixture
def sample_title_block():
    """Create a sample title block configuration."""
    return TitleBlockConfig(
        company_name="D & G Berry Consultants Pty. Ltd.",
        company_acn="005 870 360",
        drawn_by="CAD SYSTEM",
    )


@pytest.fixture
def sample_drawing_request(sample_tank, sample_title_block):
    """Create a sample drawing request."""
    return DrawingRequest(
        tank=sample_tank,
        title_block=sample_title_block,
        scale="1:30",
        include_section_view=True,
        include_dimension_table=True,
    )


def test_generate_drawing_produces_pdf(sample_drawing_request):
    """Test that generate_drawing produces valid PDF bytes."""
    pdf_bytes = generate_drawing(sample_drawing_request)
    
    assert pdf_bytes is not None
    assert len(pdf_bytes) > 0
    assert pdf_bytes[:4] == b"%PDF"


def test_pdf_has_one_page(sample_drawing_request):
    """Test that the generated PDF has exactly one page."""
    pdf_bytes = generate_drawing(sample_drawing_request)
    reader = PdfReader(BytesIO(pdf_bytes))
    
    assert len(reader.pages) == 1


def test_generator_scale_parsing():
    """Test scale string parsing."""
    request = DrawingRequest(
        tank=TankSpecification(
            name="TEST",
            capacity_litres=1000,
            height_mm=1000,
            diameter_mm=1000,
            wall_thickness_mm=10,
        ),
        title_block=TitleBlockConfig(company_name="Test"),
        scale="1:20",
    )
    
    generator = AS1100DrawingGenerator(request)
    assert generator.scale_factor == 0.05
    
    request.scale = "1:50"
    generator = AS1100DrawingGenerator(request)
    assert generator.scale_factor == 0.02


def test_drawing_without_section_view(sample_tank, sample_title_block):
    """Test generating drawing without section view."""
    request = DrawingRequest(
        tank=sample_tank,
        title_block=sample_title_block,
        include_section_view=False,
    )
    
    pdf_bytes = generate_drawing(request)
    assert pdf_bytes is not None
    assert len(pdf_bytes) > 0


def test_drawing_without_dimension_table(sample_tank, sample_title_block):
    """Test generating drawing without dimension table."""
    request = DrawingRequest(
        tank=sample_tank,
        title_block=sample_title_block,
        include_dimension_table=False,
    )
    
    pdf_bytes = generate_drawing(request)
    assert pdf_bytes is not None
    assert len(pdf_bytes) > 0
