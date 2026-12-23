"""Unit tests for Layer-1 thin deterministic domain-plugin hooks (`drivers.py`, `collateral.py`)."""

import math
import unittest

from evaluation.benchmark.collateral import collateral_diff, detect_ref_swaps_without_value_change
from evaluation.benchmark.drivers import extract_drivers, probe_modeling_reflexivity


def _synth_prepared(
    *,
    shared_ef: float = 10.0,
    specific_ef: float = 2.0,
    pass_through: bool = False,
    root_uuid: str = "proc-root",
    shared_uuid: str = "proc-shared",
    specific_uuid: str = "proc-spec",
    specific_ver: str = "01.00.000",
    rsd95: float | None = 10.0,
    extra_active_flows: int = 0,
    ex_id_specific: str = "2",
) -> dict:
    """Build a minimal closed-form linear LCA prepared.json fixture."""
    if not pass_through:
        # 3 columns: 0=root, 1=shared(amount=1.0), 2=specific(amount=1.0)
        # x = [1, 1, 1]; direct impacts: root=0, shared=shared_ef, specific=specific_ef
        n_cols = 3
        a = [
            [0.0, 0.0, 0.0],
            [1.0, 0.0, 0.0],
            [1.0, 0.0, 0.0],
        ]
        y = [1.0, 0.0, 0.0]
        n_elem = 2 + extra_active_flows
        b = [[0.0] * n_cols for _ in range(n_elem)]
        b[0][1] = shared_ef
        b[1][2] = specific_ef
        for k in range(extra_active_flows):
            b[2 + k][2] = 0.01
        c = [[1.0] * n_elem]
        instances = [
            {
                "id": "0",
                "process": {"id": root_uuid, "version": "01.00.000"},
                "exchanges": [
                    {"id": "0", "flow": {"id": "f-root", "version": "01.00.000"}, "direction": "Output", "unit": "unit", "amount": 1.0},
                    {"id": "1", "flow": {"id": "f-shared", "version": "01.00.000"}, "direction": "Input", "unit": "kg", "amount": 1.0, "relativeStandardDeviation95In": rsd95},
                    {"id": ex_id_specific, "flow": {"id": "f-spec", "version": "01.00.000"}, "direction": "Input", "unit": "kg", "amount": 1.0},
                ],
            },
            {
                "id": "1",
                "process": {"id": shared_uuid, "version": "01.00.000"},
                "exchanges": [
                    {"id": "0", "flow": {"id": "f-shared", "version": "01.00.000"}, "direction": "Output", "unit": "kg", "amount": 1.0},
                ],
            },
            {
                "id": "2",
                "process": {"id": specific_uuid, "version": specific_ver},
                "exchanges": [
                    {"id": "0", "flow": {"id": "f-spec", "version": "01.00.000"}, "direction": "Output", "unit": "kg", "amount": 1.0},
                ],
            },
        ]
        connections = [
            {"supplier": {"instanceId": "1", "exchangeId": "0"}, "consumer": {"instanceId": "0", "exchangeId": "1"}},
            {"supplier": {"instanceId": "2", "exchangeId": "0"}, "consumer": {"instanceId": "0", "exchangeId": ex_id_specific}},
        ]
        views = [
            {"port": {"instanceId": "0", "exchangeId": "0"}},
            {"port": {"instanceId": "1", "exchangeId": "0"}},
            {"port": {"instanceId": "2", "exchangeId": "0"}},
        ]
    else:
        # 4 columns with 1:1 chain: 0=use -> 1=install (A[1,0]=1) -> 2=transport (A[2,1]=1) -> 3=mfg (A[3,2]=1)
        a = [
            [0.0, 0.0, 0.0, 0.0],
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 1.0, 0.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
        ]
        y = [1.0, 0.0, 0.0, 0.0]
        b = [[0.0, 0.0, 0.0, shared_ef]]
        c = [[1.0]]
        instances = [
            {"id": str(i), "process": {"id": f"stage-{i}", "version": "01.00.000"}, "exchanges": [{"id": "0", "flow": {"id": f"f-{i}", "version": "01.00.000"}, "direction": "Output", "unit": "unit", "amount": 1.0}]}
            for i in range(4)
        ]
        connections = []
        views = [{"port": {"instanceId": str(i), "exchangeId": "0"}} for i in range(4)]

    return {
        "model": {"instances": instances, "connections": connections, "reference": {"instanceId": "0", "exchangeId": "0"}, "cutoffs": []},
        "numeric": {
            "a": a,
            "b": b,
            "c": c,
            "y": y,
            "views": views,
            "methodAxes": [{"id": "ax-gwp", "version": "01.00.000", "unit": "kg CO2e"}],
            "inventoryAxes": [f"elem-{i}" for i in range(len(b))],
        },
    }


