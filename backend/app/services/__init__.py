from app.services.ocr_service import ocr_service, OCRService
from app.services.pricing_service import pricing_service, PricingService
from app.services.matching_service import matching_service, MatchingService
from app.services.recommendation_service import recommendation_service, RecommendationService
from app.services.locker_service import locker_service, LockerService
from app.services.order_service import order_service, OrderService
from app.services.course_mapping_service import course_mapping_service, CourseMappingService
from app.services.book_list_service import book_list_service, BookListService
from app.services.delivery_service import delivery_service, DeliveryService
from app.services.notification_service import notification_service, NotificationService
from app.services.intelligent_ocr_service import intelligent_ocr_service, IntelligentOCRService
from app.services.course_knowledge_graph_service import course_knowledge_graph_service, CourseKnowledgeGraphService
from app.services.interest_exploration_service import interest_exploration_service, InterestExplorationService
from app.services.intelligent_delivery_service import intelligent_delivery_service, IntelligentDeliveryService

__all__ = [
    "ocr_service", "OCRService",
    "pricing_service", "PricingService",
    "matching_service", "MatchingService",
    "recommendation_service", "RecommendationService",
    "locker_service", "LockerService",
    "order_service", "OrderService",
    "course_mapping_service", "CourseMappingService",
    "book_list_service", "BookListService",
    "delivery_service", "DeliveryService",
    "notification_service", "NotificationService",
    "intelligent_ocr_service", "IntelligentOCRService",
    "course_knowledge_graph_service", "CourseKnowledgeGraphService",
    "interest_exploration_service", "InterestExplorationService",
    "intelligent_delivery_service", "IntelligentDeliveryService"
]
