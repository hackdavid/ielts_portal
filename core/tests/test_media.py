from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.test import TestCase


class LocalMediaTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.name = default_storage.save("seed/t.mp3", ContentFile(b"0123456789"))
        cls.url = f"/media/{cls.name}"

    def get(self, **headers):
        return self.client.get(self.url, headers=headers)

    def test_signed_in_only(self):
        self.assertEqual(self.get().status_code, 404)

    def test_ranges(self):
        self.client.force_login(get_user_model().objects.create(username="u"))
        whole = self.get()
        self.assertEqual(b"".join(whole.streaming_content), b"0123456789")
        for asked, body in (
            ("bytes=2-4", b"234"),
            ("bytes=7-", b"789"),
            ("bytes=-2", b"89"),
        ):
            part = self.get(range=asked)
            self.assertEqual(part.status_code, 206)
            self.assertEqual(b"".join(part.streaming_content), body)
        self.assertEqual(self.get(range="bytes=50-").status_code, 416)
        self.assertEqual(self.client.get("/media/../db.sqlite3").status_code, 404)
