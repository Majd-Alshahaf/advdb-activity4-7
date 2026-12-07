# Group 7 - Prairie Pantry Grocers
# ETL Process

from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "gl4_data"

FILES = [
    "stores",
    "products",
    "customers",
    "sales",
    "inventory"
]


def extract_data():
    datasets = {}

    print("\nSTEP 1 - EXTRACT")
    print("-" * 50)

    for name in FILES:
        df = pd.read_csv(DATA_DIR / f"{name}.csv")
        datasets[name] = df

        print(f"{name}: {len(df)} rows")

    return datasets


def clean_data(datasets):
    print("\nSTEP 2 - CLEAN DATA")
    print("-" * 50)

    # Remove extra spaces from text columns
    for df in datasets.values():
        for column in df.select_dtypes(
            include=["object", "string"]
        ).columns:
            df[column] = df[column].str.strip()

    # Standardize customer city names
    customers = datasets["customers"]

    customers["city"] = customers["city"].str.title()

    # Fill missing loyalty tiers
    customers["loyalty_tier"] = (
        customers["loyalty_tier"].replace("", pd.NA)
    )

    missing_tiers = customers["loyalty_tier"].isna().sum()

    customers["loyalty_tier"] = (
        customers["loyalty_tier"].fillna("Unknown")
    )

    print(f"Missing loyalty tiers filled: {missing_tiers}")

    # Remove exact duplicate sales records
    sales = datasets["sales"]
    original_count = len(sales)

    sales = sales.drop_duplicates().copy()
    datasets["sales"] = sales

    removed = original_count - len(sales)

    print(f"Duplicate sales rows removed: {removed}")

    # Standardize store codes
    for name in ["stores", "sales", "inventory"]:
        datasets[name]["store_code"] = (
            datasets[name]["store_code"].str.upper()
        )

    # Standardize product codes
    for name in ["products", "sales", "inventory"]:
        datasets[name]["product_code"] = (
            datasets[name]["product_code"].str.upper()
        )

    return datasets


def validate_cleaning(datasets):
    print("\nSTEP 3 - VALIDATE CLEANING")
    print("-" * 50)

    primary_keys = {
        "stores": ["store_code"],
        "products": ["product_code"],
        "customers": ["customer_id"],
        "sales": ["sale_line_id"],
        "inventory": [
            "snapshot_date",
            "store_code",
            "product_code"
        ]
    }

    for name, df in datasets.items():
        missing = df.isna().sum().sum()
        duplicates = df.duplicated().sum()
        duplicate_keys = df.duplicated(
            subset=primary_keys[name]
        ).sum()

        print(f"\n{name}:")
        print(f"  Rows: {len(df)}")
        print(f"  Missing values: {missing}")
        print(f"  Duplicate rows: {duplicates}")
        print(f"  Duplicate keys: {duplicate_keys}")

        if missing or duplicates or duplicate_keys:
            raise ValueError(
                f"Validation failed for {name}"
            )

    print("\nAll cleaning checks passed.")



def transform_data(datasets):
    print("\nSTEP 4 - TRANSFORM DATA")
    print("-" * 50)

    # Convert dates to PostgreSQL DATE format
    date_fields = {
        "customers": "joined_date",
        "sales": "sale_date",
        "inventory": "snapshot_date"
    }

    for name, column in date_fields.items():
        datasets[name][column] = pd.to_datetime(
            datasets[name][column],
            format="%Y-%m-%d",
            errors="raise"
        ).dt.date

        print(f"{name}.{column}: converted")

    # Calculate net sales
    sales = datasets["sales"]

    sales["net_sales"] = (
        sales["quantity"] * sales["unit_price"]
    ).round(2)

    print(f"Sales rows: {len(sales)}")
    print(f"Net sales: ${sales['net_sales'].sum():,.2f}")

    return datasets


def create_date_dimension(datasets):
    print("\nSTEP 5 - CREATE DATE DIMENSION")
    print("-" * 50)

    # Get dates from both fact datasets
    dates = pd.concat([
        datasets["sales"]["sale_date"],
        datasets["inventory"]["snapshot_date"]
    ])

    date_range = pd.date_range(
        start=dates.min(),
        end=dates.max(),
        freq="D"
    )

    dim_date = pd.DataFrame({
        "full_date": date_range.date,
        "year": date_range.year,
        "month": date_range.month,
        "week_start": (
            date_range
            - pd.to_timedelta(
                date_range.day_of_week,
                unit="D"
            )
        ).date
    })

    datasets["dates"] = dim_date

    print(f"Start date: {dates.min()}")
    print(f"End date: {dates.max()}")
    print(f"Date dimension rows: {len(dim_date)}")

    return datasets


