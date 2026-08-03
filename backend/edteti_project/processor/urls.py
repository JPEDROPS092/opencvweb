from django.urls import path
from . import views

urlpatterns = [
    path('', views.api_root, name='api-root'),
    
    # Health check
    path('health/', views.health_check, name='health_check'),
    
    # File management
    path('upload/', views.upload_file, name='upload_file'),
    path('files/', views.file_list, name='file_list'),
    path('files/<int:pk>/', views.file_detail, name='file_detail'),
    path('apply-filter/<int:pk>/<str:filter_type>/', views.apply_filter, name='apply_filter'),
    path('extract-roi/<int:pk>/', views.extract_roi, name='extract_roi'),
    path('video-segment/<int:pk>/', views.create_video_segment, name='create_video_segment'),
    
    # Novos endpoints para módulos avançados
    path('background-removal/<int:pk>/', views.process_background_removal, name='process_background_removal'),
    path('watermark-removal/<int:pk>/', views.process_watermark_removal, name='process_watermark_removal'),
    path('ocr-preprocessing/<int:pk>/', views.process_ocr_preprocessing, name='process_ocr_preprocessing'),
    path('artistic-filter/<int:pk>/', views.process_artistic_filter, name='process_artistic_filter'),
    path('video-stabilization/<int:pk>/', views.process_video_stabilization, name='process_video_stabilization'),
    path('extract-data/<int:pk>/', views.extract_data, name='extract_data'),
    path('image-editing/<int:pk>/', views.process_image_editing, name='process_image_editing'),
    path('tasks/', views.task_list, name='task_list'),
    path('tasks/<int:pk>/', views.task_list, name='task_detail'),
]
