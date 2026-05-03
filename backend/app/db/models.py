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
