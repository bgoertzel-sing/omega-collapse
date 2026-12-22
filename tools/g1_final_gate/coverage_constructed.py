"""Coverage on small hand-built stores (final G1 gate draft). Reads no run data.
Usage: python coverage_constructed.py WMTM_WORKTREE   (needs wmtm/attention.py and tools/g1_sensors.py there)
Uses the real coverage() and the real AttentionValue.boost; the stores are invented."""
import importlib.util as u, json, sys
from pathlib import Path
R = Path(sys.argv[1]); sys.path.insert(0, str(R))
s = u.spec_from_file_location("g1_sensors", R / "tools/g1_sensors.py")
g = u.module_from_spec(s); sys.modules["g1_sensors"] = g; s.loader.exec_module(g)
from wmtm.attention import AttentionValue as AV


def store(sti, lti):
    return [AV(sti=float(a), lti=float(b)) for a, b in zip(sti, lti)]


def cov(st):
    return g.coverage([g.Snap.make(str(i), "x", a.sti, a.lti, 0) for i, a in enumerate(st)])


out = {}


def case(name, sti, lti, act):
    st = store(sti, lti); b = cov(st); st = act(st) or st; a = cov(st)
    out[name] = {"before": round(b, 4), "after": round(a, 4), "change": round(a - b, 4)}


def boost(i, x=10):
    return lambda st: st[i].boost(x)


def admit(sti, lti=0.0):
    return lambda st: st + [AV(sti=float(sti), lti=float(lti))]


S = [1, 2, 3, 4, 5, 6]
case("resident dormant item, high LTI, boosted above the median", S, [5, 1, 1, 1, 1, 1], boost(0))
case("resident dormant item, same LTI as the rest, boosted above the median", S, [1] * 6, boost(0))
case("resident dormant item, low LTI, boosted above the median", S, [1, 1, 1, 5, 1, 1], boost(0))
case("resident dormant item, high LTI, boost too small to cross the median", S, [5, 1, 1, 1, 1, 1], boost(0, 1))
case("resident item already above the median, boosted", S, [5, 1, 1, 1, 1, 1], boost(5))
case("non-resident item enters at the lower quartile (T2 flag on), LTI 0", S, [1] * 6, admit(2))
case("non-resident item enters at the lower quartile (T2 flag on), LTI 5", S, [1] * 6, admit(2, 5))
case("non-resident item enters at the resident maximum, LTI 5", S, [1] * 6, admit(6, 5))
case("only a new reply enters at the resident maximum, LTI 0 (any move kind)", S, [1] * 6, admit(6))
print(json.dumps(out, indent=1))
