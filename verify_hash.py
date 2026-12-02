#!/usr/bin/env python3
import sys
sys.path.insert(0, 'backend')

from app.core.security import verify_password, hash_password

# The stored hash for Ana Torres
stored_hash = 'scrypt$16384$8$1$IxI3LmjSi/cHJD28CzdkbA==$x5UaAcfGDZrok6qiVDdKZOsksTm7/+rZNNSslHNxW3Z2yILAtc/sCTTTSEBiLyeVDeDtGc5HHNR0yfiAjIt96g=='

# Test with "AutoPulse2026!"
result = verify_password('AutoPulse2026!', stored_hash)
print(f'verify_password(AutoPulse2026!, stored_hash) = {result}')

# Test with wrong password
result2 = verify_password('wrongpassword', stored_hash)
print(f'verify_password(wrongpassword, stored_hash) = {result2}')

# Generate a new hash for "AutoPulse2026!"
new_hash = hash_password('AutoPulse2026!')
print(f'New hash: {new_hash}')

# Verify the new hash
result3 = verify_password('AutoPulse2026!', new_hash)
print(f'verify_password(AutoPulse2026!, new_hash) = {result3}')

# Check if the new hash matches the stored hash
print(f'New hash matches stored: {new_hash == stored_hash}')
