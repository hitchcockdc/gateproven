"""Choose the path for each request, and copy requests during the shadow stage.

This lives beside the app because the direct path does not pass through the
gateway, so the gateway cannot copy requests it never sees.
"""

import hashlib
from concurrent.futures import ThreadPoolExecutor


class Traffic:
    def __init__(self, direct, gateway, copy=None):
        self.direct = direct        # called with a request, returns the user's answer
        self.gateway = gateway
        self.copy = copy            # like gateway, but unable to take real actions
        self.gateway_percent = 0
        self.copying = False
        self._pool = ThreadPoolExecutor(max_workers=4)
        self._copies = []

    def uses_gateway(self, request_id):
        """The same request ID always takes the same path."""
        bucket = int(hashlib.sha256(request_id.encode()).hexdigest(), 16) % 100
        return bucket < self.gateway_percent

    def roll_back(self):
        self.gateway_percent = 0
        self.copying = False

    def handle(self, request_id, request):
        if self.uses_gateway(request_id):
            return self.gateway(request)
        answer = self.direct(request)
        if self.copying:
            # The user already has their answer, so a slow or failed copy cannot affect them.
            self._copies.append(self._pool.submit(self.copy, request))
        return answer

    def finish_copies(self):
        done = [copy.result() for copy in self._copies]
        self._copies.clear()
        return done
