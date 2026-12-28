import pytest

from autumn.models.customer_meta import (
    CustomerFeature as MetaCustomerFeature,
    FeatureType as MetaFeatureType,
    ProductStatus as MetaProductStatus,
)
from autumn.models.customers import (
    Customer,
    CustomerFeature,
    CustomerInvoice,
    FeatureType,
    ProductItemInterval,
    ProductStatus,
)
from autumn.models.entities import Entity
from autumn.models.features import Entity as FeaturesEntity
from autumn.models.products import FreeTrialDuration, Product, ProductScenario
from autumn.models.response import TrackResponse
from autumn.customers import Customers
from autumn.error import AutumnValidationError, AutumnHTTPError
from autumn.utils import _build_model, _build_payload, _decompose_value, _check_response


def test_decompose_value_singular():
    feature = CustomerFeature(
        id="mock_id",
        name="John Doe",
        unlimited=False,
        interval=ProductItemInterval.HOUR,
    )
    decomposed_feature = {
        "id": "mock_id",
        "name": "John Doe",
        "unlimited": False,
        "interval": "hour",
        "balance": None,
        "usage": None,
        "included_usage": None,
        "next_reset_at": None,
        "breakdown": None,
        "type": None,
    }

    assert _decompose_value(feature) == decomposed_feature


def test_decompose_value_recursive():
    feature = CustomerFeature(
        id="mock_id",
        name="John Doe",
        unlimited=False,
        interval=ProductItemInterval.HOUR,
    )
    decomposed_feature = {
        "id": "mock_id",
        "name": "John Doe",
        "unlimited": False,
        "interval": "hour",
        "balance": None,
        "usage": None,
        "included_usage": None,
        "next_reset_at": None,
        "breakdown": None,
        "type": None,
    }

    features = [feature] * 50
    decomposed_features = [decomposed_feature] * 50

    assert _decompose_value(features) == decomposed_features


def test_build_payload():
    mock_scope = {
        "self": None,
        "id": "mock_customer_id",
        "email": "johndoe@example.com",
        "name": "John Doe",
        **locals(),
    }
    expected_payload = {
        "id": "mock_customer_id",
        "email": "johndoe@example.com",
        "name": "John Doe",
    }

    assert _build_payload(mock_scope, Customers.create) == expected_payload


def test_model_build_exc():
    bad_data = {
        "id": "mock_id",
        "name": "John Doe",
        "unlimited": False,
        "interval": "chocolate",
        "balance": "",
        "usage": None,
        "included_usage": None,
        "next_reset_at": None,
        "breakdown": None,
    }

    with pytest.raises(AutumnValidationError):
        _build_model(CustomerFeature, bad_data)


def test_check_response():
    data = {"mock": "data"}

    for code in range(200, 299 + 1):
        _check_response(code, data)

    with pytest.raises(AutumnHTTPError):
        _check_response(300, data)

    with pytest.raises(AutumnHTTPError):
        _check_response(301, data)


def test_customer_product_past_due_status():
    customer_data = {
        "id": "cus_1",
        "created_at": 1,
        "name": "Alice",
        "email": "alice@example.com",
        "fingerprint": None,
        "stripe_id": "cus_stripe_1",
        "env": "live",
        "metadata": {},
        "products": [
            {
                "id": "pro",
                "name": "Pro",
                "group": None,
                "status": "past_due",
                "started_at": 1,
                "canceled_at": None,
            }
        ],
        "features": {},
    }

    customer = _build_model(Customer, customer_data)
    assert customer.products[0].status == ProductStatus.PAST_DUE
    assert MetaProductStatus("past_due") == MetaProductStatus.PAST_DUE


