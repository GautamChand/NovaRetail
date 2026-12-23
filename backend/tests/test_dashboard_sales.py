from datetime import date

from app.models.order import SalesOrder, SalesOrderItem
from app.models.product import Category, Product
from tests.conftest import get_auth_headers


def test_private_sales(client, db_session):
    url = "/api/v1/dashboard/sales"
    assert client.get(url).status_code in (401, 403)
    headers = get_auth_headers(client, "analyst@novaretail.com", "AnalystPassword123!")
    assert client.get(url, headers=headers).json()["data"] == []
    product = Product(category=Category(name="Audio"), name="Speaker", sku="A1",
                      unit_price=12, cost_price=5)
    db_session.add(product)
    for status in ["completed", "pending", "delivered", "cancelled"]:
        order = SalesOrder(customer_id=1, warehouse_id=1, order_date=date(2026, 1, 1),
                           status=status, total_amount=24)
        db_session.add(order)
        db_session.flush()
        db_session.add(SalesOrderItem(sales_order_id=order.id, product_id=product.id,
                                      quantity=2, unit_price=12, line_total=24))
    db_session.commit()
    assert client.get(url, headers=headers).json()["data"] == [
        dict(date="2026-01-01", sku="A1", name="Speaker", units=4, revenue=48)
    ]
