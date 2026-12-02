#!/usr/bin/env python3
"""Final verification that the login credentials work."""
import sys
sys.path.insert(0, 'backend')
from app.core.security import verify_password

# The stored hashes from the database
hashes = {
    "gabriel@pizarrogarage.mx": "scrypt$16384$8$1$UrWsd84OHxeitBwvDbsHxQ==$+0OzMc0AVsHCxce4LgxAktswkNjKb+Y1NdqJ+Vcu+fOVUW1yJ9TN5MCfyPUEUkHYu+HqVNaEWfxv11azfQyWnw==",
    "ana.torres@pizarrogarage.mx": "scrypt$16384$8$1$IxI3LmjSi/cHJD28CzdkbA==$x5UaAcfGDZrok6qiVDdKZOsksTm7/+rZNNSslHNxW3Z2yILAtc/sCTTTSEBiLyeVDeDtGc5HHNR0yfiAjIt96g==",
    "luis.ramirez@pizarrogarage.mx": "scrypt$16384$8$1$8ZCr8Ier201LUWh/4FPhpQ==$ub6BDMG96VMTIWIkGM/z1yqw/QWlhc/WchtYlzB7NrtDtJj9pxGLsP4bNzjn51J0iZ+hY3+B28SgaYxijYU5IA==",
}

password = "AutoPulse2026!"

print("=" * 60)
print("Verifying password hashes")
print("=" * 60)

all_ok = True
for email, hash_val in hashes.items():
    result = verify_password(password, hash_val)
    status = "OK" if result else "FAILED"
    print(f"{email}: {status}")
    if not result:
        all_ok = False

print()
print("=" * 60)
if all_ok:
    print("ALL HASHES ARE CORRECT for 'AutoPulse2026!'")
else:
    print("SOME FAILED")
print("=" * 60)