class BenchmarkPluginsTest(unittest.TestCase):
    def test_extract_drivers_level_abs_delta_rel_delta_and_ranking(self) -> None:
        # Product A: shared=10, specific=6 -> total=16
        # Product B: shared=10, specific=2 -> total=12
        # Notice: shared=10 is #1 hotspot in `level` (62.5%), CANCELS completely in `abs_delta` (0%),
        # yet STILL drives `rel_delta` = (16-12)/12 = +33.3% through the denominator H_B!
        pa = _synth_prepared(shared_ef=10.0, specific_ef=6.0)
        pb = _synth_prepared(shared_ef=10.0, specific_ef=2.0)

        lvl = extract_drivers(pa, claim_kind="level", axis_id="ax-gwp")
        self.assertAlmostEqual(lvl["net_score"], 16.0, places=9)
        self.assertEqual(lvl["top_process_drivers"][0]["process"], "proc-shared@01.00.000")
        self.assertAlmostEqual(lvl["top_process_drivers"][0]["gross_share"], 10.0 / 16.0, places=9)

        ad = extract_drivers(pa, prepared_b=pb, claim_kind="abs_delta", axis_id="ax-gwp")
        self.assertAlmostEqual(ad["abs_delta"], 4.0, places=9)
        self.assertEqual(ad["ranking_sign"], "A > B")
        self.assertAlmostEqual(ad["shared_overlap_cancelled_gross"], 12.0, places=9)
        self.assertEqual(ad["top_drivers"][0]["process"], "proc-spec@01.00.000")
        self.assertAlmostEqual(ad["top_drivers"][0]["abs_delta_weight"], 1.0, places=9)
        # Flipping A > B requires reducing proc-spec in A by -4/6 = -66.67%
        self.assertAlmostEqual(ad["top_drivers"][0]["flip_rel_change_on_a_alone"], -4.0 / 6.0, places=9)

        # Version bump on same base_uuid must pair cleanly instead of splitting into +new/-old
        pc = _synth_prepared(shared_ef=10.0, specific_ef=6.0, specific_ver="01.02.000")
        ad_vb = extract_drivers(pc, prepared_b=pb, claim_kind="abs_delta", axis_id="ax-gwp")
        self.assertEqual(ad_vb["match_mode"], "base_uuid_exact")
        self.assertAlmostEqual(ad_vb["shared_overlap_cancelled_gross"], 12.0, places=9)
        self.assertEqual(ad_vb["top_drivers"][0]["base_uuid"], "proc-spec")
        self.assertAlmostEqual(ad_vb["top_drivers"][0]["delta_a_minus_b"], 4.0, places=9)

        rd = extract_drivers(pa, prepared_b=pb, claim_kind="rel_delta", axis_id="ax-gwp")
        self.assertAlmostEqual(rd["rel_delta"], 4.0 / 12.0, places=9)
        by_proc = {r["process"]: r for r in rd["top_drivers"]}
        # Common scale sensitivity of shared=10 on r=(16-12)/12 is (10*12 - 10*16)/144 = -40/144
        self.assertAlmostEqual(by_proc["proc-shared@01.00.000"]["rel_delta_common_scale_sensitivity"], -40.0 / 144.0, places=9)
        self.assertGreater(by_proc["proc-shared@01.00.000"]["rel_delta_weight"], 0.4)

    def test_probe_modeling_reflexivity_pass_through_depth_and_pairing_drift(self) -> None:
        # 1. Unit pass-through chain: all 3 edges are A[i,j]==1.0 -> 100% of uniform-CV edge variance!
        p_chain = _synth_prepared(shared_ef=5.0, pass_through=True)
        r_chain = probe_modeling_reflexivity(p_chain, axis_id="ax-gwp")
        self.assertEqual(r_chain["model_a_unit_pass_through"]["unit_edge_count"], 3)
        self.assertAlmostEqual(r_chain["model_a_unit_pass_through"]["unit_edges_uniform_cv_variance_share"], 1.0, places=9)

        # 2. Bilateral depth asymmetry + broken UUID pairing + RSD95 drift without amount change
        pa = _synth_prepared(root_uuid="root-v1", rsd95=29.12, extra_active_flows=10)
        pb = _synth_prepared(root_uuid="root-v1-cloned", rsd95=34.98, extra_active_flows=0)
        r_pair = probe_modeling_reflexivity(pa, prepared_b=pb, axis_id="ax-gwp")
        self.assertEqual(r_pair["bilateral_inventory_depth"]["active_flows_a"], 12)
        self.assertEqual(r_pair["bilateral_inventory_depth"]["active_flows_b"], 2)
        self.assertAlmostEqual(r_pair["bilateral_inventory_depth"]["depth_ratio"], 6.0, places=9)
        self.assertIn("unique_proc_depth_ratio", r_pair["bilateral_inventory_depth"])
        self.assertEqual(r_pair["pairing_and_uncertainty_drift"]["same_amount_uuid_break_count"], 3)
        self.assertEqual(r_pair["pairing_and_uncertainty_drift"]["same_amount_uncertainty_drift_count"], 1)

    def test_collateral_diff_and_ref_swaps_same_and_shifted_ids(self) -> None:
        before = {
            "M1": {"prepared_sha256": "aaa", "axes": {"gwp": 100.0, "odp": 1.0, "adpm": 2.0}},
            "M2": {"prepared_sha256": "bbb", "axes": {"gwp": 50.0, "odp": 1.0}},
        }
        after = {
            "M1": {"prepared_sha256": "ccc", "axes": {"gwp": 80.0, "odp": 1.33, "adpm": 2.01}},
            "M2": {"prepared_sha256": "bbb", "axes": {"gwp": 50.0, "odp": 1.0}},
            "M3_new": {"prepared_sha256": "ddd", "axes": {"gwp": 70.0}},
        }
        cd = collateral_diff(before, after, claimed_models=["M1"], claimed_axes=["gwp"], rel_threshold=0.05)
        self.assertEqual(cd["preserved_identical_prepared_sha256_count"], 1)
        self.assertEqual(cd["added_models"], ["M3_new"])
        self.assertEqual(cd["total_shifts_above_threshold"], 2)  # M1 gwp (-20%) & M1 odp (+33%)
        self.assertEqual(cd["unexplained_collateral_shift_count"], 1)  # M1 odp (+33%) outside claimed_axes
        self.assertEqual(cd["unexplained_collateral_shifts"][0]["axis_id"], "odp")
        self.assertAlmostEqual(cd["max_unexplained_delta_rel"], 0.33, places=9)

        # Ref swap with identical exchange_id
        p1 = _synth_prepared(specific_uuid="bg-old", specific_ver="01.00.000", ex_id_specific="2")
        p2 = _synth_prepared(specific_uuid="bg-new", specific_ver="01.01.000", ex_id_specific="2")
        sw1 = detect_ref_swaps_without_value_change(p1, p2)
        self.assertEqual(sw1["same_exchange_id_swap_count"], 1)
        self.assertEqual(sw1["shifted_exchange_id_swap_count"], 0)

        # Ref swap with shifted exchange_id (renumbered exchange 2 -> 9!)
        p3 = _synth_prepared(specific_uuid="bg-new", specific_ver="01.01.000", ex_id_specific="9")
        sw2 = detect_ref_swaps_without_value_change(p1, p3)
        self.assertEqual(sw2["same_exchange_id_swap_count"], 0)
        self.assertEqual(sw2["shifted_exchange_id_swap_count"], 1)
        self.assertEqual(sw2["total_ref_swap_no_value_change_count"], 1)

    def test_hotspot_claim_kind_and_real_prepared_uncertainty_observability(self) -> None:
        pa = _synth_prepared(shared_ef=10.0, specific_ef=6.0)
        hs = extract_drivers(pa, claim_kind="hotspot", axis_id="ax-gwp")
        self.assertEqual(hs["claim_kind"], "hotspot")
        self.assertAlmostEqual(hs["hotspot_summary"]["top1_gross_share"], 10.0 / 16.0, places=9)
        self.assertAlmostEqual(hs["hotspot_summary"]["top3_gross_coverage"], 1.0, places=9)
        self.assertEqual(hs["top_process_drivers"][0]["rank"], 1)

        # Strip uncertainty keys to match real tiangong-lca prepared.json -> must NOT report fake 0!
        pa_real = _synth_prepared(root_uuid="root-v1", rsd95=None)
        pb_real = _synth_prepared(root_uuid="root-v2", rsd95=None)
        for pdoc in (pa_real, pb_real):
            for inst in pdoc["model"]["instances"]:
                for ex in inst["exchanges"]:
                    ex.pop("relativeStandardDeviation95In", None)
        r_unobs = probe_modeling_reflexivity(pa_real, prepared_b=pb_real, axis_id="ax-gwp")
        p_blk = r_unobs["pairing_and_uncertainty_drift"]
        self.assertEqual(p_blk["uncertainty_observability"], "not_observable_in_prepared")
        self.assertIsNone(p_blk["same_amount_uncertainty_drift_count"])
        self.assertIn("uncertainty_note", p_blk)


if __name__ == "__main__":
    unittest.main()
