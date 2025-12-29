"""
Helper functions for PMK Diagnosis System
"""

import json
import hashlib
import base64
import random
import string
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Union
import logging

logger = logging.getLogger(__name__)

class JSONEncoder(json.JSONEncoder):
    """Custom JSON encoder for handling special types"""
    
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        if hasattr(obj, '__dict__'):
            return obj.__dict__
        return super().default(obj)

def json_serialize(obj: Any) -> str:
    """Serialize object to JSON string"""
    return json.dumps(obj, cls=JSONEncoder, ensure_ascii=False)

def json_deserialize(json_str: str) -> Any:
    """Deserialize JSON string to object"""
    return json.loads(json_str)

def generate_id(prefix: str = "", length: int = 8) -> str:
    """Generate random ID"""
    chars = string.ascii_letters + string.digits
    random_str = ''.join(random.choice(chars) for _ in range(length))
    return f"{prefix}{random_str}" if prefix else random_str

def generate_case_id(disease_code: str = "PMK") -> str:
    """Generate case ID with timestamp"""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    random_hash = hashlib.md5(str(random.random()).encode()).hexdigest()[:4].upper()
    return f"{disease_code}-{timestamp}-{random_hash}"

def calculate_confidence(base: float, factors: Dict[str, float]) -> float:
    """
    Calculate confidence score with adjustment factors
    
    Args:
        base: Base confidence score
        factors: Dictionary of adjustment factors and their weights
    
    Returns:
        Adjusted confidence score (capped at 100)
    """
    adjusted = base
    
    for factor, weight in factors.items():
        adjusted += weight
    
    # Ensure confidence is between 0 and 100
    adjusted = max(0, min(adjusted, 100))
    return round(adjusted, 2)

def validate_image_file(file_content: bytes, max_size: int = 5 * 1024 * 1024) -> Dict[str, Any]:
    """
    Validate uploaded image file
    
    Args:
        file_content: Raw file content
        max_size: Maximum file size in bytes
    
    Returns:
        Validation result dictionary
    """
    result = {
        "valid": False,
        "message": "",
        "size": len(file_content),
        "type": "unknown"
    }
    
    # Check file size
    if len(file_content) > max_size:
        result["message"] = f"File terlalu besar (maksimal {max_size // 1024 // 1024}MB)"
        return result
    
    # Check if it's a valid image (basic check)
    if len(file_content) < 10:
        result["message"] = "File terlalu kecil untuk menjadi gambar"
        return result
    
    # Try to detect image type from magic bytes
    if file_content.startswith(b'\xff\xd8\xff'):
        result["type"] = "jpeg"
    elif file_content.startswith(b'\x89PNG\r\n\x1a\n'):
        result["type"] = "png"
    elif file_content.startswith(b'GIF'):
        result["type"] = "gif"
    elif file_content.startswith(b'BM'):
        result["type"] = "bmp"
    else:
        result["message"] = "Format gambar tidak didukung (hanya JPG, PNG, GIF, BMP)"
        return result
    
    result["valid"] = True
    result["message"] = f"Gambar {result['type'].upper()} valid"
    return result

