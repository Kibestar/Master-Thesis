N_tracks = 71  # Number of tracks in the sensor design (has to be odd)
w_track = 0.05  # Width of the tracks in mm
W_active = 18  # Width of the active area in mm


def calc_clearance(n_tracks: int) -> float:
    if n_tracks <= 1:
        raise ValueError("N_tracks must be greater than 1 to compute clearance.")
    return (W_active - n_tracks * w_track) / (n_tracks - 1)


clearance = calc_clearance(N_tracks)

if clearance < 0.05:
    print(
        f"Warning: Clearance between tracks is negative ({clearance:.4f} mm). "
        "Please check the sensor design parameters."
    )
    # Search downward for the largest odd N_tracks < N_tracks with non-negative clearance
    start = N_tracks - 2 if N_tracks % 2 == 1 else N_tracks - 1
    found = False
    for candidate in range(start, 1, -2):
        candidate_clearance = calc_clearance(candidate)
        if candidate_clearance >= 0.05:
            print(f"Largest smaller odd number of tracks with positive clearance: {candidate}")
            print(f"Clearance between tracks: {candidate_clearance:.4f} mm")
            found = True
            break
    if not found:
        print("No odd number of tracks > 1 fits within W_active with non-negative clearance.")
else:
    print(f"Clearance between tracks: {clearance:.4f} mm, with N_tracks = {N_tracks}")