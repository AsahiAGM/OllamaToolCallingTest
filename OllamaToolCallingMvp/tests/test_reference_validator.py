import unittest

from learning_data.validation.reference_validator import ReferenceValidator


class TestReferenceValidator(unittest.TestCase):

    def setUp(self):
        self.validator = ReferenceValidator()
        self.session_a = "session-a"
        self.session_b = "session-b"

    def make_record(
        self,
        record_id,
        session_id=None,
        previous_record_id=None,
        correction_of_record_id=None,
    ):
        return {
            "record_id": record_id,
            "session_id": session_id or self.session_a,
            "previous_record_id": previous_record_id,
            "correction_of_record_id": correction_of_record_id,
        }

    def codes(self, issues):
        return [issue.code for issue in issues]

    def test_01_first_normal_record_with_null_previous(self):
        records = [
            self.make_record("R02_first"),
        ]
        self.assertEqual(self.validator.validate_records(records), [])

    def test_02_valid_previous_reference(self):
        records = [
            self.make_record("R02_first"),
            self.make_record(
                "R03_second",
                previous_record_id="R02_first",
            ),
        ]
        self.assertEqual(self.validator.validate_records(records), [])

    def test_03_previous_reference_not_found(self):
        records = [
            self.make_record(
                "R02_first",
                previous_record_id="R02_missing",
            ),
        ]
        issues = self.validator.validate_records(records)
        self.assertIn("REFERENCE_NOT_FOUND", self.codes(issues))

    def test_04_previous_reference_type_mismatch(self):
        records = [
            self.make_record("R00_target"),
            self.make_record(
                "R02_current",
                previous_record_id="R00_target",
            ),
        ]
        issues = self.validator.validate_records(records)
        self.assertIn("REFERENCE_TYPE_MISMATCH", self.codes(issues))

    def test_05_previous_reference_session_mismatch(self):
        records = [
            self.make_record("R02_target", session_id=self.session_b),
            self.make_record(
                "R02_current",
                previous_record_id="R02_target",
            ),
        ]
        issues = self.validator.validate_records(records)
        self.assertIn("REFERENCE_SESSION_MISMATCH", self.codes(issues))

    def test_06_previous_reference_forward_order(self):
        records = [
            self.make_record(
                "R02_first",
                previous_record_id="R02_second",
            ),
            self.make_record("R02_second"),
        ]
        issues = self.validator.validate_records(records)
        self.assertIn("REFERENCE_ORDER_INVALID", self.codes(issues))

    def test_07_correction_records_are_excluded_from_normal_chain(self):
        records = [
            self.make_record("R02_first"),
            self.make_record(
                "R03_second",
                previous_record_id="R02_first",
            ),
            self.make_record(
                "R02_correction",
                correction_of_record_id="R02_first",
                previous_record_id="R02_invalid",
            ),
        ]
        self.assertEqual(self.validator.validate_records(records), [])

    def test_08_null_correction_reference_is_valid(self):
        records = [
            self.make_record("R00_first"),
        ]
        self.assertEqual(self.validator.validate_records(records), [])

    def test_09_valid_correction_reference(self):
        records = [
            self.make_record("R00_original"),
            self.make_record(
                "R00_correction",
                correction_of_record_id="R00_original",
            ),
        ]
        self.assertEqual(self.validator.validate_records(records), [])

    def test_10_correction_target_not_found(self):
        records = [
            self.make_record(
                "R00_correction",
                correction_of_record_id="R00_missing",
            ),
        ]
        issues = self.validator.validate_records(records)
        self.assertIn("REFERENCE_NOT_FOUND", self.codes(issues))

    def test_11_correction_type_mismatch(self):
        records = [
            self.make_record("R00_original"),
            self.make_record(
                "R01_correction",
                correction_of_record_id="R00_original",
            ),
        ]
        issues = self.validator.validate_records(records)
        self.assertIn("REFERENCE_TYPE_MISMATCH", self.codes(issues))

    def test_12_correction_session_mismatch(self):
        records = [
            self.make_record("R00_original", session_id=self.session_a),
            self.make_record(
                "R00_correction",
                session_id=self.session_b,
                correction_of_record_id="R00_original",
            ),
        ]
        issues = self.validator.validate_records(records)
        self.assertIn("REFERENCE_SESSION_MISMATCH", self.codes(issues))

    def test_13_correction_self_reference(self):
        records = [
            self.make_record(
                "R00_self",
                correction_of_record_id="R00_self",
            ),
        ]
        issues = self.validator.validate_records(records)
        self.assertIn("CORRECTION_SELF_REFERENCE", self.codes(issues))

    def test_14_correction_cycle(self):
        records = [
            self.make_record(
                "R00_a",
                correction_of_record_id="R00_b",
            ),
            self.make_record(
                "R00_b",
                correction_of_record_id="R00_a",
            ),
        ]
        issues = self.validator.validate_records(records)
        self.assertIn("CORRECTION_CYCLE", self.codes(issues))

    def test_15_multiple_direct_corrections(self):
        records = [
            self.make_record("R00_original"),
            self.make_record(
                "R00_correction_a",
                correction_of_record_id="R00_original",
            ),
            self.make_record(
                "R00_correction_b",
                correction_of_record_id="R00_original",
            ),
        ]
        issues = self.validator.validate_records(records)

        branch_issues = [
            issue for issue in issues
            if issue.code == "MULTIPLE_CORRECTIONS"
        ]

        self.assertEqual(len(branch_issues), 2)
        self.assertEqual(
            {issue.record_id for issue in branch_issues},
            {"R00_correction_a", "R00_correction_b"},
        )

    def test_16_duplicate_record_id(self):
        records = [
            self.make_record("R00_duplicate"),
            self.make_record("R00_duplicate"),
        ]
        issues = self.validator.validate_records(records)

        duplicate_issues = [
            issue for issue in issues
            if issue.code == "DUPLICATE_RECORD_ID"
        ]

        self.assertEqual(len(duplicate_issues), 1)

    def test_17_multiple_errors_on_one_correction(self):
        records = [
            self.make_record(
                "R00_target",
                session_id=self.session_a,
            ),
            self.make_record(
                "R01_correction",
                session_id=self.session_b,
                correction_of_record_id="R00_target",
            ),
        ]
        issues = self.validator.validate_records(records)
        codes = self.codes(issues)

        self.assertIn("REFERENCE_TYPE_MISMATCH", codes)
        self.assertIn("REFERENCE_SESSION_MISMATCH", codes)

    def test_18_all_valid_records(self):
        records = [
            self.make_record("R00_original"),
            self.make_record(
                "R00_correction",
                correction_of_record_id="R00_original",
            ),
            self.make_record("R02_first"),
            self.make_record(
                "R03_second",
                previous_record_id="R02_first",
            ),
        ]
        self.assertEqual(self.validator.validate_records(records), [])

    def test_19_reusing_validator_does_not_retain_old_issues(self):
        invalid_records = [
            self.make_record(
                "R00_correction",
                correction_of_record_id="R00_missing",
            ),
        ]

        first_issues = self.validator.validate_records(invalid_records)
        self.assertTrue(first_issues)

        valid_records = [
            self.make_record("R00_valid"),
        ]

        second_issues = self.validator.validate_records(valid_records)
        self.assertEqual(second_issues, [])

    def test_20_cycle_issues_are_not_duplicated(self):
        records = [
            self.make_record(
                "R00_a",
                correction_of_record_id="R00_b",
            ),
            self.make_record(
                "R00_b",
                correction_of_record_id="R00_a",
            ),
        ]

        issues = self.validator.validate_records(records)

        cycle_issues = [
            issue for issue in issues
            if issue.code == "CORRECTION_CYCLE"
        ]

        self.assertEqual(len(cycle_issues), 2)
        self.assertEqual(
            len({
                (issue.code, issue.record_id, issue.field)
                for issue in cycle_issues
            }),
            2,
        )

    def test_21_type_and_session_mismatch_are_both_reported(self):
        records = [
            self.make_record(
                "R00_target",
                session_id=self.session_a,
            ),
            self.make_record(
                "R01_correction",
                session_id=self.session_b,
                correction_of_record_id="R00_target",
            ),
        ]

        issues = self.validator.validate_records(records)
        codes = self.codes(issues)

        self.assertIn("REFERENCE_TYPE_MISMATCH", codes)
        self.assertIn("REFERENCE_SESSION_MISMATCH", codes)

    def test_22_three_duplicate_ids_produce_one_issue(self):
        records = [
            self.make_record("R00_duplicate"),
            self.make_record("R00_duplicate"),
            self.make_record("R00_duplicate"),
        ]

        issues = self.validator.validate_records(records)

        duplicate_issues = [
            issue for issue in issues
            if issue.code == "DUPLICATE_RECORD_ID"
        ]

        self.assertEqual(len(duplicate_issues), 1)


    def test_23_multiple_stage_correction_history(self):
        """Test 23: Multiple stage correction history (linear chain is valid)."""
        records = [
            {"record_id": "R00_A", "session_id": self.session_a, "correction_of_record_id": None},
            {"record_id": "R00_B", "session_id": self.session_a, "correction_of_record_id": "R00_A"},
            {"record_id": "R00_C", "session_id": self.session_a, "correction_of_record_id": "R00_B"},
        ]
        self.assertEqual(self.validator.validate_records(records), [])

    def test_24_type_mismatch_with_correction_branch(self):
        """Test 24: Correction branch with record type mismatch."""
        records = [
            {"record_id": "R00_A", "session_id": self.session_a, "correction_of_record_id": None},
            {"record_id": "R00_B", "session_id": self.session_a, "correction_of_record_id": "R00_A"},
            {"record_id": "R01_C", "session_id": self.session_a, "correction_of_record_id": "R00_A"},
        ]
        issues = self.validator.validate_records(records)

        type_mismatch_issues = [
            issue for issue in issues
            if issue.code == "REFERENCE_TYPE_MISMATCH"
        ]

        multiple_corrections_issues = [
            issue for issue in issues
            if issue.code == "MULTIPLE_CORRECTIONS"
        ]

        # C should have type mismatch (R01 vs R00)
        self.assertEqual(
            len(type_mismatch_issues),
            1,
            f"Expected 1 REFERENCE_TYPE_MISMATCH on C, got: {type_mismatch_issues}",
        )
        self.assertIn("C", type_mismatch_issues[0].record_id)

        # Both B and C should have MULTIPLE_CORRECTIONS (branching on A)
        multiple_corrections_record_ids = {
            issue.record_id for issue in multiple_corrections_issues
        }
        self.assertEqual(
            multiple_corrections_record_ids,
            {"R00_B", "R01_C"},
        )

    def test_25_session_mismatch_with_correction_branch(self):
        """Test 25: Correction branch with session mismatch."""
        records = [
            {"record_id": "R00_A", "session_id": self.session_a, "correction_of_record_id": None},
            {"record_id": "R00_B", "session_id": self.session_a, "correction_of_record_id": "R00_A"},
            {"record_id": "R00_C", "session_id": self.session_b, "correction_of_record_id": "R00_A"},
        ]
        issues = self.validator.validate_records(records)

        session_mismatch_issues = [
            issue for issue in issues
            if issue.code == "REFERENCE_SESSION_MISMATCH"
        ]

        multiple_corrections_issues = [
            issue for issue in issues
            if issue.code == "MULTIPLE_CORRECTIONS"
        ]

        # C should have session mismatch
        self.assertEqual(
            len(session_mismatch_issues),
            1,
            f"Expected 1 REFERENCE_SESSION_MISMATCH on C, got: {session_mismatch_issues}",
        )
        self.assertIn("C", session_mismatch_issues[0].record_id)

        # Both B and C should have MULTIPLE_CORRECTIONS (branching on A)
        multiple_corrections_record_ids = {
            issue.record_id for issue in multiple_corrections_issues
        }
        self.assertEqual(
            multiple_corrections_record_ids,
            {"R00_B", "R00_C"},
        )

    def test_26_multiple_sessions_independent_normal_chains(self):
        """Test 26: Independent normal chains in multiple sessions."""
        records = [
            {"record_id": "R02_A", "session_id": self.session_a, "previous_record_id": None},
            {"record_id": "R03_B", "session_id": self.session_a, "previous_record_id": "R02_A"},
            {"record_id": "R02_C", "session_id": self.session_b, "previous_record_id": None},
            {"record_id": "R03_D", "session_id": self.session_b, "previous_record_id": "R02_C"},
        ]
        self.assertEqual(self.validator.validate_records(records), [])

    def test_27_corrected_r02_r03_excluded_from_normal_chain(self):
        """Test 27: Corrected R02/R03 excluded from normal chain."""
        records = [
            {"record_id": "R02_A", "session_id": self.session_a, "previous_record_id": None},
            {"record_id": "R02_B", "session_id": self.session_a, "correction_of_record_id": "R02_A"},
            {"record_id": "R03_C", "session_id": self.session_a, "previous_record_id": "R02_A"},
        ]
        self.assertEqual(self.validator.validate_records(records), [])

    def test_28_normal_chain_references_correction_record(self):
        """Test 28: Normal chain references a correction record - should be invalid."""
        records = [
            {"record_id": "R02_A", "session_id": self.session_a, "previous_record_id": None},
            {"record_id": "R02_B", "session_id": self.session_a, "correction_of_record_id": "R02_A"},
            {"record_id": "R03_C", "session_id": self.session_a, "previous_record_id": "R02_B"},
        ]
        issues = self.validator.validate_records(records)

        # C references B (a correction record), but should reference A
        order_invalid_issues = [
            issue for issue in issues
            if issue.code == "REFERENCE_ORDER_INVALID"
        ]

        self.assertEqual(len(order_invalid_issues), 1,
            f"Expected 1 REFERENCE_ORDER_INVALID, got: {order_invalid_issues}")

        # The issue should be on C
        self.assertEqual(
            order_invalid_issues[0].record_id,
            "R03_C",
        )


if __name__ == "__main__":
    unittest.main()
