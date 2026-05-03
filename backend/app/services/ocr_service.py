import re
import json
from typing import Optional, Tuple, Dict
from app.schemas.book import OCRBookInfo
import logging

logger = logging.getLogger(__name__)


class OCRService:
    
    ISBN_PATTERN = re.compile(r'(?<!\d)(97[89][- ]?\d{1,5}[- ]?\d{1,7}[- ]?\d{1,6}[- ]?[\dX]|\d{9}[\dX])(?!\d)')
    EDITION_PATTERN = re.compile(r'第?(\d+)[版]?|第\s*(\d+)\s*版|(\d+)(?:st|nd|rd|th)?\s+[Ee]dition|[Ee]dition\s+(\d+)')
    PRICE_PATTERN = re.compile(r'[￥¥$]?\s*(\d+\.?\d*)\s*元?')
    
    def __init__(self):
        self.title_keywords = [
            '教程', '教材', '导论', '概论', '原理', '基础', '实践',
            '应用', '设计', '开发', '编程', '程序设计', '计算机',
            '数学', '物理', '化学', '生物', '经济', '管理', '法律',
            '英语', '语文', '历史', '地理', '政治', '思想'
        ]
    
    async def recognize_book_from_image(self, image_data: bytes) -> OCRBookInfo:
        try:
            recognized_text = self._simulate_ocr(image_data)
            return self._extract_book_info(recognized_text)
        except Exception as e:
            logger.error(f"OCR识别失败: {str(e)}")
            return OCRBookInfo(confidence=0.0)
    
    def _simulate_ocr(self, image_data: bytes) -> str:
        sample_texts = [
            "高等数学 第七版 同济大学数学系编 高等教育出版社 ISBN 978-7-04-039662-1 定价：45.00元",
            "Python程序设计 第三版 董付国著 清华大学出版社 9787302550822 定价：59.80元",
            "大学物理 第二版 张三、李四 北京大学出版社 ISBN-13: 978-7-301-25678-9",
            "数据结构与算法分析 第4版 机械工业出版社 9787111624862",
            "计算机网络 第七版 谢希仁 电子工业出版社 7-121-34567-8"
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
            total_confidence += 0.9
            confidence_count += 1
        
        edition_match = self._extract_edition(text)
        if edition_match:
            result.edition = edition_match
            total_confidence += 0.7
            confidence_count += 1
        
        publisher = self._extract_publisher(text)
        if publisher:
            result.publisher = publisher
            total_confidence += 0.6
            confidence_count += 1
        
        author = self._extract_author(text)
        if author:
            result.author = author
            total_confidence += 0.5
            confidence_count += 1
        
        title = self._extract_title(text)
        if title:
            result.title = title
            total_confidence += 0.8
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
            isbn = isbn.replace('-', '').replace(' ', '')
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
        publishers = [
            '高等教育出版社', '清华大学出版社', '北京大学出版社',
            '机械工业出版社', '电子工业出版社', '人民邮电出版社',
            '浙江大学出版社', '复旦大学出版社', '南京大学出版社',
            '武汉大学出版社', '中山大学出版社', '科学出版社'
        ]
        
        for pub in publishers:
            if pub in text:
                return pub
        
        pub_pattern = re.compile(r'([^\s]+出版社)')
        match = pub_pattern.search(text)
        if match:
            return match.group(1)
        
        return None
    
    def _extract_author(self, text: str) -> Optional[str]:
        author_patterns = [
            re.compile(r'([^\s\d]+(?:著|编|主编|编译))'),
            re.compile(r'([^\s]{2,4})\s*[等]?\s*(?:著|编)')
        ]
        
        for pattern in author_patterns:
            match = pattern.search(text)
            if match:
                author = match.group(1)
                if len(author) >= 2 and len(author) <= 20:
                    return author
        
        return None
    
    def _extract_title(self, text: str) -> Optional[str]:
        stop_words = ['ISBN', '定价', '出版社', '出版', '作者', '主编', '编著', '著', '编', '译', '第', '版', '元']
        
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
                        
                        if 2 <= len(part) <= 50:
                            return part
        
        lines = text.split('\n')
        for line in lines:
            line = line.strip()
            if line and 3 <= len(line) <= 40:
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


ocr_service = OCRService()
