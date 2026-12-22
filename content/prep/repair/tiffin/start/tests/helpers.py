from tiffin.api import Api
from tiffin.store import Store


def new_api() -> Api:
    store = Store()
    store.add_meal("paneer", "Paneer thali", 180, 20)
    store.add_meal("dal", "Dal khichdi", 90, 50)
    store.add_meal("sweet", "Gulab jamun", 35, 3)
    return Api(store)


def order(api: Api, customer: str, meal: str = "dal", quantity: int = 1) -> dict:
    """Put one meal in the cart and place the order."""
    api.request("PUT", f"/cart/{meal}", customer, {"quantity": quantity})
    status, body = api.request("POST", "/orders", customer)
    assert status == 200, body
    return body
