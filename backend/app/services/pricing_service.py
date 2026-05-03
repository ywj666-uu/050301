from typing import Optional
from app.db.models import BookCondition
import logging

logger = logging.getLogger(__name__)


class PricingService:
    
    CONDITION_DISCOUNT = {
        BookCondition.NEW: 0.85,
        BookCondition.LIKE_NEW: 0.70,
        BookCondition.GOOD: 0.55,
        BookCondition.FAIR: 0.40,
        BookCondition.POOR: 0.25,
    }
    
    CONDITION_LABELS = {
        BookCondition.NEW: "全新未拆封，无任何使用痕迹",
        BookCondition.LIKE_NEW: "几乎全新，仅拆封或少量翻阅痕迹",
        BookCondition.GOOD: "良好，有正常使用痕迹，无明显破损",
        BookCondition.FAIR: "一般，有明显使用痕迹，可能有少量笔记",
        BookCondition.POOR: "较差，有明显破损或大量笔记",
    }
    
    EDITION_DEPRECIATION_RATE = 0.10
    POPULARITY_BONUS = {
        'high': 0.15,
        'medium': 0.05,
        'low': -0.05,
    }
    
    def calculate_price(
        self,
        original_price: float,
        condition: BookCondition,
        edition_age: int = 0,
        popularity: str = 'medium',
        has_highlights: bool = False,
        has_water_damage: bool = False,
    ) -> Optional[float]:
        if original_price <= 0:
            logger.warning(f"原价无效: {original_price}")
            return None
        
        base_discount = self.CONDITION_DISCOUNT.get(condition, 0.5)
        
        final_discount = base_discount
        
        if edition_age > 0:
            edition_discount = 1.0 - (edition_age * self.EDITION_DEPRECIATION_RATE)
            edition_discount = max(0.5, edition_discount)
            final_discount *= edition_discount
        
        popularity_adjustment = self.POPULARITY_BONUS.get(popularity, 0)
        final_discount *= (1.0 + popularity_adjustment)
        
        if has_highlights:
            final_discount *= 0.90
        
        if has_water_damage:
            final_discount *= 0.80
        
        final_discount = max(0.10, min(0.95, final_discount))
        
        calculated_price = original_price * final_discount
        
        calculated_price = round(calculated_price, 2)
        
        min_price = 5.0
        if calculated_price < min_price:
            calculated_price = min_price
        
        logger.info(
            f"定价计算: 原价={original_price}, "
            f"成色={condition.value}, "
            f"折扣={final_discount:.2%}, "
            f"定价={calculated_price}"
        )
        
        return calculated_price
    
    def get_price_range(
        self,
        original_price: float,
        condition: BookCondition,
    ) -> tuple[float, float]:
        base_price = self.calculate_price(original_price, condition)
        if base_price is None:
            return (0.0, 0.0)
        
        min_price = base_price * 0.80
        max_price = base_price * 1.20
        
        return (round(min_price, 2), round(max_price, 2))
    
    def estimate_condition_from_description(self, description: str) -> BookCondition:
        description_lower = description.lower()
        
        keywords_new = ['全新', '未拆封', '未使用', 'new', 'brand new', 'never used']
        keywords_like_new = ['几乎全新', '仅拆封', '未翻阅', 'like new', 'barely used']
        keywords_good = ['良好', '正常使用', 'good condition', 'well used']
        keywords_fair = ['一般', '有笔记', '有磨损', 'fair', 'used']
        keywords_poor = ['较差', '破损', '严重磨损', 'poor', 'damaged']
        
        for kw in keywords_new:
            if kw in description_lower:
                return BookCondition.NEW
        
        for kw in keywords_like_new:
            if kw in description_lower:
                return BookCondition.LIKE_NEW
        
        for kw in keywords_poor:
            if kw in description_lower:
                return BookCondition.POOR
        
        for kw in keywords_fair:
            if kw in description_lower:
                return BookCondition.FAIR
        
        for kw in keywords_good:
            if kw in description_lower:
                return BookCondition.GOOD
        
        return BookCondition.GOOD
    
    def get_condition_description(self, condition: BookCondition) -> str:
        return self.CONDITION_LABELS.get(condition, "成色未知")
    
    def validate_price(
        self,
        proposed_price: float,
        original_price: float,
        condition: BookCondition,
    ) -> tuple[bool, str]:
        if proposed_price <= 0:
            return False, "定价必须大于0"
        
        min_price, max_price = self.get_price_range(original_price, condition)
        
        if proposed_price < min_price:
            return False, f"定价偏低，建议价格范围: ¥{min_price} - ¥{max_price}"
        
        if proposed_price > max_price:
            return False, f"定价偏高，建议价格范围: ¥{min_price} - ¥{max_price}"
        
        return True, "价格合理"


pricing_service = PricingService()
