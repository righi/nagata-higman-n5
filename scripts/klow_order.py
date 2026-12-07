"""Print the shapes of degree d (stored in data/p65521/deg<d>.npz), largest work first (#witness rows * #columns)."""
import sys, numpy as np
z = np.load(sys.argv[1], allow_pickle=False)
lams = sorted({k.split('|')[0] for k in z.keys()})
w = {l: len(z[l + '|wit_rows']) * max(1, z[l + '|K'].shape[0]) for l in lams}
print('\n'.join(sorted(lams, key=lambda l: -w[l])))
