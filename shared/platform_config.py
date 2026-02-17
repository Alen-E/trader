"""Platform path configuration - sets up Python path for accessing shared modules."""

import sys
import os
from pathlib import Path

# Get the platform root directory (parent of services directory)
current_dir = Path(__file__).parent.parent
shared_dir = current_dir / 'shared'
services_dir = current_dir / 'services'

# Add to Python path if not already there
if str(current_dir) not in sys.path:
    sys.path.insert(0, str(current_dir))

if str(shared_dir) not in sys.path:
    sys.path.insert(0, str(shared_dir))

# Make shared modules importable
__all__ = ['shared_dir', 'services_dir', 'current_dir']
