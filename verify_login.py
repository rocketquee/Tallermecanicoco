from app.core.security import verify_password

hash_db = 'scrypt$16384$8$1$IxI3LmjSi/cHJD28CzdkbA==$x5UaAcfGDZrok6qiVDdKZOsksTm7/+rZNNSslHNxW3Z2yILAtc/sCTTTSEBiLyeVDeDtGc5HHNR0yfiAjIt96g=='
result = verify_password('AutoPulse2026!', hash_db)
print(f'Password verify result: {result}')

# Also test with wrong password
result2 = verify_password('wrongpassword', hash_db)
print(f'Wrong password verify result: {result2}')

# Test with the dummy hash
from app.core.security import hash_password
hash_dummy = hash_password('AutoPulse2026!')
print(f'New hash: {hash_dummy}')
result3 = verify_password('AutoPulse2026!', hash_dummy)
print(f'New hash verify result: {result3}')
