from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from app.db.models import User, Book, Course, UserCourse, BookCondition
import logging
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)


class MatchingService:
    
    def __init__(self):
        self.title_match_threshold = 0.6
        self.isbn_match_weight = 1.0
        self.title_match_weight = 0.7
        self.major_match_weight = 0.5
        self.grade_match_weight = 0.4
        self.condition_weight = 0.3
    
    def match_books_for_course(
        self,
        db: Session,
        course: Course,
        user: Optional[User] = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        matched_books = []
        
        available_books = db.query(Book).filter(
            Book.is_available == True
        ).all()
        
        for book in available_books:
            score, reasons = self._calculate_match_score(book, course, user)
            
            if score > 0.3:
                matched_books.append({
                    'book': book,
                    'match_score': score,
                    'match_reasons': reasons
                })
        
        matched_books.sort(key=lambda x: x['match_score'], reverse=True)
        
        return matched_books[:limit]
    
    def match_courses_for_book(
        self,
        db: Session,
        book: Book,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        matched_courses = []
        
        courses = db.query(Course).all()
        
        for course in courses:
            score, reasons = self._calculate_match_score(book, course, None)
            
            if score > 0.3:
                matched_courses.append({
                    'course': course,
                    'match_score': score,
                    'match_reasons': reasons
                })
        
        matched_courses.sort(key=lambda x: x['match_score'], reverse=True)
        
        return matched_courses[:limit]
    
    def find_potential_buyers(
        self,
        db: Session,
        book: Book,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        potential_buyers = []
        
        matched_courses = self.match_courses_for_book(db, book)
        
        for course_match in matched_courses:
            course = course_match['course']
            course_score = course_match['match_score']
            
            user_courses = db.query(UserCourse).filter(
                UserCourse.course_id == course.id,
                UserCourse.has_textbook == False
            ).all()
            
            for uc in user_courses:
                buyer = db.query(User).filter(User.id == uc.user_id).first()
                
                if buyer and buyer.id != book.owner_id:
                    score, reasons = self._calculate_buyer_score(
                        buyer, book, course, course_score
                    )
                    
                    potential_buyers.append({
                        'user': buyer,
                        'course': course,
                        'match_score': score,
                        'match_reasons': reasons
                    })
        
        potential_buyers.sort(key=lambda x: x['match_score'], reverse=True)
        
        seen_users = set()
        unique_buyers = []
        for buyer in potential_buyers:
            if buyer['user'].id not in seen_users:
                seen_users.add(buyer['user'].id)
                unique_buyers.append(buyer)
        
        return unique_buyers[:limit]
    
    def _calculate_match_score(
        self,
        book: Book,
        course: Course,
        user: Optional[User]
    ) -> tuple[float, List[str]]:
        total_score = 0.0
        max_score = 0.0
        reasons = []
        
        if book.isbn and course.textbook_isbn:
            book_isbn = book.isbn.replace('-', '').replace(' ', '')
            course_isbn = course.textbook_isbn.replace('-', '').replace(' ', '')
            
            if book_isbn == course_isbn:
                total_score += self.isbn_match_weight
                reasons.append("ISBN完全匹配")
            max_score += self.isbn_match_weight
        
        if book.title and course.textbook_title:
            title_similarity = self._calculate_text_similarity(
                book.title, course.textbook_title
            )
            
            if title_similarity >= self.title_match_threshold:
                total_score += title_similarity * self.title_match_weight
                reasons.append(f"书名相似度: {title_similarity:.0%}")
            max_score += self.title_match_weight
        
        if user and user.major and course.major:
            if user.major == course.major:
                total_score += self.major_match_weight
                reasons.append("专业匹配")
            max_score += self.major_match_weight
        
        if user and user.grade and course.grade:
            if user.grade <= course.grade:
                total_score += self.grade_match_weight
                reasons.append(f"年级匹配({user.grade}年级需要{course.grade}年级教材)")
            max_score += self.grade_match_weight
        
        if max_score > 0:
            normalized_score = total_score / max_score
        else:
            normalized_score = 0.0
        
        return normalized_score, reasons
    
    def _calculate_buyer_score(
        self,
        buyer: User,
        book: Book,
        course: Course,
        base_score: float
    ) -> tuple[float, List[str]]:
        score = base_score
        reasons = []
        
        if buyer.major and book.owner:
            if buyer.major == book.owner.major:
                score += 0.1
                reasons.append("同专业")
        
        if buyer.grade and book.owner and book.owner.grade:
            if buyer.grade < book.owner.grade:
                score += 0.1
                reasons.append("低年级需求")
        
        if book.condition in [BookCondition.NEW, BookCondition.LIKE_NEW]:
            score += 0.05
            reasons.append("成色好")
        
        return min(score, 1.0), reasons
    
    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        text1_clean = self._normalize_text(text1)
        text2_clean = self._normalize_text(text2)
        
        return SequenceMatcher(None, text1_clean, text2_clean).ratio()
    
    def _normalize_text(self, text: str) -> str:
        if not text:
            return ""
        
        import re
        text = text.lower()
        text = re.sub(r'[第版版次\d\s\-_:：（）()\[\]【】]+', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        
        return text.strip()


matching_service = MatchingService()
