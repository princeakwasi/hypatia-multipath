import sys, os, shutil
sys.path.append("../../satgenpy")
import satgen
GSL, ISL = 1089686, 1000000000
def base(name, drop_isls=()):
    d = "gen_data/" + name
    os.makedirs(d, exist_ok=True)
    gs = open("input_data/legacy/ground_stations_first_100.txt").read().rstrip("\n").split("\n")
    manila = gs[19].split(",", 1)[1]; dalian = gs[83].split(",", 1)[1]
    gs.append("100," + manila.replace("Manila", "Manila-copy"))
    gs.append("101," + dalian.replace("Dalian", "Dalian-copy"))
    open(d + "/ground_stations.txt", "w").write("\n".join(gs) + "\n")
    t = open("input_data/legacy/starlink_tles_25x25.txt").read().split("\n")
    t[1875] = t[1875].replace("15.05527065  17790", "15.05527065 17798")
    open(d + "/tles.txt", "w").write("\n".join(t))
    satgen.generate_plus_grid_isls(d + "/isls.txt", 25, 25, isl_shift=1, idx_offset=0)
    if drop_isls:
        keep = [l for l in open(d + "/isls.txt") if tuple(sorted(map(int, l.split()))) not in drop_isls]
        open(d + "/isls.txt", "w").writelines(keep)
    satgen.generate_description(d + "/description.txt", GSL, ISL)
    satgen.generate_simple_gsl_interfaces_info(d + "/gsl_interfaces_info.txt", 625, 102, 1, 1, 1, 1)
    satgen.help_dynamic_state("gen_data", 2, name, 100, 20, GSL, ISL, "algorithm_free_one_only_over_isls", False)
which = sys.argv[1]
if which == "A":
    base("mpA_algorithm_free_one_only_over_isls")
else:
    drop = {tuple(sorted(map(int, x.split("-")))) for x in sys.argv[2].split(",")}
    base("mpP2_algorithm_free_one_only_over_isls", drop)
