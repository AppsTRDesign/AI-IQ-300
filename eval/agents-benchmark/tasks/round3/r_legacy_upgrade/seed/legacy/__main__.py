from . import Registry, build_info, parse_version, run_jobs

reg = Registry(beta=2, alpha=1)
print("registry:", list(reg), len(reg))
print("newer:", parse_version("1.10.0") > parse_version("1.9.9"))
print("info:", build_info("demo", "2.0.1"))
print("jobs:", run_jobs([1, 2, 3]))
