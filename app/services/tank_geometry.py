"""Parametric tank geometry generation using CadQuery."""

import math
from typing import Optional
import cadquery as cq
from ..models.tank import TankSpecification, NozzleSpec


def create_tank_shell(spec: TankSpecification) -> cq.Workplane:
    """Create the main cylindrical tank shell."""
    outer_radius = spec.diameter_mm / 2
    inner_radius = outer_radius - spec.wall_thickness_mm

    shell = (
        cq.Workplane("XY")
        .cylinder(spec.height_mm, outer_radius)
        .faces(">Z")
        .workplane()
        .cylinder(spec.height_mm, inner_radius, combine="cut")
    )

    return shell


def create_tank_base(spec: TankSpecification) -> cq.Workplane:
    """Create the tank base plate."""
    outer_radius = spec.diameter_mm / 2
    base_thickness = spec.base_thickness_mm or spec.wall_thickness_mm

    base = cq.Workplane("XY").cylinder(base_thickness, outer_radius)

    return base


def create_tank_top(spec: TankSpecification) -> cq.Workplane:
    """Create the tank top with optional dome."""
    outer_radius = spec.diameter_mm / 2
    top_thickness = spec.top_thickness_mm or spec.wall_thickness_mm

    top = (
        cq.Workplane("XY")
        .workplane(offset=spec.height_mm)
        .cylinder(top_thickness, outer_radius)
    )

    return top


def create_ribs(spec: TankSpecification) -> Optional[cq.Workplane]:
    """Create structural ribs around the tank."""
    if spec.rib_count <= 0:
        return None

    outer_radius = spec.diameter_mm / 2
    rib_height = spec.rib_height_mm or (spec.wall_thickness_mm * 2)

    rib_spacing = spec.height_mm / (spec.rib_count + 1)

    ribs = None
    for i in range(1, spec.rib_count + 1):
        z_pos = rib_spacing * i

        rib = (
            cq.Workplane("XY")
            .workplane(offset=z_pos)
            .circle(outer_radius + rib_height)
            .circle(outer_radius)
            .extrude(rib_height / 2)
        )

        if ribs is None:
            ribs = rib
        else:
            ribs = ribs.union(rib)

    return ribs


def create_nozzle(nozzle: NozzleSpec, tank_spec: TankSpecification) -> cq.Workplane:
    """Create a single nozzle on the tank wall."""
    outer_radius = tank_spec.diameter_mm / 2
    nozzle_length = tank_spec.wall_thickness_mm * 3

    angle_rad = math.radians(nozzle.angle_deg)
    x_pos = outer_radius * math.cos(angle_rad)
    y_pos = outer_radius * math.sin(angle_rad)
    z_pos = nozzle.height_mm

    nozzle_body = (
        cq.Workplane("XY")
        .workplane(offset=z_pos)
        .center(x_pos, y_pos)
        .cylinder(nozzle_length, nozzle.size_mm / 2)
    )

    return nozzle_body


def create_nozzle_hole(
    nozzle: NozzleSpec, tank_spec: TankSpecification
) -> cq.Workplane:
    """Create a hole in the tank wall for a nozzle."""
    outer_radius = tank_spec.diameter_mm / 2
    hole_depth = tank_spec.wall_thickness_mm * 2

    angle_rad = math.radians(nozzle.angle_deg)
    x_pos = (outer_radius - hole_depth / 2) * math.cos(angle_rad)
    y_pos = (outer_radius - hole_depth / 2) * math.sin(angle_rad)
    z_pos = nozzle.height_mm

    hole = (
        cq.Workplane("XY")
        .workplane(offset=z_pos)
        .center(x_pos, y_pos)
        .cylinder(hole_depth, nozzle.size_mm / 2 * 0.9)
    )

    return hole


def create_manhole(spec: TankSpecification) -> Optional[cq.Workplane]:
    """Create the manhole on top of the tank."""
    if spec.manhole is None:
        return None

    manhole_radius = spec.manhole.diameter_mm / 2
    collar_height = 50
    z_pos = spec.height_mm

    manhole = (
        cq.Workplane("XY")
        .workplane(offset=z_pos)
        .cylinder(collar_height, manhole_radius + 20)
    )

    return manhole


def create_manhole_hole(spec: TankSpecification) -> Optional[cq.Workplane]:
    """Create the manhole opening."""
    if spec.manhole is None:
        return None

    manhole_radius = spec.manhole.diameter_mm / 2
    top_thickness = spec.top_thickness_mm or spec.wall_thickness_mm
    z_pos = spec.height_mm

    hole = (
        cq.Workplane("XY")
        .workplane(offset=z_pos - top_thickness)
        .cylinder(top_thickness + 100, manhole_radius)
    )

    return hole


def create_mounting_holes(spec: TankSpecification) -> Optional[cq.Workplane]:
    """Create mounting holes in the base."""
    if not spec.mounting_holes or spec.mounting_hole_pcd_mm is None:
        return None

    pcd_radius = spec.mounting_hole_pcd_mm / 2
    hole_radius = spec.mounting_hole_diameter_mm / 2
    base_thickness = spec.base_thickness_mm or spec.wall_thickness_mm

    holes = None
    for i in range(spec.mounting_hole_count):
        angle = (2 * math.pi * i) / spec.mounting_hole_count
        x_pos = pcd_radius * math.cos(angle)
        y_pos = pcd_radius * math.sin(angle)

        hole = (
            cq.Workplane("XY")
            .center(x_pos, y_pos)
            .cylinder(base_thickness * 2, hole_radius)
        )

        if holes is None:
            holes = hole
        else:
            holes = holes.union(hole)

    return holes


def build_complete_tank(spec: TankSpecification) -> cq.Workplane:
    """Build the complete tank assembly."""
    shell = create_tank_shell(spec)
    base = create_tank_base(spec)
    top = create_tank_top(spec)

    tank = shell.union(base).union(top)

    ribs = create_ribs(spec)
    if ribs is not None:
        tank = tank.union(ribs)

    for nozzle in spec.nozzles:
        nozzle_body = create_nozzle(nozzle, spec)
        nozzle_hole = create_nozzle_hole(nozzle, spec)
        tank = tank.union(nozzle_body).cut(nozzle_hole)

    manhole = create_manhole(spec)
    if manhole is not None:
        tank = tank.union(manhole)

    manhole_hole = create_manhole_hole(spec)
    if manhole_hole is not None:
        tank = tank.cut(manhole_hole)

    mounting_holes = create_mounting_holes(spec)
    if mounting_holes is not None:
        tank = tank.cut(mounting_holes)

    return tank


def export_to_step(tank: cq.Workplane, filepath: str) -> None:
    """Export the tank model to STEP format."""
    cq.exporters.export(tank, filepath, exportType="STEP")
