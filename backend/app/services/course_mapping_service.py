from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.db.models import (
    User, Book, Course, ISBNCourseMapping, 
    UserCourse, BookCondition
)
import logging
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)


class CourseMappingService:
    
    def __init__(self):
        self.isbn_match_weight = 1.0
        self.title_match_weight = 0.7
        self.publisher_match_weight = 0.3
        self.author_match_weight = 0.4
        self.min_match_score = 0.5
    
    def map_isbn_to_course(
        self,
        db: Session,
        isbn: str,
        book_title: Optional[str] = None,
        author: Optional[str] = None,
        publisher: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        isbn_clean = self._clean_isbn(isbn)
        
        matched_courses = []
        
        if isbn_clean:
            direct_mappings = db.query(ISBNCourseMapping).filter(
                ISBNCourseMapping.isbn == isbn_clean
            ).all()
            
            for mapping in direct_mappings:
                course = db.query(Course).filter(Course.id == mapping.course_id).first()
                if course:
                    matched_courses.append({
                        'course': course,
                        'mapping': mapping,
                        'match_score': mapping.mapping_confidence,
                        'match_reasons': ['ISBN直接映射'],
                        'is_direct_match': True
                    })
        
        if not matched_courses or len(matched_courses) == 0:
            fuzzy_matches = self._fuzzy_match_course(
                db=db,
                isbn=isbn_clean,
                book_title=book_title,
                author=author,
                publisher=publisher
            )
            matched_courses.extend(fuzzy_matches)
        
        matched_courses.sort(key=lambda x: x['match_score'], reverse=True)
        
        return matched_courses
    
    def _fuzzy_match_course(
        self,
        db: Session,
        isbn: Optional[str],
        book_title: Optional[str],
        author: Optional[str],
        publisher: Optional[str]
    ) -> List[Dict[str, Any]]:
        matches = []
        
        courses = db.query(Course).filter(
            Course.textbook_title.isnot(None)
        ).all()
        
        for course in courses:
            total_score = 0.0
            max_score = 0.0
            reasons = []
            
            if isbn and course.textbook_isbn:
                course_isbn_clean = self._clean_isbn(course.textbook_isbn)
                if course_isbn_clean == isbn:
                    total_score += self.isbn_match_weight
                    reasons.append('ISBN匹配')
                max_score += self.isbn_match_weight
            
            if book_title and course.textbook_title:
                title_similarity = self._calculate_text_similarity(
                    book_title, course.textbook_title
                )
                if title_similarity >= 0.6:
                    total_score += title_similarity * self.title_match_weight
                    reasons.append(f'书名相似度: {title_similarity:.0%}')
                max_score += self.title_match_weight
            
            if author:
                if author in (course.textbook_title or ''):
                    total_score += self.author_match_weight * 0.5
                    reasons.append('作者匹配')
                max_score += self.author_match_weight
            
            if max_score > 0:
                normalized_score = total_score / max_score
                if normalized_score >= self.min_match_score:
                    matches.append({
                        'course': course,
                        'mapping': None,
                        'match_score': normalized_score,
                        'match_reasons': reasons,
                        'is_direct_match': False
                    })
        
        matches.sort(key=lambda x: x['match_score'], reverse=True)
        
        return matches[:5]
    
    def create_mapping(
        self,
        db: Session,
        isbn: str,
        course_id: int,
        book_title: Optional[str] = None,
        mapping_confidence: float = 1.0,
        is_manual: bool = False
    ) -> ISBNCourseMapping:
        isbn_clean = self._clean_isbn(isbn)
        
        existing = db.query(ISBNCourseMapping).filter(
            ISBNCourseMapping.isbn == isbn_clean,
            ISBNCourseMapping.course_id == course_id
        ).first()
        
        if existing:
            return existing
        
        mapping = ISBNCourseMapping(
            isbn=isbn_clean,
            course_id=course_id,
            book_title=book_title,
            mapping_confidence=mapping_confidence,
            is_manual=is_manual
        )
        
        db.add(mapping)
        db.commit()
        db.refresh(mapping)
        
        logger.info(f'创建ISBN映射: {isbn_clean} -> 课程 {course_id}')
        
        return mapping
    
    def batch_map_isbns(
        self,
        db: Session,
        isbns: List[str],
        auto_create: bool = True
    ) -> Dict[str, Any]:
        results = []
        matched_count = 0
        
        for isbn in isbns:
            isbn_clean = self._clean_isbn(isbn)
            
            mappings = self.map_isbn_to_course(
                db=db,
                isbn=isbn_clean
            )
            
            is_matched = len(mappings) > 0
            if is_matched:
                matched_count += 1
            
            matched_courses_info = []
            for m in mappings:
                course = m['course']
                matched_courses_info.append({
                    'course_id': course.id,
                    'course_name': course.name,
                    'course_code': course.code,
                    'textbook_title': course.textbook_title,
                    'textbook_isbn': course.textbook_isbn,
                    'match_score': m['match_score'],
                    'match_reasons': m['match_reasons'],
                    'is_direct_match': m['is_direct_match']
                })
            
            recommendations = []
            if not is_matched:
                recommendations = self._get_recommendations(isbn_clean)
            
            results.append({
                'isbn': isbn_clean,
                'original_isbn': isbn,
                'is_matched': is_matched,
                'match_score': mappings[0]['match_score'] if mappings else 0.0,
                'matched_courses': matched_courses_info,
                'recommendations': recommendations
            })
        
        return {
            'total_count': len(isbns),
            'matched_count': matched_count,
            'results': results
        }
    
    def find_books_for_course(
        self,
        db: Session,
        course_id: int,
        user: Optional[User] = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        course = db.query(Course).filter(Course.id == course_id).first()
        
        if not course:
            return []
        
        matched_books = []
        
        mappings = db.query(ISBNCourseMapping).filter(
            ISBNCourseMapping.course_id == course_id
        ).all()
        
        isbns = [m.isbn for m in mappings]
        if course.textbook_isbn:
            isbns.append(self._clean_isbn(course.textbook_isbn))
        
        if isbns:
            books_by_isbn = db.query(Book).filter(
                Book.is_available == True,
                Book.isbn.in_(isbns)
            ).all()
            
            for book in books_by_isbn:
                if user and book.owner_id == user.id:
                    continue
                    
                matched_books.append({
                    'book': book,
                    'match_score': 0.9,
                    'match_reasons': ['ISBN匹配'],
                    'match_type': 'isbn'
                })
        
        if course.textbook_title:
            all_books = db.query(Book).filter(
                Book.is_available == True
            ).all()
            
            for book in all_books:
                if user and book.owner_id == user.id:
                    continue
                    
                if any(b['book'].id == book.id for b in matched_books):
                    continue
                
                title_similarity = self._calculate_text_similarity(
                    book.title or '', course.textbook_title
                )
                
                if title_similarity >= 0.6:
                    matched_books.append({
                        'book': book,
                        'match_score': title_similarity * 0.8,
                        'match_reasons': [f'书名相似度: {title_similarity:.0%}'],
                        'match_type': 'title'
                    })
        
        matched_books.sort(key=lambda x: x['match_score'], reverse=True)
        
        return matched_books[:limit]
    
    def find_courses_for_book(
        self,
        db: Session,
        book: Book,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        mappings = self.map_isbn_to_course(
            db=db,
            isbn=book.isbn or '',
            book_title=book.title,
            author=book.author,
            publisher=book.publisher
        )
        
        results = []
        for m in mappings:
            course = m['course']
            results.append({
                'course_id': course.id,
                'course_name': course.name,
                'course_code': course.code,
                'major': course.major,
                'grade': course.grade,
                'semester': course.semester,
                'textbook_title': course.textbook_title,
                'textbook_isbn': course.textbook_isbn,
                'match_score': m['match_score'],
                'match_reasons': m['match_reasons'],
                'is_direct_match': m['is_direct_match'],
                'potential_buyers_count': self._get_potential_buyers_count(db, course)
            })
        
        return results[:limit]
    
    def _get_potential_buyers_count(self, db: Session, course: Course) -> int:
        count = db.query(UserCourse).filter(
            UserCourse.course_id == course.id,
            UserCourse.has_textbook == False
        ).count()
        
        return count
    
    def _clean_isbn(self, isbn: Optional[str]) -> str:
        if not isbn:
            return ''
        isbn = isbn.replace('-', '').replace(' ', '').strip()
        return isbn.upper()
    
    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        text1_clean = self._normalize_text(text1)
        text2_clean = self._normalize_text(text2)
        
        if not text1_clean or not text2_clean:
            return 0.0
        
        return SequenceMatcher(None, text1_clean, text2_clean).ratio()
    
    def _normalize_text(self, text: str) -> str:
        if not text:
            return ''
        
        import re
        text = text.lower()
        text = re.sub(r'[第版版次\d\s\-_:：（）()\[\]【】]+', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        
        return text.strip()
    
    def _get_recommendations(self, isbn: str) -> List[str]:
        return [
            '请确认ISBN是否正确',
            '您可以手动选择对应的课程',
            '联系管理员添加该ISBN到课程图谱'
        ]


course_mapping_service = CourseMappingService()
