# Class Activity 7 - Retail Data Warehouse

**Course:** DBAD 4000 - Advanced Database  
**Group:** 7  
**Company:** Prairie Pantry Grocers

## 1. Assignment Overview

This assignment integrates sales, inventory and customer data into a PostgreSQL data warehouse for business analysis. We use the simulated retail dataset provided by the instructor and a simple dimensional model with four dimension tables and two fact tables.

## 2. Tools

- PostgreSQL 18 (tested with PostgreSQL 18.6)
- Python 3.12 and Conda
- Pandas, SQLAlchemy and Psycopg
- Plotly and Kaleido
- Draw.io
- GitHub

## 3. Assignment Structure

```text
advdb-activity4-7/
├── gl4_data/
│   ├── stores.csv
│   ├── products.csv
│   ├── customers.csv
│   ├── sales.csv
│   └── inventory.csv
├── schema/
│   ├── Group7_Warehouse_ERD.drawio
│   ├── Group7_Warehouse_ERD.png
│   └── warehouse_schema.sql
├── scripts/
│   ├── 01_setup.py
│   ├── 02_etl.py
│   └── 03_analytics.py
├── screenshots/
├── wk12_gl4_make_retail_data.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## 4. Environment Setup

Open a terminal in the assignment root. Make sure Conda and PostgreSQL are installed.

Create and activate the Python environment:

```bash
conda create -n advdb-activity7 python=3.12 -y
conda activate advdb-activity7
python -m pip install -r requirements.txt
```

Check the installed dependencies:

```bash
python -m pip check
```

## 5. PostgreSQL Setup

Start the PostgreSQL server and check its status:

```bash
psql --version
pg_isready
```

Create the database if it does not already exist:

```bash
psql -d postgres -c "CREATE DATABASE retail_dw;"
```

Check your PostgreSQL username:

```bash
psql -d postgres -c "SELECT current_user;"
```

Create a local configuration file:

```bash
cp .env.example .env
```

Update `.env` with your own PostgreSQL credentials:

```dotenv
DB_HOST=localhost
DB_PORT=5432
DB_NAME=retail_dw
DB_USER=your_username
DB_PASSWORD=your_password
```

If your local PostgreSQL configuration allows passwordless connections, leave `DB_PASSWORD` empty. Do not commit `.env` to GitHub. Each team member should use their own local configuration.

## 6. Generate Source Data

The source data is generated using the instructor's `wk12_gl4_make_retail_data.py` script with `TEAM_NUMBER = 7`.

If the CSV files are already available in `gl4_data/`, this step can be skipped. Otherwise, run:

```bash
python wk12_gl4_make_retail_data.py
```

The generated Group 7 dataset contains:

| File | Rows |
|---|---:|
| stores.csv | 4 |
| products.csv | 20 |
| customers.csv | 300 |
| sales.csv | 2,203 |
| inventory.csv | 960 |
| **Total** | **3,487** |

Keep the original CSV files unchanged. Data cleaning will be performed during ETL.

## 7. Warehouse Schema

The warehouse uses two fact tables with shared dimensions. Natural keys are used to keep the design simple for this activity.

| Table | Type | Primary Key |
|---|---|---|
| dim_date | Dimension | full_date |
| dim_store | Dimension | store_code |
| dim_product | Dimension | product_code |
| dim_customer | Dimension | customer_id |
| fact_sales | Fact | sale_line_id |
| fact_inventory | Fact | snapshot_date, store_code, product_code |

The sales fact table stores one row per sales receipt line. The inventory fact table stores one row per product, store and weekly snapshot.

The schema includes primary keys, foreign keys and check constraints. The schema requires `net_sales` to equal `quantity * unit_price`.

![Warehouse ERD](schema/Group7_Warehouse_ERD.png)

- [Editable ERD](schema/Group7_Warehouse_ERD.drawio)
- [SQL schema](schema/warehouse_schema.sql)

## 8. Run Database Setup

From the assignment root, run:

```bash
python scripts/01_setup.py
```

The script connects to PostgreSQL, executes the warehouse SQL schema and verifies the table names and key constraint counts.

### Setup Results

The setup script was successfully tested on PostgreSQL 18.6 using the local `retail_dw` database.

```text
Connection successful.
Database: retail_dw
Warehouse schema created successfully.
Total tables: 6
Primary Keys: 6
Foreign Keys: 7
Database setup completed successfully.
```

The setup script can be run again without dropping existing tables. It does not load source data or validate individual foreign key relationships.

## 9. ETL and Data Integration

**TODO**

## 10. Analytics and Visualization

**TODO**

## 11. Team Responsibilities

Proposed division of work:

| Member | Responsibility |
|---|---|
| Duy | Dataset generation, warehouse design, SQL schema and database setup |
| Chris | ETL, data cleaning, transformation and validation |
| Majd | Analytical queries, dashboards, screenshots and business insights |
| All members | Documentation, cloud deployment and security discussion, final review and submission |

The final contribution table will reflect the actual work completed by each member.

## 12. Cloud Deployment and Security

**TODO**

## 13. AI Usage

ChatGPT was used to brainstorm the warehouse design, troubleshoot setup issues and draft this README.

**TODO:** Update this disclosure with any additional AI usage before submission.
