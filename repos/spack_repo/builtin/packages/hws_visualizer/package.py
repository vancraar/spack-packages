# Copyright Spack Project Developers. See COPYRIGHT file for details.
#
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

# DRAFT (nicht eingereicht). Siehe NOTES-hws-visualizer.md fuer offene Punkte.

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


class HwsVisualizer(Package):
    """hws Visualizer: single-file Python tool (``hws-report``) that converts the YAML
    output of the hws hardware sampling library into a self-contained interactive HTML
    report with one Plotly time-series chart per metric."""

    homepage = "https://github.com/SC-SGS/hws_visualizer"
    git = "https://github.com/SC-SGS/hws_visualizer.git"

    maintainers("vancraar", "TimThuering")

    license("MIT", checked_by="vancraar")

    version("main", branch="main")
    # Upstream has no tags/releases yet. Pin the commit of the last push (22.10.2026) until a
    # release exists; replace by a tagged version before submitting (see notes).
    version("2026.10.22", commit="f66f31c963ee7d9a580717964d1ad1dfcdeed4a5")

    # The visualizer itself only reads hws YAML files. The hws sampler (Python bindings and the
    # `hws` CLI, package py-hws-sampler) is pulled in by default so that `hws run ...` and
    # `hws-report` are available together. GPU/MPI options are chosen on py-hws-sampler, e.g.
    # `spack install hws-visualizer ^py-hws-sampler +cuda`.
    variant("hws", default=True, description="Also install the hws sampler (py-hws-sampler)")

    # README: Python 3.12+, plotly >= 6.8.0, PyYAML >= 6.0.3
    depends_on("python@3.12:", type=("build", "run"))
    depends_on("py-plotly@6.8:", type=("build", "run"))
    depends_on("py-pyyaml@6.0.3:", type=("build", "run"))
    depends_on("py-hws-sampler", type="run", when="+hws")

    def install(self, spec, prefix):
        # The script looks for default_views.yaml next to its own (unresolved) path, so both
        # files go into share/ and a small wrapper in bin/ starts the script from there.
        share = join_path(prefix.share, "hws-visualizer")
        mkdirp(share)
        install("hws-report.py", share)
        install("default_views.yaml", share)
        mkdirp(prefix.bin)
        wrapper = join_path(prefix.bin, "hws-report")
        with open(wrapper, "w") as f:
            f.write("#!/bin/sh\n")
            f.write(f'exec {spec["python"].command.path} {share}/hws-report.py "$@"\n')
        set_executable(wrapper)

    def test_help(self):
        """hws-report --help runs"""
        hws_report = Executable(self.prefix.bin.join("hws-report"))
        hws_report("--help")
