"""
Módulo 2: Remoção de Marca d'Água (Watermark Removal)

Remove marcas d'água e logos indesejados de imagens usando técnicas de inpainting e deep learning.
"""

import cv2
import numpy as np


class WatermarkRemovalModule:
    """
    Módulo para remoção de marcas d'água de imagens.
    
    Funcionalidades:
    - Seleção manual da área da marca d'água
    - Remoção automática com detecção de padrões
    - Inpainting tradicional (Telea, Navier-Stokes)
    - Correção de cor na área reconstruída
    - Remoção de texto usando OCR para localização
    """
    
    def __init__(self):
        self.ocr_available = False
        self._check_dependencies()
    
    def _check_dependencies(self):
        """Verifica dependências opcionais"""
        try:
            import easyocr
            self.ocr_available = True
        except ImportError:
            self.ocr_available = False
    
    def remove_watermark(self, image_path, mask_path=None, bbox=None, 
                        method='telea', radius=3):
        """
        Remove marca d'água da imagem.
        
        Args:
            image_path: Caminho da imagem de entrada
            mask_path: Caminho da máscara da marca d'água (opcional)
            bbox: Bounding box da marca d'água [x1, y1, x2, y2] (opcional)
            method: Método de inpainting ('telea', 'ns' - Navier-Stokes)
            radius: Raio do inpainting
        
        Returns:
            numpy.ndarray: Imagem processada sem marca d'água
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        # Gera ou carrega máscara
        if mask_path:
            mask = cv2.imread(mask_path, 0)
        elif bbox:
            mask = self._create_bbox_mask(img.shape[:2], bbox)
        else:
            # Tenta detectar automaticamente
            mask = self._detect_watermark_area(img)
        
        # Aplica inpainting
        if method == 'telea':
            result = cv2.inpaint(img, mask, radius, cv2.INPAINT_TELEA)
        elif method == 'ns':
            result = cv2.inpaint(img, mask, radius, cv2.INPAINT_NS)
        else:
            result = cv2.inpaint(img, mask, radius, cv2.INPAINT_TELEA)
        
        # Corrige cor na área reconstruída
        result = self._color_correction(result, img, mask)
        
        return result
    
    def _create_bbox_mask(self, image_shape, bbox):
        """Cria máscara a partir de bounding box"""
        h, w = image_shape
        mask = np.zeros((h, w), dtype=np.uint8)
        
        x1, y1, x2, y2 = bbox
        # Garante que as coordenadas estão dentro dos limites
        x1, x2 = max(0, min(x1, w)), max(0, min(x2, w))
        y1, y2 = max(0, min(y1, h)), max(0, min(y2, h))
        
        cv2.rectangle(mask, (x1, y1), (x2, y2), 255, -1)
        return mask
    
    def _detect_watermark_area(self, img):
        """
        Tenta detectar automaticamente áreas de marca d'água.
        Detecta regiões com baixa saturação e alto brilho (comum em watermarks).
        """
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Threshold para áreas muito claras
        _, mask = cv2.threshold(gray, 240, 255, cv2.THRESH_BINARY)
        
        # Operações morfológicas para conectar regiões
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_DILATE, kernel)
        
        return mask
    
    def _color_correction(self, result, original, mask):
        """Corrige cores na área reconstruída para melhor blending"""
        # Cria máscara booleana
        mask_bool = mask > 0
        
        if not np.any(mask_bool):
            return result
        
        # Calcula estatísticas das áreas adjacentes
        # Aplica leve blur na borda para suavizar transição
        kernel_size = 5
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel_size, kernel_size))
        dilated_mask = cv2.dilate(mask, kernel, iterations=2)
        
        # Blur suave apenas nas bordas
        edges = cv2.subtract(dilated_mask, mask)
        if np.any(edges > 0):
            blurred = cv2.GaussianBlur(result, (5, 5), 1)
            result[edges > 0] = blurred[edges > 0]
        
        return result
    
    def remove_text_with_ocr(self, image_path, text_pattern=None):
        """
        Remove texto da imagem usando OCR para localização.
        
        Args:
            image_path: Caminho da imagem
            text_pattern: Pattern regex para identificar texto a remover (opcional)
        
        Returns:
            numpy.ndarray: Imagem processada sem texto
        """
        if not self.ocr_available:
            raise ImportError("EasyOCR não está disponível. Instale com: pip install easyocr")
        
        import easyocr
        
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        # Inicializa reader OCR
        reader = easyocr.Reader(['en', 'pt'])
        
        # Detecta texto
        results = reader.readtext(img)
        
        # Cria máscara combinando todas as regiões de texto
        mask = np.zeros(img.shape[:2], dtype=np.uint8)
        
        for (bbox, text, confidence) in results:
            # Filtra por pattern se especificado
            if text_pattern and not re.search(text_pattern, text):
                continue
            
            # Converte bbox para formato OpenCV
            bbox_points = np.array(bbox, dtype=np.int32)
            
            # Desenha na máscara
            cv2.fillPoly(mask, [bbox_points], 255)
        
        # Expande máscara um pouco
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        mask = cv2.dilate(mask, kernel, iterations=2)
        
        # Aplica inpainting
        result = cv2.inpaint(img, mask, 3, cv2.INPAINT_TELEA)
        
        return result
    
    def batch_remove_watermarks(self, image_paths, masks_or_bboxes, **kwargs):
        """
        Remove marcas d'água de múltiplas imagens.
        
        Args:
            image_paths: Lista de caminhos das imagens
            masks_or_bboxes: Lista de masks ou bboxes correspondentes
        
        Returns:
            list: Lista de imagens processadas
        """
        results = []
        
        for img_path, mask_or_bbox in zip(image_paths, masks_or_bboxes):
            if isinstance(mask_or_bbox, str):
                # É caminho de máscara
                result = self.remove_watermark(img_path, mask_path=mask_or_bbox, **kwargs)
            else:
                # É bbox
                result = self.remove_watermark(img_path, bbox=mask_or_bbox, **kwargs)
            
            results.append(result)
        
        return results
