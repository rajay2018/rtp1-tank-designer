"""Technical drawing generation following AS 1100-1992 standards."""

import math
from datetime import date
from io import BytesIO
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.graphics import renderPDF
from reportlab.graphics.shapes import Drawing, Line, String, Rect, Group

from ..models.tank import DrawingRequest, TankSpecification, NozzleSpec


A3_WIDTH = 420 * mm
A3_HEIGHT = 297 * mm

MARGIN = 10 * mm
TITLE_BLOCK_HEIGHT = 40 * mm
TITLE_BLOCK_WIDTH = 180 * mm


class AS1100DrawingGenerator:
    """Generate AS 1100-1992 compliant technical drawings."""

    def __init__(self, request: DrawingRequest):
        self.request = request
        self.tank = request.tank
        self.title_block = request.title_block
        self.tolerances = request.tolerances

        self.scale_factor = self._parse_scale(request.scale)
        self.drawing_area_width = A3_WIDTH - 2 * MARGIN
        self.drawing_area_height = A3_HEIGHT - 2 * MARGIN - TITLE_BLOCK_HEIGHT

    def _parse_scale(self, scale_str: str) -> float:
        """Parse scale string like '1:20' to a factor."""
        parts = scale_str.split(":")
        if len(parts) == 2:
            return float(parts[0]) / float(parts[1])
        return 1 / 20

    def generate_pdf(self) -> bytes:
        """Generate the complete PDF drawing."""
        buffer = BytesIO()
        c = canvas.Canvas(buffer, pagesize=landscape(A3))

        self._draw_border(c)
        self._draw_title_block(c)
        self._draw_front_view(c)

        if self.request.include_section_view:
            self._draw_section_view(c)

        if self.request.include_dimension_table:
            self._draw_dimension_table(c)

        self._draw_third_angle_symbol(c)
        self._draw_notes(c)

        c.save()
        return buffer.getvalue()

    def _draw_border(self, c: canvas.Canvas):
        """Draw the drawing border with margin zones."""
        c.setStrokeColor(colors.black)
        c.setLineWidth(0.5)

        c.rect(MARGIN, MARGIN, A3_WIDTH - 2 * MARGIN, A3_HEIGHT - 2 * MARGIN)

        c.setLineWidth(1.5)
        c.rect(
            MARGIN + 5 * mm,
            MARGIN + 5 * mm,
            A3_WIDTH - 2 * MARGIN - 10 * mm,
            A3_HEIGHT - 2 * MARGIN - 10 * mm,
        )

        c.setFont("Helvetica", 8)
        for i, letter in enumerate(["A", "B", "C", "D", "E", "F"]):
            y_pos = MARGIN + (i + 0.5) * (A3_HEIGHT - 2 * MARGIN) / 6
            c.drawCentredString(MARGIN + 2.5 * mm, y_pos, letter)
            c.drawCentredString(A3_WIDTH - MARGIN - 2.5 * mm, y_pos, letter)

        for i in range(1, 9):
            x_pos = MARGIN + (i - 0.5) * (A3_WIDTH - 2 * MARGIN) / 8
            c.drawCentredString(x_pos, A3_HEIGHT - MARGIN - 2.5 * mm, str(i))
            c.drawCentredString(x_pos, MARGIN + 2.5 * mm, str(i))

    def _draw_title_block(self, c: canvas.Canvas):
        """Draw the AS 1100 compliant title block."""
        x_start = A3_WIDTH - MARGIN - TITLE_BLOCK_WIDTH
        y_start = MARGIN + 5 * mm

        c.setStrokeColor(colors.black)
        c.setLineWidth(0.5)
        c.rect(x_start, y_start, TITLE_BLOCK_WIDTH, TITLE_BLOCK_HEIGHT)

        c.line(x_start, y_start + 25 * mm, x_start + TITLE_BLOCK_WIDTH, y_start + 25 * mm)
        c.line(x_start + 90 * mm, y_start, x_start + 90 * mm, y_start + 25 * mm)
        c.line(x_start + 130 * mm, y_start, x_start + 130 * mm, y_start + 25 * mm)

        c.setFont("Helvetica-Bold", 10)
        c.drawString(x_start + 5 * mm, y_start + 32 * mm, self.title_block.company_name)

        if self.title_block.company_acn:
            c.setFont("Helvetica", 6)
            c.drawString(
                x_start + 5 * mm,
                y_start + 28 * mm,
                f"A.C.N. {self.title_block.company_acn}",
            )

        c.setFont("Helvetica-Bold", 12)
        c.drawString(x_start + 100 * mm, y_start + 32 * mm, self.tank.name)

        c.setFont("Helvetica", 7)
        c.drawString(x_start + 5 * mm, y_start + 18 * mm, "DRAWN:")
        c.drawString(x_start + 25 * mm, y_start + 18 * mm, self.title_block.drawn_by)

        c.drawString(x_start + 5 * mm, y_start + 13 * mm, "DATE:")
        c.drawString(x_start + 25 * mm, y_start + 13 * mm, date.today().strftime("%d/%m/%Y"))

        c.drawString(x_start + 5 * mm, y_start + 8 * mm, "SCALE:")
        c.drawString(x_start + 25 * mm, y_start + 8 * mm, self.request.scale)

        c.drawString(x_start + 5 * mm, y_start + 3 * mm, "SHEET:")
        c.drawString(x_start + 25 * mm, y_start + 3 * mm, f"1 OF 1")

        c.drawString(x_start + 95 * mm, y_start + 18 * mm, "MATERIAL:")
        c.drawString(x_start + 115 * mm, y_start + 18 * mm, self.tank.material.value)

        c.drawString(x_start + 95 * mm, y_start + 13 * mm, "REV:")
        c.drawString(x_start + 105 * mm, y_start + 13 * mm, self.request.revision)

        c.drawString(x_start + 95 * mm, y_start + 3 * mm, "DWG NO:")
        dwg_no = self.request.drawing_number or self.tank.name
        c.drawString(x_start + 115 * mm, y_start + 3 * mm, dwg_no)

        c.drawString(x_start + 135 * mm, y_start + 18 * mm, "TOLERANCES")

        c.setFont("Helvetica", 5)
        c.drawString(
            x_start + 135 * mm,
            y_start + 13 * mm,
            f"LINEAR: X {self.tolerances.linear_x}  X.X {self.tolerances.linear_xx}",
        )
        c.drawString(
            x_start + 135 * mm,
            y_start + 9 * mm,
            f"ANGULAR: X {self.tolerances.angular_x}°  X.X {self.tolerances.angular_xx}°",
        )

        c.drawString(x_start + 135 * mm, y_start + 3 * mm, "THIRD ANGLE PROJECTION")

    def _draw_front_view(self, c: canvas.Canvas):
        """Draw the front elevation view of the tank."""
        view_center_x = 150 * mm
        view_center_y = 170 * mm

        tank_height_scaled = self.tank.height_mm * self.scale_factor
        tank_width_scaled = self.tank.diameter_mm * self.scale_factor

        x_left = view_center_x - tank_width_scaled / 2
        x_right = view_center_x + tank_width_scaled / 2
        y_bottom = view_center_y - tank_height_scaled / 2
        y_top = view_center_y + tank_height_scaled / 2

        c.setStrokeColor(colors.black)
        c.setLineWidth(0.7)

        c.line(x_left, y_bottom, x_left, y_top)
        c.line(x_right, y_bottom, x_right, y_top)
        c.line(x_left, y_bottom, x_right, y_bottom)
        c.line(x_left, y_top, x_right, y_top)

        if self.tank.rib_count > 0:
            rib_spacing = tank_height_scaled / (self.tank.rib_count + 1)
            c.setLineWidth(0.3)
            for i in range(1, self.tank.rib_count + 1):
                y_rib = y_bottom + rib_spacing * i
                c.line(x_left - 2 * mm, y_rib, x_left, y_rib)
                c.line(x_right, y_rib, x_right + 2 * mm, y_rib)

        for nozzle in self.tank.nozzles:
            self._draw_nozzle_front(c, nozzle, view_center_x, y_bottom)

        self._draw_height_dimension(c, x_right + 15 * mm, y_bottom, y_top, self.tank.height_mm)
        self._draw_width_dimension(c, x_left, x_right, y_bottom - 15 * mm, self.tank.diameter_mm)

        c.setFont("Helvetica-Bold", 10)
        c.drawCentredString(view_center_x, y_bottom - 25 * mm, "FRONT VIEW")

    def _draw_nozzle_front(
        self, c: canvas.Canvas, nozzle: NozzleSpec, center_x: float, base_y: float
    ):
        """Draw a nozzle in the front view."""
        nozzle_y = base_y + nozzle.height_mm * self.scale_factor
        nozzle_width = nozzle.size_mm * self.scale_factor

        tank_width_scaled = self.tank.diameter_mm * self.scale_factor
        x_offset = (tank_width_scaled / 2) * math.cos(math.radians(nozzle.angle_deg))

        x_pos = center_x + x_offset

        c.setLineWidth(0.5)
        c.rect(
            x_pos - nozzle_width / 2,
            nozzle_y - nozzle_width / 4,
            nozzle_width,
            nozzle_width / 2,
        )

        if nozzle.label:
            c.setFont("Helvetica", 6)
            c.drawCentredString(x_pos, nozzle_y + 5 * mm, nozzle.label)

    def _draw_section_view(self, c: canvas.Canvas):
        """Draw the section view (A-A section)."""
        view_center_x = 320 * mm
        view_center_y = 170 * mm

        tank_height_scaled = self.tank.height_mm * self.scale_factor
        tank_width_scaled = self.tank.diameter_mm * self.scale_factor
        wall_scaled = self.tank.wall_thickness_mm * self.scale_factor

        x_left = view_center_x - tank_width_scaled / 2
        x_right = view_center_x + tank_width_scaled / 2
        y_bottom = view_center_y - tank_height_scaled / 2
        y_top = view_center_y + tank_height_scaled / 2

        c.setStrokeColor(colors.black)
        c.setLineWidth(0.7)

        c.line(x_left, y_bottom, x_left, y_top)
        c.line(x_right, y_bottom, x_right, y_top)
        c.line(x_left, y_bottom, x_right, y_bottom)
        c.line(x_left, y_top, x_right, y_top)

        c.setLineWidth(0.3)
        c.line(x_left + wall_scaled, y_bottom + wall_scaled, x_left + wall_scaled, y_top - wall_scaled)
        c.line(x_right - wall_scaled, y_bottom + wall_scaled, x_right - wall_scaled, y_top - wall_scaled)
        c.line(x_left + wall_scaled, y_bottom + wall_scaled, x_right - wall_scaled, y_bottom + wall_scaled)
        c.line(x_left + wall_scaled, y_top - wall_scaled, x_right - wall_scaled, y_top - wall_scaled)

        self._draw_section_hatching(
            c, x_left, y_bottom, wall_scaled, tank_height_scaled, "left"
        )
        self._draw_section_hatching(
            c, x_right - wall_scaled, y_bottom, wall_scaled, tank_height_scaled, "right"
        )

        c.setFont("Helvetica-Bold", 10)
        c.drawCentredString(view_center_x, y_bottom - 25 * mm, "SECTION A-A")
        c.drawCentredString(view_center_x, y_bottom - 32 * mm, f"SCALE {self.request.scale}")

    def _draw_section_hatching(
        self,
        c: canvas.Canvas,
        x_start: float,
        y_start: float,
        width: float,
        height: float,
        side: str,
    ):
        """Draw hatching for section cuts."""
        c.setStrokeColor(colors.black)
        c.setLineWidth(0.2)

        spacing = 2 * mm
        num_lines = int(height / spacing)

        for i in range(num_lines):
            y = y_start + i * spacing
            x1 = x_start
            x2 = x_start + width
            c.line(x1, y, x2, y + spacing * 0.5)

    def _draw_height_dimension(
        self, c: canvas.Canvas, x: float, y1: float, y2: float, value: float
    ):
        """Draw a vertical dimension line."""
        c.setStrokeColor(colors.black)
        c.setLineWidth(0.3)

        c.line(x, y1, x, y2)
        c.line(x - 2 * mm, y1, x + 2 * mm, y1)
        c.line(x - 2 * mm, y2, x + 2 * mm, y2)

        c.saveState()
        c.translate(x + 3 * mm, (y1 + y2) / 2)
        c.rotate(90)
        c.setFont("Helvetica", 8)
        c.drawCentredString(0, 0, f"{value:.0f}")
        c.restoreState()

    def _draw_width_dimension(
        self, c: canvas.Canvas, x1: float, x2: float, y: float, value: float
    ):
        """Draw a horizontal dimension line."""
        c.setStrokeColor(colors.black)
        c.setLineWidth(0.3)

        c.line(x1, y, x2, y)
        c.line(x1, y - 2 * mm, x1, y + 2 * mm)
        c.line(x2, y - 2 * mm, x2, y + 2 * mm)

        c.setFont("Helvetica", 8)
        c.drawCentredString((x1 + x2) / 2, y - 5 * mm, f"{value:.0f}")

    def _draw_dimension_table(self, c: canvas.Canvas):
        """Draw the dimension summary table."""
        x_start = 20 * mm
        y_start = 80 * mm
        row_height = 6 * mm
        col1_width = 50 * mm
        col2_width = 40 * mm

        dimensions = [
            ("Description", "Dimension (mm)"),
            ("Tank Height", f"{self.tank.height_mm:.0f}"),
            ("Tank Diameter", f"{self.tank.diameter_mm:.0f}"),
            ("Wall Thickness", f"{self.tank.wall_thickness_mm:.0f}"),
            ("Capacity", f"{self.tank.capacity_litres:.0f} L"),
            ("Number of Ribs", f"{self.tank.rib_count}"),
        ]

        if self.tank.manhole:
            dimensions.append(("Manhole Dia.", f"R{self.tank.manhole.diameter_mm / 2:.0f}"))

        for nozzle in self.tank.nozzles:
            label = nozzle.label or f"Nozzle {nozzle.size_mm}mm"
            dimensions.append((f"{label} Height", f"{nozzle.height_mm:.0f}"))

        c.setStrokeColor(colors.black)
        c.setLineWidth(0.3)

        for i, (desc, val) in enumerate(dimensions):
            y = y_start - i * row_height

            c.rect(x_start, y - row_height, col1_width, row_height)
            c.rect(x_start + col1_width, y - row_height, col2_width, row_height)

            c.setFont("Helvetica", 7 if i > 0 else 8)
            c.drawString(x_start + 2 * mm, y - row_height + 2 * mm, desc)
            c.drawString(x_start + col1_width + 2 * mm, y - row_height + 2 * mm, val)

    def _draw_third_angle_symbol(self, c: canvas.Canvas):
        """Draw the third angle projection symbol."""
        x = A3_WIDTH - MARGIN - 25 * mm
        y = MARGIN + TITLE_BLOCK_HEIGHT + 10 * mm

        c.setStrokeColor(colors.black)
        c.setLineWidth(0.3)

        c.circle(x, y, 4 * mm)
        c.circle(x, y, 2 * mm)

        c.line(x - 6 * mm, y - 4 * mm, x - 6 * mm, y + 4 * mm)
        c.line(x - 8 * mm, y - 4 * mm, x - 8 * mm, y + 4 * mm)

    def _draw_notes(self, c: canvas.Canvas):
        """Draw general notes section."""
        x_start = 20 * mm
        y_start = 50 * mm

        notes = [
            "DRAFTING STD AS1100 - 1992",
            "DIMENSIONS IN MILLIMETRES",
            "DO NOT SCALE DRAWING",
            "DEBURR ALL SHARP EDGES",
            f"UNSPECIFIED RADIUS {self.tolerances.unspecified_radius_mm} mm",
            f"UNSPECIFIED DRAFT ANGLE {self.tolerances.unspecified_draft_angle_deg}°",
        ]

        c.setFont("Helvetica-Bold", 8)
        c.drawString(x_start, y_start, "NOTES:")

        c.setFont("Helvetica", 7)
        for i, note in enumerate(notes):
            c.drawString(x_start + 5 * mm, y_start - (i + 1) * 5 * mm, note)


def generate_drawing(request: DrawingRequest) -> bytes:
    """Generate a PDF drawing from the request."""
    generator = AS1100DrawingGenerator(request)
    return generator.generate_pdf()
