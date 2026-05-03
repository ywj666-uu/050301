from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.db.models import User, Book, BorrowHistory, Course, UserCourse
from collections import Counter
import logging

logger = logging.getLogger(__name__)


class RecommendationService:
    
    def __init__(self):
        self.max_recommendations = 10
        self.min_history_count = 2
    
    def get_recommendations(
        self,
        db: Session,
        user: User,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        recommendations = []
        
        user_courses = db.query(UserCourse).filter(
            UserCourse.user_id == user.id
        ).all()
        
        if user_courses:
            course_recommendations = self._recommend_by_courses(
                db, user, user_courses
            )
            recommendations.extend(course_recommendations)
        
        borrow_history = db.query(BorrowHistory).filter(
            BorrowHistory.user_id == user.id
        ).all()
        
        if len(borrow_history) >= self.min_history_count:
            history_recommendations = self._recommend_by_history(
                db, user, borrow_history
            )
            recommendations.extend(history_recommendations)
        
        if not recommendations:
            popular_recommendations = self._recommend_popular(db)
            recommendations.extend(popular_recommendations)
        
        recommendations = self._deduplicate_recommendations(recommendations)
        recommendations.sort(key=lambda x: x.get('score', 0), reverse=True)
        
        return recommendations[:limit]
    
    def _recommend_by_courses(
        self,
        db: Session,
        user: User,
        user_courses: List[UserCourse]
    ) -> List[Dict[str, Any]]:
        recommendations = []
        
        for uc in user_courses:
            course = db.query(Course).filter(Course.id == uc.course_id).first()
            
            if not course:
                continue
            
            if course.textbook_title:
                related_books = db.query(Book).filter(
                    Book.is_available == True,
                    Book.owner_id != user.id,
                    Book.title.ilike(f"%{course.textbook_title[:5]}%")
                ).limit(5).all()
                
                for book in related_books:
                    recommendations.append({
                        'book': book,
                        'score': 0.8,
                        'reason': f"与您的课程《{course.name}》相关",
                        'type': 'course_based'
                    })
        
        return recommendations
    
    def _recommend_by_history(
        self,
        db: Session,
        user: User,
        borrow_history: List[BorrowHistory]
    ) -> List[Dict[str, Any]]:
        recommendations = []
        
        categories = [h.category for h in borrow_history if h.category]
        category_counter = Counter(categories)
        
        titles = [h.book_title for h in borrow_history]
        
        for category, count in category_counter.most_common(3):
            category_books = db.query(Book).filter(
                Book.is_available == True,
                Book.owner_id != user.id
            ).limit(10).all()
            
            for book in category_books:
                if book.title not in titles:
                    recommendations.append({
                        'book': book,
                        'score': 0.7 + (count * 0.05),
                        'reason': f"根据您借阅的{category}类书籍推荐",
                        'type': 'history_based'
                    })
        
        return recommendations
    
    def _recommend_popular(self, db: Session) -> List[Dict[str, Any]]:
        recommendations = []
        
        popular_books = db.query(Book).filter(
            Book.is_available == True
        ).limit(10).all()
        
        for book in popular_books:
            recommendations.append({
                'book': book,
                'score': 0.5,
                'reason': "热门推荐",
                'type': 'popular'
            })
        
        return recommendations
    
    def _deduplicate_recommendations(
        self,
        recommendations: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        seen_book_ids = set()
        unique_recommendations = []
        
        for rec in recommendations:
            book = rec.get('book')
            if book and book.id not in seen_book_ids:
                seen_book_ids.add(book.id)
                unique_recommendations.append(rec)
        
        return unique_recommendations
    
    def record_borrow_history(
        self,
        db: Session,
        user: User,
        book: Book,
        action_type: str = 'borrow'
    ) -> BorrowHistory:
        category = self._infer_category(book.title)
        
        history = BorrowHistory(
            user_id=user.id,
            book_id=book.id,
            book_title=book.title,
            book_author=book.author,
            category=category,
            action_type=action_type
        )
        
        db.add(history)
        db.commit()
        db.refresh(history)
        
        logger.info(f"记录借阅历史: 用户{user.id}, 书籍{book.id}, 动作{action_type}")
        
        return history
    
    def _infer_category(self, title: str) -> Optional[str]:
        if not title:
            return None
        
        title_lower = title.lower()
        
        categories = {
            '计算机': ['计算机', '编程', '程序', '软件', '网络', '数据结构', '算法', 'python', 'java', 'c++'],
            '数学': ['数学', '高数', '微积分', '线性代数', '概率', '统计'],
            '物理': ['物理', '力学', '电磁', '光学'],
            '化学': ['化学', '有机', '无机', '分析'],
            '生物': ['生物', '细胞', '遗传', '分子'],
            '经济': ['经济', '金融', '会计', '贸易', '市场'],
            '管理': ['管理', '企业', '人力', '运营', '项目'],
            '外语': ['英语', '日语', '韩语', '法语', '德语'],
            '文学': ['文学', '小说', '诗歌', '散文'],
            '历史': ['历史', '近代史', '古代史', '世界史'],
            '政治': ['政治', '思想', '马原', '毛概', '思政'],
            '艺术': ['艺术', '美术', '音乐', '设计'],
        }
        
        for category, keywords in categories.items():
            for kw in keywords:
                if kw in title_lower:
                    return category
        
        return '其他'


recommendation_service = RecommendationService()
