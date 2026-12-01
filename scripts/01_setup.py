
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text, URL
from sqlalchemy.exc import SQLAlchemyError


# Load database configuration
ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

db_url = URL.create(
    drivername="postgresql+psycopg",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", "5432")),
    database=os.getenv("DB_NAME", "retail_dw")
)

engine = create_engine(
    db_url,
    connect_args={"connect_timeout": 5}
)


def main():
    print("=" * 50)
    print("Group 7 - Prairie Pantry Grocers")
    print("Part 1 - Data Warehouse Setup")
    print("=" * 50)

    # 1. Connect to PostgreSQL
    print("\n[1] Connecting to PostgreSQL...")

    with engine.connect() as conn:
        version = conn.execute(
            text("SELECT version()")
        ).scalar()

        database = conn.execute(
            text("SELECT current_database()")
        ).scalar()

        print("Connection successful.")
        print("Database:", database)
        print(version)

    # 2. Create warehouse schema
    print("\n[2] Creating warehouse schema...")

    schema_path = ROOT / "schema" / "warehouse_schema.sql"
    schema_sql = schema_path.read_text(encoding="utf-8")

    with engine.begin() as conn:
        for statement in schema_sql.split(";"):
            if statement.strip():
                conn.execute(text(statement))

    print("Warehouse schema created successfully.")

    # 3. Verify warehouse tables
    print("\n[3] Verifying warehouse tables...")

    query = """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'dw'
          AND table_type = 'BASE TABLE'
        ORDER BY table_name;
    """

    with engine.connect() as conn:
        tables = conn.execute(text(query)).scalars().all()

    for table in tables:
        print("  -", table)

    expected_tables = {
        "dim_date",
        "dim_store",
        "dim_product",
        "dim_customer",
        "fact_sales",
        "fact_inventory"
    }

    if set(tables) != expected_tables:
        raise RuntimeError("Warehouse table validation failed.")

    print("Total tables:", len(tables))

    # 4. Verify primary and foreign keys
    print("\n[4] Verifying database constraints...")

    query = """
        SELECT constraint_type, COUNT(*)
        FROM information_schema.table_constraints
        WHERE table_schema = 'dw'
          AND constraint_type IN (
              'PRIMARY KEY',
              'FOREIGN KEY'
          )
        GROUP BY constraint_type;
    """

    with engine.connect() as conn:
        constraints = dict(
            conn.execute(text(query)).all()
        )

    primary_keys = constraints.get("PRIMARY KEY", 0)
    foreign_keys = constraints.get("FOREIGN KEY", 0)

    print("Primary Keys:", primary_keys)
    print("Foreign Keys:", foreign_keys)

    if primary_keys != 6 or foreign_keys != 7:
        raise RuntimeError("Constraint validation failed.")

    # Setup summary
    print("\n" + "=" * 50)
    print("Database setup completed successfully.")
    print("Next step: 02_etl.py")
    print("=" * 50)


if __name__ == "__main__":
    try:
        main()
    except (SQLAlchemyError, OSError, RuntimeError) as error:
        print("\nSetup failed:", error)
        raise SystemExit(1)
    finally:
        engine.dispose()
