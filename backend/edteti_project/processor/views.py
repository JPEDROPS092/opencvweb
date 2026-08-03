from django.shortcuts import render, get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.reverse import reverse
from .models import ProcessedFile, ROI, VideoSegment, ProcessingTask
from .serializers import ProcessedFileSerializer, ROISerializer, VideoSegmentSerializer, ProcessingTaskSerializer
from .validators import validate_file_content, sanitize_filename
from .modules import (
    BackgroundRemovalModule,
    WatermarkRemovalModule,
    OCRPreprocessingModule,
    ArtisticFiltersModule,
    VideoProcessingModule,
    DataExtractionModule,
    ImageEditingModule
)
import cv2
import numpy as np
from PIL import Image
import os
from django.conf import settings
import tempfile
from django.core.files import File
from django.core.exceptions import ValidationError
import json

@api_view(['GET'])
def health_check(request):
    """Health check endpoint for monitoring"""
    health_status = {
        'status': 'healthy',
        'database': 'unknown',
        'redis': 'unknown',
        'celery': 'unknown',
    }
    
    # Check database connection
    try:
        from django.db import connection
        connection.ensure_connection()
        health_status['database'] = 'connected'
    except Exception as e:
        health_status['database'] = f'error: {str(e)}'
        health_status['status'] = 'unhealthy'
    
    # Check Redis connection
    try:
        from django.core.cache import cache
        cache.set('health_check', 'ok', 10)
        if cache.get('health_check') == 'ok':
            health_status['redis'] = 'connected'
        else:
            health_status['redis'] = 'error: cache test failed'
    except Exception as e:
        health_status['redis'] = f'error: {str(e)}'
    
    # Check Celery (if available)
    try:
        from edteti_project.celery import app as celery_app
        inspector = celery_app.control.inspect()
        stats = inspector.stats()
        if stats:
            health_status['celery'] = f'workers: {len(stats)}'
        else:
            health_status['celery'] = 'no workers'
    except Exception as e:
        health_status['celery'] = f'error: {str(e)}'
    
    status_code = status.HTTP_200_OK if health_status['status'] == 'healthy' else status.HTTP_503_SERVICE_UNAVAILABLE
    return Response(health_status, status=status_code)

@api_view(['GET'])
def api_root(request, format=None):
    """API root endpoint com links para os principais endpoints"""
    return Response({
        'upload': reverse('upload_file', request=request, format=format),
        'files': reverse('file_list', request=request, format=format),
    })

# Variáveis para controle do YOLO
yolo_available = False
YOLO_MODEL_PATH = None

# Função para carregar o modelo YOLO quando necessário
def load_yolo_model():
    global yolo_available, YOLO_MODEL_PATH
    
    if yolo_available:
        # Se já verificamos que o YOLO está disponível, retorne True
        return True
        
    try:
        # Importa o YOLO apenas quando necessário
        from ultralytics import YOLO
        import os.path
        
        # Verificar se existe um modelo personalizado
        model_path = os.path.join(settings.BASE_DIR, 'models', 'modelo_personalizado.pt')
        default_model_path = "yolov8n.pt"  # Modelo padrão caso não exista um personalizado
        
        if os.path.exists(model_path):
            YOLO_MODEL_PATH = model_path
        else:
            YOLO_MODEL_PATH = default_model_path
            
        # Testa se consegue criar uma instância do modelo
        # Isso vai falhar se houver problemas com o PyTorch
        try:
            _ = YOLO(YOLO_MODEL_PATH)
            yolo_available = True
            return True
        except Exception as e:
            print(f"Erro ao carregar o modelo YOLO: {e}")
            yolo_available = False
            return False
            
    except ImportError as e:
        print(f"Erro ao importar YOLO: {e}")
        yolo_available = False
        return False

