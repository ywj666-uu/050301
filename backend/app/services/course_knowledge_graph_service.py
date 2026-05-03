from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, func
from app.db.models import (
    User, Book, Course, ISBNCourseMapping, 
    UserCourse, BookCondition
)
import logging
from difflib import SequenceMatcher
from collections import defaultdict
import math

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False

logger = logging.getLogger(__name__)


class CourseKnowledgeGraphService:
    
    def __init__(self):
        self.isbn_match_weight = 1.0
        self.title_match_weight = 0.7
        self.publisher_match_weight = 0.3
        self.author_match_weight = 0.4
        self.grade_similarity_weight = 0.8
        self.major_match_weight = 0.6
        self.min_match_score = 0.4
        
        self.course_relations = {}
        self.prerequisite_chains = defaultdict(list)
        
        self._build_course_knowledge_graph()
    
    def _build_course_knowledge_graph(self):
        self.prerequisite_pairs = {
            '高等数学': ['线性代数', '概率论与数理统计'],
            '线性代数': ['数据结构', '数值计算方法'],
            '程序设计基础': ['数据结构', '面向对象程序设计'],
            '数据结构': ['算法设计与分析', '操作系统', '编译原理'],
            '算法设计与分析': ['机器学习', '人工智能'],
            '计算机网络': ['网络安全', '分布式系统'],
            '操作系统': ['计算机组成原理', '嵌入式系统'],
            '概率论与数理统计': ['机器学习', '数据分析', '计量经济学']
        }
        
        self.course_categories = {
            '数学基础': ['高等数学', '线性代数', '概率论与数理统计', '离散数学', '数值计算方法'],
            '计算机核心': ['程序设计基础', '数据结构', '算法设计与分析', '操作系统', '计算机网络', '编译原理'],
            '软件技术': ['面向对象程序设计', '软件工程', '数据库原理', '软件测试'],
            '硬件与系统': ['计算机组成原理', '微机原理', '嵌入式系统', '计算机体系结构'],
            '人工智能': ['机器学习', '人工智能', '深度学习', '模式识别', '自然语言处理'],
            '经济管理': ['经济学原理', '管理学原理', '会计学', '市场营销', '运筹学'],
            '法律社科': ['思想道德修养', '形势与政策', '中国近现代史', '马克思主义基本原理']
        }
        
        self.grade_levels = {
            '大学英语': [1, 2, 3, 4],
            '高等数学': [1, 2],
            '程序设计基础': [1, 2],
        }
    
    def map_book_to_course_with_graph(
        self,
        db: Session,
        book: Book,
        include_prerequisites: bool = True,
        include_related: bool = True
    ) -> Dict[str, Any]:
        direct_mappings = self.map_isbn_to_course(
            db=db,
            isbn=book.isbn or '',
            book_title=book.title,
            author=book.author,
            publisher=book.publisher
        )
        
        if not direct_mappings:
            direct_mappings = self._infer_course_from_content(db, book)
        
        direct_course_ids = [m['course'].id for m in direct_mappings if m.get('course')]
        
        related_courses = []
        
        if include_prerequisites and direct_course_ids:
            prerequisites = self._find_prerequisite_courses(db, direct_course_ids)
            for course_id, course_info in prerequisites.items():
                if course_id not in direct_course_ids:
                    related_courses.append({
                        'course': course_info['course'],
                        'match_score': 0.6,
                        'match_reasons': [f"先修课程: {course_info['direct_course_name']}"],
                        'relation_type': 'prerequisite',
                        'is_direct_match': False
                    })
        
        if include_related and direct_course_ids:
            related = self._find_related_courses(db, direct_course_ids, book)
            for course_id, course_info in related.items():
                if course_id not in direct_course_ids and not any(
                    rc.get('course', {}).id == course_id for rc in related_courses
                ):
                    related_courses.append({
                        'course': course_info['course'],
                        'match_score': course_info['similarity'],
                        'match_reasons': course_info['reasons'],
                        'relation_type': 'related',
                        'is_direct_match': False
                    })
        
        direct_mappings = [
            {**m, 'relation_type': 'direct'} for m in direct_mappings
        ]
        
        all_matches = direct_mappings + related_courses
        all_matches.sort(key=lambda x: x['match_score'], reverse=True)
        
        return {
            'direct_matches': direct_mappings,
            'related_matches': related_courses,
            'all_matches': all_matches,
            'has_direct_match': len(direct_mappings) > 0,
            'direct_course_ids': direct_course_ids
        }
    
    def find_potential_buyers_by_course(
        self,
        db: Session,
        course_id: int,
        exclude_seller_id: Optional[int] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        course = db.query(Course).filter(Course.id == course_id).first()
        
        if not course:
            return []
        
        user_courses = db.query(UserCourse).filter(
            UserCourse.course_id == course_id,
            UserCourse.has_textbook == False
        )
        
        if exclude_seller_id:
            user_courses = user_courses.filter(UserCourse.user_id != exclude_seller_id)
        
        user_courses = user_courses.order_by(UserCourse.updated_at.desc()).limit(limit).all()
        
        buyers = []
        for uc in user_courses:
            user = db.query(User).filter(User.id == uc.user_id).first()
            if user:
                buyers.append({
                    'user_id': user.id,
                    'user_name': user.name,
                    'major': user.major,
                    'grade': user.grade,
                    'phone': user.phone,
                    'course_name': course.name,
                    'course_code': course.code,
                    'has_textbook': uc.has_textbook,
                    'textbook_title': course.textbook_title,
                    'match_score': self._calculate_buyer_match_score(user, course)
                })
        
        buyers.sort(key=lambda x: x['match_score'], reverse=True)
        
        return buyers
    
    def find_books_for_user_courses(
        self,
        db: Session,
        user: User,
        include_prerequisites: bool = False
    ) -> List[Dict[str, Any]]:
        user_courses = db.query(UserCourse).filter(
            UserCourse.user_id == user.id
        ).all()
        
        if not user_courses:
            return self._recommend_by_major_grade(db, user)
        
        course_book_mappings = []
        
        for uc in user_courses:
            course = db.query(Course).filter(Course.id == uc.course_id).first()
            
            if not course:
                continue
            
            books_for_course = self.find_books_for_course(
                db=db,
                course_id=course.id,
                user=user,
                limit=10
            )
            
            book_infos = []
            for book_match in books_for_course:
                book = book_match['book']
                owner = db.query(User).filter(User.id == book.owner_id).first()
                
                book_infos.append({
                    'book_id': book.id,
                    'title': book.title,
                    'author': book.author,
                    'isbn': book.isbn,
                    'cover_image': book.cover_image,
                    'original_price': book.original_price,
                    'current_price': book.current_price,
                    'condition': book.condition.value if book.condition else None,
                    'owner_name': owner.name if owner else None,
                    'owner_grade': owner.grade if owner else None,
                    'match_score': book_match['match_score'],
                    'match_reasons': book_match['match_reasons'],
                    'match_type': book_match['match_type']
                })
            
            course_book_mappings.append({
                'user_course_id': uc.id,
                'course_id': course.id,
                'course_name': course.name,
                'course_code': course.code,
                'major': course.major,
                'grade': course.grade,
                'textbook_title': course.textbook_title,
                'textbook_isbn': course.textbook_isbn,
                'has_textbook': uc.has_textbook,
                'available_books': book_infos,
                'books_count': len(book_infos)
            })
        
        course_book_mappings.sort(
            key=lambda x: (
                x['has_textbook'],
                -x['books_count'],
                x['course_name']
            )
        )
        
        if include_prerequisites:
            prereq_recommendations = self._recommend_prerequisites(
                db=db,
                user=user,
                user_courses=user_courses
            )
            course_book_mappings.extend(prereq_recommendations)
        
        return course_book_mappings
    
    def _recommend_by_major_grade(
        self,
        db: Session,
        user: User
    ) -> List[Dict[str, Any]]:
        query = db.query(Course)
        
        if user.major:
            query = query.filter(
                or_(Course.major == user.major, Course.major == None)
            )
        
        if user.grade:
            query = query.filter(
                or_(Course.grade == user.grade, Course.grade == None)
            )
        
        courses = query.all()
        
        recommendations = []
        for course in courses[:10]:
            books_for_course = self.find_books_for_course(
                db=db,
                course_id=course.id,
                user=user,
                limit=5
            )
            
            book_infos = []
            for book_match in books_for_course:
                book = book_match['book']
                owner = db.query(User).filter(User.id == book.owner_id).first()
                
                book_infos.append({
                    'book_id': book.id,
                    'title': book.title,
                    'current_price': book.current_price,
                    'condition': book.condition.value if book.condition else None,
                    'owner_name': owner.name if owner else None,
                    'match_score': book_match['match_score']
                })
            
            recommendations.append({
                'course_id': course.id,
                'course_name': course.name,
                'course_code': course.code,
                'major': course.major,
                'grade': course.grade,
                'textbook_title': course.textbook_title,
                'available_books': book_infos,
                'books_count': len(book_infos),
                'is_recommended': True,
                'recommendation_reason': f"根据您的{user.major or ''}专业{user.grade or ''}年级推荐"
            })
        
        return recommendations
    
    def _calculate_buyer_match_score(
        self,
        user: User,
        course: Course
    ) -> float:
        score = 0.0
        
        if user.major and course.major:
            if user.major == course.major:
                score += self.major_match_weight
            elif self._is_related_major(user.major, course.major):
                score += self.major_match_weight * 0.5
        
        if user.grade and course.grade:
            grade_diff = abs(user.grade - course.grade)
            if grade_diff == 0:
                score += self.grade_similarity_weight
            elif grade_diff <= 1:
                score += self.grade_similarity_weight * 0.7
            elif grade_diff <= 2:
                score += self.grade_similarity_weight * 0.4
        
        return min(score, 1.0)
    
    def _is_related_major(self, major1: str, major2: str) -> bool:
        related_groups = [
            ['计算机科学与技术', '软件工程', '网络工程', '信息安全', '人工智能'],
            ['电子信息工程', '通信工程', '电子科学与技术'],
            ['机械工程', '机械设计制造及其自动化', '车辆工程'],
            ['电气工程', '自动化', '测控技术与仪器'],
            ['土木工程', '建筑环境与能源应用', '给排水科学与工程'],
            ['会计学', '财务管理', '审计学'],
            ['金融学', '金融工程', '投资学'],
            ['汉语言文学', '新闻学', '传播学'],
            ['法学', '知识产权', '政治学与行政学']
        ]
        
        for group in related_groups:
            if major1 in group and major2 in group:
                return True
        
        return False
    
    def _find_prerequisite_courses(
        self,
        db: Session,
        direct_course_ids: List[int]
    ) -> Dict[int, Dict[str, Any]]:
        prerequisites = {}
        
        for course_id in direct_course_ids:
            course = db.query(Course).filter(Course.id == course_id).first()
            
            if not course:
                continue
            
            course_name = course.name or ''
            
            for prereq_course_name, follow_courses in self.prerequisite_pairs.items():
                if prereq_course_name in course_name:
                    for follow_course_name in follow_courses:
                        follow_course = db.query(Course).filter(
                            Course.name.contains(follow_course_name)
                        ).first()
                        
                        if follow_course and follow_course.id not in direct_course_ids:
                            prerequisites[follow_course.id] = {
                                'course': follow_course,
                                'direct_course_name': course_name,
                                'relation': 'is_prerequisite_for'
                            }
                
                if any(fc in course_name for fc in follow_courses):
                    prereq_course_obj = db.query(Course).filter(
                        Course.name.contains(prereq_course_name)
                    ).first()
                    
                    if prereq_course_obj and prereq_course_obj.id not in direct_course_ids:
                        prerequisites[prereq_course_obj.id] = {
                            'course': prereq_course_obj,
                            'direct_course_name': course_name,
                            'relation': 'requires_prerequisite'
                        }
        
        return prerequisites
    
    def _find_related_courses(
        self,
        db: Session,
        direct_course_ids: List[int],
        book: Book
    ) -> Dict[int, Dict[str, Any]]:
        related = {}
        
        for course_id in direct_course_ids:
            course = db.query(Course).filter(Course.id == course_id).first()
            
            if not course:
                continue
            
            category_found = None
            for category, courses in self.course_categories.items():
                if any(c in (course.name or '') for c in courses):
                    category_found = category
                    break
            
            if category_found:
                for related_course_name in self.course_categories[category_found]:
                    if related_course_name not in (course.name or ''):
                        related_courses = db.query(Course).filter(
                            Course.name.contains(related_course_name)
                        ).all()
                        
                        for rc in related_courses:
                            if rc.id not in direct_course_ids:
                                similarity = self._calculate_related_similarity(
                                    book, course, rc
                                )
                                
                                if similarity > 0.3:
                                    related[rc.id] = {
                                        'course': rc,
                                        'similarity': similarity,
                                        'reasons': [
                                            f"同属{category_found}领域",
                                            f"与课程《{course.name}》相关"
                                        ]
                                    }
        
        return related
    
    def _calculate_related_similarity(
        self,
        book: Book,
        direct_course: Course,
        related_course: Course
    ) -> float:
        similarity = 0.3
        
        if book.title and related_course.textbook_title:
            title_sim = SequenceMatcher(
                None,
                book.title.lower(),
                related_course.textbook_title.lower()
            ).ratio()
            similarity += title_sim * 0.3
        
        if direct_course.major and related_course.major:
            if direct_course.major == related_course.major:
                similarity += 0.2
        
        if direct_course.grade and related_course.grade:
            if abs(direct_course.grade - related_course.grade) <= 1:
                similarity += 0.1
        
        return min(similarity, 0.8)
    
    def _infer_course_from_content(
        self,
        db: Session,
        book: Book
    ) -> List[Dict[str, Any]]:
        matches = []
        
        all_courses = db.query(Course).filter(
            or_(
                Course.textbook_title.isnot(None),
                Course.name.isnot(None)
            )
        ).all()
        
        for course in all_courses:
            score = 0.0
            reasons = []
            max_score = 0.0
            
            if book.title and course.textbook_title:
                title_sim = SequenceMatcher(
                    None,
                    self._normalize_text(book.title),
                    self._normalize_text(course.textbook_title)
                ).ratio()
                
                if title_sim >= 0.5:
                    score += self.title_match_weight * title_sim
                    reasons.append(f'教材名相似度: {title_sim:.0%}')
                max_score += self.title_match_weight
            
            if book.title and course.name:
                course_name_sim = SequenceMatcher(
                    None,
                    self._normalize_text(book.title),
                    self._normalize_text(course.name)
                ).ratio()
                
                if course_name_sim >= 0.4:
                    score += 0.4 * course_name_sim
                    reasons.append(f'课程名相似度: {course_name_sim:.0%}')
                max_score += 0.4
            
            if book.author and course.textbook_title:
                if book.author in course.textbook_title:
                    score += self.author_match_weight
                    reasons.append('作者匹配')
                max_score += self.author_match_weight
            
            if book.publisher:
                if book.publisher in (course.textbook_title or ''):
                    score += self.publisher_match_weight
                    reasons.append('出版社匹配')
                max_score += self.publisher_match_weight
            
            if max_score > 0:
                normalized_score = score / max_score
                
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
    
    def _recommend_prerequisites(
        self,
        db: Session,
        user: User,
        user_courses: List[UserCourse]
    ) -> List[Dict[str, Any]]:
        prereq_recommendations = []
        
        user_course_ids = [uc.course_id for uc in user_courses]
        
        for uc in user_courses:
            course = db.query(Course).filter(Course.id == uc.course_id).first()
            
            if not course:
                continue
            
            course_name = course.name or ''
            
            for prereq_course_name, follow_courses in self.prerequisite_pairs.items():
                if any(fc in course_name for fc in follow_courses):
                    prereq_course = db.query(Course).filter(
                        Course.name.contains(prereq_course_name)
                    ).first()
                    
                    if prereq_course and prereq_course.id not in user_course_ids:
                        books_for_prereq = self.find_books_for_course(
                            db=db,
                            course_id=prereq_course.id,
                            user=user,
                            limit=5
                        )
                        
                        book_infos = []
                        for book_match in books_for_prereq:
                            book = book_match['book']
                            owner = db.query(User).filter(User.id == book.owner_id).first()
                            
                            book_infos.append({
                                'book_id': book.id,
                                'title': book.title,
                                'current_price': book.current_price,
                                'match_score': book_match['match_score']
                            })
                        
                        prereq_recommendations.append({
                            'course_id': prereq_course.id,
                            'course_name': prereq_course.name,
                            'textbook_title': prereq_course.textbook_title,
                            'available_books': book_infos,
                            'books_count': len(book_infos),
                            'is_prerequisite': True,
                            'recommendation_reason': f"是《{course.name}》的先修课程"
                        })
        
        return prereq_recommendations
    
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
                if title_similarity >= 0.5:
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
                
                if title_similarity >= 0.5:
                    matched_books.append({
                        'book': book,
                        'match_score': title_similarity * 0.8,
                        'match_reasons': [f'书名相似度: {title_similarity:.0%}'],
                        'match_type': 'title'
                    })
        
        matched_books.sort(key=lambda x: x['match_score'], reverse=True)
        
        return matched_books[:limit]
    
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


course_knowledge_graph_service = CourseKnowledgeGraphService()
