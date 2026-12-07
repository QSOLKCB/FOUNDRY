# SPDX-License-Identifier: Apache-2.0
"""Collect the actual AF-002 query and raster outputs, not a second metric."""
import base64
import hashlib
import numpy as np
from af002.compare import canonical

MAX_BUNDLE = 48 * 1024 * 1024


class Measurements:
    def __init__(self):
        self.points = None
        self.views = []

    def samples(self, source, source_distances, candidate, candidate_distances):
        if self.points is not None:
            raise ValueError("duplicate sample observation")
        self.points = [np.column_stack((p, d)).tolist()
                       for p, d in ((source, source_distances),
                                    (candidate, candidate_distances))]

    def masks(self, source, candidate):
        # Flat row-major, little bit order; row zero is the bottom of the view.
        def pack(mask):
            return base64.b64encode(np.packbits(mask.ravel(), bitorder="little")).decode("ascii")
        self.views.append([pack(source), pack(candidate)])

    def bundle(self, receipt):
        if self.points is None or len(self.views) != len(receipt["silhouettes"]):
            raise ValueError("incomplete laboratory measurements")
        # Preserve Python canonical bytes as a string: browser JSON float
        # serialization is not Python canonical JSON.
        unsealed = dict(receipt)
        seal = unsealed.pop("receiptSha256")
        raw = canonical(unsealed)
        if hashlib.sha256(raw).hexdigest() != seal:
            raise ValueError("receipt seal mismatch")
        payload = canonical({"receiptText": raw.decode("utf-8"),
                             "receiptSha256": seal,
                             "profileText": canonical(receipt["profile"]).decode("utf-8"),
                             "points": self.points,
                             "masks": self.views})
        bundle = canonical({"format": "foundry.laboratory-measurements.v1",
                            "payload": payload.decode("utf-8"),
                            "payloadSha256": hashlib.sha256(payload).hexdigest()}) + b"\n"
        if len(bundle) > MAX_BUNDLE:
            raise ValueError("laboratory bundle byte budget")
        return bundle
