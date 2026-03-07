#!/usr/bin/env python3
"""
Dashboard Service Entry Point.

Run the dashboard service with:
    python -m app.main
    
Or with uvicorn:
    uvicorn app.main:app --host 0.0.0.0 --port 8007 --reload
"""

import uvicorn
import os
import sys

if __name__ == "__main__":
    # Add app directory to path
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    
    # Load environment from .env if it exists
    from dotenv import load_dotenv
    load_dotenv()
    
    # Import settings and app
    from app.config import settings
    from app.main import app
    
    # Run server
    uvicorn.run(
        app,
        host=settings.SERVER_HOST,
        port=settings.SERVER_PORT,
        log_level=settings.LOG_LEVEL.lower()
    )
