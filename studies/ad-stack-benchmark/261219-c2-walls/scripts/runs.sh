# run table for 261219-c2-walls. All on SCETlib MPH (bench-scetlib-MPH), card/cache as 261218-timed-fits.
# Both = 261219-gn-convergence's C runs (CE/CG: no constraints, trust-krylov, cold full-scope spectral preconditioner,
# rabbit defaults earlyStopping 20 / maxRestarts -1, lattice tau=8) PLUS the NP C^2 soft wall (NPDampingWall margin=0,
# same tau=8, = fitterAD.sh --wall), with the union row given its C^2 scale (local commit, see LOGBOOK).
# label: overlay | wremnants tree (tree + c2 commit) | extra rabbit args
B=/work/submit/lavezzo/alphaS
declare -A ROVL RWREM REXTRA
# D-exact: E1's stack (bench-wrem 12f56654 + 480b7c75, rabbit main cc42af60, MPH + py43)
ROVL[Dexact]=py43;   RWREM[Dexact]=$B/bench-wrem-c2;    REXTRA[Dexact]="--minimizerMaxiter 600"
# D-GN: G3's stack (bench-wrem-gn de06f7cd + 4c4c7ba5, rabbit a8089e5 = main + #244/#251/#250, MPH + py4347), GN curvature
ROVL[DGN]=py4347;    RWREM[DGN]=$B/bench-wrem-gn-c2;    REXTRA[DGN]="--minimizerParamModelCurvature approximate --minimizerMaxiter 600"
