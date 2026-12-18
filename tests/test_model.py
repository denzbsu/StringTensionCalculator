import math
import unittest

from models.observable import Observer
from models.string import String
from models.string_set import StringSet
from utilities.config import PRESETS, UNIT_WEIGHTS
from utilities.gauges import gauge_to_unit_weight


class RecordingObserver(Observer):
    def __init__(self):
        self.events = []

    def update(self, event_type, data):
        self.events.append((event_type, data))


class StringTests(unittest.TestCase):
    def test_tension_and_serialization_at_concert_a(self):
        string = String(25.5, "A4", "7")
        # D'Addario's PL007 is 0.00001085 lb/in. At 25.5 in and 440 Hz,
        # their formula gives about 14.14 lbf.
        self.assertEqual(string.to_dict(), {
            "scale": 25.5,
            "note": "A4",
            "gauge": "7",
            "frequency": 440.0,
            "tension": 14.14,
        })

    def test_tension_increases_with_the_square_of_scale(self):
        short = String(24, "A4", "7")
        long = String(30, "A4", "7")
        self.assertAlmostEqual(long.tension, short.tension * (30 / 24) ** 2, delta=0.015)

    def test_tension_quadruples_when_pitch_rises_one_octave(self):
        string = String(25.5, "A3", "7")
        self.assertEqual(string.frequency, 220.0)
        lower_tension = string.tension
        string.note = "A4"
        self.assertEqual(string.frequency, 440.0)
        self.assertAlmostEqual(string.tension, 4 * lower_tension, delta=0.025)

    def test_constructor_rejects_invalid_values(self):
        for args in (
            (23.99, "E2", "42"),
            (30.01, "E2", "42"),
            (float("nan"), "E2", "42"),
            (25.5, "H2", "42"),
            (25.5, "A5", "42"),
            (25.5, "C-2", "42"),
            (25.5, "E2\n", "42"),
            (25.5, "E2", "41"),
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                String(*args)

    def test_failed_shifts_leave_state_and_notifications_untouched(self):
        string = String(24, "E2", "7")
        observer = RecordingObserver()
        string.attach(observer)
        initial = string.to_dict()

        self.assertFalse(string.shift_scale(-0.25))
        self.assertFalse(string.shift_gauge(-1))
        self.assertEqual(string.to_dict(), initial)
        self.assertEqual(observer.events, [])

    def test_note_change_notifies_direct_and_derived_properties(self):
        string = String(25.5, "A3", "7")
        observer = RecordingObserver()
        string.attach(observer)

        string.note = "A4"
        string.note = "A4"

        self.assertEqual(observer.events, [
            ("property_changed", {"object": string, "property": "note", "value": "A4"}),
            ("property_changed", {"object": string, "property": "frequency", "value": 440.0}),
            ("property_changed", {"object": string, "property": "tension", "value": string.tension}),
        ])

    def test_transpose_across_octaves_and_reject_out_of_range(self):
        string = String(25.5, "B3", "7")
        self.assertTrue(string.transpose(1))
        self.assertEqual(string.note, "C4")
        self.assertFalse(string.transpose(12))
        self.assertEqual(string.note, "C4")

    def test_configured_minimum_octave_is_accepted(self):
        string = String(25.5, "C-1", "7")
        self.assertFalse(string.transpose(-1))
        self.assertEqual(string.note, "C-1")
        self.assertTrue(string.transpose(12))
        self.assertEqual(string.note, "C0")
        self.assertTrue(string.transpose(-12))
        self.assertEqual(string.note, "C-1")

    def test_tension_uses_full_precision_frequency(self):
        string = String(25.5, "C0", "70")
        # C0 is approximately 16.3516 Hz. Keeping that precision gives
        # 1.73 lbf for this catalog entry, versus 1.74 lbf at 16.4 Hz.
        self.assertEqual(string.frequency, 16.4)
        self.assertEqual(string.tension, 1.73)


class GaugeTests(unittest.TestCase):
    def test_decimal_gauge_steps_follow_available_catalog_entries(self):
        string = String(25.5, "E4", "8")

        self.assertTrue(string.shift_gauge(1))
        self.assertEqual(string.gauge, "8.5")
        self.assertTrue(string.shift_gauge(2))
        self.assertEqual(string.gauge, "9.5")
        self.assertTrue(string.shift_gauge(-3))
        self.assertEqual(string.gauge, "8")

    def test_shift_at_high_end_does_not_wrap(self):
        string = String(25.5, "E2", "80")
        self.assertTrue(string.shift_gauge(0))
        self.assertFalse(string.shift_gauge(1))
        self.assertEqual(string.gauge, "80")

    def test_equal_diameter_variants_step_wound_then_plain(self):
        string = String(25.5, "G3", "15")

        for expected in ("16w", "16p", "17w"):
            self.assertTrue(string.shift_gauge(1))
            self.assertEqual(string.gauge, expected)

    def test_plain_and_wound_variants_use_distinct_weights(self):
        plain = String(25.5, "G3", "16p")
        wound = String(25.5, "G3", "16w")

        self.assertNotEqual(gauge_to_unit_weight(plain.gauge), gauge_to_unit_weight(wound.gauge))
        self.assertNotEqual(plain.tension, wound.tension)
        with self.assertRaises(KeyError):
            gauge_to_unit_weight("16")

    def test_catalog_unit_weights_are_finite_and_positive(self):
        for gauge, weight in UNIT_WEIGHTS.items():
            with self.subTest(gauge=gauge):
                self.assertTrue(math.isfinite(weight))
                self.assertGreater(weight, 0)

    def test_recommendation_uses_weight_within_the_current_construction(self):
        plain = String(25.5, "A2", "9")
        wound = String(25.5, "A2", "42")

        self.assertEqual(plain.recommend_gauge(4.71), "16p")
        self.assertEqual(wound.recommend_gauge(4.71), "17w")
        self.assertEqual(wound.recommend_gauge(18.32), "34")
        self.assertEqual(wound.recommend_gauge(200), "80")
        self.assertEqual(wound.gauge, "42")

    def test_recommendation_rejects_nonpositive_or_nonfinite_targets(self):
        string = String(25.5, "A2", "32")
        for target in (0, -1, float("nan"), float("inf")):
            with self.subTest(target=target), self.assertRaises(ValueError):
                string.recommend_gauge(target)


class StringSetTests(unittest.TestCase):
    def test_load_default_and_named_presets(self):
        default = StringSet.from_preset()
        self.assertEqual([(s.note, s.gauge) for s in default], [
            ("E4", "9"), ("B3", "11"), ("G3", "16p"),
            ("D3", "24w"), ("A2", "32"), ("E2", "42"),
        ])
        for name, entries in PRESETS["presets"].items():
            with self.subTest(name=name):
                strings = StringSet.from_preset(name)
                self.assertEqual([(s.scale, s.note, s.gauge) for s in strings], [
                    (entry["scale"], entry["note"], entry["gauge"]) for entry in entries
                ])

    def test_total_and_serialized_data_track_additions_and_removals(self):
        strings = StringSet()
        self.assertEqual(strings.total_tension, 0)
        high = strings.add_string(25.5, "A4", "7")
        low = strings.add_string(25.5, "A3", "7")
        self.assertEqual(strings.total_tension, 17.67)
        self.assertEqual(strings.get_string_data(0), high.to_dict())
        self.assertEqual(strings.get_all_strings_data(), [high.to_dict(), low.to_dict()])

        self.assertIs(strings.remove_last_string(), low)
        self.assertEqual(len(strings), 1)
        self.assertEqual(strings.total_tension, 14.14)
        with self.assertRaises(IndexError):
            strings.get_string_data(1)

    def test_bulk_gauge_and_scale_shifts(self):
        strings = StringSet()
        strings.add_string(25.0, "E4", "8")
        strings.add_string(25.5, "B3", "10")

        strings.shift_all_gauges(1)
        strings.shift_all_scales(0.25)

        self.assertEqual([(s.gauge, s.scale) for s in strings], [("8.5", 25.25), ("10.5", 25.75)])

    def test_total_is_rounded_after_summing(self):
        strings = StringSet()
        first = strings.add_string(25.5, "A3", "7")
        second = strings.add_string(25.5, "A3", "7")
        self.assertEqual(first.tension, 3.53)
        self.assertEqual(second.tension, 3.53)
        self.assertEqual(strings.total_tension, 7.07)

    def test_bulk_and_indexed_transposition(self):
        strings = StringSet.from_preset()
        strings.transpose_all_strings(-2)
        self.assertEqual([s.note for s in strings], ["D4", "A3", "F3", "C3", "G2", "D2"])
        self.assertTrue(strings.transpose_string(0, 2))
        self.assertEqual(strings[0].note, "E4")

    def test_events_follow_current_indices_and_removed_strings_are_detached(self):
        strings = StringSet()
        observer = RecordingObserver()
        strings.attach(observer)
        removed = strings.add_string(25.5, "E4", "9")
        remaining = strings.add_string(25.5, "B3", "11")

        self.assertIs(strings.remove_string(0), removed)
        removed.gauge = "9.5"
        remaining.gauge = "11.5"

        self.assertEqual(observer.events, [
            ("string_added", {"index": 0, "string": removed}),
            ("string_added", {"index": 1, "string": remaining}),
            ("string_removed", {"index": 0}),
            ("string_changed", {"object": strings, "index": 0, "property": "gauge", "value": "11.5"}),
            ("string_changed", {
                "object": strings, "index": 0, "property": "tension", "value": remaining.tension,
            }),
        ])
