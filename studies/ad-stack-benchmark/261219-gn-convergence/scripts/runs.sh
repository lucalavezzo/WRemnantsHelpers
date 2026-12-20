# run table for 261219-gn-convergence. All on SCETlib MPH (bench-scetlib-MPH), card/cache as 261218-timed-fits.
# label: overlay | wremnants tree | constrained (1=NPDomainConstraints trust-constr as fitterAD --constraints; 0=no constraints, trust-krylov) | extra rabbit args
B=/work/submit/lavezzo/alphaS
G3RES=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261218_timed_fits/G3/snapshot_fitresults_G3.hdf5
declare -A ROVL RWREM RCON REXTRA
# A: exact (E1 stack MPH+py43, rabbit main cc42af60), warm from G3's endpoint full vector
ROVL[A]=py43;   RWREM[A]=$B/bench-wrem;    RCON[A]=1; REXTRA[A]="--externalPostfit $G3RES --minimizerWarmStart auto"
# B1/B2: G3 cold with a smaller initial barrier
ROVL[B1]=py4347; RWREM[B1]=$B/bench-wrem-gn; RCON[B1]=1; REXTRA[B1]="--minimizerParamModelCurvature approximate --minimizerInitialBarrier 1e-3"
ROVL[B2]=py4347; RWREM[B2]=$B/bench-wrem-gn; RCON[B2]=1; REXTRA[B2]="--minimizerParamModelCurvature approximate --minimizerInitialBarrier 1e-4"
# C: no constraints, no wall (lattice kept), trust-krylov = fitterAD's non-constraints main call (cold full-scope spectral
#    preconditioner, rabbit defaults earlyStopping 20 / maxRestarts -1) + a maxiter safety cap
ROVL[CG]=py4347; RWREM[CG]=$B/bench-wrem-gn; RCON[CG]=0; REXTRA[CG]="--minimizerParamModelCurvature approximate --minimizerMaxiter 1500"
ROVL[CE]=py43;   RWREM[CE]=$B/bench-wrem;    RCON[CE]=0; REXTRA[CE]="--minimizerMaxiter 600"
