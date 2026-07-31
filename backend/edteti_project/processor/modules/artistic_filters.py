"""
Módulo 4: Filtros Artísticos Avançados

Filtros criativos que transformam fotos em obras de arte.
"""

import cv2
import numpy as np


class ArtisticFiltersModule:
    """
    Módulo para aplicação de filtros artísticos em imagens.
    
    Funcionalidades:
    - Efeito Cartoon com quantização de cores
    - Pintura a Óleo (oil painting effect)
    - Aquarela (watercolor effect)
    - Lápis/Carvão (pencil sketch)
    - Efeito Pop Art
    - Estilo Anime
    - Efeito de Vitral (stained glass)
    - Mosaico
    """
    
    def __init__(self):
        pass
    
    def cartoon_effect(self, image_path, bilateral_strength=9, 
                       edge_threshold=9, color_quantization=7):
        """
        Aplica efeito cartoon à imagem.
        
        Args:
            image_path: Caminho da imagem
            bilateral_strength: Força do filtro bilateral (suavização)
            edge_threshold: Threshold para detecção de bordas
            color_quantization: Número de cores na quantização
        
        Returns:
            numpy.ndarray: Imagem com efeito cartoon
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        # Converte para cinza para detecção de bordas
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Suavização com filtro bilateral
        smooth = cv2.bilateralFilter(img, bilateral_strength, 75, 75)
        
        # Detecção de bordas adaptativa
        edges = cv2.adaptiveThreshold(
            gray, 255,
            cv2.ADAPTIVE_THRESH_MEAN_C,
            cv2.THRESH_BINARY,
            edge_threshold,
            edge_threshold // 10 + 2
        )
        
        # Quantização de cores
        if color_quantization > 1:
            smooth = self._quantize_colors(smooth, color_quantization)
        
        # Combina suavização com bordas
        edges_colored = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
        cartoon = cv2.bitwise_and(smooth, smooth, mask=edges)
        
        return cartoon
    
    def oil_painting_effect(self, image_path, brush_size=7, levels=32):
        """
        Aplica efeito de pintura a óleo.
        
        Args:
            image_path: Caminho da imagem
            brush_size: Tamanho do pincel
            levels: Níveis de quantização de cor
        
        Returns:
            numpy.ndarray: Imagem com efeito oil painting
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        h, w = img.shape[:2]
        
        # Quantiza cores
        img_quantized = self._quantize_colors(img, levels)
        
        # Cria arrays para histograma local
        result = np.zeros_like(img)
        
        # Para cada pixel, calcula a cor mais frequente na vizinhança
        for i in range(h):
            for j in range(w):
                y_min = max(0, i - brush_size)
                y_max = min(h, i + brush_size + 1)
                x_min = max(0, j - brush_size)
                x_max = min(w, j + brush_size + 1)
                
                neighborhood = img_quantized[y_min:y_max, x_min:x_max]
                
                # Calcula histograma e encontra cor predominante
                hist = np.bincount(neighborhood.reshape(-1))
                dominant_color = np.argmax(hist)
                
                result[i, j] = dominant_color
        
        return result
    
    def watercolor_effect(self, image_path, strength=50):
        """
        Aplica efeito de aquarela.
        
        Args:
            image_path: Caminho da imagem
            strength: Intensidade do efeito
        
        Returns:
            numpy.ndarray: Imagem com efeito watercolor
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        # Suavização forte
        blurred = cv2.bilateralFilter(img, 9, 75, 75)
        
        # Detecta bordas
        gray = cv2.cvtColor(blurred, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        
        # Dilata bordas
        kernel = np.ones((3, 3), np.uint8)
        dilated_edges = cv2.dilate(edges, kernel, iterations=2)
        
        # Cria máscara das bordas
        _, edges_mask = cv2.threshold(dilated_edges, 50, 255, cv2.THRESH_BINARY)
        
        # Aplica filtro de aresta preservando cores
        result = blurred.copy()
        result[edges_mask == 255] = img[edges_mask == 255] * 0.5 + blurred[edges_mask == 255] * 0.5
        
        return result
    
    def pencil_sketch(self, image_path, grayscale=True):
        """
        Aplica efeito de esboço a lápis.
        
        Args:
            image_path: Caminho da imagem
            grayscale: Se True, retorna em escala de cinza
        
        Returns:
            numpy.ndarray: Imagem com efeito pencil sketch
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        # Converte para cinza
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Inverte cores
        inverted = cv2.bitwise_not(gray)
        
        # Aplica Gaussian blur
        blurred = cv2.GaussianBlur(inverted, (21, 21), 0)
        
        # Divide imagem original pelo blur invertido (color dodge)
        sketch = cv2.divide(gray, 255 - blurred, scale=256)
        
        if grayscale:
            return sketch
        else:
            return cv2.cvtColor(sketch, cv2.COLOR_GRAY2BGR)
    
    def pop_art_effect(self, image_path):
        """
        Aplica efeito Pop Art.
        
        Args:
            image_path: Caminho da imagem
        
        Returns:
            numpy.ndarray: Imagem com efeito pop art
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        # Aumenta saturação drasticamente
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        h, s, v = cv2.split(hsv)
        
        # Saturação máxima
        s = np.clip(s * 2, 0, 255).astype(np.uint8)
        
        # Quantiza valores
        v = self._quantize_channel(v, 4)
        
        hsv_enhanced = cv2.merge([h, s, v])
        result = cv2.cvtColor(hsv_enhanced, cv2.COLOR_HSV2BGR)
        
        # Adiciona bordas pretas
        gray = cv2.cvtColor(result, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        
        kernel = np.ones((3, 3), np.uint8)
        dilated_edges = cv2.dilate(edges, kernel, iterations=2)
        
        # Desenha bordas pretas
        result[dilated_edges > 0] = [0, 0, 0]
        
        return result
    
    def anime_style(self, image_path):
        """
        Aplica estilo anime/mangá.
        
        Args:
            image_path: Caminho da imagem
        
        Returns:
            numpy.ndarray: Imagem com estilo anime
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        # Suaviza pele/detalhes
        smooth = cv2.bilateralFilter(img, 9, 75, 75)
        
        # Aumenta saturação
        hsv = cv2.cvtColor(smooth, cv2.COLOR_BGR2HSV)
        h, s, v = cv2.split(hsv)
        s = np.clip(s * 1.5, 0, 255).astype(np.uint8)
        hsv_enhanced = cv2.merge([h, s, v])
        enhanced = cv2.cvtColor(hsv_enhanced, cv2.COLOR_HSV2BGR)
        
        # Detecta bordas fortes
        gray = cv2.cvtColor(enhanced, cv2.COLOR_BGR2GRAY)
        edges = cv2.adaptiveThreshold(
            gray, 255,
            cv2.ADAPTIVE_THRESH_MEAN_C,
            cv2.THRESH_BINARY,
            9,
            5
        )
        
        # Combina
        result = cv2.bitwise_and(enhanced, enhanced, mask=edges)
        
        return result
    
    def stained_glass_effect(self, image_path, cell_size=20):
        """
        Aplica efeito de vitral.
        
        Args:
            image_path: Caminho da imagem
            cell_size: Tamanho das células do vitral
        
        Returns:
            numpy.ndarray: Imagem com efeito stained glass
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        h, w = img.shape[:2]
        result = np.zeros_like(img)
        
        # Cria grid de células
        for i in range(0, h, cell_size):
            for j in range(0, w, cell_size):
                y_end = min(i + cell_size, h)
                x_end = min(j + cell_size, w)
                
                # Calcula cor média da célula
                cell = img[i:y_end, j:x_end]
                avg_color = np.mean(cell, axis=(0, 1)).astype(int)
                
                # Preenche célula com cor média
                result[i:y_end, j:x_end] = avg_color
        
        # Adiciona "chumbo" entre células (bordas escuras)
        for i in range(0, h, cell_size):
            result[i:i+2, :] = [30, 30, 30]
        for j in range(0, w, cell_size):
            result[:, j:j+2] = [30, 30, 30]
        
        return result
    
    def mosaic_effect(self, image_path, block_size=15):
        """
        Aplica efeito de mosaico/pixelização.
        
        Args:
            image_path: Caminho da imagem
            block_size: Tamanho dos blocos do mosaico
        
        Returns:
            numpy.ndarray: Imagem com efeito mosaic
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        h, w = img.shape[:2]
        
        # Reduz resolução
        temp = cv2.resize(img, (w // block_size, h // block_size), 
                         interpolation=cv2.INTER_LINEAR)
        
        # Volta ao tamanho original
        mosaic = cv2.resize(temp, (w, h), interpolation=cv2.INTER_NEAREST)
        
        return mosaic
    
    def _quantize_colors(self, img, levels):
        """Quantiza cores da imagem"""
        factor = 256 // levels
        return (img // factor * factor).astype(np.uint8)
    
    def _quantize_channel(self, channel, levels):
        """Quantiza um canal específico"""
        factor = 256 // levels
        return (channel // factor * factor).astype(np.uint8)
    
    def apply_filter(self, image_path, filter_name, **kwargs):
        """
        Aplica filtro pelo nome.
        
        Args:
            image_path: Caminho da imagem
            filter_name: Nome do filtro
            **kwargs: Parâmetros específicos do filtro
        
        Returns:
            numpy.ndarray: Imagem processada
        """
        filters = {
            'cartoon': self.cartoon_effect,
            'oil_painting': self.oil_painting_effect,
            'watercolor': self.watercolor_effect,
            'pencil_sketch': self.pencil_sketch,
            'pop_art': self.pop_art_effect,
            'anime': self.anime_style,
            'stained_glass': self.stained_glass_effect,
            'mosaic': self.mosaic_effect,
        }
        
        if filter_name not in filters:
            raise ValueError(f"Filtro '{filter_name}' não suportado")
        
        return filters[filter_name](image_path, **kwargs)
