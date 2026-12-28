from typing import Dict, List, Optional

from pydantic import BaseModel

from .customers import CustomerFeature, CustomerInvoice, CustomerProduct
from .env import AppEnv


class Entity(BaseModel):
    id: Optional[str] = None
    name: Optional[str] = None
    customer_id: Optional[str] = None
    created_at: int
    env: AppEnv
    products: Optional[List[CustomerProduct]] = None
    features: Optional[Dict[str, CustomerFeature]] = None
    invoices: Optional[List[CustomerInvoice]] = None
