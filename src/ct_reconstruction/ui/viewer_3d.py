"""VTK/PyVista widget for binary volume and triangulated surface display."""

from __future__ import annotations

import os
import numpy as np
import pyvista as pv
from PySide6.QtWidgets import QFrame, QVBoxLayout
from pyvistaqt import QtInteractor

from ..models import CTVolume, Mesh, Segmentation
from ..surface import to_pyvista


class Viewer3D(QFrame):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        # MSAA and volume-shading framebuffer paths are unstable on some
        # Windows OpenGL drivers (duplicated actors/black volume captures).
        # A deterministic non-MSAA interactor is preferable for this viewer.
        self.plotter = QtInteractor(self, multi_samples=0)
        layout.addWidget(self.plotter.interactor)
        self.plotter.set_background("#0f172a")
        self.plotter.add_axes()
        self.current_mode = "empty"
        self._headless = os.environ.get("QT_QPA_PLATFORM", "").lower() == "offscreen"
        if not self._headless:
            # FXAA does not use the unstable multisample framebuffer path.
            self.plotter.enable_anti_aliasing("fxaa")
        # VTK volume shading renders nearly black on the Windows driver used
        # for the verified configuration.  Keep it opt-in; surface rendering
        # remains the reliable lit presentation mode.
        self.volume_shading = False
        self.volume_linear_interpolation = True
        self.surface_edges = False
        self._last_data = None

    def clear(self) -> None:
        self.plotter.clear()
        self.plotter.add_axes()
        self.current_mode = "empty"

    def show_mask(self, volume: CTVolume, segmentation: Segmentation) -> None:
        nz, ny, nx = segmentation.mask.shape
        dz, dr, dc = volume.geometry.spacing_zyx_mm
        grid = pv.ImageData(
            dimensions=(nx, ny, nz),
            spacing=(dc, dr, dz),
            origin=tuple(float(v) for v in volume.geometry.origin_lps_mm),
            direction_matrix=volume.geometry.direction_xyz,
        )
        grid.point_data["mask"] = segmentation.mask.ravel(order="C").astype(np.uint8)
        self._last_data = grid
        if self._headless:
            self.current_mode = "mask"
            return
        self.plotter.clear()
        actor = self.plotter.add_volume(
            grid,
            scalars="mask",
            opacity=[0.0, 0.72],
            cmap=["#0f172a", "#f8fafc"],
            clim=(0, 1),
            shade=self.volume_shading,
            ambient=0.25,
            diffuse=0.75,
            specular=0.18,
            specular_power=18.0,
            opacity_unit_distance=min(dz, dr, dc),
            show_scalar_bar=False,
        )
        actor.prop.interpolation_type = (
            "linear" if self.volume_linear_interpolation else "nearest"
        )
        self.plotter.add_axes()
        self.reset_camera_view()
        self.current_mode = "mask"

    def show_mesh(self, mesh: Mesh) -> None:
        poly = to_pyvista(mesh)
        self._last_data = poly
        if self._headless:
            self.current_mode = "mesh"
            return
        self.plotter.clear()
        self.plotter.add_mesh(
            poly,
            color="#f1d6a4",
            smooth_shading=True,
            split_sharp_edges=False,
            show_edges=self.surface_edges,
            edge_color="#6b7280",
            line_width=0.35,
            ambient=0.22,
            diffuse=0.78,
            specular=0.28,
            specular_power=28.0,
        )
        self.plotter.add_axes()
        self.reset_camera_view()
        self.current_mode = "mesh"

    def reset_camera_view(self) -> None:
        if self._headless:
            return
        self.plotter.view_isometric()
        self.plotter.reset_camera()
        self.plotter.camera.zoom(1.12)
        self.plotter.reset_camera_clipping_range()
        self.plotter.render()

    def close_viewer(self) -> None:
        self.plotter.close()
