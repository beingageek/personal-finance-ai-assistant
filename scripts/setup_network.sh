#!/bin/bash

# 1. Flush/Clean
sudo iptables -F DOCKER-USER
sudo iptables -S INPUT | grep "br-finance" | sed 's/-A/iptables -D/' | bash 2>/dev/null

# 2. Forwarding / LAN / Internet Protection
sudo iptables -I DOCKER-USER 1 -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT
sudo iptables -A DOCKER-USER -i br-finance -d 192.168.0.0/16 -j DROP
sudo iptables -A DOCKER-USER -i br-finance -d 10.0.0.0/8 -j DROP
sudo iptables -A DOCKER-USER -i br-finance -d 172.16.0.0/12 ! -d 172.16.238.0/24 -j DROP

# 3. Host Protection (The Gateway)
sudo iptables -I INPUT 1 -i br-finance -d 172.16.238.1 -m conntrack --ctstate NEW -j DROP

# 4. UFW Sync
sudo ufw allow in on br-finance
sudo ufw reload

echo "Network Lockdown Active."