"""
Módulo 6: Análise e Extração de Dados

Ferramentas para extrair informações valiosas de imagens.
"""

import cv2
import numpy as np


class DataExtractionModule:
    """
    Módulo para análise e extração de dados de imagens.
    
    Funcionalidades:
    - OCR Multilíngue
    - Reconhecimento Facial com idade/gênero
    - Detecção de objetos específicos
    - Leitura de QR Code/Código de Barras
    - Extrair metadados EXIF
    - Contagem de objetos
    """
    
    def __init__(self):
        self.ocr_available = False
        self.face_recognition_available = False
        self._check_dependencies()
    
    def _check_dependencies(self):
        """Verifica dependências opcionais"""
        try:
            import easyocr
            self.ocr_available = True
        except ImportError:
            self.ocr_available = False
        
        try:
            import face_recognition
            self.face_recognition_available = True
        except ImportError:
            self.face_recognition_available = False
    
    def extract_text_ocr(self, image_path, languages=['en', 'pt'], detail=False):
        """
        Extrai texto da imagem usando OCR.
        
        Args:
            image_path: Caminho da imagem
            languages: Lista de idiomas para OCR
            detail: Se True, retorna detalhes adicionais (bbox, confidence)
        
        Returns:
            str ou list: Texto extraído ou lista de detecções detalhadas
        """
        if not self.ocr_available:
            raise ImportError("EasyOCR não está disponível. Instale com: pip install easyocr")
        
        import easyocr
        
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        # Inicializa reader
        reader = easyocr.Reader(languages)
        
        # Executa OCR
        results = reader.readtext(img)
        
        if detail:
            return results
        
        # Extrai apenas texto
        text = ' '.join([result[1] for result in results])
        return text
    
    def detect_faces(self, image_path, return_encodings=False):
        """
        Detecta faces na imagem.
        
        Args:
            image_path: Caminho da imagem
            return_encodings: Se True, retorna encodings das faces
        
        Returns:
            list: Lista de bounding boxes das faces detectadas
        """
        if not self.face_recognition_available:
            # Fallback para OpenCV Haar Cascade
            return self._detect_faces_opencv(image_path)
        
        import face_recognition
        
        image = face_recognition.load_image_file(image_path)
        face_locations = face_recognition.face_locations(image)
        
        results = []
        for (top, right, bottom, left) in face_locations:
            results.append({
                'top': top,
                'right': right,
                'bottom': bottom,
                'left': left
            })
        
        if return_encodings:
            face_encodings = face_recognition.face_encodings(image, face_locations)
            for i, encoding in enumerate(face_encodings):
                results[i]['encoding'] = encoding.tolist()
        
        return results
    
    def _detect_faces_opencv(self, image_path):
        """Detecta faces usando OpenCV (fallback)"""
        img = cv2.imread(image_path)
        if img is None:
            return []
        
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Carrega cascade pré-treinado
        face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        
        faces = face_cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30)
        )
        
        results = []
        for (x, y, w, h) in faces:
            results.append({
                'left': x,
                'top': y,
                'right': x + w,
                'bottom': y + h
            })
        
        return results
    
    def read_qr_code(self, image_path):
        """
        Lê QR Code da imagem.
        
        Args:
            image_path: Caminho da imagem
        
        Returns:
            list: Lista de dados dos QR Codes encontrados
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        # Usa OpenCV QR Code detector
        detector = cv2.QRCodeDetector()
        
        data, points, _ = detector.detectAndDecodeMulti(img)
        
        results = []
        if data is not None:
            for i, text in enumerate(data):
                if text:
                    results.append({
                        'data': text,
                        'points': points[i].tolist() if points is not None else None
                    })
        
        return results
    
    def read_barcode(self, image_path):
        """
        Lê código de barras da imagem.
        
        Args:
            image_path: Caminho da imagem
        
        Returns:
            list: Lista de dados dos códigos de barras encontrados
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        # Usa OpenCV Barcode detector
        detector = cv2.barcode_BarcodeDetector()
        
        retval, decoded_info, decoded_type, points = detector.detectAndDecode(img)
        
        results = []
        if retval:
            for i, info in enumerate(decoded_info):
                results.append({
                    'data': info,
                    'type': decoded_type[i] if i < len(decoded_type) else None,
                    'points': points[i].tolist() if points is not None else None
                })
        
        return results
    
    def extract_exif_metadata(self, image_path):
        """
        Extrai metadados EXIF da imagem.
        
        Args:
            image_path: Caminho da imagem
        
        Returns:
            dict: Metadados EXIF
        """
        from PIL import Image
        from PIL.ExifTags import TAGS
        
        image = Image.open(image_path)
        exif_data = {}
        
        info = image._getexif()
        if info:
            for tag_id, value in info.items():
                tag = TAGS.get(tag_id, tag_id)
                
                # Converte bytes para string se necessário
                if isinstance(value, bytes):
                    try:
                        value = value.decode('utf-8', errors='ignore')
                    except:
                        value = str(value)
                
                exif_data[tag] = value
        
        # Adiciona informações básicas
        exif_data['width'] = image.width
        exif_data['height'] = image.height
        exif_data['format'] = image.format
        exif_data['mode'] = image.mode
        
        return exif_data
    
    def count_objects(self, image_path, method='contours'):
        """
        Conta objetos na imagem.
        
        Args:
            image_path: Caminho da imagem
            method: Método de contagem ('contours', 'blob')
        
        Returns:
            dict: Resultado da contagem
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        if method == 'contours':
            # Threshold
            _, binary = cv2.threshold(gray, 0, 255, 
                                      cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            
            # Operações morfológicas
            kernel = np.ones((3, 3), np.uint8)
            dilated = cv2.dilate(binary, kernel, iterations=2)
            eroded = cv2.erode(dilated, kernel, iterations=1)
            
            # Encontra contornos
            contours, _ = cv2.findContours(eroded, cv2.RETR_EXTERNAL, 
                                           cv2.CHAIN_APPROX_SIMPLE)
            
            # Filtra contornos muito pequenos
            valid_contours = [c for c in contours if cv2.contourArea(c) > 100]
            
            return {
                'count': len(valid_contours),
                'contours': valid_contours
            }
        
        elif method == 'blob':
            # Configura detector de blobs
            params = cv2.SimpleBlobDetector_Params()
            params.filterByArea = True
            params.minArea = 100
            params.maxArea = 10000
            
            detector = cv2.SimpleBlobDetector_create(params)
            keypoints = detector.detect(gray)
            
            return {
                'count': len(keypoints),
                'keypoints': keypoints
            }
        
        return {'count': 0}
    
    def analyze_image_quality(self, image_path):
        """
        Analisa qualidade da imagem.
        
        Args:
            image_path: Caminho da imagem
        
        Returns:
            dict: Métricas de qualidade
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Calcula variância do Laplaciano (blur detection)
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        
        # Calcula brilho médio
        brightness = np.mean(gray)
        
        # Calcula contraste (desvio padrão)
        contrast = np.std(gray)
        
        # Calcula relação sinal-ruído estimada
        snr = np.mean(gray) / (np.std(gray) + 1e-6)
        
        # Detecta ruído (usando diferença com blur)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        noise = cv2.absdiff(gray, blurred)
        noise_level = np.mean(noise)
        
        return {
            'sharpness': float(laplacian_var),
            'brightness': float(brightness),
            'contrast': float(contrast),
            'snr': float(snr),
            'noise_level': float(noise_level),
            'is_blurry': laplacian_var < 100,
            'is_overexposed': brightness > 200,
            'is_underexposed': brightness < 50
        }
    
    def detect_license_plate(self, image_path):
        """
        Detecta placas de veículo na imagem.
        
        Args:
            image_path: Caminho da imagem
        
        Returns:
            list: Lista de regiões de placas detectadas
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Não foi possível carregar a imagem: {image_path}")
        
        # Pré-processamento
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Remove ruído
        denoised = cv2.bilateralFilter(gray, 11, 17, 17)
        
        # Edge detection
        edges = cv2.Canny(denoised, 30, 200)
        
        # Encontra contornos
        contours, _ = cv2.findContours(edges.copy(), cv2.RETR_TREE, 
                                       cv2.CHAIN_APPROX_SIMPLE)
        
        plates = []
        for contour in contours:
            perimeter = cv2.arcLength(contour, True)
            approx = cv2.approxPolyDP(contour, 0.02 * perimeter, True)
            
            if len(approx) == 4:
                x, y, w, h = cv2.boundingRect(approx)
                
                # Filtra por proporção típica de placa
                aspect_ratio = w / float(h)
                area = cv2.contourArea(contour)
                
                if 2 < aspect_ratio < 6 and 1000 < area < 10000:
                    plates.append({
                        'x': x,
                        'y': y,
                        'width': w,
                        'height': h,
                        'contour': contour
                    })
        
        return plates
