# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

# DRAFT (nicht eingereicht). Siehe NOTES.md fuer offene Punkte.

from spack_repo.builtin.build_systems.python import PythonPackage

from spack.package import *


class PyHwsSampler(PythonPackage):
    """Python bindings (module ``HardwareSampling``) and the ``hws`` command line
    interface of the hws hardware sampling library: measure power, energy, clocks,
    memory and temperatures of CPUs and NVIDIA/AMD/Intel GPUs while a program runs.
    """

    homepage = "https://github.com/SC-SGS/hardware_sampling"
    pypi = "hws-sampler/hws_sampler-1.2.0.tar.gz"
    git = "https://github.com/SC-SGS/hardware_sampling.git"

    # TODO: GitHub-Handle(s) der Maintainer eintragen
    maintainers("TODO-github-handle")

    license("MIT", checked_by="TODO-github-handle")

    version("main", branch="main")
    # TODO: 1.3.0 (CLI `hws`) nach PyPI-Release ergaenzen: spack checksum py-hws-sampler 1.3.0
    version("1.2.0", sha256="e81d35af0ec137bdc67c844d4823227f7f205ce2e139309d8704ae925343c921")

    # Variants mirror `hws`. The sdist builds its own copy of libhws inside the wheel
    # (scikit-build-core), so this package does not link against the `hws` package.
    variant("cpu", default=True, description="Sample CPUs (lscpu, free, turbostat)")
    variant("cuda", default=False, description="Sample NVIDIA GPUs via NVML (CUDA toolkit)")
    variant("rocm", default=False, description="Sample AMD GPUs via ROCm SMI")
    variant("level_zero", default=False, description="Sample Intel GPUs via Level Zero")
    variant("mpi", default=True, description="Enable MPI support")
    variant(
        "sampling_interval",
        default="100",
        values=lambda x: x.isdigit() and int(x) > 0,
        multi=False,
        description="Sampling interval in milliseconds (HWS_SAMPLING_INTERVAL)",
    )
    variant("error_checks", default=False, description="Extra sanity checks in the sampling loop")

    conflicts("platform=darwin", msg="hws only supports Linux")
    conflicts("platform=windows", msg="hws only supports Linux")

    depends_on("cxx", type="build")
    depends_on("python@3.8:", type=("build", "link", "run"))
    depends_on("cmake@3.22:", type="build")
    depends_on("ninja", type="build")
    # The bindings link with -flto=auto; gcc's lto-wrapper then runs the *system* make, which
    # cannot parse Spack's fifo jobserver before make 4.4 ("invalid --jobserver-auth string").
    depends_on("gmake@4.4:", type="build")
    depends_on("py-scikit-build-core", type="build")
    depends_on("py-pybind11@2.13.1:", type=("build", "link"))
    depends_on("fmt@11.0.2:11")
    depends_on("py-pyyaml@5.1:", type=("build", "run"))

    # pyproject.toml lists mpi4py>=4 unconditionally (build-system.requires and dependencies),
    # also for ~mpi. With ~mpi it is installed but unused.
    depends_on("py-mpi4py@4:", type=("build", "run"))
    depends_on("mpi", when="+mpi")

    depends_on("cuda", when="+cuda")
    depends_on("rocm-smi-lib", when="+rocm")
    depends_on("hip", when="+rocm")
    depends_on("oneapi-level-zero", when="+level_zero")

    # subprocess.h: see hws/package.py; FetchContent source dir is passed via config settings.
    resource(
        name="subprocess",
        git="https://github.com/sheredom/subprocess.h.git",
        commit="b6e1611d430e3019c423d2af26bb162e7ed5c3ae",
        placement="subprocess-src",
        when="+cpu",
    )

    def config_settings(self, spec, prefix):
        def on_off(name):
            return "ON" if spec.satisfies(f"+{name}") else "OFF"

        d = {
            "cmake.define.HWS_ENABLE_CPU_SAMPLING": on_off("cpu"),
            "cmake.define.HWS_ENABLE_GPU_NVIDIA_SAMPLING": on_off("cuda"),
            "cmake.define.HWS_ENABLE_GPU_AMD_SAMPLING": on_off("rocm"),
            "cmake.define.HWS_ENABLE_GPU_INTEL_SAMPLING": on_off("level_zero"),
            "cmake.define.HWS_ENABLE_MPI_SUPPORT": on_off("mpi"),
            "cmake.define.HWS_ENABLE_ERROR_CHECKS": on_off("error_checks"),
            "cmake.define.HWS_SAMPLING_INTERVAL": spec.variants["sampling_interval"].value,
        }
        if spec.satisfies("+cpu"):
            d["cmake.define.FETCHCONTENT_SOURCE_DIR_SUBPROCESS"] = join_path(
                self.stage.source_path, "subprocess-src"
            )
        if spec.satisfies("+cuda"):
            d["cmake.define.CUDAToolkit_ROOT"] = spec["cuda"].prefix
        if spec.satisfies("+level_zero"):
            d["cmake.define.LEVEL_ZERO_ROOT"] = spec["oneapi-level-zero"].prefix
        return d

    # TODO(1.3.0): add a test running `hws --help` / `hws info` once released.
    def test_import(self):
        """import HardwareSampling"""
        python("-c", "import HardwareSampling")
