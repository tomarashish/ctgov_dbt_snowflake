output "database_name" {
  value = snowflake_database.analytics_db.name
}

output "warehouse_name" {
  value = snowflake_warehouse.transform_wh.name
}

output "storage_integration" {
  value = snowflake_storage_integration.s3_integration.name
}

output "admin_role" {
  value = snowflake_role.admin_role.name
}

output "developer_role" {
  value = snowflake_role.developer_role.name
}
