from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from app.db.models import (
    User, Book, BookListItem, BookList,
    BorrowHistory, Order, UserCourse, Course
)
import logging
from collections import defaultdict
import random
import math

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False

logger = logging.getLogger(__name__)


class InterestExplorationService:
    
    def __init__(self):
        self.min_history_for_collab = 3
        self.collab_similarity_threshold = 0.3
        self.exploration_weight = 0.3
        self.exploitation_weight = 0.7
        
        self.category_relations = {
            '计算机': {'编程', '算法', '网络', '操作系统', '数据库', '人工智能'},
            '数学': {'高数', '线性代数', '概率', '统计', '离散数学'},
            '物理': {'力学', '电磁', '光学', '热学', '量子'},
            '经济': {'金融', '会计', '贸易', '市场', '管理'},
            '管理': {'企业管理', '人力资源', '项目管理', '运营'},
            '外语': {'英语', '日语', '韩语', '法语', '德语'},
        }
        
        self.difficulty_levels = {
            '入门': 1,
            '基础': 2,
            '进阶': 3,
            '高级': 4,
            '专业': 5
        }
    
    def select_books_for_blind_box(
        self,
        db: Session,
        book_list: BookList,
        buyer: User,
        min_count: int = 3,
        max_count: int = 10
    ) -> Tuple[List[BookListItem], Dict[str, Any]]:
        available_items = db.query(BookListItem).filter(
            BookListItem.book_list_id == book_list.id,
            BookListItem.is_reserved == False
        ).all()
        
        if len(available_items) < min_count:
            raise ValueError(f'盲盒书籍不足，需要至少{min_count}本')
        
        user_profile = self._build_user_profile(db, buyer)
        
        book_scores = self._calculate_book_scores(
            db=db,
            books=available_items,
            user_profile=user_profile,
            buyer=buyer
        )
        
        selected_books = self._exploration_selection(
            book_scores=book_scores,
            min_count=min_count,
            max_count=min(max_count, len(available_items)),
            user_profile=user_profile
        )
        
        selected_items = [bs['book'] for bs in selected_books]
        
        selection_metrics = {
            'total_available': len(available_items),
            'selected_count': len(selected_items),
            'average_score': sum(bs['total_score'] for bs in selected_books) / len(selected_books) if selected_books else 0,
            'exploration_ratio': sum(1 for bs in selected_books if bs.get('is_exploration', False)) / len(selected_books) if selected_books else 0,
            'user_profile': user_profile,
            'selected_books': [
                {
                    'title': bs['book'].title,
                    'score': bs['total_score'],
                    'is_exploration': bs.get('is_exploration', False),
                    'match_reasons': bs.get('match_reasons', [])
                }
                for bs in selected_books
            ]
        }
        
        return selected_items, selection_metrics
    
    def _build_user_profile(
        self,
        db: Session,
        user: User
    ) -> Dict[str, Any]:
        profile = {
            'user_id': user.id,
            'major': user.major,
            'grade': user.grade,
            'borrow_history': [],
            'course_history': [],
            'order_history': [],
            'category_preferences': defaultdict(float),
            'category_counts': defaultdict(int),
            'author_preferences': defaultdict(float),
            'difficulty_preference': 2.0,
            'has_sufficient_history': False
        }
        
        borrow_history = db.query(BorrowHistory).filter(
            BorrowHistory.user_id == user.id
        ).order_by(desc(BorrowHistory.created_at)).all()
        
        profile['borrow_history'] = [
            {
                'book_title': h.book_title,
                'category': h.category,
                'action_type': h.action_type,
                'created_at': h.created_at
            }
            for h in borrow_history
        ]
        
        user_courses = db.query(UserCourse).filter(
            UserCourse.user_id == user.id
        ).all()
        
        profile['course_history'] = [
            {
                'course_id': uc.course_id,
                'has_textbook': uc.has_textbook
            }
            for uc in user_courses
        ]
        
        orders = db.query(Order).filter(
            Order.buyer_id == user.id
        ).order_by(desc(Order.created_at)).limit(20).all()
        
        profile['order_history'] = [
            {
                'order_no': o.order_no,
                'price': o.price,
                'status': o.status.value if o.status else None
            }
            for o in orders
        ]
        
        all_history = borrow_history
        if len(all_history) >= self.min_history_for_collab:
            profile['has_sufficient_history'] = True
        
        for h in borrow_history:
            if h.category:
                profile['category_counts'][h.category] += 1
                profile['category_preferences'][h.category] += 1.0
        
        total_borrows = max(len(borrow_history), 1)
        for category in profile['category_preferences']:
            profile['category_preferences'][category] /= total_borrows
        
        return profile
    
    def _calculate_book_scores(
        self,
        db: Session,
        books: List[BookListItem],
        user_profile: Dict[str, Any],
        buyer: User
    ) -> List[Dict[str, Any]]:
        scored_books = []
        
        similar_users = self._find_similar_users(
            db=db,
            buyer=buyer,
            user_profile=user_profile
        )
        
        for book_item in books:
            score_details = {
                'book': book_item,
                'scores': {},
                'total_score': 0.0,
                'match_reasons': [],
                'is_exploration': False
            }
            
            category_score = self._calculate_category_score(
                book_item=book_item,
                user_profile=user_profile
            )
            score_details['scores']['category'] = category_score
            score_details['total_score'] += category_score * 0.3
            
            if category_score > 0.5:
                score_details['match_reasons'].append('类别匹配')
            
            collab_score = self._calculate_collaborative_score(
                db=db,
                book_item=book_item,
                similar_users=similar_users,
                user_profile=user_profile
            )
            score_details['scores']['collaborative'] = collab_score
            score_details['total_score'] += collab_score * 0.35
            
            if collab_score > 0.3:
                score_details['match_reasons'].append('相似用户喜欢')
            
            course_score = self._calculate_course_relevance_score(
                db=db,
                book_item=book_item,
                user_profile=user_profile
            )
            score_details['scores']['course'] = course_score
            score_details['total_score'] += course_score * 0.25
            
            if course_score > 0.5:
                score_details['match_reasons'].append('课程相关')
            
            condition_score = self._calculate_condition_score(
                book_item=book_item
            )
            score_details['scores']['condition'] = condition_score
            score_details['total_score'] += condition_score * 0.1
            
            exploration_score = self._calculate_exploration_score(
                book_item=book_item,
                user_profile=user_profile
            )
            score_details['scores']['exploration'] = exploration_score
            score_details['is_exploration'] = exploration_score > 0.5
            
            if exploration_score > 0.5:
                score_details['match_reasons'].append('兴趣探索')
            
            scored_books.append(score_details)
        
        return scored_books
    
    def _find_similar_users(
        self,
        db: Session,
        buyer: User,
        user_profile: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        similar_users = []
        
        query = db.query(User).filter(
            User.id != buyer.id,
            User.is_active == True
        )
        
        if buyer.major:
            query = query.filter(
                or_(User.major == buyer.major, User.major == None)
            )
        
        if buyer.grade:
            grade_range = [buyer.grade - 1, buyer.grade, buyer.grade + 1]
            query = query.filter(User.grade.in_(grade_range))
        
        candidates = query.limit(100).all()
        
        for candidate in candidates:
            similarity = self._calculate_user_similarity(
                db=db,
                user1=buyer,
                user2=candidate,
                user_profile=user_profile
            )
            
            if similarity >= self.collab_similarity_threshold:
                similar_users.append({
                    'user': candidate,
                    'similarity': similarity
                })
        
        similar_users.sort(key=lambda x: x['similarity'], reverse=True)
        
        return similar_users[:20]
    
    def _calculate_user_similarity(
        self,
        db: Session,
        user1: User,
        user2: User,
        user_profile: Dict[str, Any]
    ) -> float:
        similarity = 0.0
        weight_sum = 0.0
        
        if user1.major and user2.major:
            if user1.major == user2.major:
                similarity += 0.4
            weight_sum += 0.4
        
        if user1.grade and user2.grade:
            grade_diff = abs(user1.grade - user2.grade)
            if grade_diff == 0:
                similarity += 0.3
            elif grade_diff == 1:
                similarity += 0.2
            elif grade_diff == 2:
                similarity += 0.1
            weight_sum += 0.3
        
        user1_history = db.query(BorrowHistory).filter(
            BorrowHistory.user_id == user1.id
        ).all()
        
        user2_history = db.query(BorrowHistory).filter(
            BorrowHistory.user_id == user2.id
        ).all()
        
        if user1_history and user2_history:
            common_categories = set()
            user1_categories = set(h.category for h in user1_history if h.category)
            user2_categories = set(h.category for h in user2_history if h.category)
            
            if user1_categories and user2_categories:
                intersection = user1_categories & user2_categories
                union = user1_categories | user2_categories
                
                if union:
                    category_sim = len(intersection) / len(union)
                    similarity += category_sim * 0.3
                    weight_sum += 0.3
        
        return similarity / max(weight_sum, 0.001) if weight_sum > 0 else 0.0
    
    def _calculate_category_score(
        self,
        book_item: BookListItem,
        user_profile: Dict[str, Any]
    ) -> float:
        if not book_item.title:
            return 0.3
        
        book_category = self._infer_category(book_item.title)
        
        if book_category in user_profile['category_preferences']:
            return user_profile['category_preferences'][book_category]
        
        for user_cat, preference in user_profile['category_preferences'].items():
            if book_category in self._get_related_categories(user_cat):
                return preference * 0.7
        
        return 0.2
    
    def _calculate_collaborative_score(
        self,
        db: Session,
        book_item: BookListItem,
        similar_users: List[Dict[str, Any]],
        user_profile: Dict[str, Any]
    ) -> float:
        if not similar_users or not user_profile.get('has_sufficient_history', False):
            return 0.3
        
        total_score = 0.0
        total_weight = 0.0
        
        for similar_user in similar_users:
            user = similar_user['user']
            similarity = similar_user['similarity']
            
            user_borrows = db.query(BorrowHistory).filter(
                BorrowHistory.user_id == user.id
            ).all()
            
            for borrow in user_borrows:
                title_sim = self._title_similarity(
                    book_item.title or '',
                    borrow.book_title or ''
                )
                
                if title_sim > 0.6:
                    total_score += similarity * title_sim
                    total_weight += similarity
        
        return total_score / max(total_weight, 0.001) if total_weight > 0 else 0.3
    
    def _calculate_course_relevance_score(
        self,
        db: Session,
        book_item: BookListItem,
        user_profile: Dict[str, Any]
    ) -> float:
        if not user_profile.get('course_history'):
            return 0.3
        
        max_score = 0.0
        
        for course_info in user_profile['course_history']:
            if course_info.get('has_textbook'):
                continue
            
            course = db.query(Course).filter(
                Course.id == course_info['course_id']
            ).first()
            
            if not course:
                continue
            
            if course.textbook_title:
                title_sim = self._title_similarity(
                    book_item.title or '',
                    course.textbook_title
                )
                
                if title_sim > max_score:
                    max_score = title_sim
            
            if course.name:
                name_sim = self._title_similarity(
                    book_item.title or '',
                    course.name
                )
                
                if name_sim * 0.8 > max_score:
                    max_score = name_sim * 0.8
        
        return max(max_score, 0.3)
    
    def _calculate_condition_score(
        self,
        book_item: BookListItem
    ) -> float:
        condition = book_item.condition
        
        if not condition:
            return 0.5
        
        condition_scores = {
            '全新': 1.0,
            '九成新': 0.9,
            '良好': 0.7,
            '一般': 0.5,
            '较差': 0.3
        }
        
        condition_value = condition.value if hasattr(condition, 'value') else str(condition)
        
        return condition_scores.get(condition_value, 0.5)
    
    def _calculate_exploration_score(
        self,
        book_item: BookListItem,
        user_profile: Dict[str, Any]
    ) -> float:
        book_category = self._infer_category(book_item.title or '')
        
        if book_category not in user_profile['category_preferences']:
            for user_cat in user_profile['category_preferences']:
                if book_category in self._get_related_categories(user_cat):
                    return 0.3
            
            return 0.5
        
        if user_profile['category_counts'].get(book_category, 0) > 5:
            return 0.3
        
        return 0.1
    
    def _exploration_selection(
        self,
        book_scores: List[Dict[str, Any]],
        min_count: int,
        max_count: int,
        user_profile: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        if not book_scores:
            return []
        
        select_count = random.randint(min_count, max_count)
        select_count = min(select_count, len(book_scores))
        
        exploration_count = int(select_count * self.exploration_weight)
        exploitation_count = select_count - exploration_count
        
        book_scores_sorted = sorted(
            book_scores,
            key=lambda x: x['total_score'],
            reverse=True
        )
        
        exploration_candidates = [
            bs for bs in book_scores_sorted
            if bs.get('is_exploration', False)
        ]
        
        exploitation_candidates = [
            bs for bs in book_scores_sorted
            if not bs.get('is_exploration', False)
        ]
        
        selected = []
        
        actual_exploration = min(exploration_count, len(exploration_candidates))
        if actual_exploration > 0:
            exploration_weights = [
                math.exp(bs['total_score'] * 2) for bs in exploration_candidates
            ]
            total_weight = sum(exploration_weights)
            
            if total_weight > 0:
                exploration_probs = [w / total_weight for w in exploration_weights]
                
                if HAS_NUMPY:
                    selected_indices = np.random.choice(
                        len(exploration_candidates),
                        size=actual_exploration,
                        replace=False,
                        p=exploration_probs
                    )
                    for idx in selected_indices:
                        selected.append(exploration_candidates[idx])
                else:
                    selected.extend(exploration_candidates[:actual_exploration])
        
        remaining = select_count - len(selected)
        if remaining > 0:
            available_exploitation = [
                bs for bs in exploitation_candidates
                if bs not in selected
            ]
            
            if len(available_exploitation) >= remaining:
                selected.extend(available_exploitation[:remaining])
            else:
                selected.extend(available_exploitation)
                remaining -= len(available_exploitation)
                
                available_any = [
                    bs for bs in book_scores_sorted
                    if bs not in selected
                ]
                selected.extend(available_any[:remaining])
        
        return selected
    
    def _infer_category(self, title: str) -> str:
        if not title:
            return '其他'
        
        title_lower = title.lower()
        
        category_keywords = {
            '计算机': ['计算机', '编程', '程序', '软件', '网络', '数据结构', '算法', 'python', 'java', 'c++', '操作系统', '数据库', '人工智能', '机器学习'],
            '数学': ['数学', '高数', '微积分', '线性代数', '概率', '统计', '离散数学', '数值分析'],
            '物理': ['物理', '力学', '电磁', '光学', '量子', '热学'],
            '化学': ['化学', '有机', '无机', '分析', '物理化学'],
            '生物': ['生物', '细胞', '遗传', '分子', '生态'],
            '经济': ['经济', '金融', '会计', '贸易', '市场', '计量', '货币'],
            '管理': ['管理', '企业', '人力', '运营', '项目', '营销', '战略'],
            '法律': ['法律', '法学', '民法', '刑法', '诉讼'],
            '外语': ['英语', '日语', '韩语', '法语', '德语', '俄语', '西班牙语'],
            '文学': ['文学', '小说', '诗歌', '散文', '文学史'],
            '历史': ['历史', '近代史', '古代史', '世界史', '中国史'],
            '政治': ['政治', '思想', '马原', '毛概', '思政', '哲学']
        }
        
        for category, keywords in category_keywords.items():
            for kw in keywords:
                if kw in title_lower:
                    return category
        
        return '其他'
    
    def _get_related_categories(self, category: str) -> List[str]:
        relations = {
            '计算机': ['数学', '物理'],
            '数学': ['计算机', '物理', '经济'],
            '物理': ['数学', '化学', '计算机'],
            '化学': ['物理', '生物'],
            '生物': ['化学'],
            '经济': ['数学', '管理'],
            '管理': ['经济'],
        }
        
        return relations.get(category, [])
    
    def _title_similarity(self, title1: str, title2: str) -> float:
        from difflib import SequenceMatcher
        
        if not title1 or not title2:
            return 0.0
        
        title1_clean = self._normalize_title(title1)
        title2_clean = self._normalize_title(title2)
        
        if not title1_clean or not title2_clean:
            return 0.0
        
        return SequenceMatcher(None, title1_clean, title2_clean).ratio()
    
    def _normalize_title(self, title: str) -> str:
        if not title:
            return ''
        
        import re
        text = title.lower()
        text = re.sub(r'[第版版次\d\s\-_:：（）()\[\]【】]+', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        
        return text.strip()
    
    def get_recommendation_metrics(
        self,
        db: Session,
        user: User
    ) -> Dict[str, Any]:
        profile = self._build_user_profile(db, user)
        
        return {
            'user_id': user.id,
            'major': user.major,
            'grade': user.grade,
            'has_sufficient_history': profile['has_sufficient_history'],
            'total_borrows': len(profile['borrow_history']),
            'total_courses': len(profile['course_history']),
            'category_preferences': dict(profile['category_preferences']),
            'category_counts': dict(profile['category_counts'])
        }


interest_exploration_service = InterestExplorationService()
