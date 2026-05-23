"""Detekční pipeline: Canny edge detection → kontury → minEnclosingCircle.

Nahrazuje HoughCircles – je rychlejší, stabilnější a méně citlivý na šum.
Není nutný referenční snímek pozadí.
"""

from dataclasses import dataclass

import cv2
import numpy as np

from app.vision.classification import (
    DEFAULT_PX_PER_MM,
    DETECT_NIC,
    classify_by_mm,
)

ROI_MARGIN_X = 0.08
ROI_MARGIN_Y = 0.03

MIN_CIRCULARITY_SORTING = 0.5
MIN_CIRCULARITY_COUNTING = 0.4

CANNY_LOW = 50
CANNY_HIGH = 120


@dataclass
class DetectedObject:
    cx: int
    cy: int
    radius: float
    diameter_px: float
    diameter_mm: float
    circularity: float
    label: str


def _detect_contours(gray: np.ndarray,
                     margin_x: float = ROI_MARGIN_X,
                     margin_y: float = ROI_MARGIN_Y,
                     min_area_ratio: float = 0.002,
                     max_area_ratio: float = 0.15,
                     min_circularity: float = 0.5,
                     ) -> list[tuple[np.ndarray, float, float]]:
    """Detekuje kruhové kontury pomocí Canny + morfologie.

    Vrací seznam (kontura, plocha, kruhovitost) seřazený od největší plochy.
    """
    h, w = gray.shape
    blurred = cv2.GaussianBlur(gray, (9, 9), 2)

    edges = cv2.Canny(blurred, CANNY_LOW, CANNY_HIGH)

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    closed = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel, iterations=2)

    mx = int(w * margin_x)
    my = int(h * margin_y)
    if my > 0:
        closed[:my, :] = 0
        closed[-my:, :] = 0
    if mx > 0:
        closed[:, :mx] = 0
        closed[:, -mx:] = 0

    contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    img_area = h * w
    min_area = img_area * min_area_ratio
    max_area = img_area * max_area_ratio

    valid = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < min_area or area > max_area:
            continue

        perimeter = cv2.arcLength(cnt, True)
        if perimeter == 0:
            continue

        circularity = 4 * np.pi * area / (perimeter * perimeter)
        if circularity < min_circularity:
            continue

        valid.append((cnt, area, circularity))

    valid.sort(key=lambda x: x[1], reverse=True)
    return valid


def _measure_contour(cnt: np.ndarray,
                     area: float,
                     circularity: float,
                     h: int, w: int,
                     px_per_mm: float,
                     ) -> DetectedObject:
    """Vyplní konturu a změří průměr pomocí minEnclosingCircle."""
    mask = np.zeros((h, w), dtype=np.uint8)
    cv2.drawContours(mask, [cnt], -1, 255, -1)
    filled_cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    target = filled_cnts[0] if filled_cnts else cnt
    (cx, cy), radius = cv2.minEnclosingCircle(target)
    diameter_px = radius * 2
    diameter_mm = diameter_px / px_per_mm
    label = classify_by_mm(diameter_mm)

    return DetectedObject(
        cx=int(cx), cy=int(cy),
        radius=radius,
        diameter_px=diameter_px,
        diameter_mm=diameter_mm,
        circularity=circularity,
        label=label,
    )


def detect_objects(gray: np.ndarray,
                   px_per_mm: float = DEFAULT_PX_PER_MM,
                   margin_x: float = ROI_MARGIN_X,
                   margin_y: float = ROI_MARGIN_Y,
                   min_circularity: float = 0.5,
                   min_area_ratio: float = 0.002,
                   max_area_ratio: float = 0.15,
                   ) -> list[DetectedObject]:
    """Detekuje všechny matky v šedotónovém obraze.

    Pipeline: blur → Canny → morfologie → kontury → filtr kruhovitosti →
    vyplnění kontury → minEnclosingCircle → klasifikace podle mm.
    """
    h, w = gray.shape
    valid = _detect_contours(
        gray,
        margin_x=margin_x,
        margin_y=margin_y,
        min_area_ratio=min_area_ratio,
        max_area_ratio=max_area_ratio,
        min_circularity=min_circularity,
    )

    results = []
    for cnt, area, circ in valid:
        obj = _measure_contour(cnt, area, circ, h, w, px_per_mm)
        results.append(obj)

    return results


def detect_single(gray: np.ndarray,
                  px_per_mm: float = DEFAULT_PX_PER_MM,
                  ) -> DetectedObject | None:
    """Detekuje jednu (nejvýraznější) matku – pro třídící režim."""
    objects = detect_objects(
        gray, px_per_mm=px_per_mm,
        min_circularity=MIN_CIRCULARITY_SORTING,
    )
    return objects[0] if objects else None


def detect_all(gray: np.ndarray,
               px_per_mm: float = DEFAULT_PX_PER_MM,
               ) -> list[DetectedObject]:
    """Detekuje všechny matky v obraze – pro počítací režim."""
    return detect_objects(
        gray,
        px_per_mm=px_per_mm,
        # Stejné nastavení jako pro třídění:
        # používáme stejnou kruhovitost a výchozí ROI/plošné limity.
        min_circularity=MIN_CIRCULARITY_SORTING,
    )


def detect_presence(gray: np.ndarray) -> bool:
    """Rychlá kontrola přítomnosti objektu (bez klasifikace)."""
    h, w = gray.shape
    blurred = cv2.GaussianBlur(gray, (9, 9), 2)
    edges = cv2.Canny(blurred, CANNY_LOW, CANNY_HIGH)

    mx = int(w * ROI_MARGIN_X)
    my = int(h * ROI_MARGIN_Y)
    if my > 0:
        edges[:my, :] = 0
        edges[-my:, :] = 0
    if mx > 0:
        edges[:, :mx] = 0
        edges[:, -mx:] = 0

    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    img_area = h * w
    return any(cv2.contourArea(c) > img_area * 0.002 for c in contours)
