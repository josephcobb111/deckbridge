"""Unit tests for authentication, Drive helpers, session creation, and backends."""

from unittest.mock import MagicMock, patch

import pytest
from google.auth.exceptions import RefreshError

from deckbridge.auth import google_auth
from deckbridge.auth.drive_folders import DriveFolderManager
from deckbridge.auth.session import copy_presentation_template, create_gslides_session
from deckbridge.backends.base import BaseBackend
from deckbridge.backends.gslides_backend import GSlidesBackend
from deckbridge.backends.pptx_backend import PPTXBackend
from deckbridge.config import DEFAULT_GSLIDES_TEMPLATE_ID
from deckbridge.deck.deck import Deck


def test_get_google_services_uses_valid_cached_creds(tmp_path, monkeypatch):
    """Valid cached credentials bypass refresh and OAuth flow."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "token.pickle").write_bytes(b"cached")
    creds = MagicMock(valid=True)

    with (
        patch.object(google_auth.pickle, "load", return_value=creds),
        patch.object(google_auth.InstalledAppFlow, "from_client_secrets_file") as mock_flow,
        patch.object(google_auth, "build", side_effect=["slides", "sheets", "drive"]) as mock_build,
    ):
        result = google_auth.get_google_services()

    assert result == ("slides", "sheets", "drive")
    creds.refresh.assert_not_called()
    mock_flow.assert_not_called()
    assert mock_build.call_count == 3


def test_get_google_services_refreshes_expired_creds(tmp_path, monkeypatch):
    """Expired credentials with a working refresh token refresh without browser flow."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "token.pickle").write_bytes(b"cached")
    creds = MagicMock(valid=False, expired=True, refresh_token="good-token")
    creds.refresh.side_effect = lambda _req: setattr(creds, "valid", True)

    with (
        patch.object(google_auth.pickle, "load", return_value=creds),
        patch.object(google_auth.pickle, "dump") as mock_dump,
        patch.object(google_auth.InstalledAppFlow, "from_client_secrets_file") as mock_flow,
        patch.object(google_auth, "build", return_value=MagicMock()),
    ):
        google_auth.get_google_services()

    creds.refresh.assert_called_once()
    mock_flow.assert_not_called()
    assert mock_dump.call_args[0][0] is creds


