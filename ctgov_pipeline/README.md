## DBT Snowflake clinical trial pipeline

### Install And Setup DBT And Snowflake
#### 1.	Create a conda env
```
conda create --name dbt_env python
conda activate dbt_env
pip install dotenv
pip install pandas
```

#### 2.	Install DBT Core with snowflake
```
python -m pip install dbt-core dbt-snowflake
pip install "snowflake-connector-python[pandas]" snowflake-snowpark-python
```
#### 3.	Configure snowflake

##### a. Create a new snowflake account 
##### b. Create roles wh, db and role
Create a worksheet in snowflake with following sql commands. Run the commands to create warehouse, database, roles and schema. Grant the usage and permission to allow the user to create table in the warehose.
```
use role accountadmin;
create warehouse ctgov_wh with warehouse_size='x-small' ;
create database ctgov_db;
create role ctgov_role;
```
##### c. Grant usage and role permission 
```
show grants on warehouse ctgov_wh;
grant usage on warehouse ctgov_wh to role ctgov_role;
grant role ctgov_role to user ashish; 
grant all on database ctgov_db to role ctgov_role;
```
##### d. Create Schema 
```
use role ctgov_role;
create schema ctgov_db.ctgov_schema; 
```

### Create DBT Project:
```
Run 'dbt init' 
```

```
Enter a name for your project (letters, digits, underscore): ctgov_pipeline
Which database would you like to use?
[1] snowflake
(Don't see the one you want? https://docs.getdbt.com/docs/available-adapters)
Enter a number: 1
account (https://<this_value>.snowflakecomputing.com):  <qwepqwo>.ap-south-1.aws
user (dev username): ashish
[1] password
[2] keypair
[3] sso
Desired authentication type option (enter a number): 1
password (dev password): ****
role (dev role): ctgov_role
warehouse (warehouse name): ctgov_wh
database (default database that dbt will build objects in): ctgov_db
schema (default schema that dbt will build objects in): ctgov_schema
threads (1 or more) [1]: 4
```
####
Check the created dbt project
```
Run 'dbt debug'
```

### Create DBT Staging and Mart Models
The staging model script is used to flatten JSON data from raw 
table to create a staging view. The staging schema checks for columns
value and uniqueness.  
The mart model script is used to creat trasnformed view for analytical querying. 

#### Create following model and schema file
##### 1. Staging model file: models/staging/stg_ctgov__studies.sql
##### 2. Staging schema file: model/staging/schema.yml
##### 3. Mart model file: model/mart/ctgov_analytics.sql
##### 4. Mart schema file: model/mart/schema.yml

```
Create DBT project structure:
	ctgov_pipeline/
|---- dbt_project.yml
|---- ctgov_pipeline.py
|---- src/
	    |--- clinical_trial_etl.py
	    |--- __init__.py
|---- models/
│    |---- staging/
│         |--- stg_ctgov__studies.sql
│         |__ schema.yml
│    |---- marts/
│         |-- ctgov_analytics.sql
│         |__schema.yml
└── tests/
    └── generic/
        └── test_early_stop_rate_bounds.sql
```

Try running the following commands
```
Run 'dbt run'
Run 'dbt test'
```

### Install And Setup Airflow 
#### 1. Install Airflow
```
export AIRFLOW_HOME=~/airflow
pip install airflow
pip install graphviz
```

#### 2. Setup Airflow
```
airflow db migrate
airflow users create \
    --username admin \
    --firstname ashish \
    --lastname tomar \
    --role Admin \
    --email aashish.dyp@gmail.com
```

#### 3. Sart Airflow webserver and scheduler
```
airflow api-server --port 8080 &
airflow scheduler &
```

### Create Airflow Pipeline   
The python script ```src/clinical_trial_etl.py``` is class based implementation to fetch clinicaltrial gov data from api which extracts Phase 2 & 3 interventional studies where first_submitted_date >= 2015-01-01 and load the raw JSON data into snowflake table as ```raw_ctgov__studies```.
```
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
```
A python script ```ctgov_pipeline.py``` calls python CLASS ClinicalTrialAPI2Snowflake from ```src/clinical_trial_etl.py``` for
loading raw json data into snowflake and with dag tasks to ingest data into snowflake, run dbt models and dbt tests. The airflow dag is scheduled to run every 2 hours on the first Monday of each month at 00:00 UTC. 

Run the dag from Airflow web UI at http://localhost:8080/dags. 


### Install Terraform
```
sudo apt-get install unzip
wget https://releases.hashicorp.com/terraform/1.12.2/terraform_1.12.2_linux_amd64.zip
unzip terraform_1.0.7_linux_amd64.zip
sudo mv terraform /usr/local/bin/
terraform --version 
create terraform files for provider, variables, outputs, and main file. After create all the files run 
```
```
terraform init
```
### Resources:
https://docs.snowflake.com/en/learn-tutorials
https://quickstarts.snowflake.com/guide/terraforming_snowflake/index.html#0
https://docs.snowflake.com/en/user-guide/tutorials/json-basics-tutorial
https://docs.getdbt.com/reference/resource-properties/data-tests
https://docs.getdbt.com/reference/model-properties

