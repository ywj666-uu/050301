from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
from app.db.session import Base
from datetime import datetime
import enum


class BookCondition(str, enum.Enum):
    NEW = "全新"
    LIKE_NEW = "几乎全新"
    GOOD = "良好"
    FAIR = "一般"
    POOR = "较差"


class OrderStatus(str, enum.Enum):
    PENDING = "待确认"
    CONFIRMED = "待取书"
    IN_LOCKER = "已入柜"
    PICKED_UP = "已取书"
    COMPLETED = "已完成"
    CANCELLED = "已取消"


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    openid = Column(String(100), unique=True, index=True, nullable=False)
    student_id = Column(String(20), unique=True, index=True, nullable=True)
    name = Column(String(50), nullable=False)
    phone = Column(String(20), nullable=True)
    major = Column(String(100), nullable=True)
    grade = Column(Integer, nullable=True)
    avatar = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    
    books = relationship("Book", back_populates="owner")
    orders_as_buyer = relationship("Order", foreign_keys="Order.buyer_id", back_populates="buyer")
    orders_as_seller = relationship("Order", foreign_keys="Order.seller_id", back_populates="seller")
    user_courses = relationship("UserCourse", back_populates="user")
    borrow_histories = relationship("BorrowHistory", back_populates="user")


class Book(Base):
    __tablename__ = "books"
    
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(200), nullable=False)
    isbn = Column(String(20), nullable=True, index=True)
    edition = Column(String(50), nullable=True)
    author = Column(String(100), nullable=True)
    publisher = Column(String(100), nullable=True)
    publish_date = Column(String(20), nullable=True)
    original_price = Column(Float, nullable=True)
    current_price = Column(Float, nullable=True)
    condition = Column(Enum(BookCondition), default=BookCondition.GOOD)
    description = Column(Text, nullable=True)
    images = Column(Text, nullable=True)
    cover_image = Column(String(500), nullable=True)
    is_available = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    owner = relationship("User", back_populates="books")
    orders = relationship("Order", back_populates="book")


class Course(Base):
    __tablename__ = "courses"
    
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(200), nullable=False)
    major = Column(String(100), nullable=True)
    grade = Column(Integer, nullable=True)
    semester = Column(String(20), nullable=True)
    textbook_title = Column(String(200), nullable=True)
    textbook_isbn = Column(String(20), nullable=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user_courses = relationship("UserCourse", back_populates="course")


class UserCourse(Base):
    __tablename__ = "user_courses"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    academic_year = Column(String(20), nullable=True)
    semester = Column(String(20), nullable=True)
    has_textbook = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="user_courses")
    course = relationship("Course", back_populates="user_courses")


class Order(Base):
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True, index=True)
    order_no = Column(String(50), unique=True, index=True, nullable=False)
    buyer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    seller_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=False)
    price = Column(Float, nullable=False)
    status = Column(Enum(OrderStatus), default=OrderStatus.PENDING)
    locker_id = Column(Integer, ForeignKey("lockers.id"), nullable=True)
    pickup_code = Column(String(10), nullable=True)
    seller_dropoff_code = Column(String(10), nullable=True)
    seller_dropped_at = Column(DateTime, nullable=True)
    buyer_picked_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    buyer = relationship("User", foreign_keys=[buyer_id], back_populates="orders_as_buyer")
    seller = relationship("User", foreign_keys=[seller_id], back_populates="orders_as_seller")
    book = relationship("Book", back_populates="orders")
    locker = relationship("Locker", back_populates="orders")


class Locker(Base):
    __tablename__ = "lockers"
    
    id = Column(Integer, primary_key=True, index=True)
    locker_no = Column(String(50), unique=True, index=True, nullable=False)
    location = Column(String(200), nullable=False)
    building = Column(String(100), nullable=True)
    total_boxes = Column(Integer, default=50)
    available_boxes = Column(Integer, default=50)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    orders = relationship("Order", back_populates="locker")


class BorrowHistory(Base):
    __tablename__ = "borrow_histories"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=True)
    book_title = Column(String(200), nullable=False)
    book_author = Column(String(100), nullable=True)
    category = Column(String(100), nullable=True)
    action_type = Column(String(20), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="borrow_histories")


class ISBNCourseMapping(Base):
    __tablename__ = "isbn_course_mappings"
    
    id = Column(Integer, primary_key=True, index=True)
    isbn = Column(String(20), nullable=False, index=True)
    book_title = Column(String(200), nullable=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False, index=True)
    mapping_confidence = Column(Float, default=1.0)
    is_manual = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    course = relationship("Course")


class BookListStatus(str, enum.Enum):
    DRAFT = "草稿"
    PUBLISHED = "已发布"
    ACTIVE = "进行中"
    COMPLETED = "已完成"
    CANCELLED = "已取消"


