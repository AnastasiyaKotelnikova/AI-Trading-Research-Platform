
"""Acceptance for archived dashboard evidence."""

import tempfile
import unittest

from pathlib import Path
from hashlib import sha256

from app.research_dashboard_archives import (
    summarize_archive,
    read_archives,
)

from app.research_unified_dashboard import (
    build_unified_report,
)

from app.research_unified_dashboard_html import (
    build_archived_unified_html,
)

from tests.test_research_unified_dashboard import (
    UnifiedDashboardAcceptance,
)


class ArchiveDashboardAcceptance(unittest.TestCase):

    def setUp(self):

        temporary = tempfile.TemporaryDirectory()

        self.addCleanup(temporary.cleanup)

        self.root = Path(temporary.name)

        self.paths = [
            self.root / "data/history/"
            "2026-01-01_integrated_results.csv",
            self.root / "data/analysis/"
            "ai_ranked_signals.csv",
            self.root / "data/models/"
            "model_quality_report.csv",
        ]

        for path in self.paths:

            path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            path.write_bytes(
                b"Symbol,Score\nFIXTURE,10\n"
            )

    def test_01_csv_summary(self):

        content = b"Symbol,Score\nFIXTURE,10\n"

        report = summarize_archive(
            content,
            source_name="fixture.csv",
        )

        self.assertEqual(report["record_count"], 1)
        self.assertEqual(report["column_count"], 2)

        self.assertEqual(
            report["source_sha256"],
            sha256(content).hexdigest(),
        )

    def test_02_missing_archive(self):

        self.paths[0].unlink()

        report = read_archives(self.root)

        self.assertNotIn("market_scanner", report)

    def test_03_malformed_csv(self):

        with self.assertRaises(ValueError):

            summarize_archive(
                b"A,B\n1\n",
                source_name="invalid.csv",
            )

    def test_04_duplicate_columns(self):

        with self.assertRaises(ValueError):

            summarize_archive(
                b"A,A\n1,2\n",
                source_name="invalid.csv",
            )

    def test_05_three_archive_sources(self):

        report = read_archives(self.root)

        self.assertEqual(len(report), 3)

    def test_06_no_freshness_claim(self):

        for source in read_archives(self.root).values():

            self.assertIs(
                source["freshness_verified"], False
            )

            self.assertIs(
                source["data_quality_certified"], False
            )

            self.assertIs(
                source["trading_signals_authorized"],
                False,
            )

    def test_07_read_only(self):

        before = [
            path.read_bytes()
            for path in self.paths
        ]

        read_archives(self.root)

        self.assertEqual(
            before,
            [
                path.read_bytes()
                for path in self.paths
            ],
        )

    def test_08_aggregation(self):

        report = build_unified_report(
            archive_project_root=self.root,
            fixture_mode=True,
        )

        self.assertEqual(
            report["available_section_count"], 3
        )

        for name in (
            "market_scanner",
            "ai_research",
            "data_quality",
        ):

            section = report["sections"][name]

            self.assertEqual(
                section["evidence_scope"],
                "ARCHIVED_UNCERTIFIED",
            )

            self.assertIs(
                section["operationally_verified"],
                False,
            )

    def test_09_access_disclosed(self):

        report = build_unified_report(
            archive_project_root=self.root,
            fixture_mode=True,
        )

        self.assertIs(
            report["production_data_accessed"],
            True,
        )

    def test_10_html_archives(self):

        report = build_archived_unified_html(
            archive_project_root=self.root,
            fixture_mode=True,
        )

        self.assertEqual(
            report["archive_section_count"], 3
        )

        self.assertIn(
            "ARCHIVED_UNCERTIFIED",
            report["html"],
        )

        self.assertIn(
            "Not current trading signals",
            report["html"],
        )

    def test_11_html_escaping(self):

        self.paths[0].write_bytes(
            b"<script>,Score\nFIXTURE,10\n"
        )

        report = build_archived_unified_html(
            archive_project_root=self.root,
            fixture_mode=True,
        )

        self.assertNotIn(
            "<script>",
            report["html"],
        )

        self.assertIn(
            "&lt;script&gt;",
            report["html"],
        )

    def test_12_fixture_gate(self):

        with self.assertRaises(PermissionError):

            build_archived_unified_html(
                archive_project_root=self.root,
            )

    def test_13_combined_monitoring_and_paper(self):

        fixture = UnifiedDashboardAcceptance()

        self.addCleanup(fixture.doCleanups)

        fixture.setUp()

        report = build_archived_unified_html(
            archive_project_root=self.root,
            monitoring_inputs=fixture.monitoring_inputs,
            paper_gateway_response=fixture.paper.recovery(),
            include_portfolio_risk=True,
            fixture_mode=True,
        )

        self.assertEqual(
            report["available_section_count"], 6
        )

    def test_14_html_hash(self):

        report = build_archived_unified_html(
            archive_project_root=self.root,
            fixture_mode=True,
        )

        self.assertEqual(
            report["html_sha256"],
            sha256(
                report["html"].encode("utf-8")
            ).hexdigest(),
        )


if __name__ == "__main__":
    unittest.main()
