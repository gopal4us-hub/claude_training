# Lab 1 — Repository & Data Exploration

> Deliverable for `lab_briefs/lab_01_repository_exploration.md`: inspect the project structure, explain every dataset, identify primary/foreign keys, and produce a data-flow diagram.
> Produced under the governance rules in [CLAUDE.md](CLAUDE.md) — no raw PII is reproduced below, only schema-level metadata.

## 1. Repository Structure

```
AI Powered BFSI Analysis/
├── CLAUDE.md                                  # Operating guide (governance, DPDP, security gates)
├── lab_01_repository_exploration.md           # This file
└── BFSI_Claude_Code_Python_Dataset/
    ├── README.md                              # Dataset overview, scale, learning goals
    ├── manifest.json                          # SHA-256 + size checksums for every shipped file
    ├── data/                                  # 8 synthetic source datasets (CSV)
    ├── expected_outputs/                      # 13 ground-truth answer files for evaluation
    ├── docs/
    │   └── 01_Data_Dictionary_and_Ground_Truth.xlsx   # 4 sheets: Dataset Summary, Data Dictionary,
    │                                                    # Ground Truth Summary, Business Rules
    └── lab_briefs/                            # lab_01 .. lab_06 guided activity prompts
```

No `src/`, `config/`, or `tests/` tree exists yet — per CLAUDE.md §2 that scaffolding is created once implementation labs (2+) begin, not during exploration.

## 2. Datasets — Purpose & Sensitivity

Per CLAUDE.md §3, every dataset is classified below. **PII / Financial** datasets must be masked/pseudonymized before reaching any model, log, or dashboard; **Operational** datasets must be scanned for embedded identifiers before ingestion.

| Dataset | Rows | Purpose | Sensitivity | Notable columns |
|---|---|---|---|---|
| `customers.csv` | 10,000 | Customer profile & KYC/risk analysis | **PII** (name, city/state, occupation, income) + KYC risk | `risk_category`, `kyc_status`, `customer_status` |
| `accounts.csv` | 15,000 | Account status & relationship validation | **PII + Financial** (linked to customer, balances) | `account_status`, `freeze_status`, `current_balance` |
| `transactions.csv` | 25,000 | Fraud/risk & anomaly detection | **Financial**, linkable to PII via `customer_id`/`account_id` | `transaction_amount`, `fraud_flag`, `risk_score` |
| `incidents.csv` | 10,000 | SLA breach & incident root-cause analysis | **Operational** | `severity`, `sla_hours`, `sla_breached` |
| `api_logs.csv` | 15,000 | Slow-API & HTTP failure detection | **Operational** (embeds `transaction_id` — scan) | `response_code`, `response_time_ms`, `timeout_flag` |
| `application_logs.csv` | 20,000 | Error & recurring-failure pattern detection | **Operational** (embeds `user_id`, `transaction_id`, stack traces — scan) | `log_level`, `error_code`, `correlation_id` |
| `test_cases.csv` | 5,000 | Failed-test & quality-hotspot detection | **Operational** | `execution_status`, `failure_reason`, `defect_id` |
| `reference_data.csv` | 163 | Lookup/validation reference (branches, SLA rules, error codes, channels, application modules, transaction types) | **Non-sensitive** | `reference_type`, `code` |

All records are **fully synthetic** (seed `20260805`) — no real customer, employee, or bank data is present — but the schema mirrors production banking data, so the sensitivity classification and masking rules from CLAUDE.md §3/§6 still apply by design, as a training simulation of production-grade controls.

## 3. Primary & Foreign Keys

