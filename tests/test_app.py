"""Smoke tests for the focused LST-transfer dashboard."""
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class DashboardTests(unittest.TestCase):
    def test_research_pages_for_all_sites(self):
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app/app.py"),
                                default_timeout=20).run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        pages = ("Research results", "Overview", "LST, NDVI/NDBI & image coverage",
                 "Study area")
        for site in ("aws_pdx", "h5_quincy2", "meta_prineville"):
            app.sidebar.selectbox[0].set_value(site).run()
            for page in pages:
                with self.subTest(site=site, page=page):
                    app.sidebar.radio[0].set_value(page).run()
                    self.assertFalse(app.exception, [e.message for e in app.exception])
                    self.assertEqual("Cross-site Landsat LST estimation", app.title[0].value)
                    if site == "meta_prineville" and page == "LST, NDVI/NDBI & image coverage":
                        quantity_index = next(i for i, item in enumerate(app.selectbox)
                                              if item.label == "Quantity")
                        app.selectbox[quantity_index].set_value("NDVI").run()
                        self.assertFalse(app.exception, [e.message for e in app.exception])
                        self.assertTrue(any(item.label == "Zone for NDVI/NDBI comparison"
                                            for item in app.selectbox))


if __name__ == "__main__":
    unittest.main()
