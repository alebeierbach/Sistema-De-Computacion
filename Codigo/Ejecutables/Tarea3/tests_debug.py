# tests/test_debug.py
import pytest
from unittest.mock import patch, Mock
from debug.debug import get_flag_image, flag_cache

@patch("debug.debug.ImageTk.PhotoImage")
@patch("debug.debug.Image.open")
@patch("debug.debug.requests.get")
def test_get_flag_image(mock_get, mock_open, mock_photoimage):
    # Setup
    mock_response = Mock()
    mock_response.content = b"fake_image_bytes"
    mock_get.return_value = mock_response

    mock_img = Mock()
    mock_open.return_value = mock_img
    mock_photoimage.return_value = "fake_flag_image"

    alpha2 = "US"
    flag = get_flag_image(alpha2)

    assert flag == "fake_flag_image"
    assert alpha2 in flag_cache