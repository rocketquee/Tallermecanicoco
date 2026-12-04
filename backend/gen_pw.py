#!/usr/bin/env python3
import secrets
import string

chars = string.ascii_letters + string.digits + '_-.!'

# Generar 3 contraseñas aleatorias de 16 caracteres, distintas para cada una
passwords = {}
for i in range(3):
    while True:
        pwd = ''.join(secrets.choice(chars) for _ in range(16))
        if pwd not in passwords.values():
            passwords[i] = pwd
            break

for i, pwd in passwords.items():
    print(pwd)