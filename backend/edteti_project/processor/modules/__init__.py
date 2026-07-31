"""
Módulos de processamento de imagem e vídeo para OpenCV Web
"""

from .background_removal import BackgroundRemovalModule
from .watermark_removal import WatermarkRemovalModule
from .ocr_preprocessing import OCRPreprocessingModule
from .artistic_filters import ArtisticFiltersModule
from .video_processing import VideoProcessingModule
from .data_extraction import DataExtractionModule
from .image_editing import ImageEditingModule

__all__ = [
    'BackgroundRemovalModule',
    'WatermarkRemovalModule',
    'OCRPreprocessingModule',
    'ArtisticFiltersModule',
    'VideoProcessingModule',
    'DataExtractionModule',
    'ImageEditingModule',
]