def validate_transformation(datasets):
    print("\nSTEP 6 - VALIDATE TRANSFORMATION")
    print("-" * 50)

    sales = datasets["sales"]
    inventory = datasets["inventory"]
    products = datasets["products"]

    # Validate all seven foreign key relationships
    relationships = [
        ("sales", "sale_date", "dates", "full_date"),
        ("sales", "store_code", "stores", "store_code"),
        ("sales", "product_code", "products", "product_code"),
        ("sales", "customer_id", "customers", "customer_id"),
        ("inventory", "snapshot_date", "dates", "full_date"),
        ("inventory", "store_code", "stores", "store_code"),
        ("inventory", "product_code", "products", "product_code")
    ]

    for child, child_key, parent, parent_key in relationships:
        invalid = (
            ~datasets[child][child_key].isin(
                datasets[parent][parent_key]
            )
        ).sum()

        print(f"{child}.{child_key}: {invalid} invalid keys")

        if invalid:
            raise ValueError(
                f"Invalid foreign keys in {child}.{child_key}"
            )

    # Validate primary keys after date conversion
    if inventory.duplicated(
        subset=["snapshot_date", "store_code", "product_code"]
    ).any():
        raise ValueError("Duplicate inventory keys.")

    if datasets["dates"]["full_date"].duplicated().any():
        raise ValueError("Duplicate date keys.")

    # Validate SQL CHECK constraints
    checks = {
        "Zero sales quantity":
            (sales["quantity"] == 0).sum(),

        "Negative unit price":
            (sales["unit_price"] < 0).sum(),

        "Negative product cost":
            (products["unit_cost"] < 0).sum(),

        "Negative list price":
            (products["list_price"] < 0).sum(),

        "Negative inventory":
            (inventory["on_hand"] < 0).sum(),

        "Negative reorder point":
            (inventory["reorder_point"] < 0).sum(),

        "Negative restocked units":
            (inventory["units_restocked"] < 0).sum()
    }

    for name, invalid in checks.items():
        print(f"{name}: {invalid}")

        if invalid:
            raise ValueError(f"Validation failed: {name}")

    print("\nAll transformation checks passed.")



def load_data(datasets):
    import os
    from decimal import Decimal
    from dotenv import load_dotenv
    from sqlalchemy import create_engine, text, URL

    print("\nSTEP 7 - LOAD DATA")
    print("-" * 50)

    load_dotenv(ROOT / ".env")

    db_url = URL.create(
        drivername="postgresql+psycopg",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "retail_dw")
    )

    # Protect other databases
    if db_url.database != "retail_dw":
        raise RuntimeError("Only retail_dw is allowed.")

    if db_url.host not in [
        "localhost", "127.0.0.1", "::1"
    ]:
        raise RuntimeError("Only local PostgreSQL is allowed.")

    engine = create_engine(
        db_url,
        connect_args={"connect_timeout": 5}
    )

    tables = {
        "dim_date": datasets["dates"],
        "dim_store": datasets["stores"],
        "dim_product": datasets["products"],
        "dim_customer": datasets["customers"],
        "fact_sales": datasets["sales"],
        "fact_inventory": datasets["inventory"]
    }

    try:
        with engine.begin() as conn:

            database = conn.execute(
                text("SELECT current_database()")
            ).scalar_one()

            if database != "retail_dw":
                raise RuntimeError("Incorrect database.")

            print(f"Connected to: {database}")

            # Full refresh of the six warehouse tables
            conn.execute(text("""
                TRUNCATE TABLE
                    dw.fact_sales,
                    dw.fact_inventory,
                    dw.dim_date,
                    dw.dim_store,
                    dw.dim_product,
                    dw.dim_customer
            """))

            print("Previous warehouse data cleared.")

            # Load dimensions before facts
            for table_name, df in tables.items():

                df.to_sql(
                    name=table_name,
                    con=conn,
                    schema="dw",
                    if_exists="append",
                    index=False,
                    chunksize=500
                )

                print(f"{table_name}: {len(df)} rows loaded")

            print("\nSTEP 8 - VALIDATE DATABASE")
            print("-" * 50)

            # Compare expected and actual row counts
            total_rows = 0

            for table_name, df in tables.items():

                actual = conn.execute(
                    text(f"SELECT COUNT(*) FROM dw.{table_name}")
                ).scalar_one()

                expected = len(df)

                print(
                    f"{table_name}: "
                    f"expected={expected}, actual={actual}"
                )

                if actual != expected:
                    raise RuntimeError(
                        f"Row count mismatch: {table_name}"
                    )

                total_rows += actual

            # Compare net sales totals
            expected_sales = Decimal(
                str(round(datasets["sales"]["net_sales"].sum(), 2))
            )

            actual_sales = conn.execute(text("""
                SELECT SUM(net_sales)
                FROM dw.fact_sales
            """)).scalar_one()

            print(f"Expected net sales: ${expected_sales:,.2f}")
            print(f"Database net sales: ${actual_sales:,.2f}")

            if actual_sales != expected_sales:
                raise RuntimeError("Net sales mismatch.")

            # Verify calculated values
            invalid_sales = conn.execute(text("""
                SELECT COUNT(*)
                FROM dw.fact_sales
                WHERE net_sales <> quantity * unit_price
            """)).scalar_one()

            print(f"Invalid net sales: {invalid_sales}")

            if invalid_sales != 0:
                raise RuntimeError("Invalid net sales found.")

            print(f"Total warehouse rows: {total_rows}")
            print("All database validation checks passed.")

        print("Transaction committed successfully.")

    finally:
        engine.dispose()


if __name__ == "__main__":
    datasets = extract_data()
    datasets = clean_data(datasets)

    validate_cleaning(datasets)

    datasets = transform_data(datasets)
    datasets = create_date_dimension(datasets)

    validate_transformation(datasets)

    load_data(datasets)

    print("\n" + "=" * 50)
    print("ETL COMPLETED SUCCESSFULLY")
    print("=" * 50)
