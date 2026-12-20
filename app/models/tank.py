"""Tank specification models following AS 1100-1992 standards."""

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class MaterialType(str, Enum):
    LDPE = "LDPE"
    POLYETHYLENE = "POLYETHYLENE"
    FIBREGLASS = "FIBREGLASS"


class NozzleType(str, Enum):
    FLANGED = "FLANGED"
    THREADED = "THREADED"


class NozzleSchedule(str, Enum):
    SCH40 = "SCH40"
    SCH80 = "SCH80"
    SCH160 = "SCH160"


class NozzleSpec(BaseModel):
    """Specification for a single nozzle on the tank."""

    nozzle_type: NozzleType = Field(default=NozzleType.THREADED)
    size_mm: float = Field(..., description="Nozzle diameter in mm", ge=20, le=300)
    schedule: NozzleSchedule = Field(default=NozzleSchedule.SCH40)
    angle_deg: float = Field(
        default=0, description="Angular position around tank (0-360)", ge=0, lt=360
    )
    height_mm: float = Field(..., description="Height from tank base in mm", ge=0)
    label: Optional[str] = Field(
        default=None, description="Label for drawing (e.g., 'INLET', 'OUTLET')"
    )


class ManholeSpec(BaseModel):
    """Specification for tank manhole."""

    diameter_mm: float = Field(
        default=450, description="Manhole diameter in mm", ge=300, le=800
    )
    position_height_mm: Optional[float] = Field(
        default=None, description="Height from base, None = top of tank"
    )


class TitleBlockConfig(BaseModel):
    """Configuration for drawing title block."""

    company_name: str = Field(..., description="Company name for title block")
    company_acn: Optional[str] = Field(default=None, description="Company ACN number")
    drawn_by: str = Field(default="CAD SYSTEM", description="Drafter name")
    checked_by: Optional[str] = Field(default=None)
    approved_by: Optional[str] = Field(default=None)
    confidentiality_notice: Optional[str] = Field(
        default="THIS DRAWING REMAINS THE PROPERTY OF {company_name} AND MAY NOT BE COPIED, REPRODUCED OR MODIFIED IN WHOLE OR PART WITHOUT PRIOR WRITTEN PERMISSION."
    )


class ToleranceSpec(BaseModel):
    """Tolerance specifications for drawings."""

    linear_x: float = Field(default=0.5, description="Linear tolerance ±X")
    linear_xx: float = Field(default=0.025, description="Linear tolerance ±X.X")
    linear_xxx: float = Field(default=0.01, description="Linear tolerance ±X.XX")
    angular_x: float = Field(default=1.0, description="Angular tolerance ±X°")
    angular_xx: float = Field(default=0.5, description="Angular tolerance ±X.X°")
    unspecified_radius_mm: float = Field(
        default=1.0, description="Default radius for unspecified corners"
    )
    unspecified_draft_angle_deg: float = Field(
        default=1.0, description="Default draft angle"
    )


class TankSpecification(BaseModel):
    """Complete specification for a water storage tank."""

    name: str = Field(..., description="Tank model name/identifier")
    capacity_litres: float = Field(
        ..., description="Tank capacity in litres", ge=100, le=100000
    )

    height_mm: float = Field(..., description="Tank height in mm", ge=500, le=10000)
    diameter_mm: float = Field(
        ..., description="Tank outer diameter in mm", ge=500, le=5000
    )
    wall_thickness_mm: float = Field(
        ..., description="Wall thickness in mm", ge=3, le=50
    )

    material: MaterialType = Field(default=MaterialType.POLYETHYLENE)

    rib_count: int = Field(default=0, description="Number of structural ribs", ge=0, le=20)
    rib_height_mm: Optional[float] = Field(
        default=None, description="Rib protrusion height"
    )

    nozzles: list[NozzleSpec] = Field(default_factory=list)
    manhole: Optional[ManholeSpec] = Field(default=None)

    base_thickness_mm: Optional[float] = Field(
        default=None, description="Base thickness if different from wall"
    )
    top_thickness_mm: Optional[float] = Field(
        default=None, description="Top thickness if different from wall"
    )

    mounting_holes: bool = Field(default=False, description="Include mounting holes")
    mounting_hole_pcd_mm: Optional[float] = Field(
        default=None, description="Pitch circle diameter for mounting holes"
    )
    mounting_hole_count: int = Field(default=4, description="Number of mounting holes")
    mounting_hole_diameter_mm: float = Field(
        default=12, description="Mounting hole diameter"
    )

    @field_validator("base_thickness_mm", "top_thickness_mm", mode="before")
    @classmethod
    def default_to_wall_thickness(cls, v, info):
        return v


class DrawingRequest(BaseModel):
    """Request for generating a technical drawing."""

    tank: TankSpecification
    title_block: TitleBlockConfig
    tolerances: ToleranceSpec = Field(default_factory=ToleranceSpec)

    sheet_size: str = Field(default="A3", description="Sheet size (A3, A4, etc.)")
    scale: str = Field(default="1:20", description="Drawing scale")
    include_section_view: bool = Field(default=True)
    include_dimension_table: bool = Field(default=True)
    revision: str = Field(default="A")
    revision_description: str = Field(default="ORIGINAL ISSUE")
    part_number: Optional[str] = Field(default=None)
    drawing_number: Optional[str] = Field(default=None)


class DesignResponse(BaseModel):
    """Response from design creation."""

    design_id: str
    status: str
    message: str


class DesignStatus(BaseModel):
    """Status of a design job."""

    design_id: str
    status: str
    step_file_ready: bool = False
    drawing_ready: bool = False
    error: Optional[str] = None
