import tempfile
import unittest
from pathlib import Path

import geopandas as gpd
from shapely.geometry import LineString, Polygon

from extract_osm import ExtractionError, TAGS, load_boundary


class OSMBoundaryTests(unittest.TestCase):
    def test_loads_local_polygon_and_projects_area_without_network_access(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "boundary.gpkg"
            boundary = gpd.GeoDataFrame(
                {"name": ["test area"]},
                geometry=[Polygon([(-73.7, 45.4), (-73.6, 45.4), (-73.6, 45.5), (-73.7, 45.5)])],
                crs="EPSG:4326",
            )
            boundary.to_file(path, driver="GPKG")
            geometry, checksum, area = load_boundary(path)
        self.assertEqual(geometry.geom_type, "Polygon")
        self.assertEqual(len(checksum), 64)
        self.assertGreater(area, 0)
        self.assertLess(area, 1000)

    def test_rejects_line_boundaries(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "line.gpkg"
            boundary = gpd.GeoDataFrame(
                {"name": ["not an area"]},
                geometry=[LineString([(-73.7, 45.4), (-73.6, 45.5)])],
                crs="EPSG:4326",
            )
            boundary.to_file(path, driver="GPKG")
            with self.assertRaisesRegex(ExtractionError, "polygon"):
                load_boundary(path)

    def test_query_preserves_directional_tags_and_restricts_highways(self):
        self.assertTrue(TAGS["cycleway:left"])
        self.assertTrue(TAGS["cycleway:right"])
        self.assertIn("cycleway", TAGS["highway"])
        self.assertNotIn("motorway", TAGS["highway"])


if __name__ == "__main__":
    unittest.main()
