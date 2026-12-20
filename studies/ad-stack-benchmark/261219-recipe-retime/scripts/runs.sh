# run table for 261219-recipe-retime. SCETlib MPH (bench-scetlib-MPH); card/cache/model spec as 261218-timed-fits / 261219-gn-precond.
# label: overlay | wremnants tree | constrained (always 1) | extra rabbit args (appended last: later flags win)
# <R>g = GN cold leg (py4347, bench-wrem-gn = rabbit a8089e5, approximate curvature) capped at N iterations
# <R>x = preconditioned exact leg (py43, bench-wrem = rabbit cc42af6), warm from <R>g's endpoint snapshot (full vector),
#        full-scope spectral precond, gtol 1e-6 / xtol 1e-10 / barrierTol 1e-9 / maxiter 600 (= A'' in 261219-gn-precond)
# X40c = exact cold (E1 settings: MPH + py43, bench-wrem) capped at 40 iterations; X40x = the same exact leg from it
B=/work/submit/lavezzo/alphaS
CEB=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261219_recipe_retime
PREC="--precondition --preconditionParams .* --preconditionBlocks none --preconditionTransform spectral"
declare -A ROVL RWREM RCON REXTRA
for N in 100 150 200; do
  ROVL[R${N}g]=py4347; RWREM[R${N}g]=$B/bench-wrem-gn; RCON[R${N}g]=1
  REXTRA[R${N}g]="--minimizerParamModelCurvature approximate --minimizerMaxiter $N"
  ROVL[R${N}x]=py43; RWREM[R${N}x]=$B/bench-wrem; RCON[R${N}x]=1
  REXTRA[R${N}x]="--externalPostfit $CEB/R${N}g/snapshot_fitresults_R${N}g.hdf5 --minimizerWarmStart auto $PREC"
done
ROVL[X40c]=py43; RWREM[X40c]=$B/bench-wrem; RCON[X40c]=1; REXTRA[X40c]="--minimizerMaxiter 40"
ROVL[X40x]=py43; RWREM[X40x]=$B/bench-wrem; RCON[X40x]=1
REXTRA[X40x]="--externalPostfit $CEB/X40c/snapshot_fitresults_X40c.hdf5 --minimizerWarmStart auto $PREC"
