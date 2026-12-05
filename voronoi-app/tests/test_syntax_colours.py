from types import SimpleNamespace

import matplotlib.pyplot as plt
from matplotlib.colors import to_hex
import numpy as np

from experiments.flat40_configuration_atlas import draw_scores
from voronoi_app.render import fig_entrance_axial_map
from voronoi_app.syntax_colours import SPACE_SYNTAX, SyntaxScale, UNDEFINED_COLOUR


def test_exact_anchors_and_explicit_constant_and_missing_colours():
    assert [to_hex(SPACE_SYNTAX(x)) for x in (0.,.25,.5,.75,.875,1.)] == [
        "#0000ff","#00ffff","#00ff00","#ffff00","#ff8000","#ff0000"]
    constant = SyntaxScale([42,42,None])
    assert constant.constant == 42
    assert to_hex(constant.rgba(42)) == "#00ff00"
    for value in (None,np.nan,np.inf,-np.inf):
        assert to_hex(constant.rgba(value)) == UNDEFINED_COLOUR
    assert SyntaxScale([None]).undefined
    assert to_hex(SyntaxScale([4],value_range=(0,8)).rgba(4)) == "#00ff00"


def test_streamlit_figure_and_export_map_share_values_colours_and_width():
    values = [0, .25, .5, .75, 1, None]
    lines = [SimpleNamespace(line_id=i,start=(0,i),end=(1,i)) for i in range(len(values))]
    ui = fig_entrance_axial_map({}, {}, {"lines":lines,"excluded_cells":[],"entrances":[],
                                        "axial_depths":dict(enumerate(values[:-1]))})
    exported, ax = plt.subplots()
    artist = draw_scores(ax, [{"points":[l.start,l.end]} for l in lines],
                         values,SyntaxScale(values),"axial")
    ui.canvas.draw()
    exported.canvas.draw()
    original = ui.axes[0].collections[0]
    assert original.get_cmap() is artist.get_cmap() is SPACE_SYNTAX
    assert np.ma.allequal(original.get_array(),artist.get_array())
    assert np.allclose(original.get_edgecolors(),artist.get_edgecolors())
    assert to_hex(artist.get_edgecolors()[-1]) == UNDEFINED_COLOUR
    assert original.get_linewidths() == artist.get_linewidths()
    plt.close(exported)
    plt.close(ui)


def test_constant_colourbar_has_only_the_observed_value():
    fig, ax = plt.subplots()
    bar = SyntaxScale([5,5]).colorbar(fig,ax,"Choice")
    assert list(bar.get_ticks()) == [5]
    assert bar.ax.get_ylabel() == "Choice"
    plt.close(fig)
