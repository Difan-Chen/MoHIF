"""Self-contained smoke tests. No stored images or model weights are required."""

import unittest
from unittest.mock import Mock

import cv2
import numpy as np

from mohif import mohif
from run import read_burst, register


class MoHIFTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cv2.setNumThreads(1)
        rng = np.random.default_rng(42)
        cls.image = rng.integers(0, 256, (192, 256, 3), dtype=np.uint8)

    def test_repeated_frame(self):
        result, info = mohif([self.image] * 10, return_details=True)
        self.assertEqual(result.shape, self.image.shape)
        self.assertEqual(result.dtype, np.uint8)
        self.assertEqual(info["lam_eff"], 0.7)
        self.assertTrue(np.isfinite(info["D_hi"]).all())

    def test_weak_support(self):
        img = np.zeros_like(self.image)
        stack = register([img] * 10)
        out, info = mohif(stack, return_details=True)
        self.assertEqual(info["lam_eff"], 0.3)
        np.testing.assert_array_equal(out, img)

    def test_shift(self):
        moved = np.roll(self.image, 4, axis=1)
        aligned = register([self.image, moved])[1]
        expected = self.image[:, 10:-10]
        self.assertLess(cv2.absdiff(expected, aligned[:, 10:-10]).mean(), 5)

    def test_disable_injection(self):
        images = [
            cv2.GaussianBlur(self.image, (0, 0), s)
            for s in np.linspace(0.3, 2.0, 10)
        ]
        out, info = mohif(images, lam_high=0, lam_low=0, return_details=True)
        np.testing.assert_array_equal(out, info["base"])

    def test_loader(self):
        with self.assertRaises(ValueError):
            read_burst([])
        path = Mock()
        path.read_bytes.return_value = cv2.imencode(".png", self.image)[1].tobytes()
        loaded = read_burst([path] * 10)
        np.testing.assert_array_equal(loaded[0], self.image)


if __name__ == "__main__":
    unittest.main()
