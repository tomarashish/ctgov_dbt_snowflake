resource "snowflake_database" "tf_sf_db" {
  name         = "ctgov_db"
  is_transient = false
}

resource "snowflake_warehouse" "tf_sf_wh" {
  name                      = "ctgov_wh"
  warehouse_type            = "STANDARD"
  warehouse_size            = "XSMALL"
  max_cluster_count         = 1
  min_cluster_count         = 1
  auto_suspend              = 60
  auto_resume               = true
  enable_query_acceleration = false
  initially_suspended       = true
}


# Create a new schema in the DB
resource "snowflake_schema" "tf_sf_schema" {
  name                = "ctgov_shema"
  database            = snowflake_database.tf_db.name
  with_managed_access = false
}

# Roles
resource "snowflake_role" "admin_role" {
  name    = "accountadmin"
  comment = "Admin role for ctgov database"
}

resource "snowflake_role" "developer_role" {
  name    = "ctgov_role"
  comment = "Developer role for ctgov db"
}

resource "snowflake_user" "developer_user" {
  name          = "ashish"
  login_name    = "ashish"
  password     = var.snowflake_password
  default_role = snowflake_role.developer_role.name
  must_change_password = false
}

# Role Grants
resource "snowflake_role_grants" "admin_grants" {
  role_name = snowflake_role.admin_role.name
  users     = [snowflake_user.admin_user.name]
}

resource "snowflake_role_grants" "developer_grants" {
  role_name = snowflake_role.developer_role.name
  users     = [snowflake_user.developer_user.name]
}

# Warehouse Permissions
resource "snowflake_grant" "wh_usage_admin" {
  warehouse_name = snowflake_warehouse.transform_wh.name
  privilege       = "USAGE"
  roles           = [snowflake_role.admin_role.name]
}

resource "snowflake_grant" "wh_usage_developer" {
  warehouse_name = snowflake_warehouse.transform_wh.name
  privilege       = "USAGE"
  roles           = [snowflake_role.developer_role.name]
}

# Database Permissions
resource "snowflake_grant" "db_usage_admin" {
  database_name = snowflake_database.analytics_db.name
  privilege      = "ALL"
  roles          = [snowflake_role.admin_role.name]
}

resource "snowflake_grant" "schema_usage_developer" {
  database_name = snowflake_database.analytics_db.name
  schema_name   = snowflake_schema.raw_schema.name
  privilege     = "USAGE"
  roles         = [snowflake_role.developer_role.name]
}