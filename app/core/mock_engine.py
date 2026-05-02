import random
import asyncio
from typing import Any, Dict
from fastapi import HTTPException
from app.core.template_parser import TemplateParser
from app.models.project import Endpoint, ChaosMode

class MockEngine:
    def __init__(self):
        self.template_parser = TemplateParser()
    
    async def process_request(self, endpoint: Endpoint, path_params: Dict[str, str] = None) -> tuple:
        """
        Process mock request and return (response_dict, status_code, headers, delay)
        """
        # Check if endpoint should return error
        if await self._should_return_error(endpoint):
            return await self._generate_error_response(endpoint)
        
        # Apply delay simulation
        delay = self._calculate_delay(endpoint)
        if delay > 0:
            await asyncio.sleep(delay)
        
        # Generate response from template
        response_data = self.template_parser.parse_template(
            endpoint.response_template,
            path_params=path_params or {}
        )
        
        # Add simulation headers
        headers = {
            "X-Mock-Service": "MockAPI-Lab",
            "X-Mock-Delay": str(delay),
            "X-Mock-Chaos-Mode": endpoint.chaos_mode.value if endpoint.chaos_mode else "none"
        }
        
        if endpoint.headers:
            headers.update(endpoint.headers)
        
        return response_data, endpoint.status_code, headers, delay
    
    async def _should_return_error(self, endpoint: Endpoint) -> bool:
        """Determine if request should return error based on chaos settings"""
        if not endpoint.chaos_mode or endpoint.chaos_mode == ChaosMode.NONE:
            return False
        
        if endpoint.error_rate > 0:
            return random.random() < endpoint.error_rate
        
        return False
    
    async def _generate_error_response(self, endpoint: Endpoint) -> tuple:
        """Generate realistic error response"""
        error_types = [
            (500, {"error": "Internal Server Error", "message": "Something went wrong"}),
            (502, {"error": "Bad Gateway", "message": "Upstream service unavailable"}),
            (503, {"error": "Service Unavailable", "message": "Service temporarily overloaded"}),
            (504, {"error": "Gateway Timeout", "message": "Upstream service timed out"}),
            (429, {"error": "Too Many Requests", "message": "Rate limit exceeded"})
        ]
        
        status_code, error_body = random.choice(error_types)
        
        headers = {
            "X-Mock-Service": "MockAPI-Lab",
            "X-Mock-Chaos-Mode": "error_injection"
        }
        
        return error_body, status_code, headers, 0
    
    def _calculate_delay(self, endpoint: Endpoint) -> float:
        """Calculate response delay based on settings"""
        if endpoint.chaos_mode in [ChaosMode.DELAY_SIMULATION, ChaosMode.FULL]:
            # Add random jitter
            base_delay = endpoint.delay_seconds
            jitter = random.uniform(-0.2, 0.2) * base_delay
            return max(0, base_delay + jitter)
        
        return endpoint.delay_seconds