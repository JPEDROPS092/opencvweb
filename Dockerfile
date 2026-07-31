# Dockerfile para OpenCV Web - Processador de Imagens e Vídeos
FROM python:3.10-slim

# Define working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxrender1 \
    libxext6 \
    libhdf5-dev \
    ffmpeg \
    libavcodec-dev \
    libavformat-dev \
    libswscale-dev \
    libjpeg-dev \
    zlib1g-dev \
    libpng-dev \
    libtiff-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY backend/edteti_project/requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Install additional ML/AI packages for advanced modules
RUN pip install --no-cache-dir \
    rembg \
    mediapipe \
    easyocr \
    face_recognition \
    ultralytics

# Copy the rest of the application
COPY backend/edteti_project/ .

# Create necessary directories
RUN mkdir -p media/uploads media/processed media/rois media/segments media/results staticfiles

# Collect static files
RUN python manage.py collectstatic --noinput

# Expose port
EXPOSE 8000

# Run migrations and start server
CMD ["sh", "-c", "python manage.py migrate && python manage.py runserver 0.0.0.0:8000"]
