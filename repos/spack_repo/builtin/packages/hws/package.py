# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

# DRAFT (nicht eingereicht). Siehe NOTES.md fuer offene Punkte.

from spack_repo.builtin.build_systems.cmake import CMakePackage

from spack.package import *


class Hws(CMakePackage):
    """hws (Hardware Sampling): C++17 library that samples hardware metrics
    (clock frequencies, power draw, energy, memory usage, temperatures, ...) of
    CPUs and NVIDIA (NVML), AMD (ROCm SMI) and Intel (Level Zero) GPUs, and
    optionally of whole nodes (Cray/HPE pm_counters), also across MPI ranks.

    This package builds only the C++ library. The Python bindings and the
    ``hws`` command line interface are provided by ``py-hws-sampler``.
    """

    homepage = "https://github.com/SC-SGS/hardware_sampling"
    url = "https://github.com/SC-SGS/hardware_sampling/archive/refs/tags/v1.2.0.tar.gz"
    git = "https://github.com/SC-SGS/hardware_sampling.git"

    # TODO: GitHub-Handle(s) der Maintainer eintragen (muessen echte GitHub-Konten sein)
    maintainers("TODO-github-handle")

    license("MIT", checked_by="TODO-github-handle")

    version("main", branch="main")
    version("develop", branch="develop")
    # TODO: 1.3.0 (enthaelt das CLI) erst nach dem Release ergaenzen; sha256 dann aus dem
    #       Tarball berechnen (spack checksum hws 1.3.0), nichts raten.
    version("1.2.0", sha256="38ebc56ad1cefff8f96bd836c601f4c0d15a2a47d0f80b86c030c656371f5754")

    # ---- Backends -------------------------------------------------------------------------
    # CPU sampling needs lscpu/free/turbostat only at *runtime*; the CMake logic merely probes
    # for them (see NOTES.md: it even runs `sudo -n turbostat` at configure time).
    variant("cpu", default=True, description="Sample CPUs (lscpu, free, turbostat)")
    variant("cuda", default=False, description="Sample NVIDIA GPUs via NVML (CUDA toolkit)")
    variant("rocm", default=False, description="Sample AMD GPUs via ROCm SMI")
    variant("level_zero", default=False, description="Sample Intel GPUs via Level Zero")
    variant("mpi", default=True, description="Enable MPI support (per-rank / whole-node sampling)")

    # ---- Build options --------------------------------------------------------------------
    variant(
        "sampling_interval",
        default="100",
        values=lambda x: x.isdigit() and int(x) > 0,
        multi=False,
        description="Sampling interval in milliseconds (HWS_SAMPLING_INTERVAL)",
    )
    variant(
        "error_checks",
        default=False,
        description="Extra sanity checks in the sampling loop (can skew small intervals)",
    )
    variant("doc", default=False, description="Build the Doxygen documentation")

    # Linux only (lscpu, /sys, turbostat, NVML/ROCm SMI/Level Zero backends)
    conflicts("platform=darwin", msg="hws only supports Linux")
    conflicts("platform=windows", msg="hws only supports Linux")

    depends_on("cxx", type="build")
    depends_on("cmake@3.22:", type="build")

    # CMakeLists.txt: find_package(fmt 11.0.2); fmt's version file is SameMajorVersion, so a
    # fmt@12 would be rejected and CMake would silently fall back to FetchContent (network).
    depends_on("fmt@11.0.2:11")

    depends_on("mpi", when="+mpi")
    depends_on("cuda", when="+cuda")
    depends_on("rocm-smi-lib", when="+rocm")
    depends_on("hip", when="+rocm")  # src/hws/gpu_amd: find_package(HIP REQUIRED)
    depends_on("oneapi-level-zero", when="+level_zero")
    depends_on("doxygen", type="build", when="+doc")
    depends_on("graphviz", type="build", when="+doc")

    # src/hws/cpu/CMakeLists.txt fetches subprocess.h from GitHub (FetchContent) unless found.
    # Vendor it as a resource so the build works without network access on the build node.
    # Commit is the one pinned in src/hws/cpu/CMakeLists.txt (HWS_subprocess_VERSION).
    resource(
        name="subprocess",
        git="https://github.com/sheredom/subprocess.h.git",
        commit="b6e1611d430e3019c423d2af26bb162e7ed5c3ae",
        placement="subprocess-src",
        when="+cpu",
    )

    def cmake_args(self):
        # Always pass ON/OFF (never AUTO) so the result is determined by the spec, not by what
        # happens to be on the build node. ON makes CMake fail if the dependency is not found.
        def on_off(name):
            return "ON" if self.spec.satisfies(f"+{name}") else "OFF"

        args = [
            self.define("HWS_ENABLE_CPU_SAMPLING", on_off("cpu")),
            self.define("HWS_ENABLE_GPU_NVIDIA_SAMPLING", on_off("cuda")),
            self.define("HWS_ENABLE_GPU_AMD_SAMPLING", on_off("rocm")),
            self.define("HWS_ENABLE_GPU_INTEL_SAMPLING", on_off("level_zero")),
            self.define("HWS_ENABLE_MPI_SUPPORT", on_off("mpi")),
            self.define("HWS_ENABLE_PYTHON_BINDINGS", False),  # -> py-hws-sampler
            self.define_from_variant("HWS_SAMPLING_INTERVAL", "sampling_interval"),
            self.define_from_variant("HWS_ENABLE_ERROR_CHECKS", "error_checks"),
            self.define_from_variant("HWS_ENABLE_DOCUMENTATION", "doc"),
            self.define("HWS_ENABLE_TESTING", self.run_tests),
        ]
        if self.spec.satisfies("+cpu"):
            args.append(
                self.define(
                    "FETCHCONTENT_SOURCE_DIR_SUBPROCESS",
                    join_path(self.stage.source_path, "subprocess-src"),
                )
            )
        if self.spec.satisfies("+cuda"):
            args.append(self.define("CUDAToolkit_ROOT", self.spec["cuda"].prefix))
        if self.spec.satisfies("+level_zero"):
            args.append(self.define("LEVEL_ZERO_ROOT", self.spec["oneapi-level-zero"].prefix))
        return args

    @property
    def libs(self):
        return find_libraries("libhws", root=self.prefix, shared=True, recursive=True)
