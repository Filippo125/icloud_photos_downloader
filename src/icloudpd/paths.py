"""Path functions"""

import os
import re


def remove_unicode_chars(value: str) -> str:
    """Removes unicode chars from the string"""
    result = value.encode("utf-8").decode("ascii", "ignore")
    return result


def clean_filename(filename: str) -> str:
    """Replaces invalid chars in filenames with '_'"""
    invalid = '<>:"/\\|?*\0'
    result = filename

    for char in invalid:
        result = result.replace(char, "_")

    return result


def album_subdirectory(title: str) -> str:
    """Keep iCloud's folder hierarchy and escape characters invalid in local paths."""

    def escape(match: re.Match[str]) -> str:
        return "".join(f"%{ord(character):02X}" for character in match[0])

    return os.path.join(
        *(
            re.sub(r'[<>:"\\|?*%\x00-\x1f]|[. ]+$', escape, part) or "%2F"
            for part in title.split("/")
        )
    )


def local_download_path(filename: str, download_dir: str) -> str:
    """Returns the full download path, including size"""
    download_path = os.path.join(download_dir, filename)
    return download_path
