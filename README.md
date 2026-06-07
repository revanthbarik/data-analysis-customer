# Customer Segmentation | Advanced RFM Executive Intelligence Dashboard

An end-to-end data engineering and business intelligence application that processes raw transactional retail logs, architectures a relational database layer, computes statistical behavior percentiles, and serves an interactive executive dashboard web interface.

Rather than relying on closed-ecosystem, drag-and-drop GUI tools (like Tableau or Power BI), this project adopts a modern **code-first analytics workflow** ensuring total version control, programmatic flexibility, and script automation.

---

## 📈 Pipeline Workflow Architecture
1. **Staging & Ingestion:** Synthetic transaction sequences spanning a 365-day rolling matrix are generated (`CustomerID`, `InvoiceDate`, `Quantity`, `UnitPrice`, `Sales`).
2. **Database Persistence:** Transaction ledgers are structured and securely stored natively inside an SQLite database instance (`transactions` table).
3. **RFM Aggregation:** SQL rows are compiled programmatically into standardized customer profiles computing exact parameters:
   * **Recency:** Days elapsed since an account's maximum transaction date.
   * **Frequency:** Collective invoice volume counts tied to a unique identifier.
   * **Monetary:** Gross revenue metrics aggregated per customer profile.
4. **Statistical Quintile Scoring:** Accounts are sorted dynamically into 5 equal-sized percentiles using `pd.qcut` vector allocations. 
5. **Cohort Matrix Mapping:** Algorithmic profiles evaluate overlapping boundaries to isolate macro clusters (e.g., *Champions*, *At Risk*, *Dormant Churn* profiles) saved back to an optimized DB analytics layer (`rfm_analysis` table).

---

## 🚀 Getting Started & Local Environment Setup

To deploy the codebase, set up your local system variables, install the dependencies, and launch the interactive dashboard server on your machine, copy and paste this single command sequence into your terminal application:

```bash
# Clone the repository and navigate into the project root directory
git clone [https://github.com/revanthbarik/data-analysis-customer.git](https://github.com/revanthbarik/data-analysis-customer.git) && cd data-analysis-customer

# Initialize a clean virtual environment and activate it on your shell
python3 -m venv .venv && source .venv/bin/activate

# Install all requisite data science modeling, UI framework, and styling dependencies
pip install dash dash-bootstrap-components pandas numpy plotly

# Spin up the local web-application server engine
python app.py
