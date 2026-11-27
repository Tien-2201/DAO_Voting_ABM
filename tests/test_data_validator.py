
from src.data_loader import load_uniswap_dataset

from src.data_validator import (
    check_missing_values,
    check_duplicate_values,
    check_positive_values
)


def main():

    dataset = load_uniswap_dataset()

    votes = dataset["votes"]

    print("\n===== DATA VALIDATOR TEST =====")

    # 1. Kiểm tra giá trị thiếu
    missing_errors = check_missing_values(
        votes,
        "votes"
    )

    # 2. Kiểm tra Vote ID trùng lặp
    duplicate_errors = check_duplicate_values(
        votes,
        "vote_id",
        "votes"
    )

    # 3. Kiểm tra Voting Power
    positive_errors = check_positive_values(
        votes,
        "voting_power",
        "votes"
    )

    all_errors = (
        missing_errors
        + duplicate_errors
        + positive_errors
    )

    if all_errors:
        print("\nDetected issues:")

        for error in all_errors:
            print("-", error)

    else:
        print("\nNo validation issues detected!")

    print("\nTotal validation issues:", len(all_errors))


if __name__ == "__main__":
    main()
