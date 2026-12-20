# variant table (261216-bench-builds Result §1; study Decisions 2026-12-16/18)
# label: scetlib tree | overlay | wremnants tree | gn | node-0 GB needed before start
B=/work/submit/lavezzo/alphaS
declare -A VSL VOVL VWREM VGN VMEM
VSL[G1]=$B/bench-scetlib-F;   VOVL[G1]=py4347; VWREM[G1]=$B/bench-wrem-gn; VGN[G1]=1; VMEM[G1]=230
VSL[G2]=$B/bench-scetlib-M;   VOVL[G2]=py4347; VWREM[G2]=$B/bench-wrem-gn; VGN[G2]=1; VMEM[G2]=100
VSL[G3]=$B/bench-scetlib-MPH; VOVL[G3]=py4347; VWREM[G3]=$B/bench-wrem-gn; VGN[G3]=1; VMEM[G3]=100
VSL[E1]=$B/bench-scetlib-MPH; VOVL[E1]=py43;   VWREM[E1]=$B/bench-wrem;    VGN[E1]=0; VMEM[E1]=100
VSL[E0]=$B/bench-scetlib-F;   VOVL[E0]=none;   VWREM[E0]=$B/bench-wrem;    VGN[E0]=0; VMEM[E0]=230
