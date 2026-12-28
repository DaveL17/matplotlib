"""
Support for the 'View Image...' plugin menu item.

Lists the images in the folder where the plugin saves its charts and builds the web page used to view them. This module
doesn't import indigo, so it can be tested without a running Indigo server.
"""
import html
import os
from string import Template
from typing import Optional, Tuple
from urllib.parse import quote

IMAGE_EXTENSIONS: Tuple[str, ...] = ('.gif', '.jpeg', '.jpg', '.png', '.svg', '.webp')
TEMPLATE_PATH: str = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "Resources", "templates", "view_image.html"
)


# =============================================================================
def get_image_names(folder: str) -> list:
    """Return a sorted list of the image files located directly within a folder.

    Hidden files, subfolders, and files that aren't images are skipped.

    Args:
        folder (str): The full path of the folder to list.

    Returns:
        list: Image file names in case-insensitive order, or an empty list if the folder can't be read.
    """
    try:
        with os.scandir(folder) as entries:
            names = [
                entry.name for entry in entries
                if not entry.name.startswith('.')
                and entry.name.lower().endswith(IMAGE_EXTENSIONS)
                and entry.is_file()
            ]
    except OSError:
        return []

    return sorted(names, key=str.lower)


# =============================================================================
def resolve_image(folder: str, name: str) -> Optional[str]:
    """Return the full path of an image, but only if it's one of the folder's listed images.

    The name comes from a web request, so it must match a listed image exactly. That keeps a request from reaching
    files outside the folder (e.g., '../../file').

    Args:
        folder (str): The full path of the folder containing the image.
        name (str): The requested image file name.

    Returns:
        Optional[str]: The full path of the image, or None if there is no such image.
    """
    if name in get_image_names(folder):
        return os.path.join(folder, name)

    return None


# =============================================================================
def render_page(names: list, plugin_id: str) -> str:
    """Build the View Image web page.

    Args:
        names (list): The image file names to show in the dropdown list.
        plugin_id (str): The plugin's bundle identifier, used to build the address that images are requested from.

    Returns:
        str: The page's HTML.
    """
    options = "\n".join(f'<option value="{html.escape(name)}">{html.escape(name)}</option>' for name in names)

    with open(TEMPLATE_PATH, encoding='utf-8') as infile:
        template = Template(infile.read())

    return template.substitute(
        disabled="" if names else "disabled",
        image_url=f"/message/{quote(plugin_id)}/view_image_file/",
        message="" if names else "No images were found in the plugin's Save Images To folder.",
        options=options,
    )
