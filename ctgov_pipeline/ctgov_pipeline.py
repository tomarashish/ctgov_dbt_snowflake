from datetime import datetime
from airflow import DAG
from airflow.timetables.trigger import CronTriggerTimetable
from airflow.operators.python import PythonOperator
import logging
import subprocess
# Import class from src/clinical_trial_etl
from src.clinical_trial_etl import ClinicalTrialAPI2Snowflake

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Define DAG arguments
default_args = {
    'owner': 'airflow',
    'start_date': datetime(2025, 7, 4),
    'retries': 1
}

# Define dag to run clinical trial pipeline
dag = DAG(
    'clinical_trials_pipeline',
    default_args=default_args,
    schedule=CronTriggerTimetable("0 0-23/2 * * 1#1", timezone="UTC"),
    catchup=False,
    max_active_runs=1
)

# Function to call ClinicalTrialAPI2Snowflake and load the raw data into snowflake

def fetch_clinical_trials():

    api_url = "https://clinicaltrials.gov/api/v2/studies"
    
    params = {
            "filter.advanced": [
            "AREA[Phase]PHASE2 OR AREA[Phase]PHASE3 AND AREA[StudyFirstSubmitDate]RANGE[2015-01-01,MAX]"
        ],
        "pageSize": 1000
        }

    table_name = "raw_ctgov__studies"
    table_overwrite = True
    
    # Calling class ClinicalTrialAPI2Snowflake to fetch the data from api and load into snowflake
    obj = ClinicalTrialAPI2Snowflake(api_url, params, table_name, table_overwrite)
    obj.laod_api_data_into_snowflake()

def run_dbt_models():
    """Run dbt models for transformation"""
    
    try:
        # Run staging models
        result = subprocess.run(
            ['dbt', 'run', '--select', 'staging'],
            capture_output=True,
            text=True,
            check=True
        )
        logger.info(f"dbt staging run output: {result.stdout}")
        
        # Run marts models  
        result = subprocess.run(
            ['dbt', 'run', '--select', 'marts'],
            capture_output=True,
            text=True,
            check=True
        )
        logger.info(f"dbt marts run output: {result.stdout}")
        
    except subprocess.CalledProcessError as e:
        logger.error(f"dbt run failed: {e.stderr}")
        raise

def run_dbt_tests():
    """Run dbt tests for data quality"""

    try:
        result = subprocess.run(
            ['dbt', 'test'],
            capture_output=True,
            text=True,
            check=True
        )
        logger.info(f"dbt test output: {result.stdout}")

    except subprocess.CalledProcessError as e:
        logger.error(f"dbt tests failed: {e.stderr}")
        raise

# Task for fetch clinical data from api and load into snowflake
ingestion_into_warehouse = PythonOperator(
        task_id='extract_clinical_trials',
        python_callable=fetch_clinical_trials,
        dag=dag
)

dbt_run_task = PythonOperator(
    task_id='run_dbt_models',
    depends_on_past=True,
    python_callable=run_dbt_models,
    dag=dag
)

dbt_test_task = PythonOperator(
    task_id='run_dbt_tests',
    depends_on_past=True,
    python_callable=run_dbt_tests,
    dag=dag
)


# Define dependencies
ingestion_into_warehouse >> dbt_run_task >> dbt_test_task
