import logging
import json
import sys

def setup_logging(service_name: str):
    logging.basicConfig(
        level=logging.INFO,
        stream=sys.stdout,
        format=json.dumps({
            "service": service_name,
            "level": "%(levelname)s",
            "message": "%(message)s"
        })
    )