| File | Primary / Business Key | Foreign Keys | Notes |
|---|---|---|---|
| `customers.csv` | `customer_id` | — | Root entity |
| `accounts.csv` | `account_id` | `customer_id` → `customers.customer_id`; `branch_code` → `reference_data` (`BRANCH`) | Some `customer_id` values are **deliberately invalid** (dirty-data injection) |
| `transactions.csv` | `transaction_id` (business key — **duplicates deliberately injected**) | `account_id` → `accounts.account_id`; `customer_id` → `customers.customer_id` (may be invalid if inherited from a bad account) | `transaction_type`/`transaction_channel` → `reference_data` |
| `incidents.csv` | `incident_id` | `related_transaction_id` → `transactions.transaction_id` (optional); `application_module` → `reference_data` | `related_release_id` has no reference table |
| `api_logs.csv` | `log_id` | `transaction_id` → `transactions.transaction_id` (optional) | `error_code` → `reference_data` (`ERROR_CODE`) |
| `application_logs.csv` | `log_id` | `transaction_id` → `transactions.transaction_id` (optional) | `user_id`, `correlation_id` are synthetic, not FK-checked |
| `test_cases.csv` | `test_case_id` | `test_module` → `reference_data` (`APPLICATION_MODULE`, loosely) | `defect_id` has no defect table in this dataset — informational only |
| `reference_data.csv` | (`reference_type`, `code`) composite | — | 6 reference types: `BRANCH`, `CHANNEL`, `ERROR_CODE`, `APPLICATION_MODULE`, `SLA_RULE`, `TRANSACTION_TYPE` |

**Deliberately injected data-quality defects** (per the data dictionary, to be caught in Lab 2): invalid `accounts.customer_id` / `transactions.customer_id` relationships, duplicate `transaction_id`s, negative `transaction_amount`s, future-dated `transaction_datetime`s, invalid currency codes, closed-account activity, incident status/resolved-date conflicts, and mislabeled `fraud_flag` vs `risk_score`.

## 4. Business Rules → Ground Truth Mapping

From the workbook's `Business Rules` and `Ground Truth Summary` sheets — this is the evaluation harness Lab 2+ outputs must be scored against (CLAUDE.md §5.5):

| Rule | Check | Ground truth file | Expected count |
|---|---|---|---|
| BR-001 | Account `customer_id` must exist in `customers.csv` | `invalid_customer_relationship_transactions.csv` | 104 |
| BR-002 | `transaction_amount` > 0 | `negative_amount_transactions.csv` | 90 |
| BR-003 | `transaction_datetime` not later than reporting period | `future_dated_transactions.csv` | 47 |
| BR-004 | No successful transactions on `CLOSED` accounts | `closed_account_transactions.csv` | 692 |
| BR-005 | High-value transfers from `REJECTED`/`EXPIRED` KYC customers escalate | `kyc_high_value_transactions.csv` | 4 |
| BR-006 | Valid currencies are `INR`, `USD`, `EUR`, `GBP` | `invalid_currency_transactions.csv` | 57 |
| BR-007 | SEV1/2/3/4 SLA = 4/8/24/72 hours | `sla_breached_incidents.csv` | 7,930 |
| BR-008 | `RESOLVED`/`CLOSED` incidents require `resolved_datetime` | `status_date_conflict_incidents.csv` | 54 |
| BR-009 | API latency > 2000ms is slow | `slow_api_logs_over_2000ms.csv` | 20 |
| BR-010 | HTTP 5xx = server-side failure | `failed_api_logs_5xx.csv` | 1,574 |
| BR-011 | `risk_score` ≥ 70 expected high-risk (cross-check `fraud_flag`) | `expected_high_risk_transactions.csv` | 125 |
| (dup check) | Duplicate business keys | `duplicate_transaction_ids.csv` | 135 |
| (test quality) | Failed automated/manual tests | `failed_test_cases.csv` | 612 |

## 5. Entity-Relationship Diagram