@api_view(['POST'])
def upload_file(request):
    """
    Upload a file (image or video) with validation.
    """
    file_obj = request.FILES.get('file')
    file_type = request.data.get('file_type')
    
    if not file_obj or not file_type:
        return Response(
            {'error': 'File and file type are required'}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Validate file type
    if file_type not in ['image', 'video']:
        return Response(
            {'error': 'file_type must be either "image" or "video"'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Validate file content
    try:
        validate_file_content(file_obj, file_type)
    except ValidationError as e:
        return Response(
            {'error': str(e.message)},
            status=status.HTTP_400_BAD_REQUEST
        )
    except Exception as e:
        return Response(
            {'error': f'Validation error: {str(e)}'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Create processed file instance
    try:
        processed_file = ProcessedFile(
            original_file=file_obj,
            file_type=file_type
        )
        
        # Add user tracking if authenticated
        if request.user.is_authenticated:
            processed_file.user = request.user
        
        processed_file.save()
        
        serializer = ProcessedFileSerializer(processed_file, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        return Response(
            {'error': f'Failed to save file: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['GET'])
def file_list(request):
    files = ProcessedFile.objects.all().order_by('-created_at')
    serializer = ProcessedFileSerializer(files, many=True, context={'request': request})
    return Response(serializer.data)

@api_view(['GET', 'DELETE'])
def file_detail(request, pk):
    processed_file = get_object_or_404(ProcessedFile, pk=pk)
    
    if request.method == 'DELETE':
        processed_file.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    
    serializer = ProcessedFileSerializer(processed_file, context={'request': request})
    return Response(serializer.data)

@api_view(['POST'])
def apply_filter(request, pk, filter_type):
    processed_file = get_object_or_404(ProcessedFile, pk=pk)
    
    # Read the image or video
    file_path = processed_file.original_file.path
    
    if processed_file.file_type == 'image':
        # Process image
        img = cv2.imread(file_path)
        
        if filter_type == 'blur':
            result = cv2.GaussianBlur(img, (5, 5), 0)
        elif filter_type == 'sharpen':
            kernel = np.array([[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]])
            result = cv2.filter2D(img, -1, kernel)
        elif filter_type == 'emboss':
            kernel = np.array([[-2, -1, 0], [-1, 1, 1], [0, 1, 2]])
            result = cv2.filter2D(img, -1, kernel)
        elif filter_type == 'laplacian':
            result = cv2.Laplacian(img, cv2.CV_64F).astype(np.uint8)
        elif filter_type == 'canny':
            result = cv2.Canny(img, 100, 200)
            result = cv2.cvtColor(result, cv2.COLOR_GRAY2BGR)
        elif filter_type == 'sobel':
            grad_x = cv2.Sobel(img, cv2.CV_64F, 1, 0, ksize=3)
            grad_y = cv2.Sobel(img, cv2.CV_64F, 0, 1, ksize=3)
            abs_grad_x = cv2.convertScaleAbs(grad_x)
            abs_grad_y = cv2.convertScaleAbs(grad_y)
            result = cv2.addWeighted(abs_grad_x, 0.5, abs_grad_y, 0.5, 0)
        elif filter_type == 'grayscale':
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            result = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        elif filter_type == 'binary':
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            _, result = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)
            result = cv2.cvtColor(result, cv2.COLOR_GRAY2BGR)
        elif filter_type == 'detect_objects':
            if load_yolo_model():
                # Importa o YOLO apenas quando necessário
                from ultralytics import YOLO
                model = YOLO(YOLO_MODEL_PATH)
                results = model(img, conf=0.5)
                result = results[0].plot()
            else:
                return Response({'error': 'YOLOv8 não está disponível ou ocorreu um erro ao carregar o modelo'}, 
                              status=status.HTTP_400_BAD_REQUEST)
        else:
            return Response({'error': f'Filter type {filter_type} not supported'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        # Save the processed image
        output_path = os.path.join(settings.MEDIA_ROOT, 'processed', f'processed_{processed_file.id}.jpg')
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        cv2.imwrite(output_path, result)
        
        with open(output_path, 'rb') as f:
            processed_file.processed_file.save(f'processed_{processed_file.id}.jpg', File(f), save=True)
        
    elif processed_file.file_type == 'video':
        # For video processing, we'll need more complex logic
        cap = cv2.VideoCapture(file_path)
        
        # Get video properties
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        # Create output video writer
        output_path = os.path.join(settings.MEDIA_ROOT, 'processed', f'processed_{processed_file.id}.mp4')
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
                
            # Apply filter to each frame
            if filter_type == 'blur':
                frame = cv2.GaussianBlur(frame, (5, 5), 0)
            elif filter_type == 'sharpen':
                kernel = np.array([[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]])
                frame = cv2.filter2D(frame, -1, kernel)
            elif filter_type == 'emboss':
                kernel = np.array([[-2, -1, 0], [-1, 1, 1], [0, 1, 2]])
                frame = cv2.filter2D(frame, -1, kernel)
            elif filter_type == 'laplacian':
                frame = cv2.Laplacian(frame, cv2.CV_64F).astype(np.uint8)
            elif filter_type == 'canny':
                frame = cv2.Canny(frame, 100, 200)
                frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
            elif filter_type == 'sobel':
                grad_x = cv2.Sobel(frame, cv2.CV_64F, 1, 0, ksize=3)
                grad_y = cv2.Sobel(frame, cv2.CV_64F, 0, 1, ksize=3)
                abs_grad_x = cv2.convertScaleAbs(grad_x)
                abs_grad_y = cv2.convertScaleAbs(grad_y)
                frame = cv2.addWeighted(abs_grad_x, 0.5, abs_grad_y, 0.5, 0)
            elif filter_type == 'grayscale':
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                frame = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
            elif filter_type == 'binary':
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                _, frame = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)
                frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
            elif filter_type == 'detect_objects':
                if load_yolo_model():
                    # Importa o YOLO apenas quando necessário
                    from ultralytics import YOLO
                    model = YOLO(YOLO_MODEL_PATH)
                    results = model(frame, conf=0.5)
                    frame = results[0].plot()
                else:
                    return Response({'error': 'YOLOv8 não está disponível ou ocorreu um erro ao carregar o modelo'}, 
                                  status=status.HTTP_400_BAD_REQUEST)
                
            out.write(frame)
            
        cap.release()
        out.release()
        
        with open(output_path, 'rb') as f:
            processed_file.processed_file.save(f'processed_{processed_file.id}.mp4', File(f), save=True)
    
    serializer = ProcessedFileSerializer(processed_file, context={'request': request})
    return Response(serializer.data)

@api_view(['POST'])
def extract_roi(request, pk):
    processed_file = get_object_or_404(ProcessedFile, pk=pk)
    
    # Get ROI coordinates from request
    try:
        data = request.data
        x1 = int(data.get('x1'))
        y1 = int(data.get('y1'))
        x2 = int(data.get('x2'))
        y2 = int(data.get('y2'))
    except (TypeError, ValueError):
        return Response({'error': 'Invalid ROI coordinates'}, status=status.HTTP_400_BAD_REQUEST)
    
    # Read the image
    if processed_file.file_type != 'image':
        return Response({'error': 'ROI extraction only supported for images'}, 
                      status=status.HTTP_400_BAD_REQUEST)
    
    img = cv2.imread(processed_file.original_file.path)
    
    # Extract ROI
    roi_img = img[min(y1,y2):max(y1,y2), min(x1,x2):max(x1,x2)]
    
    # Save ROI
    output_path = os.path.join(settings.MEDIA_ROOT, 'rois', f'roi_{processed_file.id}_{len(processed_file.rois.all())}.jpg')
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    cv2.imwrite(output_path, roi_img)
    
    # Create ROI object
    roi = ROI(
        processed_file=processed_file,
        x1=min(x1, x2),
        y1=min(y1, y2),
        x2=max(x1, x2),
        y2=max(y1, y2)
    )
    
    with open(output_path, 'rb') as f:
        roi.roi_image.save(f'roi_{processed_file.id}_{len(processed_file.rois.all())}.jpg', File(f), save=True)
    
    serializer = ROISerializer(roi)
    return Response(serializer.data, status=status.HTTP_201_CREATED)

@api_view(['POST'])
def create_video_segment(request, pk):
    processed_file = get_object_or_404(ProcessedFile, pk=pk)
    
    # Check if it's a video
    if processed_file.file_type != 'video':
        return Response({'error': 'Video segmentation only supported for videos'}, 
                      status=status.HTTP_400_BAD_REQUEST)
    
    # Get segment times from request
    try:
        data = request.data
        start_time = float(data.get('start_time'))
        end_time = float(data.get('end_time'))
    except (TypeError, ValueError):
        return Response({'error': 'Invalid segment times'}, status=status.HTTP_400_BAD_REQUEST)
    
    # Open the video
    cap = cv2.VideoCapture(processed_file.original_file.path)
    
    # Get video properties
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    
    # Create output video writer
    output_path = os.path.join(settings.MEDIA_ROOT, 'segments', 
                             f'segment_{processed_file.id}_{len(processed_file.segments.all())}.mp4')
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    # Set position to start time
    cap.set(cv2.CAP_PROP_POS_MSEC, start_time * 1000)
    
    # Read and write frames until end time
    while cap.get(cv2.CAP_PROP_POS_MSEC) < end_time * 1000:
        ret, frame = cap.read()
        if not ret:
            break
        out.write(frame)
    
    cap.release()
    out.release()
    
    # Create segment object
    segment = VideoSegment(
        processed_file=processed_file,
        start_time=start_time,
        end_time=end_time
    )
    
    with open(output_path, 'rb') as f:
        segment.segment_file.save(
            f'segment_{processed_file.id}_{len(processed_file.segments.all())}.mp4', 
            File(f), save=True
        )
    
    serializer = VideoSegmentSerializer(segment)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


# ============================================
# Novos endpoints para os módulos avançados
# ============================================

@api_view(['POST'])
def process_background_removal(request, pk):
    """Remove fundo da imagem"""
    processed_file = get_object_or_404(ProcessedFile, pk=pk)
    
    if processed_file.file_type != 'image':
        return Response({'error': 'Background removal only supported for images'}, 
                      status=status.HTTP_400_BAD_REQUEST)
    
    # Cria task de processamento
    task = ProcessingTask.objects.create(
        processed_file=processed_file,
        module='background_removal',
        parameters=request.data,
        status='processing'
    )
    
    try:
        module = BackgroundRemovalModule()
        
        # Extrai parâmetros
        method = request.data.get('method', 'auto')
        bg_color = request.data.get('background_color')
        bg_image_path = request.data.get('background_image')
        refine_edges = request.data.get('refine_edges', True)
        sensitivity = float(request.data.get('sensitivity', 0.5))
        
        background_color = None
        if bg_color:
            background_color = tuple(map(int, bg_color.split(',')))
        
        # Processa imagem
        result = module.remove_background(
            processed_file.original_file.path,
            method=method,
            background_color=background_color,
            background_image=bg_image_path,
            refine_edges=refine_edges,
            sensitivity=sensitivity
        )
        
        # Salva resultado
        output_path = os.path.join(settings.MEDIA_ROOT, 'results', f'bg_removed_{processed_file.id}.png')
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        cv2.imwrite(output_path, result)
        
        with open(output_path, 'rb') as f:
            task.result_file.save(f'bg_removed_{processed_file.id}.png', File(f), save=True)
        
        task.status = 'completed'
        task.completed_at = timezone.now()
        task.save()
        
        serializer = ProcessingTaskSerializer(task)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    except Exception as e:
        task.status = 'failed'
        task.error_message = str(e)
        task.save()
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def process_watermark_removal(request, pk):
    """Remove marca d'água da imagem"""
    processed_file = get_object_or_404(ProcessedFile, pk=pk)
    
    if processed_file.file_type != 'image':
        return Response({'error': 'Watermark removal only supported for images'}, 
                      status=status.HTTP_400_BAD_REQUEST)
    
    task = ProcessingTask.objects.create(
        processed_file=processed_file,
        module='watermark_removal',
        parameters=request.data,
        status='processing'
    )
    
    try:
        module = WatermarkRemovalModule()
        
        bbox = request.data.get('bbox')
        method = request.data.get('method', 'telea')
        radius = int(request.data.get('radius', 3))
        
        bbox_list = None
        if bbox:
            bbox_list = list(map(int, bbox.split(',')))
        
        result = module.remove_watermark(
            processed_file.original_file.path,
            bbox=bbox_list,
            method=method,
            radius=radius
        )
        
        output_path = os.path.join(settings.MEDIA_ROOT, 'results', f'watermark_removed_{processed_file.id}.jpg')
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        cv2.imwrite(output_path, result)
        
        with open(output_path, 'rb') as f:
            task.result_file.save(f'watermark_removed_{processed_file.id}.jpg', File(f), save=True)
        
        task.status = 'completed'
        task.completed_at = timezone.now()
        task.save()
        
        serializer = ProcessingTaskSerializer(task)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    except Exception as e:
        task.status = 'failed'
        task.error_message = str(e)
        task.save()
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def process_ocr_preprocessing(request, pk):
    """Pré-processa imagem para OCR"""
    processed_file = get_object_or_404(ProcessedFile, pk=pk)
    
    if processed_file.file_type != 'image':
        return Response({'error': 'OCR preprocessing only supported for images'}, 
                      status=status.HTTP_400_BAD_REQUEST)
    
    task = ProcessingTask.objects.create(
        processed_file=processed_file,
        module='ocr_preprocessing',
        parameters=request.data,
        status='processing'
    )
    
    try:
        module = OCRPreprocessingModule()
        
        mode = request.data.get('mode', 'document')
        deskew = request.data.get('deskew', True)
        denoise = request.data.get('denoise', True)
        enhance_contrast = request.data.get('enhance_contrast', True)
        
        result = module.preprocess_for_ocr(
            processed_file.original_file.path,
            mode=mode,
            deskew=deskew,
            denoise=denoise,
            enhance_contrast=enhance_contrast
        )
        
        output_path = os.path.join(settings.MEDIA_ROOT, 'results', f'ocr_processed_{processed_file.id}.jpg')
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        cv2.imwrite(output_path, result)
        
        with open(output_path, 'rb') as f:
            task.result_file.save(f'ocr_processed_{processed_file.id}.jpg', File(f), save=True)
        
        task.status = 'completed'
        task.completed_at = timezone.now()
        task.save()
        
        serializer = ProcessingTaskSerializer(task)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    except Exception as e:
        task.status = 'failed'
        task.error_message = str(e)
        task.save()
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def process_artistic_filter(request, pk):
    """Aplica filtro artístico"""
    processed_file = get_object_or_404(ProcessedFile, pk=pk)
    
    if processed_file.file_type != 'image':
        return Response({'error': 'Artistic filters only supported for images'}, 
                      status=status.HTTP_400_BAD_REQUEST)
    
    task = ProcessingTask.objects.create(
        processed_file=processed_file,
        module='artistic_filters',
        parameters=request.data,
        status='processing'
    )
    
    try:
        module = ArtisticFiltersModule()
        
        filter_name = request.data.get('filter', 'cartoon')
        
        result = module.apply_filter(processed_file.original_file.path, filter_name)
        
        output_path = os.path.join(settings.MEDIA_ROOT, 'results', f'artistic_{processed_file.id}_{filter_name}.jpg')
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        cv2.imwrite(output_path, result)
        
        with open(output_path, 'rb') as f:
            task.result_file.save(f'artistic_{processed_file.id}_{filter_name}.jpg', File(f), save=True)
        
        task.status = 'completed'
        task.completed_at = timezone.now()
        task.save()
        
        serializer = ProcessingTaskSerializer(task)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    except Exception as e:
        task.status = 'failed'
        task.error_message = str(e)
        task.save()
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def process_video_stabilization(request, pk):
    """Estabiliza vídeo"""
    processed_file = get_object_or_404(ProcessedFile, pk=pk)
    
    if processed_file.file_type != 'video':
        return Response({'error': 'Video stabilization only supported for videos'}, 
                      status=status.HTTP_400_BAD_REQUEST)
    
    task = ProcessingTask.objects.create(
        processed_file=processed_file,
        module='video_processing',
        parameters=request.data,
        status='processing'
    )
    
    try:
        module = VideoProcessingModule()
        
        output_path = os.path.join(settings.MEDIA_ROOT, 'results', f'stabilized_{processed_file.id}.mp4')
        result = module.stabilize_video(processed_file.original_file.path, output_path)
        
        with open(result, 'rb') as f:
            task.result_file.save(f'stabilized_{processed_file.id}.mp4', File(f), save=True)
        
        task.status = 'completed'
        task.completed_at = timezone.now()
        task.save()
        
        serializer = ProcessingTaskSerializer(task)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    except Exception as e:
        task.status = 'failed'
        task.error_message = str(e)
        task.save()
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def extract_data(request, pk):
    """Extrai dados da imagem (OCR, faces, QR code, etc.)"""
    processed_file = get_object_or_404(ProcessedFile, pk=pk)
    
    if processed_file.file_type != 'image':
        return Response({'error': 'Data extraction only supported for images'}, 
                      status=status.HTTP_400_BAD_REQUEST)
    
    extraction_type = request.data.get('type', 'ocr')
    
    try:
        module = DataExtractionModule()
        
        if extraction_type == 'ocr':
            languages = request.data.get('languages', ['en', 'pt'])
            result = module.extract_text_ocr(processed_file.original_file.path, languages=languages)
            return Response({'text': result})
        
        elif extraction_type == 'faces':
            result = module.detect_faces(processed_file.original_file.path)
            return Response({'faces': result})
        
        elif extraction_type == 'qr_code':
            result = module.read_qr_code(processed_file.original_file.path)
            return Response({'qr_codes': result})
        
        elif extraction_type == 'barcode':
            result = module.read_barcode(processed_file.original_file.path)
            return Response({'barcodes': result})
        
        elif extraction_type == 'exif':
            result = module.extract_exif_metadata(processed_file.original_file.path)
            return Response({'metadata': result})
        
        elif extraction_type == 'quality':
            result = module.analyze_image_quality(processed_file.original_file.path)
            return Response({'quality': result})
        
        else:
            return Response({'error': f'Extraction type {extraction_type} not supported'}, 
                          status=status.HTTP_400_BAD_REQUEST)
    
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def process_image_editing(request, pk):
    """Aplica edição avançada na imagem"""
    processed_file = get_object_or_404(ProcessedFile, pk=pk)
    
    if processed_file.file_type != 'image':
        return Response({'error': 'Image editing only supported for images'}, 
                      status=status.HTTP_400_BAD_REQUEST)
    
    task = ProcessingTask.objects.create(
        processed_file=processed_file,
        module='image_editing',
        parameters=request.data,
        status='processing'
    )
    
    try:
        module = ImageEditingModule()
        edit_type = request.data.get('edit_type', 'adjust')
        
        if edit_type == 'crop_rotate':
            angle = float(request.data.get('angle', 0))
            crop_box = request.data.get('crop_box')
            if crop_box:
                crop_box = list(map(int, crop_box.split(',')))
            result = module.crop_and_rotate(processed_file.original_file.path, angle, crop_box)
        
        elif edit_type == 'brightness_contrast':
            brightness = int(request.data.get('brightness', 0))
            contrast = int(request.data.get('contrast', 0))
            result = module.adjust_brightness_contrast(processed_file.original_file.path, brightness, contrast)
        
        elif edit_type == 'hsv':
            hue = int(request.data.get('hue', 0))
            saturation = int(request.data.get('saturation', 0))
            value = int(request.data.get('value', 0))
            result = module.adjust_hsv(processed_file.original_file.path, hue, saturation, value)
        
        elif edit_type == 'red_eye':
            result = module.red_eye_correction(processed_file.original_file.path)
        
        else:
            return Response({'error': f'Edit type {edit_type} not supported'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        output_path = os.path.join(settings.MEDIA_ROOT, 'results', f'edited_{processed_file.id}.jpg')
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        cv2.imwrite(output_path, result)
        
        with open(output_path, 'rb') as f:
            task.result_file.save(f'edited_{processed_file.id}.jpg', File(f), save=True)
        
        task.status = 'completed'
        task.completed_at = timezone.now()
        task.save()
        
        serializer = ProcessingTaskSerializer(task)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    except Exception as e:
        task.status = 'failed'
        task.error_message = str(e)
        task.save()
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
def task_list(request, pk=None):
    """Lista tarefas de processamento"""
    if pk:
        task = get_object_or_404(ProcessingTask, pk=pk)
        serializer = ProcessingTaskSerializer(task, context={'request': request})
    else:
        tasks = ProcessingTask.objects.all().order_by('-created_at')
        serializer = ProcessingTaskSerializer(tasks, many=True, context={'request': request})
    return Response(serializer.data)
