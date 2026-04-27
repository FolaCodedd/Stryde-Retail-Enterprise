from search_pipeline import search_products

def run_test():
    print("Running Stryde Search Engine Test...\n")

    user_query = "I am looking for black chelsea boots (preferably suede) for size 47. between 50-90$."

    result = search_products(user_query)

    print("\n===== INTENT =====")
    print(result["intent"])

    print("\n===== TOP RESULTS =====")
    for i, p in enumerate(result["results"][:10], start=1):
        print(f"{i}. {p.title} | {p.price} {p.currency} | {p.seller}")
        print(f"   {p.link}\n")

if __name__ == "__main__":
    run_test()
