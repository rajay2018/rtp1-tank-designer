# Tank CAD Designer

Automatic CAD drawing application for water storage tanks. Generates 3D STEP files and AS 1100-1992 compliant technical drawings from parametric specifications.

## Features

- **Parametric Tank Modeling**: Generate 3D models from specifications
- **AS 1100-1992 Compliant Drawings**: Technical drawings with proper standards
- **Multiple Output Formats**: STEP files and PDF drawings
- **Configurable Title Blocks**: Support for different company templates
- **Bot Integration Ready**: JSON API for automated design generation

## Supported Tank Features

- Cylindrical tank bodies with configurable dimensions
- Multiple nozzle types (flanged, threaded) at any position
- Structural ribs for support
- Manholes with configurable diameter
- Mounting holes on base
- Materials: LDPE, Polyethylene, Fibreglass

## Quick Start

### Docker

```bash
docker compose up --build
```

The API will be available at `http://localhost:8000`

### Local Development

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/design` | Create new design from full specification |
| POST | `/design/quick` | Quick design with minimal configuration |
| GET | `/design/{id}/status` | Get design job status |
| GET | `/design/{id}/step` | Download STEP file |
| GET | `/design/{id}/drawing` | Download PDF drawing |
| GET | `/design/{id}` | Get full design details |
| GET | `/design` | List all designs |
| DELETE | `/design/{id}` | Delete a design |

## Example Usage

### Create a Tank Design

```bash
curl -X POST "http://localhost:8000/design" \
  -H "Content-Type: application/json" \
  -d '{
    "tank": {
      "name": "R18200",
      "capacity_litres": 18200,
      "height_mm": 4000,
      "diameter_mm": 3100,
      "wall_thickness_mm": 12,
      "material": "LDPE",
      "rib_count": 7,
      "nozzles": [
        {
          "nozzle_type": "THREADED",
          "size_mm": 200,
          "height_mm": 200,
          "angle_deg": 45,
          "label": "OUTLET"
        }
      ],
      "manhole": {"diameter_mm": 476}
    },
    "title_block": {
      "company_name": "Tank Designs Pty Ltd",
      "drawn_by": "CAD SYSTEM"
    },
    "scale": "1:30"
  }'
```

### Check Design Status

```bash
curl "http://localhost:8000/design/{design_id}/status"
```

### Download Files

```bash
# STEP file
curl -O "http://localhost:8000/design/{design_id}/step"

# PDF drawing
curl -O "http://localhost:8000/design/{design_id}/drawing"
```

## Bot Integration

The `/design/quick` endpoint provides a simplified interface:

```bash
curl -X POST "http://localhost:8000/design/quick?company_name=My%20Company" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "CUSTOM-TANK",
    "capacity_litres": 10000,
    "height_mm": 2500,
    "diameter_mm": 2200,
    "wall_thickness_mm": 10
  }'
```

## Schema References

- `GET /schema/tank` - Tank specification JSON schema
- `GET /schema/drawing-request` - Full drawing request schema
- `GET /example/tank` - Example tank specification
- `GET /example/drawing-request` - Complete request example

## Drawing Standards

Drawings follow AS 1100-1992 (Technical drawing) with:
- Third angle projection
- A3 sheet size (landscape)
- Standardized title block
- Section views (A-A)
- Dimension tables
- Tolerance specifications
- Border zones (A-F, 1-8)

## Testing

```bash
pytest
```

## Project Structure

```
├── app/
│   ├── main.py              # FastAPI application
│   ├── models/
│   │   └── tank.py          # Pydantic models
│   ├── routers/
│   │   └── design.py        # API endpoints
│   └── services/
│       ├── tank_geometry.py      # CadQuery 3D modeling
│       ├── drawing_generator.py  # PDF generation
│       └── solidcraft_client.py  # SolidCraft MCP client
├── tests/
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## License

Proprietary
