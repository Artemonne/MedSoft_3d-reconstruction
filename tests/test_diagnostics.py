from __future__ import annotations

import numpy as np
import pytest

from ct_reconstruction.diagnostics import (
    mask_overlay_rgb,
    segmentation_statistics,
    spatial_quality,
)
from ct_reconstruction.models import (
    CTVolume,
    Segmentation,
    StudyInfo,
    VolumeGeometry,
)


def make_volume(*, spacing=(10.0, 0.7, 0.8)) -> CTVolume:
    data = np.arange(24, dtype=np.float32).reshape(2, 3, 4)
    valid = np.ones_like(data, dtype=np.bool_)
    valid[0, 0, 0] = False
    geometry = VolumeGeometry(
        spacing,
        np.array([10.0, 20.0, 30.0]),
        np.array([1.0, 0.0, 0.0]),
        np.array([0.0, 1.0, 0.0]),
        np.array([0.0, 0.0, 1.0]),
    )
    return CTVolume(data, valid, geometry, StudyInfo(), "series", "frame", 2)


def test_spatial_quality_distinguishes_thick_and_near_isotropic_series():
    thick = spatial_quality(make_volume())
    assert thick.through_plane_anisotropy == pytest.approx(10.0 / 0.7)
    assert thick.is_strongly_anisotropic
    assert "плоские фрагменты" in thick.warning

    thin = spatial_quality(make_volume(spacing=(1.0, 0.83, 0.83)))
    assert thin.through_plane_anisotropy == pytest.approx(1.0 / 0.83)
    assert not thin.is_strongly_anisotropic
    assert thin.warning is None


def test_segmentation_statistics_rejects_padding_and_reports_percentage():
    volume = make_volume()
    mask = np.zeros_like(volume.valid_voxels)
    mask[1, 1, 2:] = True
    segmentation = Segmentation(mask, "threshold", {}, 1, 1)
    result = segmentation_statistics(volume, segmentation)
    assert result.selected_voxels == 2
    assert result.valid_voxels == 23
    assert result.selected_fraction == pytest.approx(2 / 23)
    assert result.active_slices == 1

    mask[0, 0, 0] = True
    with pytest.raises(ValueError, match="padding"):
        segmentation_statistics(
            volume, Segmentation(mask, "threshold", {}, 1, 2)
        )


def test_mask_overlay_preserves_asymmetric_location_and_invalid_background():
    values = np.array([[-1000.0, 0.0, 200.0], [400.0, np.nan, 1000.0]])
    mask = np.zeros((2, 3), dtype=np.bool_)
    mask[1, 2] = True
    overlay = mask_overlay_rgb(
        values,
        mask,
        window_center_hu=0,
        window_width_hu=2000,
        color_rgb=(255, 0, 0),
        opacity=1,
    )
    assert overlay.shape == (2, 3, 3)
    assert overlay.dtype == np.uint8
    assert overlay[1, 2].tolist() == [255, 0, 0]
    assert overlay[0, 2, 0] == overlay[0, 2, 1] == overlay[0, 2, 2]
    assert overlay[1, 1].tolist() == [0, 0, 0]
