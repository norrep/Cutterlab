"""Cropper Streamlit avec cadre contraint à l'image."""

from __future__ import annotations

import base64
import io
import os
from typing import Optional

import streamlit.components.v1 as components
from PIL import Image

_BUILD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend", "build")
_component_func = components.declare_component("cutterlab_cropper", path=_BUILD_DIR)


def _clamp_rect(rect: dict, canvas_width: int, canvas_height: int) -> dict:
    left = max(0, min(int(rect["left"]), max(0, canvas_width - 1)))
    top = max(0, min(int(rect["top"]), max(0, canvas_height - 1)))
    width = max(1, min(int(rect["width"]), canvas_width - left))
    height = max(1, min(int(rect["height"]), canvas_height - top))
    return {"left": left, "top": top, "width": width, "height": height}


def _get_cropped_image(img_file: Image.Image, rect: dict) -> Image.Image:
    return img_file.crop(
        (
            rect["left"],
            rect["top"],
            rect["width"] + rect["left"],
            rect["height"] + rect["top"],
        )
    )


def st_cropper(
    img_file: Image.Image,
    realtime_update: bool = True,
    default_coords: Optional[tuple] = None,
    box_color: str = "blue",
    aspect_ratio: tuple | None = None,
    return_type: str = "image",
    box_algorithm=None,
    key: str | None = None,
    should_resize_image: bool = False,
    stroke_width: int = 3,
) -> Image.Image | dict | tuple[Image.Image, dict]:
    supported_types = ("image", "box", "both")
    if return_type.lower() not in supported_types:
        raise ValueError(
            f"{return_type} is not a supported value for return_type, try one of {supported_types}"
        )

    resized_ratio_w = 1
    resized_ratio_h = 1
    orig_file = img_file.copy()

    if should_resize_image:
        from streamlit_cropper import _resize_img  # noqa: PLC0415

        img_file = _resize_img(img_file)
        resized_ratio_w = orig_file.width / img_file.width
        resized_ratio_h = orig_file.height / img_file.height

    if default_coords is not None:
        box = {
            "left": default_coords[0] // resized_ratio_w,
            "top": default_coords[2] // resized_ratio_h,
            "width": (default_coords[1] - default_coords[0]) // resized_ratio_w,
            "height": (default_coords[3] - default_coords[2]) // resized_ratio_h,
        }
    elif box_algorithm:
        box = box_algorithm(img_file, aspect_ratio=aspect_ratio)
    else:
        from streamlit_cropper import _recommended_box  # noqa: PLC0415

        box = _recommended_box(img_file, aspect_ratio=aspect_ratio)

    canvas_width = img_file.width
    canvas_height = img_file.height
    box = _clamp_rect(box, canvas_width, canvas_height)

    buffered = io.BytesIO()
    img_file.convert("RGBA").save(buffered, format="PNG")
    image_data = "data:image/png;base64," + base64.b64encode(buffered.getvalue()).decode()

    lock_aspect = aspect_ratio is not None
    component_value = _component_func(
        canvasWidth=canvas_width,
        canvasHeight=canvas_height,
        realtimeUpdate=realtime_update,
        strokeWidth=stroke_width,
        rectHeight=box["height"],
        rectWidth=box["width"],
        rectLeft=box["left"],
        rectTop=box["top"],
        boxColor=box_color,
        imageData=image_data,
        lockAspect=lock_aspect,
        key=key,
    )

    rect = component_value["coords"] if component_value else box
    rect = _clamp_rect(rect, canvas_width, canvas_height)

    if should_resize_image:
        rect = {
            "left": max(0, int(rect["left"] * resized_ratio_w)),
            "top": max(0, int(rect["top"] * resized_ratio_h)),
            "width": min(
                orig_file.size[0] - max(0, int(rect["left"] * resized_ratio_w)),
                int(rect["width"] * resized_ratio_w),
            ),
            "height": min(
                orig_file.size[1] - max(0, int(rect["top"] * resized_ratio_h)),
                int(rect["height"] * resized_ratio_h),
            ),
        }

    if return_type.lower() == "image":
        return _get_cropped_image(img_file, rect)
    if return_type.lower() == "box":
        return rect
    return _get_cropped_image(img_file, rect), rect
