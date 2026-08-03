"""
File upload validators for processor app.
"""

import os
import mimetypes
from django.core.exceptions import ValidationError
from django.conf import settings
import magic


# Maximum file size: 100 MB
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100 MB in bytes

# Maximum image dimensions
MAX_IMAGE_WIDTH = 8000
MAX_IMAGE_HEIGHT = 8000

# Allowed MIME types
ALLOWED_IMAGE_TYPES = [
    'image/jpeg',
    'image/jpg',
    'image/png',
    'image/gif',
    'image/bmp',
    'image/webp',
]

ALLOWED_VIDEO_TYPES = [
    'video/mp4',
    'video/avi',
    'video/mov',
    'video/quicktime',
    'video/x-msvideo',
    'video/x-matroska',
]


def validate_file_size(file_obj, file_type='image'):
    """
    Validate file size is within acceptable limits.
    
    Args:
        file_obj: UploadedFile object
        file_type: 'image' or 'video'
    
    Raises:
        ValidationError: If file is too large
    """
    max_size = MAX_FILE_SIZE
    
    if file_obj.size > max_size:
        max_size_mb = max_size / (1024 * 1024)
        raise ValidationError(
            f'File size ({file_obj.size / (1024 * 1024):.2f} MB) exceeds '
            f'maximum allowed size of {max_size_mb:.0f} MB.'
        )


def validate_mime_type(file_obj, file_type='image'):
    """
    Validate file MIME type using python-magic for accurate detection.
    
    Args:
        file_obj: UploadedFile object
        file_type: 'image' or 'video'
    
    Raises:
        ValidationError: If MIME type is not allowed
    """
    # Read first chunk to detect MIME type
    file_obj.seek(0)
    file_content = file_obj.read(2048)
    file_obj.seek(0)
    
    # Detect actual MIME type
    mime = magic.Magic(mime=True)
    detected_mime = mime.from_buffer(file_content)
    
    # Check against allowed types
    allowed_types = ALLOWED_IMAGE_TYPES if file_type == 'image' else ALLOWED_VIDEO_TYPES
    
    if detected_mime not in allowed_types:
        raise ValidationError(
            f'File type "{detected_mime}" is not supported. '
            f'Allowed types for {file_type}: {", ".join(allowed_types)}'
        )


def validate_image_dimensions(file_obj):
    """
    Validate image dimensions are within acceptable limits.
    
    Args:
        file_obj: UploadedFile object
    
    Raises:
        ValidationError: If dimensions are too large
    """
    try:
        from PIL import Image
        
        file_obj.seek(0)
        img = Image.open(file_obj)
        width, height = img.size
        file_obj.seek(0)
        
        if width > MAX_IMAGE_WIDTH or height > MAX_IMAGE_HEIGHT:
            raise ValidationError(
                f'Image dimensions ({width}x{height}) exceed maximum '
                f'allowed dimensions of {MAX_IMAGE_WIDTH}x{MAX_IMAGE_HEIGHT} pixels.'
            )
            
    except Exception as e:
        if isinstance(e, ValidationError):
            raise
        raise ValidationError(f'Could not validate image dimensions: {str(e)}')


def sanitize_filename(filename):
    """
    Sanitize filename to prevent path traversal and other attacks.
    
    Args:
        filename: Original filename
    
    Returns:
        str: Sanitized filename
    """
    # Remove any directory components
    filename = os.path.basename(filename)
    
    # Remove any null bytes
    filename = filename.replace('\x00', '')
    
    # Replace dangerous characters
    dangerous_chars = ['..', '/', '\\', '\0', '\n', '\r']
    for char in dangerous_chars:
        filename = filename.replace(char, '_')
    
    # Limit filename length
    name, ext = os.path.splitext(filename)
    if len(name) > 100:
        name = name[:100]
    
    return name + ext


def validate_video_duration(file_path, max_duration_seconds=600):
    """
    Validate video duration is within acceptable limits.
    
    Args:
        file_path: Path to video file
        max_duration_seconds: Maximum allowed duration (default: 10 minutes)
    
    Raises:
        ValidationError: If video is too long
    """
    try:
        import cv2
        
        cap = cv2.VideoCapture(file_path)
        if not cap.isOpened():
            raise ValidationError('Could not open video file for validation.')
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
        duration = frame_count / fps if fps > 0 else 0
        
        cap.release()
        
        if duration > max_duration_seconds:
            raise ValidationError(
                f'Video duration ({duration:.1f}s) exceeds maximum '
                f'allowed duration of {max_duration_seconds}s.'
            )
            
    except Exception as e:
        if isinstance(e, ValidationError):
            raise
        # Don't fail validation if we can't check duration
        pass


def validate_file_content(file_obj, file_type='image'):
    """
    Perform comprehensive file validation.
    
    Args:
        file_obj: UploadedFile object
        file_type: 'image' or 'video'
    
    Raises:
        ValidationError: If any validation fails
    """
    # Sanitize filename
    file_obj.name = sanitize_filename(file_obj.name)
    
    # Validate file size
    validate_file_size(file_obj, file_type)
    
    # Validate MIME type
    validate_mime_type(file_obj, file_type)
    
    # Validate image dimensions (for images only)
    if file_type == 'image':
        validate_image_dimensions(file_obj)
