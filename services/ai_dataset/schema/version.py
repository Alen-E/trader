"""
AI Dataset Schema - Version Management and Compatibility.
Tracks schema versions and migration paths for dataset evolution.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional
from enum import Enum


class SchemaVersion(str, Enum):
    """Dataset schema versions."""
    V1_0 = "1.0"
    V1_1 = "1.1"
    V2_0 = "2.0"


@dataclass
class SchemaMetadata:
    """Schema version and compatibility metadata."""
    
    version: SchemaVersion
    created_at: str  # ISO timestamp
    description: str
    breaking_changes: List[str] = None
    
    def __post_init__(self):
        if self.breaking_changes is None:
            self.breaking_changes = []


class VersionManager:
    """Manages dataset schema versions and backwards compatibility."""
    
    CURRENT_VERSION = SchemaVersion.V1_0
    
    # Version compatibility matrix
    COMPATIBLE_VERSIONS = {
        SchemaVersion.V1_0: [SchemaVersion.V1_0],
        SchemaVersion.V1_1: [SchemaVersion.V1_0, SchemaVersion.V1_1],
        SchemaVersion.V2_0: [SchemaVersion.V2_0],
    }
    
    # Migration paths
    MIGRATION_PATH = {
        (SchemaVersion.V1_0, SchemaVersion.V1_1): "migrate_v1_0_to_v1_1",
        (SchemaVersion.V1_1, SchemaVersion.V2_0): "migrate_v1_1_to_v2_0",
    }
    
    @classmethod
    def is_compatible(cls, schema_version: SchemaVersion) -> bool:
        """Check if schema version is compatible with current."""
        return schema_version in cls.COMPATIBLE_VERSIONS[cls.CURRENT_VERSION]
    
    @classmethod
    def get_migration_path(
        cls,
        from_version: SchemaVersion,
        to_version: SchemaVersion,
    ) -> Optional[str]:
        """Get migration function name for version upgrade."""
        return cls.MIGRATION_PATH.get((from_version, to_version))
    
    @classmethod
    def get_all_versions(cls) -> List[SchemaVersion]:
        """Get all supported schema versions."""
        return list(SchemaVersion)


# Schema metadata for each version
SCHEMA_METADATA = {
    SchemaVersion.V1_0: SchemaMetadata(
        version=SchemaVersion.V1_0,
        created_at="2026-02-01T00:00:00Z",
        description="Initial event-driven AI dataset schema",
        breaking_changes=[],
    ),
    SchemaVersion.V1_1: SchemaMetadata(
        version=SchemaVersion.V1_1,
        created_at="2026-02-05T00:00:00Z",
        description="Added reward schema and extended risk metrics",
        breaking_changes=[],
    ),
    SchemaVersion.V2_0: SchemaMetadata(
        version=SchemaVersion.V2_0,
        created_at="2026-03-01T00:00:00Z",
        description="Complete redesign with materialized features",
        breaking_changes=["Removed raw_ prefix fields", "Restructured asset metrics"],
    ),
}
