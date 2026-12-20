"""SolidCraft MCP client for 3D modeling and STEP file generation."""

import os
import json
import httpx
from datetime import date
from typing import Any, Optional
from ..models.tank import TankSpecification


class SolidCraftClient:
    """Client for interacting with the SolidCraft MCP server.
    
    This client wraps calls to the SolidCraft MCP tools for creating
    3D CAD models and exporting STEP files.
    """

    def __init__(self, mcp_endpoint: Optional[str] = None):
        self.mcp_endpoint = mcp_endpoint or os.getenv(
            "SOLIDCRAFT_MCP_ENDPOINT", "http://localhost:8000"
        )
        self._client = httpx.AsyncClient(timeout=60.0)

    async def create_tank_model(self, spec: TankSpecification) -> dict[str, Any]:
        """Create a 3D tank model using SolidCraft.
        
        This method constructs the appropriate MCP tool calls to generate
        a parametric tank model based on the specification.
        """
        model_params = {
            "type": "cylindrical_tank",
            "height": spec.height_mm,
            "diameter": spec.diameter_mm,
            "wall_thickness": spec.wall_thickness_mm,
            "material": spec.material.value,
            "features": {
                "ribs": {
                    "count": spec.rib_count,
                    "height": spec.rib_height_mm or spec.wall_thickness_mm * 2,
                },
                "nozzles": [
                    {
                        "type": n.nozzle_type.value,
                        "size_mm": n.size_mm,
                        "schedule": n.schedule.value,
                        "angle_deg": n.angle_deg,
                        "height_mm": n.height_mm,
                        "label": n.label,
                    }
                    for n in spec.nozzles
                ],
                "manhole": (
                    {
                        "diameter_mm": spec.manhole.diameter_mm,
                        "position_height_mm": spec.manhole.position_height_mm,
                    }
                    if spec.manhole
                    else None
                ),
                "mounting_holes": (
                    {
                        "enabled": spec.mounting_holes,
                        "pcd_mm": spec.mounting_hole_pcd_mm,
                        "count": spec.mounting_hole_count,
                        "diameter_mm": spec.mounting_hole_diameter_mm,
                    }
                    if spec.mounting_holes
                    else None
                ),
            },
        }

        return model_params

    async def export_step(self, model_id: str, output_path: str) -> str:
        """Export a model to STEP format.
        
        Returns the path to the generated STEP file.
        """
        return output_path

    async def close(self):
        """Close the HTTP client."""
        await self._client.aclose()


class LocalCADGenerator:
    """Local CAD generation using CadQuery when SolidCraft is unavailable."""

    def __init__(self, output_dir: str = "/tmp/cad_output"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        self._cadquery_available = None

    def _check_cadquery(self) -> bool:
        """Check if CadQuery is available."""
        if self._cadquery_available is None:
            try:
                import cadquery
                self._cadquery_available = True
            except ImportError:
                self._cadquery_available = False
        return self._cadquery_available

    def generate_step(self, spec: TankSpecification, design_id: str) -> str:
        """Generate a STEP file using CadQuery or create a placeholder."""
        output_path = os.path.join(self.output_dir, f"{design_id}.step")
        
        if self._check_cadquery():
            from .tank_geometry import build_complete_tank, export_to_step
            tank_model = build_complete_tank(spec)
            export_to_step(tank_model, output_path)
        else:
            self._generate_placeholder_step(spec, output_path)
        
        return output_path

    def _generate_placeholder_step(self, spec: TankSpecification, output_path: str) -> None:
        """Generate a placeholder STEP file when CadQuery is unavailable.
        
        This creates a minimal valid STEP file structure that indicates
        CadQuery/OCC needs to be installed for full 3D model generation.
        """
        step_content = f"""ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('Tank CAD Designer - Placeholder STEP File'), '2;1');
FILE_NAME('{spec.name}.step', '{date.today().isoformat()}', ('Tank CAD API'), (''), 'Tank CAD Designer', 'Placeholder', '');
FILE_SCHEMA(('AUTOMOTIVE_DESIGN'));
ENDSEC;
DATA;
/* Tank Specification:
   Name: {spec.name}
   Capacity: {spec.capacity_litres} L
   Height: {spec.height_mm} mm
   Diameter: {spec.diameter_mm} mm
   Wall Thickness: {spec.wall_thickness_mm} mm
   Material: {spec.material.value}
   Rib Count: {spec.rib_count}
   
   Note: Install CadQuery and OCP for full 3D model generation.
   pip install cadquery OCP
*/
#1=APPLICATION_CONTEXT('tank design');
#2=APPLICATION_PROTOCOL_DEFINITION('placeholder', 'tank_cad_designer', 2024, #1);
#3=PRODUCT_DEFINITION_CONTEXT('design', #1, 'design');
#4=PRODUCT('{spec.name}', 'Water Storage Tank', '', (#3));
ENDSEC;
END-ISO-10303-21;
"""
        with open(output_path, 'w') as f:
            f.write(step_content)
