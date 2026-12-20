#!/usr/bin/env python3
# -------------------------------------------------------------------------------
# Copyright (C) 2026  SCETlib Collaboration
#
# This file is part of SCETlib. SCETlib is distributed under the terms of the
# GNU General Public License version 3 supplemented with academic attribution
# terms. See the LICENSE.md file that comes with this distribution for details.
#
# Description:
#    TensorFlow interface to the resummed qT cross section with derivatives
#    from clad (see doc/autodiff-design.md).
#
#    ScetlibXsecTF wraps a configured scetlib_qT.DrellYan and a fixed set of
#    (Q, Y, qT) points (spectrum) or (Q, Y, qT) bins (cross section
#    integrated over all three variables) as a TensorFlow-differentiable
#    function of the physics parameter vector (alpha_s(mZ), nonperturbative
#    parameters, theory nuisance parameters -- see
#    DrellYan.gradient_param_names()).
#
#    First derivatives are exact (single clad reverse-mode sweep). Second
#    derivatives (Hessians and Hessian-vector products, available through
#    nested tf.GradientTape or the direct hessian()/hvp() methods) are exact
#    as well when the extension reports hessian_is_exact() (clad
#    reverse-over-forward second-order kernel); otherwise they fall back to
#    central finite differences of the exact gradient (~1e-6 relative). Both
#    second-order tape routes work: nested tf.GradientTape and
#    tf.autodiff.ForwardAccumulator over a tf.GradientTape (hessp).
#    Third and higher derivatives are not provided -- a third derivative in
#    the parameters comes back as NaN rather than as a partial answer.
#
#    Example:
#        sigma = ScetlibXsecTF(dy, points)          # points: (N, 3) = (Q, Y, qT)
#        # or:  ScetlibXsecTF(dy, bins=bins)        # bins: (N, 6) bin edges
#        params = tf.Variable(sigma.central)
#        with tf.GradientTape() as t2:
#            with tf.GradientTape() as t1:
#                loss = tf.reduce_sum(weights * sigma(params))
#            grad = t1.gradient(loss, params)       # exact
#        hess_row = t2.jacobian(grad, params)       # exact (or FD fallback)
# -------------------------------------------------------------------------------

import contextlib

import numpy as np
import tensorflow as tf

import scetlib_cache


# TensorFlow's forward accumulator differentiates an op by transposing its
# registered backward function twice. tf.py_function's own gradient is just
# another opaque py_function, so there is nothing for that transpose to work
# with and the accumulator hands back a rank-0 tangent, which then fails to
# broadcast against the real (N,) one:
#
#   ValueError: Shapes must be equal rank, but are 0 and 1 ... AddN[N=2]
#   (tangents, gradient_tape/gradient_tape/Neg) with input shapes: [], [4]
#
# tf.custom_gradient does not stop recording while it traces its forward body,
# so the accumulator sees that raw EagerPyFunc before it ever reaches the
# custom record and the bad tangent poisons everything downstream. Keep the
# py_function hops off the tape set entirely: the custom_gradient records below
# supply every derivative, so the EagerPyFunc edges were only ever shadowed.
try:
    from tensorflow.python.eager import record as _tf_record

    _stop_recording = _tf_record.stop_recording
except (ImportError, AttributeError):  # pragma: no cover - older TF
    try:
        from tensorflow.python.eager import tape as _tf_tape

        _stop_recording = _tf_tape.stop_recording
    except (ImportError, AttributeError):
        # Falling back leaves reverse mode exact and forward-over-reverse
        # broken, which is what this file did before the hop was hidden.
        _stop_recording = contextlib.nullcontext


# Is a SECOND derivative still possible? _g's forward body runs while the
# first-order gradient is being taken; if an OUTER tape is recording and
# watching p, something can still ask for a second derivative, and if nothing
# is, nothing can. That is exactly the information needed to decide whether to
# pay for a Hessian, and it is available at the moment the decision must be
# made -- including at tf.function TRACE time, so each traced function bakes in
# the right form (rabbit traces loss_val_grad and loss_val_grad_hess
# separately).
try:
    _should_record_backprop = _tf_record.should_record_backprop
except (NameError, AttributeError):  # pragma: no cover - older TF
    _should_record_backprop = None


def _second_order_possible(p):
    if _should_record_backprop is None:
        return False
    try:
        return bool(_should_record_backprop((p,)))
    except Exception:  # pragma: no cover - private API
        return False


def _py_call(fn, args, shape):
    """tf.py_function(fn, args) with a static shape, hidden from the tapes."""
    with _stop_recording():
        out = tf.py_function(fn, args, Tout=tf.float64)
    out.set_shape(shape)
    return out


