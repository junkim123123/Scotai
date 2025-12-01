"""
Pytest Configuration and Fixtures
Shared test fixtures and configuration for all tests.
"""

import os
import pytest
import json
from unittest.mock import patch
from core.models import CostBreakdown, ParsedInput, AnalysisResult
from core.costing import validate_cost_breakdown


@pytest.fixture
def sample_cost_breakdown() -> CostBreakdown:
    """Fixture for a sample cost breakdown"""
    return CostBreakdown(
        manufacturing=10.0,
        shipping=2.0,
        duty=1.0,
        misc=0.5,
        currency="USD"
    )


@pytest.fixture
def sample_parsed_input() -> ParsedInput:
    """Fixture for a sample parsed input"""
    return ParsedInput(
        product_category="USB Cable",
        volume=1000,
        market="USA",
        channel="Amazon FBA",
        special_requirements=["FDA"]
    )


@pytest.fixture
def large_volume_parsed_input() -> ParsedInput:
    """Fixture for large volume order"""
    return ParsedInput(
        product_category="Consumer Product",
        volume=50000,
        market="USA",
        channel="Wholesale B2B"
    )


@pytest.fixture
def korea_parsed_input() -> ParsedInput:
    """Fixture for Korea market order"""
    return ParsedInput(
        product_category="Test Product",
        volume=1000,
        market="South Korea",
        channel="Offline Retail"
    )


@pytest.fixture
def zero_cost_breakdown() -> CostBreakdown:
    """Fixture for zero cost breakdown (edge case)"""
    return CostBreakdown(
        manufacturing=0.0,
        shipping=0.0,
        duty=0.0,
        misc=0.0
    )


@pytest.fixture(autouse=True)
def mock_gemini_api_key(monkeypatch):
    """
    모든 테스트에서 GEMINI_API_KEY를 자동으로 mock하는 fixture
    실제 API 호출을 방지하기 위해 더미 키를 설정하고, API 호출 자체를 mock함
    """
    dummy_key = "TEST_DUMMY_API_KEY_FOR_UNIT_TESTS_ONLY_123456789"
    monkeypatch.setenv("GEMINI_API_KEY", dummy_key)
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.5-flash")

    # Mock the entire generate_content call to prevent network access
    with patch('google.generativeai.GenerativeModel.generate_content') as mock_generate_content:
        # Define a mock response object that mimics the real one
        class MockResponse:
            def __init__(self, text):
                self.text = text

        # The mock will return a valid JSON structure as a string
        mock_response_text = json.dumps({
            "product_category": "Test Product from Mock",
            "detected_volume": 1234,
            "target_market": "USA",
            "sales_channel": "Amazon FBA",
            "special_requirements": []
        })
        mock_generate_content.return_value = MockResponse(mock_response_text)
        
        yield mock_generate_content