def test_get_google_services_falls_back_on_refresh_error(tmp_path, monkeypatch):
    """RefreshError clears stale creds and runs the local-server OAuth flow."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "token.pickle").write_bytes(b"stale")
    stale = MagicMock(valid=False, expired=True, refresh_token="stale-token")
    stale.refresh.side_effect = RefreshError("invalid_grant: Bad Request")
    fresh = MagicMock(valid=True)

    flow = MagicMock()
    flow.run_local_server.return_value = fresh

    with (
        patch.object(google_auth.pickle, "load", return_value=stale),
        patch.object(google_auth.pickle, "dump") as mock_dump,
        patch.object(google_auth.InstalledAppFlow, "from_client_secrets_file", return_value=flow) as mock_from_file,
        patch.object(google_auth, "build", return_value=MagicMock()),
    ):
        google_auth.get_google_services()

    stale.refresh.assert_called_once()
    mock_from_file.assert_called_once_with("credentials.json", google_auth.SCOPES)
    flow.run_local_server.assert_called_once_with(port=0)
    assert mock_dump.call_args[0][0] is fresh


def test_get_google_services_runs_oauth_when_no_token_file(tmp_path, monkeypatch):
    """Missing token.pickle immediately runs the OAuth flow and writes token.pickle."""
    monkeypatch.chdir(tmp_path)
    fresh = MagicMock(valid=True)
    flow = MagicMock()
    flow.run_local_server.return_value = fresh

    with (
        patch.object(google_auth.pickle, "dump") as mock_dump,
        patch.object(google_auth.InstalledAppFlow, "from_client_secrets_file", return_value=flow),
        patch.object(google_auth, "build", return_value=MagicMock()),
    ):
        google_auth.get_google_services()

    assert mock_dump.call_args[0][0] is fresh


def test_drive_folder_manager_returns_existing_folder():
    """get_or_create_folder returns existing folder ID without creating a new folder."""
    drive = MagicMock()
    drive.files().list().execute.return_value = {"files": [{"id": "folder-123", "name": "deckbridge"}]}

    mgr = DriveFolderManager(drive)
    assert mgr.get_or_create_folder("deckbridge") == "folder-123"
    drive.files().create.assert_not_called()


def test_drive_folder_manager_creates_root_and_child_folder():
    """get_or_create_folder creates missing folders with optional parent_id."""
    drive = MagicMock()
    drive.files().list().execute.return_value = {"files": []}
    drive.files().create().execute.return_value = {"id": "new-folder"}

    mgr = DriveFolderManager(drive)
    assert mgr.get_or_create_folder("run-1", parent_id="root-1") == "new-folder"
    _, kwargs = drive.files().create.call_args
    assert kwargs["body"]["name"] == "run-1"
    assert kwargs["body"]["parents"] == ["root-1"]


def test_copy_presentation_template():
    """copy_presentation_template copies Drive template and returns new file ID."""
    drive = MagicMock()
    drive.files().copy().execute.return_value = {"id": "pres-1"}

    assert copy_presentation_template(drive, "tmpl-1", "My Deck") == "pres-1"


def test_create_gslides_session_uses_default_template():
    """create_gslides_session creates folders, copies template, creates sheet, and returns IDs."""
    slides = MagicMock()
    sheets = MagicMock()
    drive = MagicMock()
    sheets.spreadsheets().create().execute.return_value = {"spreadsheetId": "sheet-99"}

    with (
        patch("deckbridge.auth.session.get_google_services", return_value=(slides, sheets, drive)),
        patch("deckbridge.auth.session.DriveFolderManager") as mock_mgr_cls,
        patch("deckbridge.auth.session.copy_presentation_template", return_value="pres-99") as mock_copy,
    ):
        mock_mgr_cls.return_value.get_or_create_folder.side_effect = ["root-id", "run-id"]
        session = create_gslides_session(title="Q4 Deck")

    mock_copy.assert_called_once_with(drive, DEFAULT_GSLIDES_TEMPLATE_ID, "Q4 Deck")
    assert session == {
        "presentation_id": "pres-99",
        "spreadsheet_id": "sheet-99",
        "slides_service": slides,
        "sheets_service": sheets,
    }
    assert drive.files().update.call_count == 2


def test_base_backend_render_not_implemented():
    """BaseBackend.render raises NotImplementedError."""
    with pytest.raises(NotImplementedError):
        BaseBackend().render(Deck())


def test_pptx_backend_delegates_to_renderer(tmp_path):
    """PPTXBackend configures PPTXRenderer with deck config and writes output path."""
    deck = Deck()
    out = str(tmp_path / "out.pptx")
    backend = PPTXBackend(output_path=out, template_path="custom.pptx")

    with patch("deckbridge.backends.pptx_backend.PPTXRenderer") as mock_renderer_cls:
        backend.render(deck)

    mock_renderer_cls.assert_called_once_with(template_path="custom.pptx")
    instance = mock_renderer_cls.return_value
    assert instance.theme is deck.config.theme
    assert instance.layouts is deck.config.layouts
    instance.render.assert_called_once_with(deck, out)


def test_gslides_backend_delegates_to_renderer():
    """GSlidesBackend configures GSlidesRenderer with deck config and calls render."""
    deck = Deck()
    with patch("deckbridge.backends.gslides_backend.GSlidesRenderer") as mock_renderer_cls:
        backend = GSlidesBackend("p-id", "s-id", MagicMock(), MagicMock(), execute_requests=False)
        backend.render(deck)

    instance = mock_renderer_cls.return_value
    assert instance.theme is deck.config.theme
    assert instance.layouts is deck.config.layouts
    instance.render.assert_called_once_with(deck)
