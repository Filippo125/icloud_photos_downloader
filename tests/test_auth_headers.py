from unittest import TestCase, mock

from pyicloud_ipd.base import PyiCloudService


class AuthHeadersTestCase(TestCase):
    def test_frame_id_matches_oauth_state_when_signing_in(self) -> None:
        service = mock.Mock(spec=PyiCloudService)
        service.client_id = "auth-0b3e2c1a-0000-4000-8000-000000000000"
        service.domain = "com"
        service.session_data = {}

        headers = PyiCloudService._get_auth_headers(service)

        self.assertEqual(headers["X-Apple-Frame-Id"], service.client_id)
        self.assertEqual(headers["X-Apple-OAuth-State"], service.client_id)