class BookList(Base):
    __tablename__ = "book_lists"
    
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    major = Column(String(100), nullable=True, index=True)
    target_grades = Column(String(100), nullable=True)
    is_blind_box = Column(Boolean, default=False)
    blind_box_price = Column(Float, nullable=True)
    min_books_count = Column(Integer, default=3)
    max_books_count = Column(Integer, default=10)
    status = Column(Enum(BookListStatus), default=BookListStatus.DRAFT)
    published_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    is_graduate_season = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    owner = relationship("User")
    items = relationship("BookListItem", back_populates="book_list", cascade="all, delete-orphan")


class BookListItem(Base):
    __tablename__ = "book_list_items"
    
    id = Column(Integer, primary_key=True, index=True)
    book_list_id = Column(Integer, ForeignKey("book_lists.id"), nullable=False, index=True)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=True, index=True)
    title = Column(String(200), nullable=False)
    isbn = Column(String(20), nullable=True)
    author = Column(String(100), nullable=True)
    publisher = Column(String(100), nullable=True)
    edition = Column(String(50), nullable=True)
    original_price = Column(Float, nullable=True)
    current_price = Column(Float, nullable=True)
    condition = Column(Enum(BookCondition), default=BookCondition.GOOD)
    sort_order = Column(Integer, default=0)
    is_reserved = Column(Boolean, default=False)
    reserved_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reserved_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    book_list = relationship("BookList", back_populates="items")
    book = relationship("Book")


class DriftLockerType(str, enum.Enum):
    LIBRARY = "图书馆"
    CANTEEN = "食堂"
    DORMITORY = "宿舍楼"
    TEACHING_BUILDING = "教学楼"


class DriftLocker(Base):
    __tablename__ = "drift_lockers"
    
    id = Column(Integer, primary_key=True, index=True)
    locker_no = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False)
    locker_type = Column(Enum(DriftLockerType), nullable=False)
    building = Column(String(100), nullable=True, index=True)
    floor = Column(Integer, nullable=True)
    location_detail = Column(String(200), nullable=True)
    total_boxes = Column(Integer, default=50)
    available_boxes = Column(Integer, default=50)
    business_hours = Column(String(200), nullable=True)
    contact_phone = Column(String(20), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DeliveryCluster(Base):
    __tablename__ = "delivery_clusters"
    
    id = Column(Integer, primary_key=True, index=True)
    cluster_name = Column(String(100), nullable=False)
    cluster_type = Column(Enum(DriftLockerType), nullable=False)
    building = Column(String(100), nullable=True, index=True)
    preferred_locker_id = Column(Integer, ForeignKey("drift_lockers.id"), nullable=True)
    radius_meters = Column(Integer, default=500)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class UserDeliveryPreference(Base):
    __tablename__ = "user_delivery_preferences"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True, index=True)
    cluster_id = Column(Integer, ForeignKey("delivery_clusters.id"), nullable=True)
    preferred_locker_id = Column(Integer, ForeignKey("drift_lockers.id"), nullable=True)
    preferred_building = Column(String(100), nullable=True)
    preferred_floor = Column(Integer, nullable=True)
    contact_phone = Column(String(20), nullable=True)
    is_available_for_delivery = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class PushNotificationType(str, enum.Enum):
    BOOK_LIST_PUBLISHED = "书单发布"
    BLIND_BOX_AVAILABLE = "盲盒可用"
    MATCH_FOUND = "匹配成功"
    PRICE_DROP = "降价提醒"
    DELIVERY_REMINDER = "配送提醒"


class PushNotification(Base):
    __tablename__ = "push_notifications"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    notification_type = Column(Enum(PushNotificationType), nullable=False)
    title = Column(String(100), nullable=False)
    content = Column(String(500), nullable=False)
    related_type = Column(String(50), nullable=True)
    related_id = Column(Integer, nullable=True)
    is_read = Column(Boolean, default=False)
    read_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User")


class BlindBoxOrder(Base):
    __tablename__ = "blind_box_orders"
    
    id = Column(Integer, primary_key=True, index=True)
    order_no = Column(String(50), unique=True, index=True, nullable=False)
    buyer_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    book_list_id = Column(Integer, ForeignKey("book_lists.id"), nullable=False, index=True)
    total_price = Column(Float, nullable=False)
    actual_books_count = Column(Integer, nullable=True)
    status = Column(Enum(OrderStatus), default=OrderStatus.PENDING)
    locker_id = Column(Integer, ForeignKey("drift_lockers.id"), nullable=True)
    pickup_code = Column(String(10), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    buyer = relationship("User")
    book_list = relationship("BookList")


class BlindBoxOrderItem(Base):
    __tablename__ = "blind_box_order_items"
    
    id = Column(Integer, primary_key=True, index=True)
    blind_box_order_id = Column(Integer, ForeignKey("blind_box_orders.id"), nullable=False, index=True)
    book_list_item_id = Column(Integer, ForeignKey("book_list_items.id"), nullable=False)
    title = Column(String(200), nullable=False)
    isbn = Column(String(20), nullable=True)
    author = Column(String(100), nullable=True)
    condition = Column(Enum(BookCondition), default=BookCondition.GOOD)
    is_revealed = Column(Boolean, default=False)
    revealed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    blind_box_order = relationship("BlindBoxOrder")
    book_list_item = relationship("BookListItem")
