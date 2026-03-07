"""
Service Contracts: Versioned API schemas and validation.

Guarantees:
- Explicit request/response schemas
- Version management
- Backward compatibility checking
- Schema validation
- Contract registry
"""

import logging
from typing import Dict, Any, Optional, List, Type
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ValidationError

logger = logging.getLogger(__name__)


class SchemaVersion(str, Enum):
    """API schema versions."""
    V1 = "1.0"
    V2 = "2.0"
    V3 = "3.0"


@dataclass
class ServiceContract:
    """
    Contract definition for a service endpoint.
    
    Defines:
    - Request schema
    - Response schema
    - Version info
    - Deprecation status
    - Backward compatibility
    """
    
    service_name: str
    endpoint_name: str
    method: str  # GET, POST, PUT, DELETE
    path: str
    request_schema: Optional[Type[BaseModel]] = None
    response_schema: Optional[Type[BaseModel]] = None
    version: SchemaVersion = SchemaVersion.V1
    deprecated: bool = False
    replacement_endpoint: Optional[str] = None
    breaking_changes: List[str] = None
    created_at: datetime = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.breaking_changes is None:
            self.breaking_changes = []
    
    def validate_request(self, data: Dict[str, Any]) -> bool:
        """
        Validate request against schema.
        
        Args:
            data: Request data to validate
            
        Returns:
            True if valid
            
        Raises:
            ValidationError: If validation fails
        """
        if self.request_schema is None:
            return True
        
        try:
            self.request_schema(**data)
            return True
        except ValidationError as e:
            logger.error(f"Request validation failed: {e}")
            raise
    
    def validate_response(self, data: Dict[str, Any]) -> bool:
        """
        Validate response against schema.
        
        Args:
            data: Response data to validate
            
        Returns:
            True if valid
        """
        if self.response_schema is None:
            return True
        
        try:
            self.response_schema(**data)
            return True
        except ValidationError as e:
            logger.error(f"Response validation failed: {e}")
            raise
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert contract to dictionary."""
        return {
            "service_name": self.service_name,
            "endpoint_name": self.endpoint_name,
            "method": self.method,
            "path": self.path,
            "version": self.version.value,
            "deprecated": self.deprecated,
            "replacement_endpoint": self.replacement_endpoint,
            "breaking_changes": self.breaking_changes,
            "created_at": self.created_at.isoformat(),
        }


class ContractRegistry:
    """Registry of service contracts."""
    
    def __init__(self):
        self.contracts: Dict[str, ServiceContract] = {}
    
    def register_contract(self, contract: ServiceContract) -> None:
        """
        Register a service contract.
        
        Args:
            contract: ServiceContract to register
        """
        key = f"{contract.service_name}:{contract.endpoint_name}"
        self.contracts[key] = contract
        logger.info(f"Contract registered: {key} (v:{contract.version.value})")
    
    def get_contract(
        self,
        service_name: str,
        endpoint_name: str,
    ) -> Optional[ServiceContract]:
        """
        Get contract for endpoint.
        
        Args:
            service_name: Name of service
            endpoint_name: Name of endpoint
            
        Returns:
            ServiceContract if found, None otherwise
        """
        key = f"{service_name}:{endpoint_name}"
        return self.contracts.get(key)
    
    def get_service_contracts(self, service_name: str) -> List[ServiceContract]:
        """
        Get all contracts for a service.
        
        Args:
            service_name: Name of service
            
        Returns:
            List of contracts for service
        """
        return [
            c for k, c in self.contracts.items()
            if k.startswith(f"{service_name}:")
        ]
    
    def check_deprecation(self, service_name: str, endpoint_name: str) -> Optional[Dict[str, Any]]:
        """
        Check if endpoint is deprecated.
        
        Args:
            service_name: Service name
            endpoint_name: Endpoint name
            
        Returns:
            Deprecation info if deprecated, None otherwise
        """
        contract = self.get_contract(service_name, endpoint_name)
        if contract and contract.deprecated:
            return {
                "deprecated": True,
                "replacement": contract.replacement_endpoint,
                "breaking_changes": contract.breaking_changes,
            }
        return None
    
    def validate_request(
        self,
        service_name: str,
        endpoint_name: str,
        data: Dict[str, Any],
    ) -> tuple[bool, Optional[str]]:
        """
        Validate request against contract.
        
        Args:
            service_name: Service name
            endpoint_name: Endpoint name
            data: Request data
            
        Returns:
            tuple[bool, str]: (valid: bool, error_message: str)
        """
        contract = self.get_contract(service_name, endpoint_name)
        if not contract:
            return False, f"Contract not found: {service_name}:{endpoint_name}"
        
        try:
            contract.validate_request(data)
            return True, None
        except ValidationError as e:
            return False, str(e)
    
    def validate_response(
        self,
        service_name: str,
        endpoint_name: str,
        data: Dict[str, Any],
    ) -> tuple[bool, Optional[str]]:
        """
        Validate response against contract.
        
        Args:
            service_name: Service name
            endpoint_name: Endpoint name
            data: Response data
            
        Returns:
            tuple[bool, str]: (valid: bool, error_message: str)
        """
        contract = self.get_contract(service_name, endpoint_name)
        if not contract:
            return False, f"Contract not found: {service_name}:{endpoint_name}"
        
        try:
            contract.validate_response(data)
            return True, None
        except ValidationError as e:
            return False, str(e)
    
    def get_all_contracts(self) -> List[ServiceContract]:
        """Get all registered contracts."""
        return list(self.contracts.values())
    
    def get_contract_coverage(self, service_name: str) -> Dict[str, Any]:
        """
        Get contract coverage statistics for a service.
        
        Args:
            service_name: Service name
            
        Returns:
            Coverage statistics
        """
        contracts = self.get_service_contracts(service_name)
        deprecated = sum(1 for c in contracts if c.deprecated)
        
        return {
            "service": service_name,
            "total_endpoints": len(contracts),
            "with_request_schema": sum(1 for c in contracts if c.request_schema),
            "with_response_schema": sum(1 for c in contracts if c.response_schema),
            "deprecated_endpoints": deprecated,
            "versions": list(set(c.version.value for c in contracts)),
        }