def format_file_size(size_in_bytes: int) -> str:
    """Format file size in human-readable format"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_in_bytes < 1024.0:
            return f"{size_in_bytes:.1f} {unit}"
        size_in_bytes /= 1024.0
    return f"{size_in_bytes:.1f} TB"

def create_response(success: bool, data: Any = None, message: str = "", 
                    error: Optional[str] = None, code: int = 200) -> Dict[str, Any]:
    """
    Create standardized API response
    
    Args:
        success: Whether the operation was successful
        data: Response data
        message: Success message
        error: Error message (if any)
        code: HTTP status code
    
    Returns:
        Standardized response dictionary
    """
    response = {
        "success": success,
        "message": message,
        "timestamp": datetime.now().isoformat(),
        "code": code
    }
    
    if data is not None:
        response["data"] = data
    
    if error:
        response["error"] = error
        if code == 200:
            response["code"] = 400
    
    return response

def sanitize_filename(filename: str) -> str:
    """Sanitize filename to prevent directory traversal"""
    # Remove directory components
    filename = filename.replace('..', '').replace('/', '').replace('\\', '')
    
    # Remove potentially dangerous characters
    dangerous_chars = ['<', '>', ':', '"', '|', '?', '*']
    for char in dangerous_chars:
        filename = filename.replace(char, '')
    
    # Limit length
    if len(filename) > 255:
        name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
        filename = name[:200] + '.' + ext
    
    return filename

def log_operation(operation: str, details: Dict[str, Any], level: str = "info"):
    """Log system operation"""
    log_entry = {
        "operation": operation,
        "details": details,
        "timestamp": datetime.now().isoformat()
    }
    
    log_message = json.dumps(log_entry, ensure_ascii=False)
    
    if level == "error":
        logger.error(log_message)
    elif level == "warning":
        logger.warning(log_message)
    elif level == "debug":
        logger.debug(log_message)
    else:
        logger.info(log_message)

def calculate_statistics(data: List[Dict], field: str) -> Dict[str, Any]:
    """Calculate statistics for a field in data"""
    if not data:
        return {
            "count": 0,
            "average": 0,
            "min": 0,
            "max": 0,
            "total": 0
        }
    
    values = [item.get(field, 0) for item in data if field in item]
    
    if not values:
        return {
            "count": 0,
            "average": 0,
            "min": 0,
            "max": 0,
            "total": 0
        }
    
    return {
        "count": len(values),
        "average": sum(values) / len(values),
        "min": min(values),
        "max": max(values),
        "total": sum(values)
    }

def format_datetime(dt: Union[str, datetime], format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
    """Format datetime object or string"""
    if isinstance(dt, str):
        try:
            dt = datetime.fromisoformat(dt.replace('Z', '+00:00'))
        except ValueError:
            return dt
    
    if isinstance(dt, datetime):
        return dt.strftime(format_str)
    
    return str(dt)

def paginate_data(data: List[Any], page: int = 1, per_page: int = 20) -> Dict[str, Any]:
    """Paginate list data"""
    total = len(data)
    total_pages = (total + per_page - 1) // per_page
    page = max(1, min(page, total_pages))
    
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    
    return {
        "data": data[start_idx:end_idx],
        "page": page,
        "per_page": per_page,
        "total": total,
        "total_pages": total_pages,
        "has_prev": page > 1,
        "has_next": page < total_pages
    }

def encrypt_sensitive_data(data: str) -> str:
    """Simple encryption for sensitive data (for demonstration only)"""
    # In production, use proper encryption like Fernet from cryptography
    encoded = base64.b64encode(data.encode()).decode()
    return f"enc:{encoded}"

def decrypt_sensitive_data(encrypted_data: str) -> str:
    """Decrypt sensitive data"""
    if encrypted_data.startswith("enc:"):
        encoded = encrypted_data[4:]
        return base64.b64decode(encoded).decode()
    return encrypted_data

def validate_email(email: str) -> bool:
    """Simple email validation"""
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def validate_phone(phone: str) -> bool:
    """Simple phone number validation"""
    import re
    # Accepts formats: 08123456789, +628123456789, 0812-3456-789
    pattern = r'^(\+62|62|0)8[1-9][0-9]{6,9}$'
    cleaned = re.sub(r'[-\s]', '', phone)
    return bool(re.match(pattern, cleaned))

def create_thumbnail(image_bytes: bytes, size: tuple = (200, 200)) -> bytes:
    """Create thumbnail from image bytes"""
    try:
        from PIL import Image
        import io
        
        image = Image.open(io.BytesIO(image_bytes))
        image.thumbnail(size, Image.Resampling.LANCZOS)
        
        output = io.BytesIO()
        image.save(output, format='JPEG', quality=85)
        
        return output.getvalue()
    except Exception as e:
        logger.error(f"Error creating thumbnail: {str(e)}")
        return image_bytes  # Return original if thumbnail creation fails