class _XsecTFBase:
    """The TensorFlow plumbing, shared by every scetlib cross-section wrapper.

    Subclasses supply the numbers -- values_and_jacobian(p), hvp(p, v),
    hessian(p), plus n_points/n_params -- and inherit a function that is
    differentiable to second order. Callers never write a custom_gradient:
    nested tf.GradientTape works, because the backward pass is itself a
    custom_gradient op whose own gradient is the Hessian contraction.

    There are three custom_gradient levels, not two, so that BOTH second-order
    routes work -- reverse-over-reverse (nested tf.GradientTape) and
    forward-over-reverse (tf.autodiff.ForwardAccumulator over a
    tf.GradientTape, which scipy-style Newton-CG minimisers use for hessp):

        __call__ -> _f(p)          value,           backward _grad  = _vjp
        _vjp     -> _g(p, u)       u^T J,           backward _grad2 = _vjp_bwd
        _vjp_bwd -> _h(p, u, w)    (u^T H w, J w),  backward _grad3

    The accumulator gets the JVP of an op by transposing its backward function,
    so it needs the backward of the backward -- level three. That costs no
    third derivatives: u^T H w and J w are both LINEAR in w, so differentiating
    them again just contracts the same H and J with the incoming cotangent.
    Only the third level's p slot would need a genuine third derivative; it is
    poisoned with NaN rather than left to produce a partial answer (see
    _vjp_bwd), so third order fails loudly and second order is untouched.
    """

    # memo for _hvp_memo, as a class attribute so that a subclass needs no
    # __init__ cooperation. An immutable tuple, rebound rather than mutated on
    # write, so the class-level default is never shared state.
    _hvp_memo_entries = ()

    # Run-time switch for the second derivatives the TAPE sees. False: every
    # second-order payload below takes sigma's own Hessian as zero, so a loss
    # Hessian (or HVP) taken through this function drops sum_n u_n H_n and
    # keeps the rest -- J^T (d2L/dsigma2) J and whatever the caller does
    # downstream in TF. Values and first derivatives are untouched, and so are
    # the plain-numpy hessian() and hvp(). A minimiser can use it to skip the
    # second-order sweeps while the gradient stays exact.
    #
    # Read inside the py_function payloads, i.e. at RUN time: already-traced
    # functions follow it without a retrace (hoist_second_order, by contrast,
    # is read at trace time). It sits ABOVE the memo: a disabled call neither
    # reads nor writes _hvp_memo, so zeros are never memoised and the next
    # enabled call at the same point is exact. Class attribute so that a
    # subclass needs no __init__ cooperation; set it on an instance, or use
    # second_order(), which restores the previous value on exit.
    second_order_enabled = True

    @contextlib.contextmanager
    def second_order(self, enabled):
        """Context manager: set second_order_enabled on this instance, restore
        the previous value on exit (re-entrant, exception-safe)."""
        prev = self.second_order_enabled
        self.second_order_enabled = bool(enabled)
        try:
            yield self
        finally:
            self.second_order_enabled = prev

    # ------------------------------------------------------------------ #
    # TensorFlow interface                                                #
    # ------------------------------------------------------------------ #

    def __call__(self, params):
        """sigma(params) as a (N,) float64 tensor, differentiable to second
        order with respect to params."""
        params = tf.convert_to_tensor(params, dtype=tf.float64)

        @tf.custom_gradient
        def _f(p):
            vals = _py_call(self._vals_py, [p], (self.n_points,))

            def _grad(u, variables=None):
                out = self._vjp(p, u)
                if variables:
                    return out, [None] * len(variables)
                return out

            return vals, _grad

        return _f(params)

    # Hoist the second-order matrices out of the per-seed loop when a second
    # derivative is actually coming. Set False to force the per-seed path.
    hoist_second_order = True

    # differentiable vector-Jacobian product: u (N,) -> u^T dsigma/dp (P,)
    def _vjp(self, p, u):
        @tf.custom_gradient
        def _g(p_, u_):
            vjp = _py_call(self._vjp_py, [p_, u_], (self.n_params,))

            # Both second-order outputs are LINEAR in the seed w:
            #   dp = (u^T H) w        du = J w
            # so if u^T H and J are handed to TF as tensors, the backward pass
            # becomes a pure matvec -- and the py_function producing them
            # depends only on p and u, which do not vary over the seeds. That
            # takes tape.jacobian(grad, x) from ONE SECOND-ORDER CALL PER FIT
            # PARAMETER to one Hessian build, independent of len(x).
            #
            # Why here and not inside the backward: a py_function placed in the
            # backward lands inside pfor's fallback while_loop body and is
            # executed per seed. pfor does not hoist it even when its inputs
            # are loop-invariant -- measured, 81 executions at len(x) = 80 --
            # because it cannot convert EagerPyFunc and wraps the whole
            # backward in the loop. In the FORWARD body the op sits outside the
            # loop, so it runs once.
            #
            # Gated, because TF does NOT prune the unused op on a
            # gradient-only call: ungated this costs a Hessian build on every
            # gradient the minimiser takes, which is ~4x on the fit loop.
            hoist = (
                self.hoist_second_order
                and self._hessian_matrix_available()
                and _second_order_possible(p_)
            )
            if hoist:
                uh = _py_call(self._uh_py, [p_, u_], (self.n_params, self.n_params))
                jac = _py_call(self._jac_py, [p_], (self.n_points, self.n_params))

            def _grad2(w, variables=None):
                if hoist:
                    # TF differentiates these natively, so the third
                    # custom_gradient level is not needed on this path: the
                    # forward accumulator's transpose of a matvec gives
                    # u^T H t_p + t_u^T J, which is the tangent it wants.
                    out = (tf.linalg.matvec(uh, w), tf.linalg.matvec(jac, w))
                else:
                    out = self._vjp_bwd(p_, u_, w)
                if variables:
                    return out, [None] * len(variables)
                return out

            return vjp, _grad2

        return _g(p, u)

    def _hessian_matrix_available(self):
        """Whether hessian(p) is the cheap way to get second derivatives.

        False by default: a subclass with only a matrix-free HVP must not be
        pushed into forming the whole Hessian, which would cost P sweeps.
        """
        return False

    # The backward pass of _vjp, itself differentiable so that the forward
    # accumulator can transpose it. Returns the cotangents of _g's two inputs:
    #
    #   dp = d(u^T J)/dp^T w = sum_n u_n H_n w      (the Hessian contraction)
    #   du = d(u^T J)/du^T w = J w                  (exact, linear)
    def _vjp_bwd(self, p, u, w):
        @tf.custom_gradient
        def _h(p_, u_, w_):
            dp = _py_call(self._uhvp_py, [p_, u_, w_], (self.n_params,))
            du = _py_call(self._jvp_py, [p_, w_], (self.n_points,))

            def _grad3(a, b, variables=None):
                # Both outputs are linear in w_, so their derivatives are the
                # same H and J contracted with the incoming cotangents:
                #   d/dw [a.(u^T H w) + b.(J w)] = u^T H a + b^T J
                #   d/du [a.(u^T H w)]           = (H w) a
                # H's symmetry is what lets the first one reuse _uhvp_py.
                dw = _py_call(self._uhvp_vjp_py, [p_, u_, a, b], (self.n_params,))
                du_ = _py_call(self._hvp_dot_py, [p_, w_, a], (self.n_points,))
                # The p slot is a third derivative, which no backend here
                # provides. Poison it: returning None instead would leave TF
                # summing the remaining paths (u_ depends on p through the
                # reverse pass), so a third-order caller would get a partial
                # answer that looks like a real number. Nothing in either
                # second-order route consumes this slot -- the accumulator
                # transposes only the w slot and discards the rest, and nested
                # tapes never reach the third level -- so the NaN cannot reach
                # a value, gradient, HVP or Hessian. Verified in
                # stage0/test_tf_second_order.py, which checks both routes
                # against an analytic Hessian and asserts the NaN shows up
                # only at third order.
                out = (tf.fill(tf.shape(p_), tf.constant(np.nan, tf.float64)), du_, dw)
                if variables:
                    return out, [None] * len(variables)
                return out

            return (dp, du), _grad3

        return _h(p, u, w)

    # ------------------------------------------------------------------ #
    # py_function payloads                                                #
    # ------------------------------------------------------------------ #

    def _vals_py(self, p):
        vals, _ = self.values_and_jacobian(p.numpy())
        return vals

    def _vjp_py(self, p, u):
        _, grads = self.values_and_jacobian(p.numpy())
        return u.numpy() @ grads

    def _jvp_py(self, p, w):
        _, grads = self.values_and_jacobian(p.numpy())
        return grads @ w.numpy()

    def _uhvp_py(self, p, u, w):
        return u.numpy() @ self._tape_hvp(p.numpy(), w.numpy())

    def _uhvp_vjp_py(self, p, u, a, b):
        pp = p.numpy()
        _, grads = self.values_and_jacobian(pp)
        return u.numpy() @ self._tape_hvp(pp, a.numpy()) + b.numpy() @ grads

    def _hvp_dot_py(self, p, w, a):
        return self._tape_hvp(p.numpy(), w.numpy()) @ a.numpy()

    def _uh_py(self, p, u):
        """u^T H, shape (P, P) -- the whole second-order dependence on p that
        a seed can contract with, reduced once instead of per seed."""
        if not self.second_order_enabled:
            return np.zeros((self.n_params, self.n_params), dtype=np.float64)
        return np.einsum("n,nij->ij", u.numpy(), self.hessian(p.numpy()))

    def _tape_hvp(self, p, v):
        """H v for the tape's payloads: _hvp_memo(p, v), or zeros without
        touching the memo while second_order_enabled is False."""
        if not self.second_order_enabled:
            return np.zeros((self.n_points, self.n_params), dtype=np.float64)
        return self._hvp_memo(p, v)

    def _jac_py(self, p):
        _, grads = self.values_and_jacobian(p.numpy())
        return grads

    def _hvp_memo(self, p, v):
        """hvp(p, v) behind a memo of the directions asked at the current p.

        Two patterns repeat a direction at a fixed p, and each costs a full
        backend sweep without the memo:

        * Forward-over-reverse asks for H v twice per hessp in each of two
          directions, and it ALTERNATES between them -- the observed order is
          (w, aid, w, aid), w being the tangent and aid the forwardprop aid _h
          is evaluated at. The aid is ones_like and so identical on every
          call. With the memo fwdrev costs 2 sweeps cold and 1 per hessp in
          steady state, the same as revrev (counts pinned in
          stage0/test_tf_second_order.py).

        * A dense Hessian, tape.jacobian(grad, x), sends one direction per
          parameter this calculation depends on. Those directions depend only
          on x, not on the function being differentiated, so a second dense
          Hessian at the same x -- another loss built on the same sigma(p) --
          asks for exactly the same ones and is served without a sweep.

        Entries are kept for ONE p: a miss at a new p drops the others, since
        a minimiser does not come back to a point. At most n_params + 2
        entries are held (the directions of one dense Hessian, plus the
        tangent and aid of a hessp), least recently used dropped first, so the
        memory is bounded at (n_params + 2) arrays of shape (N, P) however
        many directions an inner loop walks.

        Does nothing in hvp_mode="hessian", where hvp() is already a
        contraction against a cached Hessian.
        """
        if not v.any():
            # The tape path's own guard, so it does not depend on every
            # subclass remembering one -- and this is where the redundant
            # directions actually arrive from tape.jacobian. H . 0 = 0
            # exactly; NaN falls through because .any() is True for NaN. Full
            # note, and the 3721-sweep measurement, in
            # ScetlibCachedXsecTF.hvp.
            return np.zeros((self.n_points, self.n_params), dtype=np.float64)
        pkey = p.tobytes()
        key = (pkey, v.tobytes())
        entries = self._hvp_memo_entries
        for i, entry in enumerate(entries):
            if entry[0] == key:
                if i:  # promote: least-recently-USED
                    self._hvp_memo_entries = (entry,) + entries[:i] + entries[i + 1 :]
                return entry[1]
        val = self.hvp(p, v)
        keep = tuple(e for e in entries if e[0][0] == pkey)
        self._hvp_memo_entries = ((key, val),) + keep[: self.n_params + 1]
        return val


