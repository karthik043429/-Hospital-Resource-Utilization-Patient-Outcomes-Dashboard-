Hospital-Dashboard-Project/
├── backend/                    # Flask/FastAPI Application
│   ├── app.py                 # Main application & API endpoints
│   ├── models.py              # SQLAlchemy database models
│   ├── etl_pipeline.py        # Data processing & KPI calculations
│   ├── report_generator.py    # PDF/CSV report automation
│   ├── predictors.py          # ML models for resource alerts
│   └── requirements.txt       # Python dependencies
├── database/
│   ├── schema.sql            # Complete PostgreSQL table definitions
│   ├── sample_data.sql       # Mock data for all 6 data types
│   └── migrations/           # Database version control
└── hospital_dataset_complete.xlsx  # Sample dataset (Excel format)