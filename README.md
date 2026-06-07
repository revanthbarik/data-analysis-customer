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

## 🚀 How to Run & Deploy the Project Locally

Follow these steps to spin up the interactive web server on your local machine:

### 1. Clone the Repository
Open your terminal and run:
```bash
git clone [https://github.com/revanthbarik/data-analysis-customer.git](https://github.com/revanthbarik/data-analysis-customer.git)
cd data-analysis-customer
