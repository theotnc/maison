import sys, time, importlib
import reg
def main(mods, out):
    for m in mods:
        t = time.time(); importlib.import_module(m).build(); print(m, f'{time.time()-t:.1f}s', len(reg.ORDER))
    return reg.export(out)
if __name__ == '__main__': main(sys.argv[2:], sys.argv[1])
