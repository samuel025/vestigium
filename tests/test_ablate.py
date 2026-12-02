from vestigium import ablate


def test_ablations_run_and_every_part_earns_its_place():
    o = ablate.main()
    assert o["full_engine"]["correct"] == o["full_engine"]["of"]
    assert all(r["cases_now_wrong"] > 0 for r in o["rules_removed"])          # switching any rule family off breaks something
    assert o["no_follows_walk"]["later_owners_never_reported"] > 0
    assert o["one_date"]["register_window"]["register_said_clean_but_one_date_model_says_defective"] > 0
    d = o["dual_read_poor_photos"]
    assert d["double_read"]["silently_wrong"] <= d["single_read"]["silently_wrong"]
