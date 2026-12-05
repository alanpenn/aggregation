from shapely.geometry import box
import pytest

from experiments.flat40_dyad_scaling_finish import finish, require_ready
from experiments.flat40_maximal_convex_axial import save
from experiments.live_maximal_cover import advance_cover
from voronoi_app.complementary_axial import settlement_snapshot


def test_axial_timing_is_gated_by_matching_exhausted_checkpoint(tmp_path):
    progress={"right":{"pending_stack_entries":1,"completed_origins":0,"origin_count":1}}
    save(tmp_path,"progress",progress)
    save(tmp_path,"measurement-first",{"ready_for_selection":True,"progress":progress})
    with pytest.raises(ValueError,match="fully exhausted"):
        require_ready(tmp_path)


def test_downstream_timing_reuses_existing_c_h_and_exact_cover(tmp_path):
    cells={3*y+x:box(x,y,x+1,y+1) for x in range(3) for y in range(3)}
    snapshot=settlement_snapshot(cells,{4:1},[1],[(1,4)])
    cover=advance_cover(snapshot,tmp_path/"cover",1000)
    assert cover["ready"]
    progress={hand:{"pending_stack_entries":0,"completed_origins":row["origin"],
                     "origin_count":row["total_origins"]}
              for hand,row in zip(("right","left"),cover["progress"],strict=True)}
    for name,row in (("settlement",snapshot),("progress",progress),
                     ("measurement-complete",{"ready_for_selection":True,"progress":progress}),
                     ("coverage",{"full_coverage":True}),("certified-polygons",cover["regions"])):
        save(tmp_path,name,row)
    finish(tmp_path)
    from experiments.occupied_vertex_pruning import read
    result=read(tmp_path/"downstream.json")
    assert result["certificate"]["certified"]
    assert result["certificate"]["required_regions"]==4
    assert "bounded_exchanges_including_validation" in result["phases"]
