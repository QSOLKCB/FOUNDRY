# SPDX-License-Identifier: Apache-2.0
import base64
import hashlib
import json
import unittest
import numpy as np
from test_equivalence import model, profile
from af002.compare import compare, canonical, stats
from af004.evidence import Measurements


class LaboratoryEvidence(unittest.TestCase):
    def test_actual_observations_and_unchanged_receipt(self):
        a, b = model(), model(translation=[.25, 0, .1])
        p = profile()
        observations = Measurements()
        r = compare(a, b, p, observe=observations)
        self.assertEqual(canonical(r), canonical(compare(a, b, p)))
        self.assertEqual(r["numericalDisposition"], "FAIL")
        for samples, direction in zip(observations.points, r["directions"]):
            self.assertEqual(len(samples), p["samples"])
            observed = stats(np.asarray(samples)[:, 3])
            for key, value in direction["distanceM"].items():
                self.assertAlmostEqual(observed[key], value, places=12)
        for masks, row in zip(observations.views, r["silhouettes"]):
            a_mask, b_mask = [np.unpackbits(np.frombuffer(base64.b64decode(x), dtype=np.uint8),
                                          bitorder="little")[:p["resolution"]**2].astype(bool) for x in masks]
            self.assertEqual(int((a_mask | b_mask).sum()), row["union"])
            self.assertEqual(int((a_mask & b_mask).sum()), row["intersection"])
        r["receiptSha256"] = hashlib.sha256(canonical(r)).hexdigest()
        bundle = json.loads(observations.bundle(r))
        self.assertEqual(hashlib.sha256(bundle["payload"].encode()).hexdigest(), bundle["payloadSha256"])
        payload = json.loads(bundle["payload"])
        self.assertEqual(hashlib.sha256(payload["receiptText"].encode()).hexdigest(), r["receiptSha256"])
        self.assertEqual(json.loads(payload["receiptText"])["visualReview"], "NOT RUN")
        self.assertEqual(hashlib.sha256(payload["profileText"].encode()).hexdigest(), r["profileSha256"])
        r["numericalDisposition"] = "PASS"
        with self.assertRaises(ValueError):
            observations.bundle(r)
