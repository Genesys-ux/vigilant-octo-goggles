"""
Master 65.0-Second / 26-Shot / 1,560-Frame Production Timeline
"The Insane 1904 Olympic Marathon" (9:16 Vertical Full HD, 1080x1920 @ 24 fps).

Mendefinisikan pembagian exact setiap shot (SH01..SH26), sub-unit render (`SH02_L`/`SH02_R`,
`SH18_A`/`SH18_B`), zona & pencahayaan dinamis cerita, durasi jeda SFX/komedi, overlay 2D,
dan pembagian chunk deterministik untuk 30 runner paralel di GitHub Actions.
"""

FPS = 24
TOTAL_FRAMES = 1560  # Exact 65.0 seconds (frame index 0 .. 1559)
RES_X = 1080
RES_Y = 1920
TOTAL_RUNNERS_DEFAULT = 30

SHOTS = [
    {
        "id": "SH01",
        "act": "Act 1: Hook",
        "start_f": 0,
        "end_f": 60,
        "zone": "francis",
        "mode": "afternoon",
        "lens": 24.0,
        "vo_text": "The 1904 Olympic marathon was chaos.",
        "pause_s": 0.30,
        "transition_out": "cut",
        "overlay": None,
        "proof_offset": 0.55,
    },
    {
        "id": "SH02",
        "act": "Act 1: Hook",
        "start_f": 60,
        "end_f": 132,
        "zone": "split_car_poison",
        "mode": "afternoon",
        "lens": 35.0,
        "vo_text": "First place rode a car. The winner ran on rat poison!",
        "pause_s": 0.25,
        "transition_out": "whip_right",
        "overlay": "impact_bw",
        "proof_offset": 0.55,
    },
    {
        "id": "SH03",
        "act": "Act 2: Setup",
        "start_f": 132,
        "end_f": 204,
        "zone": "francis",
        "mode": "afternoon",
        "lens": 28.0,
        "vo_text": "St. Louis, 3 PM. 32 men bake in 90°F heat.",
        "pause_s": 0.20,
        "transition_out": "cut",
        "overlay": "thermometer_90f",
        "proof_offset": 0.55,
    },
    {
        "id": "SH04",
        "act": "Act 2: Setup",
        "start_f": 204,
        "end_f": 264,
        "zone": "francis",
        "mode": "afternoon",
        "lens": 24.0,
        "vo_text": "Bang! 25 miles of unpaved dirt hills,",
        "pause_s": 0.25,
        "transition_out": "whip_up",
        "overlay": None,
        "proof_offset": 0.45,
    },
    {
        "id": "SH05",
        "act": "Act 2: Setup",
        "start_f": 264,
        "end_f": 319,
        "zone": "missouri",
        "mode": "afternoon",
        "lens": 35.0,
        "vo_text": "open traffic, and one lone water well—",
        "pause_s": 0.15,
        "transition_out": "whip_right",
        "overlay": None,
        "proof_offset": 0.50,
    },
    {
        "id": "SH06",
        "act": "Act 2: Setup",
        "start_f": 319,
        "end_f": 372,
        "zone": "missouri",
        "mode": "afternoon",
        "lens": 50.0,
        "vo_text": "rumored as a dehydration test.",
        "pause_s": 0.25,
        "transition_out": "cut",
        "overlay": None,
        "proof_offset": 0.55,
    },
    {
        "id": "SH07",
        "act": "Act 3: Chaos",
        "start_f": 372,
        "end_f": 432,
        "zone": "missouri",
        "mode": "afternoon",
        "lens": 24.0,
        "vo_text": "Officials' cars whip up choking limestone dust.",
        "pause_s": 0.20,
        "transition_out": "dust_dissolve",
        "overlay": None,
        "proof_offset": 0.50,
    },
    {
        "id": "SH08",
        "act": "Act 3: Chaos",
        "start_f": 432,
        "end_f": 492,
        "zone": "missouri",
        "mode": "dramatic_dust",
        "lens": 65.0,
        "vo_text": "William Garcia chokes, collapses, nearly dies.",
        "pause_s": 0.25,
        "transition_out": "whip_left",
        "overlay": None,
        "proof_offset": 0.55,
    },
    {
        "id": "SH09",
        "act": "Act 3: Chaos",
        "start_f": 492,
        "end_f": 547,
        "zone": "orchard",
        "mode": "afternoon",
        "lens": 35.0,
        "vo_text": "Barefoot pioneer Len Taunyane sprints ahead—",
        "pause_s": 0.15,
        "transition_out": "cut",
        "overlay": None,
        "proof_offset": 0.50,
    },
    {
        "id": "SH10",
        "act": "Act 3: Chaos",
        "start_f": 547,
        "end_f": 607,
        "zone": "orchard",
        "mode": "afternoon",
        "lens": 24.0,
        "vo_text": "chased a mile by wild dogs... still takes ninth!",
        "pause_s": 0.25,
        "transition_out": "cut",
        "overlay": "stamp_9th",
        "proof_offset": 0.72,
    },
    {
        "id": "SH11",
        "act": "Act 3: Chaos",
        "start_f": 607,
        "end_f": 660,
        "zone": "francis",
        "mode": "afternoon",
        "lens": 35.0,
        "vo_text": "Cuban postman Carvajal hitchhikes in broke,",
        "pause_s": 0.15,
        "transition_out": "cut",
        "overlay": None,
        "proof_offset": 0.55,
    },
    {
        "id": "SH12",
        "act": "Act 3: Chaos",
        "start_f": 660,
        "end_f": 708,
        "zone": "francis",
        "mode": "afternoon",
        "lens": 85.0,
        "vo_text": "hacks his street pants into shorts,",
        "pause_s": 0.20,
        "transition_out": "whip_right",
        "overlay": None,
        "proof_offset": 0.50,
    },
    {
        "id": "SH13",
        "act": "Act 3: Chaos",
        "start_f": 708,
        "end_f": 756,
        "zone": "missouri",
        "mode": "afternoon",
        "lens": 28.0,
        "vo_text": "snatches peaches from a car,",
        "pause_s": 0.15,
        "transition_out": "whip_left",
        "overlay": None,
        "proof_offset": 0.52,
    },
    {
        "id": "SH14",
        "act": "Act 3: Chaos",
        "start_f": 756,
        "end_f": 828,
        "zone": "orchard",
        "mode": "afternoon",
        "lens": 35.0,
        "vo_text": "eats bad apples, cramps up, takes a nap—",
        "pause_s": 0.25,
        "transition_out": "cut",
        "overlay": "cramp_zzz",
        "proof_offset": 0.72,
    },
    {
        "id": "SH15",
        "act": "Act 3: Chaos",
        "start_f": 828,
        "end_f": 876,
        "zone": "francis",
        "mode": "afternoon",
        "lens": 24.0,
        "vo_text": "and still finishes fourth!",
        "pause_s": 0.40,
        "transition_out": "whip_right",
        "overlay": "stamp_4th",
        "proof_offset": 0.65,
    },
    {
        "id": "SH16",
        "act": "Act 4: Twist 1",
        "start_f": 876,
        "end_f": 931,
        "zone": "missouri",
        "mode": "afternoon",
        "lens": 35.0,
        "vo_text": "Meanwhile, Fred Lorz quits at mile nine,",
        "pause_s": 0.20,
        "transition_out": "cut",
        "overlay": None,
        "proof_offset": 0.55,
    },
    {
        "id": "SH17",
        "act": "Act 4: Twist 1",
        "start_f": 931,
        "end_f": 991,
        "zone": "missouri",
        "mode": "afternoon",
        "lens": 28.0,
        "vo_text": "rides miles by car, waving at fans!",
        "pause_s": 0.20,
        "transition_out": "cut",
        "overlay": None,
        "proof_offset": 0.52,
    },
    {
        "id": "SH18",
        "act": "Act 4: Twist 1",
        "start_f": 991,
        "end_f": 1051,
        "zone": "split_time_car_podium",
        "mode": "afternoon",
        "lens": 35.0,
        "vo_text": "Car dies—he jogs in first for gold—",
        "pause_s": 0.20,
        "transition_out": "cut",
        "overlay": "camera_flash_poof",
        "proof_offset": 0.62,
    },
    {
        "id": "SH19",
        "act": "Act 4: Twist 1",
        "start_f": 1051,
        "end_f": 1111,
        "zone": "francis",
        "mode": "afternoon",
        "lens": 65.0,
        "vo_text": "till someone yells cheat! 'Just a joke!' Busted!",
        "pause_s": 0.25,
        "transition_out": "whip_down",
        "overlay": "just_a_joke_dq",
        "proof_offset": 0.70,
    },
    {
        "id": "SH20",
        "act": "Act 4: Twist 2",
        "start_f": 1111,
        "end_f": 1171,
        "zone": "missouri",
        "mode": "dramatic_dust",
        "lens": 35.0,
        "vo_text": "Now real leader Thomas Hicks barely stands.",
        "pause_s": 0.20,
        "transition_out": "cut",
        "overlay": None,
        "proof_offset": 0.55,
    },
    {
        "id": "SH21",
        "act": "Act 4: Twist 2",
        "start_f": 1171,
        "end_f": 1243,
        "zone": "missouri",
        "mode": "dramatic_dust",
        "lens": 85.0,
        "vo_text": "No water! Trainers feed him strychnine, raw eggs, and brandy.",
        "pause_s": 0.20,
        "transition_out": "cut",
        "overlay": None,
        "proof_offset": 0.50,
    },
    {
        "id": "SH22",
        "act": "Act 4: Twist 2",
        "start_f": 1243,
        "end_f": 1296,
        "zone": "missouri",
        "mode": "dramatic_dust",
        "lens": 24.0,
        "vo_text": "Ghost-gray and dazed, he begs to stop—",
        "pause_s": 0.20,
        "transition_out": "whip_left",
        "overlay": None,
        "proof_offset": 0.65,
    },
    {
        "id": "SH23",
        "act": "Act 4: Twist 2",
        "start_f": 1296,
        "end_f": 1356,
        "zone": "francis",
        "mode": "afternoon",
        "lens": 35.0,
        "vo_text": "they carry him across, feet shuffling mid-air!",
        "pause_s": 0.25,
        "transition_out": "cut",
        "overlay": None,
        "proof_offset": 0.55,
    },
    {
        "id": "SH24",
        "act": "Act 5: Outro",
        "start_f": 1356,
        "end_f": 1428,
        "zone": "francis",
        "mode": "afternoon",
        "lens": 28.0,
        "vo_text": "Only 14 finished. Hicks took gold in 3:28—",
        "pause_s": 0.20,
        "transition_out": "cut",
        "overlay": "counter_32_14",
        "proof_offset": 0.68,
    },
    {
        "id": "SH25",
        "act": "Act 5: Outro",
        "start_f": 1428,
        "end_f": 1488,
        "zone": "francis",
        "mode": "afternoon",
        "lens": 50.0,
        "vo_text": "the slowest Olympic marathon win ever.",
        "pause_s": 0.25,
        "transition_out": "cut",
        "overlay": "ribbon_slowest_gold",
        "proof_offset": 0.68,
    },
    {
        "id": "SH26",
        "act": "Act 5: Outro",
        "start_f": 1488,
        "end_f": 1560,
        "zone": "francis",
        "mode": "sunset",
        "lens": 24.0,
        "vo_text": "So wild, it forced today's marathon safety rules.",
        "pause_s": 0.45,
        "transition_out": "end",
        "overlay": "stamp_safety_rules",
        "proof_offset": 0.72,
    },
]

