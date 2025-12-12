import snowflake.connector
from snowflake.snowpark import Session
import pandas as pd
import os, json
from dotenv import load_dotenv
import requests
from typing import Dict, List, Optional
from datetime import datetime, timezone
import time
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

class ClinicalTrialAPI2Snowflake:

    def __init__(self, base_url,  params, table_name, table_overwrite=True):
        self.base_url = base_url
        self.params = params
        self.api_response_df = ""
        self.table_name = table_name
        self.table_overwrite = table_overwrite

    def fetch_studies_batch(self, page_token: Optional[str] = None)->Dict:
        
        """Fetch a batch of studies from the API"""
        #params = self.build_api_params(page_token)
        
        try:
            response = requests.get(self.base_url, params=self.params, timeout=30)
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {e}")
            raise

    def extract_studies(self) -> List[Dict]:
        """Extract all studies matching our criteria"""
        all_studies = []
        page_token = None
        page_count = 0
        
        while True:
            logger.info(f"Fetching page {page_count + 1}")
            
            try:
                batch_data = self.fetch_studies_batch(page_token)
                studies = batch_data.get("studies", [])
                
                if not studies:
                    break
                    
                all_studies.extend(studies)
                page_count += 1
                
                # Check for next page
                next_page_token = batch_data.get("nextPageToken")
                if not next_page_token:
                    break
                    
                page_token = next_page_token
                time.sleep(0.1)  # Rate limiting
                
            except Exception as e:
                logger.error(f"Error fetching page {page_count}: {e}")
                break
        
        logger.info(f"Extracted {len(all_studies)} studies across {page_count} pages")
        return all_studies

    def prepare_warehouse_records(self, studies):
        """Prepare records for warehouse loading"""
        records = []
        extraction_time = datetime.now(timezone.utc)
        
        for study in studies:
            # Extract key metadata for indexing
            nct_id = None
            first_submitted_date = None
            try:
                nct_id = study.get('protocolSection', {}).get('identificationModule', {}).get('nctId')
                first_submitted_date = study.get('protocolSection', {}).get('statusModule', {}).get('studyFirstSubmitDate')
            except Exception as e:
                logger.warning(f"Error extracting metadata: {e}")

            record = {
                'study_id': f"{nct_id}_{int(extraction_time.timestamp())}",
                #'extracted_at': extraction_time,
                'raw_json': json.dumps(study),
                'nct_id': nct_id,
                'first_submitted_date': first_submitted_date
            }
            records.append(record)

        return pd.DataFrame(records)

    
    def load_to_snowflake(self, records_df):   

        connection_parameters = {
                "account": os.getenv('account'),
                "user": os.getenv('user'),
                "password": os.getenv('password'),
                "role": os.getenv('role'),
                "warehouse": os.getenv('warehouse'),
                "database": os.getenv('database'),
                "schema": os.getenv('schema')
            }

        session = Session.builder.configs(connection_parameters).create()
        success = session.write_pandas(
            records_df,
            self.table_name,
            auto_create_table=True,  # Set to True to automatically create the table if it doesn't exist
            overwrite=self.table_overwrite          # Set to True to overwrite existing data in the table
        )

        print(f"Data written successfully: {success}")

        session.close()


    def run_pipeline(self):
        
        # Extract data from API
        studies = self.extract_studies() 
        records_df = self.prepare_warehouse_records(studies)
        self.load_to_snowflake(records_df)

if __name__ == "__main__":

    api_url = "https://clinicaltrials.gov/api/v2/studies"
    params = {
            "filter.advanced": [
            "AREA[Phase]PHASE2 OR AREA[Phase]PHASE3 AND AREA[StudyFirstSubmitDate]RANGE[2015-01-01,MAX]"
        ],
        "pageSize": 1000
        }


    table_name = "raw_ctgov__studies"
    table_overwrite = True

    obj = ClinicalTrialAPI2Snowflake(api_url, params, table_name, table_overwrite)
    obj.run_pipeline()
