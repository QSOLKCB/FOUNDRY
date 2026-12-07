# SPDX-License-Identifier: Apache-2.0
import math
import unittest
import numpy as np
from af002.assets import node_matrix


class StoredTransformTests(unittest.TestCase):
    def test_float32_rounded_node_rotation_uses_stored_coefficients(self):
        q=float(np.float32(math.sqrt(.5)))
        matrix=node_matrix({'rotation':[0,0,q,q]})
        expected=np.array([[1-2*q*q,-2*q*q,0],[2*q*q,1-2*q*q,0],[0,0,1]])
        np.testing.assert_array_equal(matrix[:3,:3],expected)
        p=np.array([1000.,1000.,0.])
        self.assertGreater(np.linalg.norm(matrix[:3,:3]@p-np.array([-1000.,1000.,0.])),1e-5)
        with self.assertRaises(ValueError):node_matrix({'rotation':[0,0,q*1.000009,q*1.000009]})
