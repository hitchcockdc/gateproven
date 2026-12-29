"""Running cost per app key, kept in memory, so it resets when the gateway restarts.

LiteLLM loads the plugin file once for keys and again for callbacks. The total
lives here, in a normal module, so that both copies share it.
"""

from collections import defaultdict

SPENT = defaultdict(float)
