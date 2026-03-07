"""Password strength validation and scoring."""

import re
from typing import List

class PasswordStrength:
    """Validate and score password strength."""
    
    # Common weak passwords to check against
    COMMON_PASSWORDS = {
        "password", "123456", "12345678", "qwerty", "abc123", "monkey",
        "1234567", "letmein", "trustno1", "dragon", "baseball", "iloveyou",
        "master", "sunshine", "ashley", "bailey", "passw0rd", "shadow",
        "123123", "654321", "superman", "qazwsx", "michael", "football"
    }
    
    MIN_LENGTH = 12
    MIN_SCORE = 60  # Minimum strength score (0-100)
    
    @staticmethod
    def validate(password: str) -> dict:
        """
        Validate password strength.
        
        Args:
            password: Password to validate
            
        Returns:
            {
                "is_strong": bool,
                "score": 0-100,
                "requirements_met": {
                    "length": bool,
                    "uppercase": bool,
                    "lowercase": bool,
                    "numbers": bool,
                    "special_chars": bool
                },
                "issues": ["list", "of", "problems"],
                "suggestions": ["list", "of", "improvements"]
            }
        """
        issues = []
        suggestions = []
        score = 0
        requirements_met = {
            "length": False,
            "uppercase": False,
            "lowercase": False,
            "numbers": False,
            "special_chars": False
        }
        
        # Check length (minimum 12 chars)
        if len(password) >= PasswordStrength.MIN_LENGTH:
            requirements_met["length"] = True
            score += 20
        else:
            issues.append(f"Password must be at least {PasswordStrength.MIN_LENGTH} characters")
            suggestions.append(f"Add {PasswordStrength.MIN_LENGTH - len(password)} more characters")
        
        # Check uppercase letters
        if re.search(r'[A-Z]', password):
            requirements_met["uppercase"] = True
            score += 15
        else:
            issues.append("Must contain at least one uppercase letter")
            suggestions.append("Add an uppercase letter (A-Z)")
        
        # Check lowercase letters
        if re.search(r'[a-z]', password):
            requirements_met["lowercase"] = True
            score += 15
        else:
            issues.append("Must contain at least one lowercase letter")
            suggestions.append("Add a lowercase letter (a-z)")
        
        # Check numbers
        if re.search(r'\d', password):
            requirements_met["numbers"] = True
            score += 20
        else:
            issues.append("Must contain at least one number")
            suggestions.append("Add a number (0-9)")
        
        # Check special characters
        if re.search(r'[!@#$%^&*()_\-=\[\]{};:\'",.<>?/\\|`~]', password):
            requirements_met["special_chars"] = True
            score += 20
        else:
            issues.append("Must contain at least one special character")
            suggestions.append("Add a special character (!@#$%^&* etc)")
        
        # Check for common passwords
        if password.lower() in PasswordStrength.COMMON_PASSWORDS:
            issues.append("Password is too common and easily guessable")
            score = max(0, score - 30)
            suggestions.append("Choose a unique password that's not commonly used")
        
        # Check for sequential characters
        if PasswordStrength._has_sequential_chars(password):
            issues.append("Avoid sequential characters (abc, 123)")
            score = max(0, score - 10)
            suggestions.append("Use non-sequential combinations")
        
        # Check for repeated characters
        if PasswordStrength._has_repeated_chars(password):
            issues.append("Avoid repeating the same character")
            score = max(0, score - 10)
            suggestions.append("Vary your character usage")
        
        # Bonus for length > 16
        if len(password) > 16:
            score = min(100, score + 10)
        
        # Bonus for mixing numbers throughout (not just at end)
        if re.search(r'[a-zA-Z]\d|D[a-zA-Z]', password):
            score = min(100, score + 5)
        
        is_strong = score >= PasswordStrength.MIN_SCORE
        
        return {
            "is_strong": is_strong,
            "score": min(100, score),
            "requirements_met": requirements_met,
            "issues": issues,
            "suggestions": suggestions
        }
    
    @staticmethod
    def _has_sequential_chars(password: str) -> bool:
        """Check for sequential characters like abc or 123."""
        for i in range(len(password) - 2):
            if ord(password[i]) + 1 == ord(password[i + 1]) and \
               ord(password[i + 1]) + 1 == ord(password[i + 2]):
                return True
        return False
    
    @staticmethod
    def _has_repeated_chars(password: str) -> bool:
        """Check for 3+ repeated characters."""
        for i in range(len(password) - 2):
            if password[i] == password[i + 1] == password[i + 2]:
                return True
        return False


class SensitiveOperationProtection:
    """Protect sensitive operations with reauth requirements."""
    
    REAUTH_TIMEOUT_MINUTES = 5  # Reauth token valid for 5 minutes
    
    SENSITIVE_OPERATIONS = {
        "change_password": {
            "description": "Change account password",
            "requires_reauth": True,
            "requires_mfa": False
        },
        "change_email": {
            "description": "Change email address",
            "requires_reauth": True,
            "requires_mfa": True
        },
        "enable_2fa": {
            "description": "Enable two-factor authentication",
            "requires_reauth": True,
            "requires_mfa": False
        },
        "disable_2fa": {
            "description": "Disable two-factor authentication",
            "requires_reauth": True,
            "requires_mfa": True
        },
        "manage_permissions": {
            "description": "Manage user permissions",
            "requires_reauth": True,
            "requires_mfa": False
        },
        "revoke_device": {
            "description": "Revoke device access",
            "requires_reauth": False,
            "requires_mfa": False
        }
    }
    
    @staticmethod
    def get_operation_config(operation: str) -> dict:
        """Get configuration for sensitive operation."""
        return SensitiveOperationProtection.SENSITIVE_OPERATIONS.get(
            operation,
            {"description": "Unknown operation", "requires_reauth": True, "requires_mfa": False}
        )
    
    @staticmethod
    def is_reauth_required(operation: str) -> bool:
        """Check if operation requires reauth."""
        config = SensitiveOperationProtection.get_operation_config(operation)
        return config.get("requires_reauth", True)
    
    @staticmethod
    def is_mfa_required(operation: str) -> bool:
        """Check if operation requires MFA verification."""
        config = SensitiveOperationProtection.get_operation_config(operation)
        return config.get("requires_mfa", False)
