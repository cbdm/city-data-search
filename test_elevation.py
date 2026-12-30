from unittest import TestCase
from unittest.mock import patch

import requests
from cds.elevation import elevation_m


class ElevationTest(TestCase):
    @patch("cds.elevation.requests.get")
    def test_elevation(self, get):
        for value in (0, -10, 521):
            get.return_value.json.return_value = {"elevation": [value]}
            self.assertEqual(elevation_m(12, 34), value)
        get.return_value.json.return_value = {"elevation": []}
        self.assertIsNone(elevation_m(12, 34))
        get.side_effect = requests.Timeout
        self.assertIsNone(elevation_m(12, 34))
