"""Tests for the FastAPI endpoints."""

import pytest
from fastapi.testclient import TestClient
from app.main import app


client = TestClient(app)


def test_root_endpoint():
    """Test the root endpoint returns API info."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Tank CAD Designer API"
    assert "docs" in data


def test_health_endpoint():
    """Test the health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_get_tank_schema():
    """Test retrieving the tank specification schema."""
    response = client.get("/schema/tank")
    assert response.status_code == 200
    schema = response.json()
    assert "properties" in schema
    assert "name" in schema["properties"]
    assert "capacity_litres" in schema["properties"]


def test_get_drawing_request_schema():
    """Test retrieving the drawing request schema."""
    response = client.get("/schema/drawing-request")
    assert response.status_code == 200
    schema = response.json()
    assert "properties" in schema
    assert "tank" in schema["properties"]
    assert "title_block" in schema["properties"]


def test_get_example_tank():
    """Test the example tank specification."""
    response = client.get("/example/tank")
    assert response.status_code == 200
    example = response.json()
    assert example["name"] == "R18200"
    assert example["capacity_litres"] == 18200
    assert len(example["nozzles"]) == 3


def test_get_example_drawing_request():
    """Test the example drawing request."""
    response = client.get("/example/drawing-request")
    assert response.status_code == 200
    example = response.json()
    assert "tank" in example
    assert "title_block" in example
    assert example["title_block"]["company_name"] == "D & G Berry Consultants Pty. Ltd."


def test_list_designs_empty():
    """Test listing designs when none exist."""
    response = client.get("/design")
    assert response.status_code == 200


def test_design_not_found():
    """Test requesting a non-existent design."""
    response = client.get("/design/nonexistent/status")
    assert response.status_code == 404


def test_step_not_found():
    """Test requesting STEP file for non-existent design."""
    response = client.get("/design/nonexistent/step")
    assert response.status_code == 404


def test_drawing_not_found():
    """Test requesting drawing for non-existent design."""
    response = client.get("/design/nonexistent/drawing")
    assert response.status_code == 404