class ScetlibXsecTF(_XsecTFBase):
    """The resummed singular qT cross section as a TF-differentiable function
    of the scetlib gradient parameters, for a fixed set of (Q, Y, qT) points
    (the differential spectrum) or of (Q, Y, qT) bins (integrated over all
    three variables).
    """

    def __init__(self, dy, points=None, hessian_eps=1e-4, bins=None, hvp_mode="direct"):
        """
        Args:
           dy: a configured scetlib_qT.DrellYan (resummed singular, spectrum
               scale setting; see DrellYan.gradient()).
           points: array-like of shape (N, 3) with columns (Q, Y, qT); the
               function returns the spectrum dsigma/dqT at these points.
           bins: array-like of shape (N, 6) with columns
               (Q_lo, Q_hi, Y_lo, Y_hi, qT_lo, qT_hi); the function returns
               the cross section integrated over these bins. Exactly one of
               points and bins must be given.
           hessian_eps: step scale for the finite differences of the exact
               gradient used for second derivatives when the extension does
               not provide exact ones (ignored when
               scetlib_qT.DrellYan.hessian_is_exact() is True).
           hvp_mode: how Hessian-vector products (the backward pass of the
               gradient, e.g. through nested tf.GradientTape) are computed
               with the exact backend:
               "direct"  - matrix-free reverse-over-forward sweep per HVP
                           (roughly gradient cost; no Hessian materialized);
               "hessian" - materialize the full Hessian once per parameter
                           point, cache it, and contract.

                           The break-even is NOT "many more than P HVPs", as this
                           said until it was measured: the Hessian is assembled
                           from all P rows in ONE traversal, so the shared
                           traversal dominates and the marginal cost per row is
                           small. Measured on the cached rules at P = 53, 4 bins:
                           hvp 0.830 s, full Hessian 2.236 s, contraction 6 us.
                           That puts the break-even at about THREE HVPs per
                           parameter point, so anything iterating at fixed x --
                           every Hessian-free minimiser's inner loop -- should use
                           "hessian".
        """
        if (points is None) == (bins is None):
            raise ValueError("exactly one of points and bins must be given")
        if hvp_mode not in ("direct", "hessian"):
            raise ValueError("hvp_mode must be 'direct' or 'hessian'")
        self._hvp_mode = hvp_mode

        self._dy = dy
        self._binned = bins is not None
        if self._binned:
            self._points = np.ascontiguousarray(np.atleast_2d(bins), dtype=np.float64)
            if self._points.ndim != 2 or self._points.shape[1] != 6:
                raise ValueError(
                    "bins must have shape (N, 6): columns "
                    "(Q_lo, Q_hi, Y_lo, Y_hi, qT_lo, qT_hi)"
                )
        else:
            self._points = np.ascontiguousarray(np.atleast_2d(points), dtype=np.float64)
            if self._points.ndim != 2 or self._points.shape[1] != 3:
                raise ValueError("points must have shape (N, 3): columns (Q, Y, qT)")
        self._eps = float(hessian_eps)

        self.param_names = list(dy.gradient_param_names())
        self.n_params = len(self.param_names)
        self.n_points = self._points.shape[0]
        self.central = np.asarray(dy.gradient_central(), dtype=np.float64)

        # single-entry caches of the last (values, gradients) and Hessian
        # evaluations
        self._cache_key = None
        self._cache = None
        self._hess_cache_key = None
        self._hess_cache = None

    # ------------------------------------------------------------------ #
    # plain numpy access (no TF)                                          #
    # ------------------------------------------------------------------ #

    def values_and_jacobian(self, params):
        """Returns (values (N,), jacobian (N, P)) at parameter vector params."""
        p = np.ascontiguousarray(params, dtype=np.float64)
        key = p.tobytes()
        if self._cache_key != key:
            if self._binned:
                vals, grads = self._dy.sigma_binned_batch(self._points, p)
            else:
                vals, grads = self._dy.sigma_batch(self._points, p)
            self._cache_key = key
            self._cache = (np.asarray(vals), np.asarray(grads))
        return self._cache

    def _hessian_matrix_available(self):
        return self._hvp_mode == "hessian" and self._dy.hessian_is_exact()

    def hvp(self, params, v):
        """Hessian-vector products H(sigma_n) . v, shape (N, P).

        A zero direction is answered without touching the backend; see the
        note in ScetlibCachedXsecTF.hvp.
        """
        p = np.ascontiguousarray(params, dtype=np.float64)
        vv = np.ascontiguousarray(v, dtype=np.float64)
        if not vv.any():
            return np.zeros((self.n_points, self.n_params), dtype=np.float64)
        if self._hvp_mode == "hessian" and self._dy.hessian_is_exact():
            # materialize the Hessian once per parameter point and contract;
            # the cache makes repeated HVPs at the same parameters (e.g. rows
            # of a Hessian through nested tapes) cheap
            return self.hessian(p) @ vv
        if self._binned:
            return np.asarray(self._dy.hvp_binned_batch(self._points, p, vv, self._eps))
        return np.asarray(self._dy.hvp_batch(self._points, p, vv, self._eps))

    def hessian(self, params):
        """Full Hessians of sigma_n, shape (N, P, P)."""
        p = np.ascontiguousarray(params, dtype=np.float64)
        key = p.tobytes()
        if self._hess_cache_key != key:
            if self._binned:
                hess = self._dy.hessian_binned_batch(self._points, p, self._eps)
            else:
                hess = self._dy.hessian_batch(self._points, p, self._eps)
            self._hess_cache_key = key
            self._hess_cache = np.asarray(hess)
        return self._hess_cache


