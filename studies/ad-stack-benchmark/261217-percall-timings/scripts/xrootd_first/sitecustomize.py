# Environment workaround (no code change): in wmassdevrolling v69, loading XRootD's python extension AFTER TensorFlow
# segfaults in XrdTlsContext's static initialisation (it binds to TF's BoringSSL CRYPTO_* symbols). LatticeCSTerm's
# default data path lazily imports wremnants.production.datasets.dataset_tools, which does `import XRootD.client`,
# after rabbit has loaded TF. Importing XRootD first, at interpreter start, avoids it. Put this directory on PYTHONPATH.
try:
    import XRootD.client  # noqa: F401
except Exception:
    pass