SHOT_BY_ID = {s["id"]: s for s in SHOTS}


def get_shot_for_frame(global_f):
    gf = max(0, min(TOTAL_FRAMES - 1, int(global_f)))
    for sh in SHOTS:
        if sh["start_f"] <= gf < sh["end_f"]:
            return sh
    return SHOTS[-1]


def get_scene_unit_for_frame(global_f):
    """Kembalikan render unit (SH01..SH26, kecuali SH18 terbagi SH18_A & SH18_B)."""
    sh = get_shot_for_frame(global_f)
    sid = sh["id"]
    if sid == "SH18":
        return "SH18_A" if global_f < 1015 else "SH18_B"
    return sid


def get_runner_frame_range(runner_id, total_runners=TOTAL_RUNNERS_DEFAULT):
    """Rentang frame global [start_f, end_f) yang dimiliki oleh 1 GitHub runner."""
    rid = int(runner_id)
    tr = max(1, int(total_runners))
    if rid < 0 or rid >= tr:
        raise ValueError(f"runner_id={rid} out of range [0, {tr})")
    base = TOTAL_FRAMES // tr
    rem = TOTAL_FRAMES % tr
    start_f = rid * base + min(rid, rem)
    end_f = start_f + base + (1 if rid < rem else 0)
    return start_f, end_f


