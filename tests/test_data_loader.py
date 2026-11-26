
from src.data_loader import load_uniswap_dataset


def main():
    dataset = load_uniswap_dataset()

    print("\n===== DATA LOADER TEST =====")

    for name, data in dataset.items():

        print(f"\nDataset: {name}")

        if hasattr(data, "shape"):
            print("Rows:", data.shape[0])
            print("Columns:", data.shape[1])
            print("Column names:", list(data.columns))
        else:
            print("JSON keys:", list(data.keys()))

    print("\nDATA LOADED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
