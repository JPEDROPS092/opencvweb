"""
Módulo 1: Remoção de Fundo (Background Removal)

Permite remover automaticamente o fundo de imagens, ideal para criar recortes precisos de objetos/pessoas.
"""

import cv2
import numpy as np
from PIL import Image
import os


class BackgroundRemovalModule:
    """
    Módulo para remoção de fundo de imagens.
    
    Funcionalidades:
    - Remoção automática de fundo usando algoritmos de segmentação
    - Detecção de pessoas com MediaPipe para melhor precisão
    - Modo de refinamento para ajustar bordas
    - Substituição de fundo com imagens sólidas ou personalizadas
    - Suporte para imagens com múltiplos objetos
    - Ajuste de transparência nas bordas
    """
    
    def __init__(self):
        self.mediapipe_available = False
        self.rembg_available = False
        self._check_dependencies()
    
    def _check_dependencies(self):
        """Verifica dependências opcionais"""
        try:
            import mediapipe as mp
            self.mediapipe_available = True
        except ImportError:
            self.mediapipe_available = False
        
        try:
            from rembg import remove
            self.rembg_available = True
        except ImportError:
            self.rembg_available = False
    
    def remove_background(self, image_path, method='auto', background_color=None, 
                         background_image=None, refine_edges=True, sensitivity=0.5):
        """
        Remove o fundo de uma imagem.
        
        Args:
            image_path: Caminho da imagem de entrada
            method: Método de remoção ('auto', 'rembg', 'grabcut', 'mediapipe')
            background_color: Cor de fundo substituta (RGB tuple)
            background_image: Caminho da imagem de fundo substituta
            refine_edges: Se True, refina as bordas do objeto
            sensitivity: Sensibilidade da detecção (0.0 a 1.0)
        
        Returns:
            numpy.ndarray: Imagem processada com fundo removido/substituído
        """
        # Carrega imagem
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        original_img = img.copy()
        
        # Escolhe método
        if method == 'auto':
            if self.rembg_available:
                method = 'rembg'
            elif self.mediapipe_available:
                method = 'mediapipe'
            else:
                method = 'grabcut'
        
        # Aplica método de remoção
        if method == 'rembg' and self.rembg_available:
            mask = self._remove_with_rembg(image_path)
        elif method == 'mediapipe' and self.mediapipe_available:
            mask = self._remove_with_mediapipe(img, sensitivity)
        else:
            mask = self._remove_with_grabcut(img, sensitivity)
        
        # Refina bordas se necessário
        if refine_edges:
            mask = self._refine_edges(mask, img)
        
        # Cria imagem com canal alpha
        b, g, r = cv2.split(img)
        rgba = [b, g, r, mask]
        result = cv2.merge(rgba, 4)
        
        # Substitui fundo se especificado
        if background_color is not None:
            result = self._replace_with_solid_color(result, background_color)
        elif background_image is not None:
            result = self._replace_with_image(result, background_image)
        
        return result
    
    def _remove_with_rembg(self, image_path):
        """Remove fundo usando biblioteca rembg"""
        from rembg import remove
        
        input_image = Image.open(image_path)
        output_image = remove(input_image)
        
        # Extrai canal alpha
        output_array = np.array(output_image)
        if output_array.shape[2] == 4:
            mask = output_array[:, :, 3]
        else:
            mask = np.ones(output_array.shape[:2], dtype=np.uint8) * 255
        
        return mask
    
    def _remove_with_mediapipe(self, img, sensitivity=0.5):
        """Remove fundo usando MediaPipe Selfie Segmentation"""
        import mediapipe as mp
        
        mp_selfie_segmentation = mp.solutions.selfie_segmentation
        
        # Converte BGR para RGB
        rgb_image = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        with mp_selfie_segmentation.SelfieSegmentation(model_selection=0) as selfie_segmentation:
            results = selfie_segmentation.process(rgb_image)
            
            # Obtém máscara de segmentação
            mask = results.segmentation_mask
            
            # Aplica threshold baseado na sensibilidade
            threshold = 1.0 - (sensitivity * 0.5)
            _, mask = cv2.threshold((mask * 255).astype(np.uint8), 
                                   int(threshold * 255), 255, cv2.THRESH_BINARY)
        
        return mask
    
    def _remove_with_grabcut(self, img, sensitivity=0.5):
        """Remove fundo usando algoritmo GrabCut"""
        # Cria máscara inicial
        mask = np.zeros(img.shape[:2], np.uint8)
        bgd_model = np.zeros((1, 65), np.float64)
        fgd_model = np.zeros((1, 65), np.float64)
        
        # Define retângulo inicial (margem baseada na sensibilidade)
        margin = int(min(img.shape[:2]) * (1 - sensitivity) * 0.1)
        rect = (margin, margin, img.shape[1] - 2*margin, img.shape[0] - 2*margin)
        
        # Aplica GrabCut
        cv2.grabCut(img, mask, rect, bgd_model, fgd_model, 5, cv2.GC_INIT_WITH_RECT)
        
        # Converte máscara: 0 e 2 são fundo, 1 e 3 são primeiro plano
        mask2 = np.where((mask == 2) | (mask == 0), 0, 1).astype('uint8')
        mask2 = mask2 * 255
        
        return mask2
    
    def _refine_edges(self, mask, img, kernel_size=3):
        """Refina as bordas da máscara"""
        # Aplica operações morfológicas
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel_size, kernel_size))
        
        # Dilatação seguida de erosão para suavizar bordas
        dilated = cv2.dilate(mask, kernel, iterations=1)
        eroded = cv2.erode(dilated, kernel, iterations=1)
        
        # Aplica Gaussian Blur para suavizar
        blurred = cv2.GaussianBlur(eroded, (9, 9), 2)
        
        return blurred
    
    def _replace_with_solid_color(self, rgba_image, color):
        """Substitui fundo por cor sólida"""
        # Cria imagem de fundo
        h, w = rgba_image.shape[:2]
        if len(color) == 3:
            bg = np.full((h, w, 3), color, dtype=np.uint8)
        else:
            bg = np.full((h, w, 3), color[:3], dtype=np.uint8)
        
        # Extrai canal alpha
        alpha = rgba_image[:, :, 3] / 255.0
        alpha = np.stack([alpha] * 3, axis=-1)
        
        # Combina foreground com background
        foreground = rgba_image[:, :, :3].astype(float)
        blended = (foreground * alpha + bg * (1 - alpha)).astype(np.uint8)
        
        return blended
    
    def _replace_with_image(self, rgba_image, bg_image_path):
        """Substitui fundo por outra imagem"""
        # Carrega imagem de fundo
        bg = cv2.imread(bg_image_path)
        if bg is None:
            raise ValueError(f"Não foi possível carregar a imagem de fundo: {bg_image_path}")
        
        # Redimensiona para match
        h, w = rgba_image.shape[:2]
        bg = cv2.resize(bg, (w, h))
        
        # Extrai canal alpha
        alpha = rgba_image[:, :, 3] / 255.0
        alpha = np.stack([alpha] * 3, axis=-1)
        
        # Combina
        foreground = rgba_image[:, :, :3].astype(float)
        blended = (foreground * alpha + bg.astype(float) * (1 - alpha)).astype(np.uint8)
        
        return blended
    
    def detect_people(self, image_path):
        """
        Detecta pessoas na imagem usando MediaPipe Pose.
        
        Returns:
            list: Lista de bounding boxes das pessoas detectadas
        """
        if not self.medipipe_available:
            return []
        
        import mediapipe as mp
        mp_pose = mp.solutions.pose
        
        img = cv2.imread(image_path)
        rgb_image = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        people = []
        with mp_pose.Pose(static_image_mode=True) as pose:
            results = pose.process(rgb_image)
            
            if results.pose_landmarks:
                # Calcula bounding box
                landmarks = results.pose_landmarks.landmark
                x_coords = [lm.x for lm in landmarks]
                y_coords = [lm.y for lm in landmarks]
                
                h, w = img.shape[:2]
                bbox = {
                    'x_min': int(min(x_coords) * w),
                    'y_min': int(min(y_coords) * h),
                    'x_max': int(max(x_coords) * w),
                    'y_max': int(max(y_coords) * h)
                }
                people.append(bbox)
        
        return people
