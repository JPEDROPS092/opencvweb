from django.db import models
import os
from django.utils import timezone


class ProcessedFile(models.Model):
    FILE_TYPES = (
        ('image', 'Image'),
        ('video', 'Video'),
    )
    
    original_file = models.FileField(upload_to='uploads/')
    processed_file = models.FileField(upload_to='processed/', null=True, blank=True)
    file_type = models.CharField(max_length=10, choices=FILE_TYPES)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return os.path.basename(self.original_file.name)


class ROI(models.Model):
    processed_file = models.ForeignKey(ProcessedFile, on_delete=models.CASCADE, related_name='rois')
    roi_image = models.ImageField(upload_to='rois/')
    x1 = models.IntegerField()
    y1 = models.IntegerField()
    x2 = models.IntegerField()
    y2 = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"ROI for {self.processed_file} at ({self.x1},{self.y1})-({self.x2},{self.y2})"


class VideoSegment(models.Model):
    processed_file = models.ForeignKey(ProcessedFile, on_delete=models.CASCADE, related_name='segments')
    segment_file = models.FileField(upload_to='segments/')
    start_time = models.FloatField()  # in seconds
    end_time = models.FloatField()    # in seconds
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Segment for {self.processed_file} from {self.start_time}s to {self.end_time}s"


class ProcessingTask(models.Model):
    """Model para rastrear tarefas de processamento"""
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    )
    
    MODULE_CHOICES = (
        ('background_removal', 'Background Removal'),
        ('watermark_removal', 'Watermark Removal'),
        ('ocr_preprocessing', 'OCR Preprocessing'),
        ('artistic_filters', 'Artistic Filters'),
        ('video_processing', 'Video Processing'),
        ('data_extraction', 'Data Extraction'),
        ('image_editing', 'Image Editing'),
    )
    
    processed_file = models.ForeignKey(ProcessedFile, on_delete=models.CASCADE, related_name='tasks')
    module = models.CharField(max_length=50, choices=MODULE_CHOICES)
    parameters = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    result_file = models.FileField(upload_to='results/', null=True, blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"Task {self.module} for {self.processed_file} - {self.status}"
