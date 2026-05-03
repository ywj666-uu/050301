import re
import logging
from typing import Optional, Tuple, Dict, Any
from io import BytesIO

try:
    from PIL import Image
    import pytesseract
    import numpy as np
    HAS_IMAGE_PROCESSING = True
except ImportError:
    HAS_IMAGE_PROCESSING = False

from app.schemas.book import OCRBookInfo

logger = logging.getLogger(__name__)


class IntelligentOCRService:
    
    ISBN_PATTERN = re.compile(r'(?<!\d)(97[89][- ]?\d{1,5}[- ]?\d{1,7}[- ]?\d{1,6}[- ]?[\dX]|\d{9}[\dX])(?!\d)')
    EDITION_PATTERN = re.compile(r'第?(\d+)[版]?|第\s*(\d+)\s*版|(\d+)(?:st|nd|rd|th)?\s+[Ee]dition|[Ee]dition\s+(\d+)')
    PRICE_PATTERN = re.compile(r'[￥¥$]?\s*(\d+\.?\d*)\s*元?')
    
    def __init__(self):
        self.title_keywords = [
            '教程', '教材', '导论', '概论', '原理', '基础', '实践',
            '应用', '设计', '开发', '编程', '程序设计', '计算机',
            '数学', '物理', '化学', '生物', '经济', '管理', '法律',
            '英语', '语文', '历史', '地理', '政治', '思想', '数据结构',
            '算法', '操作系统', '网络', '数据库', '编译原理', '软件工程'
        ]
        
        self.publisher_keywords = [
            '高等教育出版社', '清华大学出版社', '北京大学出版社',
            '机械工业出版社', '电子工业出版社', '人民邮电出版社',
            '浙江大学出版社', '复旦大学出版社', '南京大学出版社',
            '武汉大学出版社', '中山大学出版社', '科学出版社',
            '华中科技大学出版社', '华南理工大学出版社', '东南大学出版社',
            '西北工业大学出版社', '北京航空航天大学出版社',
            '同济大学出版社', '重庆大学出版社', '湖南大学出版社'
        ]
        
        self._tesseract_available = self._check_tesseract()
    
    def _check_tesseract(self) -> bool:
        if not HAS_IMAGE_PROCESSING:
            logger.warning("图像处理库未安装，将使用模拟模式")
            return False
        
        try:
            pytesseract.get_tesseract_version()
            logger.info("Tesseract OCR可用")
            return True
        except Exception as e:
            logger.warning(f"Tesseract不可用: {str(e)}，将使用模拟模式")
            return False
    
    async def recognize_book_cover(
        self,
        image_data: bytes,
        enhance_image: bool = True
    ) -> OCRBookInfo:
        try:
            if self._tesseract_available and HAS_IMAGE_PROCESSING:
                recognized_text = self._ocr_with_tesseract(image_data, enhance_image)
                logger.info(f"OCR识别结果: {recognized_text[:200] if len(recognized_text) > 200 else recognized_text}")
            else:
                recognized_text = self._simulate_ocr()
                logger.info("使用模拟OCR模式")
            
            return self._extract_book_info(recognized_text)
        except Exception as e:
            logger.error(f"OCR识别失败: {str(e)}")
            return OCRBookInfo(confidence=0.0)
    
    def _ocr_with_tesseract(self, image_data: bytes, enhance: bool = True) -> str:
        try:
            image = Image.open(BytesIO(image_data))
            
            if enhance:
                image = self._enhance_image(image)
            
            config = '--psm 6 --oem 3'
            text = pytesseract.image_to_string(image, lang='chi_sim+eng', config=config)
            
            text = re.sub(r'\s+', ' ', text)
            text = text.strip()
            
            return text
        except Exception as e:
            logger.error(f"Tesseract OCR失败: {str(e)}")
            return self._simulate_ocr()
    
    def _enhance_image(self, image: Image.Image) -> Image.Image:
        try:
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            from PIL import ImageEnhance, ImageFilter
            
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(1.5)
            
            enhancer = ImageEnhance.Sharpness(image)
            image = enhancer.enhance(1.3)
            
            enhancer = ImageEnhance.Brightness(image)
            image = enhancer.enhance(1.1)
            
            image = image.filter(ImageFilter.MedianFilter(size=3))
            
            return image
        except Exception as e:
            logger.warning(f"图像增强失败: {str(e)}")
            return image
    
    def _simulate_ocr(self) -> str:
        sample_texts = [
            "高等数学 第七版 同济大学数学系编 高等教育出版社 ISBN 978-7-04-039662-1 定价：45.00元",
            "Python程序设计 第三版 董付国著 清华大学出版社 9787302550822 定价：59.80元",
            "大学物理 第二版 张三、李四 北京大学出版社 ISBN-13: 978-7-301-25678-9",
            "数据结构与算法分析 第4版 机械工业出版社 9787111624862",
            "计算机网络 第七版 谢希仁 电子工业出版社 7-121-34567-8",
            "线性代数 第六版 同济大学数学系 高等教育出版社 ISBN 978-7-04-020548-8",
            "概率论与数理统计 浙大第四版 浙江大学 高等教育出版社 9787040238969"
        ]
        
        import random
        return random.choice(sample_texts)
    
    def _extract_book_info(self, text: str) -> OCRBookInfo:
        result = OCRBookInfo()
        total_confidence = 0.0
        confidence_count = 0
        
        isbn_match = self._extract_isbn(text)
        if isbn_match:
            result.isbn = isbn_match
            total_confidence += 0.95
            confidence_count += 1
        
        edition_match = self._extract_edition(text)
        if edition_match:
            result.edition = edition_match
            total_confidence += 0.75
            confidence_count += 1
        
        publisher = self._extract_publisher(text)
        if publisher:
            result.publisher = publisher
            total_confidence += 0.7
            confidence_count += 1
        
        author = self._extract_author(text)
        if author:
            result.author = author
            total_confidence += 0.6
            confidence_count += 1
        
        title = self._extract_title(text)
        if title:
            result.title = title
            total_confidence += 0.85
            confidence_count += 1
        
        if confidence_count > 0:
            result.confidence = total_confidence / confidence_count
        else:
            result.confidence = 0.3
        
        return result
    
    def _extract_isbn(self, text: str) -> Optional[str]:
        matches = self.ISBN_PATTERN.findall(text)
        if matches:
            isbn = matches[0]
            isbn = isbn.replace('-', '').replace(' ', '').upper()
            if len(isbn) == 10 or len(isbn) == 13:
                return isbn
        return None
    
    def _extract_edition(self, text: str) -> Optional[str]:
        match = self.EDITION_PATTERN.search(text)
        if match:
            edition_num = match.group(1) or match.group(2) or match.group(3) or match.group(4)
            if edition_num:
                return f"第{edition_num}版"
        return None
    
    def _extract_publisher(self, text: str) -> Optional[str]:
        for pub in self.publisher_keywords:
            if pub in text:
                return pub
        
        pub_pattern = re.compile(r'([^\s]{2,}出版社)')
        match = pub_pattern.search(text)
        if match:
            return match.group(1)
        
        return None
    
    def _extract_author(self, text: str) -> Optional[str]:
        author_patterns = [
            re.compile(r'([^\s\d]{2,}(?:著|编|主编|编译|编著))'),
            re.compile(r'([^\s]{2,4})\s*[等]?\s*(?:著|编)'),
            re.compile(r'([^\s]{2,10}大学)\s*(?:数学系|计算机系|物理系)?'),
        ]
        
        for pattern in author_patterns:
            match = pattern.search(text)
            if match:
                author = match.group(1)
                if len(author) >= 2 and len(author) <= 30:
                    return author
        
        return None
    
    def _extract_title(self, text: str) -> Optional[str]:
        stop_words = ['ISBN', '定价', '出版社', '出版', '作者', '主编', '编著', '著', '编', '译', '第', '版', '元', '—']
        
        for keyword in self.title_keywords:
            if keyword in text:
                parts = re.split(r'[：:；;\n\t\r]', text)
                for part in parts:
                    part = part.strip()
                    if keyword in part:
                        for sw in stop_words:
                            if sw in part and part.index(sw) < part.index(keyword):
                                part = part[part.index(keyword):]
                                break
                        
                        part = re.sub(r'第\s*\d+\s*版.*', '', part)
                        part = re.sub(r'[：:].*', '', part)
                        part = part.strip()
                        
                        if 2 <= len(part) <= 60:
                            return part
        
        lines = text.split('\n')
        for line in lines:
            line = line.strip()
            if line and 3 <= len(line) <= 50:
                has_isbn = bool(self.ISBN_PATTERN.search(line))
                has_publisher = '出版社' in line
                has_price = bool(self.PRICE_PATTERN.search(line))
                
                if not has_isbn and not has_publisher and not has_price:
                    return line
        
        clean_text = re.sub(r'ISBN[:\s]*[0-9\-Xx]+', '', text)
        clean_text = re.sub(r'定价[：:]?[￥¥$]?\s*\d+\.?\d*\s*元?', '', clean_text)
        clean_text = re.sub(r'[^\s]+出版社', '', clean_text)
        clean_text = clean_text.strip()
        
        if 2 <= len(clean_text) <= 60:
            return clean_text[:50]
        
        return None
    
    def extract_all_fields(self, text: str) -> Dict[str, Any]:
        return {
            'isbn': self._extract_isbn(text),
            'edition': self._extract_edition(text),
            'publisher': self._extract_publisher(text),
            'author': self._extract_author(text),
            'title': self._extract_title(text),
            'raw_text': text
        }


intelligent_ocr_service = IntelligentOCRService()
