"""Print the live AD central (gradient_central) of the HQ coordinates for a native card change."""

import configparser, contextlib, io, os, sys, tempfile
from wremnants.postprocessing.scetlib_ad.xsec_backend import configure

card = sys.argv[1]
for key, val in (("bottom_mass_mum_factor", "2.0"), ("bottom_mass_blend_lo", "4.75")):
    c = configparser.ConfigParser(inline_comment_prefixes="#", interpolation=None)
    c.optionxform = str
    c.read(card)
    c["Heavy_quarks"][key] = val
    if key == "bottom_mass_blend_lo":
        c["Heavy_quarks"]["bottom_mass_blend_hi"] = "19.0"
    fd, path = tempfile.mkstemp(
        suffix=".conf", dir=os.path.dirname(os.path.abspath(__file__))
    )
    os.close(fd)
    with open(path, "w") as f:
        c.write(f)
    with contextlib.redirect_stdout(io.StringIO()):
        _, s = configure(path, 2)
    sing = s.sub_pieces()[0]
    nm = list(sing.gradient_param_names())
    cen = list(sing.gradient_central())
    hq = sing.heavy_quark()
    print(
        key,
        val,
        {n: v for n, v in zip(nm, cen) if n.startswith("hq_")},
        "hq.mum_factor",
        hq.mum_factor,
        "blend",
        hq.blend_qT_lo(),
        hq.blend_qT_hi(),
    )
    os.remove(path)
