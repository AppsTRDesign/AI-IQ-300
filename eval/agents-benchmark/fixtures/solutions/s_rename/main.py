from shop import order_total
from shop.pricing import order_total as total_of

ORDER = [("pen", 3, 1.5), ("book", 1, 12.0), ("bag", 2, 7.25)]

if __name__ == "__main__":
    print(f"Order total: {order_total(ORDER)}")
    print(f"With 10% off: {total_of(ORDER, 10)}")
