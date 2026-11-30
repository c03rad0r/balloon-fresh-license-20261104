import pcbnew

board = "tracker/hardware/hub_board_v11_stage1.kicad_pcb"
b = pcbnew.LoadBoard(board)
refs = {str(f.GetReference()) for f in b.GetFootprints()}
print("v11 footprints:", len(refs))
for r in ("J_W1", "J_W2", "J_W3", "J_W4", "U_CUT2", "U_CUT4", "D_BP3", "D_HUB1"):
    print("  %-9s %s" % (r, "present" if r in refs else "ABSENT in v11"))
