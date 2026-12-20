"""Tests for tank specification models."""

import pytest
from pydantic import ValidationError

from app.models.tank import (
    TankSpecification,
    NozzleSpec,
    NozzleType,
    NozzleSchedule,
    ManholeSpec,
    MaterialType,
    TitleBlockConfig,
    ToleranceSpec,
    DrawingRequest,
)


def test_tank_specification_valid():
    """Test creating a valid tank specification."""
    tank = TankSpecification(
        name="R18200",
        capacity_litres=18200,
        height_mm=4000,
        diameter_mm=3100,
        wall_thickness_mm=12,
        material=MaterialType.LDPE,
        rib_count=7,
    )
    
    assert tank.name == "R18200"
    assert tank.capacity_litres == 18200
    assert tank.height_mm == 4000
    assert tank.diameter_mm == 3100
    assert tank.wall_thickness_mm == 12


def test_tank_specification_with_nozzles():
    """Test tank specification with nozzles."""
    nozzles = [
        NozzleSpec(
            nozzle_type=NozzleType.THREADED,
            size_mm=200,
            height_mm=200,
            angle_deg=45,
            label="OUTLET",
        ),
        NozzleSpec(
            nozzle_type=NozzleType.FLANGED,
            size_mm=100,
            height_mm=2000,
            angle_deg=90,
            label="INLET",
        ),
    ]
    
    tank = TankSpecification(
        name="TEST-TANK",
        capacity_litres=10000,
        height_mm=3000,
        diameter_mm=2500,
        wall_thickness_mm=10,
        nozzles=nozzles,
    )
    
    assert len(tank.nozzles) == 2
    assert tank.nozzles[0].label == "OUTLET"
    assert tank.nozzles[1].nozzle_type == NozzleType.FLANGED


def test_tank_specification_with_manhole():
    """Test tank specification with manhole."""
    tank = TankSpecification(
        name="TEST-TANK",
        capacity_litres=10000,
        height_mm=3000,
        diameter_mm=2500,
        wall_thickness_mm=10,
        manhole=ManholeSpec(diameter_mm=500),
    )
    
    assert tank.manhole is not None
    assert tank.manhole.diameter_mm == 500


def test_tank_specification_invalid_dimensions():
    """Test that invalid dimensions raise validation errors."""
    with pytest.raises(ValidationError):
        TankSpecification(
            name="INVALID",
            capacity_litres=50,
            height_mm=100,
            diameter_mm=100,
            wall_thickness_mm=1,
        )


def test_nozzle_spec_angle_bounds():
    """Test nozzle angle validation."""
    nozzle = NozzleSpec(size_mm=100, height_mm=500, angle_deg=0)
    assert nozzle.angle_deg == 0
    
    nozzle = NozzleSpec(size_mm=100, height_mm=500, angle_deg=359)
    assert nozzle.angle_deg == 359
    
    with pytest.raises(ValidationError):
        NozzleSpec(size_mm=100, height_mm=500, angle_deg=360)


def test_title_block_config():
    """Test title block configuration."""
    config = TitleBlockConfig(
        company_name="Test Company Pty Ltd",
        company_acn="123 456 789",
        drawn_by="John Smith",
    )
    
    assert config.company_name == "Test Company Pty Ltd"
    assert config.company_acn == "123 456 789"


def test_drawing_request():
    """Test complete drawing request."""
    tank = TankSpecification(
        name="R9000L",
        capacity_litres=9000,
        height_mm=2540,
        diameter_mm=2200,
        wall_thickness_mm=10,
        material=MaterialType.POLYETHYLENE,
    )
    
    title_block = TitleBlockConfig(
        company_name="Duraplas Industries Pty Ltd",
        drawn_by="RAY MCLAREN",
    )
    
    request = DrawingRequest(
        tank=tank,
        title_block=title_block,
        scale="1:30",
        revision="02",
    )
    
    assert request.tank.name == "R9000L"
    assert request.title_block.company_name == "Duraplas Industries Pty Ltd"
    assert request.scale == "1:30"


def test_tolerance_spec_defaults():
    """Test tolerance specification defaults."""
    tolerances = ToleranceSpec()
    
    assert tolerances.linear_x == 0.5
    assert tolerances.linear_xx == 0.025
    assert tolerances.angular_x == 1.0
    assert tolerances.unspecified_radius_mm == 1.0
