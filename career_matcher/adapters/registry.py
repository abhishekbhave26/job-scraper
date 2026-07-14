from career_matcher.models import ScrapeContext

from .generic import GenericHTMLAdapter
from .greenhouse import GreenhouseAdapter
from .lever import LeverAdapter
from .playwright_fallback import PlaywrightFallbackAdapter
from .workday import WorkdayAdapter


def select_adapter(context: ScrapeContext):
    for adapter in (WorkdayAdapter(), GreenhouseAdapter(), LeverAdapter()):
        if adapter.supports(context): return adapter
    return GenericHTMLAdapter()


def playwright_fallback():
    return PlaywrightFallbackAdapter()

