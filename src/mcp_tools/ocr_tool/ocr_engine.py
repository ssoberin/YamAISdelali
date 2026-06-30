"""
OCR движок для распознавания текста со сканов.

Поддерживает:
- Tesseract (через pytesseract)
- PaddleOCR (через paddleocr)

В MVP используем Tesseract + PyMuPDF (без Poppler!).
"""

from pathlib import Path
from typing import List, Optional
import os
import time

from src.config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class OCREngine:
    """
    Обёртка над OCR движками.
    """

    def __init__(self, engine: str | None = None):
        """
        Args:
            engine: Название движка (tesseract, paddleocr). По умолчанию из settings.
        """
        self.engine_name = engine or settings.ocr.engine
        self.languages = settings.ocr.languages.split(",")
        
        logger.info(
            "OCR Engine инициализирован",
            engine=self.engine_name,
            languages=self.languages,
        )
        
        # Инициализация движка
        if self.engine_name == "tesseract":
            self._init_tesseract()
        elif self.engine_name == "paddleocr":
            self._init_paddleocr()
        else:
            raise ValueError(f"Неизвестный OCR движок: {self.engine_name}")

    def _init_tesseract(self):
        """Инициализация Tesseract."""
        try:
            import pytesseract
            
            self.pytesseract = pytesseract
            
            # Устанавливаем путь к tesseract, если указан
            tesseract_cmd = getattr(settings.ocr, 'tesseract_cmd', 'tesseract')
            if tesseract_cmd and tesseract_cmd != "tesseract":
                pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
                logger.info(f"Tesseract path установлен: {tesseract_cmd}")
            
            logger.info("Tesseract инициализирован (используем PyMuPDF для PDF)")
            
        except ImportError as e:
            logger.error("Не удалось импортировать pytesseract", error=str(e))
            raise

    def _init_paddleocr(self):
        """Инициализация PaddleOCR."""
        try:
            from paddleocr import PaddleOCR
            
            self.paddleocr = PaddleOCR(
                use_angle_cls=True,
                lang="ch",
                show_log=False,
            )
            
            logger.info("PaddleOCR инициализирован")
            
        except ImportError as e:
            logger.error("Не удалось импортировать paddleocr", error=str(e))
            raise

    def recognize_pdf(
        self,
        file_path: Path,
        dpi: int | None = None,
    ) -> List[dict]:
        """
        Распознаёт текст из PDF (скан).

        Args:
            file_path: Путь к PDF файлу
            dpi: DPI для рендеринга (по умолчанию из settings)

        Returns:
            Список словарей с результатами по страницам:
            [{"page": 1, "text": "...", "confidence": 0.95}, ...]
        """
        start_time = time.time()
        dpi = dpi or settings.ocr.dpi
        
        logger.info(
            "Начало OCR обработки PDF",
            file=str(file_path),
            dpi=dpi,
        )
        
        try:
            if self.engine_name == "tesseract":
                return self._recognize_with_tesseract(file_path, dpi)
            elif self.engine_name == "paddleocr":
                return self._recognize_with_paddleocr(file_path)
            
        except Exception as e:
            logger.error("Ошибка OCR", file=str(file_path), error=str(e))
            raise

    def _recognize_with_tesseract(self, file_path: Path, dpi: int) -> List[dict]:
        """Распознавание через Tesseract + PyMuPDF (без Poppler!)."""
        try:
            import fitz  # PyMuPDF
            from PIL import Image
            import io
            
            # Открываем PDF
            doc = fitz.open(str(file_path))
            logger.info(f"Открыт PDF: {len(doc)} страниц")
            
            results = []
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                
                # Рендерим страницу в изображение с нужным DPI
                zoom = dpi / 72  # 72 DPI — базовое разрешение PDF
                mat = fitz.Matrix(zoom, zoom)
                pix = page.get_pixmap(matrix=mat)
                
                # Конвертируем в PIL Image
                img_data = pix.tobytes("png")
                image = Image.open(io.BytesIO(img_data))
                
                # Распознаём текст через Tesseract
                text = self.pytesseract.image_to_string(
                    image,
                    lang="+".join(self.languages),
                )
                
                # Оценка уверенности
                confidence = self._estimate_confidence(text)
                
                results.append({
                    "page": page_num + 1,
                    "text": text.strip(),
                    "confidence": confidence,
                })
                
                logger.debug(
                    "Страница обработана",
                    page=page_num + 1,
                    chars=len(text),
                    confidence=confidence,
                )
            
            doc.close()
            
            logger.info(
                "OCR завершён",
                pages=len(results),
                total_time_ms=int((time.time() - start_time) * 1000),
            )
            
            return results
            
        except Exception as e:
            error_msg = str(e)
            logger.error(
                "Не удалось обработать PDF",
                error=error_msg,
            )
            
            if "tesseract" in error_msg.lower():
                raise RuntimeError(
                    f"Tesseract не найден. Установите Tesseract:\n"
                    f"https://github.com/UB-Mannheim/tesseract/wiki\n\n"
                    f"Ошибка: {error_msg}"
                ) from e
            raise

    def _recognize_with_paddleocr(self, file_path: Path) -> List[dict]:
        """Распознавание через PaddleOCR."""
        # TODO: Реализовать PaddleOCR
        logger.warning("PaddleOCR пока не реализован, используем заглушку")
        return []

    def _estimate_confidence(self, text: str) -> float:
        """
        Упрощённая оценка уверенности OCR.
        
        Для MVP используем эвристику: чем больше текста и меньше "мусора", 
        тем выше уверенность.
        """
        if not text.strip():
            return 0.0
        
        import re
        normal_chars = len(re.findall(r'[\w\s.,;:!?()-]', text))
        total_chars = len(text)
        
        if total_chars == 0:
            return 0.0
        
        confidence = normal_chars / total_chars
        return max(0.5, min(1.0, confidence))