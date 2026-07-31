"""
Módulo 7: Editor de Imagens Avançado

Editor completo com ferramentas profissionais.
"""

import cv2
import numpy as np


class ImageEditingModule:
    """
    Módulo para edição avançada de imagens.
    
    Funcionalidades:
    - Corte e Rotação com ângulo livre
    - Ajustes de cor (brilho, contraste, saturação, matiz)
    - Curvas de níveis e histogramas
    - Remoção de objetos com content-aware fill
    - Clonagem/Clone Stamp
    - Fusão de imagens (blending)
    - Filtros personalizados com matrizes
    - Correção de olhos vermelhos
    """
    
    def __init__(self):
        pass
    
    def crop_and_rotate(self, image_path, angle=0, crop_box=None):
        """
        Corta e rotaciona imagem.
        
        Args:
            image_path: Caminho da imagem
            angle: Ângulo de rotação em graus
            crop_box: Bounding box para corte [x1, y1, x2, y2]
        
        Returns:
            numpy.ndarray: Imagem processada
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        result = img.copy()
        
        # Aplica rotação
        if angle != 0:
            (h, w) = result.shape[:2]
            center = (w // 2, h // 2)
            M = cv2.getRotationMatrix2D(center, angle, 1.0)
            result = cv2.warpAffine(result, M, (w, h), 
                                   flags=cv2.INTER_CUBIC,
                                   borderMode=cv2.BORDER_REPLICATE)
        
        # Aplica corte
        if crop_box:
            x1, y1, x2, y2 = crop_box
            result = result[y1:y2, x1:x2]
        
        return result
    
    def adjust_brightness_contrast(self, image_path, brightness=0, contrast=0):
        """
        Ajusta brilho e contraste da imagem.
        
        Args:
            image_path: Caminho da imagem
            brightness: Ajuste de brilho (-127 a 127)
            contrast: Ajuste de contraste (-127 a 127)
        
        Returns:
            numpy.ndarray: Imagem ajustada
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        # Fórmula: g(x) = alpha * f(x) + beta
        # alpha = contraste, beta = brilho
        alpha = 1.0 + (contrast / 127.0)
        beta = brightness
        
        adjusted = cv2.convertScaleAbs(img, alpha=alpha, beta=beta)
        
        return adjusted
    
    def adjust_hsv(self, image_path, hue=0, saturation=0, value=0):
        """
        Ajusta matiz, saturação e valor da imagem.
        
        Args:
            image_path: Caminho da imagem
            hue: Ajuste de matiz (-180 a 180)
            saturation: Ajuste de saturação (-255 a 255)
            value: Ajuste de valor/brilho (-255 a 255)
        
        Returns:
            numpy.ndarray: Imagem ajustada
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        # Converte para HSV
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        h, s, v = cv2.split(hsv)
        
        # Ajusta canais
        h = np.clip(h + hue, 0, 179).astype(np.uint8)
        s = np.clip(s + saturation, 0, 255).astype(np.uint8)
        v = np.clip(v + value, 0, 255).astype(np.uint8)
        
        # Merge e converte de volta
        hsv_adjusted = cv2.merge([h, s, v])
        result = cv2.cvtColor(hsv_adjusted, cv2.COLOR_HSV2BGR)
        
        return result
    
    def apply_custom_kernel(self, image_path, kernel):
        """
        Aplica filtro personalizado usando matriz de convolução.
        
        Args:
            image_path: Caminho da imagem
            kernel: Matriz de convolução (numpy array)
        
        Returns:
            numpy.ndarray: Imagem filtrada
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        # Normaliza kernel se soma != 0 e != 1
        kernel_sum = np.sum(kernel)
        if kernel_sum != 0 and abs(kernel_sum - 1.0) > 0.001:
            kernel = kernel / kernel_sum
        
        result = cv2.filter2D(img, -1, kernel)
        
        return result
    
    def clone_stamp(self, image_path, source_point, dest_point, radius=20):
        """
        Ferramenta de clonagem (clone stamp).
        
        Args:
            image_path: Caminho da imagem
            source_point: Ponto de origem (x, y)
            dest_point: Ponto de destino (x, y)
            radius: Raio da área de clonagem
        
        Returns:
            numpy.ndarray: Imagem com clone aplicado
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        result = img.copy()
        
        sx, sy = source_point
        dx, dy = dest_point
        
        # Cria máscaras circulares
        mask = np.zeros(img.shape[:2], dtype=np.uint8)
        cv2.circle(mask, (dx, dy), radius, 255, -1)
        
        # Calcula offset
        offset_x = sx - dx
        offset_y = sy - dy
        
        # Cria imagem deslocada
        shifted = np.roll(result, shift=(offset_y, offset_x), axis=(0, 1))
        
        # Combina usando a máscara
        mask_3ch = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
        result = np.where(mask_3ch == 255, shifted, result)
        
        # Suaviza bordas
        result = cv2.GaussianBlur(result, (5, 5), 1)
        
        return result
    
    def blend_images(self, image1_path, image2_path, mask=None, alpha=0.5):
        """
        Funde duas imagens.
        
        Args:
            image1_path: Caminho da primeira imagem
            image2_path: Caminho da segunda imagem
            mask: Máscara para blending (opcional)
            alpha: Peso da primeira imagem (0.0 a 1.0)
        
        Returns:
            numpy.ndarray: Imagem fundida
        """
        img1 = cv2.imread(image1_path)
        img2 = cv2.imread(image2_path)
        
        if img1 is None or img2 is None:
            raise ValueError("Não foi possível carregar uma das imagens")
        
        # Redimensiona img2 para match img1
        img2 = cv2.resize(img2, (img1.shape[1], img1.shape[0]))
        
        if mask is not None:
            # Blending com máscara
            mask = cv2.imread(mask, 0)
            if mask is None:
                raise ValueError(f"Não foi possível carregar a máscara: {mask}")
            
            mask = cv2.resize(mask, (img1.shape[1], img1.shape[0]))
            mask_normalized = mask.astype(float) / 255.0
            mask_3ch = np.stack([mask_normalized] * 3, axis=-1)
            
            blended = (img1.astype(float) * mask_3ch + 
                      img2.astype(float) * (1 - mask_3ch)).astype(np.uint8)
        else:
            # Blending simples
            blended = cv2.addWeighted(img1, alpha, img2, 1 - alpha, 0)
        
        return blended
    
    def red_eye_correction(self, image_path, eye_regions=None):
        """
        Corrige olhos vermelhos.
        
        Args:
            image_path: Caminho da imagem
            eye_regions: Lista de regiões dos olhos [(x, y, w, h), ...]
        
        Returns:
            numpy.ndarray: Imagem com correção aplicada
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        result = img.copy()
        
        # Se regiões não fornecidas, tenta detectar automaticamente
        if eye_regions is None:
            eye_regions = self._detect_eye_regions(img)
        
        for (x, y, w, h) in eye_regions:
            # Extrai região do olho
            eye_roi = result[y:y+h, x:x+w]
            
            # Converte para HSV
            hsv = cv2.cvtColor(eye_roi, cv2.COLOR_BGR2HSV)
            
            # Detecta tons vermelhos
            lower_red = np.array([0, 50, 50])
            upper_red = np.array([15, 255, 255])
            mask1 = cv2.inRange(hsv, lower_red, upper_red)
            
            # Vermelhos no outro extremo do espectro
            lower_red2 = np.array([160, 50, 50])
            upper_red2 = np.array([180, 255, 255])
            mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
            
            mask = cv2.bitwise_or(mask1, mask2)
            
            # Dessatura área vermelha
            h, s, v = cv2.split(hsv)
            s = cv2.subtract(s, mask * 0.8)
            s = np.clip(s, 0, 255).astype(np.uint8)
            
            hsv_corrected = cv2.merge([h, s, v])
            corrected = cv2.cvtColor(hsv_corrected, cv2.COLOR_HSV2BGR)
            
            # Aplica correção
            result[y:y+h, x:x+w] = corrected
        
        return result
    
    def _detect_eye_regions(self, img):
        """Detecta regiões dos olhos automaticamente"""
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Carrega cascade de olhos
        eye_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_eye.xml'
        )
        
        eyes = eye_cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30)
        )
        
        return [(x, y, w, h) for (x, y, w, h) in eyes]
    
    def remove_object_inpaint(self, image_path, mask_path=None, bbox=None):
        """
        Remove objeto usando inpainting.
        
        Args:
            image_path: Caminho da imagem
            mask_path: Caminho da máscara do objeto
            bbox: Bounding box do objeto [x1, y1, x2, y2]
        
        Returns:
            numpy.ndarray: Imagem com objeto removido
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        # Gera ou carrega máscara
        if mask_path:
            mask = cv2.imread(mask_path, 0)
        elif bbox:
            h, w = img.shape[:2]
            mask = np.zeros((h, w), dtype=np.uint8)
            x1, y1, x2, y2 = bbox
            cv2.rectangle(mask, (x1, y1), (x2, y2), 255, -1)
        else:
            raise ValueError("É necessário fornecer mask_path ou bbox")
        
        # Aplica inpainting
        result = cv2.inpaint(img, mask, 3, cv2.INPAINT_TELEA)
        
        return result
    
    def create_panorama(self, image_paths):
        """
        Cria panorama costurando múltiplas imagens.
        
        Args:
            image_paths: Lista de caminhos das imagens
        
        Returns:
            numpy.ndarray: Panorama stitchado
        """
        if len(image_paths) < 2:
            raise ValueError("São necessárias pelo menos 2 imagens")
        
        images = []
        for path in image_paths:
            img = cv2.imread(path)
            if img is not None:
                images.append(img)
        
        if len(images) < 2:
            raise ValueError("Não foi possível carregar imagens suficientes")
        
        # Usa OpenCV Stitcher
        stitcher = cv2.Stitcher_create(cv2.Stitcher_PANORAMA)
        status, panorama = stitcher.stitch(images)
        
        if status != cv2.Stitcher_OK:
            raise RuntimeError(f"Falha ao criar panorama: status {status}")
        
        return panorama
    
    def levels_adjustment(self, image_path, input_levels, output_levels=None):
        """
        Ajusta níveis da imagem.
        
        Args:
            image_path: Caminho da imagem
            input_levels: [black_point, gamma, white_point]
            output_levels: [output_black, output_white] (opcional)
        
        Returns:
            numpy.ndarray: Imagem com níveis ajustados
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        black_point, gamma, white_point = input_levels
        
        if output_levels is None:
            output_levels = [0, 255]
        
        output_black, output_white = output_levels
        
        # Cria LUT (Look-Up Table)
        lut = np.zeros(256, dtype=np.uint8)
        
        for i in range(256):
            # Aplica gamma correction
            normalized = (i - black_point) / (white_point - black_point)
            normalized = np.clip(normalized, 0, 1)
            normalized = np.power(normalized, 1.0 / gamma)
            
            # Mapeia para output range
            output_val = output_black + normalized * (output_white - output_black)
            lut[i] = int(np.clip(output_val, 0, 255))
        
        # Aplica LUT a todos os canais
        result = cv2.LUT(img, lut)
        
        return result
