#!/bin/bash

echo "Cleaning up finance network isolation rules..."

# 1. Flush the DOCKER-USER chain
# This removes the LAN/Internet blocks and the ESTABLISHED rule
sudo iptables -F DOCKER-USER

# 2. Remove the specific INPUT block for the gateway
# We use a grep/sed approach to find and delete only our br-finance rules
sudo iptables -S INPUT | grep "br-finance" | sed 's/-A/iptables -D/' | bash 2>/dev/null

# 3. Clean up UFW rules for the bridge
sudo ufw delete allow in on br-finance
sudo ufw delete allow out on br-finance
sudo ufw reload

# 4. Optional: Stop the containers if they are running
# echo "Stopping containers..."
# docker compose down

echo "Network cleanup complete. Host is back to default settings."