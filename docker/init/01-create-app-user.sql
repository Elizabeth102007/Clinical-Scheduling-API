\getenv app_user DB_USER
\getenv app_password DB_PASSWORD
\getenv db_name POSTGRES_DB

CREATE ROLE :"app_user" LOGIN PASSWORD :'app_password';

GRANT CONNECT ON DATABASE :"db_name" TO :"app_user";

GRANT USAGE, CREATE ON SCHEMA public TO :"app_user";