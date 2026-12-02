#!/usr/bin/env python3
import os
import importlib.util

env_path = r"C:\Users\jonnatan\Desktop\clonaciones\taller\Tallermecanicoco\backend\.env"
env = {}
with open(env_path) as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            key, value = line.split('=', 1)
            env[key.strip()] = value.strip()

print(f"Host: {env.get('DB_HOST', 'NO ENcontrado')}")
print(f"Base de datos: {env.get('DB_NAME', 'NO ENcontrado')}")
