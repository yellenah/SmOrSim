s1 = 3357
s2 = 3376
s12 = 486
s22 = 751

m = 3333
q = 4001
alfa = 3998
ya = 1304

v2 = ((ya ** s1) * (s1 ** s2)) % q
print(v2)

v22 = ((ya ** s12) * (s12 ** s22)) % q
print(v22)

v1 = (alfa ** m) % q
print(v1)