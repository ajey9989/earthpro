from .elevation import ElevationAdapter
from .gbif import GBIFAdapter
from .global_forest_watch import GFWAdapter
from .nasa_gpm import GPMAdapter
from .nasa_hls import HLSAdapter
from .nasa_power import PowerAdapter
from .openstreetmap import OSMAdapter
from .wildlife_insights import WildlifeInsightsAdapter

ADAPTERS = {a.info.key: a for a in (
    HLSAdapter, PowerAdapter, GPMAdapter, ElevationAdapter, GBIFAdapter,
    OSMAdapter, GFWAdapter, WildlifeInsightsAdapter)}
