"""
Lambda handler: API Gateway proxy

Wraps the FastAPI app with Mangum so it can be invoked by API Gateway
(HTTP API or REST API proxy integration).
"""

from __future__ import annotations

from mangum import Mangum

from backend.app.main import app

# Mangum bridges ASGI (FastAPI) to the AWS Lambda / API Gateway event format
handler = Mangum(app, lifespan="off")
