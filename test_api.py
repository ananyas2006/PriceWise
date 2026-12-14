
from api_service import fetch_products, fetch_categories

print("\nConnecting to DummyJSON API...")

products = fetch_products()

if products:

    print("\nFirst 5 products:\n")

    for product in products[:5]:

        print("Name:", product["title"])
        print("Category:", product["category"])
        print("Price:", product["price"])
        print("Image:", product["thumbnail"])
        print("-" * 40)

    categories = fetch_categories()

    print("\nAvailable categories:")
    print(categories)

else:

    print("No products received. Check your internet connection.")
