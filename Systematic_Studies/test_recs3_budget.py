"""Exercise the reducer on actual fit JSON and disposition schemas without ROOT or launching a campaign."""
import json, math, unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from recs3_budget import main,digest,KEY,BC

def run(repo):
    with TemporaryDirectory() as td:
        d=Path(td)
        def save(name,obj):
            p=d/(name+".json");p.write_text(json.dumps(obj));return str(p)
        keys=("k1","k2","k3")
        def fit(name, a,b,c, keep, err=1):
            fit={j:{"NDF":5, **{"Fit_Par_"+x:v for x,v in zip("ABC",(a,b,c))}, **{"Fit_Par_"+x+"_ERR":err for x in "ABC"}} for j in keys}
            return {"id":name,"fit_json":save(name,{KEY:fit}),"disposition":save(name+"_disp",{"bins":{j:{"eligible":j in keep,"reason":"fit" if j in keep else "coverage"} for j in keys}})}
        n=fit("n",10,1,0,keys)
        src=[{"id":"pion_dc_extra","method":"mean_absolute_shift","variations":[fit("l",7,0,0,keys[:2]),fit("t",11,3,0,keys[:1])]},
             {"id":"rec_iteration","method":"single_absolute_shift","variations":[fit("s2",12,-1,3,keys)]},{"id":"rec_representation","method":"single_absolute_shift","variations":[fit("w3",9,1,3,keys)]},
             {"id":"sector","method":"corrected_sector_spread","variations":[fit("s1",12,1,0,keys),fit("s6",16,1,0,keys[:2])]}]
        plan={"repo":repo,"reported_keys":save("keys",{"pairs":keys}),"nominal":n,"sources":src}
        t=main(plan)
        assert t["status"]=="provisional" and t["contributions"]["pion_dc_extra"]["k1"]["A"]==2 and t["contributions"]["pion_dc_extra"]["k2"]["A"]==3 and "k3" not in t["contributions"]["pion_dc_extra"]
        assert math.isclose(t["contributions"]["sector"]["k1"]["A"], math.sqrt(7)) and "k3" not in t["contributions"]["sector"] and t["sector_statistics"]["k1"]["B"]["leading_sectors"]==[]
        assert t["contributions"]["rec_iteration"]["k1"]["A"]==2 and t["contributions"]["rec_representation"]["k1"]["A"]==1
        raw=json.load(open(n["fit_json"]))[KEY];norm={k:dict(v,Fit_Par_A=v["Fit_Par_A"]*2) for k,v in raw.items()}
        cal={"nominal_sha256":digest(n["fit_json"]),"comparison_basis":"fixture in matched units","raw_bc":save("rawbc",{BC:raw}),"normalized_bc":save("normbc",{BC:norm}),"corrected_nominal":save("bc",{BC:raw})}
        f=main(plan,cal);assert f["status"]=="final"
        assert f["corrected_nominal_with_final_systematics"]["k1"]["Fit_Par_A"]==20
        assert f["contributions"]["pion_dc_extra"]["k1"]["A"]==4 and f["contributions"]["pion_dc_extra"]["k1"]["B"]==1.5
        assert math.isclose(f["contributions"]["sector"]["k1"]["A"], 2*math.sqrt(7))
        assert math.isclose(f["available_source_quadrature"]["k1"]["A"],8)
        assert math.isclose(sum(f["variance_share_percent"]["k1"]["A"].values()),100)
        plan["sources"][1]["method"]="mean_absolute_shift"
        try: main(plan)
        except ValueError as e: assert "requires single_absolute_shift" in str(e)
        else: raise AssertionError("wrong source reduction accepted")
        print("Passed raw/normalized, paired, surviving/no side, cross-weight shifts, sector errors, n<2, flooring, attribution, totals and uniqueness-of-method fixture.")
class BudgetTest(unittest.TestCase):
    def test_selected_source_rules(self):
        run(str(Path(__file__).resolve().parents[1]))


if __name__ == "__main__":
    unittest.main()
