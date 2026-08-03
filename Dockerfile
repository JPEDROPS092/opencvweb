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

# Install Python dependencies (all packages now in requirements.txt)
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY backend/edteti_project/ .

# Create necessary directories
RUN mkdir -p media/uploads media/processed media/rois media/segments media/results staticfiles logs

# Make scripts executable
RUN chmod +x scripts/run_migrations.sh || true

# Expose port
EXPOSE 8000

# Default command (can be overridden in docker-compose)
CMD ["gunicorn", "edteti_project.wsgi:application", "-c", "gunicorn.conf.py"]
