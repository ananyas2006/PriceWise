
import requests

API_URL = "https://dummyjson.com/products"


def fetch_products():

    try:
        response = requests.get(
            API_URL,
            params={"limit": 0},
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        products = data.get("products", [])

        print(f"Successfully fetched {len(products)} products.")

        return products

    except requests.exceptions.RequestException as error:

        print("API connection failed:", error)

        return []


def fetch_categories():

    try:
        response = requests.get(
            f"{API_URL}/category-list",
            timeout=20
        )

        response.raise_for_status()

        return response.json()

    except requests.exceptions.RequestException as error:

        print("Category API error:", error)

        return []
