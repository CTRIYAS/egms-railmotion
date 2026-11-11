"""Single source of truth for corridor and detection parameters."""
from dataclasses import dataclass, field


@dataclass
class Corridor:
    name: str
    osm_ref: str                      # OSM route relation ref (DB Streckennummer)
    start_lonlat: tuple               # route start station
    end_lonlat: tuple                 # route end station
    expected_km: tuple                # plausible routed length (min, max) for validation
    bbox_wgs84: tuple = field(init=False)
    pad_deg: float = 0.05

    def __post_init__(self):
        lons = (self.start_lonlat[0], self.end_lonlat[0])
        lats = (self.start_lonlat[1], self.end_lonlat[1])
        self.bbox_wgs84 = (min(lons) - self.pad_deg, min(lats) - self.pad_deg,
                           max(lons) + self.pad_deg, max(lats) + self.pad_deg)


KARLSRUHE_OFFENBURG = Corridor(
    name="Rheintalbahn Karlsruhe Hbf - Offenburg",
    osm_ref="4000",                       # DB line 4000; OSM relation 4234481 (route=tracks). Runs via
                                          # Ettlingen West - Malsch - Rastatt (Durmersheim is line 4020)
    start_lonlat=(8.4020, 48.9935),       # Karlsruhe Hbf
    end_lonlat=(7.9466, 48.4766),         # Offenburg
    expected_km=(60, 85),
)

# Analysis parameters (PLAN.md)
BUFFER_M = 100.0          # final analysis buffer
BUFFER_SENSITIVITY_M = (100.0, 200.0)  # feasibility reports coverage for both
SEGMENT_M = 250.0
MIN_DV = 3.0              # mm/yr
MIN_DBIC = 10.0
EDGE_YEARS = 0.5

# Frozen statistical baseline (reports/PHASE2_DECISIONS.md). Candidate rule unchanged.
FROZEN_RANK_RULE = "v2"           # evidence terms as percentiles, equal weights
NEIGHBOUR_POOLING = "orbit"       # neighbour agreement pools both tracks of an orbit (unchanged)
EDGE_MONTH_RULE = "keep"          # edge-month candidates kept; edge share reported
