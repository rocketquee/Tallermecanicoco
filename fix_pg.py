#!/usr/bin/env python3
"""Fix PostgreSQL authentication to allow local trust."""
import os

pg_hba_path = r"C:\Program Files\PostgreSQL\19\data\pg_hba.conf"

# Read the file
with open(pg_hba_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Replace scram-sha-256 with trust for local connections
old_line = "local   all             all                                     scram-sha-256"
new_line = "local   all             all                                     trust"

if old_line in content:
    content = content.replace(old_line, new_line)
    with open(pg_hba_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("pg_hba.conf updated: changed scram-sha-256 to trust for local")
else:
    print("Could not find the target line in pg_hba.conf")
    # Show what lines are near the target
    for i, line in enumerate(content.split('\n')):
        if 'scram-sha-256' in line:
            print(f"Line {i+1}: {line.strip()}")

# Also replace the host lines
old_line2 = "host    all             all             127.0.0.1/32            scram-sha-256"
new_line2 = "host    all             all             127.0.0.1/32            trust"

if old_line2 in content:
    content = content.replace(old_line2, new_line2)
    with open(pg_hba_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Also updated host line to trust")

# Replace the IPv6 line too
old_line3 = "host    all             all             ::1/128                 scram-sha-256"
new_line3 = "host    all             all             ::1/128                 trust"

if old_line3 in content:
    content = content.replace(old_line3, new_line3)
    with open(pg_hba_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Also updated IPv6 line to trust")

print("Now restart PostgreSQL service for changes to take effect.")