class ScetlibGammaNuTF(_XsecTFBase):
    """The resummed rapidity anomalous dimension gamma_nu(bT_i, mu0(bT_i), mu)
    at fixed points, as a TF-differentiable function of the SAME parameter
    vector the cross-section wrappers take (DrellYan.gradient_param_names()).

    Built on DrellYan.gamma_nu_points, i.e. on ad::gamma_nu_resummed -- the
    function the cross section's kernel calls -- so a likelihood term built on
    it (the lattice Collins-Soper kernel) moves with alpha_s, the CS-kernel TNPs
    and the CS NP parameters exactly as the replayed cross section does, with
    the same coefficients, running and NP model. SCETlib normalisation: the CS
    kernel gamma_zeta is HALF of the returned value.

    Value, gradient and the full Hessian come from ONE C++ call (clad, exact):
    the Hessian is (N, P, P) with N ~ 20 and costs milliseconds, so it is
    always materialized and the hoisted-Hessian second-order path is used.

    Example:
        gz = ScetlibGammaNuTF(sing, bT_gev, mu=2.0)   # sing: the resummed piece
        zeta = 0.5 * gz(p_full)                      # (N,), differentiable
    """

    def __init__(self, sing, bT, mu=2.0, massless_hq=False):
        """
        Args:
           sing: the resummed DrellYan piece (the one carrying the bin rules in
               a cached setup; its first loaded rule is what the coefficient
               snapshot is checked against, see snapshot_status).
           bT: (N,) points in GeV^-1.
           mu: evaluation scale in GeV.
           massless_hq: with heavy-quark mass effects in the CS kernel,
               gamma_nu_points is refused (it would return only the massless
               part); True asks for that massless part on purpose. No effect
               with heavy quarks off.
        """
        self._sing = sing
        self._bT = np.ascontiguousarray(np.atleast_1d(bT), dtype=np.float64)
        if self._bT.ndim != 1 or not np.all(self._bT > 0):
            raise ValueError("bT must be a 1-d array of positive values (GeV^-1)")
        self.mu = float(mu)
        self.massless_hq = bool(massless_hq)
        self.param_names = list(sing.gradient_param_names())
        self.n_params = len(self.param_names)
        self.n_points = self._bT.shape[0]
        self.central = np.asarray(sing.gradient_central(), dtype=np.float64)
        # checked here so a mismatch (or a refused configuration) raises at
        # construction: the snapshot (see snapshot_status), then one point for
        # the configuration refusals (heavy quarks, b*)
        self.snapshot_status
        self._sing.gamma_nu_points(
            self._bT[:1],
            self.mu,
            self.central,
            0,
            pert=False,
            massless_hq=self.massless_hq,
        )
        self._key = None
        self._res = None

    @property
    def snapshot_status(self):
        """1 = coefficients bitwise equal to the loaded rules'; 0 = no rules
        loaded (live calculation). Raises on a mismatch. Re-checked on every
        read: the C++ side retakes its snapshot when the rules change."""
        return int(self._sing.gamma_nu_snapshot_status())

    def _eval(self, params):
        # TF asks for the value, the gradient and the Hessian from separate ops
        # at the same p, so one C++ call is cached. The key is everything the
        # result depends on: p, the evaluation settings (mu, massless_hq; bT
        # is fixed at construction) and the calculation's snapshot revision,
        # which changes whenever its rules or its configuration do.
        # gamma_nu_revision() also re-checks the snapshot against the loaded
        # rules, so a cache hit is refused exactly where a fresh call would be.
        p = np.ascontiguousarray(params, dtype=np.float64)
        key = (
            p.tobytes(),
            self.mu,
            self.massless_hq,
            int(self._sing.gamma_nu_revision()),
        )
        if self._key != key:
            r = self._sing.gamma_nu_points(
                self._bT, self.mu, p, 2, pert=False, massless_hq=self.massless_hq
            )
            self._res = tuple(
                np.asarray(r[k], dtype=np.float64) for k in ("value", "grad", "hess")
            )
            self._key = key
        return self._res

    def values_and_jacobian(self, params):
        """(values (N,), jacobian (N, P))."""
        v, g, _ = self._eval(params)
        return v, g

    def values_jacobian_hessian(self, params):
        """(values (N,), jacobian (N, P), Hessians (N, P, P)) from one call."""
        v, g, h = self._eval(params)
        return v, g, h

    def value_pert(self, params):
        """The same points with the NP model off (diagnostics)."""
        p = np.ascontiguousarray(params, dtype=np.float64)
        r = self._sing.gamma_nu_points(
            self._bT, self.mu, p, 0, massless_hq=self.massless_hq
        )
        return np.asarray(r["value_pert"], dtype=np.float64)

    def hessian(self, params):
        """Full Hessians, shape (N, P, P)."""
        return self._eval(params)[2]

    def hvp(self, params, v):
        """H(gamma_nu_n) . v, shape (N, P): a contraction of the cached Hessian."""
        vv = np.ascontiguousarray(v, dtype=np.float64)
        if not vv.any():
            return np.zeros((self.n_points, self.n_params), dtype=np.float64)
        return np.einsum("nij,j->ni", self.hessian(params), vv)

    def _hessian_matrix_available(self):
        return True

    def _hvp_memo(self, p, v):
        """hvp(p, v) with no memo of its own (the per-seed second-order path,
        hoist_second_order = False). hvp() contracts the Hessian cached by
        _eval, whose key follows mu, massless_hq and the snapshot revision; the
        base class's (p, v) memo does not, and returned a stale H v after mu
        changed at the same p and v."""
        return self.hvp(p, v)


