"""Shared sequential colour scale for numerical space-syntax maps."""
import matplotlib as mpl
from matplotlib.colors import LinearSegmentedColormap, ListedColormap, Normalize
import numpy as np

UNDEFINED_COLOUR = "#9e9e9e"
SPACE_SYNTAX = LinearSegmentedColormap.from_list("space_syntax", [
    (0.0, "#0000FF"), (0.25, "#00FFFF"), (0.50, "#00FF00"),
    (0.75, "#FFFF00"), (0.875, "#FF8000"), (1.0, "#FF0000"),
], N=4097).with_extremes(bad=UNDEFINED_COLOUR)


def masked_values(values):
    return np.ma.masked_invalid(np.asarray(list(values), dtype=float))


class SyntaxScale:
    """A numerical range shared by the scalar mapper and legend."""

    def __init__(self, values, *, value_range=None):
        finite = masked_values(values).compressed()
        self.undefined = value_range is None and not len(finite)
        low, high = (value_range if value_range is not None else
                     (float(min(finite)), float(max(finite))) if len(finite) else (0., 1.))
        if not np.isfinite([low, high]).all() or high < low:
            raise ValueError("Invalid syntax colour range.")
        self.constant = low if low == high else None
        if self.constant is not None:
            pad = max(0.5, abs(low) * 0.01)
            low, high = low - pad, high + pad
        self.norm = Normalize(low, high, clip=True)
        self.cmap = SPACE_SYNTAX

    def rgba(self, value):
        return self.cmap(self.norm(masked_values([value])))[0]

    def colorbar(self, fig, ax, label, **kwargs):
        cmap = ListedColormap([UNDEFINED_COLOUR]) if self.undefined else self.cmap
        if self.undefined:
            kwargs["ticks"] = []
            label += " (undefined)"
        elif self.constant is not None:
            kwargs["ticks"] = [self.constant]
        bar = fig.colorbar(mpl.cm.ScalarMappable(norm=self.norm, cmap=cmap), ax=ax,
                           label=label, **kwargs)
        if bar.solids is not None:
            bar.solids.set_rasterized(False)
        return bar
