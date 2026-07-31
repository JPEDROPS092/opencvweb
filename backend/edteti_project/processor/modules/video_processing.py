"""
Módulo 5: Processamento Avançado de Vídeos

Recursos avançados para edição e análise de vídeos.
"""

import cv2
import numpy as np
import os


class VideoProcessingModule:
    """
    Módulo para processamento avançado de vídeos.
    
    Funcionalidades:
    - Estabilização de vídeo
    - Rastreamento de objetos em movimento
    - Extração de cenas e keyframes
    - Redução de ruído temporal
    - Detecção de movimentos
    - Correção de cor automática
    """
    
    def __init__(self):
        pass
    
    def stabilize_video(self, video_path, output_path=None):
        """
        Estabiliza vídeo usando transformação afim entre frames.
        
        Args:
            video_path: Caminho do vídeo de entrada
            output_path: Caminho do vídeo de saída (opcional)
        
        Returns:
            str: Caminho do vídeo estabilizado
        """
        if output_path is None:
            output_path = video_path.replace('.mp4', '_stabilized.mp4')
        
        cap = cv2.VideoCapture(video_path)
        
        # Lê primeiro frame
        ret, prev_frame = cap.read()
        if not ret:
            raise ValueError("Não foi possível ler o vídeo")
        
        prev_gray = cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY)
        
        # Armazena transformações
        transformations = []
        frame_count = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            curr_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Encontra features e matching
            orb = cv2.ORB_create()
            keypoints1, descriptors1 = orb.detectAndCompute(prev_gray, None)
            keypoints2, descriptors2 = orb.detectAndCompute(curr_gray, None)
            
            if descriptors1 is not None and descriptors2 is not None:
                # Match de features
                bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
                matches = bf.match(descriptors1, descriptors2)
                
                if len(matches) > 10:
                    # Ordena matches por distância
                    matches = sorted(matches, key=lambda x: x.distance)
                    
                    # Extrai pontos
                    src_pts = np.float32([keypoints1[m.queryIdx].pt for m in matches]).reshape(-1, 1, 2)
                    dst_pts = np.float32([keypoints2[m.trainIdx].pt for m in matches]).reshape(-1, 1, 2)
                    
                    # Calcula transformação afim
                    M, _ = cv2.estimateAffinePartialTransform(src_pts, dst_pts)
                    transformations.append(M)
                else:
                    transformations.append(np.eye(2, 3, dtype=np.float32))
            else:
                transformations.append(np.eye(2, 3, dtype=np.float32))
            
            prev_gray = curr_gray
            frame_count += 1
        
        cap.release()
        
        # Aplica transformações suavizadas
        self._apply_transformations(video_path, output_path, transformations)
        
        return output_path
    
    def _apply_transformations(self, video_path, output_path, transformations):
        """Aplica transformações para estabilizar vídeo"""
        cap = cv2.VideoCapture(video_path)
        
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        
        # Acumula transformações com suavização
        trajectory_x = [0]
        trajectory_y = [0]
        trajectory_a = [0]
        
        for t in transformations:
            if len(t) == 2:
                dx, dy = t[0, 2], t[1, 2]
                da = np.arctan2(t[1, 0], t[0, 0]) if t[0, 0] != 0 else 0
                
                trajectory_x.append(trajectory_x[-1] + dx)
                trajectory_y.append(trajectory_y[-1] + dy)
                trajectory_a.append(trajectory_a[-1] + da)
        
        # Suaviza trajetória
        smoothed_x = self._smooth_trajectory(trajectory_x)
        smoothed_y = self._smooth_trajectory(trajectory_y)
        smoothed_a = self._smooth_trajectory(trajectory_a)
        
        # Reescreve vídeo com transformações suavizadas
        frame_idx = 0
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            if frame_idx < len(transformations):
                # Calcula transformação suavizada
                dx = smoothed_x[frame_idx] - trajectory_x[frame_idx]
                dy = smoothed_y[frame_idx] - trajectory_y[frame_idx]
                da = smoothed_a[frame_idx] - trajectory_a[frame_idx]
                
                M = np.array([
                    [np.cos(da), -np.sin(da), dx],
                    [np.sin(da), np.cos(da), dy]
                ], dtype=np.float32)
                
                # Aplica transformação
                stabilized = cv2.warpAffine(frame, M, (width, height))
                out.write(stabilized)
            
            frame_idx += 1
        
        cap.release()
        out.release()
    
    def _smooth_trajectory(self, trajectory, window_size=30):
        """Suaviza trajetória usando média móvel"""
        smoothed = []
        for i in range(len(trajectory)):
            start = max(0, i - window_size // 2)
            end = min(len(trajectory), i + window_size // 2)
            avg = sum(trajectory[start:end]) / (end - start)
            smoothed.append(avg)
        return smoothed
    
    def detect_motion(self, video_path, threshold=25):
        """
        Detecta movimento em vídeo.
        
        Args:
            video_path: Caminho do vídeo
            threshold: Threshold para detecção de movimento
        
        Returns:
            list: Lista de timestamps onde movimento foi detectado
        """
        cap = cv2.VideoCapture(video_path)
        
        ret, prev_frame = cap.read()
        if not ret:
            return []
        
        prev_gray = cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY)
        prev_gray = cv2.GaussianBlur(prev_gray, (21, 21), 0)
        
        motion_timestamps = []
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_num = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            curr_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            curr_gray = cv2.GaussianBlur(curr_gray, (21, 21), 0)
            
            # Calcula diferença entre frames
            diff = cv2.absdiff(prev_gray, curr_gray)
            _, thresh = cv2.threshold(diff, threshold, 255, cv2.THRESH_BINARY)
            
            # Dilata para conectar regiões
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            dilated = cv2.dilate(thresh, kernel, iterations=2)
            
            # Verifica se há movimento significativo
            if cv2.countNonZero(dilated) > 500:
                timestamp = frame_num / fps
                motion_timestamps.append(timestamp)
            
            prev_gray = curr_gray
            frame_num += 1
        
        cap.release()
        return motion_timestamps
    
    def extract_keyframes(self, video_path, method='content', threshold=0.6):
        """
        Extrai keyframes do vídeo.
        
        Args:
            video_path: Caminho do vídeo
            method: Método de extração ('content', 'time')
            threshold: Threshold para detecção de mudança de cena
        
        Returns:
            list: Lista de frames chave
        """
        cap = cv2.VideoCapture(video_path)
        
        keyframes = []
        prev_histogram = None
        frame_num = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            if method == 'content':
                # Calcula histograma
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
                
                if prev_histogram is not None:
                    # Compara com histograma anterior
                    correlation = cv2.compareHist(prev_histogram, hist, cv2.HISTCMP_CORREL)
                    
                    if correlation < threshold:
                        # Mudança de cena detectada
                        keyframes.append((frame_num, frame.copy()))
                
                prev_histogram = hist
            
            elif method == 'time':
                # Extrai frame a cada X segundos
                fps = cap.get(cv2.CAP_PROP_FPS)
                if frame_num % int(fps * 5) == 0:  # A cada 5 segundos
                    keyframes.append((frame_num, frame.copy()))
            
            frame_num += 1
        
        cap.release()
        return keyframes
    
    def reduce_noise(self, video_path, output_path=None, strength=10):
        """
        Reduz ruído temporal em vídeo.
        
        Args:
            video_path: Caminho do vídeo
            output_path: Caminho de saída
            strength: Força da redução de ruído
        
        Returns:
            str: Caminho do vídeo processado
        """
        if output_path is None:
            output_path = video_path.replace('.mp4', '_denoised.mp4')
        
        cap = cv2.VideoCapture(video_path)
        
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        
        frames_buffer = []
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            frames_buffer.append(frame)
            
            # Processa quando tem frames suficientes
            if len(frames_buffer) >= 5:
                # Usa média temporal dos frames
                denoised = cv2.fastNlMeansDenoisingColoredMulti(
                    frames_buffer, 2,  # Frame central
                    5,  # Frames usados
                    strength,
                    strength * 1.5,
                    7,
                    21
                )
                out.write(denoised)
                frames_buffer = frames_buffer[-2:]  # Mantém últimos 2 frames
        
        cap.release()
        out.release()
        
        return output_path
    
    def auto_color_correction(self, video_path, output_path=None):
        """
        Aplica correção de cor automática em vídeo.
        
        Args:
            video_path: Caminho do vídeo
            output_path: Caminho de saída
        
        Returns:
            str: Caminho do vídeo corrigido
        """
        if output_path is None:
            output_path = video_path.replace('.mp4', '_corrected.mp4')
        
        cap = cv2.VideoCapture(video_path)
        
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        
        # CLAHE para melhoria de contraste
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Converte para LAB
            lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            
            # Aplica CLAHE no canal L (luminância)
            l_enhanced = clahe.apply(l)
            
            # Merge e converte de volta
            lab_enhanced = cv2.merge([l_enhanced, a, b])
            corrected = cv2.cvtColor(lab_enhanced, cv2.COLOR_LAB2BGR)
            
            out.write(corrected)
        
        cap.release()
        out.release()
        
        return output_path
    
    def extract_frames(self, video_path, output_dir, fps_rate=1):
        """
        Extrai frames do vídeo.
        
        Args:
            video_path: Caminho do vídeo
            output_dir: Diretório de saída
            fps_rate: Frames por segundo para extrair
        
        Returns:
            list: Lista de caminhos dos frames extraídos
        """
        import os
        
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_interval = int(fps / fps_rate)
        
        os.makedirs(output_dir, exist_ok=True)
        
        extracted_frames = []
        frame_num = 0
        saved_num = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            if frame_num % frame_interval == 0:
                frame_path = os.path.join(output_dir, f'frame_{saved_num:05d}.jpg')
                cv2.imwrite(frame_path, frame)
                extracted_frames.append(frame_path)
                saved_num += 1
            
            frame_num += 1
        
        cap.release()
        return extracted_frames