class ScetlibCachedXsecTF(_XsecTFBase):
    """The MATCHED cross section replayed from a prepared cache, as a
    TF-differentiable function of the same parameter vector as ScetlibXsecTF.

    The matched total is exactly sing + nons, and each piece is replayed rather
    than recomputed: compressed bin rules for the resummed piece, the frozen
    fixed-order grid for the nonsingular one. That is ~17x cheaper per call than
    evaluating live, which is what makes it usable as a fit inner loop.

    The pieces take DIFFERENT parameter vectors -- the nonsingular one depends
    on a subset, in practice alphas alone -- so its columns are matched up by
    NAME and its derivatives added into the corresponding entries.

    Requires rules built (or loaded) on sing and the fixed-order cache loaded on
    nons; the rules are LOCAL to the anchor they were built at, so accuracy away
    from it is the caller's to check.

    Example:
        sigma = ScetlibCachedXsecTF(sing, nons, bins=bins)
        p = tf.Variable(sigma.central)
        with tf.GradientTape() as t2:
            with tf.GradientTape() as t1:
                total = tf.reduce_sum(sigma(p))
            g = t1.gradient(total, p)      # exact
            row = g[0]
        curvature = t2.gradient(row, p)    # exact
    """

    def __init__(
        self,
        sing,
        nons,
        bins,
        hessian_eps=1e-4,
        n_eig=0,
        has_as=False,
        hvp_mode="direct",
    ):
        # NB n_eig is IGNORED for the parameter vector -- the coefficients are
        # registered on the calculation itself (set_pdf_eig_params) and so
        # arrive through gradient_param_names(). It is still accepted, and
        # persisted, because save/load carries it and a mismatch against the
        # names is worth catching.
        """
        Args:
           sing: the resummed sub-piece, with bin rules built or loaded.
           nons: the nonsingular fixed-order sub-piece, with its cache loaded.
           bins: (N, 6) bin edges; must be the bins the rules were built for.
           hvp_mode: "direct" (the default) runs a matrix-free sweep for every
               HVP; "hessian" materializes the full Hessian once per parameter
               point and contracts.

               "hessian" pays off from about three HVPs at one point: the
               Hessian costs only ~2.7 HVPs here -- it comes from all P rows in
               ONE traversal -- and contracting then costs 6 us against
               0.830 s, so an inner loop of N iterations goes from
               N x 0.830 s to 2.236 s + N x 6 us. "direct" is better when a
               single HVP per point is taken, where materializing is 2.7x the
               work for no reuse.
           hessian_eps: finite-difference step for the fixed-order piece's
               second derivatives, if it does not provide exact ones.
        """
        if hvp_mode not in ("direct", "hessian"):
            raise ValueError("hvp_mode must be 'direct' or 'hessian'")
        self._hvp_mode = hvp_mode
        self._hess_cache_key = None
        self._hess_cache = None
        self._sing = sing
        self._nons = nons
        self._points = np.ascontiguousarray(np.atleast_2d(bins), dtype=np.float64)
        if self._points.ndim != 2 or self._points.shape[1] != 6:
            raise ValueError(
                "bins must have shape (N, 6): columns "
                "(Q_lo, Q_hi, Y_lo, Y_hi, qT_lo, qT_hi)"
            )
        self._eps = float(hessian_eps)

        self._phys_names = list(sing.gradient_param_names())
        # PDF eigenvector coefficients, if variations were built. They are
        # differentiable directions like any other -- exact at c = 0, +-1 by
        # construction, interpolating in between -- so they simply extend the
        # parameter vector, which is then [physics..., c...].
        # The extension exposes no accessor for either, so they are carried by
        # the caller and persisted in the cache file. has_as says whether an
        # alphaS-varied PDF pair was built: its contribution lives in the PDF
        # batch evaluation, so it is only applied on that route -- with no
        # eigenvectors and no flag, alphas would silently revert to a partial
        # derivative at fixed PDF.
        # There is no has_muf any more. scale_kappa_F is still in the
        # parameter list, but it now rides the muF POLYNOMIAL rather than a
        # member pair: build_pdf_variations dropped muf_lo/muf_hi, and rules v9
        # dropped the per-member muF fields. A cache that declares a pair is
        # refused on load rather than half-understood.
        # The coefficients are ORDINARY parameters now: the kernel interpolates
        # the member convolutions from them, so they are already in
        # gradient_param_names() and there is nothing to concatenate.
        self.param_names = list(self._phys_names)
        self.n_eig = sum(1 for n in self.param_names if n.startswith("pdf_eig"))
        # n_phys: everything that is not an eigenvector coefficient. The list
        # order is [physics..., pdf_eig...], so display/slicing code can use
        # names[:n_phys] / values[n_phys:] directly.
        self.n_phys = len(self.param_names) - self.n_eig
        if n_eig and int(n_eig) != self.n_eig:
            raise ValueError(
                f"n_eig={int(n_eig)} but the calculation exposes {self.n_eig} "
                "eigenvector coefficients. Call set_pdf_eig_params(n) on the "
                "resummed piece BEFORE building the rules."
            )
        # NB no _eig_cols any more. The coefficients are ordinary parameters on
        # BOTH pieces, so they arrive through gradient_param_names() and are
        # mapped by _cols like every other column.
        self.has_as = bool(has_as)

        self.n_params = len(self.param_names)
        self.n_points = self._points.shape[0]
        self.central = np.asarray(sing.gradient_central(), dtype=np.float64)

        # Same map scetlib_cache.save_cache checks, from the same helper, so
        # a cache cannot be written for a pairing this class would reject.
        _, self._cols = scetlib_cache.param_columns(sing, nons)
        self._block = (slice(None),) + np.ix_(self._cols, self._cols)

        # Does the resummed rule ALREADY carry the fixed-order piece?
        #
        # Since the fixed order moved into the rule (rule.fo_w), the three
        # sigma_binned_rule_* replays return the MATCHED cross section, not the
        # resummed piece: measured against the matched driver, the rule alone
        # agrees to 8.2e-15 in every bin. Adding the nonsingular on top of it --
        # which is what this class did unconditionally, and which was right
        # before that change -- double-counts it. The error is the nonsingular
        # fraction, so it grows with qT and flips sign with it: -4.5% at
        # qT 20-33, +13.6% in [44,100]. Against the production corrections that
        # showed up as alphaS at 1.9e-02 where the other route gives 3.4e-05,
        # and it is the "sing sub-piece IS matched" trap in
        # doc/matched-production-revalidation section 6.
        #
        # The per-member replay this replaced (sigma_binned_rule_pdf_batch,
        # since removed) did NOT carry the fixed order, which is why that route
        # stayed accurate while this one did not: both were being fed the same
        # unconditional addition.
        #
        # Detected from the rule itself, not from a flag a caller has to set, so
        # a cache built either way comes out right with nothing to remember.
        try:
            b0 = self._points[0]
            self._rule_is_matched = (
                len(sing.rule_fo_weights(b0[0], b0[1], b0[2], b0[3], b0[4], b0[5])) > 0
            )
        except Exception:
            self._rule_is_matched = False

        self._cache_key = None
        self._cache = None

    # ------------------------------------------------------------------ #
    # plain numpy access (no TF)                                          #
    # ------------------------------------------------------------------ #

    def values_and_jacobian(self, params):
        """Returns (values (N,), jacobian (N, P)) at parameter vector params."""
        x = np.ascontiguousarray(params, dtype=np.float64)
        key = x.tobytes()
        if self._cache_key != key:
            # One call. The resummed rule carries the member interpolation on
            # the clad tape, so value and every derivative come out together
            # and there is no coefficient vector to pass separately.
            res = self._sing.sigma_binned_rule_batch(self._points, x)
            vals = np.array(res["value"], dtype=np.float64)
            jac = np.array(res["grad"], dtype=np.float64)
            # The fixed-order piece is on the tape too now: its muF membership
            # weight and its member polynomial are inside the differentiated
            # kernel, so it takes the SAME kind of vector the resummed piece
            # does -- coefficients included -- and returns columns that map
            # straight back by name. No p/c split, no block reassembly.
            if self._rule_is_matched:
                pass  # already in the rule -- see _rule_is_matched
            elif self.n_eig or self.has_as:
                # order=1: this path reads only value and grad, and the FO
                # member Hessian is a full P x P clad second-order sweep over a
                # kernel carrying the group rows and the bilinear form.
                rn = self._nons.fo_binned_pdf_batch(
                    self._points, x[self._cols], None, 1
                )
                vals += np.asarray(rn["value"], dtype=np.float64)
                jac[:, self._cols] += np.asarray(rn["grad"], dtype=np.float64)
            else:
                vn, jn = self._nons.sigma_binned_batch(self._points, x[self._cols])
                vals += np.asarray(vn)
                jac[:, self._cols] += np.asarray(jn)
            self._cache_key = key
            self._cache = (vals, jac)
        return self._cache

    def values_jacobian_hessian(self, params):
        """(values, jacobian, Hessians) from ONE rule traversal.

        For a caller that wants all three at the same point -- a Newton or
        Hessian-free step -- this is cheaper than values_and_jacobian() plus
        hessian(), which each pay their own traversal, and that traversal is
        the bulk of either. Measured at P = 53, 4 bins: val+grad 0.796 s and
        hessian 2.246 s separately (3.042 s) against 2.240 s combined, a 1.36x
        saving, with all three outputs BITWISE identical to the separate calls.

        Both caches are populated, so a later values_and_jacobian() or
        hessian() at the same point is free.

        Deliberately a separate method rather than folded into
        values_and_jacobian(): that one is also called where no Hessian is
        wanted -- every line-search trial -- and computing one there would cost
        2.8x for nothing. Only the caller knows which it needs.
        """
        x = np.ascontiguousarray(params, dtype=np.float64)
        key = x.tobytes()
        if self._cache_key == key and self._hess_cache_key == key:
            return self._cache[0], self._cache[1], self._hess_cache
        r = self._sing.sigma_grad_hess_binned_rule_batch(self._points, x)
        vals = np.array(r["value"], dtype=np.float64)
        jac = np.array(r["grad"], dtype=np.float64)
        H = np.array(r["hess"], dtype=np.float64)
        # Same fixed-order handling as values_and_jacobian() and hessian(), but
        # fo_binned_pdf_batch returns value, grad and hess together, so this is
        # one call where those two make two.
        if self._rule_is_matched:
            pass
        elif self.n_eig or self.has_as:
            rn = self._nons.fo_binned_pdf_batch(self._points, x[self._cols])
            vals += np.asarray(rn["value"], dtype=np.float64)
            jac[:, self._cols] += np.asarray(rn["grad"], dtype=np.float64)
            H[self._block] += np.asarray(rn["hess"], dtype=np.float64)
        else:
            vn, jn = self._nons.sigma_binned_batch(self._points, x[self._cols])
            vals += np.asarray(vn)
            jac[:, self._cols] += np.asarray(jn)
        self._cache_key = key
        self._cache = (vals, jac)
        self._hess_cache_key = key
        self._hess_cache = H
        return vals, jac, H

    def _hessian_matrix_available(self):
        return self._hvp_mode == "hessian"

    def hessian(self, params):
        """Full Hessians of sigma_n, shape (N, P, P).

        Every block -- including the eigenvector c_e c_f off-diagonal, which
        was identically zero while the members were combined outside the
        kernel -- comes from clad: node_value now contains the interpolation,
        so nothing here is assembled by hand.
        """
        # Consult and populate the same cache hvp() and values_jacobian_hessian()
        # use. Without this a Hessian computed by one of them was recomputed here,
        # which is 2.25 s at P = 53 for a value already in hand.
        x = np.ascontiguousarray(params, dtype=np.float64)
        key = x.tobytes()
        if self._hess_cache_key == key:
            return self._hess_cache
        H = np.array(
            self._sing.hessian_binned_rule_batch(self._points, x), dtype=np.float64
        )
        # Same call as the value and gradient use, and the same block mapping:
        # the fixed-order Hessian is complete -- kappa_R, kappa_F, the
        # eigenvector c_e c_f block and every mixed term -- rather than the
        # lone d2/d(alphaS)2 the old truncated path supplied.
        if not self._rule_is_matched:
            H[self._block] += np.asarray(
                self._nons.fo_binned_pdf_batch(self._points, x[self._cols])["hess"],
                dtype=np.float64,
            )
        self._hess_cache_key = key
        self._hess_cache = H
        return H

    def hvp(self, params, v):
        """Hessian-vector products H(sigma_n) . v, shape (N, P).

        The DEFAULT, hvp_mode="direct", is matrix-free: one reverse-over-forward
        sweep per site, so O(P) rather than the O(n_eig^2) the old hessian(p) @ v
        fallback cost once the coefficients were included in the parameter
        vector. With hvp_mode="hessian" the Hessian is built once per parameter
        point and cached, and this is a contraction.

        Which to use is a MEASURED crossover, not a preference. Production path,
        4 bins, P = 53, 2026-09-19:

            full Hessian at a new x   3.428 s
            direct C++ hvp            0.135 s
            crossover                 ~25 HVPs per point on H/D, ~31 once the
                                      outer step and the contraction count

        so direct wins for any minimiser taking fewer than ~30 inner iterations
        per outer step, which is the normal case. It was the other way round
        before the member-row muF fit cache: that cut the direct HVP 27x and the
        Hessian only 3.9x, moving the crossover from ~3.7 to ~25. Re-measure
        with stage0/bench_fit_iterations.py (the BREAK block) before assuming
        either way.
        """
        x = np.ascontiguousarray(params, dtype=np.float64)
        vv = np.ascontiguousarray(v, dtype=np.float64)
        if not vv.any():
            # H . 0 = 0 exactly, so this is the ANSWER and not an
            # approximation, and it costs one O(P) scan against a C++ sweep.
            # It matters because a profile-likelihood fitter's covariance step
            # differentiates its WHOLE fit vector -- tape.jacobian(grad, x) --
            # and tf.py_function has no pfor vectorization rule, so pfor falls
            # back to a while_loop over len(x) rows. Only the handful of
            # directions this calculation depends on carry a nonzero seed; the
            # rest are the card's experimental nuisances, for which H . v is
            # identically zero.
            #
            # Measured upstream on a 3673-nuisance reco card (len(x) = 3720,
            # 47 of them this calculation's own): len(x) + 1 = 3721 sweeps, of
            # which 3673 -- the nuisance count to the unit -- carry a zero
            # direction. 7260 s -> 49 s, postfit parameters bitwise identical
            # across 3720 of 3720.
            #
            # A NaN seed deliberately FALLS THROUGH to the real call rather
            # than being masked as zeros: .any() is True for NaN, so a
            # numerical problem stays visible instead of becoming a
            # clean-looking block of zeros.
            return np.zeros((self.n_points, self.n_params), dtype=np.float64)
        if self._hvp_mode == "hessian":
            # One traversal per PARAMETER POINT, not per direction. hessian()
            # already folds in the fixed-order block, so this returns here
            # rather than falling through -- otherwise that block would be
            # added twice. Agreement with the matrix-free path: 5.4e-12.
            key = x.tobytes()
            if self._hess_cache_key != key:
                self._hess_cache = self.hessian(x)
                self._hess_cache_key = key
            return np.einsum("nij,j->ni", self._hess_cache, vv)
        out = np.array(
            self._sing.hvp_binned_rule_batch(self._points, x, vv), dtype=np.float64
        )
        # The fixed-order piece has no matrix-free route of its own; its Hessian
        # is small (one block, np x np) and exact, so contract it directly.
        if not self._rule_is_matched:
            Hn = np.asarray(
                self._nons.fo_binned_pdf_batch(self._points, x[self._cols])["hess"],
                dtype=np.float64,
            )
            out[:, self._cols] += np.einsum("nij,j->ni", Hn, vv[self._cols])
        return out

    # ------------------------------------------------------------------ #
    # persistence: everything in ONE file                                 #
    # ------------------------------------------------------------------ #

    # Version of the container layout, not of the blobs inside it -- those
    # carry their own magic and are checked by the C++ loaders. Defined by
    # scetlib_cache, which is what actually writes the file.
    _FORMAT = scetlib_cache.FORMAT

    def save(self, path, setup=None):
        """Writes the whole cache -- rules, frozen fixed-order grid, bins,
        anchor and parameter names -- to a single .npz.

        The file is written by :func:`scetlib_cache.save_cache`, which needs no
        TensorFlow, so a cache BUILD does not have to import this module at
        all. See there for the layout and why the parts are kept together.
        """
        scetlib_cache.save_cache(
            self._sing,
            self._nons,
            self._points,
            path,
            n_eig=self.n_eig,
            has_as=self.has_as,
            setup=setup,
        )

    @classmethod
    def load(cls, path, sing=None, nons=None, hessian_eps=1e-4, hvp_mode="direct"):
        """Reconstructs a ScetlibCachedXsecTF from a file written by save().

        The pieces must come from a calculation configured the same way; the
        C++ loaders check their own fingerprints and refuse a mismatch.
        """
        d = scetlib_cache.read_cache(path)
        if "wk_metadata" in d:
            raise ValueError(
                "Live-PDF weight caches require load_pdf_independent_cache; "
                "the frozen TensorFlow loader cannot update their PDFs"
            )
        # SELF-CONFIGURING. With no pieces supplied, rebuild the calculation
        # from the recipe the cache carries -- config, variations file and the
        # selected variation, all by VALUE -- so a consumer needs nothing but
        # the path. Reproducing the build script's setup by hand was not only
        # tedious, it was a silent correctness risk: a mismatch that the rule
        # fingerprint happens not to cover would load and give wrong answers.
        _sigma = None
        if sing is None or nons is None:
            _sigma, sing, nons = scetlib_cache.rebuild_calculation(d)
        # A pre-polynomial cache that declares a muF member pair cannot be
        # interpreted by this build: the members are not in the rules any more
        # (v9 dropped their fields) and kappa_F now rides the polynomial. Refuse
        # it, as merge_bin_caches does, rather than replay it as if the pair
        # were there.
        if "has_muf" in d and bool(int(d["has_muf"])):
            raise ValueError(
                f"{path} declares a muF member pair, which no longer exists -- "
                "kappa_F rides the muF polynomial. Rebuild the cache."
            )
        # The cache tells us how many eigenvector coefficients the rules'
        # parameter vector carries; register them before loading the bytes,
        # whose configuration fingerprint covers the full parameter NAMES.
        # Skipping this made load() refuse every membered cache unless the
        # caller had already called set_pdf_eig_params itself.
        n_eig = int(d["n_eig"])
        if n_eig and not any(
            str(n).startswith("pdf_eig") for n in sing.gradient_param_names()
        ):
            sing.set_pdf_eig_params(n_eig)
            nons.set_pdf_eig_params(n_eig)
        sing.load_bin_rules_bytes(d["rules"].tobytes())
        nons.load_fo_cache_bytes(d["fo"].tobytes())
        self = cls(
            sing,
            nons,
            bins=d["bins"],
            hessian_eps=hessian_eps,
            n_eig=int(d["n_eig"]),
            has_as=bool(int(d["has_as"])) if "has_as" in d else False,
            hvp_mode=hvp_mode,
        )
        # the eigenvector coefficients are anchored at zero by construction
        self.anchor = np.array(d["anchor"], dtype=np.float64)
        # keep the rebuilt calculation alive: the sub-pieces do not own it
        if _sigma is not None:
            self._sigma = _sigma
        stored = [str(x) for x in d["names"]]
        if stored != self.param_names:
            raise ValueError(
                "the cached rules were built for a different "
                f"parameter set:\n  cached:  {stored}\n"
                f"  current: {self.param_names}"
            )
        return self
