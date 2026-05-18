# Copy firefly db from host to container
docker cp ./data/firefly_data/firefly.db finance-firefly:/var/www/html/storage/database/firefly.db
# Change permissions of the db file to the www-data user
docker exec -u root finance-firefly chown www-data:www-data /var/www/html/storage/database/firefly.db
