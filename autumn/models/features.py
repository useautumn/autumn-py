from typing import Dict, List, Literal, Optional

from pydantic import BaseModel

from .customers import CustomerFeature, CustomerInvoice, CustomerProduct
from .products import Product

__all__ = ("Feature", "FeaturePreview", "Entity")


class Feature(BaseModel):
    feature_id: str
    quantity: int


class FeaturePreview(BaseModel):
    title: str
    message: str
    scenario: Literal["usage_limit", "feature_flag"]
    feature_id: str
    feature_name: str
    upgrade_product_id: str
    products: List[Product]


class Entity(BaseModel):
    id: Optional[str] = None
    name: Optional[str] = None
    customer_id: Optional[str] = None
    created_at: int
    env: str
    products: Optional[List[CustomerProduct]] = None
    features: Optional[Dict[str, CustomerFeature]] = None
    invoices: Optional[List[CustomerInvoice]] = None
