#!/usr/bin/env python3
import secrets
import string

chars = string.ascii_letters + string.digits + '_-.!'

# Passwords based on names/emails, 16 chars each, different for each user
# User 1: gabriel@pizarrogarage.mx - Gabriel Pizarro
pwd1 = 'Gabr2024Pizarro!'
# User 2: ana.torres@pizarrogarage.mx - Ana Torres  
pwd2 = 'Ana_torres2024!x'
# User 3: luis.ramirez@pizarrogarage.mx - Luis Ramirez
pwd3 = 'Luis2024Ramirez!'

# Verify each has required char types
results = []
for i, pwd in enumerate([pwd1, pwd2, pwd3], 1):
    has_upper = any(c.isupper() for c in pwd)
    has_lower = any(c.islower() for c in pwd)
    has_digit = any(c.isdigit() for c in pwd)
    has_special = any(c in '_-.!' for c in pwd)
    length = len(pwd)
    ok = has_upper and has_lower and has_digit and has_special and length == 16
    results.append(ok)
    print(f'Password {i}: {pwd}')
    print(f'  Length: {length}, upper={has_upper}, lower={has_lower}, digit={has_digit}, special={has_special}')
    print(f'  VALID: {ok}')
    print()

# Check they're all different
all_different = len(set([pwd1, pwd2, pwd3])) == 3
print(f'All passwords different: {all_different}')