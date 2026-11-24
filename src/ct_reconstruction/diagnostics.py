"""GUI-independent diagnostics for segmentation and source geometry."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from .models import CTVolume, Segmentation


@dataclass(frozen=True, slots=True)
class SpatialQuality:
    """A small, explainable summary of source-volume sampling quality."""

    slice_spacing_mm: float
    row_spacing_mm: float
    column_spacing_mm: float
    through_plane_anisotropy: float
    is_strongly_anisotropic: bool

    @property
    def warning(self) -> str | None:
        if not self.is_strongly_anisotropic:
            return None
        return (
            "Низкое разрешение между срезами: шаг по Z в "
            f"{self.through_plane_anisotropy:.1f} раза больше минимального "
            "шага в плоскости. Вертикальные ступени и плоские фрагменты "
            "могут быть свойством исходной серии."
        )


@dataclass(frozen=True, slots=True)
class SegmentationStatistics:
    selected_voxels: int
    valid_voxels: int
    selected_fraction: float
    active_slices: int
    total_slices: int


def spatial_quality(
    volume: CTVolume, *, anisotropy_warning_ratio: float = 3.0
) -> SpatialQuality:
    """Measure Z-to-in-plane sampling without confusing it with thickness."""
    if not np.isfinite(anisotropy_warning_ratio) or anisotropy_warning_ratio <= 1:
        raise ValueError("Anisotropy warning ratio must be finite and greater than one")
    dz, dr, dc = volume.geometry.spacing_zyx_mm
    ratio = float(dz / min(dr, dc))
    return SpatialQuality(
        slice_spacing_mm=float(dz),
        row_spacing_mm=float(dr),
        column_spacing_mm=float(dc),
        through_plane_anisotropy=ratio,
        is_strongly_anisotropic=ratio >= anisotropy_warning_ratio,
    )


def segmentation_statistics(
    volume: CTVolume, segmentation: Segmentation
) -> SegmentationStatistics:
    """Return persistent, privacy-safe values useful in the GUI and audit."""
    if segmentation.mask.shape != volume.data_hu.shape:
        raise ValueError("Segmentation shape does not match the CT volume")
    if np.any(segmentation.mask & ~volume.valid_voxels):
        raise ValueError("Segmentation includes invalid or padding voxels")
    selected = int(np.count_nonzero(segmentation.mask))
    valid = int(np.count_nonzero(volume.valid_voxels))
    fraction = selected / valid if valid else 0.0
    active_slices = int(np.count_nonzero(segmentation.mask.any(axis=(1, 2))))
    return SegmentationStatistics(
        selected_voxels=selected,
        valid_voxels=valid,
        selected_fraction=fraction,
        active_slices=active_slices,
        total_slices=int(segmentation.mask.shape[0]),
    )


def mask_overlay_rgb(
    values_hu: NDArray[np.floating],
    mask: NDArray[np.bool_],
    *,
    window_center_hu: float = 40.0,
    window_width_hu: float = 400.0,
    color_rgb: tuple[int, int, int] = (239, 68, 68),
    opacity: float = 0.42,
) -> NDArray[np.uint8]:
    """Create a deterministic CT-window image with a colored mask overlay."""
    values = np.asarray(values_hu, dtype=np.float32)
    selected = np.asarray(mask, dtype=np.bool_)
    if values.ndim != 2 or selected.shape != values.shape:
        raise ValueError("A 2D HU slice and an equally shaped mask are required")
    if not np.isfinite([window_center_hu, window_width_hu]).all() or window_width_hu <= 0:
        raise ValueError("Window width must be positive and finite")
    if not np.isfinite(opacity) or not 0 <= opacity <= 1:
        raise ValueError("Overlay opacity must be between zero and one")
    if len(color_rgb) != 3 or any(component < 0 or component > 255 for component in color_rgb):
        raise ValueError("Overlay color components must be in the 0..255 range")

    low = float(window_center_hu - window_width_hu / 2.0)
    high = float(window_center_hu + window_width_hu / 2.0)
    gray = np.clip((values - low) / (high - low), 0.0, 1.0)
    gray = np.nan_to_num(gray, nan=0.0, posinf=1.0, neginf=0.0)
    base = np.rint(gray[..., None] * 255.0).astype(np.uint8)
    rgb = np.repeat(base, 3, axis=2)
    if selected.any() and opacity:
        color = np.asarray(color_rgb, dtype=np.float32)
        blended = (
            rgb[selected].astype(np.float32) * (1.0 - opacity)
            + color * opacity
        )
        rgb[selected] = np.rint(blended).astype(np.uint8)
    return rgb