```mermaid
erDiagram
    CUSTOMERS ||--o{ ACCOUNTS : "customer_id (some invalid)"
    ACCOUNTS ||--o{ TRANSACTIONS : "account_id"
    CUSTOMERS ||--o{ TRANSACTIONS : "customer_id (inherited)"
    TRANSACTIONS ||--o{ INCIDENTS : "related_transaction_id (optional)"
    TRANSACTIONS ||--o{ API_LOGS : "transaction_id (optional)"
    TRANSACTIONS ||--o{ APPLICATION_LOGS : "transaction_id (optional)"
    REFERENCE_DATA ||--o{ ACCOUNTS : "branch_code"
    REFERENCE_DATA ||--o{ TRANSACTIONS : "transaction_type / channel"
    REFERENCE_DATA ||--o{ INCIDENTS : "application_module"
    REFERENCE_DATA ||--o{ API_LOGS : "error_code"
    TEST_CASES }o..o{ REFERENCE_DATA : "test_module (loose)"

    CUSTOMERS {
        string customer_id PK
        string risk_category
        string kyc_status
        string customer_status
    }
    ACCOUNTS {
        string account_id PK
        string customer_id FK
        string branch_code FK
        string account_status
    }
    TRANSACTIONS {
        string transaction_id PK "dup-injected"
        string account_id FK
        string customer_id FK
        decimal transaction_amount
        string fraud_flag
        int risk_score
    }
    INCIDENTS {
        string incident_id PK
        string related_transaction_id FK
        string severity
        string sla_breached
    }
    API_LOGS {
        string log_id PK
        string transaction_id FK
        int response_code
        int response_time_ms
    }
    APPLICATION_LOGS {
        string log_id PK
        string transaction_id FK
        string log_level
        string error_code
    }
    TEST_CASES {
        string test_case_id PK
        string test_module
        string execution_status
    }
    REFERENCE_DATA {
        string reference_type PK
        string code PK
    }
```

## 6. Pipeline Data-Flow Diagram

Mapped onto the CLAUDE.md §2 layered architecture (`ingestion → validation → privacy → features → detection/incidents → explainability → recommendations → governance → evaluation → dashboard`):

```mermaid
flowchart TD
    subgraph Raw["data/ (raw, gitignored)"]
        C[customers.csv]
        A[accounts.csv]
        T[transactions.csv]
        I[incidents.csv]
        AL[api_logs.csv]
        APL[application_logs.csv]
        TC[test_cases.csv]
        RD[reference_data.csv]
    end

    C & A & T & I & AL & APL & TC & RD --> ING[src/ingestion\nper-dataset loaders + schema validation]
    ING --> VAL[src/validation\nbusiness-rule / data-quality checks\n→ BR-001..BR-011]
    VAL --> PRIV[src/privacy\nmask/pseudonymize PII\n(customer_id, names, account numbers)]
    PRIV --> FEAT[src/features\nfeature engineering]
    FEAT --> DET[src/detection\nrules + IsolationForest/LOF risk scoring]
    VAL --> INC[src/incidents\nSLA breach, 5xx, slow-API, error-pattern analysis]
    DET --> EXPL[src/explainability\nreason codes / attributions]
    INC --> EXPL
    EXPL --> REC[src/recommendations\nadvisory only]
    REC --> GOV[src/governance\naudit log + human-in-the-loop gate]
    DET --> EVAL[src/evaluation\nscore vs expected_outputs/ ground truth]
    INC --> EVAL
    GOV --> DASH[src/dashboard\nStreamlit — masked PII, RBAC]
    EVAL --> DASH

    style PRIV fill:#f9d,stroke:#333
    style GOV fill:#dfd,stroke:#333
    style EVAL fill:#ddf,stroke:#333
```

Key governance checkpoints on this path (non-negotiable per CLAUDE.md §5–§8):
- **`privacy` runs before `features`/`detection`/`dashboard`** — no raw PII downstream.
- **`governance` sits between recommendations and the dashboard** — human-in-the-loop before any state-changing action; every AI output is appended to an audit log.
- **`evaluation` runs against `expected_outputs/`** — no detection logic ships without a measured precision/recall/false-positive result.

## 7. Open Questions for Later Labs

- **Lawful basis (DPDP §6):** the workbook doesn't state a consent/legitimate-use basis per dataset — this needs to be annotated in `config/` before any Lab 3+ detection logic is built on `customers.csv`/`transactions.csv`.
- **Retention windows:** not yet defined; needed before any `data/interim` or `data/processed` artifacts are written.
- `defect_id` in `test_cases.csv` and `related_release_id` in `incidents.csv` reference entities not present in this dataset bundle — treat as informational/opaque strings, not validated FKs.