def test_customer_invoice_nullable_hosted_url():
    base_invoice = {
        "product_ids": ["pro"],
        "stripe_id": "in_1",
        "status": "draft",
        "total": 10.0,
        "currency": "usd",
        "created_at": 1,
    }

    inv_none = _build_model(
        CustomerInvoice, {**base_invoice, "hosted_invoice_url": None}
    )
    assert inv_none.hosted_invoice_url is None

    inv_omitted = _build_model(CustomerInvoice, base_invoice)
    assert inv_omitted.hosted_invoice_url is None

    inv_url = _build_model(
        CustomerInvoice,
        {**base_invoice, "hosted_invoice_url": "https://invoice.stripe.com/i/1"},
    )
    assert inv_url.hosted_invoice_url == "https://invoice.stripe.com/i/1"


def test_product_scenario_past_due_and_expired():
    assert ProductScenario("past_due") == ProductScenario.PAST_DUE
    assert ProductScenario("expired") == ProductScenario.EXPIRED
    assert ProductScenario("active") == ProductScenario.ACTIVE


def test_customer_feature_credit_system_type():
    customer_data = {
        "id": "cus_1",
        "created_at": 1,
        "env": "live",
        "metadata": {},
        "products": [],
        "features": {
            "credits": {
                "id": "credits",
                "name": "Credits",
                "type": "credit_system",
                "balance": 100.0,
            }
        },
    }

    customer = _build_model(Customer, customer_data)
    assert customer.features["credits"].type == FeatureType.CREDIT_SYSTEM
    assert MetaFeatureType("credit_system") == MetaFeatureType.CREDIT_SYSTEM


def test_customer_feature_nullable_name():
    customer_data = {
        "id": "cus_1",
        "created_at": 1,
        "env": "live",
        "metadata": {},
        "products": [],
        "features": {
            "feat_null": {"id": "feat_null", "name": None},
            "feat_omitted": {"id": "feat_omitted"},
        },
    }

    customer = _build_model(Customer, customer_data)
    assert customer.features["feat_null"].name is None
    assert customer.features["feat_omitted"].name is None

    meta_feature = _build_model(MetaCustomerFeature, {"id": "feat_null", "name": None})
    assert meta_feature.name is None


def test_product_free_trial_durations():
    base_product = {
        "created_at": 1.0,
        "id": "pro",
        "env": "live",
        "is_add_on": False,
        "is_default": False,
        "version": 1.0,
        "items": [],
    }

    for duration_str, expected in (
        ("day", FreeTrialDuration.DAY),
        ("month", FreeTrialDuration.MONTH),
        ("year", FreeTrialDuration.YEAR),
    ):
        product = _build_model(
            Product,
            {
                **base_product,
                "free_trial": {
                    "duration": duration_str,
                    "length": 1.0,
                    "unique_fingerprint": False,
                },
            },
        )
        assert product.free_trial is not None
        assert product.free_trial.duration == expected


def test_entity_nullable_fields():
    base_entity = {
        "id": None,
        "name": None,
        "customer_id": None,
        "created_at": 1,
        "env": "live",
        "products": [],
        "features": {},
    }

    entity = _build_model(Entity, base_entity)
    assert entity.id is None
    assert entity.name is None
    assert entity.customer_id is None

    features_entity = _build_model(FeaturesEntity, base_entity)
    assert features_entity.id is None
    assert features_entity.name is None
    assert features_entity.customer_id is None


def test_entity_optional_products_and_features():
    minimal_entity = {
        "id": "ent_1",
        "name": "Seat 1",
        "created_at": 1,
        "env": "live",
    }

    entity = _build_model(Entity, minimal_entity)
    assert entity.products is None
    assert entity.features is None

    features_entity = _build_model(FeaturesEntity, minimal_entity)
    assert features_entity.products is None
    assert features_entity.features is None


def test_track_response_optional_id_and_code():
    minimal_track = {
        "customer_id": "cus_1",
        "feature_id": "messages",
    }

    resp = _build_model(TrackResponse, minimal_track)
    assert resp.id is None
    assert resp.code is None
    assert resp.customer_id == "cus_1"
    assert resp.feature_id == "messages"

    full_resp = _build_model(
        TrackResponse,
        {**minimal_track, "id": "evt_1", "code": "event_received"},
    )
    assert full_resp.id == "evt_1"
    assert full_resp.code == "event_received"
