"""SYT of shape lam as ballot (lattice) row words with content lam -- brute force over all words of weight lam."""
import lit


def syt_codes_bruteforce(lam):
    codes = set()
    for w in lit.words_of_weight(lam):
        cnt = [0] * len(lam)
        ok = True
        for x in w:
            cnt[x] += 1
            if x > 0 and cnt[x] > cnt[x - 1]:
                ok = False
                break
        if ok:
            c = 0
            for x in w:
                c = c * 16 + x
            codes.add(c)
    return sorted(codes)
