
import pandas as pd


def check_required_columns(
    df: pd.DataFrame,
    required_columns: list,
    table_name: str
) -> list:
    """
    Kiểm tra các cột bắt buộc có tồn tại hay không.
    """

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    errors = []

    if missing_columns:
        errors.append(
            f"{table_name}: Missing columns {missing_columns}"
        )

    return errors


def check_missing_values(
    df: pd.DataFrame,
    table_name: str
) -> list:
    """
    Kiểm tra số lượng giá trị bị thiếu trong bảng.
    """

    errors = []

    missing_counts = df.isnull().sum()
    missing_columns = missing_counts[
        missing_counts > 0
    ]

    for column, count in missing_columns.items():
        errors.append(
            f"{table_name}: Column '{column}' "
            f"has {count} missing values"
        )

    return errors


def check_duplicate_values(
    df: pd.DataFrame,
    column: str,
    table_name: str
) -> list:
    """
    Kiểm tra giá trị trùng lặp trong một cột.
    """

    errors = []

    if column not in df.columns:
        return errors

    duplicate_count = df[column].duplicated().sum()

    if duplicate_count > 0:
        errors.append(
            f"{table_name}: Column '{column}' "
            f"has {duplicate_count} duplicate values"
        )

    return errors


def check_positive_values(
    df: pd.DataFrame,
    column: str,
    table_name: str
) -> list:
    """
    Kiểm tra các giá trị phải lớn hơn 0.
    """

    errors = []

    if column not in df.columns:
        return errors

    invalid_count = (
        pd.to_numeric(df[column], errors="coerce") <= 0
    ).sum()

    if invalid_count > 0:
        errors.append(
            f"{table_name}: Column '{column}' "
            f"has {invalid_count} non-positive values"
        )

    return errors
