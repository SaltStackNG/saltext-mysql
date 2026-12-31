Fixed `mysql.db_remove` so it refuses to drop the `information_schema` system database, which the guard previously misspelled as `information_scheme` (saltstack/salt#54938).
