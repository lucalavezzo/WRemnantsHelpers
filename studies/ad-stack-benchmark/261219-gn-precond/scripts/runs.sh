# run table for 261219-gn-precond. SCETlib MPH (bench-scetlib-MPH), card/cache as 261218-timed-fits / 261219-gn-convergence.
# label: overlay | wremnants tree | constrained (always 1 here) | extra rabbit args (appended last: later flags win)
B=/work/submit/lavezzo/alphaS
CEB=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS
G3RES=$CEB/261218_timed_fits/G3/snapshot_fitresults_G3.hdf5
G200RES=$CEB/261219_gn_precond/G200/snapshot_fitresults_G200.hdf5
PREC="--precondition --preconditionParams .* --preconditionBlocks none --preconditionTransform spectral"
declare -A ROVL RWREM RCON REXTRA
# Ap = test A (261219-gn-convergence) + full-scope spectral preconditioning; same tolerances (gtol 1e-6, xtol 1e-10)
ROVL[Ap]=py43;   RWREM[Ap]=$B/bench-wrem;    RCON[Ap]=1; REXTRA[Ap]="--externalPostfit $G3RES --minimizerWarmStart auto $PREC"
# G200 = G3 cold (GN, approximate curvature), minimisation only, capped at 200 iterations
ROVL[G200]=py4347; RWREM[G200]=$B/bench-wrem-gn; RCON[G200]=1; REXTRA[G200]="--minimizerParamModelCurvature approximate --minimizerMaxiter 200"
# App = A'' exact leg: Ap's settings warm from G200's endpoint
ROVL[App]=py43;  RWREM[App]=$B/bench-wrem;   RCON[App]=1; REXTRA[App]="--externalPostfit $G200RES --minimizerWarmStart auto $PREC"