def group_frames_by_scene_unit(frame_start, frame_end):
    """
    Kelompokkan rentang [frame_start, frame_end) menjadi daftar berurutan:
        [{"unit": unit_id, "shot": shot_dict, "unit_start": int, "unit_end": int, "frames": [global_f, ...]}, ...]
    SH02 mengembalikan unit="SH02" (nanti renderer menjalankan SH02_L & SH02_R lalu split-screen diagonal).
    """
    buckets = []
    cur = None
    for gf in range(frame_start, frame_end):
        sh = get_shot_for_frame(gf)
        unit = get_scene_unit_for_frame(gf)
        if unit == "SH18_A":
            ust, uen = 991, 1015
        elif unit == "SH18_B":
            ust, uen = 1015, 1051
        else:
            ust, uen = sh["start_f"], sh["end_f"]
        if cur is None or cur["unit"] != unit:
            cur = {"unit": unit, "shot": sh, "unit_start": ust, "unit_end": uen, "frames": []}
            buckets.append(cur)
        cur["frames"].append(gf)
    return buckets


if __name__ == "__main__":
    assert SHOTS[0]["start_f"] == 0
    assert SHOTS[-1]["end_f"] == TOTAL_FRAMES
    for idx in range(len(SHOTS) - 1):
        assert SHOTS[idx]["end_f"] == SHOTS[idx + 1]["start_f"], f"Gap at {SHOTS[idx]['id']}"
    total_check = sum(get_runner_frame_range(i)[1] - get_runner_frame_range(i)[0] for i in range(TOTAL_RUNNERS_DEFAULT))
    assert total_check == TOTAL_FRAMES
    print(f"Timeline verified: {len(SHOTS)} shots, {TOTAL_FRAMES} frames ({TOTAL_FRAMES/FPS:.2f}s), {TOTAL_RUNNERS_DEFAULT} runners x {TOTAL_FRAMES//TOTAL_RUNNERS_DEFAULT} frames.")
