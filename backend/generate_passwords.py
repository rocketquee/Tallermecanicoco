#!/usr/bin/env python3
"""Generate 3 random passwords of 16 characters each."""
import secrets
import string

chars = string.ascii_letters + string.digits + '_-.!'

passwords = {}
for i in range(3):
    pwd = ''.join(secrets.choice(chars) for _ in range(16))
    passwords[i] = pwd
    print(f'Password {i+1}: {pwd}')

print()
print('All passwords generated successfully')