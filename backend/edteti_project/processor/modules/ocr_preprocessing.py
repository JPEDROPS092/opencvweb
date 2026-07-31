"""
Módulo 3: Melhoria de Leitura para OCR

Pré-processamento otimizado para melhorar a precisão de OCR (Tesseract, EasyOCR, PaddleOCR).
"""

import cv2
import numpy as np


class OCRPreprocessingModule:
    """
    Módulo para pré-processamento de imagens para OCR.
    
    Funcionalidades:
    - Correção de perspectiva para documentos inclinados
    - Ajuste automático de contraste e brilho
    - Binarização adaptativa para texto
    - Remoção de ruído específico para texto
    - Endireitamento automático (deskew)
    - Correção de cor para documentos antigos
    """
    
    def __init__(self):
        pass
    
    def preprocess_for_ocr(self, image_path, mode='document', 
                          deskew=True, denoise=True, 
                          enhance_contrast=True):
        """
        Pré-processa imagem para OCR.
        
        Args:
            image_path: Caminho da imagem
            mode: Modo de processamento ('document', 'plate', 'text_in_photo')
            deskew: Se True, corrige inclinação
            denoise: Se True, remove ruído
            enhance_contrast: Se True, melhora contraste
        
        Returns:
            numpy.ndarray: Imagem pré-processada
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        # Converte para escala de cinza
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Correção de inclinação
        if deskew:
            gray = self._deskew(gray)
        
        # Remove ruído
        if denoise:
            gray = self._denoise(gray, mode)
        
        # Melhora contraste
        if enhance_contrast:
            gray = self._enhance_contrast(gray)
        
        # Binarização adaptativa
        binary = self._adaptive_threshold(gray)
        
        return binary
    
    def _deskew(self, img):
        """Corrige inclinação da imagem"""
        # Calcula coordenadas dos pixels não-zero
        coords = np.column_stack(np.where(img > 0))
        
        if len(coords) < 100:
            return img
        
        # Calcula ângulo mínimo do retângulo envolvente
        angle = cv2.minAreaRect(coords)[-1]
        
        # Ajusta ângulo
        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle
        
        # Ignora ângulos muito pequenos
        if abs(angle) < 0.5:
            return img
        
        # Rotaciona imagem
        (h, w) = img.shape[:2]
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(img, M, (w, h), 
                                 flags=cv2.INTER_CUBIC, 
                                 borderMode=cv2.BORDER_REPLICATE)
        
        return rotated
    
    def _denoise(self, img, mode='document'):
        """Remove ruído da imagem"""
        if mode == 'document':
            # Filtro bilateral preserva bordas
            denoised = cv2.bilateralFilter(img, 9, 75, 75)
        elif mode == 'plate':
            # Non-local means para placas
            denoised = cv2.fastNlMeansDenoising(img, None, 10, 7, 21)
        else:
            # Filtro gaussiano suave
            denoised = cv2.GaussianBlur(img, (3, 3), 0)
        
        return denoised
    
    def _enhance_contrast(self, img):
        """Melhora contraste da imagem"""
        # Equalização de histograma
        enhanced = cv2.equalizeHist(img)
        
        # CLAHE para melhor resultado local
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(img)
        
        return enhanced
    
    def _adaptive_threshold(self, img):
        """Aplica threshold adaptativo"""
        # Threshold adaptativo Gaussiano
        binary = cv2.adaptiveThreshold(
            img, 255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            blockSize=11,
            C=2
        )
        
        return binary
    
    def correct_perspective(self, image_path, points=None):
        """
        Corrige perspectiva de documento.
        
        Args:
            image_path: Caminho da imagem
            points: 4 pontos do quadrilátero (opcional, detecta automaticamente se None)
        
        Returns:
            tuple: (imagem corrigida, matriz de transformação)
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        # Detecta contornos se pontos não fornecidos
        if points is None:
            points = self._detect_document_corners(img)
        
        if points is None or len(points) != 4:
            return img, None
        
        # Ordena pontos: top-left, top-right, bottom-right, bottom-left
        points = self._order_points(points)
        
        # Calcula dimensões do novo documento
        width_a = np.linalg.norm(points[0] - points[1])
        width_b = np.linalg.norm(points[2] - points[3])
        max_width = int(max(width_a, width_b))
        
        height_a = np.linalg.norm(points[0] - points[3])
        height_b = np.linalg.norm(points[1] - points[2])
        max_height = int(max(height_a, height_b))
        
        # Pontos de destino
        dst_points = np.array([
            [0, 0],
            [max_width - 1, 0],
            [max_width - 1, max_height - 1],
            [0, max_height - 1]
        ], dtype="float32")
        
        # Matriz de transformação
        M = cv2.getPerspectiveTransform(points, dst_points)
        warped = cv2.warpPerspective(img, M, (max_width, max_height))
        
        return warped, M
    
    def _detect_document_corners(self, img):
        """Detecta cantos de documento na imagem"""
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # Edge detection
        edged = cv2.Canny(blurred, 75, 200)
        
        # Encontra contornos
        contours, _ = cv2.findContours(edged.copy(), cv2.RETR_EXTERNAL, 
                                       cv2.CHAIN_APPROX_SIMPLE)
        
        # Ordena por área (maior primeiro)
        contours = sorted(contours, key=cv2.contourArea, reverse=True)
        
        for contour in contours:
            # Aproxima contorno
            peri = cv2.arcLength(contour, True)
            approx = cv2.approxPolyDP(contour, 0.02 * peri, True)
            
            # Se tem 4 pontos, assumimos que é um documento
            if len(approx) == 4:
                return approx.reshape(4, 2)
        
        return None
    
    def _order_points(self, pts):
        """Ordena pontos em ordem: top-left, top-right, bottom-right, bottom-left"""
        rect = np.zeros((4, 2), dtype="float32")
        
        # Soma e diferença das coordenadas
        s = pts.sum(axis=1)
        rect[0] = pts[np.argmin(s)]  # top-left
        rect[2] = pts[np.argmax(s)]  # bottom-right
        
        diff = np.diff(pts, axis=1)
        rect[1] = pts[np.argmin(diff)]  # top-right
        rect[3] = pts[np.argmax(diff)]  # bottom-left
        
        return rect
    
    def improve_resolution(self, image_path, scale=2):
        """
        Melhora resolução usando interpolação.
        
        Args:
            image_path: Caminho da imagem
            scale: Fator de escala
        
        Returns:
            numpy.ndarray: Imagem com maior resolução
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        # Upscaling com interpolação Lanczos
        new_width = int(img.shape[1] * scale)
        new_height = int(img.shape[0] * scale)
        
        upscaled = cv2.resize(img, (new_width, new_height), 
                             interpolation=cv2.INTER_LANCZOS4)
        
        # Aplica sharpening para compensar blur
        kernel = np.array([[-1, -1, -1], 
                          [-1,  9, -1], 
                          [-1, -1, -1]])
        sharpened = cv2.filter2D(upscaled, -1, kernel)
        
        return sharpened
    
    def segment_text_blocks(self, image_path):
        """
        Segmenta imagem em blocos de texto.
        
        Returns:
            list: Lista de bounding boxes dos blocos de texto
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Threshold
        _, binary = cv2.threshold(gray, 0, 255, 
                                  cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
        # Operações morfológicas para conectar texto
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 3))
        dilated = cv2.dilate(binary, kernel, iterations=3)
        eroded = cv2.erode(dilated, kernel, iterations=2)
        
        # Encontra contornos
        contours, _ = cv2.findContours(eroded, cv2.RETR_EXTERNAL, 
                                       cv2.CHAIN_APPROX_SIMPLE)
        
        blocks = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            
            # Filtra blocos muito pequenos
            if w > 50 and h > 20:
                blocks.append({'x': x, 'y': y, 'width': w, 'height': h})
        
        return blocks
